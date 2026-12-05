"""
Base classes and structured scene representation for VISTA-Bench.

Coordinate convention:
- Origin: top-left pixel (0, 0)
- X increases to the right [0, width)
- Y increases downward [0, height)
- Bounding box format: [x1, y1, x2, y2] in pixels
"""

from __future__ import annotations

import hashlib
import json
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


GENERATOR_VERSION = "1.0.0"


@dataclass
class SceneObject:
    """A single object or defect in a synthetic industrial scene."""

    object_id: str
    class_name: str
    category: str  # e.g., "defect" or "component"
    bbox: List[int]  # [x1, y1, x2, y2]
    center: List[float]  # [cx, cy] in pixels
    center_norm: List[float]  # [cx_norm, cy_norm] in [0, 1]
    area: int
    visibility: float = 1.0  # 0.0 (fully occluded) to 1.0 (fully visible)
    orientation_deg: float = 0.0
    severity: str = "none"  # none, low, medium, high
    defect_type: Optional[str] = None
    region: str = "center"  # left, right, top-left, top-right, bottom-left, bottom-right
    attributes: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SceneAnnotation:
    """Complete structured ground-truth representation of a generated scene."""

    scene_id: str
    family: str
    seed: int
    width: int
    height: int
    difficulty: str
    generator_version: str
    rendering_params: Dict[str, Any]
    objects: List[SceneObject]
    image_path: Optional[str] = None
    checksum: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def save_json(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.to_dict(), indent=2, sort_keys=True)
        self.checksum = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        payload_with_sum = json.dumps(self.to_dict(), indent=2, sort_keys=True)
        path.write_text(payload_with_sum, encoding="utf-8")


def assign_region(cx: float, cy: float, width: int, height: int) -> str:
    """Assign deterministic quadrant/region label."""
    horiz = "left" if cx < width / 2 else "right"
    vert = "top" if cy < height / 2 else "bottom"
    return f"{vert}-{horiz}"


class BaseSceneGenerator(ABC):
    """Abstract base class for all VISTA-Bench procedural scene generators."""

    family_name: str = "base"

    @abstractmethod
    def generate(
        self,
        seed: int,
        width: int = 640,
        height: int = 480,
        difficulty: str = "medium",
        defect_density: float = 0.5,
        occlusion_level: float = 0.0,
        output_dir: Optional[Path] = None,
    ) -> Tuple[SceneAnnotation, Any]:
        """Generate a synthetic scene and return (SceneAnnotation, PIL.Image)."""
        raise NotImplementedError
