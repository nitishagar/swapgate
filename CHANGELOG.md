# Changelog

All notable changes to SwapGate. Format follows Keep a Changelog; versioning is
SemVer. Release tagging is the maintainer's call.

## [Unreleased]

## [0.3.1] - 2026-12-31

### Fixed

- `capture` now redacts strings inside `TraceEvent.tool_calls` (including
  sec-MCP tool arguments) and `metadata`, in addition to `messages` and
  `output`, so tool arguments no longer bypass `--redact`.
- `swapgate compare` and the MCP `compare_models` tool now refuse pending
  (`*.pending.json`) and unapproved suites (exit 1 / JSON-RPC error), matching
  the documented human-approval gate already enforced by `run-scheduled`.
- The OpenAI-compatible provider omits the `Authorization` header when no API
  key is set, so keyless local endpoints (Ollama/vLLM) get no empty bearer
  token.

### Changed

- Version bumped to 0.3.1 (package, MCP manifest, npm SDK, Action pin, demo).
- The full SwapGate 1.0 funding plan moved to `docs/funding-plan.md`;
  `funding.json` now carries a <=500-character summary, a `milestones` list,
  and the validator-valid `inactive` plan status.
- Clarified example provenance: the `examples/ollama-swap/` suite and checks
  are synthetic, AI-written, not reviewed by a person; the checked-in
  `examples/sarvam-swap/suite.json` carries an
  `example-fixture (not human-reviewed)` approval marker with a real date.
  `examples/swap-reports/` wording now says the fixture was approved via the
  CLI example flow, not by a human.

## [0.3.0] - 2026-12-31

### Added

- Root `action.yml` so `uses: nitishagar/swapgate@v0` resolves; the action
  installs the matching released PyPI package (`swapgate==0.3.0`) instead of
  relying on caller checkout files. `action/` directory removed.
- Offline CI job builds the wheel, installs it into a clean venv outside the
  repo, runs the self-contained README 60-second demo, and asserts `mock:regress`
  exits 2 and `mock:parity` exits 0.
- README badges, demo GIF near the top, full CLI table, a "How it compares"
  section against promptfoo/DeepEval/Inspect AI/Langfuse with links, and a
  contributor guide plus issue/PR templates and Contributor Covenant.
- Real local-model example in `examples/ollama-swap/` (Ollama
  `qwen2.5:1.5b` vs `llama3.2:1b`, English/Hindi/Hinglish suite that is
  synthetic, AI-written, not reviewed by a person; receipt and report) with
  commands, hardware, date and limitations.
- `ruff check .` gate in local/CI docs (dev dependency only; core stays
  stdlib-only, now enforced for all non-stdlib absolute imports by
  `tests/test_diet.py`).

### Changed (breaking)

- **Capture redacts by default.** `--redact` choices are now
  `default|bharat|dpdp-strict|none` with default `default`; previously capture
  stored raw traces unless `--redact` was passed. `none` stores raw traces and
  prints a one-line stderr warning.
- **No public redaction key.** `redact.py` no longer ships a default key.
  `Redactor()` requires an explicit key for library callers. CLI key resolution
  order is `--redact-key-env NAME`, then `SWAPGATE_REDACT_KEY`, then a random
  per-user `~/.swapgate/redact.key` created once with mode 0600. A named env
  var that is unset or empty exits 1 without falling back; the key is never
  printed.
- India pack renamed to Bharat pack: module `swapgate.india` →
  `swapgate.bharat`, flag `--india-pack` → `--bharat-pack`, redaction
  profile `india` → `bharat`, tags/metadata `pack:india-v0` →
  `pack:bharat-v0`, docs page `india-pack.html` → `bharat-pack.html`.
  No compatibility aliases; update scripts and bookmarks.
- Hosted tier removed outright: `serve` + `teams` commands, `serve`/`teams`/
  `billing` modules, `Dockerfile` + container-smoke CI, Hosting docs page,
  `.[hosted]` extra (Stripe/Razorpay gone), and the teams/keys/webhook
  tables + `team_id` column (schema back to v1; old DBs keep working,
  extra tables ignored).

### Fixed

- MCP `SERVER_VERSION` now comes from the package version instead of a
  hardcoded string.
- CLI usage errors exit 1 (not 2, which stays reserved for gate failures).
- OpenAI-compatible provider default timeout raised to 300s and default replay
  concurrency lowered to 4 so slow local endpoints do not time out immediately;
  network/provider errors exit 1 with a clean message instead of a traceback.
