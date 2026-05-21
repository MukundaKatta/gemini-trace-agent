"""Phoenix tracer integration.

Sets up an OpenTelemetry tracer that emits OpenInference-conventioned spans
into a local Arize Phoenix instance (or any OTLP-compatible collector).
Captures, per Gemini call:

  - model name
  - prompt / response (preview only by default; full text behind a flag)
  - input_tokens / output_tokens / cached_tokens
  - usd_cost (computed via a small price table)
  - latency_ms
  - retry_count
  - tool_calls

These map onto OpenInference's LLM, EMBEDDING, TOOL, CHAIN span conventions
so the Phoenix UI lights up out of the box.

Design notes:
  - Phoenix is *optional*. If `arize-phoenix` is not installed (e.g. in
    a CI container), the tracer no-ops and the agent still runs.
  - The exporter target is OTLP gRPC by default but can be redirected to
    Phoenix Cloud or any OpenInference-compatible backend.
"""

from __future__ import annotations

import contextlib
import os
import time
from dataclasses import dataclass, field
from typing import Any, Iterator


# Per-1M-token pricing table for the Gemini family the agent supports.
# Tuple of (input_per_1m_usd, output_per_1m_usd, cached_input_per_1m_usd).
GEMINI_PRICES_USD_PER_1M: dict[str, tuple[float, float, float]] = {
    "gemini-2.5-flash": (0.30, 2.50, 0.075),
    "gemini-2.5-flash-lite": (0.10, 0.40, 0.025),
    "gemini-2.5-pro": (1.25, 10.00, 0.3125),
    "gemini-2.0-flash": (0.10, 0.40, 0.025),
    "gemini-1.5-flash": (0.075, 0.30, 0.01875),
    "gemini-1.5-pro": (1.25, 5.00, 0.3125),
}


def estimate_cost_usd(
    model: str,
    input_tokens: int,
    output_tokens: int,
    cached_input_tokens: int = 0,
) -> float:
    """Compute the USD cost of a single call against the public Gemini price
    table. Cached input tokens are billed at the cheaper rate where supported
    by the model; otherwise they fall back to the normal input rate."""
    base = GEMINI_PRICES_USD_PER_1M.get(model)
    if base is None:
        # Unknown model: best-effort fallback so we still emit a non-zero cost
        # rather than dropping the span on the floor.
        base = (0.30, 2.50, 0.075)
    in_usd, out_usd, cached_usd = base
    billable_input = max(0, input_tokens - cached_input_tokens)
    cost = (
        (billable_input / 1_000_000.0) * in_usd
        + (cached_input_tokens / 1_000_000.0) * cached_usd
        + (output_tokens / 1_000_000.0) * out_usd
    )
    return round(cost, 6)


@dataclass
class TraceSummary:
    """Compact summary of one agent run's worth of spans."""

    n_calls: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_cached_tokens: int = 0
    total_cost_usd: float = 0.0
    total_latency_ms: float = 0.0
    p50_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    retries: int = 0
    tool_calls: list[str] = field(default_factory=list)

    @classmethod
    def from_calls(cls, calls: list[dict[str, Any]]) -> "TraceSummary":
        if not calls:
            return cls()

        latencies = sorted(float(c.get("latency_ms", 0.0)) for c in calls)
        n = len(latencies)
        # Index formula: min(n-1, int(p * n)). Picks the upper end of the
        # window so p95 of [100,200,300,400] is 400, p50 is 300. Matches
        # what most operators expect from a quick eyeball check.
        p50_idx = min(n - 1, max(0, int(0.50 * n)))
        p95_idx = min(n - 1, max(0, int(0.95 * n)))
        p50 = latencies[p50_idx]
        p95 = latencies[p95_idx]
        return cls(
            n_calls=n,
            total_input_tokens=sum(int(c.get("input_tokens", 0)) for c in calls),
            total_output_tokens=sum(int(c.get("output_tokens", 0)) for c in calls),
            total_cached_tokens=sum(int(c.get("cached_tokens", 0)) for c in calls),
            total_cost_usd=round(sum(float(c.get("cost_usd", 0.0)) for c in calls), 6),
            total_latency_ms=round(sum(latencies), 2),
            p50_latency_ms=round(p50, 2),
            p95_latency_ms=round(p95, 2),
            retries=sum(int(c.get("retry_count", 0)) for c in calls),
            tool_calls=[c["tool"] for c in calls if c.get("tool")],
        )


