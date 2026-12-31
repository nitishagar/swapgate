# SwapGate 1.0 funding plan (9 months)

Requesting one-time funding of INR 250,000 for nine months of development, starting when funding begins. SwapGate is still an early project, and I have been developing it in my spare time. The published examples mostly use mock providers because I have not been able to fund regular live testing.

Budget: INR 190,000 for my part-time development and maintenance work; INR 45,000 for model API usage during live tests and the public benchmark; INR 15,000 for workshop and community costs.

Milestone 1 (months 1–2): Release v1 of the CLI and GitHub Action. Resume development, review open issues, stabilize the CLI commands and file formats, and publish migration notes from 0.2. Test installation on Linux, macOS and Windows, then release SwapGate 1.0 on PyPI together with a matching GitHub Action release. Include an offline quick-start check in CI.

Milestone 2 (months 3–5): Improve trace importers and add providers. Extend the existing LiteLLM and OpenTelemetry importers to support standard OTLP JSON exports, streaming-response traces and multi-turn conversations. Add provider presets and separate credentials per model, and test them live with Sarvam and with Llama and Qwen served locally through Ollama.

Milestone 3 (months 6–7): Publish a public model-swap regression benchmark. Publish a benchmark built from synthetic and hand-written traces, including English, Hindi and Hinglish cases and MCP tool-use cases. Include the test data, scripts and results comparing at least three models, with notes on cost and limitations. Do not publish private user data.

Milestone 4 (months 8–9): Write tutorials and run an Indian community workshop. Publish written tutorials and a short recorded walkthrough covering tracing, redaction, building tests and adding the GitHub Action. Offer a hands-on workshop or talk to a Python or open-source community group in India, and publish the workshop material in the repository.

Community: I will do at least one community activity each quarter. In the first quarter I will post a release and planning update on relevant community forums; in the second I will write about moving an application to open-weight models; in the third I will share the benchmark and hold or propose the workshop or talk.

After the funding period: SwapGate will remain under the Apache-2.0 license. I plan to keep maintaining it, with continued support from GitHub Sponsors and, if useful, follow-up funding.
