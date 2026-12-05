# Final Submission Manifest — VISTA-Bench

## 1. Included Contents
- `backend/` — FastAPI server, 4 procedural generators (`surface`, `pcb`, `assembly`, `inventory`), question factory, independent ground-truth validator, Harbor v0.25.x packager, model evaluation engine, and `31/31` passing `pytest` suite
- `frontend/index.html` — Single-page research dashboard
- `docs/` — All 7 submission documents (`FINAL_PROJECT_REPORT.md`, `PRESENTATION.md`, `DEMO_SCRIPT.md`, `ARCHITECTURE.md`, `REPRODUCIBILITY.md`, `SUBMISSION_CHECKLIST.md`, `RESULTS_SUMMARY.md`)
- `generated_tasks/` — 17 structurally validated Harbor v0.25.x task packages
- `datasets/images/` & `datasets/annotations/` — Generated PNGs and SHA-256 verified annotations
- `benchmark_results/` — `experiments.csv`, `experiments_summary.json`, `demo_report.json`
- `RELEASE_READINESS_REPORT.md`, `FINAL_VALIDATION_REPORT.md`, `HARBOR_COMPATIBILITY_REPORT.md`, `HARBOR_EXECUTION_REPORT.md`, `REAL_VLM_EVALUATION_REPORT.md`, `MODEL_COMPARISON_REPORT.md`
- `provenance.json`, `requirements.txt`, `.env.example`, `.gitignore`, `README.md`, `vista_cli.py`

## 2. Excluded for Security & Cleanliness
- `.env`, API keys, `__pycache__/`, `.pytest_cache/`, `*.pyc`, `*.db`

## 3. Verification & Pending External Dependencies
- **Tests**: `31/31` passed (`py -m pytest backend/tests/ -v`)
- **Pending External Dependencies**: Harbor container execution (Docker/Harbor CLI not installed on host) and live VLM evaluation (OpenAI `429 Too Many Requests`, Gemini key not set).
