# VISTA-Bench: Technical Submission & 5-Minute Live Demo Script

## 1. Technical Architecture
- **Procedural Scene Engine** (`backend/app/generators/`): Deterministic NumPy + Pillow rendering for Manufacturing Surface Inspection (`surface.py`) and PCB Inspection (`pcb.py`), recording exact bounding boxes, centers, visibility, and SHA-256 checksums before rendering.
- **Visual Question Engine** (`backend/app/questions/generator.py`): Synthesizes 5 reasoning capabilities (`object_counting`, `fine_grained_classification`, `comparative_reasoning`, `visual_localization`, `absence_detection`).
- **Independent Ground-Truth & Evidence Validator** (`backend/app/ground_truth/validator.py`): Verifies image integrity, bounding-box bounds, visibility >= 0.25, and deterministic recomputation.
- **Harbor v0.25.x Packager** (`backend/app/harbor/builder.py`): Emits `task.toml`, leak-free `instruction.md`, `environment/Dockerfile` (pinned to `pallets/click@08b803cf32ceb2ae6a772c62d5da42757a897d44`), `solution/solve.sh`, and `tests/test.sh` (`/logs/verifier/reward.txt`).

## 2. Limitations
- Live frontier VLM API evaluations require `OPENAI_API_KEY` or `GEMINI_API_KEY`; offline runs use `MockVisionAdapter` (explicitly labeled `provider: "mock"`).
- Docker/Harbor CLI execution requires Docker Desktop installed on the host.

## 3. Five-Minute Live Demonstration Script
1. **Minute 1 — Problem & Provenance**: Show `provenance.json` (`pallets/click` pinned at `08b803cf32ceb2ae6a772c62d5da42757a897d44`).
2. **Minute 2 — Automated Test Suite**: Run `py -m pytest backend/tests/ -v` (27/27 passing, including mutation rejection).
3. **Minute 3 — End-to-End Pipeline**: Run `py vista_cli.py demo --count 2 --seed 2026` (generates 17 validated questions & 17 Harbor v0.25.x packages).
4. **Minute 4 — Controlled Experiments**: Run `py scripts/run_experiments.py` and inspect `benchmark_results/experiments.csv`.
5. **Minute 5 — Research Dashboard**: Open `frontend/index.html` to showcase synthetic scenes, metrics, and Harbor packaging.
