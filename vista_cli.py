#!/usr/bin/env python3
"""
VISTA-Bench CLI (built with Click).

Commands:
  generate      Generate synthetic industrial scenes and annotations
  harbor-build  Package validated tasks into Harbor v0.25.x format
  evaluate      Evaluate a model adapter on generated visual tasks
  demo          Run the complete end-to-end VISTA-Bench pipeline
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import click

from backend.app.evaluation.evaluator import MockVisionAdapter, evaluate_dataset
from backend.app.generators.pcb import PCBInspectionGenerator
from backend.app.generators.surface import SurfaceInspectionGenerator
from backend.app.ground_truth.validator import validate_question_evidence
from backend.app.harbor.builder import build_harbor_task, validate_harbor_package
from backend.app.questions.generator import VisualQuestion, generate_questions_for_scene


GENERATORS = {
    "surface": SurfaceInspectionGenerator(),
    "pcb": PCBInspectionGenerator(),
}


@click.group()
def vista() -> None:
    """VISTA-Bench: Visual Intelligence Stress-Testing & Automated Benchmark Generation."""


@vista.command()
@click.option("--family", type=click.Choice(["surface", "pcb", "all"]), default="all")
@click.option("--count", type=int, default=2, help="Scenes per family.")
@click.option("--seed", type=int, default=100, help="Starting random seed.")
@click.option("--difficulty", type=click.Choice(["easy", "medium", "hard"]), default="medium")
@click.option("--output", type=Path, default=Path("datasets"), help="Output dataset directory.")
def generate(family: str, count: int, seed: int, difficulty: str, output: Path) -> None:
    """Generate synthetic scenes, annotations, and validated visual questions."""
    families = ["surface", "pcb"] if family == "all" else [family]
    img_dir = output / "images"
    ann_dir = output / "annotations"
    tasks_dir = output / "tasks"
    tasks_dir.mkdir(parents=True, exist_ok=True)

    all_questions: List[Dict] = []
    for fam in families:
        gen = GENERATORS[fam]
        for i in range(count):
            s = seed + i
            ann, _ = gen.generate(seed=s, difficulty=difficulty, output_dir=img_dir)
            ann.save_json(ann_dir / f"{ann.scene_id}.json")
            qs = generate_questions_for_scene(ann)
            for q in qs:
                res = validate_question_evidence(ann, q)
                if res.valid:
                    all_questions.append(q.to_dict())
                else:
                    click.echo(f"[WARN] Rejected {q.question_id}: {res.errors}")

    q_path = tasks_dir / "questions.json"
    q_path.write_text(json.dumps(all_questions, indent=2), encoding="utf-8")
    click.echo(f"[OK] Generated {len(all_questions)} validated questions -> {q_path}")


@vista.command()
@click.option("--count", type=int, default=2, help="Scenes per family for demo.")
@click.option("--seed", type=int, default=2026, help="Base random seed.")
def demo(count: int, seed: int) -> None:
    """Run the complete end-to-end VISTA-Bench pipeline."""
    img_dir = Path("datasets/images")
    ann_dir = Path("datasets/annotations")
    harbor_dir = Path("generated_tasks")
    results_dir = Path("benchmark_results")
    results_dir.mkdir(parents=True, exist_ok=True)

    validated_questions: List[VisualQuestion] = []
    image_map: Dict[str, Path] = {}
    harbor_count = 0

    for fam, gen in GENERATORS.items():
        for i in range(count):
            ann, _ = gen.generate(seed=seed + i, difficulty="medium", output_dir=img_dir)
            ann.save_json(ann_dir / f"{ann.scene_id}.json")
            image_map[ann.scene_id] = Path(ann.image_path)

            for q in generate_questions_for_scene(ann):
                vres = validate_question_evidence(ann, q)
                if vres.valid:
                    validated_questions.append(q)
                    pkg = build_harbor_task(ann, q, harbor_dir)
                    herrs = validate_harbor_package(pkg)
                    if not herrs:
                        harbor_count += 1

    adapter = MockVisionAdapter(model_id="mock-vision-v1", seed=seed)
    report = evaluate_dataset(validated_questions, image_map, adapter)
    report_path = results_dir / "demo_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    click.echo(f"[OK] Validated questions: {len(validated_questions)}")
    click.echo(f"[OK] Harbor v0.25.x packages: {harbor_count}")
    click.echo(f"[OK] Mock accuracy: {report['accuracy'] * 100:.1f}% -> {report_path}")


if __name__ == "__main__":
    vista()
