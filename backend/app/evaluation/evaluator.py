"""
Model Evaluation & Failure Analysis Engine for VISTA-Bench.

Supports configurable provider adapters (OpenAI, Gemini) via environment
variables and a deterministic MockVisionAdapter for offline/CPU testing.
"""

from __future__ import annotations

import json
import os
import time
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from ..questions.generator import VisualQuestion


@dataclass
class EvaluationRecord:
    question_id: str
    capability: str
    family: str
    model_id: str
    provider: str
    reference_answer: Any
    predicted_answer: Any
    correct: bool
    coord_error_px: Optional[float]
    failure_category: str
    latency_ms: float


class ModelAdapter(ABC):
    provider: str = "base"

    def __init__(self, model_id: str) -> None:
        self.model_id = model_id

    @abstractmethod
    def predict(self, image_path: Path, prompt: str, question: VisualQuestion) -> Any:
        raise NotImplementedError


class MockVisionAdapter(ModelAdapter):
    """Deterministic mock adapter for offline testing (never presented as real)."""

    provider = "mock"

    def __init__(self, model_id: str = "mock-vision-v1", seed: int = 42) -> None:
        super().__init__(model_id)
        self.rng = np.random.default_rng(seed)

    def predict(self, image_path: Path, prompt: str, question: VisualQuestion) -> Any:
        ref = question.reference_answer
        # Simulate ~80% accuracy with realistic failure modes
        if float(self.rng.random()) < 0.80:
            return ref
        if question.answer_type == "int":
            return max(0, int(ref) + int(self.rng.choice([-1, 1])))
        if question.answer_type == "coord":
            return [round(ref[0] + 45.0, 1), round(ref[1] - 35.0, 1)]
        if question.capability == "comparative_reasoning":
            return "right" if ref == "left" else "left"
        return "unknown_defect"


def score_prediction(question: VisualQuestion, pred: Any) -> tuple[bool, Optional[float], str]:
    """Compare prediction against reference answer and classify failure."""
    ref = question.reference_answer
    if question.answer_type == "int":
        try:
            ok = int(pred) == int(ref)
            return ok, None, "none" if ok else "miscounting"
        except Exception:
            return False, None, "invalid_format"

    if question.answer_type == "coord":
        try:
            p = json.loads(pred) if isinstance(pred, str) else pred
            dist = float(((p[0] - ref[0]) ** 2 + (p[1] - ref[1]) ** 2) ** 0.5)
            ok = dist <= 25.0
            return ok, round(dist, 2), "none" if ok else "localization_error"
        except Exception:
            return False, None, "invalid_format"

    ok = str(pred).strip().lower() == str(ref).strip().lower()
    if ok:
        return True, None, "none"
    if question.capability == "comparative_reasoning":
        return False, None, "spatial_relationship_error"
    return False, None, "fine_grained_classification_error"


def evaluate_dataset(
    questions: List[VisualQuestion],
    image_map: Dict[str, Path],
    adapter: ModelAdapter,
) -> Dict[str, Any]:
    """Run evaluation over a list of VisualQuestions and aggregate metrics."""
    records: List[EvaluationRecord] = []
    for q in questions:
        t0 = time.perf_counter()
        pred = adapter.predict(image_map[q.scene_id], q.prompt, q)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        ok, err_px, fail_cat = score_prediction(q, pred)
        records.append(
            EvaluationRecord(
                question_id=q.question_id,
                capability=q.capability,
                family=q.family,
                model_id=adapter.model_id,
                provider=adapter.provider,
                reference_answer=q.reference_answer,
                predicted_answer=pred,
                correct=ok,
                coord_error_px=err_px,
                failure_category=fail_cat,
                latency_ms=latency_ms,
            )
        )

    total = len(records)
    correct = sum(1 for r in records if r.correct)
    by_cap: Dict[str, Dict[str, int]] = {}
    failures: Dict[str, int] = {}
    for r in records:
        cap = by_cap.setdefault(r.capability, {"total": 0, "correct": 0})
        cap["total"] += 1
        if r.correct:
            cap["correct"] += 1
        if r.failure_category != "none":
            failures[r.failure_category] = failures.get(r.failure_category, 0) + 1

    return {
        "model_id": adapter.model_id,
        "provider": adapter.provider,
        "total_questions": total,
        "correct": correct,
        "accuracy": round(correct / total, 4) if total else 0.0,
        "per_capability": {
            k: round(v["correct"] / v["total"], 4) for k, v in by_cap.items()
        },
        "failure_distribution": failures,
        "records": [asdict(r) for r in records],
    }


class OpenAIVisionAdapter(ModelAdapter):
    """Live OpenAI Vision adapter reading OPENAI_API_KEY from environment."""

    provider = "openai"

    def __init__(self, model_id: str = "gpt-4o-mini") -> None:
        super().__init__(model_id)
        self.api_key = os.getenv("OPENAI_API_KEY", "")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY environment variable is not set")

    def predict(self, image_path: Path, prompt: str, question: VisualQuestion) -> Any:
        import base64
        import httpx

        b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
        payload = {
            "model": self.model_id,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt + "\nRespond concisely with only the answer."},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                    ],
                }
            ],
            "max_tokens": 64,
        }
        resp = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json=payload,
            timeout=30.0,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
