"""SolidCraft models for Semitruck Noncannonical (HGX v1) extruder (noncannonical.scad + headcannon.scad)."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder, hexagon_points

# Noncannonical HGX v1 parameters (noncannonical.scad)
FD = 1.75
FR = FD / 2.0  # 0.875
HOD = 18.00
HOR = HOD / 2.0  # 9.00
HD = 17.37
BITE = 0.15
HR = HD / 2.0 - BITE  # 8.535
WWOD = 19.5
WWPD = 18.0
WWR = WWPD / 2.0  # 9.0
IBD = 6.0
BR = IBD / 2.0  # 3.0
IBA = 28.0
IPL = 0.07
WOD = 7.0
WR = 2.92
WL = 10.5
WSL = 1.7
SA = -15.0
WBA = [-15.0]
WWBP = [(6.0, -12.8), (-2.5, 6.8)]
WBD = 8.0
WBT = 3.5

OFS = -(HR + 2.0 * FR + BR) * (1.0 - math.cos(math.radians(IBA / 2.0)))
X_HOB = HR + FR + OFS  # ~9.015376
X_WORM = X_HOB + WWR + WR  # ~20.935376
Y_WORM = -5.0  # -3/2 - 1 - 5/2


def _convex_hull_2d(points: list[tuple[float, float]]) -> list[list[float]]:
    """Return CCW 2D convex hull of points using Andrew's monotone chain."""
    pts = sorted(set((round(x, 6), round(y, 6)) for x, y in points))
    if len(pts) <= 2:
        return [[x, y] for x, y in pts]

    def cross(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[float, float]] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 1e-9:
            lower.pop()
        lower.append(p)
    upper: list[tuple[float, float]] = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 1e-9:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    return [[x, y] for x, y in hull]


def _rect_pts(cx: float, cy: float, w: float, h: float, deg: float = 0.0) -> list[tuple[float, float]]:
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    hw, hh = w / 2.0, h / 2.0
    out = []
    for lx, ly in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
        out.append((cx + lx * c - ly * s, cy + lx * s + ly * c))
    return out


def _circle_pts(cx: float, cy: float, d: float, n: int = 24) -> list[tuple[float, float]]:
    r = d / 2.0
    return [(cx + r * math.cos(2.0 * math.pi * i / n), cy + r * math.sin(2.0 * math.pi * i / n)) for i in range(n)]


def _hex_pts_tuple(cx: float, cy: float, w: float, deg: float = 0.0) -> list[tuple[float, float]]:
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    out = []
    for px, py in hexagon_points(w=w):
        out.append((cx + px * c - py * s, cy + px * s + py * c))
    return out


