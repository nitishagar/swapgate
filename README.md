# SwapGate

[![CI](https://github.com/nitishagar/swapgate/actions/workflows/ci.yml/badge.svg)](https://github.com/nitishagar/swapgate/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/swapgate)](https://pypi.org/project/swapgate/)
[![npm](https://img.shields.io/npm/v/swapgate)](https://www.npmjs.com/package/swapgate)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

The open-source model-swap eval gate: production traces become evals, and a
candidate model must pass before you swap. Move from rented frontier APIs to
self-hosted open-weight models (Sarvam, Llama, Qwen) without silent regressions.

![Terminal demo: pip install swapgate, then swapgate compare with a regressing candidate prints baseline 0.5 candidate 0.0 gap 0.5 -> FAIL](docs/demo.gif)

```
traces → capture → build-evals → compare → swap receipt (pass/fail)
```

- **Capture** real traffic: LiteLLM callbacks, OpenTelemetry GenAI spans, sec-MCP logs.
- **Redact** before storage by default: deterministic pseudonymisation, profiles for generic and DPDP-aware Indian PII.
- **Build evals** by clustering traces; `--approve` finalises the pending suite (`compare`, MCP `compare_models`, and scheduled runs refuse pending/unapproved suites).
- **Compare** baseline vs candidate with deterministic, LLM (recorded-fixture), or typed-decision judges.
- **Ship the receipt**: swap receipt (sign with `--sign`/`--key`) + Markdown/HTML
  report; the GitHub Action fails the PR on regression.

Zero-dependency Python core (stdlib only). Apache-2.0.

## Install

```bash
pip install swapgate
# or from source:
git clone https://github.com/nitishagar/swapgate.git
cd swapgate
uv venv && uv pip install -e '.[dev]'
```

## 60-second demo (fully offline)

No repo checkout needed: the first command writes one synthetic LiteLLM trace.

```bash
mkdir -p /tmp/swapgate-demo
cat > /tmp/swapgate-demo/traces.jsonl <<'EOF'
{"id":"demo-1","model":"demo-model","messages":[{"role":"user","content":"refund policy for delayed flights"}],"response":{"choices":[{"message":{"content":"Refunds for delayed flights are processed within 7 days."}}]}}
EOF
swapgate capture --from litellm --in /tmp/swapgate-demo/traces.jsonl --out /tmp/swapgate-demo/events.jsonl
swapgate build-evals --in /tmp/swapgate-demo/events.jsonl --out /tmp/swapgate-demo/suite.json --name demo
swapgate build-evals --out /tmp/swapgate-demo/suite.json --approve
swapgate compare --suite /tmp/swapgate-demo/suite.json --baseline mock:parity --candidate mock:regress --fail-under 0.5 --out /tmp/swapgate-demo/receipt.json --report /tmp/swapgate-demo/report.md --key /tmp/swapgate-demo/demo.key
swapgate compare --suite /tmp/swapgate-demo/suite.json --baseline mock:parity --candidate mock:parity --fail-under 0.5 --out /tmp/swapgate-demo/receipt-parity.json
swapgate verify --receipt /tmp/swapgate-demo/receipt.json --key /tmp/swapgate-demo/demo.key
```

The `mock:regress` comparison exits `2` (candidate regressed; inspect
`/tmp/swapgate-demo/report.md`). The `mock:parity` comparison exits `0`. The
`--key` flag creates the signing key if missing, so the last line prints
`receipt VALID`.

## CLI

| Command | Purpose |
|---|---|
| `capture --from litellm\|otel\|secmcp --in FILE --out FILE [--redact default\|bharat\|dpdp-strict\|none] [--redact-key-env ENV]` | Ingest raw traces (redacts with `default` unless told otherwise) |
| `build-evals --in FILE --out FILE [--name NAME] [--clusters K] [--rubrics heuristic\|llm] [--rubrics-fixtures FILE] [--bharat-pack] [--approve]` | Cluster → suite (approval-gated) |
| `compare --suite FILE [--baseline SPEC] [--candidate SPEC] [--judge deterministic\|typed\|llm] [--judge-fixtures FILE] [--fail-under F] [--max-regression G] [--out FILE] [--report FILE] [--key FILE \| --sign]` | Replay + gate (exit 2 on regression) |
| `report --receipt FILE --format md\|html [--out FILE]` | Render a receipt |
| `verify --receipt FILE --key FILE` | Verify a signed receipt |
| `serve-mcp` | stdio MCP server (`compare_models`, `list_evals`) |
| `run-scheduled --schedules FILE --history DB [--force]` | Run due scheduled comparisons and append to SQLite history |
| `manifest [--out FILE] [--check]` | Generate or drift-check `mcp.json` |

Providers: `mock:parity|regress|seed-N` (offline), `openai-compat:<base-url>|<model>`
(live; key from `SWAPGATE_API_KEY`). Exit codes: 0 pass, 2 gate fail, 1 error.
See `docs/cli.html` for all flags.

## GitHub Action

The composite action lives at the repository root, so copy-paste usage works:

```yaml
- uses: nitishagar/swapgate@v0
  with:
    suite: evals/suite.json
    baseline: openai-compat:https://api.example.com/v1|baseline-model
    candidate: openai-compat:https://api.example.com/v1|candidate-model
    fail-under: '0.95'
    max-regression: '0.02'
```

The action installs the matching released `swapgate` package from PyPI, runs
`swapgate compare --sign`, appends the Markdown report to the job summary, and
uploads `swapgate-receipt.json` as the `swapgate-receipt` artifact. Outputs:
`passed` (`true`/`false`) and `receipt`. Set `SWAPGATE_API_KEY` (or the env var
named by your provider workflow) as an Actions secret for live providers.

## How it compares

SwapGate is deliberately narrow: trace-to-approved-eval-to-swap-receipt, offline
by default, with a PR gate. These are mature neighbouring tools; pick them when
their scope fits better. Claims below are from each project's own docs/README
(checked 2026-12-31).

| Tool | What its docs say it does | Use it instead when |
|---|---|---|
| **SwapGate** | LiteLLM/OTel/sec-MCP trace capture with default pseudonymisation, offline clustering into approval-gated suites, baseline-vs-candidate replay, deterministic/typed/recorded-LLM judges, signed receipts, CLI/MCP/TS SDK/Action ([docs](https://nitishagar.github.io/swapgate/)) | You want a local, zero-dependency swap gate on existing traces and a signed PR artifact. |
| **[promptfoo](https://www.promptfoo.dev/docs/intro/)** | MIT CLI and library for evaluating model responses and running red-team tests; side-by-side model comparison, assertions/metrics, CI/CD integration, sharing ([README](https://github.com/promptfoo/promptfoo/blob/main/README.md), [CI docs](https://www.promptfoo.dev/docs/integrations/ci-cd/)) | You want config-driven prompt/model sweeps, red-team vulnerability scanning, or a broad provider matrix, rather than trace capture, redaction, and an approval-gated suite from production traces. |
| **[DeepEval](https://deepeval.com/docs/getting-started)** | Apache-2.0 pytest-style LLM evaluation framework with many built-in metrics (G-Eval, RAG, hallucination, agent/tool metrics), synthetic datasets, and CI integration; production trace clustering is pointed to the optional Confident AI platform ([README](https://github.com/confident-ai/deepeval/blob/main/README.md), [license](https://github.com/confident-ai/deepeval/blob/main/LICENSE.md)) | You mainly want a Python metric library for unit-testing prompts/RAG/agents, with metric depth and pytest ergonomics outweighing a CLI swap gate or built-in trace redaction/receipts. |
| **[Inspect AI](https://inspect.aisi.org.uk/)** | MIT framework from UK AISI and Meridian Labs for frontier/agent evals: datasets, solvers, scorers, sandboxing, 200+ pre-built evals, and Inspect View ([docs intro](https://inspect.aisi.org.uk/index.html), [license](https://github.com/UKGovernmentBEIS/inspect_ai/blob/main/LICENSE)) | You need to author or run benchmark/agent evaluation suites with sandboxed tool use and Inspect's ecosystem rather than turn production traces into a regression gate. |
| **[Langfuse](https://langfuse.com/docs/evaluation/overview)** | Open-source (MIT core) LLM observability and tracing platform: capture traces, run model-based (LLM-as-a-judge), human, or custom evaluations via API/SDK, and run experiments ([eval docs](https://langfuse.com/docs/evaluation/overview), [experiments](https://langfuse.com/docs/evaluation/experiments/experiments-via-sdk), [license](https://github.com/langfuse/langfuse/blob/main/LICENSE)) | You want a self-hosted or cloud observability UI with dashboards, datasets, and team collaboration, rather than a zero-dependency local CLI and signed PR artifact. |

## Gates (automated tests)

Every gate runs offline in CI (`pytest`, no keys/network):

- **G0 unit** — ingest ×3, redact, cluster, evals, judges ×3, compare, receipt, report, Bharat pack
- **G1 CLI end-to-end** — capture→build-evals→compare on fixtures, golden receipt
- **G2 regression behaviour** — injected regression fails (exit 2), parity passes (exit 0)
- **G3 judge reliability** — deterministic fixtures + recorded LLM-judge fixtures
- **G4 receipt integrity** — genuine verifies, tampered/unsigned/wrong-key rejected
- **G5 site + packaging** — docs links, sdist/wheel install, Action metadata, TS SDK tests
- **L live** (opt-in) — `SWAPGATE_LIVE=1 pytest -m live` vs a real endpoint

```bash
ruff check .
pytest            # G0–G5 offline
python -m pytest -q tests/e2e   # with .[dev,e2e]
swapgate manifest --check
```

## Bharat pack (`--bharat-pack`)

Hinglish eval prompt templates (exported in `swapgate.bharat`), DPDP redaction
profiles (`bharat`, `dpdp-strict`: PAN, Aadhaar, UPI, +91 phones), 30-day
retention guidance, and a FREE-AI control annex for fintech audit packets.
`--bharat-pack` tags every suite case `pack:bharat-v0` and attaches the DPDP
note. See `docs/bharat-pack.html`.

## Layout

`src/swapgate/` core · `tests/` gates · `fixtures/` sample traces ·
`action.yml` GitHub Action · `packages/swapgate-js/` thin TS SDK · `docs/`
GitHub Pages site · `examples/ollama-swap/` real local-model comparison ·
`examples/sarvam-swap/` mock swap demo.

## Limits and privacy

- **Redaction is on by default** for `capture`. `--redact none` stores raw
  traces and prints a stderr warning. Profiles are regex-based: they cover the
  listed patterns (emails, IPs, API keys, generic phones; plus PAN/Aadhaar/UPI/
  +91 phones for `bharat`/`dpdp-strict`) but they miss names, postal addresses,
  and unlisted formats. Pseudonymised is not anonymous: deterministic tokens
  preserve linkability, and 6 hex characters can collide.
- The redaction key comes from `--redact-key-env NAME`, then
  `SWAPGATE_REDACT_KEY`, otherwise a per-user `~/.swapgate/redact.key` created
  with mode 0600. The same key gives the same pseudonyms across runs. A named
  env var that is unset or empty is an error (exit 1). The key is never printed.
- **Other files can hold unredacted text.** `build-evals` writes event messages
  and outputs into pending/approved suites; `compare` writes full baseline and
  candidate model outputs into receipts, and `--report` writes regressed outputs
  into Markdown/HTML; `run-scheduled` stores receipts (including outputs) in its
  SQLite history; recorded rubric/judge fixture files may contain prompts or
  outputs if you record them. Model outputs can contain PII even when prompts
  were redacted. Keep these files local, access-controlled, and short-lived.
- Heuristic rubrics need human review (the approval gate enforces this). LLM
  rubric synthesis shipped in 0.2.0 as `build-evals --rubrics llm`, with
  recorded offline fixtures (`--rubrics-fixtures`) or a live OpenAI-compatible
  provider (`SWAPGATE_BASE_URL`/`SWAPGATE_MODEL`); its output still requires
  review and approval.
- The CLI LLM judge (`--judge llm`) currently requires `--judge-fixtures`
  (recorded prompts/verdicts); there is no live judge flag.
- Mock providers prove gate mechanics, not model quality. See
  `examples/ollama-swap/` for one small real local comparison with stated
  limitations; its synthetic suite and judge checks are AI-written and not
  reviewed by a person.
- HMAC receipts are tamper-evident, not third-party-verifiable (Ed25519 is the
  documented upgrade path).

## License

Apache-2.0. See `LICENSE`.