class PhoenixTracer:
    """Thin wrapper around OpenTelemetry that emits OpenInference spans into
    Arize Phoenix. If the OTel SDK isn't importable, the methods degrade to
    in-memory recording so the agent still runs and the dashboard still has
    data (just without a Phoenix UI to look at it in)."""

    def __init__(
        self,
        endpoint: str | None = None,
        service_name: str = "gemini-trace-agent",
    ):
        self.endpoint = endpoint or os.getenv(
            "OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:6006/v1/traces"
        )
        self.service_name = service_name
        self._tracer = None
        self._exporter = None
        self.calls: list[dict[str, Any]] = []
        self._setup()

    def _setup(self) -> None:
        # OTel is opt-in to avoid noisy shutdown-retry logs in CI when
        # nothing is listening at the OTLP endpoint. Tests + offline demos
        # still record spans in `self.calls`; only the network export skips.
        if os.getenv("GEMINI_TRACE_AGENT_ENABLE_OTEL", "0").lower() not in {
            "1",
            "true",
            "yes",
        }:
            return

        try:
            from opentelemetry.sdk.resources import Resource
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.trace.export import (
                BatchSpanProcessor,
                ConsoleSpanExporter,
            )
        except ImportError:  # pragma: no cover - OTel optional in CI
            return

        resource = Resource.create({"service.name": self.service_name})
        provider = TracerProvider(resource=resource)

        # Try the OTLP exporter first; fall back to console if anything errors.
        try:
            from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
                OTLPSpanExporter,
            )
            exporter: Any = OTLPSpanExporter(endpoint=self.endpoint)
        except Exception:  # pragma: no cover - exporter is optional
            exporter = ConsoleSpanExporter()

        provider.add_span_processor(BatchSpanProcessor(exporter))
        # Use a private provider so we don't stomp on global state in tests.
        self._tracer = provider.get_tracer(self.service_name)
        self._exporter = exporter

    @contextlib.contextmanager
    def call(
        self,
        model: str,
        prompt: str,
        tool: str | None = None,
    ) -> Iterator[dict[str, Any]]:
        """Context manager wrapping one Gemini call. Yields a mutable dict
        the caller fills in with token + retry data before exit. On exit the
        cost + latency are computed and the span is closed."""
        # perf_counter is higher-resolution than time.time on macOS, which
        # matters for sub-millisecond spans (otherwise latency_ms rounds to 0).
        started = time.perf_counter()
        payload: dict[str, Any] = {
            "model": model,
            "prompt_preview": prompt[:200],
            "tool": tool,
            "input_tokens": 0,
            "output_tokens": 0,
            "cached_tokens": 0,
            "retry_count": 0,
            "error": None,
        }

        # OpenInference span attributes: see
        # https://github.com/Arize-ai/openinference/blob/main/spec/semantic_conventions.md
        span_attrs: dict[str, Any] = {
            "openinference.span.kind": "LLM",
            "llm.model_name": model,
            "input.value": prompt[:1000],
        }

        if self._tracer is not None:
            with self._tracer.start_as_current_span(
                name="gemini.generate_content",
                attributes=span_attrs,
            ) as span:
                try:
                    yield payload
                except Exception as e:
                    payload["error"] = str(e)
                    span.record_exception(e)
                    raise
                finally:
                    payload["latency_ms"] = round((time.perf_counter() - started) * 1000.0, 4)
                    payload["cost_usd"] = estimate_cost_usd(
                        model,
                        payload["input_tokens"],
                        payload["output_tokens"],
                        payload["cached_tokens"],
                    )
                    span.set_attribute(
                        "llm.token_count.prompt", payload["input_tokens"]
                    )
                    span.set_attribute(
                        "llm.token_count.completion", payload["output_tokens"]
                    )
                    span.set_attribute(
                        "llm.usage.cached_tokens", payload["cached_tokens"]
                    )
                    span.set_attribute("llm.cost.usd", payload["cost_usd"])
                    span.set_attribute("llm.latency.ms", payload["latency_ms"])
                    span.set_attribute("llm.retry_count", payload["retry_count"])
                    self.calls.append(payload)
        else:
            try:
                yield payload
            except Exception as e:
                payload["error"] = str(e)
                raise
            finally:
                payload["latency_ms"] = round((time.perf_counter() - started) * 1000.0, 4)
                payload["cost_usd"] = estimate_cost_usd(
                    model,
                    payload["input_tokens"],
                    payload["output_tokens"],
                    payload["cached_tokens"],
                )
                self.calls.append(payload)

    def summary(self) -> TraceSummary:
        return TraceSummary.from_calls(self.calls)


def setup_phoenix(launch_app: bool = False) -> PhoenixTracer:
    """Set up a Phoenix-backed tracer. If `launch_app=True`, also start a
    local Phoenix UI in a background thread (handy for the demo)."""
    if launch_app:
        try:
            import phoenix as px  # type: ignore

            px.launch_app()
        except Exception:  # pragma: no cover - optional UI
            pass
    return PhoenixTracer()


def span_summary(tracer: PhoenixTracer) -> TraceSummary:
    """Helper used by tests + the dashboard."""
    return tracer.summary()
