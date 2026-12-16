"""SolidCraft models for faceted M45-style 6-rod hexapod Semitruck Prime top motor mount."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder, hexagon_points

DEFAULT_K = 126.094011
DEFAULT_RISE = 131.0  # motor face at h + 131.0 (Z=731 when h=600)
DEFAULT_MOTOR_OX = 0.0
DEFAULT_MOTOR_OY = 0.0

FOOT_S = 55.0
HUB_S = 18.0
R_HUB = 34.0
Z_FOOT_SOCK = 6.0
HUB_PLATE_T = 8.0   # strut intersection Z below motor face (-8.0)
HUB_CROWN_T = 10.0  # solid top crown thickness above central vault
HUB_TOTAL_H = 24.0  # total faceted hub height (0 .. -24.0)
ROD_OD = 6.0
ROD_BORE = 6.15


def _unit_vec(v: tuple[float, float, float]) -> tuple[float, float, float]:
    n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return (v[0] / n, v[1] / n, v[2] / n)


def _xy_polygon_sketch(b: SolidCraftBuilder, pts: list[list[float]], z: float, name: str) -> str:
    sk = b.create_sketch(plane="XY", offset=z, name=name)
    b.sketch_polygon(pts)
    b.finish_sketch()
    return sk


def _truncated_tri_pts(hx: float, hy: float) -> list[list[float]]:
    """6 CCW vertices of a 3-fold symmetric truncated-triangle facet profile."""
    pts: list[list[float]] = []
    for a_deg in (0.0, 120.0, 240.0):
        t = Mat4.rotate_z(a_deg)
        p0 = t.point((-hx, -hy, 0.0))
        p1 = t.point((hx, -hy, 0.0))
        pts.append([p0[0], p0[1]])
        pts.append([p1[0], p1[1]])
    return pts


def _chamfer_rect_pts(hx: float, hy: float, c: float, cx: float = 0.0, cy: float = 0.0) -> list[list[float]]:
    """8 CCW vertices of a 45-degree chamfered rectangle centered at (cx, cy)."""
    raw = [
        (hx - c, -hy),
        (hx, -hy + c),
        (hx, hy - c),
        (hx - c, hy),
        (-hx + c, hy),
        (-hx, hy - c),
        (-hx, -hy + c),
        (-hx + c, -hy),
    ]
    return [[cx + x, cy + y] for x, y in raw]


def strut_endpoints(
    k: float = DEFAULT_K,
    rise: float = DEFAULT_RISE,
    h: float = 0.0,
) -> list[tuple[int, float, tuple[float, float, float], tuple[float, float, float], tuple[float, float, float], float]]:
    """Return (tower_idx, side, p_foot, p_hub, v_unit, rod_len) for all 6 hexapod struts."""
    z_foot = h + Z_FOOT_SOCK
    z_hub = h + rise - HUB_PLATE_T
    out = []
    for idx, a_deg in enumerate((0.0, 120.0, 240.0)):
        t = Mat4.rotate_z(a_deg)
        for side in (-1.0, 1.0):
            pf = t.point((side * FOOT_S, -k, z_foot))
            ph = t.point((side * HUB_S, -R_HUB, z_hub))
            dv = (ph[0] - pf[0], ph[1] - pf[1], ph[2] - pf[2])
            length = math.sqrt(dv[0] ** 2 + dv[1] ** 2 + dv[2] ** 2)
            out.append((idx, side, pf, ph, (dv[0] / length, dv[1] / length, dv[2] / length), length))
    return out


def build_hub(
    k: float = DEFAULT_K,
    rise: float = DEFAULT_RISE,
    motor_ox: float = DEFAULT_MOTOR_OX,
    motor_oy: float = DEFAULT_MOTOR_OY,
    print_orientation: bool = True,
) -> list[dict[str, Any]]:
    """Build faceted M45-style `semitruck_prime_hub` centered on (motor_ox, motor_oy)."""
    b = SolidCraftBuilder()
    b.add_param("k", k, "mm", "Top 2040 beam centerline radius")
    b.add_param("rise", rise, "mm", "Motor face height above top 2040 extrusions")
    b.add_param("motor_ox", motor_ox, "mm", "Motor shaft X offset")
    b.add_param("motor_oy", motor_oy, "mm", "Motor shaft Y offset")

    body = "semitruck_prime_hub"

    # 1. Outer 3-section faceted truncated-triangle loft (motor face Z=0 down to skirt Z=-24)
    sec_top = _xy_polygon_sketch(b, _truncated_tri_pts(22.0, 34.0), 0.0, "hub_top_sk")
    sec_mid = _xy_polygon_sketch(b, _truncated_tri_pts(26.5, 41.5), -HUB_PLATE_T, "hub_mid_sk")
    sec_bot = _xy_polygon_sketch(b, _truncated_tri_pts(30.0, 52.5), -HUB_TOTAL_H, "hub_bot_sk")
    b.cmd("solid.loft", sections=[{"sketch": sec_top}, {"sketch": sec_mid}, {"sketch": sec_bot}], operation="new", body_name=body)

    # 2. Central underside faceted hex vault (Z=-24.5 up to Z=-HUB_CROWN_T=-10.0)
    #    rot_deg=30 puts vertices into beam-side arches and flats toward the 6 struts
    cav_top = _xy_polygon_sketch(b, hexagon_points(30.5 * math.sqrt(3.0), rot_deg=30.0), -HUB_CROWN_T, "hub_cav_top_sk")
    cav_bot = _xy_polygon_sketch(b, hexagon_points(35.0 * math.sqrt(3.0), rot_deg=30.0), -HUB_TOTAL_H - 0.5, "hub_cav_bot_sk")
    b.cmd(
        "solid.loft",
        sections=[{"sketch": cav_top}, {"sketch": cav_bot}],
        operation="cut",
        targets=[body],
    )

    # 3. Three beam-side 45-degree gable window arches between each strut pair (prints support-free upside down)
    for a_deg in (0.0, 120.0, 240.0):
        t_arch = Mat4.rotate_z(a_deg) @ Mat4.translate(0.0, -24.0, 0.0) @ Mat4.rotate_x(90.0)

        def draw_arch(s: SolidCraftBuilder) -> None:
            s.sketch_polygon(
                [
                    [-10.0, -HUB_TOTAL_H - 0.5],
                    [10.0, -HUB_TOTAL_H - 0.5],
                    [10.0, -22.0],
                    [0.0, -12.0],
                    [-10.0, -22.0],
                ]
            )

        b.extrude_t(t_arch, draw_arch, distance=32.0, operation="cut", targets=[body], sketch_name=f"arch_{int(a_deg)}")

    # 4. 6 angled Ø6.15 mm CF rod sockets embedded into the chamfered corner skirts (~20.9 mm deep)
    for _, _, _, ph, vu, _ in strut_endpoints(k=k, rise=rise, h=-rise):
        neg_v = (-vu[0], -vu[1], -vu[2])
        p_in = (ph[0] + 4.0 * vu[0], ph[1] + 4.0 * vu[1], ph[2] + 4.0 * vu[2])
        b.cylinder(
            diameter=ROD_BORE,
            height=30.0,
            base=list(p_in),
            axis=list(neg_v),
            operation="cut",
            targets=[body],
        )

    # 5. Centered NEMA17 pilot bore (Ø22.5) + 4x M3 mounting bores (31x31 mm) sized for M3x10 (5.5 mm flange)
    b.cylinder(
        diameter=22.5,
        height=HUB_CROWN_T + 4.0,
        base=[motor_ox, motor_oy, -HUB_CROWN_T - 2.0],
        axis="Z",
        operation="cut",
        targets=[body],
    )
    for sx in (-15.5, 15.5):
        for sy in (-15.5, 15.5):
            b.cylinder(
                diameter=3.4,
                height=HUB_CROWN_T + 4.0,
                base=[motor_ox + sx, motor_oy + sy, -HUB_CROWN_T - 2.0],
                axis="Z",
                operation="cut",
                targets=[body],
            )
            b.cylinder(
                diameter=6.2,
                height=5.0,
                base=[motor_ox + sx, motor_oy + sy, -HUB_CROWN_T - 0.5],
                axis="Z",
                operation="cut",
                targets=[body],
            )

    if print_orientation:
        # Flip motor face onto print bed at Z=0; faceted skirts & gable arches print upward support-free
        b.move_matrix([body], Mat4.rotate_y(180.0))

    b.assign_appearance([body], "printed_purple")
    return b.steps


def build_foot(
    mirror: bool = False,
    k: float = DEFAULT_K,
    rise: float = DEFAULT_RISE,
) -> list[dict[str, Any]]:
    """Build chunky faceted `semitruck_prime_foot_l` (mirror=True) or `semitruck_prime_foot_r` (mirror=False)."""
    b = SolidCraftBuilder()
    b.add_param("k", k, "mm", "Top 2040 beam centerline radius")
    b.add_param("rise", rise, "mm", "Motor face height above top 2040 extrusions")

    body = "semitruck_prime_foot_l" if mirror else "semitruck_prime_foot_r"
    side = -1.0 if mirror else 1.0

    # Strut direction in beam-local frame (foot center at (0, 0, 0), beam top Z=0)
    dx = side * (HUB_S - FOOT_S)
    dy = k - R_HUB
    dz = (rise - HUB_PLATE_T) - Z_FOOT_SOCK  # 117.0 mm
    vu = _unit_vec((dx, dy, dz))

    # Rod center at buttress top plateau Z=20.0 (14 mm above Z_FOOT_SOCK=6.0)
    s_top = (20.0 - Z_FOOT_SOCK) / vu[2]
    cx_top = s_top * vu[0]
    cy_top = s_top * vu[1]

    # 1. Chunky 45-degree chamfered base flange (44 x 20 x 8 mm)
    sk_base = _xy_polygon_sketch(b, _chamfer_rect_pts(22.0, 10.0, 3.0), 0.0, "foot_base_sk")
    b.extrude(sk_base, 8.0, operation="new", body_name=body)

    # 2. Chamfered pyramidal buttress loft (overlapping base at Z=6.0 up to Z=20.0 centered around angled rod)
    sk_pyr_bot = _xy_polygon_sketch(b, _chamfer_rect_pts(9.5, 9.5, 2.2), Z_FOOT_SOCK, "foot_pyr_bot_sk")
    sk_pyr_top = _xy_polygon_sketch(b, _chamfer_rect_pts(7.0, 6.5, 2.0, cx=cx_top, cy=cy_top), 20.0, "foot_pyr_top_sk")
    b.cmd(
        "solid.loft",
        sections=[{"sketch": sk_pyr_bot}, {"sketch": sk_pyr_top}],
        operation="join",
        targets=[body],
    )

    # 3. Blind Ø6.15 mm rod bore starting at [0, 0, Z_FOOT_SOCK] upward along +v_unit (~18 mm socket engagement)
    b.cylinder(
        diameter=ROD_BORE,
        height=24.0,
        base=[0.0, 0.0, Z_FOOT_SOCK],
        axis=list(vu),
        operation="cut",
        targets=[body],
    )

    # 4. 2x M5x10 mounting holes at +-16.0 mm along 2040 beam with top counterbores
    for sx in (-16.0, 16.0):
        b.cylinder(diameter=5.4, height=12.0, base=[sx, 0.0, -2.0], axis="Z", operation="cut", targets=[body])
        b.cylinder(diameter=9.5, height=5.0, base=[sx, 0.0, 4.5], axis="Z", operation="cut", targets=[body])

    b.assign_appearance([body], "printed_purple")
    return b.steps
