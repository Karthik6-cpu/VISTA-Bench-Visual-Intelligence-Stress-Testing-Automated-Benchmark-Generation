"""
Image Family C: Mechanical Assembly Verification Generator.

Procedurally renders mechanical assemblies (gears, bolts, washers, nuts,
brackets) with controlled defects (missing_bolt, reversed_gear, misplaced_washer).
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

from .base import (
    GENERATOR_VERSION,
    BaseSceneGenerator,
    SceneAnnotation,
    SceneObject,
    assign_region,
)


class MechanicalAssemblyGenerator(BaseSceneGenerator):
    """Procedural generator for mechanical assembly verification."""

    family_name = "assembly"

    def generate(
        self,
        seed: int,
        width: int = 640,
        height: int = 480,
        difficulty: str = "medium",
        defect_density: float = 0.5,
        occlusion_level: float = 0.0,
        output_dir: Optional[Path] = None,
    ) -> Tuple[SceneAnnotation, Image.Image]:
        rng = np.random.default_rng(seed)
        img = Image.new("RGB", (width, height), (218, 222, 228))
        draw = ImageDraw.Draw(img, "RGBA")

        # Draw mounting plate
        draw.rectangle([40, 40, width - 40, height - 40], fill=(165, 172, 182), outline=(90, 96, 106), width=3)

        part_types = ["gear", "bolt", "washer", "bracket"]
        defect_choices = ["missing_bolt", "reversed_gear", "misplaced_washer"]
        objects: List[SceneObject] = []

        cols, rows = 3, 2
        cell_w = (width - 120) // cols
        cell_h = (height - 120) // rows
        idx = 0

        for r in range(rows):
            for c in range(cols):
                idx += 1
                part = part_types[(r * cols + c) % len(part_types)]
                cx = 90 + c * cell_w + cell_w // 2
                cy = 80 + r * cell_h + cell_h // 2
                is_def = float(rng.random()) < (0.25 + 0.45 * defect_density)
                defect_type = str(rng.choice(defect_choices)) if is_def else None

                radius = 28 if part == "gear" else 18
                x1, y1 = max(0, cx - radius), max(0, cy - radius)
                x2, y2 = min(width - 1, cx + radius), min(height - 1, cy + radius)

                if defect_type == "missing_bolt":
                    draw.ellipse([x1, y1, x2, y2], outline=(70, 74, 82), width=2)
                else:
                    color = (110, 118, 128) if part != "gear" else (88, 94, 104)
                    draw.ellipse([x1, y1, x2, y2], fill=color, outline=(40, 44, 52), width=2)
                    if defect_type == "reversed_gear":
                        draw.line([(x1, y1), (x2, y2)], fill=(200, 60, 60), width=3)

                obj_id = f"ASM-{idx:02d}"
                draw.text((x1, max(0, y1 - 14)), obj_id, fill=(30, 34, 40))

                objects.append(
                    SceneObject(
                        object_id=obj_id,
                        class_name=part,
                        category="defect" if is_def else "component",
                        bbox=[x1, y1, x2, y2],
                        center=[float(cx), float(cy)],
                        center_norm=[round(cx / width, 4), round(cy / height, 4)],
                        area=max(1, (x2 - x1) * (y2 - y1)),
                        visibility=1.0,
                        orientation_deg=180.0 if defect_type == "reversed_gear" else 0.0,
                        severity="high" if is_def else "none",
                        defect_type=defect_type,
                        region=assign_region(cx, cy, width, height),
                        attributes={"slot": f"A{r+1}{c+1}"},
                    )
                )

        scene_id = f"assembly_{seed}_{width}x{height}"
        annotation = SceneAnnotation(
            scene_id=scene_id,
            family=self.family_name,
            seed=seed,
            width=width,
            height=height,
            difficulty=difficulty,
            generator_version=GENERATOR_VERSION,
            rendering_params={"cols": cols, "rows": rows, "defect_density": defect_density},
            objects=objects,
        )

        if output_dir is not None:
            output_dir.mkdir(parents=True, exist_ok=True)
            img_path = output_dir / f"{scene_id}.png"
            img.save(img_path)
            annotation.image_path = str(img_path)

        return annotation, img
