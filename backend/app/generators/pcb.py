"""
Image Family B: Printed Circuit Board (PCB) Inspection Generator.

Procedurally renders top-view PCB scenes with traces, pads, resistors,
capacitors, ICs, diodes, connectors, and controlled manufacturing defects.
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


PCB_COLORS = {
    "solder_mask": (18, 86, 46),
    "trace": (34, 128, 72),
    "pad": (212, 175, 55),
    "ic_body": (30, 32, 36),
    "resistor_body": (186, 146, 98),
    "capacitor_body": (196, 132, 48),
    "diode_body": (24, 24, 28),
    "silkscreen": (236, 240, 241),
    "solder_bridge": (192, 198, 206),
}


class PCBInspectionGenerator(BaseSceneGenerator):
    """Procedural generator for top-view PCB visual inspection."""

    family_name = "pcb"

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

        img = Image.new("RGB", (width, height), PCB_COLORS["solder_mask"])
        draw = ImageDraw.Draw(img, "RGBA")

        # Draw copper traces grid
        for y in range(60, height - 40, 60):
            draw.line([(30, y), (width - 30, y)], fill=PCB_COLORS["trace"], width=3)
        for x in range(80, width - 60, 90):
            draw.line([(x, 40), (x, height - 40)], fill=PCB_COLORS["trace"], width=2)

        # Define structured grid slots for components
        cols, rows = 4, 3
        cell_w = (width - 120) // cols
        cell_h = (height - 100) // rows

        comp_types = ["resistor", "capacitor", "ic", "diode"]
        defect_choices = ["missing_component", "rotated_component", "misplaced_component", "solder_bridge"]

        objects: List[SceneObject] = []
        idx = 0
        for r in range(rows):
            for c in range(cols):
                idx += 1
                comp_type = comp_types[(r * cols + c) % len(comp_types)]
                cx = 80 + c * cell_w + cell_w // 2
                cy = 65 + r * cell_h + cell_h // 2

                is_defective = float(rng.random()) < (0.25 + 0.45 * defect_density)
                defect_type: Optional[str] = str(rng.choice(defect_choices)) if is_defective else None
                orientation = 0.0
                dx_offset, dy_offset = 0, 0

                if defect_type == "rotated_component":
                    orientation = 45.0 if comp_type != "ic" else 15.0
                elif defect_type == "misplaced_component":
                    dx_offset = int(rng.choice([-16, 16]))
                    dy_offset = int(rng.choice([-12, 12]))

                w_comp, h_comp = (46, 26) if comp_type == "ic" else (36, 16)
                px, py = cx + dx_offset, cy + dy_offset
                x1, y1 = px - w_comp // 2, py - h_comp // 2
                x2, y2 = px + w_comp // 2, py + h_comp // 2

                # Draw solder pads at expected slot
                draw.rectangle([cx - w_comp // 2 - 6, cy - 6, cx - w_comp // 2, cy + 6], fill=PCB_COLORS["pad"])
                draw.rectangle([cx + w_comp // 2, cy - 6, cx + w_comp // 2 + 6, cy + 6], fill=PCB_COLORS["pad"])

                if defect_type == "missing_component":
                    # Only empty pads + silkscreen outline
                    draw.rectangle([x1, y1, x2, y2], outline=PCB_COLORS["silkscreen"], width=1)
                else:
                    body_color = PCB_COLORS.get(f"{comp_type}_body", (40, 40, 45))
                    if orientation != 0.0:
                        # Draw rotated polygon approximation
                        draw.polygon(
                            [(x1 + 4, y1 - 4), (x2 + 4, y1 + 4), (x2 - 4, y2 + 4), (x1 - 4, y2 - 4)],
                            fill=body_color,
                            outline=PCB_COLORS["silkscreen"],
                        )
                    else:
                        draw.rectangle([x1, y1, x2, y2], fill=body_color, outline=PCB_COLORS["silkscreen"])

                if defect_type == "solder_bridge":
                    draw.ellipse([x2 - 4, y1 - 2, x2 + 10, y2 + 2], fill=PCB_COLORS["solder_bridge"])

                label = f"{comp_type[:2].upper()}-{idx:02d}"
                draw.text((cx - 14, y1 - 14), label, fill=PCB_COLORS["silkscreen"])

                objects.append(
                    SceneObject(
                        object_id=label,
                        class_name=comp_type,
                        category="defect" if is_defective else "component",
                        bbox=[max(0, x1), max(0, y1), min(width - 1, x2), min(height - 1, y2)],
                        center=[float(px), float(py)],
                        center_norm=[round(px / width, 4), round(py / height, 4)],
                        area=max(1, (x2 - x1) * (y2 - y1)),
                        visibility=1.0,
                        orientation_deg=orientation,
                        severity="high" if is_defective else "none",
                        defect_type=defect_type,
                        region=assign_region(px, py, width, height),
                        attributes={"slot": f"R{r+1}C{c+1}", "is_defective": is_defective},
                    )
                )

        scene_id = f"pcb_{seed}_{width}x{height}"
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
