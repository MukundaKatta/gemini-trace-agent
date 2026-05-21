"""Tests for the runner (single-call + simulate)."""

from __future__ import annotations

import os

from gemini_trace_agent.runner import RunResult, run_once, simulate
from gemini_trace_agent.tracer import PhoenixTracer


def test_run_once_offline_fallback(monkeypatch):
    # No GOOGLE_CLOUD_PROJECT -> offline path returns deterministic text.
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    result = run_once("hello world")
    assert isinstance(result, RunResult)
    assert "traced prompt" in result.text
    assert result.error is None
    assert result.summary.n_calls == 1


def test_run_once_records_token_usage_in_offline_mode(monkeypatch):
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    result = run_once("one two three four")
    # 4-word prompt -> input_tokens should be 4 (offline estimator).
    call = result.tracer.calls[0]
    assert call["input_tokens"] == 4
    assert call["output_tokens"] == 8


def test_simulate_fills_tracer():
    tracer = simulate(n=10)
    assert len(tracer.calls) == 10
    summary = tracer.summary()
    assert summary.n_calls == 10
    assert summary.total_cost_usd > 0
    # p50 and p95 should be ordered: p50 <= p95.
    assert summary.p50_latency_ms <= summary.p95_latency_ms


def test_simulate_uses_supplied_tracer():
    tracer = PhoenixTracer()
    returned = simulate(n=3, tracer=tracer)
    assert returned is tracer
    assert len(tracer.calls) == 3
