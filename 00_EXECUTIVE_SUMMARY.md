# 00 — Executive Summary (AIsa Ignition, 2026-12-02)

**Built:** an enterprise AI-adoption intelligence engine for SignalAF on AIsa. It finds organizations hiring for AI roles outside engineering, enriches them, reads their job postings, finds AI-transformation leader titles, attaches candidate news, and scores fit with source and timestamp on every field.

**Shipped:** MCP server `signalaf-intel` (3 tools + 1 prompt), public repo https://github.com/SunrisesIllNeverSee/signalaf-aisa-intel, registered in Claude Code (user scope).

**Ran:** 253 real AIsa calls, all succeeded. The final run profiled 20 non-software organizations and found 48 AI roles outside engineering for $1.43 ($0.07 per organization). Total spend was $3.65 of $20.

**Verified:** 12 unit tests pass. Cost was read from AIsa's per-call cost header. Two organizations were spot-checked against raw responses, which surfaced a duplicate-posting bug; it was fixed under a test before the final run. News is labeled as candidate evidence.

**Open items (owner):**
1. Done: console balance $17.35, which matches the $3.65 measured.
2. Review `07_AISA_SUBMISSION.md` / shared link, then send `08_SUBMISSION_EMAIL.md`.
3. Rotate the API key: it was pasted in chat. Update it in `.env` and in the `signalaf-intel` entry of `~/.claude.json` (`claude mcp remove signalaf-intel` then re-add).

Files: `01`–`08` docs in this folder; code in `src/`; outputs in `out/`; tests in `tests/`.
