# VISTA-Bench: Visual Intelligence Stress-Testing & Automated Benchmark Generation

> **Innodata AI Hackathon — Track 2: Visual Task Factory**  
> *"Beyond Seeing: Measuring What Vision Models Truly Understand."*

## Overview
VISTA-Bench is a reproducible, CPU-friendly Visual Task Factory that:
1. Procedurally generates industrial inspection scenes (**Surface Defect Inspection** and **PCB Inspection**) with exact, seeded ground-truth annotations.
2. Synthesizes multi-capability visual reasoning questions (**Object Counting**, **Fine-Grained Classification**, **Comparative Reasoning**, **Visual Localization**, **Absence Detection**).
3. Independently validates visual evidence and ground truth (including mutation-based negative testing).
4. Packages every validated task into **Harbor v0.25.x** containerized task directories.
5. Evaluates multimodal models with a provider-independent adapter interface and failure taxonomy.

## Provenance
- **Upstream Repository**: `https://github.com/pallets/click.git`
- **Branch**: `main`
- **Verified Baseline Commit**: `08b803cf32ceb2ae6a772c62d5da42757a897d44` (preserved in `upstream/click/`)

## Quick Start
```powershell
cd vista-bench
py -m pip install -r requirements.txt
py -m pytest backend/tests/test_vista_bench.py -v
py vista_cli.py demo --count 2 --seed 2026
start frontend/index.html
```

## Published Repository & Live Demo
- **GitHub Repository**: https://github.com/Karthik6-cpu/VISTA-Bench-Visual-Intelligence-Stress-Testing-Automated-Benchmark-Generation
- **Judge Mode (Local)**: `http://127.0.0.1:8000/judge`
- **Research Dashboard (Local)**: `http://127.0.0.1:8000/`

## Live Online Deployment (Render)
- **Live Research Dashboard**: https://vista-bench.onrender.com
- **Live Judge Mode**: https://vista-bench.onrender.com/judge

## Local Startup & Test Commands (Windows)
```powershell
git clone https://github.com/Karthik6-cpu/VISTA-Bench-Visual-Intelligence-Stress-Testing-Automated-Benchmark-Generation.git
cd VISTA-Bench-Visual-Intelligence-Stress-Testing-Automated-Benchmark-Generation
py -m pip install -r requirements.txt
py -m pytest backend/tests/ -v
py -m uvicorn backend.app.main:app --reload --port 8000
```
- **Local Research Dashboard**: `http://127.0.0.1:8000/`
- **Local Judge Mode**: `http://127.0.0.1:8000/judge`
