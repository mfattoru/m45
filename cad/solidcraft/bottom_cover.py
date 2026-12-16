"""SolidCraft models for 3-piece interlocking bottom cover and under-beam cable duct to backpack."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder


def _frame_metrics(sl: float, clr: float = 0.5) -> dict[str, float]:
    """Compute bottom frame & vertex clearance geometry in tower-frame coordinates."""
    d = 332.0 + (sl - 250.0) * 2.0 / math.sqrt(3.0)
    k = d / 4.0 + 10.0 * (2.0 + math.sqrt(3.0))
    r_col = d / 2.0 + 20.0
    s3_2 = math.sqrt(3.0) / 2.0

    y_out = -(k + 10.0)
    y_in = -(k - 10.0)
    v_inner_dist = r_col - 54.0 - clr
    x_vtx_wall = r_col * s3_2 - 70.0 - clr
    y_vtx_corner = -2.0 * (v_inner_dist - x_vtx_wall * s3_2)
    x_seam = v_inner_dist * s3_2
    y_seam = -0.5 * v_inner_dist

    return {
        "d": d,
        "k": k,
        "r_col": r_col,
        "y_out": y_out,
        "y_in": y_in,
        "v_inner_dist": v_inner_dist,
        "x_vtx_wall": x_vtx_wall,
        "y_vtx_corner": y_vtx_corner,
        "x_seam": x_seam,
        "y_seam": y_seam,
    }


def _build_sector_plate(
    b: SolidCraftBuilder,
    sl: float,
    thickness: float,
    body_name: str,
    with_transverse_rib: bool = True,
) -> dict[str, float]:
    """Build shared 120-deg beveled sector plate with M5 beam mounts and radial ribs.

    Print frame: flat outer bottom face on print bed Z=0 (assembly Z=-4.0),
    inner mating face at Z=thickness (assembly Z=0.0 against 2040 beam),
    stiffening ribs at Z in [thickness, thickness + 4.0].
    """
    m = _frame_metrics(sl)
    s3_2 = math.sqrt(3.0) / 2.0
    y_out = m["y_out"]
    x_vtx = m["x_vtx_wall"]
    y_vc = m["y_vtx_corner"]
    v_dist = m["v_inner_dist"]

    # Oversized base polygon (+4 mm past -30° and -150° rays), bounded by vertex inner faces & y_out
    pad = 4.0
    # At vertex inner face (±s3_2 * x - 0.5 * y = v_dist), extend seam corners by +pad along the vertex face
    xr_top = (v_dist + pad * 0.5) * s3_2 + pad * 0.5
    yr_top = -0.5 * v_dist + pad * s3_2
    # Actually solve directly: right vertex face s3_2*x - 0.5*y = v_dist intersected with 0.5*x + s3_2*y = pad:
    xr_top = s3_2 * v_dist + 0.5 * pad
    yr_top = -0.5 * v_dist + s3_2 * pad
    xl_top = -xr_top
    yl_top = yr_top

    # Tip polygon extended past origin by +pad so angled seam cuts form exact 45° bevels
    # Right seam line u_R = 0.5*x + s3_2*y = pad, Left seam line u_L = -0.5*x + s3_2*y = pad -> (0, pad / s3_2)
    y_apex = pad / s3_2

    sk_base = b.create_sketch("XY", offset=0.0, name=f"sk_{body_name}_base")
    b.sketch_polygon(
        [
            [0.0, y_apex],
            [xr_top, yr_top],
            [x_vtx, y_vc],
            [x_vtx, y_out],
            [-x_vtx, y_out],
            [-x_vtx, y_vc],
            [xl_top, yl_top],
        ],
        closed=True,
    )
    b.finish_sketch()
    b.extrude(sk_base, distance=thickness, operation="new", body_name=body_name)

    # Cut 45-degree reciprocal miter seams (0.2 mm perpendicular clearance between mating sectors)
    # Right seam (-30 deg ray, outward normal n_R = (0.5, s3_2)): u_R <= z - 2.0 (cuts u_R >= z - 2.0)
    t_right = Mat4.translate(0.0, 0.0, thickness / 2.0) @ Mat4.rotate_z(-30.0) @ Mat4.rotate_x(-45.0)
    b.extrude_t(
        t_right,
        lambda bld: bld.sketch_rect_center(70.0, 12.0, 200.0, 24.0),
        distance=30.0,
        center=True,
        operation="cut",
        targets=[body_name],
    )

    # Left seam (-150 deg ray, outward normal n_L = (-0.5, s3_2)): u_L <= 1.8 - z (cuts u_L >= 1.8 - z)
    # Offset -0.2 mm along n_L = (+0.1, -0.2*s3_2)
    t_left = (
        Mat4.translate(0.2 * 0.5, -0.2 * s3_2, thickness / 2.0)
        @ Mat4.rotate_z(30.0)
        @ Mat4.rotate_x(45.0)
    )
    b.extrude_t(
        t_left,
        lambda bld: bld.sketch_rect_center(-70.0, 12.0, 200.0, 24.0),
        distance=30.0,
        center=True,
        operation="cut",
        targets=[body_name],
    )

    # Blunt the 3-way center tip at y <= -2.0 so no razor-thin edge prints at the origin
    b.box(30.0, 10.0, thickness + 2.0, corner=[-15.0, -2.0, -1.0], operation="cut", targets=[body_name])

    # 1.0 mm 45-degree outer bottom edge chamfer along y = y_out, z = 0
    t_ch = Mat4.translate(0.0, y_out, 0.0) @ Mat4.rotate_x(45.0)
    b.extrude_t(
        t_ch,
        lambda bld: bld.sketch_rect_center(0.0, 0.0, 2.0 * x_vtx + 4.0, 1.0 * math.sqrt(2.0)),
        distance=1.0 * math.sqrt(2.0),
        center=True,
        operation="cut",
        targets=[body_name],
    )

    # Internal stiffening ribs (Z in [thickness - 0.5, thickness + 4.0], stopping at y = -76.0 clear of vertex & slot)
    rib_h = 4.0
    rib_w = 4.0
    rib_y_min = -76.0
    rib_inset = 12.0
    # Line parallel to seam ray inset by `rib_inset` inward:
    # Right seam inward: 0.5*x + s3_2*y = -rib_inset -> x = (-rib_inset - s3_2*y) / 0.5
    # Start near y = -16.0 to rib_y_min
    rib_y_top = -16.0
    for sx in (-1.0, 1.0):
        x_top = sx * ((-rib_inset - s3_2 * rib_y_top) / 0.5)
        x_bot = sx * ((-rib_inset - s3_2 * rib_y_min) / 0.5)
        dx = x_bot - x_top
        dy = rib_y_min - rib_y_top
        ln = math.hypot(dx, dy)
        nx, ny = -dy / ln * (rib_w / 2.0), dx / ln * (rib_w / 2.0)
        sk_rib = b.create_sketch("XY", offset=thickness - 0.5, name=f"sk_{body_name}_rib_{int(sx)}")
        b.sketch_polygon(
            [
                [x_top - nx, rib_y_top - ny],
                [x_top + nx, rib_y_top + ny],
                [x_bot + nx, rib_y_min + ny],
                [x_bot - nx, rib_y_min - ny],
            ],
            closed=True,
        )
        b.finish_sketch()
        b.extrude(sk_rib, distance=rib_h + 0.5, operation="join", targets=[body_name])

    if with_transverse_rib:
        # Transverse stiffening rib at y = -76.0 connecting the two radial ribs
        y_tr = -76.0
        x_tr = (-rib_inset - s3_2 * y_tr) / 0.5
        b.box(
            2.0 * x_tr,
            rib_w,
            rib_h + 0.5,
            corner=[-x_tr, y_tr - rib_w / 2.0, thickness - 0.5],
            operation="join",
            targets=[body_name],
        )

    # 2x counterbored M5 mounting holes into bottom 2040 T-slot (x = +/-65.0, y = -k)
    for sx in (-1.0, 1.0):
        hx = sx * 65.0
        hy = -m["k"]
        b.cylinder(diameter=5.4, height=thickness + 1.0, base=[hx, hy, -0.5], axis="Z", operation="cut", targets=[body_name])
        b.cylinder(diameter=10.2, height=2.5, base=[hx, hy, -0.5], axis="Z", operation="cut", targets=[body_name])

    return m


def build_sector(
    sl: float = 270.0,
    thickness: float = 4.0,
    body_name: str = "bottom_cover_sector",
) -> list[dict[str, Any]]:
    """Build standard 120-deg interlocking bottom cover sector (qty 2)."""
    b = SolidCraftBuilder()
    b.add_param("sl", sl, "mm", "Horizontal 2040 beam length")
    b.add_param("thickness", thickness, "mm", "Bottom plate thickness")
    _build_sector_plate(b, sl=sl, thickness=thickness, body_name=body_name, with_transverse_rib=True)
    b.assign_appearance([body_name], "printed_black")
    return b.steps


def build_backpack_sector(
    sl: float = 270.0,
    thickness: float = 4.0,
    body_name: str = "bottom_cover_backpack",
) -> list[dict[str, Any]]:
    """Build backpack-side 120-deg bottom cover sector with wire exit slot and duct mounts."""
    b = SolidCraftBuilder()
    b.add_param("sl", sl, "mm", "Horizontal 2040 beam length")
    b.add_param("thickness", thickness, "mm", "Bottom plate thickness")
    m = _build_sector_plate(b, sl=sl, thickness=thickness, body_name=body_name, with_transverse_rib=False)

    # Transverse stiffening rib forward of wire slot (y = -76.0)
    rib_inset = 12.0
    s3_2 = math.sqrt(3.0) / 2.0
    y_tr = -76.0
    x_tr = (-rib_inset - s3_2 * y_tr) / 0.5
    b.box(2.0 * x_tr, 4.0, 4.5, corner=[-x_tr, y_tr - 2.0, thickness - 0.5], operation="join", targets=[body_name])

    # Wire exit slot: 36 x 24 mm (x in [-18, 18], y in [-112, -88]) clear of 2040 beam (y_in = -116.094)
    b.box(36.0, 24.0, thickness + 2.0, corner=[-18.0, -112.0, -0.5], operation="cut", targets=[body_name])

    # 1.2 mm 45-degree top-edge chamfers around wire slot (z = thickness) to prevent wire chafing
    ch_s = 1.2 * math.sqrt(2.0)
    for y_edge in (-112.0, -88.0):
        b.extrude_t(
            Mat4.translate(0.0, y_edge, thickness) @ Mat4.rotate_x(45.0),
            lambda bld, s=ch_s: bld.sketch_rect_center(0.0, 0.0, 38.0, s),
            distance=ch_s,
            center=True,
            operation="cut",
            targets=[body_name],
        )
    for x_edge in (-18.0, 18.0):
        b.extrude_t(
            Mat4.translate(x_edge, -100.0, thickness) @ Mat4.rotate_y(45.0),
            lambda bld, s=ch_s: bld.sketch_rect_center(0.0, 0.0, s, 26.0),
            distance=ch_s,
            center=True,
            operation="cut",
            targets=[body_name],
        )

    # 2x internal M3x5x4 heat-set insert bosses at (x = +/-29.0, y = -100.0)
    # Inserts press in from top (Z=4..9) with M3 clearance through-hole (Z=0..4) so screw pulls insert tighter
    for sx in (-1.0, 1.0):
        bx = sx * 29.0
        by = -100.0
        b.cylinder(diameter=10.0, height=5.5, base=[bx, by, thickness - 0.5], axis="Z", operation="join", targets=[body_name])
        b.cylinder(diameter=3.4, height=thickness + 1.0, base=[bx, by, -0.5], axis="Z", operation="cut", targets=[body_name])
        b.cylinder(diameter=4.6, height=5.5, base=[bx, by, thickness], axis="Z", operation="cut", targets=[body_name])

    # 2x M5 through-holes at (x = +/-32.0, y = -k) for clamping bottom_cable_duct to 2040 T-slot
    for sx in (-1.0, 1.0):
        b.cylinder(diameter=5.4, height=thickness + 1.0, base=[sx * 32.0, -m["k"], -0.5], axis="Z", operation="cut", targets=[body_name])

    b.assign_appearance([body_name], "printed_black")
    return b.steps


def build_cable_duct(
    sl: float = 270.0,
    body_name: str = "bottom_cable_duct",
) -> list[dict[str, Any]]:
    """Build removable under-beam cable duct routing wires to backpack_bottom bottom slot.

    Print orientation: flat floor at Z=0 (assembly Z=-18.0, 7.0 mm table clearance above feet).
    Front section (y in [-136.094, -84.0]) seals against bottom_cover_backpack underside (Z=14.0 -> Z_asm=-4.0).
    Rear section (y in [-237.094, -136.094]) seals against backpack_bottom underside (Z=18.0 -> Z_asm=0.0)
    with a 2.0 mm locating collar registering inside backpack_bottom's 36 x 16 mm bottom slot.
    """
    b = SolidCraftBuilder()
    b.add_param("sl", sl, "mm", "Horizontal 2040 beam length")
    m = _frame_metrics(sl)

    y_out = m["y_out"]  # -136.094
    y_front = -84.0
    y_rear = y_out - 98.0 - 3.0  # -237.094 (3 mm rear wall behind backpack slot y in [-234.094, -218.094])

    wall_t = 3.0
    inner_w = 36.0
    outer_w = inner_w + 2.0 * wall_t  # 42.0
    floor_t = 3.0
    h_front = 14.0  # Z_asm = -4.0 (bottom of cover plate)
    h_rear = 18.0  # Z_asm = 0.0 (bottom of backpack_bottom)

    # Outer front channel block (y in [y_out, y_front], Z in [0, h_front])
    b.box(
        outer_w,
        y_front - y_out,
        h_front,
        corner=[-outer_w / 2.0, y_out, 0.0],
        operation="new",
        body_name=body_name,
    )

    # Outer rear channel block (y in [y_rear, y_out + 0.5], Z in [0, h_rear])
    b.box(
        outer_w,
        (y_out + 0.5) - y_rear,
        h_rear,
        corner=[-outer_w / 2.0, y_rear, 0.0],
        operation="join",
        targets=[body_name],
    )

    # Internal continuous wire channel cavity cut before locating collar (Z in [3.0, 18.0])
    b.box(
        inner_w,
        (y_front - 3.0) - (y_rear + 3.0),
        h_rear - floor_t + 0.1,
        corner=[-inner_w / 2.0, y_rear + 3.0, floor_t],
        operation="cut",
        targets=[body_name],
    )

    # Support-free 45-degree stepped collar shelf + 3-sided U-collar registering inside backpack_bottom 36 x 16 mm slot
    # Backpack slot in t_left: x in [-18, 18], y in [y_out - 98, y_out - 82] = [-234.094, -218.094]
    col_y0 = y_out - 98.0 + 0.5
    col_y1 = y_out - 82.0 - 0.5
    # Stepped shelves (Z in [15.5, 18.0]) bridge the 0.5 mm gap from outer walls to collar inner walls (15.5..18.0 = 2.5 mm)
    for sx in (-1.0, 1.0):
        sk_sh = b.create_sketch(
            plane={"origin": [0.0, col_y0 - 0.5, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
            name=f"sk_collar_shelf_{int(sx)}",
        )
        b.sketch_polygon(
            [
                [sx * 18.5, h_rear - 2.5],
                [sx * 18.5, h_rear],
                [sx * 15.5, h_rear],
            ],
            closed=True,
        )
        b.finish_sketch()
        b.extrude(sk_sh, distance=(col_y1 - col_y0) + 0.5, direction="negative", operation="join", targets=[body_name])

    sk_sh_r = b.create_sketch(
        plane={"origin": [-18.5, 0.0, 0.0], "x_dir": [0.0, 1.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_collar_shelf_rear",
    )
    b.sketch_polygon(
        [
            [y_rear + 2.5, h_rear - 2.5],
            [y_rear + 2.5, h_rear],
            [col_y0 + 2.0, h_rear],
        ],
        closed=True,
    )
    b.finish_sketch()
    b.extrude(sk_sh_r, distance=37.0, operation="join", targets=[body_name])

    # U-shaped locating collar walls rising Z in [18.0, 20.0] (0.5 mm clearance inside backpack slot, zero overhang)
    for sx in (-1.0, 1.0):
        cx0 = 15.5 if sx > 0 else -17.5
        b.box(2.0, col_y1 - col_y0, 2.5, corner=[cx0, col_y0, h_rear - 0.5], operation="join", targets=[body_name])
    b.box(35.0, 2.0, 2.5, corner=[-17.5, col_y0, h_rear - 0.5], operation="join", targets=[body_name])

    # Front M3 mounting ears at (x = +/-29.0, y = -100.0) & Mid M5 clamping ears at (x = +/-32.0, y = -k)
    for sx in (-1.0, 1.0):
        # M3 ear: 15.5 mm wide from outer wall edge (x = +/-20.5..+/-36.0), 14 mm along Y
        ex0 = 20.5 if sx > 0 else -36.0
        b.box(15.5, 14.0, h_front, corner=[ex0, -107.0, 0.0], operation="join", targets=[body_name])
        b.cylinder(diameter=3.4, height=h_front + 1.0, base=[sx * 29.0, -100.0, -0.5], axis="Z", operation="cut", targets=[body_name])
        b.cylinder(diameter=6.2, height=11.0, base=[sx * 29.0, -100.0, -0.5], axis="Z", operation="cut", targets=[body_name])

        # M5 ear: 19.5 mm wide from outer wall edge (x = +/-20.5..+/-40.0), 16 mm along Y
        mx0 = 20.5 if sx > 0 else -40.0
        b.box(19.5, 16.0, h_front, corner=[mx0, -m["k"] - 8.0, 0.0], operation="join", targets=[body_name])
        b.cylinder(diameter=5.4, height=h_front + 1.0, base=[sx * 32.0, -m["k"], -0.5], axis="Z", operation="cut", targets=[body_name])
        b.cylinder(diameter=10.2, height=11.0, base=[sx * 32.0, -m["k"], -0.5], axis="Z", operation="cut", targets=[body_name])

    # Bottom outer end 1.0 mm 45-degree chamfer along front and rear ends
    ch = 1.0 * math.sqrt(2.0)
    for y_end in (y_rear, y_front):
        b.extrude_t(
            Mat4.translate(0.0, y_end, 0.0) @ Mat4.rotate_x(45.0),
            lambda bld, s=ch: bld.sketch_rect_center(0.0, 0.0, outer_w + 2.0, s),
            distance=ch,
            center=True,
            operation="cut",
            targets=[body_name],
        )

    b.assign_appearance([body_name], "printed_black")
    return b.steps
