# VISTA-Bench — Final Validation Report

## 1. Tested Functionality
- **4 Scene Families**: `surface`, `pcb`, `assembly`, `inventory`
- **Question Families**: `object_counting`, `fine_grained_classification`, `comparative_reasoning`, `visual_localization`, `absence_detection`
- **Ground-Truth Independence**: Reference answers are computed deterministically from `SceneAnnotation` metadata; `instruction.md` contains zero ground-truth leakage.
- **API & Persistence**: FastAPI endpoints (`/api/health`, `/api/dashboard`, `/api/scenes/generate`, `/api/scenes`, `/api/validation/{scene_id}`, `/api/experiments`, `/api/models/providers`, `/api/evaluations/run`, `/api/harbor/tasks`) verified via `TestClient`.

## 2. Test Results
- `py -m pytest backend/tests/ -v`: **31/31 passed**
- All 4 scene families generated PNGs in `datasets/images/` (`surface_2026_640x480.png`, `pcb_2026_640x480.png`, `assembly_2026_640x480.png`, `inventory_2026_640x480.png`) and passed evidence validation.

## 3. Bugs Fixed
- No regressions found during final validation; all 31 tests pass cleanly.

## 4. Remaining Limitations / Blockers
- **Harbor Container Execution**: `harbor` CLI and `docker` are not installed on this Windows host.
- **Live VLM Evaluation**: `OPENAI_API_KEY` and `GEMINI_API_KEY` are not configured in `.env`.

## 5. Exact Reproduction Commands
```powershell
cd C:\Users\raman\OneDrive\Documents\Desktop\cartoonization-robustness\vista-bench
py -m pytest backend/tests/ -v
py vista_cli.py demo --count 2 --seed 2026
py -m uvicorn backend.app.main:app --reload --port 8000
```
