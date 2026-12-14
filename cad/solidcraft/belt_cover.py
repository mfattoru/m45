"""SolidCraft model for motion/belt_cover.scad."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import SolidCraftBuilder, hexagon_points


def build(pld: float = 0.254) -> list[dict[str, Any]]:
    b = SolidCraftBuilder()
    b.add_param("pld", pld, "mm", "Pitch line distance")

    belt_x = 10.0 - 20.0 / math.pi + pld
    pts = [
        [belt_x + 2.626, 11.0 - 6.35],
        [belt_x + 2.626, -11.0 + 6.35],
        [0.4, 0.0],
        [0.4, -10.0 - 7.0],
        [0.4, 24.0 - 7.0],
        [7.6, -10.0 - 7.0],
        [7.6, 24.0 - 7.0],
    ]

    # Base plate with 7 through-holes
    # OpenSCAD: translate([-2.9, -17-14/2]) offset(r=1) offset(r=-1) square([14, 2*17+14])
    # Center: (-2.9 + 7, -24 + 24) = (4.1, 0.0), width=14, height=48, corner r=1
    sk_base = b.create_sketch("XY", name="belt_cover_base")
    b.sketch_rounded_rect(w=14.0, h=48.0, r=1.0, cx=4.1, cy=0.0)
    for px, py in pts:
        b.sketch_circle([px, py], diameter=2.9)
    b.finish_sketch()

    b.extrude(sk_base, distance=4.4, operation="new", body_name="belt_cover")

    # Hex nut traps from z = 4.4 - 2.2 = 2.2 upward
    sk_hex = b.create_sketch("XY", offset=2.2, name="belt_cover_hex_traps")
    for px, py in pts:
        b.sketch_polygon(hexagon_points(w=5.0, rot_deg=30.0, cx=px, cy=py), closed=True)
    b.finish_sketch()

    b.extrude(sk_hex, distance=2.5, operation="cut", targets=["belt_cover"])
    b.assign_appearance(["belt_cover"], "printed_purple")
    return b.steps