def _extrude_base_profile(
    b: SolidCraftBuilder,
    z0: float,
    height: float,
    top: bool,
    operation: str,
    body_name: str | None = None,
    targets: list[str] | None = None,
    tag: str = "main",
) -> None:
    """Build base_profile(top) from headcannon.scad as union of exact 2D convex hull regions."""
    # Sub-region 1: mounting tab / circle + hull to wheel left edge ([X_HOB - 3, -3], 5x19)
    left_pts = _rect_pts(X_HOB - 3.0, -3.0, 5.0, 19.0)
    if not top:
        tab_pts = _rect_pts(0.0, 0.0, 18.0, 10.0, deg=SA - 90.0)
        t_rot = Mat4.rotate_z(SA - 90.0)
        half_tab_c = t_rot.point((0.0, 5.0, 0.0))
        hull1_pts = _convex_hull_2d(_rect_pts(half_tab_c[0], half_tab_c[1], 18.0, 1.0, deg=SA - 90.0) + left_pts)
    else:
        tab_pts = []
        hull1_pts = _convex_hull_2d(_circle_pts(0.0, 0.0, 10.0) + left_pts)

    # Sub-region 2: center wheel block [X_HOB, -3] 11x19
    mid_pts = [[p[0], p[1]] for p in _rect_pts(X_HOB, -3.0, 11.0, 19.0)]

    # Sub-region 3: right hull (square([3,19]) at [X_HOB+7, -3] + worm circle(d=WBD+5) + wba bolt boss)
    right_sq = _rect_pts(X_HOB + 7.0, -3.0, 3.0, 19.0)
    worm_circ = _circle_pts(X_WORM, Y_WORM, WBD + 5.0)
    right_pts = right_sq + worm_circ
    for a in WBA:
        t_wb = Mat4.translate(X_WORM, Y_WORM, 0.0) @ Mat4.rotate_z(a)
        bc = t_wb.point((0.0, WBD / 2.0 + 3.0, 0.0))
        if top:
            right_pts.extend(_circle_pts(bc[0], bc[1], 5.0))
        else:
            right_pts.extend(_hex_pts_tuple(bc[0], bc[1], 7.0, deg=SA))
    hull2_pts = _convex_hull_2d(right_pts)

    tgt = [body_name] if body_name else targets
    first_op = operation
    if tab_pts:
        sk_tab = b.create_sketch("XY", offset=z0, name=f"sk_bp_tab_{tag}")
        b.sketch_polygon([[p[0], p[1]] for p in tab_pts], closed=True)
        b.finish_sketch()
        b.extrude(sk_tab, distance=height, operation=first_op, body_name=body_name if first_op == "new" else None, targets=tgt if first_op != "new" else None)
        first_op = "join"

    sk_h1 = b.create_sketch("XY", offset=z0, name=f"sk_bp_h1_{tag}")
    b.sketch_polygon(hull1_pts, closed=True)
    b.finish_sketch()
    b.extrude(sk_h1, distance=height, operation=first_op, body_name=body_name if first_op == "new" else None, targets=tgt if first_op != "new" else None)

    sk_mid = b.create_sketch("XY", offset=z0, name=f"sk_bp_mid_{tag}")
    b.sketch_polygon(mid_pts, closed=True)
    b.finish_sketch()
    b.extrude(sk_mid, distance=height, operation="join", targets=tgt)

    sk_h2 = b.create_sketch("XY", offset=z0, name=f"sk_bp_h2_{tag}")
    b.sketch_polygon(hull2_pts, closed=True)
    b.finish_sketch()
    b.extrude(sk_h2, distance=height, operation="join", targets=tgt)

    # Wheel bolt bosses (wwbp)
    for wx, wy in WWBP:
        cx, cy = X_HOB + wx, wy
        if top:
            b.cylinder(diameter=5.0, height=height, base=[cx, cy, z0], axis="Z", operation="join", targets=tgt)
        else:
            sk_w = b.create_sketch("XY", offset=z0, name=f"sk_wwbp_{tag}_{wx:.1f}_{wy:.1f}")
            b.sketch_polygon([[p[0], p[1]] for p in _hex_pts_tuple(cx, cy, 7.0, deg=SA)], closed=True)
            b.finish_sketch()
            b.extrude(sk_w, distance=height, operation="join", targets=tgt)


