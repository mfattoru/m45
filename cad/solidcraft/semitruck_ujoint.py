"""SolidCraft models for Semitruck Prime double-Cardan U-joints (ujoint.scad)."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder, hexagon_points


def _d_profile_pts(d: float, flat: float = 0.5, n: int = 32) -> list[list[float]]:
    """Return closed 2D D-shaft profile matching ujoint.scad D(d, f)."""
    r = d / 2.0
    y_clip = r - flat
    if y_clip >= r:
        return [
            [round(r * math.cos(2.0 * math.pi * i / n), 6), round(r * math.sin(2.0 * math.pi * i / n), 6)]
            for i in range(n)
        ]
    a_start = math.asin(y_clip / r)
    a_end = math.pi - a_start
    pts: list[list[float]] = []
    da = (2.0 * math.pi + a_start) - a_end
    for i in range(n + 1):
        ang = a_end + da * (i / n)
        pts.append([round(r * math.cos(ang), 6), round(r * math.sin(ang), 6)])
    return pts


def _rounded_rect_ellipse_pts(
    cy: float, cz: float, hy: float, hz: float, ry: float, rz: float, n_arc: int = 5
) -> list[list[float]]:
    """Return 2D polygon in (y, z) for a rectangle with elliptical corners (ry, rz)."""
    iy = max(0.0, hy - ry)
    iz = max(0.0, hz - rz)
    corners = [
        (cy + iy, cz + iz, 0.0, math.pi / 2.0),
        (cy - iy, cz + iz, math.pi / 2.0, math.pi),
        (cy - iy, cz - iz, math.pi, 1.5 * math.pi),
        (cy + iy, cz - iz, 1.5 * math.pi, 2.0 * math.pi),
    ]
    pts: list[list[float]] = []
    for cx, cz_c, a0, a1 in corners:
        for k in range(n_arc + 1):
            a = a0 + (a1 - a0) * (k / n_arc)
            pts.append([round(cx + ry * math.cos(a), 5), round(cz_c + rz * math.sin(a), 5)])
    return pts


def build_center(s: float = 12.0, bt: float = 2.0) -> list[dict[str, Any]]:
    """Build `semitruck_ujoint_center` from ujoint.scad."""
    b = SolidCraftBuilder()
    b.add_param("s", s, "mm", "Center block cube size")
    b.add_param("bt", bt, "mm", "Bearing pocket depth offset")

    body = "semitruck_ujoint_center"
    b.box(s, s, s, center=[0.0, 0.0, 0.0], operation="new", body_name=body)

    h = s / 2.0
    edge_pts = [
        [h, h, 0.0], [-h, h, 0.0], [-h, -h, 0.0], [h, -h, 0.0],
        [h, 0.0, h], [-h, 0.0, h], [-h, 0.0, -h], [h, 0.0, -h],
        [0.0, h, h], [0.0, -h, h], [0.0, -h, -h], [0.0, h, -h],
    ]
    b.cmd("solid.chamfer", edges=edge_pts, distance=1.2, body=body)

    for idx, deg in enumerate((0.0, 90.0, 180.0, 270.0)):
        t = Mat4.rotate_z(deg)
        b.cylinder(
            diameter=6.1,
            height=10.0,
            base=t.point((s / 2.0 - bt, 0.0, 0.0)),
            axis=t.vec((1.0, 0.0, 0.0)),
            operation="cut",
            targets=[body],
        )
        b.cone(
            diameter=3.5,
            top_diameter=5.0,
            height=1.0,
            base=t.point((s / 2.0 - bt - 0.6, 0.0, 0.0)),
            axis=t.vec((1.0, 0.0, 0.0)),
            operation="cut",
            targets=[body],
        )
        t_s0 = t @ Mat4.translate(s / 2.0 - bt - 0.6, 0.0, 0.0) @ Mat4.rotate_y(90.0)
        t_s1 = t @ Mat4.translate(s / 2.0 - bt + 0.4, 0.0, 0.0) @ Mat4.rotate_y(90.0)
        sk_p0 = b.create_sketch_t(t_s0, name=f"sk_pegslot0_{idx}")[0]
        b.sketch_rounded_rect(s + 3.0, 3.0, r=1.5, cx=-s / 2.0, cy=0.0)
        b.finish_sketch()
        sk_p1 = b.create_sketch_t(t_s1, name=f"sk_pegslot1_{idx}")[0]
        b.sketch_rounded_rect(s + 3.75, 3.75, r=1.875, cx=-s / 2.0, cy=0.0)
        b.finish_sketch()
        b.cmd("solid.loft", sections=[{"sketch": sk_p0}, {"sketch": sk_p1}], operation="cut", targets=[body])

        t_bs = t @ Mat4.translate(s / 2.0 - bt + 0.2, 0.0, 0.0) @ Mat4.rotate_y(90.0)
        z_lo = 1.9 - 3.0
        z_hi = s + 3.05
        b.extrude_t(
            t_bs,
            lambda bld, zlo=z_lo, zhi=z_hi: bld.sketch_rounded_rect(
                zhi - zlo, 6.1, r=3.04, cx=-(zlo + zhi) / 2.0, cy=0.0
            ),
            distance=10.0,
            operation="cut",
            targets=[body],
        )

    b.assign_appearance([body], "printed_black")
    return b.steps


def _build_ujoint_arm_impl(
    s: float = 12.0,
    end: bool = False,
    d_cut: bool = False,
    shaft_depth: float = 7.0,
    shaft_diameter: float = 5.05,
    sw: float = 6.0,
    set_holes: bool = False,
    body_name: str = "semitruck_ujoint_arm",
) -> list[dict[str, Any]]:
    b = SolidCraftBuilder()
    b.add_param("s", s, "mm", "U-joint center block size")
    if not end:
        b.add_param("sw", sw, "mm", "Square carbon tube outer width")
    else:
        b.add_param("shaft_diameter", shaft_diameter, "mm", "Clamped shaft diameter")
        b.add_param("shaft_depth", shaft_depth, "mm", "Clamped shaft depth")

    body = body_name
    extra = 2.0 if (end or sw > 6.0) else 0.0

    # 1. Yoke head: hull of 4 scaled spheres intersected with 60 deg YZ fan
    yoke_secs = []
    for idx, x_val in enumerate((-8.85, -7.2, -4.5, 0.0, 4.5, 7.2, 8.85)):
        sf = math.sqrt(max(0.01, 1.0 - (x_val / 9.0) ** 2))
        ry = 9.0 * sf
        rz = 6.5 * sf
        t_sec = Mat4.translate(x_val, 0.0, 0.0) @ Mat4.rotate_y(90.0)
        sk_sec = b.create_sketch_t(t_sec, name=f"sk_yoke_{idx}")[0]
        pts_yz = _rounded_rect_ellipse_pts(0.0, 0.0, 6.0 + ry, 3.0 + rz, ry, rz, n_arc=5)
        b.sketch_polygon([[-pz, py] for py, pz in pts_yz], closed=True)
        b.finish_sketch()
        yoke_secs.append({"sketch": sk_sec})
    b.cmd("solid.loft", sections=yoke_secs, operation="new", body_name=body)

    t_fan = Mat4.translate(-24.0, 0.0, 0.0) @ Mat4.rotate_y(90.0)
    fan_pts: list[list[float]] = []
    y_arm_tip = -24.0 * math.cos(math.radians(30.0))
    fan_arcs = [
        (0.0, 0.0, 30.0, 150.0),
        (-12.0, y_arm_tip, 150.0, 270.0),
        (12.0, y_arm_tip, -90.0, 30.0),
    ]
    for cx, cy, a0, a1 in fan_arcs:
        for k in range(9):
            a = math.radians(a0 + (a1 - a0) * (k / 8.0))
            fan_pts.append([round(cx + 3.0 * math.cos(a), 5), round(cy + 3.0 * math.sin(a), 5)])
    b.extrude_t(
        t_fan,
        lambda bld: bld.sketch_polygon(fan_pts, closed=True),
        distance=48.0,
        operation="intersect",
        targets=[body],
    )

    # 2. Shaft socket / tail block: y in [-27, 0]
    tail_len = 12.0 + s / 2.0 + (s + 6.0) / 2.0
    hx = s / 2.0 + 0.5 + extra
    cx_arc = s / 2.0 + 5.0 + extra
    cz_arc = s / 2.0 + 3.0
    r_arc = 9.0
    z_lim = s / 2.0 + 2.0
    x_top = cx_arc - math.sqrt(r_arc**2 - (cz_arc - z_lim) ** 2)
    z_mid = cz_arc - math.sqrt(r_arc**2 - (cx_arc - hx) ** 2)

    sk_tail = b.create_sketch_t(Mat4.rotate_x(90.0), name="sk_tail")[0]
    b.cmd("sketch.line", points=[[hx, -z_mid], [hx, z_mid]], closed=False, infer=False)
    b.cmd("sketch.arc.center_point", center=[cx_arc, cz_arc], start=[x_top, z_lim], end=[hx, z_mid])
    b.cmd("sketch.line", points=[[x_top, z_lim], [-x_top, z_lim]], closed=False, infer=False)
    b.cmd("sketch.arc.center_point", center=[-cx_arc, cz_arc], start=[-hx, z_mid], end=[-x_top, z_lim])
    b.cmd("sketch.line", points=[[-hx, z_mid], [-hx, -z_mid]], closed=False, infer=False)
    b.cmd("sketch.arc.center_point", center=[-cx_arc, -cz_arc], start=[-x_top, -z_lim], end=[-hx, -z_mid])
    b.cmd("sketch.line", points=[[-x_top, -z_lim], [x_top, -z_lim]], closed=False, infer=False)
    b.cmd("sketch.arc.center_point", center=[cx_arc, -cz_arc], start=[hx, -z_mid], end=[x_top, -z_lim])
    b.finish_sketch()
    b.extrude(sk_tail, distance=tail_len, operation="join", targets=[body])

    # 3. Clamp Z to [-z_lim, +z_lim]
    for sz in (-1.0, 1.0):
        b.box(60.0, 60.0, 40.0, center=[0.0, 0.0, sz * (z_lim + 20.0)], operation="cut", targets=[body])

    # 4. Inner spherical clearance cavity: exact hull of 3 spheres (d=s+2=14, r=7)
    r_cav = (s + 2.0) / 2.0
    yc_a = -s / 2.0
    yc_bc = yc_a + 2.0 * s * math.cos(math.radians(60.0))
    zc_bc = 2.0 * s * math.sin(math.radians(60.0))
    cav_tool = "__cav_tool"
    t_cav = Mat4.translate(-r_cav, 0.0, 0.0) @ Mat4.rotate_y(90.0)
    b.extrude_t(
        t_cav,
        lambda bld: bld.sketch_polygon([[0.0, yc_a], [-zc_bc, yc_bc], [zc_bc, yc_bc]], closed=True),
        distance=2.0 * r_cav,
        operation="new",
        body_name=cav_tool,
    )
    pts_3d = [[0.0, yc_a, 0.0], [0.0, yc_bc, zc_bc], [0.0, yc_bc, -zc_bc]]
    for pt in pts_3d:
        b.sphere(radius=r_cav, center=pt, operation="join", targets=[cav_tool])
    for i in range(3):
        p0 = pts_3d[i]
        p1 = pts_3d[(i + 1) % 3]
        dv = [p1[k] - p0[k] for k in range(3)]
        length = math.sqrt(sum(v * v for v in dv))
        b.cylinder(
            radius=r_cav,
            height=length,
            base=p0,
            axis=[v / length for v in dv],
            operation="join",
            targets=[cav_tool],
        )
    b.combine(body, [cav_tool], operation="cut")

    # 5. Shaft socket or end clamp
    y_sock = -s / 2.0 - (s + 6.0) / 2.0 - 1.0  # -16.0
    if not end:
        t_sq = Mat4.translate(0.0, y_sock, 0.0) @ Mat4.rotate_x(90.0) @ Mat4.rotate_z(45.0)
        b.extrude_t(
            t_sq,
            lambda bld: bld.sketch_rect_center(0.0, 0.0, sw, sw),
            distance=20.0,
            operation="cut",
            targets=[body],
        )
        t_fl0 = Mat4.translate(0.0, y_sock - 10.4, 0.0) @ Mat4.rotate_x(90.0) @ Mat4.rotate_z(45.0)
        t_fl1 = Mat4.translate(0.0, y_sock - 11.4, 0.0) @ Mat4.rotate_x(90.0) @ Mat4.rotate_z(45.0)
        sk_f0 = b.create_sketch_t(t_fl0, name="sk_sock_flare0")[0]
        b.sketch_rect_center(0.0, 0.0, sw, sw)
        b.finish_sketch()
        sk_f1 = b.create_sketch_t(t_fl1, name="sk_sock_flare1")[0]
        b.sketch_rect_center(0.0, 0.0, sw + 2.0, sw + 2.0)
        b.finish_sketch()
        b.cmd("solid.loft", sections=[{"sketch": sk_f0}, {"sketch": sk_f1}], operation="cut", targets=[body])
    else:
        b.box(60.0, 40.0, 40.0, center=[0.0, y_sock - 26.0, 0.0], operation="cut", targets=[body])
        if d_cut:
            t_bore = Mat4.translate(0.0, y_sock - 7.0, 0.0) @ Mat4.rotate_x(-90.0)
            b.extrude_t(
                t_bore,
                lambda bld: bld.sketch_polygon(_d_profile_pts(shaft_diameter, flat=0.5), closed=True),
                distance=shaft_depth + 1.0,
                operation="cut",
                targets=[body],
            )
        else:
            b.cylinder(
                diameter=shaft_diameter,
                height=shaft_depth + 1.0,
                base=[0.0, y_sock - 7.0, 0.0],
                axis="Y",
                operation="cut",
                targets=[body],
            )

        y_split = y_sock + min(shaft_depth - 6.0, 2.0)
        b.box(1.8, 30.0, 30.0, center=[0.0, y_split - 15.0, 15.0], operation="cut", targets=[body])

        z_bolt = 2.1 + shaft_diameter / 2.0
        y_bolt = y_sock - 2.5
        b.cylinder(diameter=2.9, height=40.0, base=[-20.0, y_bolt, z_bolt], axis="X", operation="cut", targets=[body])
        b.cylinder(diameter=5.2, height=20.0, base=[2.9, y_bolt, z_bolt], axis="X", operation="cut", targets=[body])
        t_hex = Mat4.translate(-2.9, y_bolt, z_bolt) @ Mat4.rotate_y(-90.0)
        b.extrude_t(
            t_hex,
            lambda bld: bld.sketch_polygon(hexagon_points(w=5.1), closed=True),
            distance=20.0,
            operation="cut",
            targets=[body],
        )

        if set_holes:
            for deg in (135.0, 225.0):
                t_sh = Mat4.translate(0.0, y_sock - 2.35, 0.0) @ Mat4.rotate_y(deg)
                for dy in (-0.35, 0.35):
                    b.cylinder(
                        diameter=4.5,
                        height=30.0,
                        base=[0.0, y_sock - 2.35 + dy, 0.0],
                        axis=t_sh.vec((0.0, 0.0, 1.0)),
                        operation="cut",
                        targets=[body],
                    )

    # 6. Tail 35-deg chamfers on all 4 sides
    y_cham_base = y_sock + (6.5 - shaft_diameter / 2.0 if end else 0.0)
    for deg in (0.0, 90.0, 180.0, 270.0):
        t_ch = (
            Mat4.translate(0.0, y_cham_base, 0.0)
            @ Mat4.rotate_y(deg)
            @ Mat4.translate(0.0, -12.0, -5.0)
            @ Mat4.rotate_x(-35.0)
            @ Mat4.rotate_x(180.0)
        )
        b.extrude_t(
            t_ch,
            lambda bld: bld.sketch_rect_center(0.0, 0.0, 60.0, 60.0),
            distance=40.0,
            operation="cut",
            targets=[body],
        )

    # 7. Two separate MR63 bearing pegs (r=2.98 outer flange avoids tangent r=3.0 coincidence with yoke fan)
    for idx, sx in enumerate((1.0, -1.0)):
        peg_name = f"__peg_{idx}"
        t_peg = Mat4.mirror([1.0, 0.0, 0.0]) if sx < 0 else Mat4()
        peg_poly = [
            [4.0, 0.0],
            [4.0, 1.0],
            [4.5, 1.5],
            [6.3, 1.5],
            [6.3, 2.0],
            [7.0, 2.5],
            [7.0, 2.98],
            [9.0, 2.98],
            [9.0, 0.0],
        ]
        sk_peg = b.create_sketch_t(t_peg @ Mat4.rotate_x(90.0), name=f"sk_peg_{idx}")[0]
        b.sketch_polygon(peg_poly, closed=True)
        b.finish_sketch()
        b.cmd(
            "solid.revolve",
            sketch=sk_peg,
            axis={"origin": [0.0, 0.0, 0.0], "dir": [1.0, 0.0, 0.0]},
            angle=360.0,
            operation="new",
            body_name=peg_name,
        )
        t_flat = t_peg @ Mat4.rotate_x(90.0)
        b.extrude_t(
            t_flat,
            lambda bld: bld.sketch_polygon([[0.0, -3.5], [s / 2.0 + 0.3, -1.5], [s / 2.0 - 2.0, -0.5]], closed=True),
            distance=20.0,
            operation="cut",
            targets=[peg_name],
            center=True,
        )
        b.combine(body, [peg_name], operation="join")

    b.move_matrix([body], Mat4.rotate_z(180.0))
    b.assign_appearance([body], "printed_black")
    return b.steps


def build_arm(sw: float = 6.0, s: float = 12.0, body_name: str | None = None) -> list[dict[str, Any]]:
    """Build `semitruck_ujoint_arm` (sw=6) or `semitruck_ujoint_big` (sw=10)."""
    name = body_name or ("semitruck_ujoint_big" if sw > 6.0 else "semitruck_ujoint_arm")
    return _build_ujoint_arm_impl(s=s, end=False, sw=sw, body_name=name)


def build_end(
    d_cut: bool = False,
    shaft_depth: float = 7.0,
    shaft_diameter: float = 5.05,
    s: float = 12.0,
    set_holes: bool = False,
    body_name: str | None = None,
) -> list[dict[str, Any]]:
    """Build `semitruck_ujoint_motorend`, `semitruck_ujoint_3mmend`, or `end`."""
    name = body_name or ("semitruck_ujoint_motorend" if d_cut else "semitruck_ujoint_3mmend")
    return _build_ujoint_arm_impl(
        s=s,
        end=True,
        d_cut=d_cut,
        shaft_depth=shaft_depth,
        shaft_diameter=shaft_diameter,
        set_holes=set_holes,
        body_name=name,
    )
