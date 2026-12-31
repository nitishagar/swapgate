# Ollama swap example (real local models)

One real, no-mock comparison of two small open-weight models served locally by
Ollama through SwapGate's OpenAI-compatible provider. It is an integration
example and a sanity check of the CLI, not a benchmark.

## Run metadata

- Date: 2026-12-31 (UTC)
- SwapGate: 0.3.0
- Ollama: 0.40.11, `http://localhost:11434/v1`
- Baseline model: `qwen2.5:1.5b` (Ollama id `65ec06548149`, 986 MB)
- Candidate model: `llama3.2:1b` (Ollama id `baf6a787fdff`, 1.3 GB)
- Hardware: Linux x86_64, Intel Core i5-7260U (2 cores / 4 threads),
  15 GiB RAM, CPU-only (Intel Iris Plus 640 integrated graphics, no CUDA GPU)
- Suite: 12 cases, synthetic, AI-written, not reviewed by a person
  (4 English, 4 Hindi Devanagari, 4 Hinglish); no real user data or real PII.
  Placeholder `<PAN_a1b2c3>` is a made-up pseudonym token.
- Judge: `deterministic` (regex/length/JSON key checks; synthetic, AI-written,
  not reviewed by a person)
- Gate flags: `--fail-under 0.5 --max-regression 0.1`
- Receipt: `receipt.json` (unsigned, `signature_scheme: "none"`); report:
  `report.md`
- Run took about 4 minutes 29 seconds wall-clock on this CPU.

## Commands

```bash
swapgate compare --suite examples/ollama-swap/suite.json \
  --baseline 'openai-compat:http://localhost:11434/v1|qwen2.5:1.5b' \
  --candidate 'openai-compat:http://localhost:11434/v1|llama3.2:1b' \
  --judge deterministic --fail-under 0.5 --max-regression 0.1 \
  --out examples/ollama-swap/receipt.json \
  --report examples/ollama-swap/report.md
```

Result: exit `0` (PASS). Baseline pass rate **0.5** (6/12), candidate pass
rate **0.75** (9/12), regression gap **-0.25** (candidate scored higher on
these lexical checks).

Per-case result: both passed `en-baggage`, `en-refund-delay`,
`en-refund-seven-days`, `hi-full-refund`, `hinglish-insurance-appeal`, and
`hinglish-refund-days`; both failed `en-json-order`, `hi-json-order`, and
`hinglish-gst-reply`; the candidate passed `hi-lost-baggage`,
`hi-refund-delay`, and `hinglish-upi-complaint`, where the baseline failed.

## Honest limitations

- **Small n, one run:** 12 cases, a single non-deterministic generation pass per
  model, no repeats or confidence intervals. The 0.75 vs 0.5 difference is one
  to three cases.
- **Lexical judge:** the deterministic judge checks substrings, regexes, length,
  and `json.loads` keys. It does not measure correctness or fluency. For
  example, `en-json-order` failed for both models only because they wrapped
  valid JSON in Markdown fences; `hinglish-insurance-appeal` passed on outputs
  that included refusals or odd text because the required words appeared.
- **Weak models:** 1-1.5B quantized models produced garbled Hindi/Hinglish in
  several cases. These results say nothing about larger Llama, Qwen, or Sarvam
  models and are not a model recommendation.
- **No live judge or human audit:** no LLM judge, no human scoring, no cost or
  latency comparison was recorded (the receipt stores pass rates and outputs
  only).
- **Synthetic data only:** prompts and judge checks are synthetic, AI-written,
  not reviewed by a person; there is no production trace capture, redaction, or
  rubric-synthesis step in this example. See the README 60-second demo for the
  offline capture/approve/compare path.
- **Local environment:** CPU-only Ollama with default sampling settings; a
  different Ollama version/quantization/hardware could produce different
  answers.
