# Harbor v0.25.x Compatibility Report — VISTA-Bench

## 1. Inspected Packages
- **Total Generated Packages**: 17 (`generated_tasks/`)
- **Target Specification**: Harbor v0.25.x
- **Upstream Baseline**: `pallets/click` @ `08b803cf32ceb2ae6a772c62d5da42757a897d44`

## 2. Structural & Schema Audit
Every generated package conforms to:
- `task.toml`: `version = "1.0"`, `[metadata]`, `[verifier]`, `[agent]`, `[environment]`
- `instruction.md`: Leak-free visual question + `/app/scene.png` + `/app/answer.txt`
- `environment/Dockerfile`: `python:3.11-slim`, pinned `git checkout 08b803cf32ceb2ae6a772c62d5da42757a897d44`, `COPY scene.png /app/scene.png`
- `solution/solve.sh`: Writes verified reference answer to `/app/answer.txt`
- `tests/test.sh` & `tests/test_outputs.py`: Evaluates `/app/answer.txt` against `/tests/expected.json` and writes `1` or `0` to `/logs/verifier/reward.txt`
