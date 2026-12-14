"""SolidCraft model for printed delta arm ball-cup rod end (from ballcupend.scad)."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder


def _clearance_cut_pts(
    od: float,
    ao: float,
    cso: float,
    mirror_y: float | None = None,
    n_arc: int = 48,
) -> list[list[float]]:
    """Return closed 2D polygon in (y, z) for ballcupend.scad clearance_cut()."""
    ry = 13.0 * ((ao - cso) / 6.75) * 0.7
    rz = 13.0
    pts: list[list[float]] = []
    for k in range(n_arc + 1):
        theta = -math.pi / 2.0 + math.pi * (k / n_arc)
        pts.append([cso + ry * math.cos(theta), 13.0 + rz * math.sin(theta)])
    pts.append([-2.0 * od + cso, max(26.0, 2.0 * od)])
    pts.append([-2.0 * od + cso, 0.0])

    if mirror_y is not None:
        pts = [[2.0 * mirror_y - u, v] for u, v in reversed(pts)]
    return [[round(u, 6), round(v, 6)] for u, v in pts]


def _seam_profile_pts(
    r1: float,
    r2: float,
    v_scale: float = 1.0,
    u_offset: float = 0.0,
    n_arc: int = 24,
) -> list[list[float]]:
    """Return closed 2D polygon matching ballcupend.scad seam_profile(r1, r2)."""
    raw: list[tuple[float, float]] = [
        (-2.0 * r2, 2.0 * r2),
        (-2.0 * r2, -2.0 * r2),
    ]
    # Bottom fillet arc around (0, -2*r2), angle pi -> pi/2
    for k in range(n_arc + 1):
        ang = math.pi - (math.pi / 2.0) * (k / n_arc)
        raw.append((r2 * math.cos(ang), -2.0 * r2 + r2 * math.sin(ang)))
    # Right semicircle around (0, 0), angle -pi/2 -> pi/2
    for k in range(1, n_arc + 1):
        ang = -math.pi / 2.0 + math.pi * (k / n_arc)
        raw.append((r2 * math.cos(ang), r2 * math.sin(ang)))
    # Top fillet arc around (0, 2*r2), angle -pi/2 -> -pi
    for k in range(1, n_arc + 1):
        ang = -math.pi / 2.0 - (math.pi / 2.0) * (k / n_arc)
        raw.append((r2 * math.cos(ang), 2.0 * r2 + r2 * math.sin(ang)))

    return [
        [round(r1 + 0.5 * (x0 + 0.9 * r2) + u_offset, 6), round(y0 * v_scale, 6)]
        for x0, y0 in raw
    ]


def build(
    od: float = 15.6,
    bd: float = 9.58,
    sd: float = 11.0,
    ad: float = 6.15,
    ao: float = 10.0,
    sl: float = 20.0,
    cso: float = -5.0,
    lca: float = 55.0,
) -> list[dict[str, Any]]:
    """Build ball-cup rod end matching ballcupend.scad (ball center at origin, sleeve along +Y)."""
    b = SolidCraftBuilder()
    b.add_param("od", od, "mm", "Outer diameter of ball cup")
    b.add_param("bd", bd, "mm", "Ball diameter with clearance")
    b.add_param("sd", sd, "mm", "Sleeve diameter")
    b.add_param("ad", ad, "mm", "Arm diameter")
    b.add_param("ao", ao, "mm", "Arm offset from ball center")
    b.add_param("sl", sl, "mm", "Sleeve length over arm")
    b.add_param("cso", cso, "mm", "Cutout slope offset")
    b.add_param("lca", lca, "deg", "Lower coverage angle")

    # 1. Outer revolved base (hull of ball sphere + transition sphere + chamfered sleeve)
    r1 = od / 2.0
    r2 = (sd - 2.0) / 2.0
    r_s = sd / 2.0
    sin_a = (r1 - r2) / 13.0
    cos_a = math.sqrt(max(0.0, 1.0 - sin_a * sin_a))
    tan_a = sin_a / cos_a
    y1 = r1 * sin_a
    rad1 = r1 * cos_a
    y_int = y1 + (rad1 - r_s) / tan_a

    sk_rev = b.create_sketch(
        plane={"origin": [0.0, 0.0, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_rod_end_rev",
    )
    b.cmd("sketch.arc.center_point", center=[0.0, 0.0], start=[0.0, -r1], end=[rad1, y1])
    b.cmd(
        "sketch.line",
        points=[
            [round(rad1, 6), round(y1, 6)],
            [round(r_s, 6), round(y_int, 6)],
            [round(r_s, 6), round(ao + sl - 0.6, 6)],
            [round(r_s - 0.6, 6), round(ao + sl, 6)],
            [0.0, round(ao + sl, 6)],
            [0.0, round(-r1, 6)],
        ],
        closed=False,
        infer=False,
    )
    b.finish_sketch()
    b.cmd("solid.revolve", sketch=sk_rev, axis="Z", angle=360.0, operation="new", body_name="rod_end")
    b.move_rotate(["rod_end"], axis=[1.0, 0.0, 0.0], angle=-90.0)

    # 2. Flat bottom and top cuts
    z_bot = -(sd / 2.0) * math.sin(math.radians(lca))
    z_top = sd / 2.0 - sd / 11.0
    b.box(200.0, 200.0, 4.0 * sd, center=[0.0, 0.0, -2.0 * sd + z_bot], operation="cut", targets=["rod_end"])
    b.box(200.0, 200.0, 4.0 * sd, center=[0.0, 0.0, 2.0 * sd + z_top], operation="cut", targets=["rod_end"])

    # 3. Cup interior, retaining zone, elephant-foot relief, and seam relief
    b.sphere(diameter=bd, center=[0.0, 0.0, 0.0], operation="cut", targets=["rod_end"])
    b.cylinder(diameter=bd + 0.8, height=2.0 * od, base=[0.0, 0.0, -bd / 8.0], axis="Z", operation="cut", targets=["rod_end"])
    b.cylinder(diameter=bd / 2.0, height=2.0 * od, base=[0.0, 0.0, -od], axis="Z", operation="cut", targets=["rod_end"])

    # Exact seam_cut(bd/2, 1) from ballcupend.scad:
    # Part A: revolved lower cup seam cut clipped to +Y half
    sk_seam_rev = b.create_sketch(
        plane={"origin": [0.0, 0.0, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_seam_rev",
    )
    b.sketch_polygon(_seam_profile_pts(bd / 2.0, 1.0, v_scale=1.0 / 3.0), closed=True)
    b.finish_sketch()
    b.cmd("solid.revolve", sketch=sk_seam_rev, axis="Z", angle=360.0, operation="new", body_name="__seam_rev")
    b.move_rotate(["__seam_rev"], axis=[0.0, 1.0, 0.0], angle=90.0)
    b.box(2.0 * od, 2.0 * od, 2.0 * od, center=[0.0, od, 0.0], operation="new", body_name="__seam_clip")
    b.combine(target="__seam_rev", tools=["__seam_clip"], operation="intersect")
    b.combine(target="rod_end", tools=["__seam_rev"], operation="cut")

    # Part B: vertical upper retaining-zone seam cut
    sk_seam_vert = b.create_sketch("XY", offset=-bd / 8.0, name="sk_seam_vert")
    pts_v = [[-v, u] for u, v in _seam_profile_pts(bd / 2.0, 1.0, v_scale=1.0 / 3.0, u_offset=0.4)]
    b.sketch_polygon(pts_v, closed=True)
    b.finish_sketch()
    b.extrude(sk_seam_vert, distance=od, operation="cut", targets=["rod_end"])

    # 4. Range-of-motion clearance cut on rod_end
    sk_clr = b.create_sketch(
        plane={"origin": [0.0, 0.0, 0.0], "x_dir": [0.0, 1.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_clearance",
    )
    b.sketch_polygon(_clearance_cut_pts(od, ao, cso), closed=True)
    b.finish_sketch()
    b.extrude(sk_clr, distance=2.0 * od, direction="symmetric", operation="cut", targets=["rod_end"])

    # 5. Spring hook on top (+Z) of sleeve
    y_hook = ao + 5.0
    w_base = sd * math.cos(math.asin(9.0 / 11.0))
    b.box(w_base, 12.0, 2.0, center=[0.0, y_hook, z_top - 1.0], operation="new", body_name="__spring_hook")

    sk_h0 = b.create_sketch("XY", offset=z_top, name="sk_hook_bot")
    b.sketch_rect_center(0.0, y_hook, w_base, 12.0)
    b.finish_sketch()

    sk_h1 = b.create_sketch("XY", offset=z_top + 2.25, name="sk_hook_top")
    b.sketch_rect_center(0.0, y_hook, 0.5 * w_base, 4.0)
    b.finish_sketch()

    b.cmd(
        "solid.loft",
        sections=[{"sketch": sk_h0}, {"sketch": sk_h1}],
        operation="join",
        targets=["__spring_hook"],
    )

    sk_torus = b.create_sketch(
        plane={"origin": [0.0, 0.0, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_hook_torus",
    )
    b.sketch_circle([3.0, 0.0], radius=0.8)
    b.finish_sketch()
    b.cmd("solid.revolve", sketch=sk_torus, axis="Z", angle=360.0, operation="new", body_name="__hook_torus")
    b.move_matrix(["__hook_torus"], Mat4.translate(0.0, y_hook, z_top + 3.0) @ Mat4.rotate_x(90.0))
    b.combine(target="__spring_hook", tools=["__hook_torus"], operation="cut")

    b.extrude(sk_clr, distance=2.0 * od, direction="symmetric", operation="cut", targets=["__spring_hook"])

    sk_clr_mir = b.create_sketch(
        plane={"origin": [0.0, 0.0, 0.0], "x_dir": [0.0, 1.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_clearance_mir",
    )
    b.sketch_polygon(_clearance_cut_pts(od, ao, cso, mirror_y=y_hook), closed=True)
    b.finish_sketch()
    b.extrude(sk_clr_mir, distance=2.0 * od, direction="symmetric", operation="cut", targets=["__spring_hook"])

    b.combine(target="rod_end", tools=["__spring_hook"], operation="join")

    # 6. Arm hole teardrop bore + front peak taper + rear chamfer
    r_arm = ad / 2.0
    tip_z = r_arm + 0.2 + 1.0 / math.sqrt(2.0)
    sin_t = r_arm / tip_z
    cos_t = math.sqrt(max(0.0, 1.0 - sin_t * sin_t))
    tx, tz = r_arm * cos_t, r_arm * sin_t

    sk_arm = b.create_sketch(
        plane={"origin": [0.0, ao, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_armhole",
    )
    b.cmd(
        "sketch.line",
        points=[[round(tx, 6), round(tz, 6)], [0.0, round(tip_z, 6)], [round(-tx, 6), round(tz, 6)]],
        closed=False,
        infer=False,
    )
    b.cmd("sketch.arc.center_point", center=[0.0, 0.0], start=[round(-tx, 6), round(tz, 6)], end=[round(tx, 6), round(tz, 6)])
    b.finish_sketch()
    b.extrude(sk_arm, distance=2.0 * sl, direction="negative", operation="new", body_name="__armhole")

    b.box(2.0 * od, ad, ad, center=[0.0, -ad / 2.0, 0.0], operation="new", body_name="__arm_taper")
    b.move_matrix(["__arm_taper"], Mat4.translate(0.0, ao, r_arm + 0.2) @ Mat4.rotate_x(-35.0))
    b.combine(target="__armhole", tools=["__arm_taper"], operation="cut")

    b.cone(
        diameter=ad,
        top_diameter=ad + 2.0,
        height=2.0,
        base=[0.0, ao + sl - 1.5, 0.0],
        axis="Y",
        operation="join",
        targets=["__armhole"],
    )
    b.combine(target="rod_end", tools=["__armhole"], operation="cut")

    b.assign_appearance(["rod_end"], "printed_purple")
    return b.steps
