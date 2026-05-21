"""Programmatic agent invocation.

Two entry points:

- `run_once(prompt)` for a single Gemini call, instrumented with the
  Phoenix tracer. Returns the response text + a TraceSummary.
- `simulate(n)` to generate n synthetic spans so the dashboard has
  something to render without burning the GenAI App Builder credit.

`run_once` is what the Streamlit dashboard calls. `simulate` is what the
demo recording uses so the screencast finishes in under 90 seconds.
"""

from __future__ import annotations

import os
import random
import time
from dataclasses import dataclass, field

from gemini_trace_agent.tracer import PhoenixTracer, TraceSummary, estimate_cost_usd


# Imports for the real Gemini call path are deferred so the module loads
# cleanly in CI / unit-test environments without ADC.
try:
    from google import genai  # type: ignore
    _GENAI_AVAILABLE = True
except ImportError:  # pragma: no cover
    _GENAI_AVAILABLE = False


@dataclass
class RunResult:
    text: str
    tracer: PhoenixTracer = field(default_factory=PhoenixTracer)
    error: str | None = None

    @property
    def summary(self) -> TraceSummary:
        return self.tracer.summary()


def _vertex_client() -> object | None:
    if not _GENAI_AVAILABLE:
        return None
    project = os.getenv("GOOGLE_CLOUD_PROJECT")
    if not project:
        return None
    location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    return genai.Client(vertexai=True, project=project, location=location)


def run_once(
    prompt: str,
    model: str = "gemini-2.5-flash",
    tracer: PhoenixTracer | None = None,
) -> RunResult:
    """Fire one Gemini call against Vertex AI, capturing a Phoenix span.
    Falls back to an offline echo response if no client is available so the
    dashboard still demos cleanly without a GCP project."""
    tracer = tracer or PhoenixTracer()
    client = _vertex_client()

    with tracer.call(model=model, prompt=prompt) as ctx:
        if client is None:
            # Offline path: cheap deterministic response so smoke tests stay green.
            ctx["input_tokens"] = max(1, len(prompt.split()))
            ctx["output_tokens"] = 8
            return RunResult(text=f"(offline) traced prompt: {prompt[:60]}", tracer=tracer)

        try:
            resp = client.models.generate_content(model=model, contents=prompt)
        except Exception as e:  # pragma: no cover - exercised live, mocked in tests
            ctx["error"] = str(e)
            return RunResult(text="", tracer=tracer, error=str(e))

        usage = getattr(resp, "usage_metadata", None)
        if usage is not None:
            ctx["input_tokens"] = int(getattr(usage, "prompt_token_count", 0) or 0)
            ctx["output_tokens"] = int(getattr(usage, "candidates_token_count", 0) or 0)
            ctx["cached_tokens"] = int(getattr(usage, "cached_content_token_count", 0) or 0)

        text = getattr(resp, "text", "") or ""
        return RunResult(text=text, tracer=tracer)


def simulate(
    n: int = 25,
    tracer: PhoenixTracer | None = None,
    model: str = "gemini-2.5-flash",
) -> PhoenixTracer:
    """Generate n synthetic Gemini spans so the dashboard / Phoenix UI
    have something to render without burning the GenAI App Builder credit.
    Used by the screen-recorded demo so the timeline fills in quickly."""
    tracer = tracer or PhoenixTracer()
    prompts = [
        "What was the cost of my last 3 calls?",
        "Did any tool calls error out?",
        "Summarize my recent latency.",
        "Compare token usage across models.",
        "Which prompts had the highest cost?",
    ]
    for i in range(n):
        prompt = prompts[i % len(prompts)]
        with tracer.call(model=model, prompt=prompt, tool=None) as ctx:
            time.sleep(random.uniform(0.005, 0.025))
            ctx["input_tokens"] = random.randint(50, 600)
            ctx["output_tokens"] = random.randint(20, 200)
            ctx["cached_tokens"] = random.randint(0, ctx["input_tokens"] // 4)
            ctx["retry_count"] = 1 if random.random() < 0.08 else 0
            ctx["cost_usd"] = estimate_cost_usd(
                model,
                ctx["input_tokens"],
                ctx["output_tokens"],
                ctx["cached_tokens"],
            )
    return tracer
