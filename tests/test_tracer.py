"""Tests for the Phoenix tracer + cost estimator."""

from __future__ import annotations

from gemini_trace_agent.tracer import (
    GEMINI_PRICES_USD_PER_1M,
    PhoenixTracer,
    TraceSummary,
    estimate_cost_usd,
    span_summary,
)


def test_cost_known_model():
    # 1M input, 1M output tokens against gemini-2.5-flash should equal
    # input_rate + output_rate.
    in_rate, out_rate, _ = GEMINI_PRICES_USD_PER_1M["gemini-2.5-flash"]
    cost = estimate_cost_usd("gemini-2.5-flash", 1_000_000, 1_000_000)
    assert cost == round(in_rate + out_rate, 6)


def test_cost_cached_input_uses_cheaper_rate():
    in_rate, _, cached_rate = GEMINI_PRICES_USD_PER_1M["gemini-2.5-flash"]
    full_cost = estimate_cost_usd("gemini-2.5-flash", 1_000_000, 0, cached_input_tokens=0)
    cached_cost = estimate_cost_usd(
        "gemini-2.5-flash", 1_000_000, 0, cached_input_tokens=1_000_000
    )
    # Fully cached should be strictly cheaper than fully uncached.
    assert cached_cost < full_cost
    # And it should land near the cached price for 1M tokens.
    assert round(cached_cost, 4) == round(cached_rate, 4)


def test_cost_unknown_model_falls_back():
    # An unknown model should still return a non-zero cost rather than
    # crashing or dropping the call.
    cost = estimate_cost_usd("does-not-exist", 1000, 500)
    assert cost > 0


def test_tracer_records_calls():
    tracer = PhoenixTracer()
    with tracer.call(model="gemini-2.5-flash", prompt="hello") as ctx:
        ctx["input_tokens"] = 10
        ctx["output_tokens"] = 5
    assert len(tracer.calls) == 1
    call = tracer.calls[0]
    assert call["model"] == "gemini-2.5-flash"
    assert call["cost_usd"] > 0
    assert call["latency_ms"] > 0


def test_tracer_records_error():
    tracer = PhoenixTracer()
    try:
        with tracer.call(model="gemini-2.5-flash", prompt="boom"):
            raise RuntimeError("nope")
    except RuntimeError:
        pass
    assert len(tracer.calls) == 1
    assert tracer.calls[0]["error"] == "nope"


def test_summary_from_empty_calls():
    summary = TraceSummary.from_calls([])
    assert summary.n_calls == 0
    assert summary.total_cost_usd == 0


def test_summary_from_calls_computes_percentiles():
    calls = [
        {"latency_ms": 100, "input_tokens": 10, "output_tokens": 5, "cost_usd": 0.001},
        {"latency_ms": 200, "input_tokens": 20, "output_tokens": 10, "cost_usd": 0.002},
        {"latency_ms": 300, "input_tokens": 30, "output_tokens": 15, "cost_usd": 0.003},
        {"latency_ms": 400, "input_tokens": 40, "output_tokens": 20, "cost_usd": 0.004},
    ]
    summary = TraceSummary.from_calls(calls)
    assert summary.n_calls == 4
    assert summary.total_input_tokens == 100
    assert summary.total_output_tokens == 50
    assert summary.total_cost_usd == 0.01
    assert summary.p50_latency_ms == 300.0
    assert summary.p95_latency_ms == 400.0


def test_span_summary_helper_matches_method():
    tracer = PhoenixTracer()
    with tracer.call(model="gemini-2.5-flash", prompt="a") as ctx:
        ctx["input_tokens"] = 1
        ctx["output_tokens"] = 1
    s_helper = span_summary(tracer)
    s_method = tracer.summary()
    assert s_helper.n_calls == s_method.n_calls
    assert s_helper.total_cost_usd == s_method.total_cost_usd
