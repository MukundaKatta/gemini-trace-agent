"""Streamlit dashboard for gemini-trace-agent.

Run with:
    streamlit run app/dashboard.py

Shows live trace data: total cost, p50/p95 latency, retry rate, and a
per-call table. If Arize Phoenix is installed, a link to the Phoenix UI is
shown so reviewers can drill into individual spans."""

from __future__ import annotations

import os

import streamlit as st

from gemini_trace_agent.agent import vertex_env_summary
from gemini_trace_agent.runner import run_once, simulate
from gemini_trace_agent.tracer import PhoenixTracer


st.set_page_config(page_title="gemini-trace-agent", layout="wide")
st.title("gemini-trace-agent — self-tracing Gemini agent")

env = vertex_env_summary()
st.caption(
    f"Vertex routing: project `{env['GOOGLE_CLOUD_PROJECT']}` / "
    f"location `{env['GOOGLE_CLOUD_LOCATION']}` / "
    f"USE_VERTEXAI `{env['GOOGLE_GENAI_USE_VERTEXAI']}`"
)

if "tracer" not in st.session_state:
    st.session_state.tracer = PhoenixTracer()

tracer: PhoenixTracer = st.session_state.tracer

col_a, col_b = st.columns([2, 1])

with col_a:
    prompt = st.text_area(
        "Prompt",
        value="Summarize what tracing buys an agent in one sentence.",
        height=80,
    )
    model = st.selectbox(
        "Model",
        [
            "gemini-2.5-flash",
            "gemini-2.5-flash-lite",
            "gemini-2.5-pro",
            "gemini-2.0-flash",
        ],
        index=0,
    )
    if st.button("Send to Gemini (logs a trace)"):
        result = run_once(prompt=prompt, model=model, tracer=tracer)
        if result.error:
            st.error(result.error)
        else:
            st.success("Traced one call.")
            st.code(result.text or "(empty response)")

with col_b:
    if st.button("Simulate 25 calls"):
        simulate(n=25, tracer=tracer, model=model)
        st.info("Generated 25 synthetic spans.")

    if st.button("Reset traces"):
        st.session_state.tracer = PhoenixTracer()
        st.rerun()

st.divider()

summary = tracer.summary()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Calls", summary.n_calls)
m2.metric("Total cost (USD)", f"${summary.total_cost_usd:.4f}")
m3.metric("p50 latency (ms)", f"{summary.p50_latency_ms:.0f}")
m4.metric("p95 latency (ms)", f"{summary.p95_latency_ms:.0f}")

n1, n2, n3 = st.columns(3)
n1.metric("Input tokens", summary.total_input_tokens)
n2.metric("Output tokens", summary.total_output_tokens)
n3.metric("Retries", summary.retries)

if tracer.calls:
    st.subheader("Per-call detail")
    rows = []
    for c in tracer.calls:
        rows.append(
            {
                "model": c.get("model"),
                "in": c.get("input_tokens"),
                "out": c.get("output_tokens"),
                "cached": c.get("cached_tokens"),
                "retries": c.get("retry_count"),
                "ms": c.get("latency_ms"),
                "usd": c.get("cost_usd"),
                "prompt": c.get("prompt_preview"),
                "error": c.get("error"),
            }
        )
    st.dataframe(rows, use_container_width=True)

with st.expander("Phoenix UI"):
    st.write(
        "If you started a local Arize Phoenix instance via "
        "`python -m phoenix.server` (port 6006), spans from this agent are "
        "flowing into it. The OTLP endpoint defaults to "
        f"`{os.getenv('OTEL_EXPORTER_OTLP_ENDPOINT', 'http://localhost:6006/v1/traces')}`."
    )
