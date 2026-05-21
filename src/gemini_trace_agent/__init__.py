"""gemini-trace-agent — a Gemini agent that traces its own runs into Arize Phoenix."""

from gemini_trace_agent.agent import SYSTEM_PROMPT, build_agent
from gemini_trace_agent.tracer import (
    PhoenixTracer,
    TraceSummary,
    setup_phoenix,
    span_summary,
)

__all__ = [
    "SYSTEM_PROMPT",
    "build_agent",
    "PhoenixTracer",
    "TraceSummary",
    "setup_phoenix",
    "span_summary",
]

__version__ = "0.1.0"
