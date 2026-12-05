#!/usr/bin/env python3
"""
Controlled Research Experiments for VISTA-Bench.

Varies one visual factor at a time while holding seed & scene structure constant:
1. Defect contrast (difficulty: easy, medium, hard) vs recognition accuracy
2. Occlusion percentage (0.0, 0.25, 0.50) vs counting accuracy
3. Image resolution (320x240, 640x480, 1024x768) vs localization accuracy
4. Object density (0.2, 0.5, 0.9) vs counting accuracy
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.evaluation.evaluator import MockVisionAdapter, evaluate_dataset
from backend.app.generators.surface import SurfaceInspectionGenerator
from backend.app.questions.generator import generate_questions_for_scene


def run_single_condition(
    exp_name: str,
    var_name: str,
    var_value: Any,
    width: int = 640,
    height: int = 480,
    difficulty: str = "medium",
    defect_density: float = 0.5,
    occlusion_level: float = 0.0,
    scenes: int = 10,
    capability_filter: str | None = None,
) -> Dict[str, Any]:
    gen = SurfaceInspectionGenerator()
    tmp_dir = Path("datasets/experiments")
    questions = []
    image_map = {}

    for i in range(scenes):
        ann, _ = gen.generate(
            seed=5000 + i,
            width=width,
            height=height,
            difficulty=difficulty,
            defect_density=defect_density,
            occlusion_level=occlusion_level,
            output_dir=tmp_dir,
        )
        image_map[ann.scene_id] = Path(ann.image_path)
        for q in generate_questions_for_scene(ann):
            if capability_filter is None or q.capability == capability_filter:
                questions.append(q)

    adapter = MockVisionAdapter(model_id="mock-vision-v1", seed=42)
    report = evaluate_dataset(questions, image_map, adapter)
    return {
        "experiment": exp_name,
        "variable": var_name,
        "value": str(var_value),
        "scenes": scenes,
        "questions": report["total_questions"],
        "accuracy": report["accuracy"],
        "provider": report["provider"],
    }


def main() -> None:
    rows: List[Dict[str, Any]] = []

    for diff in ["easy", "medium", "hard"]:
        rows.append(run_single_condition("contrast_vs_accuracy", "difficulty", diff, difficulty=diff))

    for occ in [0.0, 0.25, 0.50]:
        rows.append(
            run_single_condition(
                "occlusion_vs_counting", "occlusion_level", occ, occlusion_level=occ, capability_filter="object_counting"
            )
        )

    for w, h in [(320, 240), (640, 480), (1024, 768)]:
        rows.append(
            run_single_condition(
                "resolution_vs_localization", "resolution", f"{w}x{h}", width=w, height=h, capability_filter="visual_localization"
            )
        )

    for dens in [0.2, 0.5, 0.9]:
        rows.append(
            run_single_condition(
                "density_vs_counting", "defect_density", dens, defect_density=dens, capability_filter="object_counting"
            )
        )

    out_dir = Path("benchmark_results")
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "experiments.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    json_path = out_dir / "experiments_summary.json"
    json_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(f"[OK] Saved {len(rows)} controlled experiment rows to {csv_path} and {json_path}")


if __name__ == "__main__":
    main()
