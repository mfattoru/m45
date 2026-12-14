"""SolidCraft model for frame/vertex.scad (lower and upper variants)."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder


def _vertex_block_polygon(styled: bool = True) -> list[list[float]]:
    """Compute exact 2D polygon of vertex_block() before z in [-5, 45] extrusion.

    square([140,120]) at [0,-30] -> x in [-70, 70], y in [-90, 30]
    minus:
      i in [-1, 1]: rotate(60*i) translate([0, 10*sqrt(3)+68]) square([160, 80], center=true)
      i in [-1, 1]: rotate(30*i) translate([0, -110]) square([160, 80], center=true)
      translate([0, -94]) square([160, 80], center=true)
    When styled=True, clips sharp front-outer corners at (±35, 30) with 30-deg corner flats.
    """
    poly: list[tuple[float, float]] = [(-70.0, -90.0), (70.0, -90.0), (70.0, 30.0), (-70.0, 30.0)]

    def clip_halfplane(pts: list[tuple[float, float]], nx: float, ny: float, c: float) -> list[tuple[float, float]]:
        """Keep points with nx*x + ny*y <= c."""
        if not pts:
            return []
        out: list[tuple[float, float]] = []
        n = len(pts)
        for i in range(n):
            p1 = pts[i]
            p2 = pts[(i + 1) % n]
            d1 = nx * p1[0] + ny * p1[1] - c
            d2 = nx * p2[0] + ny * p2[1] - c
            if d1 <= 1e-9:
                out.append(p1)
                if d2 > 1e-9:
                    t = d1 / (d1 - d2)
                    out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
            elif d2 <= 1e-9:
                t = d1 / (d1 - d2)
                out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
        return out

    # Bottom cut: y >= -54 -> -y <= 54
    poly = clip_halfplane(poly, 0.0, -1.0, 54.0)

    # Top-side 60-deg cuts: rotate(60*i) keeps y_rot <= 10*sqrt(3) + 25 + 3 = 10*sqrt(3) + 28
    c60 = 10.0 * math.sqrt(3.0) + 28.0
    for i in (-1.0, 1.0):
        ang = math.radians(60.0 * i)
        # y_rot = -x*sin(ang) + y*cos(ang) <= c60
        poly = clip_halfplane(poly, -math.sin(ang), math.cos(ang), c60)

    # Bottom-side 30-deg cuts: rotate(30*i) keeps y_rot >= -70 -> -y_rot <= 70
    for i in (-1.0, 1.0):
        ang = math.radians(30.0 * i)
        # -y_rot = x*sin(ang) - y*cos(ang) <= 70
        poly = clip_halfplane(poly, math.sin(ang), -math.cos(ang), 70.0)

    if styled:
        # 30-deg outer corner flats: ±x*sin(30°) + y*cos(30°) <= 41.0
        s30, c30 = math.sin(math.radians(30.0)), math.cos(math.radians(30.0))
        poly = clip_halfplane(poly, s30, c30, 41.0)
        poly = clip_halfplane(poly, -s30, c30, 41.0)

    return [[round(x, 6), round(y, 6)] for x, y in poly]


def _cavity_polygon(off: float = 0.0, end: float = 60.0) -> list[list[float]]:
    """Exact 2D polygon of cavity_profile(off, end) in top_vertex_block."""
    # intersection of:
    #   1. x in [-75, 75], y in [-end, -off]
    #   2. hull { for i=[0,1] mirror([i,0]) rotate(-60) translate([95, 10*sqrt(3)+15-40+3]) square([160, 30], center=true) }
    # Look at #2: for i=0 (unmirrored), rotate(-60) of rect centered at [95, 10*sqrt(3)-22]:
    # y_local goes from (10*sqrt(3)-22)-15 = 10*sqrt(3)-37 to 10*sqrt(3)-7.
    # Its top boundary (closest to origin) is y_local <= 10*sqrt(3) - 7 = -7 + 17.3205 = +10.3205,
    # Wait: the two rects are HUGE (160x30) rotated +-60 deg, intersecting near the middle, and their hull covers
    # the wedge between them! Let's compute exact vertices of both rects and take their 2D convex hull, then clip to y in [-end, -off], x in [-75, 75]!
    from cad.solidcraft.lower_plate import _convex_hull_2d

    cy = 10.0 * math.sqrt(3.0) + 15.0 - 40.0 + 3.0  # 17.3205 - 22 = -4.67949
    corners_local = [
        (95.0 - 80.0, cy - 15.0),
        (95.0 + 80.0, cy - 15.0),
        (95.0 + 80.0, cy + 15.0),
        (95.0 - 80.0, cy + 15.0),
    ]
    ang = math.radians(-60.0)
    ca, sa = math.cos(ang), math.sin(ang)
    pts_all: list[list[float]] = []
    for lx, ly in corners_local:
        rx, ry = lx * ca - ly * sa, lx * sa + ly * ca
        pts_all.append([rx, ry])
        pts_all.append([-rx, ry])
    hull = _convex_hull_2d(pts_all)

    # Clip hull to x in [-75, 75], y in [-end, -off]
    poly = [(p[0], p[1]) for p in hull]

    def clip(pts: list[tuple[float, float]], nx: float, ny: float, c: float) -> list[tuple[float, float]]:
        out: list[tuple[float, float]] = []
        n = len(pts)
        for i in range(n):
            p1, p2 = pts[i], pts[(i + 1) % n]
            d1 = nx * p1[0] + ny * p1[1] - c
            d2 = nx * p2[0] + ny * p2[1] - c
            if d1 <= 1e-9:
                out.append(p1)
                if d2 > 1e-9:
                    t = d1 / (d1 - d2)
                    out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
            elif d2 <= 1e-9:
                t = d1 / (d1 - d2)
                out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
        return out

    poly = clip(poly, 1.0, 0.0, 75.0)
    poly = clip(poly, -1.0, 0.0, 75.0)
    poly = clip(poly, 0.0, 1.0, -off)
    poly = clip(poly, 0.0, -1.0, end)
    return [[round(x, 6), round(y, 6)] for x, y in poly]


def _undercut_cross_section(r: float, a_deg: float = 30.0) -> list[list[float]]:
    """Exact 4-point 2D cross section of vertex.scad undercut(l, r, a=30)."""
    ta = math.tan(math.radians(a_deg))
    s = r / (1.0 - ta)
    pts_0 = [
        (s * (1.0 - ta), 0.0),
        (s * (-ta), s * ta),
        (s * (-1.0 - ta), 0.0),
        (s * (-ta), -s * ta),
    ]
    c45 = math.cos(math.radians(45.0))
    return [[round((x - y) * c45, 6), round((x + y) * c45, 6)] for x, y in pts_0]


def _cut_extrusion_slot(
    b: SolidCraftBuilder,
    t: Mat4,
    dims: tuple[float, float, float],
    sc: float,
    cc: float,
    target: str,
) -> None:
    """Cut extrusion_slot([dx, dy, dz]) transformed by t."""
    dx, dy, dz = dims
    hx, hy, hz = dx / 2.0, dy / 2.0, dz / 2.0
    # Main clearance box: [dx + 2*sc, dy + 2*sc, dz + 2*sc] centered
    b.extrude_t(
        t @ Mat4.translate(0.0, 0.0, -(hz + sc)),
        lambda bld: bld.sketch_rect_center(0.0, 0.0, 2.0 * (hx + sc), 2.0 * (hy + sc)),
        distance=2.0 * (hz + sc),
        operation="cut",
        targets=[target],
    )
    if cc <= 0:
        return

    # Corner undercuts along Z, Y, X (4 edges each)
    uc_pts = _undercut_cross_section(cc, 30.0)
    # 1. Along Z at (±hx, ±hy)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            t_uc = t @ Mat4.translate(sx * hx, sy * hy, 0.0) @ Mat4.mirror((1.0 if sx < 0 else 0.0, 0.0, 0.0)) @ Mat4.mirror((0.0, 1.0 if sy < 0 else 0.0, 0.0))
            b.extrude_t(t_uc, lambda bld, p=uc_pts: bld.sketch_polygon(p, closed=True), distance=dz + 2.0 * cc, center=True, operation="cut", targets=[target])
    # 2. Along Y at (±hx, ±hz)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            t_uc = t @ Mat4.translate(sx * hx, 0.0, sz * hz) @ Mat4.mirror((1.0 if sx < 0 else 0.0, 0.0, 0.0)) @ Mat4.mirror((0.0, 0.0, 1.0 if sz < 0 else 0.0)) @ Mat4.rotate((90.0, 0.0, 0.0))
            b.extrude_t(t_uc, lambda bld, p=uc_pts: bld.sketch_polygon(p, closed=True), distance=dy + 2.0 * cc, center=True, operation="cut", targets=[target])
    # 3. Along X at (±hy, ±hz)
    for sy in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            t_uc = t @ Mat4.translate(0.0, sy * hy, sz * hz) @ Mat4.mirror((0.0, 1.0 if sy < 0 else 0.0, 0.0)) @ Mat4.mirror((0.0, 0.0, 1.0 if sz < 0 else 0.0)) @ Mat4.rotate((0.0, -90.0, 0.0))
            b.extrude_t(t_uc, lambda bld, p=uc_pts: bld.sketch_polygon(p, closed=True), distance=dx + 2.0 * cc, center=True, operation="cut", targets=[target])


def _cut_delta_column_and_end_holes(
    b: SolidCraftBuilder,
    top: bool,
    sc: float,
    cc: float,
    hd1: float,
    hd2: float,
    target: str,
) -> None:
    # --- delta_column_holes(top) ---
    z_slot = 40.0 - 45.0 / 2.0 if top else 45.0 / 2.0
    _cut_extrusion_slot(b, Mat4.translate(0.0, 0.0, z_slot), (20.0, 40.0, 45.0), sc=sc, cc=cc, target=target)

    z_cube = 40.0 - 50.0 / 2.0 if top else 50.0 / 2.0
    b.box(20.0, 40.0, 50.0, center=[0.0, 0.0, z_cube], operation="cut", targets=[target])

    t_col = Mat4.translate(0.0, 0.0, 20.0)
    if top:
        t_col = t_col @ Mat4.mirror((0.0, 0.0, 1.0))
    t_col = t_col @ Mat4.translate(0.0, 0.0, -20.0)

    for y in (-10.0, 10.0):
        for z in (10.0, 30.0):
            for j in (0, 1):
                t_h = t_col @ Mat4.translate(0.0, y, z)
                if j == 1:
                    t_h = t_h @ Mat4.mirror((1.0, 0.0, 0.0))
                t_h = t_h @ Mat4.rotate((0.0, 90.0, 0.0))
                b.cut_tdcyl(t_h, d=hd1, h=200.0, a=135.0, target=target)
                b.cut_tdcyl(t_h @ Mat4.translate(0.0, 0.0, 14.0), d=hd2, h=200.0, a=135.0, target=target)

    for z in (10.0, 30.0):
        for j in (0, 1):
            if not top or j == 0:
                t_h = t_col @ Mat4.translate(0.0, 0.0, z)
                if j == 1:
                    t_h = t_h @ Mat4.mirror((0.0, 1.0, 0.0))
                t_h = t_h @ Mat4.rotate((-90.0, 0.0, 0.0))
                b.cut_tdcyl(t_h, d=hd1, h=200.0, a=180.0, target=target)
                b.cut_tdcyl(t_h @ Mat4.translate(0.0, 0.0, 24.0), d=hd2, h=200.0, a=180.0, target=target)

    for y in (-10.0, 10.0):
        t_tap = t_col @ Mat4.translate(0.0, y, 0.0)
        b.cut_tdcyl(t_tap, d=hd1 if top else hd2, h=200.0, a=180.0, center=True, target=target)

    # --- delta_end_holes(top) ---
    short = math.sqrt(3.0) * (332.0 / 2.0 + 20.0) - 250.0
    for i in (0, 1):
        t_end = t_col
        if i == 1:
            t_end = t_end @ Mat4.mirror((1.0, 0.0, 0.0))
        t_end = t_end @ Mat4.rotate_z(-60.0) @ Mat4.translate(0.0, 10.0 * math.sqrt(3.0), 0.0)

        t_slot = t_end @ Mat4.translate(short / 2.0 + 17.0, 10.0, 20.0)
        _cut_extrusion_slot(b, t_slot, (34.0, 20.0, 40.0), sc=sc, cc=cc, target=target)

        for z in (10.0, 30.0):
            t_h1 = t_end @ Mat4.translate(52.0, 10.0, z) @ Mat4.rotate((-90.0, 0.0, 0.0))
            b.cut_tdcyl(t_h1, d=hd1, h=200.0, a=225.0, target=target)
            b.cut_tdcyl(t_h1 @ Mat4.translate(0.0, 0.0, 12.0), d=hd2, h=200.0, a=225.0, target=target)

        if top:
            for x in (45.0, 60.0):
                t_h2 = t_end @ Mat4.translate(x, 10.0, 30.0) @ Mat4.rotate((90.0, 0.0, 0.0))
                b.cut_tdcyl(t_h2, d=hd1, h=200.0, a=-45.0, target=target)
                b.cut_tdcyl(t_h2 @ Mat4.translate(0.0, 0.0, 14.0), d=hd2, h=200.0, a=-45.0, target=target)
        else:
            t_h2 = t_end @ Mat4.translate(45.0, 10.0, 30.0) @ Mat4.rotate((90.0, 0.0, 0.0))
            b.cut_tdcyl(t_h2, d=hd1, h=200.0, a=-45.0, target=target)
            b.cut_tdcyl(t_h2 @ Mat4.translate(0.0, 0.0, 14.0), d=hd2, h=200.0, a=-45.0, target=target)


def _apply_vertex_styling(
    b: SolidCraftBuilder,
    top: bool,
    hd2: float,
    target: str,
) -> None:
    """Apply 45°-printable chamfers, recessed 45°-walled pockets, grooves, and cbore bevels."""
    s2 = math.sqrt(2.0)

    # 1. Top/bottom 45° outer rim chamfers (never touching bed-contact landing t_c2 / t_tc)
    if not top:
        # vertex_lower: 4.0 mm 45° chamfer along top-front edge (y=30, z=45)
        t_front_ch = Mat4.translate(0.0, 30.0, 45.0) @ Mat4.rotate((45.0, 0.0, 0.0))
        b.extrude_t(
            t_front_ch,
            lambda bld: bld.sketch_rect_center(0.0, 0.0, 120.0, 4.0 * s2),
            distance=4.0 * s2,
            center=True,
            operation="cut",
            targets=[target],
        )
    else:
        # vertex_upper: 4.0 mm 45° chamfer along bottom-front edge (y=30, z=-5)
        t_front_ch = Mat4.translate(0.0, 30.0, -5.0) @ Mat4.rotate((45.0, 0.0, 0.0))
        b.extrude_t(
            t_front_ch,
            lambda bld: bld.sketch_rect_center(0.0, 0.0, 120.0, 4.0 * s2),
            distance=4.0 * s2,
            center=True,
            operation="cut",
            targets=[target],
        )

    # 3.5 mm 45° chamfers along top (z=45) and bottom (z=-5) edges of both 60° outer flanks
    for i in (0, 1):
        t_fl = Mat4.mirror((1.0, 0.0, 0.0)) if i == 1 else Mat4()
        t_fl = t_fl @ Mat4.rotate_z(-60.0) @ Mat4.translate(0.0, 10.0 * math.sqrt(3.0) + 28.0, 0.0)
        for z_edge in (-5.0, 45.0):
            t_ch = t_fl @ Mat4.translate(30.0, 0.0, z_edge) @ Mat4.rotate((45.0, 0.0, 0.0))
            b.extrude_t(
                t_ch,
                lambda bld: bld.sketch_rect_center(0.0, 0.0, 120.0, 3.5 * s2),
                distance=3.5 * s2,
                center=True,
                operation="cut",
                targets=[target],
            )

    # 2. Recessed 45°-walled accent pockets on front spine (y=30)
    # vertex_lower: z in [11, 37] (center z=24); vertex_upper: z in [3, 29] (center z=16)
    z_pock = 16.0 if top else 24.0
    for sx in (-1.0, 1.0):
        cx = sx * 19.5
        sk_in = b.create_sketch(
            plane={"origin": [cx, 28.4, z_pock], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
            name=f"sk_vpock_in_{int(sx)}",
        )
        b.sketch_rect_center(0.0, 0.0, 12.8, 22.8)
        b.finish_sketch()
        sk_out = b.create_sketch(
            plane={"origin": [cx, 30.0, z_pock], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
            name=f"sk_vpock_out_{int(sx)}",
        )
        b.sketch_rect_center(0.0, 0.0, 16.0, 26.0)
        b.finish_sketch()
        b.cmd("solid.loft", sections=[{"sketch": sk_in}, {"sketch": sk_out}], operation="cut", targets=[target])
        # Overshoot box outside y=30.0 for clean outer face break
        b.box(16.0, 2.0, 26.0, center=[cx, 31.0, z_pock], operation="cut", targets=[target])

    # 3. Recessed 45°-walled accent channel along 60° outer flanks (between z=10 and z=30 cbore rows)
    for i in (0, 1):
        t_fl = Mat4.mirror((1.0, 0.0, 0.0)) if i == 1 else Mat4()
        t_fl = t_fl @ Mat4.rotate_z(-60.0) @ Mat4.translate(28.5, 10.0 * math.sqrt(3.0), 20.0)
        t_in = t_fl @ Mat4.translate(0.0, 26.5, 0.0) @ Mat4.rotate((-90.0, 0.0, 0.0))
        t_out = t_fl @ Mat4.translate(0.0, 28.0, 0.0) @ Mat4.rotate((-90.0, 0.0, 0.0))
        sk_fin, _ = b.create_sketch_t(t_in, name=f"sk_flank_in_{i}")
        b.sketch_rect_center(0.0, 0.0, 52.0, 2.0)
        b.finish_sketch()
        sk_fout, _ = b.create_sketch_t(t_out, name=f"sk_flank_out_{i}")
        b.sketch_rect_center(0.0, 0.0, 55.0, 5.0)
        b.finish_sketch()
        b.cmd("solid.loft", sections=[{"sketch": sk_fin}, {"sketch": sk_fout}], operation="cut", targets=[target])
        b.extrude_t(
            t_out,
            lambda bld: bld.sketch_rect_center(0.0, 0.0, 55.0, 5.0),
            distance=2.0,
            operation="cut",
            targets=[target],
        )

    # 4. Counterbore entry chamfers (0.8 mm 45° bevels on outer perpendicular counterbores)
    t_col = Mat4.translate(0.0, 0.0, 20.0)
    if top:
        t_col = t_col @ Mat4.mirror((0.0, 0.0, 1.0))
    t_col = t_col @ Mat4.translate(0.0, 0.0, -20.0)

    # Front spine counterbores (y=30)
    for z in (10.0, 30.0):
        zw = (40.0 - z) if top else z
        b.cone(
            diameter=hd2,
            top_diameter=hd2 + 2.0,
            height=1.0,
            base=[0.0, 29.2, zw],
            axis="Y",
            operation="cut",
            targets=[target],
        )

    # 60° flank perpendicular counterbores (x_end=52, y_end=28.0)
    for i in (0, 1):
        t_end = t_col
        if i == 1:
            t_end = t_end @ Mat4.mirror((1.0, 0.0, 0.0))
        t_end = t_end @ Mat4.rotate_z(-60.0) @ Mat4.translate(0.0, 10.0 * math.sqrt(3.0), 0.0)
        for z in (10.0, 30.0):
            p_base = t_end.point((52.0, 27.2, z))
            p_tip = t_end.point((52.0, 28.2, z))
            ax = [p_tip[0] - p_base[0], p_tip[1] - p_base[1], p_tip[2] - p_base[2]]
            b.cone(
                diameter=hd2,
                top_diameter=hd2 + 2.0,
                height=1.0,
                base=p_base,
                axis=ax,
                operation="cut",
                targets=[target],
            )

    # 5. Diagonal V-grooves on vertex_lower top-front brow (matching vertex_upper groove motif)
    if not top:
        for x in (-16.0, -8.0, 0.0, 8.0, 16.0):
            t_gr = (
                Mat4.translate(x, 28.2, 43.2)
                @ Mat4.rotate((-45.0, 0.0, 0.0))
                @ Mat4.rotate_z(45.0)
            )
            b.extrude_t(
                t_gr,
                lambda bld: bld.sketch_rect_center(0.0, 0.0, 2.4, 2.4),
                distance=12.0,
                center=True,
                operation="cut",
                targets=[target],
            )


def build(
    position: str = "lower",
    print_orientation: bool = True,
    sc: float = 0.025,
    cc: float = 0.6,
    hd1: float = 5.3,
    hd2: float = 10.6,
    belt_width: int = 9,
    styled: bool = True,
) -> list[dict[str, Any]]:
    if position not in ("lower", "upper"):
        raise ValueError(f"position must be 'lower' or 'upper', got {position!r}")

    b = SolidCraftBuilder()
    b.add_param("sc", sc, "mm", "Side clearance for extrusion slots")
    b.add_param("cc", cc, "mm", "Corner clearance for extrusion slots")
    b.add_param("hd1", hd1, "mm", "Screw hole diameter")
    b.add_param("hd2", hd2, "mm", "Washer/head counterbore diameter")
    b.add_param("belt_width", belt_width, "mm", "Belt width")

    body_name = f"vertex_{position}"
    vblock_poly = _vertex_block_polygon(styled=styled)

    if position == "lower":
        sk_vb = b.create_sketch("XY", offset=-5.0, name="sk_vertex_block")
        b.sketch_polygon(vblock_poly, closed=True)
        b.finish_sketch()
        b.extrude(sk_vb, distance=50.0, operation="new", body_name=body_name)

        _cut_delta_column_and_end_holes(b, top=False, sc=sc, cc=cc, hd1=hd1, hd2=hd2, target=body_name)

        if styled:
            _apply_vertex_styling(b, top=False, hd2=hd2, target=body_name)

        # Two 45-deg trim cuts (applied last so bed-contact landing t_c2 stays crisp)
        t_c1 = Mat4.rotate((-45.0, 0.0, 0.0)) @ Mat4.translate(0.0, -80.0 - 45.0 - 5.0, 0.0)
        b.extrude_t(t_c1, lambda bld: bld.sketch_rect_center(0.0, 0.0, 160.0, 160.0), distance=160.0, center=True, operation="cut", targets=[body_name])
        t_c2 = Mat4.rotate((-45.0, 0.0, 0.0)) @ Mat4.translate(0.0, 96.0, 0.0)
        b.extrude_t(t_c2, lambda bld: bld.sketch_rect_center(0.0, 0.0, 160.0, 160.0), distance=160.0, center=True, operation="cut", targets=[body_name])

        if print_orientation:
            b.move_t([body_name], Mat4.rotate((-45.0, 0.0, 0.0)))

    else:
        # top_vertex_block: rotate([0, 180, 0]) { difference { rotate([0, 180, 0]) vertex_block(); ... } }
        # First build vertex_block rotated [0, 180, 0] (so z in [-45, +5], x flipped)
        sk_vb = b.create_sketch("XY", offset=-5.0, name="sk_vertex_block")
        b.sketch_polygon(vblock_poly, closed=True)
        b.finish_sketch()
        b.extrude(sk_vb, distance=50.0, operation="new", body_name=body_name)
        b.move_t([body_name], Mat4.rotate((0.0, 180.0, 0.0)))

        # Rail cutout: translate([-6.2, -28.2, -40]) cube([12.4, 8.4, 40])
        b.box(12.4, 8.4, 40.0, corner=[-6.2, -28.2, -40.0], operation="cut", targets=[body_name])

        # Belt path cutouts: for i in [0,1] mirror([i,0,0]) translate([10,-13,0]) polygon(...)
        w, l_bp = 14.0 + (2.5 if belt_width == 9 else 0.0), 20.0
        bp_pts = [[0.0, -l_bp / 2.0], [w / 2.0, -l_bp / 2.0 - w / 3.0], [w, -l_bp / 2.0], [w, l_bp / 2.0], [w / 2.0, l_bp / 2.0], [0.0, l_bp / 2.0]]
        for sx in (1.0, -1.0):
            pts = [[sx * (10.0 + px), -13.0 + py] for px, py in bp_pts]
            if sx < 0:
                pts = list(reversed(pts))
            sk_bp = b.create_sketch("XY", offset=-50.0, name=f"sk_bp_{int(sx)}")
            b.sketch_polygon(pts, closed=True)
            b.finish_sketch()
            b.extrude(sk_bp, distance=100.0, operation="cut", targets=[body_name])

        # Main cavity: translate([0,0,-30]) linear_extrude(height=50) cavity_profile(0, 60)
        sk_cav = b.create_sketch("XY", offset=-30.0, name="sk_main_cavity")
        b.sketch_polygon(_cavity_polygon(off=0.0, end=60.0), closed=True)
        b.finish_sketch()
        b.extrude(sk_cav, distance=50.0, operation="cut", targets=[body_name])

        # Endstop cavity: translate([0,0,-40]) linear_extrude(height=50) cavity_profile(32, 50)
        sk_ecav = b.create_sketch("XY", offset=-40.0, name="sk_endstop_cavity")
        b.sketch_polygon(_cavity_polygon(off=32.0, end=50.0), closed=True)
        b.finish_sketch()
        b.extrude(sk_ecav, distance=50.0, operation="cut", targets=[body_name])

        # Endstop mount: translate([0, -50, -34]) rotate([90,0,0]) linear_extrude(height=10, center=true)
        t_em = Mat4.translate(0.0, -50.0, -34.0) @ Mat4.rotate((90.0, 0.0, 0.0))
        for i in (-1.0, 1.0):
            b.cut_tdcyl(t_em @ Mat4.translate(9.5 * i, 0.0, 0.0), d=3.2, h=10.0, a=0.0, center=True, target=body_name)
        b.extrude_t(
            t_em @ Mat4.translate(0.0, 2.0, 0.0),
            lambda bld: bld.sketch_rect_center(0.0, 0.0, 12.2, 10.2),
            distance=10.0,
            center=True,
            operation="cut",
            targets=[body_name],
        )

        # Rotate [0, 180, 0] back to assembly frame
        b.move_t([body_name], Mat4.rotate((0.0, 180.0, 0.0)))

        # Column and end holes (top=True)
        _cut_delta_column_and_end_holes(b, top=True, sc=sc, cc=cc, hd1=hd1, hd2=hd2, target=body_name)

        if styled:
            _apply_vertex_styling(b, top=True, hd2=hd2, target=body_name)

        # 45-deg trim cut: translate([0,0,40]) rotate([0,180,0]) rotate([-45,0,0]) translate([0,96,0]) cube(160,center=true)
        t_tc = (
            Mat4.translate(0.0, 0.0, 40.0)
            @ Mat4.rotate((0.0, 180.0, 0.0))
            @ Mat4.rotate((-45.0, 0.0, 0.0))
            @ Mat4.translate(0.0, 96.0, 0.0)
        )
        b.extrude_t(t_tc, lambda bld: bld.sketch_rect_center(0.0, 0.0, 160.0, 160.0), distance=160.0, center=True, operation="cut", targets=[body_name])

        # 9 diagonal grooves: for x in [-32..32 step 8]
        for x in range(-32, 33, 8):
            t_gr = (
                Mat4.translate(0.0, 0.0, 40.0)
                @ Mat4.rotate((0.0, 180.0, 0.0))
                @ Mat4.translate(float(x), 0.0, 0.0)
                @ Mat4.rotate((-45.0, 0.0, 0.0))
                @ Mat4.translate(0.0, 3.0 + 15.0 + 1.0, 0.0)
                @ Mat4.rotate_z(45.0)
            )
            b.extrude_t(t_gr, lambda bld: bld.sketch_rect_center(0.0, 0.0, 6.0, 6.0), distance=160.0, center=True, operation="cut", targets=[body_name])

        if print_orientation:
            b.move_t([body_name], Mat4.rotate((-45.0, 0.0, 0.0)) @ Mat4.rotate((0.0, 180.0, 0.0)))

    b.assign_appearance([body_name], "printed_black")
    return b.steps
