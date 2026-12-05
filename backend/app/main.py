"""
VISTA-Bench FastAPI Backend.

Integrates procedural scene generation, visual question generation,
independent ground-truth validation, Harbor v0.25.x packaging,
controlled experiments, and model evaluation.
"""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .evaluation.evaluator import MockVisionAdapter, evaluate_dataset
from .generators.assembly import MechanicalAssemblyGenerator
from .generators.base import SceneAnnotation, SceneObject
from .generators.inventory import InventoryArrangementGenerator
from .generators.pcb import PCBInspectionGenerator
from .generators.surface import SurfaceInspectionGenerator
from .ground_truth.validator import validate_question_evidence
from .harbor.builder import build_harbor_task, validate_harbor_package
from .questions.generator import VisualQuestion, generate_questions_for_scene


ROOT_DIR = Path(__file__).resolve().parents[2]
DATASETS_DIR = ROOT_DIR / "datasets"
IMAGES_DIR = DATASETS_DIR / "images"
ANNOTATIONS_DIR = DATASETS_DIR / "annotations"
HARBOR_DIR = ROOT_DIR / "generated_tasks"
RESULTS_DIR = ROOT_DIR / "benchmark_results"
FRONTEND_FILE = ROOT_DIR / "frontend" / "index.html"

IMAGES_DIR.mkdir(parents=True, exist_ok=True)
ANNOTATIONS_DIR.mkdir(parents=True, exist_ok=True)
HARBOR_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

GENERATORS = {
    "surface": SurfaceInspectionGenerator(),
    "pcb": PCBInspectionGenerator(),
    "assembly": MechanicalAssemblyGenerator(),
    "inventory": InventoryArrangementGenerator(),
}

