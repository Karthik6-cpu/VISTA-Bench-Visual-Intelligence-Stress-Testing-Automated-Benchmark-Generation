# VISTA-Bench — 5-Minute Live Demonstration Script

- **0:00–1:00 | Provenance & Problem**: Show `provenance.json` (`pallets/click@08b803cf32ceb2ae6a772c62d5da42757a897d44`).
- **1:00–2:00 | Automated Tests**: Run `py -m pytest backend/tests/ -v` (31/31 passing).
- **2:00–3:00 | Live SPA Dashboard**: Start `py -m uvicorn backend.app.main:app --reload --port 8000` and open `http://127.0.0.1:8000`.
- **3:00–4:00 | Scene Studio**: Generate a `surface` or `pcb` scene live and inspect generated questions + reference answers.
- **4:00–5:00 | Experiments & Harbor**: Show `Experiment Lab` (`experiments.csv`) and `Harbor Task Manager` (17 validated packages).
