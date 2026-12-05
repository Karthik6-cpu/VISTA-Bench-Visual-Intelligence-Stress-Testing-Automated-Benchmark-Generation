# Feature Enhancement Report — VISTA-Bench

1. **Features Already Present**: 4 scene families (`surface`, `pcb`, `assembly`, `inventory`), 5 question families, independent ground-truth & mutation validator, 17 Harbor v0.25.x packages, `MockVisionAdapter`, `OpenAIVisionAdapter`, FastAPI + SPA dashboard.
2. **New Features Implemented**:
   - `GET /api/analytics` in `backend/app/main.py` (real family, difficulty, question-type distributions + failure records from `demo_report.json`).
   - `GET /api/export/experiments.csv` in `backend/app/main.py` (direct CSV download).
3. **Files Changed**: `backend/app/main.py`, `backend/tests/test_api.py`.
4. **Tests Added**: `test_analytics_and_csv_export` in `backend/tests/test_api.py`.
5. **Final Test Results**: `py -m pytest backend/tests/ -v` — **32/32 passed**.
6. **Remaining Limitations**: Docker/Harbor CLI not installed on host; OpenAI returned `429 Too Many Requests`; Gemini key not set.
