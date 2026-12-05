# VISTA-Bench: Visual Intelligence Stress-Testing & Automated Benchmark Generation

> *"Beyond Seeing: Measuring What Vision Models Truly Understand."*

## Abstract
VISTA-Bench is a reproducible, CPU-friendly Visual Task Factory for Industrial Visual Quality Assurance. It procedurally generates synthetic industrial scenes across four families (`surface`, `pcb`, `assembly`, `inventory`), synthesizes five visual reasoning question types, independently validates ground truth from pre-render `SceneAnnotation` metadata, and packages tasks into Harbor v0.25.x containers.

## Problem Statement & Motivation
Frontier multimodal models often appear accurate on natural-image benchmarks yet fail on subtle industrial defects, occlusion, and spatial reasoning. Existing benchmarks rarely separate scene generation from ground-truth calculation or package tasks in reproducible sandboxes.

## System Methodology
1. **Four Synthetic Image Families**: `surface`, `pcb`, `assembly`, `inventory` (NumPy + Pillow, deterministic seeds).
2. **Question Generation**: `object_counting`, `fine_grained_classification`, `comparative_reasoning`, `visual_localization`, `absence_detection`.
3. **Independent Ground-Truth Validation**: Recomputes answers from `SceneAnnotation` and rejects out-of-bounds, low-visibility (`< 0.25`), or mutated ground truth.
4. **Harbor v0.25.x Integration**: Packages `task.toml`, leak-free `instruction.md`, `environment/Dockerfile` (pinned to `pallets/click@08b803cf32ceb2ae6a772c62d5da42757a897d44`), `solution/solve.sh`, and `tests/test.sh`.

## Experimental & Verification Results
- **Automated Tests**: `py -m pytest backend/tests/ -v` — **31/31 passed**.
- **Mock Pipeline Validation**: `MockVisionAdapter` achieved `76.5%` on 17 demo questions and `~80%` across 12 controlled experiment conditions (`benchmark_results/experiments.csv`).
- **Live VLM Evaluation**: `OpenAIVisionAdapter` wired and tested; live call returned `429 Too Many Requests`.
- **Harbor Execution**: 17 packages structurally validated; container execution blocked by missing Docker/Harbor CLI on host.