def _cut_bearing_holders(b: SolidCraftBuilder, target: str) -> None:
    """Cut hob/wormwheel shaft + F3-8M pockets, worm F3-8M pockets, and idler M3 shaft holes."""
    wwbc = 0.05
    # Hob & wormwheel axis along -Y at [X_HOB, 0, 0]
    b.cylinder(diameter=3.0, height=16.0, base=[X_HOB, 5.0, 0.0], axis=[0.0, -1.0, 0.0], operation="cut", targets=[target])
    # Hob-side F3-8M (+Y side: y in [1.55, 5.05])
    b.cylinder(diameter=8.0 + 2.0 * wwbc, height=3.5, base=[X_HOB, 5.05, 0.0], axis=[0.0, -1.0, 0.0], operation="cut", targets=[target])
    b.cylinder(diameter=9.0 + 2.0 * wwbc, height=1.75, base=[X_HOB, 3.3, 0.0], axis=[0.0, -1.0, 0.0], operation="cut", targets=[target])
    # Wormwheel-side F3-8M (-Y side: y in [-11.05, -7.55])
    b.cylinder(diameter=8.0 + 2.0 * wwbc, height=3.5, base=[X_HOB, -7.55, 0.0], axis=[0.0, -1.0, 0.0], operation="cut", targets=[target])
    b.cylinder(diameter=9.0 + 2.0 * wwbc, height=1.75, base=[X_HOB, -7.55, 0.0], axis=[0.0, -1.0, 0.0], operation="cut", targets=[target])

    # Worm bearings at [X_WORM, Y_WORM]
    wbc = 0.12
    z_wb0 = -WL / 2.0 - WBT  # -8.75
    b.cylinder(diameter=WBD + 2.0 * wbc, height=WBT, base=[X_WORM, Y_WORM, z_wb0], axis="Z", operation="cut", targets=[target])
    b.cylinder(diameter=WBD + 1.0 + 2.0 * wbc, height=WBT - 1.2, base=[X_WORM, Y_WORM, z_wb0 + 1.2], axis="Z", operation="cut", targets=[target])
    z_wb1 = z_wb0 + WL + WBT + WSL  # +6.95
    b.cylinder(diameter=WBD + 1.0 + 2.0 * wbc, height=WBT - 1.2, base=[X_WORM, Y_WORM, z_wb1], axis="Z", operation="cut", targets=[target])
    b.cylinder(diameter=WBD + 2.0 * wbc, height=WBT, base=[X_WORM, Y_WORM, z_wb1], axis="Z", operation="cut", targets=[target])
    b.cylinder(diameter=WBD - 2.5, height=34.0, base=[X_WORM, Y_WORM, z_wb0 - 4.0], axis="Z", operation="cut", targets=[target])
    b.cylinder(diameter=0.8, height=WL + 2.0 * WBT + WSL, base=[X_WORM, Y_WORM + WBD / 2.0, z_wb0], axis="Z", operation="cut", targets=[target])

    # Idler M3 shaft holes
    for a in (-IBA / 2.0, IBA / 2.0):
        t_id = Mat4.translate(X_HOB, 0.0, 0.0) @ Mat4.rotate_y(a) @ Mat4.translate(-HR - 2.0 * FR - BR + IPL, 0.0, 0.0)
        b.cylinder(
            diameter=3.0,
            height=40.0,
            base=t_id.point((0.0, -20.0, 0.0)),
            axis=t_id.vec((0.0, 1.0, 0.0)),
            operation="cut",
            targets=[target],
        )


def _cut_gear_cuts(b: SolidCraftBuilder, target: str) -> None:
    b.cylinder(diameter=HOD + 1.0, height=3.5, base=[X_HOB, 1.75, 0.0], axis=[0.0, -1.0, 0.0], operation="cut", targets=[target])
    b.cylinder(diameter=WWOD + 0.6, height=6.3, base=[X_HOB, -1.7, 0.0], axis=[0.0, -1.0, 0.0], operation="cut", targets=[target])


def _cut_filament_cuts(b: SolidCraftBuilder, target: str) -> None:
    # Vertical filament path
    b.cylinder(diameter=2.1, height=4.0 * HR, base=[0.0, 0.0, -2.0 * HR], axis="Z", operation="cut", targets=[target])
    # Curved filament relief around hob: revolve circle(d=2.1) at radius (HR+FR) around Y-axis at [HR+FR-IPL+OFS, 0, 0]
    cx_arc = HR + FR - IPL + OFS
    torus_tool = "__fil_torus"
    sk_tor = b.create_sketch("XY", offset=0.0, name="sk_fil_torus")
    b.sketch_circle([cx_arc - (HR + FR), 0.0], diameter=2.1)
    b.finish_sketch()
    b.cmd(
        "solid.revolve",
        sketch=sk_tor,
        axis={"origin": [cx_arc, 0.0, 0.0], "dir": [0.0, 1.0, 0.0]},
        angle=360.0,
        operation="new",
        body_name=torus_tool,
    )
    b.box(2.0 * HR, 4.0 * FR, 2.0 * HR, center=[-HR, 0.0, 0.0], operation="intersect", targets=[torus_tool])
    b.combine(target, [torus_tool], operation="cut")


