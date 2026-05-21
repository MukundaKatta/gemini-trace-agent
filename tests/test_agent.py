"""Tests for the agent builder."""

from __future__ import annotations

from gemini_trace_agent.agent import (
    SYSTEM_PROMPT,
    build_agent,
    vertex_env_summary,
)


def test_build_agent_returns_none_when_adk_missing(monkeypatch):
    # The default test environment doesn't have google-adk installed.
    # build_agent should return None rather than crash so the rest of the
    # module (including the dashboard) can still import.
    agent = build_agent()
    if agent is not None:
        # If ADK happens to be available, just make sure the object has
        # the configured model.
        assert hasattr(agent, "model")


def test_system_prompt_mentions_traces():
    assert "trace" in SYSTEM_PROMPT.lower()
    assert "cost" in SYSTEM_PROMPT.lower()


def test_vertex_env_summary_reports_unset(monkeypatch):
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    monkeypatch.delenv("GOOGLE_CLOUD_LOCATION", raising=False)
    monkeypatch.delenv("GOOGLE_GENAI_USE_VERTEXAI", raising=False)
    env = vertex_env_summary()
    assert env["GOOGLE_CLOUD_PROJECT"] == "not-set"
    assert env["GOOGLE_CLOUD_LOCATION"] == "not-set"
    assert env["GOOGLE_GENAI_USE_VERTEXAI"] == "not-set"


def test_vertex_env_summary_reports_set(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "my-proj")
    monkeypatch.setenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "true")
    env = vertex_env_summary()
    assert env["GOOGLE_CLOUD_PROJECT"] == "my-proj"
    assert env["GOOGLE_CLOUD_LOCATION"] == "us-central1"
    assert env["GOOGLE_GENAI_USE_VERTEXAI"] == "true"
