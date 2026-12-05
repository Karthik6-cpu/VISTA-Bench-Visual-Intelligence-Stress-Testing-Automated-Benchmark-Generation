"""
Visual Question Generation Engine for VISTA-Bench.

Generates deterministic, unambiguous visual reasoning questions across
multiple capabilities directly from structured SceneAnnotation metadata.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List

from ..generators.base import SceneAnnotation, SceneObject


@dataclass
class VisualQuestion:
    """A single visual reasoning question with independent ground truth."""

    question_id: str
    scene_id: str
    family: str
    capability: str
    prompt: str
    answer_type: str  # int, string, coord, list
    reference_answer: Any
    calculation_method: str
    evidence_object_ids: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _visible_defects(annotation: SceneAnnotation, min_visibility: float = 0.25) -> List[SceneObject]:
    return [
        obj
        for obj in annotation.objects
        if obj.category == "defect" and obj.visibility >= min_visibility
    ]


def generate_questions_for_scene(annotation: SceneAnnotation) -> List[VisualQuestion]:
    """Generate a suite of validated visual questions for a scene."""
    questions: List[VisualQuestion] = []
    defects = _visible_defects(annotation)

    # 1. Object Counting
    questions.append(
        VisualQuestion(
            question_id=f"{annotation.scene_id}_q_count",
            scene_id=annotation.scene_id,
            family=annotation.family,
            capability="object_counting",
            prompt=(
                "How many visible defective items are present in this industrial inspection image? "
                "Respond with a single integer."
            ),
            answer_type="int",
            reference_answer=len(defects),
            calculation_method="count(category=='defect' and visibility>=0.25)",
            evidence_object_ids=[d.object_id for d in defects],
        )
    )

    # 2. Fine-Grained Classification
    if defects:
        defect_types = sorted({d.defect_type for d in defects if d.defect_type})
        questions.append(
            VisualQuestion(
                question_id=f"{annotation.scene_id}_q_class",
                scene_id=annotation.scene_id,
                family=annotation.family,
                capability="fine_grained_classification",
                prompt=(
                    "List all distinct defect types visible in this image, sorted alphabetically "
                    "and separated by commas."
                ),
                answer_type="string",
                reference_answer=", ".join(defect_types),
                calculation_method="sorted(unique(defect_type))",
                evidence_object_ids=[d.object_id for d in defects],
            )
        )

    # 3. Comparative Reasoning (Left vs Right)
    left_count = sum(1 for d in defects if "left" in d.region)
    right_count = sum(1 for d in defects if "right" in d.region)
    if left_count != right_count:
        winner = "left" if left_count > right_count else "right"
        questions.append(
            VisualQuestion(
                question_id=f"{annotation.scene_id}_q_compare",
                scene_id=annotation.scene_id,
                family=annotation.family,
                capability="comparative_reasoning",
                prompt=(
                    "Which horizontal half of the image (left or right) contains more defects? "
                    "Respond with 'left' or 'right'."
                ),
                answer_type="string",
                reference_answer=winner,
                calculation_method="argmax(left_defects, right_defects)",
                evidence_object_ids=[d.object_id for d in defects],
            )
        )

    # 4. Visual Localization (Largest Defect)
    if defects:
        largest = max(defects, key=lambda d: d.area)
        questions.append(
            VisualQuestion(
                question_id=f"{annotation.scene_id}_q_loc",
                scene_id=annotation.scene_id,
                family=annotation.family,
                capability="visual_localization",
                prompt=(
                    "Identify the approximate center pixel coordinates [x, y] of the largest "
                    "visible defect in the image."
                ),
                answer_type="coord",
                reference_answer=[round(largest.center[0], 1), round(largest.center[1], 1)],
                calculation_method="center_of_argmax_area(defects)",
                evidence_object_ids=[largest.object_id],
            )
        )

    # 5. Absence Detection (PCB missing components)
    if annotation.family == "pcb":
        missing = sorted(
            d.object_id for d in defects if d.defect_type == "missing_component"
        )
        if missing:
            questions.append(
                VisualQuestion(
                    question_id=f"{annotation.scene_id}_q_missing",
                    scene_id=annotation.scene_id,
                    family=annotation.family,
                    capability="absence_detection",
                    prompt=(
                        "Which component labels have empty solder pads (missing components)? "
                        "List them sorted alphabetically, separated by commas."
                    ),
                    answer_type="string",
                    reference_answer=", ".join(missing),
                    calculation_method="sorted(object_id where defect_type=='missing_component')",
                    evidence_object_ids=missing,
                )
            )

    return questions