- Docs corrected: LLM rubric synthesis shipped in 0.2.0 (recorded fixtures
  offline or live provider), CLI LLM judge requires `--judge-fixtures`,
  signatures are optional, `run-scheduled`/`manifest` documented, and Bharat
  pack wording no longer implies `--bharat-pack` injects templates.
- Publish workflow tag filter no longer fires on moving `v0` tags; it matches
  exact semver tags (`v[0-9]+.[0-9]+.[0-9]+`).
- Markdown report verify instructions now include the required `--key` for
  signed receipts and label unsigned receipts instead of printing an unusable
  `swapgate verify` command.

### Security

- Default-on capture redaction, per-user/env redaction keys, and explicit
  documentation of what regex profiles miss (names, addresses, unlisted
  formats), that pseudonyms are linkable and 6-hex tokens can collide, and
  which outputs can still contain unredacted text (suites, receipts, reports,
  scheduler history, recorded judge/rubric fixtures). See `SECURITY.md`.

### Migration (0.2.x → 0.3.0)

- **Raw capture:** omitting `--redact` now redacts. Pass `--redact none` to
  keep the old raw-capture behaviour (prints a warning to stderr).
- **Pseudonyms:** old pseudonyms were derived from the public built-in key and
  will not match new ones produced with your per-user/env key. Existing stored
  traces/suites keep their old tokens; new captures of the same PII produce
  different tokens, so do not mix old and new traces in one suite if you rely
  on token matching (re-capture with a backed-up key, or keep old data
  read-only). `--redact-key-env`/`SWAPGATE_REDACT_KEY` can pin a stable secret
  across runs; back up `~/.swapgate/redact.key` if you need reproducible
  pseudonyms.
- **India → Bharat and hosted removal:** update scripts from `--india-pack` /
  `swapgate.india` / profile `india` to the Bharat names; remove any use of the
  removed `serve`/`teams` commands and hosted extras.
- **GitHub Action:** use `uses: nitishagar/swapgate@v0`; the old `action/`
  subdirectory is gone (`uses: ./` for a repo checkout self-test).

## [0.2.2] - 2026-10-28

### Fixed

- npm SDK `package.json` gains the `repository` field so sigstore
  provenance attestation validates during trusted publishing.

## [0.2.1] - 2026-10-28

### Added

- README for the npm SDK (`swapgate` package page no longer renders empty).

## [0.2.0] - 2026-10-28

### Added

- Local-tracing end-to-end harness: in-process LiteLLM (`mock_response`,
  telemetry off) driving the real CLI capture→build/approve→compare→verify
  chain, plus a `Local-tracing e2e` CI job and the `.[e2e]` test extra.
- LLM-synthesised rubrics: `build-evals --rubrics llm` with recorded-fixture
  offline mode; heuristic synthesis stays the default.
- Scheduled regressions: `run-scheduled` with interval entries, single-flight
  claims, approval refusal, and an append-only SQLite run history; weekly CI
  self-test.
- Hosted tier: localhost JSON API (`serve`) with team API keys (`teams
  create`), per-team run/receipt reads, and test-mode Stripe+Razorpay webhook
  receivers (real SDKs, record-only ledger); `Dockerfile` + container smoke CI.
- sec-MCP v1 log contract (`schemas/secmcp-log-v1.json`) with a reference
  emitter and an emit→capture round-trip e2e.
- Distribution: `swapgate manifest` generating root `mcp.json` (CI drift
  check), PyPI/npm publish workflows (trusted publishing/provenance), and the
  first generated swap report (`examples/swap-reports/`, `docs/reports/`).
- Dependency-diet guard test: extras must never leak into `src/` (scoped
  `billing.py` allowlist for the `hosted` extra).

### Changed

- Markdown reports neutralize ```` ``` ```` runs inside interpolated outputs.
- `build-evals --approve` and `finalize_pending` stamp `metadata.approved`.
- Judge selection shared via `judges.get_judge` (CLI behavior unchanged).
- Docs: new Hosting page, sec-MCP contract section, Reports index.

## [0.1.0] - 2026-10-28

Initial release: capture (LiteLLM/OTel/sec-MCP), redaction profiles, offline
clustering, approval-gated eval suites, mock + OpenAI-compatible replay,
deterministic/LLM/typed judges, signed swap receipts, Markdown/HTML reports,
stdio MCP server, GitHub Action, TypeScript SDK, India pack, docs site.
