"""SolidCraft model for Maxwell 3-point kinematic bed mount block."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder


def build(
    pin_d: float = 3.0,
    pin_len: float = 20.0,
    pin_spacing: float = 5.5,
    screw_d: float = 5.3,
    cbore_d: float = 10.2,
    height: float = 10.0,
    with_magnet: bool = True,
    magnet_d: float = 8.0,
    magnet_h: float = 3.0,
    styled: bool = True,
) -> list[dict[str, Any]]:
    """Build 2040-mounted Maxwell kinematic bed mount for two dowel pins."""
    b = SolidCraftBuilder()
    b.add_param("pin_d", pin_d, "mm", "Steel dowel pin diameter")
    b.add_param("pin_len", pin_len, "mm", "Steel dowel pin length")
    b.add_param("pin_spacing", pin_spacing, "mm", "Center-to-center dowel pin spacing")
    b.add_param("screw_d", screw_d, "mm", "Mounting screw clearance diameter")
    b.add_param("cbore_d", cbore_d, "mm", "Mounting screw counterbore diameter")
    b.add_param("height", height, "mm", "Block height")
    b.add_param("magnet_d", magnet_d, "mm", "Embedded retention magnet diameter")
    b.add_param("magnet_h", magnet_h, "mm", "Embedded retention magnet height")

    outer_pts = [
        [-22.0, -10.0],
        [22.0, -10.0],
        [26.0, -6.0],
        [26.0, 6.0],
        [22.0, 10.0],
        [10.0, 10.0],
        [10.0, 13.0],
        [-10.0, 13.0],
        [-10.0, 10.0],
        [-22.0, 10.0],
        [-26.0, 6.0],
        [-26.0, -6.0],
    ]
    sk = b.create_sketch("XY", name="sk_kbm_outer")
    b.sketch_polygon(outer_pts, closed=True)
    b.finish_sketch()
    b.extrude(sk, distance=height, operation="new", body_name="kinematic_bed_mount")

    # 2x M5 counterbored mounting holes along 2040 T-slot
    for sx in (-1.0, 1.0):
        x = sx * 18.0
        b.cylinder(
            diameter=screw_d,
            height=height + 2.0,
            base=[x, 0.0, -1.0],
            axis="Z",
            operation="cut",
            targets=["kinematic_bed_mount"],
        )
        b.cylinder(
            diameter=cbore_d,
            height=height - 3.5,
            base=[x, 0.0, 4.5],
            axis="Z",
            operation="cut",
            targets=["kinematic_bed_mount"],
        )

    # Open top cradle exposing upper half of dowel pins + center relief groove
    b.box(13.0, 17.5, 5.0, corner=[-6.5, -7.5, 6.0], operation="cut", targets=["kinematic_bed_mount"])
    b.box(3.0, 17.5, 2.0, corner=[-1.5, -7.5, 4.5], operation="cut", targets=["kinematic_bed_mount"])

    # 2x press-fit dowel pin bores entering from outer (-Y) face
    for sx in (-1.0, 1.0):
        b.cylinder(
            diameter=pin_d + 0.1,
            height=pin_len + 1.5,
            base=[sx * (pin_spacing / 2.0), -11.0, 7.5],
            axis=[0.0, 1.0, 0.0],
            operation="cut",
            targets=["kinematic_bed_mount"],
        )

    if with_magnet:
        # Top-loaded press-fit magnet pocket under dowel-pin cradle + push-out hole
        b.cylinder(
            diameter=magnet_d + 0.15,
            height=magnet_h + 1.0,
            base=[0.0, 1.1, 6.0 - magnet_h - 0.5],
            axis="Z",
            operation="cut",
            targets=["kinematic_bed_mount"],
        )
        b.cylinder(
            diameter=2.5,
            height=height,
            base=[0.0, 1.1, -1.0],
            axis="Z",
            operation="cut",
            targets=["kinematic_bed_mount"],
        )

    if styled:
        s2 = math.sqrt(2.0)
        # 1.2 mm 45° chamfer on outer (-Y) and side (±X) top edges
        t_ch_y = Mat4.translate(0.0, -10.0, height) @ Mat4.rotate((45.0, 0.0, 0.0))
        b.extrude_t(
            t_ch_y,
            lambda bld: bld.sketch_rect_center(0.0, 0.0, 60.0, 1.2 * s2),
            distance=1.2 * s2,
            center=True,
            operation="cut",
            targets=["kinematic_bed_mount"],
        )
        for sx in (-1.0, 1.0):
            t_ch_x = Mat4.translate(sx * 26.0, 0.0, height) @ Mat4.rotate((0.0, 45.0, 0.0))
            b.extrude_t(
                t_ch_x,
                lambda bld: bld.sketch_rect_center(0.0, 0.0, 1.2 * s2, 24.0),
                distance=1.2 * s2,
                center=True,
                operation="cut",
                targets=["kinematic_bed_mount"],
            )

    b.assign_appearance(["kinematic_bed_mount"], "printed_green")
    return b.steps
