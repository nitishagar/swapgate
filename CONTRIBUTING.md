# Contributing

Thanks for helping improve SwapGate. Bug fixes, docs, tests, and small focused
features are welcome. For larger changes, open an issue first so scope and
compatibility can be agreed before code is written.

## Setup

Requirements: Python 3.10+ (3.12 used in CI), git, and Node 22 for the
TypeScript SDK. `uv` is optional but matches the commands below.

```bash
git clone https://github.com/nitishagar/swapgate.git
cd swapgate
uv venv
uv pip install -e '.[dev,e2e]'   # dev = pytest + ruff; e2e = litellm tests
npm --prefix packages/swapgate-js install --no-audit --no-fund
```

Without `uv`, use `python -m venv .venv && . .venv/bin/activate` and
`pip install -e '.[dev,e2e]'`.

## Gates

Every change must keep every gate green. All default gates run offline with no
API keys or network:

```bash
ruff check .                               # lint
pytest -q                                  # G0-G5 unit/CLI/golden/docs tests
python -m pytest -q tests/e2e              # local-tracing LiteLLM/sec-MCP e2e
npm --prefix packages/swapgate-js test     # TS SDK verifier tests
npm --prefix packages/swapgate-js run typecheck
npm --prefix packages/swapgate-js run build
swapgate manifest --check                  # mcp.json matches mcp_server.TOOLS
```

Live tests stay opt-in:

```bash
SWAPGATE_LIVE=1 SWAPGATE_BASE_URL=https://... SWAPGATE_MODEL=... \
  pytest -m live
```

Wheel/CLI smoke test (use a venv outside the repo so imports cannot come from
the checkout):

```bash
pip install build
python -m build --wheel
python -m venv /tmp/sg-wheel-env
/tmp/sg-wheel-env/bin/pip install dist/*.whl
cd /tmp && /tmp/sg-wheel-env/bin/swapgate --version
```

## Rules

- **Core stays stdlib-only.** `src/swapgate/` runtime imports must be Python
  standard library or `swapgate` itself (`requires-python >= 3.10`). This is
  enforced by `tests/test_diet.py`; do not add runtime dependencies. Test-only
  extras (`dev`, `e2e`) must never leak into `src/`.
- **Offline default path.** No network or keys in the default test path; live
  tests stay behind `SWAPGATE_LIVE=1` and `@pytest.mark.live`.
- **Tests first.** New behaviour and bug fixes need a focused test in `tests/`
  (start with a failing test). Golden changes (`tests/golden/`) must be
  deliberate and explained in the PR.
- **Never commit secrets or real trace data.** Fixtures use synthetic
  identities/pseudonyms. Do not paste real production traces, PII, or API keys
  into issues, PRs, fixtures, or recorded rubric/judge fixtures.
- **Commits carry no co-author or AI attribution trailers.** Keep commits
  focused and descriptive.
- **Breaking changes** need a `CHANGELOG.md` entry and a migration note (see
  the 0.2.x → 0.3.0 entry for the expected detail).

## PR flow

1. Fork or branch from `main` (`git checkout -b fix/short-name`).
2. Add the failing test, then the smallest change that makes it pass.
3. Update docs/CHANGELOG when flags, outputs, versions, or user-visible claims
   change.
4. Run the gates above locally and include the commands/outcomes in the PR
   description (use the PR template).
5. Keep the PR small and focused; a reviewer (or maintainer) may ask for
   changes. Do not tag, publish, or merge your own PR.
6. By participating you agree to follow `CODE_OF_CONDUCT.md`.
