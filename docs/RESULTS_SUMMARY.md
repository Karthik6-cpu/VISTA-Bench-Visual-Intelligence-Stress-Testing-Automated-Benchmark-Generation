# Results Summary — VISTA-Bench

- **Automated Test Suite**: 31/31 passed (`py -m pytest backend/tests/ -v`)
- **Demo Pipeline (`seed=2026`)**: 17 validated questions, 17 Harbor v0.25.x packages, `76.5%` mock baseline (`MockVisionAdapter`)
- **Controlled Experiments (`benchmark_results/experiments.csv`)**: 12 conditions across 4 studies (`mock` provider, `~80%` pipeline baseline)
- **Live VLM**: `OpenAIVisionAdapter` returned `429 Too Many Requests`; no fabricated live metrics.
