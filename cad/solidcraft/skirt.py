"""SolidCraft model for effector/skirt.scad."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder
from cad.solidcraft.lower_plate import _convex_hull_2d


def _miter_offset_polygon(pts: list[list[float]], delta: float) -> list[list[float]]:
    """Miter-offset a CCW convex polygon outward by delta (OpenSCAD offset(delta=...))."""
    n = len(pts)
    lines: list[tuple[float, float, float]] = []
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy)
        # Outward normal for CCW polygon is (dy/ln, -dx/ln)
        nx, ny = dy / ln, -dx / ln
        # Line equation: nx*x + ny*y = nx*x1 + ny*y1 + delta
        c = nx * x1 + ny * y1 + delta
        lines.append((nx, ny, c))

    out: list[list[float]] = []
    for i in range(n):
        a1, b1, c1 = lines[(i - 1) % n]
        a2, b2, c2 = lines[i]
        det = a1 * b2 - a2 * b1
        if abs(det) < 1e-12:
            out.append(list(pts[i]))
        else:
            x = (c1 * b2 - c2 * b1) / det
            y = (a1 * c2 - a2 * c1) / det
            out.append([round(x, 7), round(y, 7)])
    return out


def _shroud_base_polygon() -> list[list[float]]:
    # CCW order around origin:
    return [
        [-7.5, 21.0],
        [-14.5, 9.0],
        [-14.5, -3.5],
        [-8.0, -14.5],
        [8.0, -14.5],
        [14.5, -3.5],
        [14.5, 9.0],
        [7.5, 21.0],
    ]


def _foot_profile_2d(foot_length: float, out_angle: float) -> list[list[float]]:
    """Compute CCW polygon of foot_profile() in OpenSCAD (x_2d, y_2d) coordinates."""
    # hull() rotate(90 - out_angle) {
    #   translate([-9, -foot_length]) {
    #     square([1, foot_length]);
    #     translate([1,0]) rotate(out_angle) translate([-1,0]) square([1, foot_length+1]);
    #   }
    # }
    t_rot = Mat4.rotate_z(90.0 - out_angle) @ Mat4.translate(-9.0, -foot_length, 0.0)
    sq1_pts = [(0.0, 0.0), (1.0, 0.0), (1.0, foot_length), (0.0, foot_length)]
    t_sq2 = t_rot @ Mat4.translate(1.0, 0.0, 0.0) @ Mat4.rotate_z(out_angle) @ Mat4.translate(-1.0, 0.0, 0.0)
    sq2_pts = [(0.0, 0.0), (1.0, 0.0), (1.0, foot_length + 1.0), (0.0, foot_length + 1.0)]

    all_pts: list[list[float]] = []
    for px, py in sq1_pts:
        p = t_rot.point((px, py, 0.0))
        all_pts.append([p[0], p[1]])
    for px, py in sq2_pts:
        p = t_sq2.point((px, py, 0.0))
        all_pts.append([p[0], p[1]])
    return _convex_hull_2d(all_pts)


def build(
    eho: float = 24.0,
    pt: float = 3.2,
    lower: float = 3.0,
    foot_length: float = 5.0,
    out_angle: float = 30.0,
    heat_shield: bool = True,
    open_front: bool = True,
    area_cooling_vents: bool = True,
) -> list[dict[str, Any]]:
    b = SolidCraftBuilder()
    b.add_param("eho", eho, "mm", "Effector hole offset")
    b.add_param("pt", pt, "mm", "Plate thickness")
    b.add_param("lower", lower, "mm", "Skirt lower extension")
    b.add_param("foot_length", foot_length, "mm", "Skirt foot length")
    b.add_param("out_angle", out_angle, "deg", "Skirt foot angle")

    bottom_z = (
        -13.0
        - lower
        - 8.0 * math.cos(math.radians(out_angle))
        - 1.0
        - foot_length * math.sin(math.radians(out_angle))
    )

    shroud_outer = _miter_offset_polygon(_shroud_base_polygon(), 0.5)
    shroud_inner = _miter_offset_polygon(shroud_outer, -1.0)  # delta = -0.5 from base

    # 1. Upper shroud ring: z in [-3, -3 + 7.1 + pt]
    sk_us = b.create_sketch("XY", offset=-3.0, name="sk_upper_shroud")
    b.sketch_polygon(shroud_outer, closed=True)
    b.sketch_polygon(shroud_inner, closed=True)
    b.finish_sketch()
    b.extrude(sk_us, distance=7.1 + pt, operation="new", body_name="skirt")

    # Front angled cut on upper shroud: translate([0, 21, -3]) rotate([-30, 0, 0]) translate([0,0,100]) cube(200, center=true)
    t_ufc = Mat4.translate(0.0, 21.0, -3.0) @ Mat4.rotate((-30.0, 0.0, 0.0)) @ Mat4.translate(0.0, 0.0, 100.0)
    b.extrude_t(t_ufc, lambda bld: bld.sketch_rect_center(0.0, 0.0, 200.0, 200.0), distance=200.0, center=True, operation="cut", targets=["skirt"])

    # Rear elliptical cut: translate([0, -14, -3 + 10.1]) scale([1,1,0.6]) rotate([90,0,0]) cylinder(d=15, h=10, center=true)
    ell_pts = []
    for k in range(32):
        ang = 2.0 * math.pi * k / 32.0
        ell_pts.append([round(7.5 * math.cos(ang), 6), round(7.1 + 7.5 * 0.6 * math.sin(ang), 6)])
    sk_ell = b.create_sketch(
        plane={"origin": [0.0, -14.0, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_rear_ellipse",
    )
    b.sketch_polygon(ell_pts, closed=True)
    b.finish_sketch()
    b.extrude(sk_ell, distance=10.0, direction="symmetric", operation="cut", targets=["skirt"])

    # 2. Block shroud (built as __blk_shroud, then joined)
    # 2a. 2D union extruded z in [-40, 0]: fan_plate_2d + hull_2d + shroud_outer - shroud_inner
    sk_fp = b.create_sketch("XY", offset=-40.0, name="sk_blk_fanplate")
    b.sketch_rect_center(0.0, eho / 2.0 + 5.0, 2.0 * eho, 20.0)
    b.finish_sketch()
    b.extrude(sk_fp, distance=40.0, operation="new", body_name="__blk_shroud")

    hull_2d_pts = _convex_hull_2d([
        [-7.5, 20.0], [7.5, 20.0], [7.5, 30.0], [-7.5, 30.0],
        [-8.0, -14.5], [8.0, -14.5], [8.0, 14.5], [-8.0, 14.5],
        [-1.5, -eho - 1.0], [1.5, -eho - 1.0], [1.5, -eho + 1.0], [-1.5, -eho + 1.0],
    ])
    sk_h2d = b.create_sketch("XY", offset=-40.0, name="sk_blk_hull2d")
    b.sketch_polygon(hull_2d_pts, closed=True)
    b.finish_sketch()
    b.extrude(sk_h2d, distance=40.0, operation="join", targets=["__blk_shroud"])

    sk_shr = b.create_sketch("XY", offset=-40.0, name="sk_blk_shroud")
    b.sketch_polygon(shroud_outer, closed=True)
    b.finish_sketch()
    b.extrude(sk_shr, distance=40.0, operation="join", targets=["__blk_shroud"])

    sk_shri = b.create_sketch("XY", offset=-41.0, name="sk_blk_shroud_in")
    b.sketch_polygon(shroud_inner, closed=True)
    b.finish_sketch()
    b.extrude(sk_shri, distance=42.0, operation="cut", targets=["__blk_shroud"])

    # 2b. Intersect with hull() rotate_extrude basic_profile() at z_off = -13 - lower
    r_base = 15.0 + (eho - 22.5)  # 16.5
    z_rev = -13.0 - lower         # -16.0
    ang_out_rad = math.radians(90.0 - out_angle)  # 60 deg
    # Hull outer profile in (R, Z): (0, z_rev+10+lower) -> (r_base+9, z_rev+10+lower) -> (r_base+9, z_rev) -> arc r=9 down to 60 deg -> (0, z_rev - 9*sin60)
    sk_rev_hull = b.create_sketch(
        plane={"origin": [0.0, 0.0, z_rev], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_rev_hull",
    )
    end_r = r_base + 9.0 * math.cos(ang_out_rad)
    end_z = -9.0 * math.sin(ang_out_rad)
    b.cmd(
        "sketch.line",
        points=[
            [0.0, end_z],
            [0.0, 10.0 + lower],
            [r_base + 9.0, 10.0 + lower],
            [r_base + 9.0, 0.0],
        ],
        closed=False,
        infer=False,
    )
    b.cmd(
        "sketch.arc.center_point",
        center=[r_base, 0.0],
        start=[end_r, end_z],
        end=[r_base + 9.0, 0.0],
    )
    b.cmd("sketch.line", points=[[end_r, end_z], [0.0, end_z]], closed=False, infer=False)
    b.finish_sketch()
    b.cmd("solid.revolve", sketch=sk_rev_hull, axis="Z", angle=360.0, operation="intersect", targets=["__blk_shroud"])

    # 2c. shroud_printability_mask: keep intersection of 3 angled planes
    # In OpenSCAD: union() for a=[0,140,-140] rotate(a) translate([0, -22.5-(eho-22.5)/2, -25]) rotate([45,0,0]) translate([0,0,100]) cube(200,center=true)
    # Wait: the intersection is with that UNION! In 3D, a point is in the union if it is in AT LEAST ONE of the 3 rotated half-spaces!
    # So we build __mask as the union of the 3 half-spaces, and intersect __blk_shroud with __mask!
    y_mask = -22.5 - (eho - 22.5) / 2.0
    for idx, a_deg in enumerate((0.0, 140.0, -140.0)):
        t_m = Mat4.rotate_z(a_deg) @ Mat4.translate(0.0, y_mask, -25.0) @ Mat4.rotate((45.0, 0.0, 0.0)) @ Mat4.translate(0.0, 0.0, 100.0)
        b.extrude_t(
            t_m,
            lambda bld: bld.sketch_rect_center(0.0, 0.0, 200.0, 200.0),
            distance=200.0,
            center=True,
            operation="new" if idx == 0 else "join",
            body_name="__mask" if idx == 0 else None,
            targets=None if idx == 0 else ["__mask"],
        )
    b.combine("__blk_shroud", ["__mask"], operation="intersect")

    # 2d. Front angled intersection: translate([0, 8, -22]) rotate([45, 0, 0]) translate([0,0,100]) cube(200, center=true)
    t_bf = Mat4.translate(0.0, 8.0, -22.0) @ Mat4.rotate((45.0, 0.0, 0.0)) @ Mat4.translate(0.0, 0.0, 100.0)
    b.extrude_t(t_bf, lambda bld: bld.sketch_rect_center(0.0, 0.0, 200.0, 200.0), distance=200.0, center=True, operation="intersect", targets=["__blk_shroud"])

    # 2e. Diamond cutout: translate([0, eho, -10]) scale([1, 1, 0.6]) rotate([0, 45, 0]) cube(14/sqrt(2), center=true)
    # In XZ at y=eho: diamond with half-width 7.0 in X and half-height 7.0*0.6 = 4.2 in Z, extruded along Y (long enough to clear wall)
    sk_dia = b.create_sketch(
        plane={"origin": [0.0, eho, -10.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_diamond",
    )
    b.sketch_polygon([[7.0, 0.0], [0.0, 4.2], [-7.0, 0.0], [0.0, -4.2]], closed=True)
    b.finish_sketch()
    b.extrude(sk_dia, distance=14.0, direction="symmetric", operation="cut", targets=["__blk_shroud"])

    b.combine("skirt", ["__blk_shroud"], operation="join")

    # 3. Magnet posts: 3 x 120 deg
    for idx, deg in enumerate((0.0, 120.0, 240.0)):
        t_post = Mat4.rotate_z(deg) @ Mat4.translate(0.0, -eho, -3.0)
        p_bot = t_post.point((0.0, 0.0, -12.0))
        b.cylinder(diameter=10.0, height=12.0, base=p_bot, axis="Z", operation="new", body_name=f"__mpost_{idx}")
        for side in (-1.0, 1.0):
            t_cut = t_post @ Mat4.translate(0.0, -1.0, -10.0) @ Mat4.rotate((-30.0 * side, 0.0, 0.0)) @ Mat4.translate(0.0, 0.0, -10.0)
            b.extrude_t(t_cut, lambda bld: bld.sketch_rect_center(0.0, 0.0, 20.0, 20.0), distance=20.0, center=True, operation="cut", targets=[f"__mpost_{idx}"])
        b.combine("skirt", [f"__mpost_{idx}"], operation="join")

    # 4. Main revolved skirt body: sweep_profile() revolved 360 around Z, minus open_front (y >= 10)
    # Build basic_profile and foot_profile separately (or joined) and revolve!
    # basic_profile in (R, z_loc) where R = r_base - x_2d:
    sk_bp = b.create_sketch(
        plane={"origin": [0.0, 0.0, z_rev], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_basic_profile",
    )
    in_r = r_base + 8.0 * math.cos(ang_out_rad)
    in_z = -8.0 * math.sin(ang_out_rad)
    b.cmd(
        "sketch.line",
        points=[
            [r_base + 8.0, 0.0],
            [r_base + 8.0, 10.0 + lower],
            [r_base + 9.0, 10.0 + lower],
            [r_base + 9.0, 0.0],
        ],
        closed=False,
        infer=False,
    )
    b.cmd("sketch.arc.center_point", center=[r_base, 0.0], start=[end_r, end_z], end=[r_base + 9.0, 0.0])
    b.cmd("sketch.line", points=[[end_r, end_z], [in_r, in_z]], closed=False, infer=False)
    b.cmd("sketch.arc.center_point", center=[r_base, 0.0], start=[r_base + 8.0, 0.0], end=[in_r, in_z])
    b.finish_sketch()
    b.cmd("solid.revolve", sketch=sk_bp, axis="Z", angle=360.0, operation="new", body_name="__skirt_rev")

    # foot_profile in (R, z_loc):
    fp_2d = _foot_profile_2d(foot_length, out_angle)
    fp_rz = [[round(r_base - px, 6), round(py, 6)] for px, py in fp_2d]
    # Note R = r_base - px flips handedness, reverse order to stay CCW
    fp_rz = list(reversed(fp_rz))
    sk_fp_rev = b.create_sketch(
        plane={"origin": [0.0, 0.0, z_rev], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_foot_profile",
    )
    b.sketch_polygon(fp_rz, closed=True)
    b.finish_sketch()
    b.cmd("solid.revolve", sketch=sk_fp_rev, axis="Z", angle=360.0, operation="join", targets=["__skirt_rev"])

    if open_front:
        # translate([0, 10, -9 + z_rev]) rotate([90,0,0]) translate([0,0,-50]) cube(100, center=true)
        # cuts x in [-50, 50], y >= 10, z in [z_rev - 59, z_rev + 41]
        b.box(100.0, 100.0, 100.0, corner=[-50.0, 10.0, z_rev - 59.0], operation="cut", targets=["__skirt_rev"])

    b.combine("skirt", ["__skirt_rev"], operation="join")

    # 5. Heat shield
    if heat_shield:
        # Outer: loft circle(d=21) at z=-27 to shroud_outer at z=-20, plus shroud_outer z in [-20, -3]
        # To ensure clean multi-segment loft with 8-gon shroud_outer, sample circle as 8-gon aligned with shroud_outer angles!
        # Wait: let's test true loft between 8-gon and shroud_outer, OR use circle! Let's check:
        # Actually, an 8-point circle vs 8-vertex polygon or true circle? SolidCraft lofts circle to polygon fine too! Let's use circle first; if needed, refine.
        sk_hs_o0 = b.create_sketch("XY", offset=-27.0, name="sk_hs_o0")
        b.sketch_circle([0.0, 0.0], diameter=21.0)
        b.finish_sketch()
        sk_hs_o1 = b.create_sketch("XY", offset=-20.0, name="sk_hs_o1")
        b.sketch_polygon(shroud_outer, closed=True)
        b.finish_sketch()
        b.cmd("solid.loft", sections=[{"sketch": sk_hs_o0}, {"sketch": sk_hs_o1}], operation="new", body_name="__hs")
        b.extrude(sk_hs_o1, distance=17.0, operation="join", targets=["__hs"])

        # Inner cut: loft circle(d=19) at z=-23 to shroud_inner at z=-19.5, plus shroud_inner z in [-19.5, 0.5]
        sk_hs_i0 = b.create_sketch("XY", offset=-23.0, name="sk_hs_i0")
        b.sketch_circle([0.0, 0.0], diameter=19.0)
        b.finish_sketch()
        sk_hs_i1 = b.create_sketch("XY", offset=-19.5, name="sk_hs_i1")
        b.sketch_polygon(shroud_inner, closed=True)
        b.finish_sketch()
        b.cmd("solid.loft", sections=[{"sketch": sk_hs_i0}, {"sketch": sk_hs_i1}], operation="cut", targets=["__hs"])
        b.extrude(sk_hs_i1, distance=20.0, operation="cut", targets=["__hs"])

        # Center bore d=19 z in [-28, -8] and bottom cut below bottom_z
        b.cylinder(diameter=19.0, height=20.0, base=[0.0, 0.0, -28.0], axis="Z", operation="cut", targets=["__hs"])
        b.cylinder(diameter=30.0, height=100.0, base=[0.0, 0.0, bottom_z - 100.0], axis="Z", operation="cut", targets=["__hs"])
        b.combine("skirt", ["__hs"], operation="join")

    # 6. Magnet bores (3 x 120 deg)
    z_m_ref = -3.0 - (pt - 3.2)
    for deg in (0.0, 120.0, 240.0):
        t_mb = Mat4.rotate_z(deg) @ Mat4.translate(0.0, -eho, z_m_ref)
        b.cylinder(diameter=6.75, height=7.0, base=t_mb.point((0.0, 0.0, -6.4)), axis="Z", operation="cut", targets=["skirt"])
        b.cone(diameter=6.75, top_diameter=7.75, height=1.2, base=t_mb.point((0.0, 0.0, -4.2)), axis="Z", operation="cut", targets=["skirt"])
        b.cylinder(diameter=7.75, height=7.0, base=t_mb.point((0.0, 0.0, -3.2)), axis="Z", operation="cut", targets=["skirt"])
        b.cylinder(diameter=2.4, height=100.0, base=t_mb.point((0.0, 0.0, -11.4)), axis="Z", operation="cut", targets=["skirt"])
        b.cylinder(diameter=1.6, height=100.0, base=t_mb.point((0.0, -3.0, -16.4)), axis="Z", operation="cut", targets=["skirt"])

    # 7. Area cooling vents
    if area_cooling_vents:
        acar = 95 if open_front else 162
        acas = 38 if open_front else 36
        vent_poly = [[-3.0, 0.0], [3.0, 0.0], [3.0, 2.0], [0.0, 3.6], [-3.0, 2.0]]
        for ang in range(-acar, acar + 1, acas):
            t_v = Mat4.rotate_z(float(ang)) @ Mat4.translate(0.0, -r_base, bottom_z + 1.4) @ Mat4.rotate((90.0, 0.0, 0.0))
            b.extrude_t(
                t_v,
                lambda bld, vp=vent_poly: bld.sketch_polygon(vp, closed=True),
                distance=2.0 * eho,
                operation="cut",
                targets=["skirt"],
            )

    b.assign_appearance(["skirt"], "printed_green")
    return b.steps
