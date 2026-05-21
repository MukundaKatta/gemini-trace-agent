# gemini-trace-agent

A Gemini agent that traces its own runs into **Arize Phoenix** via
OpenInference + OpenTelemetry. Every model call, tool call, USD spend,
retry, and p50 / p95 latency lands as a structured span you can query.

Built on **Google Cloud Agent Builder (ADK)** + **Gemini 2.5** routed
through **Vertex AI**, so usage draws from your GCP credits and your
traces stay inside your tenant.

## Why

Gemini agents are easy to ship and hard to debug in prod. The model picks
tools fine. What goes wrong is the second-order stuff: a retry loop you
didn't realize was firing, a tool call that cost $0.42 instead of the
expected $0.005, a p95 latency hiding behind a fast p50.

`gemini-trace-agent` is the smallest possible self-tracing agent. It
demonstrates a clean separation:

- The **agent code** is a single ADK `LlmAgent`.
- The **tracer** is a context manager that emits OpenInference-conventioned
  spans. Drop it around any Gemini call and Phoenix lights up.
- The **dashboard** is a Streamlit page that shows the trace in real time
  and links into the Phoenix UI for span-level drill-down.

## Install

```bash
pip install -e ".[dev]"
```

## Quickstart

```bash
# Offline path: no GCP needed, deterministic responses, traces still recorded.
python examples/quickstart.py

# Real Gemini calls via Vertex AI (uses GenAI App Builder credit):
export GOOGLE_CLOUD_PROJECT=your-gcp-project
export GOOGLE_CLOUD_LOCATION=us-central1
export GOOGLE_GENAI_USE_VERTEXAI=true
python examples/quickstart.py
```

## Streamlit dashboard

```bash
streamlit run app/dashboard.py
```

You'll see:

- Per-call USD cost, latency, retry count, token usage
- Aggregate p50 / p95 latency, total cost, total tokens
- A live per-call table with prompts, models, and error rows highlighted

## How the tracing works

The tracer emits OpenInference-conventioned OTel spans:

```python
from gemini_trace_agent.tracer import PhoenixTracer

tracer = PhoenixTracer()  # OTLP endpoint defaults to http://localhost:6006/v1/traces

with tracer.call(model="gemini-2.5-flash", prompt="hello") as ctx:
    resp = client.models.generate_content(model="gemini-2.5-flash", contents="hello")
    usage = resp.usage_metadata
    ctx["input_tokens"]  = usage.prompt_token_count
    ctx["output_tokens"] = usage.candidates_token_count
    ctx["cached_tokens"] = usage.cached_content_token_count

summary = tracer.summary()
print(summary.p95_latency_ms, summary.total_cost_usd)
```

Span attributes follow the
[OpenInference semantic conventions](https://github.com/Arize-ai/openinference/blob/main/spec/semantic_conventions.md)
so the Phoenix UI lights up out of the box. Cost is computed against a
small public Gemini price table and respects cached-input rates where
the model supports them.

## Phoenix UI

```bash
python -m phoenix.server     # listens on http://localhost:6006
```

Then open the dashboard or run `examples/quickstart.py`. Spans stream into
Phoenix as they close. To swap in Phoenix Cloud or another OTLP collector,
set `OTEL_EXPORTER_OTLP_ENDPOINT`.

## Tests

```bash
pytest -q
```

13 tests cover the tracer, cost estimator, runner, and agent builder.
The suite runs without `google-adk`, `google-genai`, or `arize-phoenix`
installed so CI stays light.

## License

Apache 2.0. See [LICENSE](LICENSE).
