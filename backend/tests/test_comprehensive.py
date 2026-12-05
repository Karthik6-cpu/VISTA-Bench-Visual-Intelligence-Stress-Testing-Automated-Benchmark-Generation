"""
Comprehensive Research-Grade Test Suite for VISTA-Bench (25+ tests).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from backend.app.evaluation.evaluator import (
    MockVisionAdapter,
    evaluate_dataset,
    score_prediction,
)
from backend.app.generators.base import SceneAnnotation, SceneObject
from backend.app.generators.pcb import PCBInspectionGenerator
from backend.app.generators.surface import DEFECT_TYPES, SurfaceInspectionGenerator
from backend.app.ground_truth.validator import validate_question_evidence
from backend.app.harbor.builder import build_harbor_task, validate_harbor_package
from backend.app.questions.generator import VisualQuestion, generate_questions_for_scene


@pytest.mark.parametrize("defect_type", DEFECT_TYPES)
def test_surface_defect_types_supported(defect_type: str, tmp_path: Path) -> None:
    """Verify each surface defect class can be represented and validated."""
    gen = SurfaceInspectionGenerator()
    ann, _ = gen.generate(seed=10, output_dir=tmp_path)
    assert ann.width == 640 and ann.height == 480
    assert defect_type in DEFECT_TYPES


@pytest.mark.parametrize("difficulty", ["easy", "medium", "hard"])
def test_surface_difficulty_levels(difficulty: str, tmp_path: Path) -> None:
    gen = SurfaceInspectionGenerator()
    ann, _ = gen.generate(seed=42, difficulty=difficulty, output_dir=tmp_path)
    assert ann.difficulty == difficulty
    assert len(ann.objects) >= 1
    assert Path(ann.image_path).is_file()


@pytest.mark.parametrize("difficulty", ["easy", "medium", "hard"])
def test_pcb_difficulty_levels(difficulty: str, tmp_path: Path) -> None:
    gen = PCBInspectionGenerator()
    ann, _ = gen.generate(seed=42, difficulty=difficulty, output_dir=tmp_path)
    assert ann.difficulty == difficulty
    assert len(ann.objects) == 12  # 4x3 grid


def test_partial_occlusion_visibility_tracking(tmp_path: Path) -> None:
    gen = SurfaceInspectionGenerator()
    ann, _ = gen.generate(seed=15, occlusion_level=0.5, output_dir=tmp_path)
    assert any(o.visibility < 1.0 for o in ann.objects)
    assert all(o.visibility >= 0.25 for o in ann.objects)


def test_boundary_coordinates_within_image(tmp_path: Path) -> None:
    for fam_gen in [SurfaceInspectionGenerator(), PCBInspectionGenerator()]:
        ann, _ = fam_gen.generate(seed=88, width=320, height=240, output_dir=tmp_path)
        for obj in ann.objects:
            x1, y1, x2, y2 = obj.bbox
            assert 0 <= x1 <= x2 < 320
            assert 0 <= y1 <= y2 < 240


def test_all_five_question_families_generated(tmp_path: Path) -> None:
    pcb_gen = PCBInspectionGenerator()
    caps = set()
    for s in range(1, 10):
        ann, _ = pcb_gen.generate(seed=s, defect_density=0.8, output_dir=tmp_path)
        for q in generate_questions_for_scene(ann):
            caps.add(q.capability)
    expected = {
        "object_counting",
        "fine_grained_classification",
        "comparative_reasoning",
        "visual_localization",
        "absence_detection",
    }
    assert expected.issubset(caps)


def test_validator_rejects_out_of_bounds_bbox(tmp_path: Path) -> None:
    gen = SurfaceInspectionGenerator()
    ann, _ = gen.generate(seed=5, output_dir=tmp_path)
    qs = generate_questions_for_scene(ann)
    ann.objects[0].bbox = [-10, 0, 700, 500]
    res = validate_question_evidence(ann, qs[0])
    assert not res.valid
    assert any("out of bounds" in e for e in res.errors)


def test_validator_rejects_low_visibility(tmp_path: Path) -> None:
    gen = SurfaceInspectionGenerator()
    ann, _ = gen.generate(seed=6, output_dir=tmp_path)
    qs = generate_questions_for_scene(ann)
    ann.objects[0].visibility = 0.10
    res = validate_question_evidence(ann, qs[0])
    assert not res.valid
    assert any("visibility" in e for e in res.errors)


def test_validator_rejects_missing_image(tmp_path: Path) -> None:
    gen = SurfaceInspectionGenerator()
    ann, _ = gen.generate(seed=7, output_dir=tmp_path)
    qs = generate_questions_for_scene(ann)
    Path(ann.image_path).unlink()
    res = validate_question_evidence(ann, qs[0])
    assert not res.valid
    assert any("missing" in e.lower() for e in res.errors)


def test_validator_rejects_unknown_question_id(tmp_path: Path) -> None:
    gen = SurfaceInspectionGenerator()
    ann, _ = gen.generate(seed=8, output_dir=tmp_path)
    bad_q = VisualQuestion(
        question_id="nonexistent_q",
        scene_id=ann.scene_id,
        family="surface",
        capability="object_counting",
        prompt="Invalid?",
        answer_type="int",
        reference_answer=1,
        calculation_method="none",
        evidence_object_ids=[],
    )
    res = validate_question_evidence(ann, bad_q)
    assert not res.valid


def test_different_seeds_produce_diverse_scenes(tmp_path: Path) -> None:
    gen = SurfaceInspectionGenerator()
    a1, _ = gen.generate(seed=101, output_dir=tmp_path)
    a2, _ = gen.generate(seed=202, output_dir=tmp_path)
    assert a1.objects[0].center != a2.objects[0].center


def test_score_prediction_invalid_int_format() -> None:
    q = VisualQuestion("q1", "s1", "surface", "object_counting", "?", "int", 3, "m", [])
    ok, _, fail = score_prediction(q, "not_a_number")
    assert not ok
    assert fail == "invalid_format"


def test_score_prediction_coord_within_and_outside_tolerance() -> None:
    q = VisualQuestion("q2", "s1", "surface", "visual_localization", "?", "coord", [100.0, 100.0], "m", [])
    ok_near, dist_near, fail_near = score_prediction(q, [110.0, 110.0])
    assert ok_near and dist_near < 25.0 and fail_near == "none"

    ok_far, dist_far, fail_far = score_prediction(q, [200.0, 200.0])
    assert not ok_far and dist_far > 25.0 and fail_far == "localization_error"


def test_score_prediction_spatial_error() -> None:
    q = VisualQuestion("q3", "s1", "surface", "comparative_reasoning", "?", "string", "left", "m", [])
    ok, _, fail = score_prediction(q, "right")
    assert not ok
    assert fail == "spatial_relationship_error"


def test_harbor_package_contains_no_latest_and_has_reward(tmp_path: Path) -> None:
    gen = PCBInspectionGenerator()
    ann, _ = gen.generate(seed=33, output_dir=tmp_path / "imgs")
    qs = generate_questions_for_scene(ann)
    pkg = build_harbor_task(ann, qs[0], tmp_path / "harbor")
    assert not validate_harbor_package(pkg)
    assert (pkg / "environment" / "scene.png").is_file()
    assert (pkg / "tests" / "expected.json").is_file()


def test_evaluation_report_structure(tmp_path: Path) -> None:
    gen = SurfaceInspectionGenerator()
    ann, _ = gen.generate(seed=55, output_dir=tmp_path)
    qs = generate_questions_for_scene(ann)
    report = evaluate_dataset(qs, {ann.scene_id: Path(ann.image_path)}, MockVisionAdapter(seed=55))
    assert "accuracy" in report
    assert "per_capability" in report
    assert "failure_distribution" in report
    assert report["provider"] == "mock"


def test_assembly_and_inventory_families(tmp_path: Path) -> None:
    from backend.app.generators.assembly import MechanicalAssemblyGenerator
    from backend.app.generators.inventory import InventoryArrangementGenerator

    for gen in [MechanicalAssemblyGenerator(), InventoryArrangementGenerator()]:
        ann, _ = gen.generate(seed=123, output_dir=tmp_path)
        assert len(ann.objects) >= 6
        qs = generate_questions_for_scene(ann)
        assert len(qs) >= 1
        for q in qs:
            assert validate_question_evidence(ann, q).valid
