"""SolidCraft modular 3-section Right-side CPAP + dual-muffler backpack (116 mm deep) and acoustic covers."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.backpack import (
    BACK_T,
    COVER_BOSS_COORDS,
    COVER_T,
    FRAME_BOLT_XS,
    FRAME_BOLT_ZS,
    HALF_W,
    SECTION_H,
    SPACER_H,
    SPACER_NOSE_HW,
    STANDOFF_DEPTH,
    TENON_CLR,
    TENON_H,
    TENON_LEN,
    TENON_W,
    WALL_T,
    WIDTH,
    Z_BASE_BOTTOM,
    Z_BASE_MID,
    Z_BASE_TOP,
)
from cad.solidcraft.common import Mat4, SolidCraftBuilder, hexagon_points
from cad.solidcraft.cpap_muffler import CRADLE_MOUNT_XS, MUFFLER_CRADLE_Z_CENTER, WS7040_MOUNT_HOLES

# Right-side CPAP backpack depth: 116 mm outer (6 mm backplate + 110 mm inner cavity -> clears Ø98 mm muffler flanges)
SHELL_DEPTH = 116.0
MUFFLER_Z_S = BACK_T + MUFFLER_CRADLE_Z_CENTER  # 61.0 mm from outer backplate

# Right-face internal layout coordinates (x_right, z_asm, z_s)
INTAKE_MUFFLER_CX = -54.0
INTAKE_MUFFLER_CZ = 410.0  # Z in [268, 552] (38 mm inlet at top Z=510..552, 22 mm outlet at bottom Z=268..310)
INTAKE_CRADLE_ZS = (345.0, 475.0)  # both inside 200 mm main body [310, 510]

EXHAUST_MUFFLER_CX = 54.0
EXHAUST_MUFFLER_CZ = 467.0  # Z in [295, 584] (22 mm inlet at bottom Z=295..392, 22 mm outlet at top Z=542..584)
EXHAUST_CRADLE_ZS = (425.0, 510.0)  # both inside 150 mm main body [392, 542]

WS7040_CX = 31.6  # scroll center 31.6 + 22.4 outlet offset = 54.0 mm (directly under exhaust muffler inlet)
WS7040_CZ = 175.0
WS7040_MOUNT_H = 20.0
WS7040_Z_S = BACK_T + WS7040_MOUNT_H + 13.0  # 39.0 mm scroll centerline

DRIVER_CX = -54.0
DRIVER_CZ = 95.0
DRIVER_STANDOFF_H = 5.0
DRIVER_HOLES_LOCAL = [(-18.15, -23.15), (18.15, -23.15), (-18.15, 23.15), (18.15, 23.15)]


def _add_rear_edge_chamfers(
    b: SolidCraftBuilder,
    target: str,
    y_pos: float,
    z_pos: float,
    length: float,
    edge_axis: str,
) -> None:
    """Cut 3.0 mm 45-degree chamfers along the two outer rear edges."""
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


def _add_m4_backplate_insert(b: SolidCraftBuilder, target: str, pos: list[float], axis: str) -> None:
    """Cut an M4 heat-set insert bore (Ø5.6 x 5.2 mm) from the inner backplate face."""
    b.cylinder(diameter=5.6, height=5.2, base=pos, axis=axis, operation="cut", targets=[target])


def _build_standing_end_shell(b: SolidCraftBuilder, body_name: str) -> None:
    """Build standing-print 116 mm deep end shell with monolithic 50 mm tapered 2040 spacer.

    Print frame: X in [-115, 115], Y in [0, 166] (0..50 spacer, 50..56 backplate, 56..166 cavity),
    Z in [0, 203] (0..200 shell + 3 mm alignment tenons).
    """
    b.add_param("width", WIDTH, "mm", "CPAP backpack outer width")
    b.add_param("section_h", SECTION_H, "mm", "Section height")
    b.add_param("shell_depth", SHELL_DEPTH, "mm", "Shell depth from outer backplate to cover seat")
    b.add_param("standoff_depth", STANDOFF_DEPTH, "mm", "Integrated 2040 spacer depth")

    # End cap on print bed (Z in [0, WALL_T], Y in [50, 166])
    b.box(WIDTH, SHELL_DEPTH, WALL_T, corner=[-HALF_W, STANDOFF_DEPTH, 0.0], operation="new", body_name=body_name)

    # Backplate (Y in [50, 56], Z in [WALL_T, 200])
    b.box(
        WIDTH,
        BACK_T,
        SECTION_H - WALL_T,
        corner=[-HALF_W, STANDOFF_DEPTH, WALL_T],
        operation="join",
        targets=[body_name],
    )

    # Left and right outer walls (Y in [56, 166], Z in [WALL_T, 200])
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

    # Monolithic 50 mm tapered spacer (Y in [0, 50], Z in [0, 40]) + 45-deg self-supporting overhang
    sk_sp = b.create_sketch("XY", offset=0.0, name=f"sk_{body_name}_spacer")
    b.sketch_polygon(
        [
            [-SPACER_NOSE_HW, 0.0],
            [SPACER_NOSE_HW, 0.0],
            [HALF_W, STANDOFF_DEPTH],
            [-HALF_W, STANDOFF_DEPTH],
        ],
        closed=True,
    )
    b.finish_sketch()
    b.extrude(sk_sp, distance=SPACER_H, operation="join", targets=[body_name])

    # 6x M5 through-bores + deep rear counterbores (25 mm from 2040 face -> standard M5x30 bolts)
    for fx in FRAME_BOLT_XS:
        for fz in FRAME_BOLT_ZS:
            b.cylinder(diameter=5.4, height=STANDOFF_DEPTH + BACK_T + 1.0, base=[fx, -0.5, fz], axis="Y", operation="cut", targets=[body_name])
            b.cylinder(diameter=10.4, height=STANDOFF_DEPTH + BACK_T - 25.0 + 1.0, base=[fx, 25.0, fz], axis="Y", operation="cut", targets=[body_name])

    # 6x M3 cover-mounting bosses at rear opening (Y in [151, 166]) with 45-deg print-friendly gusset
    for bx, bz in COVER_BOSS_COORDS:
        sign_x = -1.0 if bx < 0 else 1.0
        wall_x = sign_x * (HALF_W - WALL_T)
        inner_x = wall_x - sign_x * 11.0
        x0, x1 = min(wall_x, inner_x), max(wall_x, inner_x)
        boss_y0 = STANDOFF_DEPTH + SHELL_DEPTH - 15.0
        b.box(x1 - x0, 15.0, 11.0, corner=[x0, boss_y0, bz - 5.5], operation="join", targets=[body_name])
        if bz > 20.0:
            sk_g = b.create_sketch(
                plane={"origin": [0.0, boss_y0, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
                name=f"sk_{body_name}_gusset_{int(bx)}_{int(bz)}",
            )
            b.sketch_polygon([[wall_x, bz - 16.5], [wall_x, bz - 5.5], [inner_x, bz - 5.5]], closed=True)
            b.finish_sketch()
            b.extrude(sk_g, distance=15.0, direction="negative", operation="join", targets=[body_name])
        b.cylinder(
            diameter=4.6,
            height=9.0,
            base=[bx, STANDOFF_DEPTH + SHELL_DEPTH - 8.5, bz],
            axis="Y",
            operation="cut",
            targets=[body_name],
        )

    # Interlocking alignment tenons protruding +Z at Z = SECTION_H..SECTION_H + TENON_H
    for sx in (-1.0, 1.0):
        tx0 = (-HALF_W + 0.5 * (WALL_T - TENON_W)) if sx < 0 else (HALF_W - 0.5 * (WALL_T + TENON_W))
        b.box(TENON_W, TENON_LEN, TENON_H, corner=[tx0, STANDOFF_DEPTH + 44.0, SECTION_H], operation="join", targets=[body_name])
    for bx0 in (-42.0, 18.0):
        b.box(TENON_LEN, TENON_W, TENON_H, corner=[bx0, STANDOFF_DEPTH + 0.5 * (BACK_T - TENON_W), SECTION_H], operation="join", targets=[body_name])

    _add_rear_edge_chamfers(
        b,
        body_name,
        y_pos=STANDOFF_DEPTH + SHELL_DEPTH,
        z_pos=SECTION_H / 2.0,
        length=SECTION_H,
        edge_axis="Z",
    )


def build_bottom() -> list[dict[str, Any]]:
    """Build lower Right-side CPAP backpack shell (Z_asm in [0, 200], prints standing).

    Note: mounted via Mat4.rotate_z(180) so X_print = -x_right, Z_print = z_asm.
    Includes M4 backplate insert bores for WS7040 acoustic mount, M2.5 standoffs for CPAP driver,
    and hidden front-backplate wire port into printer frame.
    """
    b = SolidCraftBuilder()
    name = "cpap_backpack_bottom"
    _build_standing_end_shell(b, name)

    # Hidden front-backplate wire port for 24V + PWM cable run (Z_print in [46, 60], near CPAP driver)
    b.box(24.0, BACK_T + 1.0, 14.0, corner=[-DRIVER_CX - 12.0, STANDOFF_DEPTH - 0.5, 46.0], operation="cut", targets=[name])

    # 4x M2.5 heat-insert standoffs for CPAP driver enclosure on inner backplate (Y = 56..61)
    # In print frame: x_p = -x_right, z_p = z_asm
    for dx, dz in DRIVER_HOLES_LOCAL:
        px = -(DRIVER_CX + dx)
        pz = DRIVER_CZ + dz
        b.cylinder(
            diameter=7.0,
            height=DRIVER_STANDOFF_H,
            base=[px, STANDOFF_DEPTH + BACK_T, pz],
            axis="Y",
            operation="join",
            targets=[name],
        )
        b.cylinder(
            diameter=3.6,
            height=DRIVER_STANDOFF_H + 2.0,
            base=[px, STANDOFF_DEPTH + BACK_T - 1.5, pz],
            axis="Y",
            operation="cut",
            targets=[name],
        )

    # M4 heat-insert bores on inner backplate for WS7040 acoustic mount (lower pair at z_asm=140; upper pair in mid at 210)
    for hx, hz in WS7040_MOUNT_HOLES:
        z_asm = WS7040_CZ + hz
        if 10.0 <= z_asm <= SECTION_H - 6.0:
            _add_m4_backplate_insert(b, name, pos=[-(WS7040_CX + hx), STANDOFF_DEPTH + BACK_T - 4.7, z_asm], axis="Y")

    b.assign_appearance([name], "printed_black")
    return b.steps


def build_mid() -> list[dict[str, Any]]:
    """Build mid Right-side CPAP backpack shell (Z_asm in [200, 400], prints flat on backplate).

    Print frame: X in [-115, 115] (= x_right), Y in [0, 200] (= z_asm - 200), Z in [0, 116] (= z_s).
    """
    b = SolidCraftBuilder()
    name = "cpap_backpack_mid"
    b.add_param("width", WIDTH, "mm", "CPAP backpack outer width")
    b.add_param("section_h", SECTION_H, "mm", "Section height")
    b.add_param("shell_depth", SHELL_DEPTH, "mm", "Shell depth from outer backplate to cover seat")

    # Flat backplate Z in [0, BACK_T]
    b.box(WIDTH, SECTION_H, BACK_T, corner=[-HALF_W, 0.0, 0.0], operation="new", body_name=name)

    # Left & right outer walls Z in [BACK_T, SHELL_DEPTH]
    wall_h = SHELL_DEPTH - BACK_T
    b.box(WALL_T, SECTION_H, wall_h, corner=[-HALF_W, 0.0, BACK_T], operation="join", targets=[name])
    b.box(WALL_T, SECTION_H, wall_h, corner=[HALF_W - WALL_T, 0.0, BACK_T], operation="join", targets=[name])

    # Upper WS7040 acoustic mount M4 insert bores (z_asm = 210 -> y_mid = 10)
    for hx, hz in WS7040_MOUNT_HOLES:
        y_mid = (WS7040_CZ + hz) - Z_BASE_MID
        if 6.0 <= y_mid <= SECTION_H - 6.0:
            _add_m4_backplate_insert(b, name, pos=[WS7040_CX + hx, y_mid, BACK_T - 4.7], axis="Z")

    # Lower intake muffler cradle M4 insert bores (z_asm = 345 -> y_mid = 145)
    for cz in INTAKE_CRADLE_ZS:
        y_mid = cz - Z_BASE_MID
        if 6.0 <= y_mid <= SECTION_H - 6.0:
            for dx in CRADLE_MOUNT_XS:
                _add_m4_backplate_insert(b, name, pos=[INTAKE_MUFFLER_CX + dx, y_mid, BACK_T - 4.7], axis="Z")

    # 6x M3 cover-mounting bosses in upper cavity (Z in [SHELL_DEPTH - 15, SHELL_DEPTH]) with 45-deg gusset
    for bx, by in COVER_BOSS_COORDS:
        sign_x = -1.0 if bx < 0 else 1.0
        wall_x = sign_x * (HALF_W - WALL_T)
        inner_x = wall_x - sign_x * 11.0
        x0, x1 = min(wall_x, inner_x), max(wall_x, inner_x)
        boss_z0 = SHELL_DEPTH - 15.0
        b.box(x1 - x0, 11.0, 15.0, corner=[x0, by - 5.5, boss_z0], operation="join", targets=[name])
        sk_g = b.create_sketch(
            plane={"origin": [0.0, by - 5.5, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
            name=f"sk_cpap_mid_boss_gusset_{int(bx)}_{int(by)}",
        )
        b.sketch_polygon([[wall_x, boss_z0 - 11.0], [wall_x, boss_z0], [inner_x, boss_z0]], closed=True)
        b.finish_sketch()
        b.extrude(sk_g, distance=11.0, direction="negative", operation="join", targets=[name])
        b.cylinder(diameter=4.6, height=9.0, base=[bx, by, SHELL_DEPTH - 8.5], axis="Z", operation="cut", targets=[name])

    # Interlocking alignment mortises at Y = 0 and Y = SECTION_H (matching standing shells' tenons)
    mw = TENON_W + 2.0 * TENON_CLR
    ml = TENON_LEN + 2.0 * TENON_CLR
    md = TENON_H + 0.5
    for y_mort in (-0.5, SECTION_H - md):
        for sx in (-1.0, 1.0):
            mx0 = (-HALF_W + 0.5 * (WALL_T - mw)) if sx < 0 else (HALF_W - 0.5 * (WALL_T + mw))
            b.box(mw, md + 0.5, ml, corner=[mx0, y_mort, 44.0 - TENON_CLR], operation="cut", targets=[name])
        for bx0 in (-42.0, 18.0):
            b.box(ml, md + 0.5, mw, corner=[bx0 - TENON_CLR, y_mort, 0.5 * (BACK_T - mw)], operation="cut", targets=[name])

    _add_rear_edge_chamfers(b, name, y_pos=SECTION_H / 2.0, z_pos=SHELL_DEPTH, length=SECTION_H, edge_axis="Y")

    b.assign_appearance([name], "printed_black")
    return b.steps


def build_top() -> list[dict[str, Any]]:
    """Build upper Right-side CPAP backpack shell (Z_asm in [400, 600], prints standing on top cap).

    Note: mounted via Mat4.translate(0, -v_horiz_outer, 600) @ Mat4.rotate_x(180) so X_print = x_right,
    Z_print = 600 - z_asm. Includes Ø23 mm CPAP exhaust exit port centered on exhaust muffler outlet
    (X = +54, z_s = 61) and M4 backplate insert bores for upper muffler cradles.
    """
    b = SolidCraftBuilder()
    name = "cpap_backpack_top"
    _build_standing_end_shell(b, name)

    # Top CPAP exhaust hose exit collar + Ø23 mm port centered on exhaust muffler outlet (X=+54, z_s=61)
    outlet_y = STANDOFF_DEPTH + MUFFLER_Z_S
    b.cylinder(
        diameter=30.0,
        height=10.0,
        base=[EXHAUST_MUFFLER_CX, outlet_y, 0.0],
        axis="Z",
        operation="join",
        targets=[name],
    )
    b.cylinder(
        diameter=23.0,
        height=12.0,
        base=[EXHAUST_MUFFLER_CX, outlet_y, -0.5],
        axis="Z",
        operation="cut",
        targets=[name],
    )

    # M4 heat-insert bores on inner backplate for upper intake cradle (z_asm=475 -> Z_print=125)
    # and both exhaust cradles (z_asm=425, 510 -> Z_print=175, 90)
    for cx, czs in ((INTAKE_MUFFLER_CX, INTAKE_CRADLE_ZS), (EXHAUST_MUFFLER_CX, EXHAUST_CRADLE_ZS)):
        for cz in czs:
            if cz > Z_BASE_TOP:
                z_p = 600.0 - cz
                for dx in CRADLE_MOUNT_XS:
                    _add_m4_backplate_insert(b, name, pos=[cx + dx, STANDOFF_DEPTH + BACK_T - 4.7, z_p], axis="Y")

    b.assign_appearance([name], "printed_black")
    return b.steps


def _build_cover(variant: str) -> list[dict[str, Any]]:
    """Build one 230x200x5 Right-side CPAP backpack rear cover.

    Bottom & Mid covers are solid for acoustic containment of blower housing noise.
    Top cover has an upper intake hex grille centered over the 38 mm intake muffler inlet (X=-54, y=130).
    """
    b = SolidCraftBuilder()
    name = f"cpap_backpack_cover_{variant}"

    sk = b.create_sketch("XY", name=f"sk_{name}")
    b.sketch_rect_two_point(-HALF_W, 0.0, HALF_W, SECTION_H)

    if variant == "top":
        hex_w = 13.0
        pitch_x = 16.0
        pitch_y = 14.0
        grille_cx = INTAKE_MUFFLER_CX
        grille_cy = 132.0  # z_asm = 532 (directly over 38 mm intake muffler inlet)
        for row in range(8):
            cy = 82.0 + row * pitch_y
            x_off = (pitch_x / 2.0) if (row % 2 == 1) else 0.0
            for col in range(-6, 2):
                cx = col * pitch_x + x_off
                if math.hypot(cx - grille_cx, cy - grille_cy) > 38.0:
                    continue
                if any(math.hypot(cx - bx, cy - by) < 15.0 for bx, by in COVER_BOSS_COORDS):
                    continue
                b.sketch_polygon(hexagon_points(w=hex_w, rot_deg=30.0, cx=cx, cy=cy), closed=True)

    b.finish_sketch()
    b.extrude(sk, distance=COVER_T, operation="new", body_name=name)

    # 6x M3 countersunk mounting holes matching shell cover bosses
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

    # 45-deg 2.0 mm outer edge bevel on rear face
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
