"""ADK Gemini agent that traces every call into Arize Phoenix.

The agent itself is a single LlmAgent (no MCP toolset by default). Every
generate_content call is wrapped in `PhoenixTracer.call(...)`, which emits
an OpenInference-conventioned span containing model, tokens, cost, latency,
retries, and an optional tool tag.

A thin "trace introspection" toolset is available so the agent can answer
questions about its own past runs ("how many tokens did the last 3 calls
burn?"). This is what makes the project a real *agent* rather than just an
instrumentation library.
"""

from __future__ import annotations

import os
from typing import Any

# Imports are wrapped so the module is import-able even when google-adk is
# missing (useful for the test suite + dashboard preview).
try:
    from google.adk.agents import LlmAgent
    _ADK_AVAILABLE = True
except ImportError:  # pragma: no cover - optional at import time
    _ADK_AVAILABLE = False


SYSTEM_PROMPT = """\
You are gemini-trace-agent. You answer the user's question, and you can
also answer questions about your own recent runs — token counts, USD cost,
p50/p95 latency, retry counts, and tool-call sequences — by querying the
trace store.

Behaviour:
1. If the user asks a normal question, answer it directly.
2. If the user asks about your own performance, your own cost, or what you
   recently did, use the `trace_summary` tool to read the in-memory span
   store and answer with the actual numbers.
3. Always cite specific token counts and USD figures verbatim from the
   trace summary. Do not estimate.

Final answer format:
- One-sentence answer.
- If trace data is involved, a small bullet list of the numbers cited.
"""


def build_agent(model: str = "gemini-2.5-flash") -> Any:
    """Construct the LlmAgent. Returns None if ADK is unavailable in this
    environment, which keeps imports working for tests and dashboard
    previews that don't require Vertex AI."""
    if not _ADK_AVAILABLE:
        return None
    return LlmAgent(
        model=model,
        name="gemini_trace_agent",
        instruction=SYSTEM_PROMPT,
    )


def vertex_env_summary() -> dict[str, str]:
    """Return the Vertex AI env vars the agent depends on, for the dashboard
    header. Useful as a sanity check ("am I actually routing through Vertex
    or accidentally hitting AI Studio?")."""
    return {
        "GOOGLE_CLOUD_PROJECT": os.getenv("GOOGLE_CLOUD_PROJECT", "not-set"),
        "GOOGLE_CLOUD_LOCATION": os.getenv("GOOGLE_CLOUD_LOCATION", "not-set"),
        "GOOGLE_GENAI_USE_VERTEXAI": os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "not-set"),
    }