def _cut_idler_cuts(b: SolidCraftBuilder, target: str, mirror_y: bool = False, tops: bool = True) -> None:
    t_mir = Mat4.mirror([0.0, 1.0, 0.0]) if mirror_y else Mat4()
    for a in (-IBA / 2.0, IBA / 2.0):
        t_id = (
            t_mir
            @ Mat4.translate(X_HOB, 0.0, 0.0)
            @ Mat4.rotate_y(a)
            @ Mat4.translate(-HR - 2.0 * FR - BR + IPL, 0.0, 0.0)
            @ Mat4.rotate_x(90.0)
        )
        # Note: rotate_x(90) sends +Z_local -> -Y_world (unless mirror_y flips it to +Y_world).
        # Main MR63 pocket (z_local in [-1.4, +1.3], oval hull x=[0, -0.5])
        t_p = t_id @ Mat4.translate(0.0, 0.0, -1.4)
        b.extrude_t(
            t_p,
            lambda bld: bld.sketch_rounded_rect(2.0 * (BR + 0.3) + 0.5, 2.0 * (BR + 0.3), r=BR + 0.29, cx=-0.25, cy=0.0),
            distance=2.7,
            operation="cut",
            targets=[target],
        )
        # Centered bearing relief (z_local in [-1.0, +1.3])
        b.cylinder(
            radius=BR + 0.3,
            height=2.3,
            base=t_id.point((0.0, 0.0, -1.0)),
            axis=t_id.vec((0.0, 0.0, 1.0)),
            operation="cut",
            targets=[target],
        )
        if tops:
            b.cone(
                radius=BR + 0.3,
                top_radius=0.05,
                height=0.7 * (BR + 0.3),
                base=t_id.point((0.0, 0.0, 1.3)),
                axis=t_id.vec((0.0, 0.0, 1.0)),
                operation="cut",
                targets=[target],
            )


