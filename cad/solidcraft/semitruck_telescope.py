"""SolidCraft models for Semitruck Prime telescoping coupler (telescope.scad)."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder


def _top_taper_sketch(b: SolidCraftBuilder, z: float, scale: float, name: str) -> str:
    """Draw the scalloped 26x26 top housing cross-section scaled by `scale` at height `z`."""
    half = 13.0 * scale
    arc_c = 14.0 * scale
    arc_r = 12.0 * scale
    t = arc_c - math.sqrt(arc_r**2 - (half - arc_c) ** 2)

    sk = b.create_sketch("XY", offset=z, name=name)
    pts = [
        ([half, -t], [half, t]),
        ([t, half], [-t, half]),
        ([-half, t], [-half, -t]),
        ([-t, -half], [t, -half]),
    ]
    arcs = [
        ([arc_c, arc_c], [half, t], [t, half]),
        ([-arc_c, arc_c], [-t, half], [-half, t]),
        ([-arc_c, -arc_c], [-half, -t], [-t, -half]),
        ([arc_c, -arc_c], [t, -half], [half, -t]),
    ]
    for (p0, p1), (cen, a0, a1) in zip(pts, arcs):
        b.cmd("sketch.line", points=[p0, p1], closed=False, infer=False)
        b.cmd("sketch.arc.center_point", center=cen, start=a1, end=a0)
    b.finish_sketch()
    return sk


def build_housing(tighter: float = 0.0, tighter2: float = 0.0) -> list[dict[str, Any]]:
    """Build `semitruck_telescope_housing` from telescope.scad."""
    b = SolidCraftBuilder()
    b.add_param("tighter", tighter, "mm", "Bearing peg radial inward tightening")
    b.add_param("tighter2", tighter2, "mm", "Bearing peg pin diameter adjustment")

    body = "semitruck_telescope_housing"

    # 1. Top assembly base block (Z=8..15): 28x28 square (single anchor body)
    b.box(28.0, 28.0, 7.0, center=[0.0, 0.0, 11.5], operation="new", body_name=body)

    # 2. Columns (4x at 0, 90, 180, 270 deg), Z=0..10 (overlap Z=8..10 with base block)
    sk_cols = b.create_sketch("XY", offset=0.0, name="sk_columns")
    for deg in (0.0, 90.0, 180.0, 270.0):
        t = Mat4.rotate_z(deg)
        p_in = t.point((6.0, 6.0, 0.0))[:2]
        p_bx = t.point((14.0, 6.0, 0.0))[:2]
        p_ax0 = t.point((14.0, 6.5, 0.0))[:2]
        p_ax1 = t.point((6.5, 14.0, 0.0))[:2]
        p_by = t.point((6.0, 14.0, 0.0))[:2]
        p_cen = t.point((6.5, 6.5, 0.0))[:2]
        b.cmd("sketch.line", points=[p_in, p_bx, p_ax0], closed=False, infer=False)
        b.cmd("sketch.arc.center_point", center=p_cen, start=p_ax0, end=p_ax1)
        b.cmd("sketch.line", points=[p_ax1, p_by, p_in], closed=False, infer=False)
    b.finish_sketch()
    b.extrude(sk_cols, distance=10.0, operation="join", targets=[body])

    # 3. Bottom frame bars (Z=0..4)
    for cx, cy, sx, sy in [
        (13.0, 0.0, 2.0, 12.1),
        (-13.0, 0.0, 2.0, 12.1),
        (0.0, 13.0, 12.1, 2.0),
        (0.0, -13.0, 12.1, 2.0),
    ]:
        b.box(sx, sy, 4.0, center=[cx, cy, 2.0], operation="join", targets=[body])

    # 4. Top tapered shroud (Z=15..27) + 14x14 central core
    sk_bot = _top_taper_sketch(b, 15.0, 1.0, "sk_top_taper_bot")
    sk_top = _top_taper_sketch(b, 27.0, 0.75, "sk_top_taper_top")
    b.cmd(
        "solid.loft",
        sections=[{"sketch": sk_bot}, {"sketch": sk_top}],
        operation="join",
        targets=[body],
    )
    b.box(14.0, 14.0, 12.5, center=[0.0, 0.0, 14.5 + 12.5 / 2.0], operation="join", targets=[body])

    # 5. Tilted inner ceiling cuts (4x at 90 deg)
    ceil_poly = [[-6.0, 0.0], [-6.0, -10.0], [6.0, -10.0], [6.0, 0.0], [0.0, 3.6]]
    for deg in (0.0, 90.0, 180.0, 270.0):
        t_ceil = Mat4.rotate_z(deg) @ Mat4.translate(0.0, 12.0, 9.8) @ Mat4.rotate_x(75.0)
        b.extrude_t(
            t_ceil,
            lambda bld: bld.sketch_polygon(ceil_poly, closed=True),
            distance=24.0,
            operation="cut",
            targets=[body],
            center=True,
        )

    # 6. Cosmetic/material-saving cuts (4x at 90 deg)
    for deg in (0.0, 90.0, 180.0, 270.0):
        t_cos = Mat4.rotate_z(deg) @ Mat4.translate(11.0, 11.0, 16.0) @ Mat4.rotate_z(-45.0) @ Mat4.rotate_y(90.0)
        b.cylinder(
            radius=5.0,
            height=40.0,
            base=t_cos.point((0.0, 0.0, -20.0)),
            axis=t_cos.vec((0.0, 0.0, 1.0)),
            operation="cut",
            targets=[body],
        )

    # 7. Corner cutouts (4x at 90 deg)
    for deg in (0.0, 90.0, 180.0, 270.0):
        p_c = Mat4.rotate_z(deg).point((15.0, 15.0, 1.0))
        b.cylinder(radius=8.0, height=40.0, base=p_c, axis="Z", operation="cut", targets=[body])

    # 8. Screw holes/cutouts (4x at 90 deg)
    for deg in (0.0, 90.0, 180.0, 270.0):
        t_scr = Mat4.rotate_z(deg + 45.0) @ Mat4.translate(14.0, 0.0, 0.0)
        b.cylinder(diameter=2.5, height=3.0, base=t_scr.point((0.0, 0.0, -1.5)), axis="Z", operation="cut", targets=[body])
        b.cone(
            diameter=5.4,
            top_diameter=4.8,
            height=6.0,
            base=t_scr.point((0.0, 0.0, 1.0)),
            axis="Z",
            operation="cut",
            targets=[body],
        )
        b.cone(
            diameter=4.8,
            top_diameter=0.1,
            height=15.0,
            base=t_scr.point((0.0, 0.0, 7.0)),
            axis="Z",
            operation="cut",
            targets=[body],
        )

    # 9. Interface with 10x10 square shaft (Z=10..27) + entry flare (10->12 over Z=26..28)
    b.box(10.0, 10.0, 20.0, center=[0.0, 0.0, 19.5], operation="cut", targets=[body])
    sk_f0 = b.create_sketch("XY", offset=26.0, name="sk_flare_bot")
    b.sketch_rect_center(0.0, 0.0, 10.0, 10.0)
    b.finish_sketch()
    sk_f1 = b.create_sketch("XY", offset=28.0, name="sk_flare_top")
    b.sketch_rect_center(0.0, 0.0, 12.0, 12.0)
    b.finish_sketch()
    b.cmd("solid.loft", sections=[{"sketch": sk_f0}, {"sketch": sk_f1}], operation="cut", targets=[body])

    b.assign_appearance([body], "printed_black")
    return b.steps


def build_insert(
    tighter: float = 0.0,
    tighter2: float = 0.0,
    print_orientation: bool = True,
) -> list[dict[str, Any]]:
    """Build `semitruck_telescope_insert` from telescope.scad."""
    b = SolidCraftBuilder()
    b.add_param("tighter", tighter, "mm", "Bearing peg radial inward tightening")
    b.add_param("tighter2", tighter2, "mm", "Bearing peg pin diameter adjustment")

    body = "semitruck_telescope_insert"

    sk_body = b.create_sketch("XY", offset=0.0, name="sk_insert_body")
    poly = [[3.0 + x, 3.0 + y] for x, y in [[0, 0], [9, 0], [9, 1], [7, 3], [3, 3], [3, 7], [1, 9], [0, 9]]]
    b.sketch_polygon(poly, closed=True)
    b.finish_sketch()
    b.extrude(sk_body, distance=10.0, operation="new", body_name=body)

    b.cylinder(radius=3.0, height=12.0, base=[2.0, 2.0, -1.0], axis="Z", operation="cut", targets=[body])

    peg_pos = 3.0 + 4.5 - tighter
    for t_peg in [
        Mat4.translate(peg_pos, 3.0, 5.0) @ Mat4.rotate_x(90.0),
        Mat4.mirror([1.0, -1.0, 0.0]) @ Mat4.translate(peg_pos, 3.0, 5.0) @ Mat4.rotate_x(90.0),
    ]:
        ax = t_peg.vec((0.0, 0.0, 1.0))
        b.cone(
            diameter=4.5,
            top_diameter=4.0,
            height=0.5,
            base=t_peg.point((0.0, 0.0, -0.2)),
            axis=ax,
            operation="join",
            targets=[body],
        )
        b.cylinder(
            diameter=3.0 + tighter2,
            height=2.4,
            base=t_peg.point((0.0, 0.0, 0.3)),
            axis=ax,
            operation="join",
            targets=[body],
        )
        b.cone(
            diameter=3.0 + tighter2,
            top_diameter=2.7 + tighter2,
            height=0.2,
            base=t_peg.point((0.0, 0.0, 2.7)),
            axis=ax,
            operation="join",
            targets=[body],
        )

    if print_orientation:
        b.move_matrix([body], Mat4.rotate_x(-90.0) @ Mat4.rotate_z(45.0))

    b.assign_appearance([body], "printed_black")
    return b.steps


def build_stabilizer() -> list[dict[str, Any]]:
    """Build `semitruck_telescope_stabilizer` from telescope.scad."""
    b = SolidCraftBuilder()
    body = "semitruck_telescope_stabilizer"

    sk_b0 = b.create_sketch("XY", offset=0.0, name="sk_stab_bot")
    b.sketch_rounded_rect(7.0, 7.0, r=1.5)
    b.finish_sketch()
    sk_b1 = b.create_sketch("XY", offset=0.5, name="sk_stab_mid")
    b.sketch_rounded_rect(8.0, 8.0, r=1.5)
    b.finish_sketch()
    b.cmd("solid.loft", sections=[{"sketch": sk_b0}, {"sketch": sk_b1}], operation="new", body_name=body)

    sk_b2 = b.create_sketch("XY", offset=0.4, name="sk_stab_top")
    b.sketch_rounded_rect(8.0, 8.0, r=1.5)
    b.finish_sketch()
    b.extrude(sk_b2, distance=8.6, operation="join", targets=[body])

    for deg in (0.0, 90.0, 180.0, 270.0):
        t = Mat4.rotate_z(deg)
        bump_secs = []
        for idx, frac in enumerate((-0.7, -0.35, 0.0, 0.35, 0.7, 0.92)):
            x_loc = 4.0 + 0.28 * frac
            s_fac = math.sqrt(max(0.05, 1.0 - frac * frac))
            ry_s = 0.5 * s_fac
            rz_s = 1.0 * s_fac
            t_sec = t @ Mat4.translate(x_loc, 0.0, 2.0) @ Mat4.rotate_y(90.0)
            sk_s = b.create_sketch_t(t_sec, name=f"sk_bump_{int(deg)}_{idx}")[0]
            pts_e = [
                [round(rz_s * math.cos(2 * math.pi * k / 12), 5), round(ry_s * math.sin(2 * math.pi * k / 12), 5)]
                for k in range(12)
            ]
            b.sketch_polygon(pts_e, closed=True)
            b.finish_sketch()
            bump_secs.append({"sketch": sk_s})
        b.cmd("solid.loft", sections=bump_secs, operation="join", targets=[body])

    sk_hole = b.create_sketch("XY", offset=0.6, name="sk_stab_bore")
    b.sketch_rect_center(0.0, 0.0, 6.0, 6.0)
    b.finish_sketch()
    b.extrude(sk_hole, distance=9.0, operation="cut", targets=[body])

    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.cylinder(radius=0.5, height=9.0, base=[sx * 2.66, sy * 2.66, 0.6], axis="Z", operation="cut", targets=[body])

    sk_c0 = b.create_sketch("XY", offset=8.5, name="sk_chamfer_bot")
    b.sketch_rounded_rect(6.0, 6.0, r=1.0)
    b.finish_sketch()
    sk_c1 = b.create_sketch("XY", offset=9.1, name="sk_chamfer_top")
    b.sketch_rounded_rect(7.2, 7.2, r=1.0)
    b.finish_sketch()
    b.cmd("solid.loft", sections=[{"sketch": sk_c0}, {"sketch": sk_c1}], operation="cut", targets=[body])

    b.cylinder(diameter=4.2, height=12.0, base=[0.0, 0.0, -1.0], axis="Z", operation="cut", targets=[body])

    b.assign_appearance([body], "printed_black")
    return b.steps
