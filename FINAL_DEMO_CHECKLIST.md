# Final Demo Checklist — VISTA-Bench

- [x] `GET /api/health` -> `200 OK`
- [x] `GET /api/analytics` -> `200 OK`
- [x] `GET /api/export/experiments.csv` -> `200 OK`
- [x] `py -m pytest backend/tests/ -v` -> **32/32 passed**
- [x] No `.env` or API keys in `VISTA_BENCH_FINAL_SUBMISSION/`
- [x] `py -m uvicorn backend.app.main:app --reload --port 8000` -> `http://127.0.0.1:8000`
