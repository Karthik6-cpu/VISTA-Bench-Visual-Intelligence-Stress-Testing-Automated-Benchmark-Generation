"""
Image Family A: Manufacturing Surface Inspection Generator.

Procedurally renders metallic, ceramic, and coated industrial surfaces
with hairline cracks, scratches, dents, corrosion patches, and pitting.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .base import (
    GENERATOR_VERSION,
    BaseSceneGenerator,
    SceneAnnotation,
    SceneObject,
    assign_region,
)


SURFACE_MATERIALS = {
    "brushed_steel": (175, 180, 188),
    "anodized_aluminum": (140, 148, 158),
    "ceramic_white": (222, 220, 214),
    "coated_dark": (78, 84, 94),
}

DEFECT_TYPES = ["hairline_crack", "scratch", "dent", "corrosion_patch", "pitting"]


class SurfaceInspectionGenerator(BaseSceneGenerator):
    """Procedural generator for industrial surface defect inspection."""

    family_name = "surface"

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
        material = str(rng.choice(list(SURFACE_MATERIALS.keys())))
        base_rgb = np.array(SURFACE_MATERIALS[material], dtype=np.float32)

        # Create brushed / textured industrial background
        arr = np.zeros((height, width, 3), dtype=np.float32)
        arr[:, :] = base_rgb

        # Directional brushed texture + subtle illumination gradient
        row_streak = rng.normal(0, 6.0, size=(height, 1, 1))
        fine_noise = rng.normal(0, 4.5 if difficulty != "hard" else 8.0, size=(height, width, 1))
        x_grad = np.linspace(-14, 14, width).reshape(1, width, 1)
        arr = np.clip(arr + row_streak + fine_noise + x_grad, 0, 255).astype(np.uint8)

        img = Image.fromarray(arr, mode="RGB")
        draw = ImageDraw.Draw(img, "RGBA")

        # Determine defect count based on density and difficulty
        base_count = {"easy": 3, "medium": 5, "hard": 8}.get(difficulty, 5)
        num_defects = max(1, int(round(base_count * (0.5 + defect_density))))

        contrast_alpha = {"easy": 220, "medium": 175, "hard": 120}.get(difficulty, 175)
        objects: List[SceneObject] = []

        margin = 36
        for idx in range(num_defects):
            defect_type = str(rng.choice(DEFECT_TYPES))
            cx = int(rng.integers(margin, width - margin))
            cy = int(rng.integers(margin, height - margin))
            obj_id = f"DEF-{idx + 1:02d}"

            if defect_type == "hairline_crack":
                length = int(rng.integers(35, 95))
                angle = float(rng.uniform(0, np.pi))
                pts = []
                px, py = float(cx - length / 2 * np.cos(angle)), float(cy - length / 2 * np.sin(angle))
                steps = 6
                for s in range(steps + 1):
                    t = s / steps
                    jx = px + t * length * np.cos(angle) + float(rng.uniform(-4, 4))
                    jy = py + t * length * np.sin(angle) + float(rng.uniform(-4, 4))
                    pts.append((int(np.clip(jx, 2, width - 3)), int(np.clip(jy, 2, height - 3))))
                draw.line(pts, fill=(32, 30, 34, contrast_alpha), width=2)
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                x1, y1, x2, y2 = min(xs) - 3, min(ys) - 3, max(xs) + 3, max(ys) + 3

            elif defect_type == "scratch":
                length = int(rng.integers(40, 110))
                angle = float(rng.uniform(-0.8, 0.8))
                dx, dy = int(length / 2 * np.cos(angle)), int(length / 2 * np.sin(angle))
                p1 = (max(2, cx - dx), max(2, cy - dy))
                p2 = (min(width - 3, cx + dx), min(height - 3, cy + dy))
                draw.line([p1, p2], fill=(240, 244, 248, contrast_alpha), width=2)
                x1, y1 = min(p1[0], p2[0]) - 2, min(p1[1], p2[1]) - 2
                x2, y2 = max(p1[0], p2[0]) + 2, max(p1[1], p2[1]) + 2

            elif defect_type == "dent":
                rx, ry = int(rng.integers(14, 28)), int(rng.integers(12, 24))
                x1, y1, x2, y2 = cx - rx, cy - ry, cx + rx, cy + ry
                draw.ellipse([x1, y1, x2, y2], fill=(60, 62, 68, int(contrast_alpha * 0.65)), outline=(195, 198, 204, 150))

            elif defect_type == "corrosion_patch":
                rx, ry = int(rng.integers(18, 36)), int(rng.integers(15, 30))
                x1, y1, x2, y2 = cx - rx, cy - ry, cx + rx, cy + ry
                draw.ellipse([x1, y1, x2, y2], fill=(138, 74, 38, int(contrast_alpha * 0.75)))
                for _ in range(8):
                    sx = int(rng.integers(x1 + 3, max(x1 + 4, x2 - 3)))
                    sy = int(rng.integers(y1 + 3, max(y1 + 4, y2 - 3)))
                    draw.ellipse([sx - 3, sy - 3, sx + 3, sy + 3], fill=(96, 48, 24, contrast_alpha))

            else:  # pitting
                r = int(rng.integers(10, 18))
                x1, y1, x2, y2 = cx - r, cy - r, cx + r, cy + r
                for _ in range(6):
                    px = int(rng.integers(x1, max(x1 + 1, x2)))
                    py = int(rng.integers(y1, max(y1 + 1, y2)))
                    draw.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(28, 30, 34, contrast_alpha))

            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(width - 1, x2), min(height - 1, y2)
            area = max(1, (x2 - x1) * (y2 - y1))
            obj_cx = (x1 + x2) / 2.0
            obj_cy = (y1 + y2) / 2.0
            severity = "high" if area > 1200 else ("medium" if area > 400 else "low")

            objects.append(
                SceneObject(
                    object_id=obj_id,
                    class_name=defect_type,
                    category="defect",
                    bbox=[x1, y1, x2, y2],
                    center=[round(obj_cx, 2), round(obj_cy, 2)],
                    center_norm=[round(obj_cx / width, 4), round(obj_cy / height, 4)],
                    area=area,
                    visibility=1.0,
                    orientation_deg=0.0,
                    severity=severity,
                    defect_type=defect_type,
                    region=assign_region(obj_cx, obj_cy, width, height),
                    attributes={"material": material},
                )
            )

        # Optional partial occlusion bar
        if occlusion_level > 0.05 and objects:
            target = objects[0]
            bx1, by1, bx2, by2 = target.bbox
            occ_x2 = bx1 + int((bx2 - bx1) * min(0.6, occlusion_level))
            draw.rectangle([bx1, by1, occ_x2, by2], fill=(45, 48, 54, 235))
            target.visibility = round(max(0.4, 1.0 - min(0.6, occlusion_level)), 2)

        if difficulty == "hard":
            img = img.filter(ImageFilter.GaussianBlur(radius=0.6))

        scene_id = f"surface_{seed}_{width}x{height}"
        annotation = SceneAnnotation(
            scene_id=scene_id,
            family=self.family_name,
            seed=seed,
            width=width,
            height=height,
            difficulty=difficulty,
            generator_version=GENERATOR_VERSION,
            rendering_params={
                "material": material,
                "defect_density": defect_density,
                "occlusion_level": occlusion_level,
            },
            objects=objects,
        )

        if output_dir is not None:
            output_dir.mkdir(parents=True, exist_ok=True)
            img_path = output_dir / f"{scene_id}.png"
            img.save(img_path)
            annotation.image_path = str(img_path)

        return annotation, img