def _build_housing_common(b: SolidCraftBuilder, body: str) -> None:
    z_bot = -WL / 2.0 - 6.0  # -11.25
    z_top = WL / 2.0 + 6.0 + 5.0  # +16.25

    # 1. Core filament-path housing block (anchor body)
    b.box(5.0, 6.0, WL + 11.0, corner=[-3.0, -3.0, z_bot], operation="new", body_name=body)

    # 2. Bottom and top base profiles
    _extrude_base_profile(b, z_bot, 3.6, top=False, operation="join", targets=[body], tag="bot")
    _extrude_base_profile(b, z_top - 3.6, 3.6, top=True, operation="join", targets=[body], tag="top")

    # 3. Worm holder sides (Z from z_bot to z_bot + WL + 14 = 13.25)
    for a in WBA:
        t_wb = Mat4.translate(X_WORM, Y_WORM, 0.0) @ Mat4.rotate_z(a)
        bc = t_wb.point((0.0, WBD / 2.0 + 3.0, 0.0))
        b.cylinder(diameter=5.0, height=WL + 14.0, base=[bc[0], bc[1], z_bot], axis="Z", operation="join", targets=[body])
    b.cylinder(diameter=max(WOD + 1.5, WBD + 1.5), height=WL + 16.0, base=[X_WORM, Y_WORM, z_bot - 1.0], axis="Z", operation="cut", targets=[body])

    # 4. Wheel holder sides (Z from z_bot + 3 to z_bot + WL + 14 = -8.25..13.25)
    wh_z0 = z_bot + 3.0
    wh_h = WL + 11.0
    b.box(11.0, 4.0, wh_h, corner=[X_HOB - 5.5, 2.5, wh_z0], operation="join", targets=[body])
    b.box(11.0, 4.0, wh_h, corner=[X_HOB - 5.5, -12.5, wh_z0], operation="join", targets=[body])
    for wx, wy in WWBP:
        b.cylinder(diameter=5.0, height=wh_h, base=[X_HOB + wx, wy, wh_z0], axis="Z", operation="join", targets=[body])

    # 5. Top and bottom worm holders
    z_twh = WL / 2.0 + WSL + 1.5  # 8.45
    b.cone(diameter=WBD + 3.5, top_diameter=WBD + 5.0, height=0.9, base=[X_WORM, Y_WORM, z_twh], axis="Z", operation="join", targets=[body])
    b.cylinder(diameter=WBD + 5.0, height=11.0 - WSL - 1.5 - 0.9, base=[X_WORM, Y_WORM, z_twh + 0.9], axis="Z", operation="join", targets=[body])

    z_bwh = -WL / 2.0 - 1.5  # -6.75
    b.cone(diameter=WBD + 3.5, top_diameter=WBD + 5.0, height=0.9, base=[X_WORM, Y_WORM, z_bwh], axis=[0.0, 0.0, -1.0], operation="join", targets=[body])
    b.cylinder(diameter=WBD + 5.0, height=6.0 - 1.5 - 0.9, base=[X_WORM, Y_WORM, z_bwh - 0.9], axis=[0.0, 0.0, -1.0], operation="join", targets=[body])

    # 6. Reverse Bowden holder & filament path holder v2
    b.cylinder(diameter=10.0, height=5.0, base=[0.0, 0.0, WL / 2.0 + 3.0], axis="Z", operation="join", targets=[body])
    tmp_fph = "__fph_v2"
    _extrude_base_profile(b, z_top - 9.0, 5.4, top=True, operation="new", body_name=tmp_fph, tag="fph")
    b.box(100.0, 100.0, 20.0, center=[-50.0 + 6.0, 0.0, z_top - 6.0], operation="intersect", targets=[tmp_fph])
    b.combine(body, [tmp_fph], operation="join")

    # 7. All housing cuts
    _cut_bearing_holders(b, body)
    _cut_gear_cuts(b, body)
    _cut_filament_cuts(b, body)

    # Nut cuts (M3 hex pockets for idler insert screws)
    for a in (-IBA / 2.0, IBA / 2.0):
        t_nc = (
            Mat4.translate(X_HOB, 0.0, 0.0)
            @ Mat4.rotate_y(a)
            @ Mat4.translate(-HR - 2.0 * FR - BR + IPL, 4.0, 0.0)
            @ Mat4.rotate_x(-90.0)
            @ Mat4.rotate_z(-a)
        )
        b.extrude_t(
            t_nc,
            lambda bld: bld.sketch_polygon(hexagon_points(w=5.5), closed=True),
            distance=10.0,
            operation="cut",
            targets=[body],
        )

    # NF-Crazy M2.5 mount holes at rotate(SA) [0, +-6]
    for y_m in (-6.0, 6.0):
        pt = Mat4.rotate_z(SA).point((0.0, y_m, z_bot))
        b.cylinder(diameter=2.8, height=12.0, base=[pt[0], pt[1], z_bot - 1.0], axis="Z", operation="cut", targets=[body])
        b.cylinder(diameter=5.0, height=12.0, base=[pt[0], pt[1], z_bot + 1.6], axis="Z", operation="cut", targets=[body])

    # Bottom M2.5 hex nut traps & top M2.5 head recesses + through holes
    for wx, wy in WWBP:
        cx, cy = X_HOB + wx, wy
        b.extrude_t(
            Mat4.translate(cx, cy, z_bot - 1.0) @ Mat4.rotate_z(SA),
            lambda bld: bld.sketch_polygon(hexagon_points(w=5.1), closed=True),
            distance=3.4,
            operation="cut",
            targets=[body],
        )
        b.cylinder(diameter=5.2, height=3.0, base=[cx, cy, z_top - 2.2], axis="Z", operation="cut", targets=[body])
        b.cylinder(diameter=2.8, height=40.0, base=[cx, cy, z_bot - 5.0], axis="Z", operation="cut", targets=[body])

    for a in WBA:
        bc = (Mat4.translate(X_WORM, Y_WORM, 0.0) @ Mat4.rotate_z(a)).point((0.0, WBD / 2.0 + 3.0, 0.0))
        b.extrude_t(
            Mat4.translate(bc[0], bc[1], z_bot - 1.0) @ Mat4.rotate_z(SA),
            lambda bld: bld.sketch_polygon(hexagon_points(w=5.1), closed=True),
            distance=3.4,
            operation="cut",
            targets=[body],
        )
        # Top slotted recess at rotate(-15) hull([0,0],[0,5]) d=5.2
        b.extrude_t(
            Mat4.translate(bc[0], bc[1], z_top - 2.2) @ Mat4.rotate_z(-15.0),
            lambda bld: bld.sketch_rounded_rect(5.2, 5.2 + 5.0, r=2.59, cx=0.0, cy=2.5),
            distance=3.0,
            operation="cut",
            targets=[body],
        )
        b.cylinder(diameter=2.8, height=40.0, base=[bc[0], bc[1], z_bot - 5.0], axis="Z", operation="cut", targets=[body])

    # Reverse Bowden hole
    b.cone(diameter=2.0, top_diameter=6.0, height=2.0, base=[0.0, 0.0, z_top - 1.75], axis="Z", operation="cut", targets=[body])
    b.cylinder(diameter=4.2, height=9.0, base=[0.0, 0.0, z_top - 8.0], axis="Z", operation="cut", targets=[body])

    # Filament path insert slot & skylight hole
    b.box(5.1, 6.1, WL + 11.0, corner=[-3.05, -3.05, z_bot - 1.0], operation="cut", targets=[body])
    b.box(WWOD / 2.0 + 2.0, 9.0, 10.0, center=[X_HOB + 1.0, -3.0, WL / 2.0 + 8.0], operation="cut", targets=[body])


