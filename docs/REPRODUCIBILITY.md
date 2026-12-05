# Reproducibility Guide — VISTA-Bench

```powershell
cd C:\Users\raman\OneDrive\Documents\Desktop\cartoonization-robustness\vista-bench
py -m pip install -r requirements.txt
py -m pytest backend/tests/ -v
py vista_cli.py demo --count 2 --seed 2026
py scripts/run_experiments.py
py -m uvicorn backend.app.main:app --reload --port 8000
```
