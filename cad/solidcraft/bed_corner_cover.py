"""SolidCraft model for printable bed corner deck cover with retaining lip & optional purge station."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder


def _ensure_ccw(pts: list[list[float]]) -> list[list[float]]:
    """Return polygon vertices ordered counter-clockwise."""
    area2 = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area2 += x1 * y2 - x2 * y1
    return list(pts) if area2 >= 0.0 else list(reversed(pts))


def _inset_ccw_polygon(pts: list[list[float]], inset: float) -> list[list[float]]:
    """Miter-inset a CCW convex polygon inward by `inset` mm."""
    n = len(pts)
    lines: list[tuple[float, float, float]] = []
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy)
        # Outward normal for CCW polygon is (dy/ln, -dx/ln); shift inward by -inset
        nx, ny = dy / ln, -dx / ln
        c = nx * x1 + ny * y1 - inset
        lines.append((nx, ny, c))

    out: list[list[float]] = []
    for i in range(n):
        a1, b1, c1 = lines[(i - 1) % n]
        a2, b2, c2 = lines[i]
        det = a1 * b2 - a2 * b1
        if abs(det) < 1e-12:
            out.append(list(pts[i]))
        else:
            out.append([round((c1 * b2 - c2 * b1) / det, 6), round((a1 * c2 - a2 * c1) / det, 6)])
    return out


def left_purge_geometry(sl: float = 270.0, thickness: float = 3.0) -> dict[str, Any]:
    """Compute shared tower-XY geometry for the left-cover nozzle brush and magnetic purge bucket."""
    d = 332.0 + (sl - 250.0) * 2.0 / math.sqrt(3.0)
    r_col = d / 2.0 + 20.0
    k = d / 4.0 + 10.0 * (2.0 + math.sqrt(3.0))
    c30 = math.cos(math.radians(30.0))
    s30 = math.sin(math.radians(30.0))
    y_top = r_col - (50.0 * math.sqrt(2.0) - (40.0 + thickness)) - 0.4

    phi = math.radians(109.5)
    er_x, er_y = math.cos(phi), math.sin(phi)
    et_x, et_y = -math.sin(phi), math.cos(phi)

    def to_tower(u_t: float, v_r: float) -> list[float]:
        return [round(v_r * er_x + u_t * et_x, 6), round(v_r * er_y + u_t * et_y, 6)]

    # Standard Bambu A1 silicone nozzle wiper (37 x 8 x 4 mm)
    brush_housing_poly = _ensure_ccw([
        to_tower(-20.8, 135.6),
        to_tower(20.8, 135.6),
        to_tower(20.8, 147.4),
        to_tower(-20.8, 147.4),
    ])
    brush_pocket_poly = _ensure_ccw([
        to_tower(-18.8, 137.0),
        to_tower(18.8, 137.0),
        to_tower(18.8, 145.4),
        to_tower(-18.8, 145.4),
    ])
    brush_pad_poly = _ensure_ccw([
        to_tower(-18.5, 137.2),
        to_tower(18.5, 137.2),
        to_tower(18.5, 145.2),
        to_tower(-18.5, 145.2),
    ])

    # Full-width corner deck purge bucket footprint behind brush & r=145 mm shroud arc
    # (2 mm inside both 60° side edges, 3 mm inside y_top to clear 45° rear bevel, >=10.9 mm from M5 holes)
    rhs = k + 6.0
    y_btop = y_top - 3.0
    p_bl = to_tower(17.0, 148.0)
    t_sl = (rhs - (-p_bl[0] * c30 + p_bl[1] * s30)) / (-er_x * c30 + er_y * s30)
    p_sl = [round(p_bl[0] + t_sl * er_x, 6), round(p_bl[1] + t_sl * er_y, 6)]
    p_tl = [round(-(rhs - y_btop * s30) / c30, 6), round(y_btop, 6)]
    p_tr = [round((rhs - y_btop * s30) / c30, 6), round(y_btop, 6)]
    p_sr = [round(-p_sl[0], 6), p_sl[1]]
    p_br = [round(-p_bl[0], 6), p_bl[1]]
    p_brush_r = to_tower(-21.0, 148.0)

    r_in = 145.0
    ang_start = math.atan2(p_brush_r[1], p_brush_r[0]) - math.radians(3.0)
    ang_end = math.atan2(p_br[1], p_br[0]) + math.radians(2.0)
    n_arc = 8
    arc_pts = [
        [
            round(r_in * math.cos(ang_start + (ang_end - ang_start) * (i / n_arc)), 6),
            round(r_in * math.sin(ang_start + (ang_end - ang_start) * (i / n_arc)), 6),
        ]
        for i in range(n_arc + 1)
    ]

    bucket_outer_poly = _ensure_ccw([p_tl, p_sl, p_bl, p_brush_r, *arc_pts, p_br, p_sr, p_tr])
    bucket_inner_poly = _inset_ccw_polygon(bucket_outer_poly, 2.0)

    magnet_centers = [
        [-45.0, 152.0],
        [45.0, 152.0],
    ]

    return {
        "brush_housing_poly": brush_housing_poly,
        "brush_pocket_poly": brush_pocket_poly,
        "brush_pad_poly": brush_pad_poly,
        "bucket_outer_poly": bucket_outer_poly,
        "bucket_inner_poly": bucket_inner_poly,
        "magnet_centers": magnet_centers,
        "plinth_z": 4.0,
        "bucket_h": 18.0,
        "magnet_d": 6.0,
        "magnet_h": 3.0,
        "brush_pocket_z": 19.3,
        "brush_housing_h": 21.5,
        "brush_pad_h": 4.0,
    }


def build(
    sl: float = 270.0,
    thickness: float = 3.0,
    r_inner: float = 128.0,
    screw_d: float = 5.3,
    styled: bool = True,
    lip_height: float = 22.5,
    bed_gap: float = 3.0,
    lip_top_w: float = 3.0,
    r_slope_out: float = 162.0,
    with_purge_station: bool = False,
    body_name: str | None = None,
) -> list[dict[str, Any]]:
    """Build corner deck plate bridging adjacent bottom 2040 beams around kinematic_bed_mount.

    End faces sit at s_start=26.3 mm (0.3 mm per-side clearance to KBM ±26.0 mm) and run
    perpendicular to the 2040 beam so installed covers define the KBM position directly.
    A solid gentle-slope wrap-around shroud (r_lip_in=135+bed_gap to r_slope_out=162 mm,
    crest z=22.5 mm) cradles the build plate rim with a thermal air gap and no thin wall.
    When with_purge_station=True, adds a nozzle brush tray and 6x3 mm magnetic plinth for
    the removable purge bucket on the -X pocket side, with a pocketed bucket bay in the slope.
    """
    target_name = body_name or ("bed_corner_cover_left" if with_purge_station else "bed_corner_cover")

    b = SolidCraftBuilder()
    b.add_param("sl", sl, "mm", "Horizontal 2040 beam length")
    b.add_param("thickness", thickness, "mm", "Cover plate thickness")
    b.add_param("r_inner", r_inner, "mm", "Inner arc radius tucked under bed rim")
    b.add_param("screw_d", screw_d, "mm", "M5 mounting hole diameter")
    b.add_param("lip_height", lip_height, "mm", "Sloped bed shroud crest height")
    b.add_param("bed_gap", bed_gap, "mm", "Radial thermal air gap from r=135 mm heated bed")

    d = 332.0 + (sl - 250.0) * 2.0 / math.sqrt(3.0)
    r_col = d / 2.0 + 20.0
    k = d / 4.0 + 10.0 * (2.0 + math.sqrt(3.0))

    if styled:
        y_top = r_col - (50.0 * math.sqrt(2.0) - (40.0 + thickness)) - 0.4
    else:
        y_top = r_col - 54.0 - 0.5

    c30 = math.cos(math.radians(30.0))
    s30 = math.sin(math.radians(30.0))
    x_top = (k + 8.0 - 0.5 * y_top) / c30

    # Perpendicular end faces at s_start=26.3 mm along each 2040 beam (0.3 mm gap to KBM)
    s_start = 26.3
    u_out = k + 8.0
    u_in = math.sqrt(r_inner**2 - s_start**2)

    xo = u_out * c30 - 0.5 * s_start
    yo = u_out * s30 + c30 * s_start
    xi = u_in * c30 - 0.5 * s_start
    yi = u_in * s30 + c30 * s_start

    ang_start = math.atan2(yi, xi)
    ang_end = math.pi - ang_start

    pts: list[list[float]] = [
        [round(-x_top, 6), round(y_top, 6)],
        [round(x_top, 6), round(y_top, 6)],
        [round(xo, 6), round(yo, 6)],
    ]
    n_arc = 28
    for i in range(n_arc + 1):
        ang = ang_start + (ang_end - ang_start) * (i / n_arc)
        pts.append([round(r_inner * math.cos(ang), 6), round(r_inner * math.sin(ang), 6)])
    pts.append([round(-xo, 6), round(yo, 6)])

    sk = b.create_sketch("XY", name="sk_bed_corner_cover")
    b.sketch_polygon(pts, closed=True)
    b.finish_sketch()
    b.extrude(sk, distance=thickness, operation="new", body_name=target_name)

    if styled:
        # 45° rear bevel mating vertex_lower slope: y <= y_top - (thickness - z)
        sk_bev = b.create_sketch(
            plane={"origin": [0.0, 0.0, 0.0], "x_dir": [0.0, 1.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
            name="sk_rear_bevel",
        )
        b.sketch_polygon(
            [
                [y_top - thickness, -1.0],
                [y_top + 10.0, -1.0],
                [y_top + 10.0, thickness + 1.0],
                [y_top, thickness],
            ],
            closed=True,
        )
        b.finish_sketch()
        b.extrude(sk_bev, distance=220.0, direction="symmetric", operation="cut", targets=[target_name])

        # 1.0 mm 45° chamfer along outer 60° side edges (±x*c30 + y*s30 = k + 8.0)
        s2 = math.sqrt(2.0)
        for sx in (-1.0, 1.0):
            t_ch = (
                Mat4.rotate_z(sx * -60.0)
                @ Mat4.translate(0.0, k + 8.0, thickness)
                @ Mat4.rotate((45.0, 0.0, 0.0))
            )
            b.extrude_t(
                t_ch,
                lambda bld: bld.sketch_rect_center(0.0, 0.0, 220.0, 1.0 * s2),
                distance=1.0 * s2,
                center=True,
                operation="cut",
                targets=[target_name],
            )

    # Gentle-slope wrap-around shroud cradling r=135 mm heated bed with thermal air gap
    r_lip_in = 135.0 + bed_gap
    r_lip_top = r_lip_in + lip_top_w
    ang_lip_start_deg = 50.0
    ang_lip_sweep_deg = -80.0
    ang_lip_rad = math.radians(ang_lip_start_deg)
    sk_slope = b.create_sketch(
        plane={
            "origin": [0.0, 0.0, 0.0],
            "x_dir": [round(math.cos(ang_lip_rad), 9), round(math.sin(ang_lip_rad), 9), 0.0],
            "y_dir": [0.0, 0.0, 1.0],
        },
        name="sk_slope_profile",
    )
    b.sketch_polygon(
        [
            [r_lip_in, 0.0],
            [r_slope_out, 0.0],
            [r_slope_out, thickness],
            [r_lip_top, lip_height],
            [r_lip_in, lip_height],
        ],
        closed=True,
    )
    b.finish_sketch()
    b.cmd(
        "solid.revolve",
        sketch=sk_slope,
        axis="Z",
        angle=ang_lip_sweep_deg,
        operation="new",
        body_name="__slope_rev",
    )
    b.extrude(sk, distance=lip_height + 2.0, operation="new", body_name="__deck_clip")
    b.combine("__slope_rev", ["__deck_clip"], operation="intersect")
    b.combine(target_name, ["__slope_rev"], operation="join")

    if with_purge_station:
        geom = left_purge_geometry(sl=sl, thickness=thickness)

        # Nozzle brush housing + recessed pocket (cut after slope so pocket clears shroud cleanly)
        sk_bh = b.create_sketch("XY", name="sk_brush_housing")
        b.sketch_polygon(geom["brush_housing_poly"], closed=True)
        b.finish_sketch()
        b.extrude(sk_bh, distance=geom["brush_housing_h"], operation="join", targets=[target_name])

        sk_bp = b.create_sketch("XY", offset=geom["brush_pocket_z"], name="sk_brush_pocket")
        b.sketch_polygon(geom["brush_pocket_poly"], closed=True)
        b.finish_sketch()
        b.extrude(sk_bp, distance=lip_height + 2.0, operation="cut", targets=[target_name])

        # Magnetic purge bucket plinth (4.0 mm tall) + recessed bay pocket above plinth in slope
        sk_pl = b.create_sketch("XY", name="sk_bucket_plinth")
        b.sketch_polygon(geom["bucket_outer_poly"], closed=True)
        b.finish_sketch()
        b.extrude(sk_pl, distance=geom["plinth_z"], operation="join", targets=[target_name])

        bucket_bay_poly = _inset_ccw_polygon(geom["bucket_outer_poly"], -0.4)
        sk_bay = b.create_sketch("XY", offset=geom["plinth_z"], name="sk_bucket_bay")
        b.sketch_polygon(bucket_bay_poly, closed=True)
        b.finish_sketch()
        b.extrude(sk_bay, distance=lip_height + 2.0, operation="cut", targets=[target_name])

        for mx, my in geom["magnet_centers"]:
            b.cylinder(
                diameter=geom["magnet_d"] + 0.15,
                height=geom["magnet_h"] + 0.2,
                base=[mx, my, geom["plinth_z"] - geom["magnet_h"] - 0.1],
                axis="Z",
                operation="cut",
                targets=[target_name],
            )
            b.cylinder(
                diameter=2.0,
                height=geom["plinth_z"] + 2.0,
                base=[mx, my, -1.0],
                axis="Z",
                operation="cut",
                targets=[target_name],
            )

    # 2x M5 mounting holes on adjacent horizontal 2040 beam centerlines + slope access counterbores
    s_hole = 72.0
    xh = k * c30 - 0.5 * s_hole
    yh = k * s30 + c30 * s_hole
    for sx in (-1.0, 1.0):
        b.cylinder(
            diameter=screw_d,
            height=thickness + 2.0,
            base=[sx * xh, yh, -1.0],
            axis="Z",
            operation="cut",
            targets=[target_name],
        )
        b.cylinder(
            diameter=10.0,
            height=lip_height + 2.0,
            base=[sx * xh, yh, thickness],
            axis="Z",
            operation="cut",
            targets=[target_name],
        )

    b.assign_appearance([target_name], "printed_black")
    return b.steps
