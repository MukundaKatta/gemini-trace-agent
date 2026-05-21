"""Five-line quickstart.

    python examples/quickstart.py

Fires one Gemini call against Vertex AI (or the offline fallback if
GOOGLE_CLOUD_PROJECT is unset) and prints the trace summary."""

from __future__ import annotations

from gemini_trace_agent.runner import run_once


def main() -> None:
    result = run_once("In one sentence, why does an agent need traces?")
    print("Response:", result.text)
    s = result.summary
    print(
        f"Trace summary: {s.n_calls} call, "
        f"in/out tokens = {s.total_input_tokens}/{s.total_output_tokens}, "
        f"cost = ${s.total_cost_usd:.6f}, "
        f"latency = {s.total_latency_ms:.1f} ms"
    )


if __name__ == "__main__":
    main()
