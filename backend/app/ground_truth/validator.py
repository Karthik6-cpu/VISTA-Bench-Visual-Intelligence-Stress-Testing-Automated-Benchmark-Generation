"""
Independent Ground-Truth & Visual Evidence Validator for VISTA-Bench.

Validates:
A. Schema & image integrity
B. Geometry bounds (objects within [0, width) x [0, height))
C. Visibility threshold (>= 0.25)
D. Answer consistency against independent recomputation
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List

from PIL import Image

from ..generators.base import SceneAnnotation
from ..questions.generator import VisualQuestion, generate_questions_for_scene


@dataclass
class ValidationResult:
    question_id: str
    valid: bool
    errors: List[str]


def validate_question_evidence(
    annotation: SceneAnnotation, question: VisualQuestion
) -> ValidationResult:
    """Validate that a visual question is geometrically and semantically supported."""
    errors: List[str] = []

    # 1. Image integrity check if image_path is present
    if annotation.image_path:
        img_path = Path(annotation.image_path)
        if not img_path.is_file():
            errors.append(f"Image file missing: {img_path}")
        else:
            try:
                with Image.open(img_path) as im:
                    if im.size != (annotation.width, annotation.height):
                        errors.append(
                            f"Image size {im.size} != annotation {(annotation.width, annotation.height)}"
                        )
            except Exception as exc:
                errors.append(f"Corrupted image: {exc}")

    # 2. Geometry & visibility checks for evidence objects
    obj_map = {o.object_id: o for o in annotation.objects}
    for oid in question.evidence_object_ids:
        if oid not in obj_map:
            errors.append(f"Evidence object {oid} not found in annotation")
            continue
        obj = obj_map[oid]
        x1, y1, x2, y2 = obj.bbox
        if x1 < 0 or y1 < 0 or x2 >= annotation.width or y2 >= annotation.height:
            errors.append(f"Object {oid} bbox {obj.bbox} out of bounds")
        if obj.visibility < 0.25:
            errors.append(f"Object {oid} visibility {obj.visibility} below 0.25 threshold")

    # 3. Independent answer recomputation check
    recomputed = {q.question_id: q.reference_answer for q in generate_questions_for_scene(annotation)}
    if question.question_id not in recomputed:
        errors.append("Question could not be independently reproduced")
    elif recomputed[question.question_id] != question.reference_answer:
        errors.append(
            f"Reference answer mismatch: {question.reference_answer} != {recomputed[question.question_id]}"
        )

    return ValidationResult(
        question_id=question.question_id,
        valid=len(errors) == 0,
        errors=errors,
    )
