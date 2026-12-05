"""
Automated pytest suite for VISTA-Bench.
Covers reproducibility, evidence validation, mutation testing, Harbor packaging, and evaluation.
"""

from __future__ import annotations

from pathlib import Path

from backend.app.evaluation.evaluator import MockVisionAdapter, evaluate_dataset
from backend.app.generators.pcb import PCBInspectionGenerator
from backend.app.generators.surface import SurfaceInspectionGenerator
from backend.app.ground_truth.validator import validate_question_evidence
from backend.app.harbor.builder import build_harbor_task, validate_harbor_package
from backend.app.questions.generator import generate_questions_for_scene


def test_seeded_reproducibility(tmp_path: Path) -> None:
    gen = SurfaceInspectionGenerator()
    ann1, _ = gen.generate(seed=123, output_dir=tmp_path / "run1")
    ann2, _ = gen.generate(seed=123, output_dir=tmp_path / "run2")
    ann3, _ = gen.generate(seed=456, output_dir=tmp_path / "run3")

    assert [o.object_id for o in ann1.objects] == [o.object_id for o in ann2.objects]
    assert [o.bbox for o in ann1.objects] == [o.bbox for o in ann2.objects]
    assert [o.bbox for o in ann1.objects] != [o.bbox for o in ann3.objects]


def test_evidence_validator_and_mutation_rejection(tmp_path: Path) -> None:
    gen = PCBInspectionGenerator()
    ann, _ = gen.generate(seed=77, output_dir=tmp_path)
    questions = generate_questions_for_scene(ann)
    assert len(questions) >= 3

    for q in questions:
        res = validate_question_evidence(ann, q)
        assert res.valid, f"Expected valid question, got {res.errors}"

    # Mutation test: deliberately corrupt reference_answer
    mutated = questions[0]
    mutated.reference_answer = -999
    mut_res = validate_question_evidence(ann, mutated)
    assert not mut_res.valid
    assert any("mismatch" in e.lower() for e in mut_res.errors)


def test_harbor_packaging_and_evaluation(tmp_path: Path) -> None:
    gen = SurfaceInspectionGenerator()
    ann, _ = gen.generate(seed=99, output_dir=tmp_path / "imgs")
    qs = generate_questions_for_scene(ann)

    for q in qs:
        pkg = build_harbor_task(ann, q, tmp_path / "harbor")
        errs = validate_harbor_package(pkg)
        assert not errs, f"Harbor validation errors: {errs}"
        # Ensure ground truth is not leaked in instruction.md
        inst = (pkg / "instruction.md").read_text(encoding="utf-8")
        assert "expected.json" not in inst

    adapter = MockVisionAdapter(seed=99)
    report = evaluate_dataset(qs, {ann.scene_id: Path(ann.image_path)}, adapter)
    assert report["total_questions"] == len(qs)
    assert 0.0 <= report["accuracy"] <= 1.0
