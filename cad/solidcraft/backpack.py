"""SolidCraft modular 3-section Flat-Twin side-mount electronics backpack, integrated 50 mm spacers, and hex covers."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder, hexagon_points

# Shared envelope dimensions (assembly X in [-115, 115], Z in [0, 600], cavity depth 78 mm)
WIDTH = 230.0
HALF_W = WIDTH / 2.0
SECTION_H = 200.0
WALL_T = 6.0
BACK_T = 6.0
SHELL_DEPTH = 78.0  # cavity + backplate thickness
COVER_T = 5.0

# Interlocking section alignment tenons/mortises (bottom <-> mid <-> top)
TENON_H = 3.0
TENON_W = 2.4
TENON_LEN = 24.0
TENON_CLR = 0.2

# Left-side internal dual-DIN-rail & monolithic 50 mm spacer geometry
STANDOFF_DEPTH = 50.0  # clear air gap from horizontal 2040 outer face to outer backplate
SPACER_H = 40.0  # matches 2040 horizontal beam height
SPACER_NOSE_HW = 98.0  # 196 mm nose width at 2040 contact face (clears lower/upper vertices)
DIN_RAIL_W = 35.0
DIN_RAIL_D = 7.5
DIN_RAIL_L = 580.0  # z_asm in [10, 590]
DIN_XS = (-65.0, 65.0)
FRAME_BOLT_XS = (-90.0, 0.0, 90.0)
FRAME_BOLT_ZS = (10.0, 30.0)

# Assembly vertical section bases (Left side face, idx=2)
Z_BASE_BOTTOM = 0.0
Z_BASE_MID = 200.0
Z_BASE_TOP = 400.0

# Shared component placement in Left-face (x_left, z_asm, z_s) coordinates
# z_s is offset from outer backplate (0 = outer backplate, 4 = inner backplate, 11.5 = DIN front, 15 = clip plane)
SSR_CX = 65.0
SSR_Z_MIN = 72.0
SSR_Z_MAX = 122.0

AC_Z_ASM = 42.0
AC_Z_S = 38.0

KEYSTONE_Z_ASM = 42.0
KEYSTONE_Z_S = (29.5, 48.6)  # 19.1 mm Voron pitch

LRS_CX = -50.0
LRS_Z_MIN = 75.0
LRS_Z_MAX = 290.0

PMT_CX = 60.0
PMT_Z_MIN = 132.0
PMT_Z_MAX = 291.0

OCTOPUS_CX = 0.0
OCTOPUS_Z_MIN = 300.0
OCTOPUS_Z_MAX = 400.0

RPI_CX = -64.0
RPI_Z_MIN = 418.0
RPI_Z_MAX = 474.0

DRIVER_CX = 65.0
DRIVER_Z_MIN = 417.0
DRIVER_Z_MAX = 471.0

WS7040_CX = 40.0
WS7040_Z_MIN = 485.0
WS7040_Z_MAX = 555.0
WS7040_OUTLET_X = 62.4  # scroll center 40.0 + 22.4 mm outlet X offset in 10WS7040.step
WS7040_OUTLET_Z_S = (BACK_T + 12.1) + 6.5 + 13.0  # clip flat 18.1 + mount 6.5 + 13.0 mm to scroll centerline

COVER_BOSS_COORDS = [
    (-103.5, 8.5),
    (103.5, 8.5),
    (-103.5, 100.0),
    (103.5, 100.0),
    (-103.5, SECTION_H - 8.5),
    (103.5, SECTION_H - 8.5),
]


def _add_flush_din_mount(
    b: SolidCraftBuilder,
    target: str,
    base: list[float],
    axis: str,
    csink_base: list[float],
) -> None:
    """Cut an M5 clearance hole with a 90-degree countersink on the outer backplate."""
    b.cylinder(diameter=5.4, height=BACK_T + 1.0, base=base, axis=axis, operation="cut", targets=[target])
    b.cone(
        diameter=10.6,
        top_diameter=5.4,
        height=2.6,
        base=csink_base,
        axis=axis,
        operation="cut",
        targets=[target],
    )


def _add_rear_edge_chamfers(
    b: SolidCraftBuilder,
    target: str,
    y_pos: float,
    z_pos: float,
    length: float,
    edge_axis: str,
) -> None:
    """Cut 3.0 mm 45-degree chamfers along the two outer rear edges (parallel to edge_axis 'Y' or 'Z')."""
    ch = 3.0
    s2 = math.sqrt(2.0)
    rot_mat = Mat4.rotate_z(45.0) if edge_axis == "Z" else Mat4.rotate((0.0, 45.0, 0.0))
    for sx in (-1.0, 1.0):
        t_ch = Mat4.translate(sx * HALF_W, y_pos, z_pos) @ rot_mat
        b.extrude_t(
            t_ch,
            lambda bld, w=ch * s2, ln=length + 2.0, ea=edge_axis: (
                bld.sketch_rect_center(0.0, 0.0, w, w) if ea == "Z" else bld.sketch_rect_center(0.0, 0.0, w, ln)
            ),
            distance=(length + 2.0) if edge_axis == "Z" else ch * s2,
            center=True,
            operation="cut",
            targets=[target],
        )


def _build_standing_end_shell(b: SolidCraftBuilder, body_name: str) -> None:
    """Build standing-print end shell with monolithic 50 mm tapered spacer.

    Print frame: X in [-113, 113], Y in [0, 116] (0..50 spacer, 50..54 backplate, 54..116 cavity),
    Z in [0, 200] (prints on end cap Z=0..4 without supports).
    """
    b.add_param("width", WIDTH, "mm", "Backpack outer width")
    b.add_param("section_h", SECTION_H, "mm", "Section height")
    b.add_param("shell_depth", SHELL_DEPTH, "mm", "Shell depth from outer backplate to cover seat")
    b.add_param("standoff_depth", STANDOFF_DEPTH, "mm", "Integrated 2040 spacer depth")

    # End cap on print bed (Z in [0, WALL_T], Y in [50, 116])
    b.box(WIDTH, SHELL_DEPTH, WALL_T, corner=[-HALF_W, STANDOFF_DEPTH, 0.0], operation="new", body_name=body_name)

    # Backplate (Y in [50, 54], Z in [WALL_T, 200])
    b.box(
        WIDTH,
        BACK_T,
        SECTION_H - WALL_T,
        corner=[-HALF_W, STANDOFF_DEPTH, WALL_T],
        operation="join",
        targets=[body_name],
    )

    # Left and right outer walls (Y in [54, 116], Z in [WALL_T, 200])
    cav_d = SHELL_DEPTH - BACK_T
    b.box(
        WALL_T,
        cav_d,
        SECTION_H - WALL_T,
        corner=[-HALF_W, STANDOFF_DEPTH + BACK_T, WALL_T],
        operation="join",
        targets=[body_name],
    )
    b.box(
        WALL_T,
        cav_d,
        SECTION_H - WALL_T,
        corner=[HALF_W - WALL_T, STANDOFF_DEPTH + BACK_T, WALL_T],
        operation="join",
        targets=[body_name],
    )

    # Monolithic 50 mm tapered spacer (Y in [0, 50.5], Z in [0, 40])
    # Narrowed to 196 mm for Y in [0, 10] to clear adjacent lower/upper vertices
    sk_sp = b.create_sketch("XY", offset=0.0, name=f"sk_{body_name}_spacer")
    b.sketch_polygon(
        [
            [-SPACER_NOSE_HW, 0.0],
            [SPACER_NOSE_HW, 0.0],
            [SPACER_NOSE_HW, 10.0],
            [HALF_W, 25.0],
            [HALF_W, STANDOFF_DEPTH + 0.5],
            [-HALF_W, STANDOFF_DEPTH + 0.5],
            [-HALF_W, 25.0],
            [-SPACER_NOSE_HW, 10.0],
        ],
        closed=True,
    )
    b.finish_sketch()
    b.extrude(sk_sp, distance=SPACER_H, operation="join", targets=[body_name])

    # Vertical support-free weight-relief pockets inside spacer (Z in [6, 41], leaves 6 mm floor on bed and solid X in [-27, 27] for bed cable bridge)
    for sx in (-1.0, 1.0):
        x0, x1 = (27.0, 52.0) if sx > 0 else (-52.0, -27.0)
        b.box(x1 - x0, 36.0, SPACER_H - 5.0, corner=[x0, 8.0, 6.0], operation="cut", targets=[body_name])

    # 45-degree stiffening gussets above spacer (Z=40..75 at DIN ribs, Z=40..65 at side walls)
    for gx in DIN_XS:
        sk_g = b.create_sketch(
            plane={"origin": [gx - 4.0, 0.0, 0.0], "x_dir": [0.0, 1.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
            name=f"sk_{body_name}_gusset_din_{int(gx)}",
        )
        b.sketch_polygon([[15.0, SPACER_H - 0.5], [STANDOFF_DEPTH + 0.5, SPACER_H - 0.5], [STANDOFF_DEPTH + 0.5, SPACER_H + 35.0]], closed=True)
        b.finish_sketch()
        b.extrude(sk_g, distance=8.0, operation="join", targets=[body_name])

    for sx, x_start in ((-1.0, -HALF_W), (1.0, HALF_W - WALL_T)):
        sk_wg = b.create_sketch(
            plane={"origin": [x_start, 0.0, 0.0], "x_dir": [0.0, 1.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
            name=f"sk_{body_name}_gusset_wall_{int(sx)}",
        )
        b.sketch_polygon([[25.0, SPACER_H - 0.5], [STANDOFF_DEPTH + 0.5, SPACER_H - 0.5], [STANDOFF_DEPTH + 0.5, SPACER_H + 25.0]], closed=True)
        b.finish_sketch()
        b.extrude(sk_wg, distance=WALL_T, operation="join", targets=[body_name])

    # 6x M5 frame-mounting holes along Y (X = -90, 0, +90; Z = 10, 30) with 8 mm 2040 clamp flange
    for fx in FRAME_BOLT_XS:
        for fz in FRAME_BOLT_ZS:
            b.cylinder(
                diameter=5.4,
                height=STANDOFF_DEPTH + BACK_T + 1.0,
                base=[fx, -0.5, fz],
                axis="Y",
                operation="cut",
                targets=[body_name],
            )
            b.cylinder(
                diameter=10.2,
                height=STANDOFF_DEPTH + BACK_T - 7.5,
                base=[fx, 8.0, fz],
                axis="Y",
                operation="cut",
                targets=[body_name],
            )

    # 2x M5 heat-set insert bores in spacer for anchoring internal TS35 DIN rails (Z = 20)
    for hx in DIN_XS:
        b.cylinder(
            diameter=7.0,
            height=9.5,
            base=[hx, STANDOFF_DEPTH + BACK_T - 9.0, 20.0],
            axis="Y",
            operation="cut",
            targets=[body_name],
        )

    # 2x upper flush M5 countersunk DIN-rail tie holes (Z = 175)
    for hx in DIN_XS:
        _add_flush_din_mount(
            b,
            body_name,
            base=[hx, STANDOFF_DEPTH - 0.5, 175.0],
            axis="Y",
            csink_base=[hx, STANDOFF_DEPTH - 0.2, 175.0],
        )

    # 6x corner/mid M3 cover-mounting bosses at Y in [cover_y - 15, cover_y], Z = 8.5, 100.0, 191.5
    cover_y = STANDOFF_DEPTH + SHELL_DEPTH
    for bx, bz in COVER_BOSS_COORDS:
        sign_x = -1.0 if bx < 0 else 1.0
        wall_x = sign_x * (HALF_W - WALL_T)
        inner_x = wall_x - sign_x * 11.0
        x0, x1 = min(wall_x, inner_x), max(wall_x, inner_x)
        b.box(x1 - x0, 15.0, 11.0, corner=[x0, cover_y - 15.0, bz - 5.5], operation="join", targets=[body_name])
        if bz > 20.0:
            # 45-deg underside gusset for zero-support printing at mid & top bosses
            sk_cb = b.create_sketch(
                plane={"origin": [0.0, cover_y - 15.0, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
                name=f"sk_{body_name}_cboss_{int(bx)}_{int(bz)}",
            )
            b.sketch_polygon([[wall_x, bz - 16.5], [wall_x, bz - 5.5], [inner_x, bz - 5.5]], closed=True)
            b.finish_sketch()
            b.extrude(sk_cb, distance=15.0, direction="negative", operation="join", targets=[body_name])
        b.cylinder(
            diameter=4.6,
            height=9.0,
            base=[bx, cover_y - 8.5, bz],
            axis="Y",
            operation="cut",
            targets=[body_name],
        )

    # Interlocking alignment tenons at Z = SECTION_H (mating into backpack_mid mortises)
    for sx in (-1.0, 1.0):
        tx0 = (-HALF_W + 0.5 * (WALL_T - TENON_W)) if sx < 0 else (HALF_W - 0.5 * (WALL_T + TENON_W))
        b.box(
            TENON_W,
            TENON_LEN,
            TENON_H + 0.5,
            corner=[tx0, STANDOFF_DEPTH + 26.0, SECTION_H - 0.5],
            operation="join",
            targets=[body_name],
        )
    for bx0 in (-42.0, 18.0):
        b.box(
            TENON_LEN,
            TENON_W,
            TENON_H + 0.5,
            corner=[bx0, STANDOFF_DEPTH + 0.5 * (BACK_T - TENON_W), SECTION_H - 0.5],
            operation="join",
            targets=[body_name],
        )

    # 3.0 mm 45-degree rear outer edge chamfers
    _add_rear_edge_chamfers(b, body_name, y_pos=cover_y, z_pos=SECTION_H / 2.0, length=SECTION_H, edge_axis="Z")


def build_bottom() -> list[dict[str, Any]]:
    """Build lower backpack shell with monolithic 50 mm spacer, AdamsTech AC inlet, and 2x Voron keystones."""
    b = SolidCraftBuilder()
    name = "backpack_bottom"
    _build_standing_end_shell(b, name)

    # Bottom service cable-entry slot in bottom end cap (Z in [0, WALL_T])
    b.box(36.0, 16.0, WALL_T + 1.0, corner=[-18.0, STANDOFF_DEPTH + 32.0, -0.5], operation="cut", targets=[name])

    # Hidden front-backplate bed entry port (X in [-22, 22], Z in [44, 62]) + 50 mm bed cable bridge
    b.box(44.0, BACK_T + 1.0, 18.0, corner=[-22.0, STANDOFF_DEPTH - 0.5, 44.0], operation="cut", targets=[name])
    for gx0 in (-26.0, 22.0):
        b.box(4.0, STANDOFF_DEPTH - 9.5, 12.5, corner=[gx0, 10.0, SPACER_H - 0.5], operation="join", targets=[name])
        for y_slot in (20.0, 35.0):
            b.box(5.0, 5.0, 3.0, corner=[gx0 - 0.5, y_slot, 44.0], operation="cut", targets=[name])

    # Hidden front-backplate lower-stepper wire ports (X centered at +/-88.0, Z in [48, 62])
    for wx0 in (-100.0, 76.0):
        b.box(24.0, BACK_T + 1.0, 14.0, corner=[wx0, STANDOFF_DEPTH - 0.5, 48.0], operation="cut", targets=[name])

    # Voron AdamsTech / JR-101-1F AC inlet+switch cutout on X_print = -115.0 (x_left = +115.0 right wall)
    # Centered at Z_print = 42.0, Y_print = 88.0 (z_s = 38.0)
    ac_y = STANDOFF_DEPTH + AC_Z_S
    ac_z = AC_Z_ASM
    b.box(2.0, 40.0, 60.0, corner=[-HALF_W + WALL_T - 0.5, ac_y - 20.0, ac_z - 30.0], operation="join", targets=[name])
    sk_ac_bev = b.create_sketch(
        plane={"origin": [0.0, ac_y - 20.0, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_ac_boss_bevel",
    )
    b.sketch_polygon(
        [
            [-HALF_W + WALL_T - 0.5, ac_z - 32.0],
            [-HALF_W + WALL_T - 0.5, ac_z - 29.5],
            [-HALF_W + WALL_T + 1.5, ac_z - 29.5],
        ],
        closed=True,
    )
    b.finish_sketch()
    b.extrude(sk_ac_bev, distance=40.0, direction="negative", operation="join", targets=[name])

    # Main 47.2 x 26.4 mm through-cut + 4x internal snap-in clip pockets (1.5 mm outer retaining lip)
    b.box(9.0, 26.4, 47.2, corner=[-HALF_W - 0.5, ac_y - 13.2, ac_z - 23.6], operation="cut", targets=[name])
    for z0, z1 in ((ac_z - 19.5, ac_z - 8.5), (ac_z + 8.5, ac_z + 19.5)):
        for y0, y1 in ((ac_y - 14.9, ac_y - 13.0), (ac_y + 13.0, ac_y + 14.9)):
            b.box(6.5, y1 - y0, z1 - z0, corner=[-HALF_W + 1.5, y0, z0], operation="cut", targets=[name])

    # 2x Voron Keystone snap-in pockets (USB + RJ45 Ethernet) on X_print = +115.0 (x_left = -115.0 left wall)
    # Centered at Z_print = 42.0, Y_print = 79.5 & 98.6 (19.1 mm pitch)
    ks_y_mid = STANDOFF_DEPTH + 0.5 * (KEYSTONE_Z_S[0] + KEYSTONE_Z_S[1])
    ks_z = KEYSTONE_Z_ASM
    b.box(4.5, 40.0, 30.0, corner=[HALF_W - 9.5, ks_y_mid - 20.0, ks_z - 15.0], operation="join", targets=[name])
    sk_ks_bev = b.create_sketch(
        plane={"origin": [0.0, ks_y_mid - 20.0, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_ks_boss_bevel",
    )
    b.sketch_polygon(
        [
            [HALF_W - WALL_T + 0.5, ks_z - 19.0],
            [HALF_W - WALL_T + 0.5, ks_z - 14.5],
            [HALF_W - 9.5, ks_z - 14.5],
        ],
        closed=True,
    )
    b.finish_sketch()
    b.extrude(sk_ks_bev, distance=40.0, direction="negative", operation="join", targets=[name])

    # Exact Voron stepped keystone profile (u = distance inward from outer wall, v = Z - 42.0)
    ks_uv = [
        (-0.5, -8.10),
        (0.0, -8.10),
        (4.0, -11.625),
        (8.0, -11.625),
        (8.0, -9.63),
        (10.0, -9.63),
        (10.0, 9.63),
        (8.0, 9.63),
        (8.0, 11.275),
        (6.8, 11.275),
        (5.2, 9.675),
        (0.0, 9.675),
        (-0.5, 9.675),
    ]
    ks_poly = [[HALF_W - u, ks_z + v] for u, v in ks_uv]
    for idx, z_s in enumerate(KEYSTONE_Z_S):
        y0 = STANDOFF_DEPTH + z_s - 7.45
        sk_k = b.create_sketch(
            plane={"origin": [0.0, y0, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
            name=f"sk_keystone_{idx}",
        )
        b.sketch_polygon(ks_poly, closed=True)
        b.finish_sketch()
        b.extrude(sk_k, distance=14.9, direction="negative", operation="cut", targets=[name])

    b.assign_appearance([name], "printed_black")
    return b.steps


def build_mid() -> list[dict[str, Any]]:
    """Build mid backpack shell (prints flat on backplate: X in [-113, 113], Y in [0, 200], Z in [0, 66])."""
    b = SolidCraftBuilder()
    name = "backpack_mid"
    b.add_param("width", WIDTH, "mm", "Backpack outer width")
    b.add_param("section_h", SECTION_H, "mm", "Section height")
    b.add_param("shell_depth", SHELL_DEPTH, "mm", "Shell depth from outer backplate to cover seat")

    # Flat backplate Z in [0, BACK_T]
    b.box(WIDTH, SECTION_H, BACK_T, corner=[-HALF_W, 0.0, 0.0], operation="new", body_name=name)

    # Left & right outer walls Z in [BACK_T, SHELL_DEPTH]
    wall_h = SHELL_DEPTH - BACK_T
    b.box(WALL_T, SECTION_H, wall_h, corner=[-HALF_W, 0.0, BACK_T], operation="join", targets=[name])
    b.box(WALL_T, SECTION_H, wall_h, corner=[HALF_W - WALL_T, 0.0, BACK_T], operation="join", targets=[name])

    # 4x flush rear M5 countersunk holes tying backplate to internal dual TS35 DIN rails
    for hx in DIN_XS:
        for hy in (30.0, 170.0):
            _add_flush_din_mount(b, name, base=[hx, hy, -0.5], axis="Z", csink_base=[hx, hy, -0.2])

    # 6 M3 cover-mounting bosses in upper cavity (Z in [SHELL_DEPTH - 15, SHELL_DEPTH]) with 45-deg gusset
    for bx, by in COVER_BOSS_COORDS:
        sign_x = -1.0 if bx < 0 else 1.0
        wall_x = sign_x * (HALF_W - WALL_T)
        inner_x = wall_x - sign_x * 11.0
        x0, x1 = min(wall_x, inner_x), max(wall_x, inner_x)
        boss_z0 = SHELL_DEPTH - 15.0
        b.box(x1 - x0, 11.0, 15.0, corner=[x0, by - 5.5, boss_z0], operation="join", targets=[name])
        sk_g = b.create_sketch(
            plane={"origin": [0.0, by - 5.5, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
            name=f"sk_mid_boss_gusset_{int(bx)}_{int(by)}",
        )
        b.sketch_polygon([[wall_x, boss_z0 - 11.0], [wall_x, boss_z0], [inner_x, boss_z0]], closed=True)
        b.finish_sketch()
        b.extrude(sk_g, distance=11.0, direction="negative", operation="join", targets=[name])
        b.cylinder(diameter=4.6, height=9.0, base=[bx, by, SHELL_DEPTH - 8.5], axis="Z", operation="cut", targets=[name])

    # Interlocking alignment mortises at Y = 0 and Y = SECTION_H (0.2 mm clearance per side)
    mw = TENON_W + 2.0 * TENON_CLR
    ml = TENON_LEN + 2.0 * TENON_CLR
    md = TENON_H + 0.5
    for y_mort in (-0.5, SECTION_H - md):
        for sx in (-1.0, 1.0):
            mx0 = (-HALF_W + 0.5 * (WALL_T - mw)) if sx < 0 else (HALF_W - 0.5 * (WALL_T + mw))
            b.box(mw, md + 0.5, ml, corner=[mx0, y_mort, 26.0 - TENON_CLR], operation="cut", targets=[name])
        for bx0 in (-42.0, 18.0):
            b.box(ml, md + 0.5, mw, corner=[bx0 - TENON_CLR, y_mort, 0.5 * (BACK_T - mw)], operation="cut", targets=[name])

    _add_rear_edge_chamfers(b, name, y_pos=SECTION_H / 2.0, z_pos=SHELL_DEPTH, length=SECTION_H, edge_axis="Y")

    b.assign_appearance([name], "printed_black")
    return b.steps


def build_top() -> list[dict[str, Any]]:
    """Build upper backpack shell with monolithic 50 mm top spacer and CPAP hose exit port."""
    b = SolidCraftBuilder()
    name = "backpack_top"
    _build_standing_end_shell(b, name)

    # Top CPAP hose exit collar + Ø23 mm port centered on WS7040 outlet (Z_print = 0..4 -> z_asm = 596..600)
    outlet_y = STANDOFF_DEPTH + WS7040_OUTLET_Z_S
    b.cylinder(
        diameter=29.0,
        height=10.0,
        base=[WS7040_OUTLET_X, outlet_y, 0.0],
        axis="Z",
        operation="join",
        targets=[name],
    )
    b.cylinder(
        diameter=23.0,
        height=12.0,
        base=[WS7040_OUTLET_X, outlet_y, -0.5],
        axis="Z",
        operation="cut",
        targets=[name],
    )

    # Toolhead umbilical exit collar + Ø16 mm port in top end cap (Z_print = 0..6 -> z_asm = 594..600)
    b.cylinder(
        diameter=22.0,
        height=10.0,
        base=[-50.0, STANDOFF_DEPTH + 40.0, 0.0],
        axis="Z",
        operation="join",
        targets=[name],
    )
    b.cylinder(
        diameter=16.0,
        height=12.0,
        base=[-50.0, STANDOFF_DEPTH + 40.0, -0.5],
        axis="Z",
        operation="cut",
        targets=[name],
    )

    # Hidden front-backplate upper-stepper & optical endstop wire ports (Z_print in [46, 60] -> z_asm in [540, 554])
    for wx0 in (-100.0, 76.0):
        b.box(24.0, BACK_T + 1.0, 14.0, corner=[wx0, STANDOFF_DEPTH - 0.5, 46.0], operation="cut", targets=[name])

    b.assign_appearance([name], "printed_black")
    return b.steps


def _build_cover(variant: str) -> list[dict[str, Any]]:
    """Build one 230x200x5 hex-vented rear cover plate with quiet 24V fan mounts (8015 bottom/mid, 6015+intake top)."""
    b = SolidCraftBuilder()
    name = f"backpack_cover_{variant}"

    sk = b.create_sketch("XY", name=f"sk_{name}")
    b.sketch_rect_two_point(-HALF_W, 0.0, HALF_W, SECTION_H)

    # Honeycombed hex pattern in single sketch for fast single-extrude manifold plate
    hex_w = 15.0  # flat-to-flat across hex
    pitch_x = 18.5
    pitch_y = 16.0
    for row in range(10):
        cy = 28.0 + row * pitch_y
        x_off = (pitch_x / 2.0) if (row % 2 == 1) else 0.0
        for col in range(-5, 6):
            cx = col * pitch_x + x_off
            if abs(cx) > HALF_W - 18.0:
                continue
            if any(math.hypot(cx - bx, cy - by) < 16.0 for bx, by in COVER_BOSS_COORDS):
                continue
            # Bottom cover: preserve 8015 fan mounting ring over PSUs / SSR (0, 130)
            if variant == "bottom":
                dist_fan = math.hypot(cx, cy - 130.0)
                if 34.0 < dist_fan < 54.0:
                    continue
            # Mid cover: preserve 8015 fan mounting ring over Octopus Pro (0, 150)
            if variant == "mid":
                dist_fan = math.hypot(cx - OCTOPUS_CX, cy - 150.0)
                if 34.0 < dist_fan < 54.0:
                    continue
            # Top cover: circular intake grille zone around WS7040 (40, 120) + 6015 fan ring over RPi4 (-64, 46)
            if variant == "top":
                dist_ws = math.hypot(cx - WS7040_CX, cy - 120.0)
                if 24.0 < dist_ws < 38.0:
                    continue
                dist_rpi = math.hypot(cx - RPI_CX, cy - 46.0)
                if 24.0 < dist_rpi < 40.0:
                    continue
            b.sketch_polygon(hexagon_points(w=hex_w, rot_deg=30.0, cx=cx, cy=cy), closed=True)

    b.finish_sketch()
    b.extrude(sk, distance=COVER_T, operation="new", body_name=name)

    # 6 M3 countersunk mounting holes
    for bx, by in COVER_BOSS_COORDS:
        b.cylinder(diameter=3.4, height=COVER_T + 1.0, base=[bx, by, -0.5], axis="Z", operation="cut", targets=[name])
        b.cone(
            diameter=3.4,
            top_diameter=6.4,
            height=1.6,
            base=[bx, by, COVER_T - 1.5],
            axis="Z",
            operation="cut",
            targets=[name],
        )

    # Bottom & Mid covers: 8015 quiet fan mounting holes (71.5 mm pitch)
    if variant in ("bottom", "mid"):
        fan_cx = 0.0 if variant == "bottom" else OCTOPUS_CX
        fan_cy = 130.0 if variant == "bottom" else 150.0
        for dx in (-35.75, 35.75):
            for dy in (-35.75, 35.75):
                b.cylinder(
                    diameter=3.4,
                    height=COVER_T + 1.0,
                    base=[fan_cx + dx, fan_cy + dy, -0.5],
                    axis="Z",
                    operation="cut",
                    targets=[name],
                )

    # Top cover: 6015 quiet fan mounting holes (50.0 mm pitch) over RPi4
    if variant == "top":
        for dx in (-25.0, 25.0):
            for dy in (-25.0, 25.0):
                b.cylinder(
                    diameter=3.4,
                    height=COVER_T + 1.0,
                    base=[RPI_CX + dx, 46.0 + dy, -0.5],
                    axis="Z",
                    operation="cut",
                    targets=[name],
                )

    # 45-deg 2.0 mm outer edge bevel on rear face (Z=4)
    ch = 2.0
    s2 = math.sqrt(2.0)
    for sx in (-1.0, 1.0):
        t_ch = Mat4.translate(sx * HALF_W, SECTION_H / 2.0, COVER_T) @ Mat4.rotate((0.0, 45.0, 0.0))
        b.extrude_t(
            t_ch,
            lambda bld, w=ch * s2: bld.sketch_rect_center(0.0, 0.0, w, SECTION_H + 2.0),
            distance=ch * s2,
            center=True,
            operation="cut",
            targets=[name],
        )

    b.assign_appearance([name], "printed_black")
    return b.steps


def build_cover_bottom() -> list[dict[str, Any]]:
    return _build_cover("bottom")


def build_cover_mid() -> list[dict[str, Any]]:
    return _build_cover("mid")


def build_cover_top() -> list[dict[str, Any]]:
    return _build_cover("top")
