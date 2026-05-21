# gemini-trace-agent — 90-second demo script

Target length: **80-100 seconds**. Read each block aloud while you do the
action. Do not freestyle; the timing matters for the Devpost embed.

## Prep (do this once before recording)

In one terminal, source the Vertex env and start the dashboard:

```bash
source ~/.geminilens-vertex.env   # GOOGLE_CLOUD_PROJECT + USE_VERTEXAI
cd ~/gemini-trace-agent
.venv/bin/streamlit run app/dashboard.py
```

Open the browser tab at `http://localhost:8501` and resize the window
to **roughly 1280×800**. Start your screen recorder. Aim the recording
window at just the browser, not the whole desktop.

---

## Recording (read each block, do the action, then move on)

### 0:00 — Title card (5 sec)

> "gemini-trace-agent. A Gemini agent that traces its own runs into
> Arize Phoenix, built on Vertex AI."

(Just the dashboard header is on screen. The Vertex caption is visible.)

### 0:05 — The problem (15 sec)

> "Gemini agents are easy to ship and hard to debug. The model picks
> tools fine. What goes wrong is the second-order stuff: a retry loop
> you didn't realize was firing, a tool call that cost forty-two cents
> instead of half a cent, a p95 latency hiding behind a fast p50.
> gemini-trace-agent is the smallest possible self-tracing agent that
> makes those second-order failures visible."

(Show the empty dashboard — zero calls, zero cost.)

### 0:20 — Send one real call (15 sec)

Click "Send to Gemini (logs a trace)".

> "One call to Gemini 2.5 Flash, routed through Vertex AI on the
> project linked to my GCP billing. The Phoenix tracer wraps the
> request and captures model name, prompt tokens, completion tokens,
> latency in milliseconds, and the USD cost computed from the public
> Gemini price table."

(Wait for response to appear, ~5 sec. The metrics row updates.)

### 0:35 — Show what was captured (15 sec)

Point at the metrics row. Read the actual numbers from your screen.

> "One call. Cost: about seven hundredths of a cent. p50 latency: a
> few hundred milliseconds. Input tokens, output tokens, cached
> tokens, retry count — all captured. Same OpenInference semantic
> conventions Arize Phoenix expects, so the Phoenix UI lights up out
> of the box."

(Scroll to the per-call table; the prompt and response are there.)

### 0:50 — Synthetic load to fill p50/p95 (15 sec)

Click "Simulate 25 calls".

> "Twenty-five synthetic spans so the dashboard shows what a real
> workload looks like. p50 and p95 latency now have a meaningful
> spread, total cost has a number, and a couple of retries are
> visible. None of this is fabricated at display time — it all comes
> out of the same tracer the live call used."

(Show the updated per-call table with mixed real and simulated rows.)

### 1:05 — Wrap (15 sec)

> "Twelve hundred lines of Python. Sixteen tests passing. Apache 2.0.
> The repo is on GitHub at MukundaKatta slash gemini-trace-agent. The
> tracer is a context manager. Drop it around any Gemini call and
> your agent starts telling you what it just did."

(Show README or repo URL briefly — optional.)

### 1:20 — End

Stop recording.

---

## Upload checklist

- [ ] Trim to under 100 seconds
- [ ] Export as 1080p MP4
- [ ] Upload to YouTube as **Unlisted**
- [ ] Paste title and description from `docs/youtube-description.md`
- [ ] Copy the watch URL (`https://www.youtube.com/watch?v=...`)
- [ ] Paste it into Devpost Project details → Video demo link
- [ ] Click Save & continue, then Submit

## If you want a one-cut shortcut

Run `examples/quickstart.py` in a terminal next to the dashboard — one
single terminal command produces the trace, and you have something to
show while talking even if the browser is slow to update.