def build_bottom() -> list[dict[str, Any]]:
    """Build `semitruck_noncannonical_bottom` (Z <= 0 half)."""
    b = SolidCraftBuilder()
    body = "semitruck_noncannonical_bottom"
    _build_housing_common(b, body)
    b.box(120.0, 120.0, 100.0, center=[0.0, 0.0, -50.0], operation="intersect", targets=[body])
    b.assign_appearance([body], "printed_black")
    return b.steps


def build_top(print_orientation: bool = True) -> list[dict[str, Any]]:
    """Build `semitruck_noncannonical_top` (Z >= 0 half, optionally flipped 180 deg Y for printing)."""
    b = SolidCraftBuilder()
    body = "semitruck_noncannonical_top"
    _build_housing_common(b, body)
    b.box(120.0, 120.0, 100.0, center=[0.0, 0.0, -50.0], operation="cut", targets=[body])
    if print_orientation:
        b.move_matrix([body], Mat4.rotate_y(180.0))
    b.assign_appearance([body], "printed_black")
    return b.steps


def build_insert(print_orientation: bool = True) -> list[dict[str, Any]]:
    """Build `semitruck_noncannonical_insert` (filament path & idler insert)."""
    b = SolidCraftBuilder()
    body = "semitruck_noncannonical_insert"
    z_bot = -WL / 2.0 - 6.0  # -11.25

    # Vertical stem: 5x6 rounded r=0.4 at [-0.5, 0]
    sk_stem = b.create_sketch("XY", offset=z_bot, name="sk_ins_stem")
    b.sketch_rounded_rect(5.0, 6.0, r=0.4, cx=-0.5, cy=0.0)
    b.finish_sketch()
    b.extrude(sk_stem, distance=WL + 10.0, operation="new", body_name=body)

    # Bottom tapered lead-in cone (join overlapping 0.2 mm)
    b.cone(diameter=3.0, top_diameter=4.1, height=1.1, base=[0.0, 0.0, z_bot - 1.0], axis="Z", operation="join", targets=[body])

    # Side idler flange: Y in [0, 3], X in [-2*BR-2 = -8, 0], Z in [-2*BR-1 = -7, +7]
    b.extrude_t(
        Mat4.rotate_x(-90.0),
        lambda bld: bld.sketch_rounded_rect(2.0 * BR + 2.0, 4.0 * BR + 2.0, r=3.0, cx=-(BR + 1.0), cy=0.0),
        distance=3.0,
        operation="join",
        targets=[body],
    )

    _cut_bearing_holders(b, body)
    _cut_gear_cuts(b, body)
    _cut_idler_cuts(b, body, mirror_y=False, tops=True)
    _cut_filament_cuts(b, body)

    if print_orientation:
        b.move_matrix([body], Mat4.rotate_x(-90.0))
    b.assign_appearance([body], "printed_black")
    return b.steps


