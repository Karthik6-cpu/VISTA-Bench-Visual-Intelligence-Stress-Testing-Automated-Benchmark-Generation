"""
Image Family D: Industrial Inventory Arrangement & Spatial Reasoning Generator.

Procedurally renders warehouse shelves, storage bins, and boxes with
controlled anomalies (empty_slot, misplaced_box, damaged_label).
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


class InventoryArrangementGenerator(BaseSceneGenerator):
    """Procedural generator for industrial inventory & spatial reasoning."""

    family_name = "inventory"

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
        img = Image.new("RGB", (width, height), (238, 240, 244))
        draw = ImageDraw.Draw(img, "RGBA")

        cols, rows = 4, 3
        cell_w = (width - 80) // cols
        cell_h = (height - 80) // rows

        # Draw shelf grid
        for r in range(rows + 1):
            y = 40 + r * cell_h
            draw.line([(40, y), (width - 40, y)], fill=(100, 108, 120), width=4)

        defect_choices = ["empty_slot", "misplaced_box", "damaged_label"]
        objects: List[SceneObject] = []
        idx = 0

        for r in range(rows):
            for c in range(cols):
                idx += 1
                cx = 40 + c * cell_w + cell_w // 2
                cy = 40 + r * cell_h + cell_h // 2
                is_def = float(rng.random()) < (0.20 + 0.45 * defect_density)
                defect_type = str(rng.choice(defect_choices)) if is_def else None

                bw, bh = cell_w - 28, cell_h - 24
                x1, y1 = max(0, cx - bw // 2), max(0, cy - bh // 2)
                x2, y2 = min(width - 1, cx + bw // 2), min(height - 1, cy + bh // 2)

                if defect_type == "empty_slot":
                    draw.rectangle([x1, y1, x2, y2], outline=(160, 166, 176), width=2)
                else:
                    box_color = (196, 154, 108) if defect_type != "misplaced_box" else (180, 110, 96)
                    draw.rectangle([x1, y1, x2, y2], fill=box_color, outline=(110, 82, 52), width=2)
                    label_color = (255, 255, 255) if defect_type != "damaged_label" else (220, 60, 60)
                    draw.rectangle([x1 + 8, y1 + 8, x1 + 48, y1 + 24], fill=label_color)

                obj_id = f"BIN-{idx:02d}"
                objects.append(
                    SceneObject(
                        object_id=obj_id,
                        class_name="storage_box",
                        category="defect" if is_def else "component",
                        bbox=[x1, y1, x2, y2],
                        center=[float(cx), float(cy)],
                        center_norm=[round(cx / width, 4), round(cy / height, 4)],
                        area=max(1, (x2 - x1) * (y2 - y1)),
                        visibility=1.0,
                        orientation_deg=0.0,
                        severity="medium" if is_def else "none",
                        defect_type=defect_type,
                        region=assign_region(cx, cy, width, height),
                        attributes={"shelf_row": r + 1, "shelf_col": c + 1},
                    )
                )

        scene_id = f"inventory_{seed}_{width}x{height}"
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
