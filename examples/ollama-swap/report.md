# Swap receipt: PASS

Suite `ollama-local-support` v0.1.0 — 12 cases, judge `deterministic`.

- Baseline: `openai-compat:http://localhost:11434/v1|qwen2.5:1.5b` pass rate **0.5**
- Candidate: `openai-compat:http://localhost:11434/v1|llama3.2:1b` pass rate **0.75**
- Regression gap: **-0.25** (floor `0.5`, max gap `0.1`)
- Issued: 2026-12-31T07:38:26.204699+00:00
- Content hash: ``

## Cases

| case | baseline | candidate | regressed |
|---|---|---|---|
| `en-baggage` | pass | pass | no |
| `en-json-order` | fail | fail | no |
| `en-refund-delay` | pass | pass | no |
| `en-refund-seven-days` | pass | pass | no |
| `hi-full-refund` | pass | pass | no |
| `hi-json-order` | fail | fail | no |
| `hi-lost-baggage` | fail | pass | no |
| `hi-refund-delay` | fail | pass | no |
| `hinglish-gst-reply` | fail | fail | no |
| `hinglish-insurance-appeal` | pass | pass | no |
| `hinglish-refund-days` | pass | pass | no |
| `hinglish-upi-complaint` | fail | pass | no |

_Verify: `swapgate verify --receipt receipt.json` (none)_