def build_insert_cover(print_orientation: bool = True) -> list[dict[str, Any]]:
    """Build `semitruck_noncannonical_insert_cover`."""
    b = SolidCraftBuilder()
    body = "semitruck_noncannonical_insert_cover"

    # Main cover body: hull of (2*br-1, 4*br+3) and (2*br+3, 4*br-1) at [-br-1-0.5, 0] -> octagon-like 9x15
    # Exact hull points for 5x15 and 9x11 centered at (-4.5, 0):
    cx_c = -(BR + 1.0) - 0.5  # -4.5
    hx1, hy1 = (2.0 * BR - 1.0) / 2.0, (4.0 * BR + 3.0) / 2.0  # 2.5, 7.5
    hx2, hy2 = (2.0 * BR + 3.0) / 2.0, (4.0 * BR - 1.0) / 2.0  # 4.5, 5.5
    cover_pts = [
        [cx_c + hx1, hy1],
        [cx_c - hx1, hy1],
        [cx_c - hx2, hy2],
        [cx_c - hx2, -hy2],
        [cx_c - hx1, -hy1],
        [cx_c + hx1, -hy1],
        [cx_c + hx2, -hy2],
        [cx_c + hx2, hy2],
    ]
    # Extrude in Y from -5.6 to +4.0
    b.extrude_t(
        Mat4.translate(0.0, -5.6, 0.0) @ Mat4.rotate_x(-90.0),
        lambda bld: bld.sketch_polygon(cover_pts, closed=True),
        distance=9.6,
        operation="new",
        body_name=body,
    )

    # Inlay pocket for main insert (Y from +4.1 down 3.15 -> Y in [0.95, 4.1]? Wait: headcannon line 497:
    # In rotate([-90,0,0]) { translate([0,0,4]) mirror([0,0,1]) linear_extrude(9.6); translate([0,0,-0.1]) linear_extrude(3.15); }
    # Notice translate([0,0,-0.1]) is NOT inside mirror([0,0,1])! So inlay is z_local in [-0.1, 3.05] -> Y_world in [-0.1, +3.05]!
    #Wait: let's double check line 497: translate([0,0,4]) mirror([0,0,1]) linear_extrude(9.6) spans z_local in [-5.6, +4.0]!
    # And inlay spans z_local in [-0.1, +3.05], hull of [0, 10] in X -> x in [-8, +10], z in [-7, +7] with r=3.2/3.0!
    b.extrude_t(
        Mat4.translate(0.0, -0.1, 0.0) @ Mat4.rotate_x(-90.0),
        lambda bld: bld.sketch_rounded_rect(2.0 * BR + 12.0, 4.0 * BR + 2.0, r=3.0, cx=-(BR + 1.0) + 5.0, cy=0.0),
        distance=3.15,
        operation="cut",
        targets=[body],
    )

    # Screw head hex holes (M3 nuts at y <= -3)
    for a in (-IBA / 2.0, IBA / 2.0):
        t_sh = (
            Mat4.translate(X_HOB, 0.0, 0.0)
            @ Mat4.rotate_y(a)
            @ Mat4.translate(-HR - 2.0 * FR - BR + IPL, -3.0, 0.0)
            @ Mat4.rotate_x(90.0)
            @ Mat4.rotate_z(a)
        )
        b.extrude_t(
            t_sh,
            lambda bld: bld.sketch_polygon(hexagon_points(w=5.5), closed=True),
            distance=20.0,
            operation="cut",
            targets=[body],
        )

    _cut_bearing_holders(b, body)
    _cut_gear_cuts(b, body)
    _cut_idler_cuts(b, body, mirror_y=True, tops=True)

    # Clear filament path slot & unprintable stub
    b.box(5.0, 6.1, 100.0, center=[-0.5, 0.0, 0.0], operation="cut", targets=[body])
    b.box(5.0, 6.1, 100.0, center=[-0.5, -5.0, 0.0], operation="cut", targets=[body])
    b.cylinder(diameter=1.0, height=3.4, base=[-2.0, -1.4, 0.0], axis="Y", operation="cut", targets=[body])

    if print_orientation:
        b.move_matrix([body], Mat4.rotate_y(-90.0))
    b.assign_appearance([body], "printed_black")
    return b.steps
