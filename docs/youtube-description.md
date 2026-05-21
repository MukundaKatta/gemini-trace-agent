# YouTube upload — title + description

## Title (under 100 chars)

```
gemini-trace-agent: a self-tracing Gemini agent on Vertex AI + Arize Phoenix
```

## Description (paste into the YouTube description field)

```
gemini-trace-agent is the smallest possible self-tracing Gemini agent.
Every model call emits an OpenInference-conventioned OpenTelemetry span
with token counts, USD cost, latency, retries, and tool calls. The
agent itself runs on Google Cloud Agent Builder (ADK) + Gemini 2.5,
routed through Vertex AI.

Submitted to the Google Cloud Rapid Agent Hackathon.

GitHub:  https://github.com/MukundaKatta/gemini-trace-agent
License: Apache 2.0
Built by Mukunda Rao Katta

Architecture:
- src/gemini_trace_agent/tracer.py — Phoenix-backed tracer (OTLP exporter)
- src/gemini_trace_agent/agent.py — ADK LlmAgent on Gemini 2.5
- src/gemini_trace_agent/runner.py — programmatic invocation + simulator
- app/dashboard.py — live trace metrics in Streamlit

Cost calculation respects cached-input pricing for Gemini 2.5 Flash,
Flash-Lite, Pro, Gemini 2.0 Flash, and Gemini 1.5. Spans follow the
OpenInference semantic conventions so the Phoenix UI works out of the
box.

Tags: gemini, vertex-ai, arize-phoenix, openinference, opentelemetry,
adk, agent-builder, observability, llm-tracing, ai-agents
```

## YouTube settings

- Visibility: **Unlisted**
- Category: Science & Technology
- Audience: "No, it's not made for kids"
- Comments: off (optional)
- Skip Shorts: keep horizontal 16:9

After upload, the URL is `https://www.youtube.com/watch?v=<id>`. Paste
that into Devpost → Project details → Video demo link.
