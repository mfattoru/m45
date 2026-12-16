"""SolidCraft model for Semitruck Noncannonical 36T HGX v1 worm wheel (wormwheel-hgx.scad + wormwheel.scad)."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import SolidCraftBuilder


def _wormwheel_slice_pts(
    z: float,
    wr: float,
    starts: int,
    modulus: float,
    teeth: int,
) -> list[list[float]]:
    """Return 4*teeth polygon vertices for throated helical wormwheel at axial height `z`."""
    r_pitch = modulus * teeth / 2.0  # 9.0
    r_od = (modulus * teeth + 1.5) / 2.0  # 9.75
    d_center = r_pitch + wr  # 11.92

    # Worm thread outer radius (wr + 0.765) cuts wheel root; worm root (wr - 0.38) leaves wheel tip
    r_w_outer = wr + 0.765
    r_w_inner = wr - 0.38
    r_root = d_center - math.sqrt(max(0.0, r_w_outer**2 - z**2))
    r_tip = min(r_od, d_center - math.sqrt(max(0.0, r_w_inner**2 - z**2)))

    # Helical twist angle along wheel circumference
    tan_gamma = (starts * modulus) / (2.0 * wr)
    theta_twist = (z * tan_gamma) / r_pitch

    dp = 2.0 * math.pi / teeth
    pts: list[list[float]] = []
    for i in range(teeth):
        base = i * dp + theta_twist
        for frac, rad in ((0.125, r_root), (0.250, r_tip), (0.750, r_tip), (0.875, r_root)):
            ang = base + frac * dp
            pts.append([round(rad * math.cos(ang), 6), round(rad * math.sin(ang), 6)])
    return pts


def build(
    wr: float = 2.92,
    starts: int = 2,
    modulus: float = 0.5,
    nteeth: int = 36,
    hob_extra: float = 0.1,
    tb_extra: float = 0.14,
    thickness: float = 5.0,
) -> list[dict[str, Any]]:
    """Build `semitruck_wormwheel_hgxv1` from wormwheel-hgx.scad + wormwheel.scad."""
    b = SolidCraftBuilder()
    b.add_param("wr", wr, "mm", "Worm gear pitch radius")
    b.add_param("starts", starts, "", "Worm gear starts")
    b.add_param("modulus", modulus, "mm", "Worm gear modulus")
    b.add_param("nteeth", nteeth, "", "Worm wheel tooth count")
    b.add_param("thickness", thickness, "mm", "Worm wheel blank thickness")

    body = "semitruck_wormwheel_hgxv1"

    # 1. Multi-section throated helical 36T gear via uniform-vertex solid.loft
    z_slices = [-thickness / 2.0, -thickness / 4.0, 0.0, thickness / 4.0, thickness / 2.0]
    sections = []
    for idx, z_val in enumerate(z_slices):
        sk = b.create_sketch("XY", offset=z_val, name=f"sk_ww_{idx}")
        b.sketch_polygon(_wormwheel_slice_pts(z_val, wr, starts, modulus, nteeth), closed=True)
        b.finish_sketch()
        sections.append({"sketch": sk})
    b.cmd("solid.loft", sections=sections, operation="new", body_name=body)

    # 2. Top & bottom face reliefs (hob_extra=0.1 -> z<=2.4, tb_extra=0.14 -> z>=-2.36)
    d_clear = modulus * nteeth * 2.0
    b.cylinder(
        diameter=d_clear,
        height=2.0 * hob_extra + 1.0,
        base=[0.0, 0.0, thickness / 2.0 - hob_extra],
        axis="Z",
        operation="cut",
        targets=[body],
    )
    b.cylinder(
        diameter=d_clear,
        height=2.0 * tb_extra + 1.0,
        base=[0.0, 0.0, -thickness / 2.0 + tb_extra],
        axis=[0.0, 0.0, -1.0],
        operation="cut",
        targets=[body],
    )

    # 3. HGX v1 central hub pocket, chamfered lip, and 3.7 mm through-bore
    d_hub = 7.55 + 0.15
    z_hub = thickness / 2.0 - 3.0  # -0.5
    b.cylinder(diameter=d_hub, height=10.0, base=[0.0, 0.0, z_hub], axis="Z", operation="cut", targets=[body])
    b.cone(
        diameter=d_hub,
        top_diameter=d_hub + 0.75,
        height=0.55,
        base=[0.0, 0.0, z_hub + thickness / 2.0 - hob_extra],
        axis="Z",
        operation="cut",
        targets=[body],
    )
    b.cylinder(diameter=3.7, height=20.0, base=[0.0, 0.0, -10.0], axis="Z", operation="cut", targets=[body])

    # 4. Two opposing HGX v1 drive pins at r = 9/2 + 2.9/2 = 5.95 mm
    z_pin = thickness / 2.0 - hob_extra  # 2.4
    r_pin = 9.0 / 2.0 + 2.9 / 2.0  # 5.95
    for sx in (1.0, -1.0):
        # Overlap 0.2 mm into gear body at z=2.2 -> 2.4 -> 4.4 -> 4.9
        b.cone(
            diameter=2.957,
            top_diameter=2.88,
            height=2.2,
            base=[sx * r_pin, 0.0, z_pin - 0.2],
            axis="Z",
            operation="join",
            targets=[body],
        )
        b.cone(
            diameter=2.88,
            top_diameter=1.88,
            height=0.5,
            base=[sx * r_pin, 0.0, z_pin + 2.0],
            axis="Z",
            operation="join",
            targets=[body],
        )

    b.assign_appearance([body], "printed_green")
    return b.steps