app = FastAPI(
    title="VISTA-Bench API",
    description="Visual Intelligence Stress-Testing & Automated Benchmark Generation",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/images", StaticFiles(directory=str(IMAGES_DIR)), name="images")


class SceneGenerateRequest(BaseModel):
    family: str = Field(default="surface", pattern="^(surface|pcb|assembly|inventory)$")
    seed: int = Field(default=2026)
    width: int = Field(default=640, ge=240, le=1920)
    height: int = Field(default=480, ge=240, le=1080)
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")
    defect_density: float = Field(default=0.5, ge=0.1, le=1.0)
    occlusion_level: float = Field(default=0.0, ge=0.0, le=0.6)


class EvaluationRunRequest(BaseModel):
    provider: str = Field(default="mock")
    model_id: str = Field(default="mock-vision-v1")
    seed: int = Field(default=2026)


def _load_annotation(path: Path) -> SceneAnnotation:
    data = json.loads(path.read_text(encoding="utf-8"))
    objs = [SceneObject(**o) for o in data.get("objects", [])]
    return SceneAnnotation(
        scene_id=data["scene_id"],
        family=data["family"],
        seed=data["seed"],
        width=data["width"],
        height=data["height"],
        difficulty=data["difficulty"],
        generator_version=data["generator_version"],
        rendering_params=data.get("rendering_params", {}),
        objects=objs,
        image_path=data.get("image_path"),
        checksum=data.get("checksum"),
    )


@app.get("/")
def serve_spa() -> FileResponse:
    if not FRONTEND_FILE.is_file():
        raise HTTPException(status_code=404, detail="Frontend index.html not found")
    return FileResponse(FRONTEND_FILE)


@app.get("/judge")
def serve_judge_mode() -> FileResponse:
    judge_file = ROOT_DIR / "frontend" / "judge.html"
    if not judge_file.is_file():
        raise HTTPException(status_code=404, detail="judge.html not found")
    return FileResponse(judge_file)


@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {"status": "ok", "service": "vista-bench", "harbor_target": "0.25.x"}


@app.get("/api/dashboard")
def dashboard() -> Dict[str, Any]:
    images = list(IMAGES_DIR.glob("*.png"))
    annotations = list(ANNOTATIONS_DIR.glob("*.json"))
    harbor_tasks = [p for p in HARBOR_DIR.iterdir() if p.is_dir()] if HARBOR_DIR.exists() else []
    exp_csv = RESULTS_DIR / "experiments.csv"
    exp_count = 0
    if exp_csv.is_file():
        with exp_csv.open(encoding="utf-8") as f:
            exp_count = max(0, sum(1 for _ in f) - 1)

    demo_report = {}
    demo_path = RESULTS_DIR / "demo_report.json"
    if demo_path.is_file():
        demo_report = json.loads(demo_path.read_text(encoding="utf-8"))

    return {
        "total_images": len(images),
        "total_annotations": len(annotations),
        "total_harbor_packages": len(harbor_tasks),
        "total_experiment_conditions": exp_count,
        "latest_evaluation": demo_report,
        "providers": get_providers()["providers"],
    }


@app.post("/api/scenes/generate")
def generate_scene(req: SceneGenerateRequest) -> Dict[str, Any]:
    gen = GENERATORS[req.family]
    ann, _ = gen.generate(
        seed=req.seed,
        width=req.width,
        height=req.height,
        difficulty=req.difficulty,
        defect_density=req.defect_density,
        occlusion_level=req.occlusion_level,
        output_dir=IMAGES_DIR,
    )
    ann_path = ANNOTATIONS_DIR / f"{ann.scene_id}.json"
    ann.save_json(ann_path)
    qs = generate_questions_for_scene(ann)
    return {
        "scene": ann.to_dict(),
        "image_url": f"/images/{ann.scene_id}.png",
        "questions": [q.to_dict() for q in qs],
    }


@app.get("/api/scenes")
def list_scenes() -> Dict[str, Any]:
    scenes = []
    for p in sorted(ANNOTATIONS_DIR.glob("*.json")):
        ann = _load_annotation(p)
        scenes.append(
            {
                "scene_id": ann.scene_id,
                "family": ann.family,
                "seed": ann.seed,
                "difficulty": ann.difficulty,
                "dimensions": f"{ann.width}x{ann.height}",
                "object_count": len(ann.objects),
                "image_url": f"/images/{ann.scene_id}.png",
                "checksum": ann.checksum,
            }
        )
    return {"scenes": scenes}


@app.get("/api/scenes/{scene_id}/annotation")
def get_scene_annotation(scene_id: str) -> Dict[str, Any]:
    p = ANNOTATIONS_DIR / f"{scene_id}.json"
    if not p.is_file():
        raise HTTPException(status_code=404, detail=f"Scene {scene_id} not found")
    return _load_annotation(p).to_dict()


@app.get("/api/validation/{scene_id}")
def validate_scene(scene_id: str) -> Dict[str, Any]:
    p = ANNOTATIONS_DIR / f"{scene_id}.json"
    if not p.is_file():
        raise HTTPException(status_code=404, detail=f"Scene {scene_id} not found")
    ann = _load_annotation(p)
    qs = generate_questions_for_scene(ann)
    results = []
    for q in qs:
        res = validate_question_evidence(ann, q)
        results.append({"question_id": res.question_id, "valid": res.valid, "errors": res.errors})
    return {"scene_id": scene_id, "checksum": ann.checksum, "results": results}


@app.get("/api/experiments")
def get_experiments() -> Dict[str, Any]:
    csv_path = RESULTS_DIR / "experiments.csv"
    rows: List[Dict[str, Any]] = []
    if csv_path.is_file():
        with csv_path.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    return {
        "note": "MOCK BASELINE / PIPELINE VALIDATION (MockVisionAdapter)",
        "rows": rows,
    }


@app.get("/api/models/providers")
def get_providers() -> Dict[str, Any]:
    return {
        "providers": [
            {"id": "mock", "name": "MockVisionAdapter (Offline)", "configured": True, "models": ["mock-vision-v1"]},
            {"id": "openai", "name": "OpenAI Vision", "configured": bool(os.getenv("OPENAI_API_KEY")), "models": ["gpt-4o", "gpt-4o-mini"]},
            {"id": "gemini", "name": "Google Gemini Vision", "configured": bool(os.getenv("GEMINI_API_KEY")), "models": ["gemini-2.5-flash", "gemini-2.5-pro"]},
        ]
    }


@app.post("/api/evaluations/run")
def run_evaluation(req: EvaluationRunRequest) -> Dict[str, Any]:
    if req.provider != "mock":
        raise HTTPException(
            status_code=400,
            detail=f"Provider '{req.provider}' requires API credentials in .env. Use 'mock' for offline evaluation.",
        )
    questions: List[VisualQuestion] = []
    image_map: Dict[str, Path] = {}
    for p in sorted(ANNOTATIONS_DIR.glob("*.json")):
        ann = _load_annotation(p)
        img_p = IMAGES_DIR / f"{ann.scene_id}.png"
        if img_p.is_file():
            image_map[ann.scene_id] = img_p
            questions.extend(generate_questions_for_scene(ann))

    adapter = MockVisionAdapter(model_id=req.model_id, seed=req.seed)
    report = evaluate_dataset(questions, image_map, adapter)
    (RESULTS_DIR / "demo_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


@app.get("/api/harbor/tasks")
def list_harbor_tasks() -> Dict[str, Any]:
    tasks = []
    if HARBOR_DIR.exists():
        for p in sorted(HARBOR_DIR.iterdir()):
            if p.is_dir():
                errs = validate_harbor_package(p)
                tasks.append(
                    {
                        "task_id": p.name,
                        "path": str(p),
                        "structure_valid": len(errs) == 0,
                        "execution_status": "PACKAGE GENERATED - EXECUTION NOT VERIFIED",
                        "errors": errs,
                    }
                )
    return {"tasks": tasks}


@app.get("/api/analytics")
def get_analytics() -> Dict[str, Any]:
    """Compute real benchmark distributions and failure records from persisted data."""
    fam_dist: Dict[str, int] = {}
    diff_dist: Dict[str, int] = {}
    qtype_dist: Dict[str, int] = {}

    for p in sorted(ANNOTATIONS_DIR.glob("*.json")):
        ann = _load_annotation(p)
        fam_dist[ann.family] = fam_dist.get(ann.family, 0) + 1
        diff_dist[ann.difficulty] = diff_dist.get(ann.difficulty, 0) + 1
        for q in generate_questions_for_scene(ann):
            qtype_dist[q.capability] = qtype_dist.get(q.capability, 0) + 1

    failures: List[Dict[str, Any]] = []
    demo_path = RESULTS_DIR / "demo_report.json"
    if demo_path.is_file():
        report = json.loads(demo_path.read_text(encoding="utf-8"))
        failures = [r for r in report.get("records", []) if not r.get("correct", True)]

    return {
        "family_distribution": fam_dist,
        "difficulty_distribution": diff_dist,
        "question_type_distribution": qtype_dist,
        "failures": failures,
    }


@app.get("/api/export/experiments.csv")
def export_experiments_csv() -> FileResponse:
    csv_path = RESULTS_DIR / "experiments.csv"
    if not csv_path.is_file():
        raise HTTPException(status_code=404, detail="experiments.csv not found")
    return FileResponse(csv_path, media_type="text/csv", filename="vista_bench_experiments.csv")
