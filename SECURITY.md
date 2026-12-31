# Security and privacy

SwapGate handles production LLM traces, which routinely contain personal data.

- `swapgate capture` redacts by default (`--redact default`); `--redact none`
  warns on stderr and stores raw traces. Regex profiles miss names, postal
  addresses, and unlisted formats. Pseudonymised is not anonymous: tokens are
  deterministic and the 6-hex suffix can collide.
- The redaction key resolves from `--redact-key-env NAME`,
  `SWAPGATE_REDACT_KEY`, or `~/.swapgate/redact.key` (created once with mode
  0600). The key is never printed. A named env var that is unset or empty is an
  error (exit 1).
- What can still hold unredacted text: pending/approved suites written by
  `build-evals` (messages and outputs), receipts written by `compare` (all
  model outputs), Markdown/HTML reports (regressed outputs), the scheduled-run
  SQLite history (receipts with outputs), and any recorded rubric/judge fixture
  file you create. Model outputs can contain PII even when prompts were
  redacted. Keep these local, access-controlled, and short-lived; apply your
  retention policy.
- Receipt keys (`~/.swapgate/key`, mode 0600) never leave your machine. HMAC
  receipts are tamper-evident, not third-party-verifiable.

To report a vulnerability or code-of-conduct incident, use a private GitHub
report (Security -> Report a vulnerability, or the repository's private
maintainer contact). Do not file public issues with exploit details or real
trace data.
