# Agent Bricks — reusable building blocks for AI agents

A collection of small, single-purpose, production-tested building blocks ("bricks")
for AI agent workflows. Each brick was extracted from a real running agent fleet:
it does one job, has a written spec (`BRICK.md`), a smoke test record (`SMOKE.md`
where applicable), and no hidden dependencies on the rest of the system.

## Bricks in this repo

| Brick | What it does |
|---|---|
| `x-read` | Read X (Twitter) posts, long-form Articles and threads in full — pooled protocol reader with fallbacks, built for agents that need the complete text, not a summary. |
| `yt-course-pipeline` | Turn a YouTube course into reusable assets: transcript capture with dual verification, summaries, ledgers, and derivative content (articles, posts, SOPs, Q&A cards). |
| `frame-extract` | Extract representative frames from video for visual inspection by multimodal agents. |
| `grok-video-read` | Read and analyze X videos through a pooled Grok channel, with prompts and a self-test. |
| `pack-review` | Whitelist zip assembly + secret scan on the FINAL artifact body, with positive-control verification — the pre-release gate that has caught real credential leaks. |

## Design rules

- One brick, one job. If a workflow needs three things, it composes three bricks.
- Every brick ships its spec (`BRICK.md`): inputs, outputs, acceptance criteria, known pitfalls.
- Bricks are plain files and scripts — copy one folder and it works, no framework lock-in.
- Anything that touches credentials is scanned before it leaves the building
  (see `pack-review` — we use it on ourselves).

## Status

Actively maintained: these bricks run daily in a live multi-agent fleet and are
updated when real operations expose a flaw. New bricks are added as recurring
manual workflows get standardized.

## License

MIT
