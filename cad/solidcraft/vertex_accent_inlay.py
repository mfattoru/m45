"""SolidCraft model for printable accent inlay plate fitting vertex front spine pockets."""

from __future__ import annotations

from typing import Any

from cad.solidcraft.common import SolidCraftBuilder


def build(
    clearance: float = 0.25,
    thickness: float = 1.5,
) -> list[dict[str, Any]]:
    """Build 45°-beveled accent inlay plate matching vertex.py front spine pocket.

    Pocket in vertex.py tapers from 12.8x22.8 mm (at y=28.4) to 16.0x26.0 mm (at y=30.0)
    over 1.6 mm depth. With 0.25 mm per-side clearance (0.5 mm total width/height),
    inlay sits slightly recessed (0.1 mm) for a clean flush-to-subflush press/glue fit.
    """
    b = SolidCraftBuilder()
    b.add_param("clearance", clearance, "mm", "Per-side XY fit clearance")
    b.add_param("thickness", thickness, "mm", "Inlay plate thickness")

    w_bot = 12.8 - 2.0 * clearance
    h_bot = 22.8 - 2.0 * clearance
    w_top = w_bot + 2.0 * thickness
    h_top = h_bot + 2.0 * thickness

    sk_bot = b.create_sketch("XY", offset=0.0, name="sk_inlay_bot")
    b.sketch_rect_center(0.0, 0.0, w_bot, h_bot)
    b.finish_sketch()

    sk_top = b.create_sketch("XY", offset=thickness, name="sk_inlay_top")
    b.sketch_rect_center(0.0, 0.0, w_top, h_top)
    b.finish_sketch()

    b.cmd(
        "solid.loft",
        sections=[{"sketch": sk_bot}, {"sketch": sk_top}],
        operation="new",
        body_name="vertex_accent_inlay",
    )
    b.assign_appearance(["vertex_accent_inlay"], "printed_green")
    return b.steps
