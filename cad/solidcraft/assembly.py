"""SolidCraft full M45 delta printer assembly (from m45.scad)."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder, run_solidcraft

STEP_DIR = Path(__file__).resolve().parent.parent / "out" / "step"
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
EXTERNAL_CAD_DIR = REPO_ROOT / "External Cad Parts"
BED_STEP = EXTERNAL_CAD_DIR / "bed final v1.1.step"
HOTEND_STEP = EXTERNAL_CAD_DIR / "Mellow All Metal NF-Crazy-Volcano v17.step"
DIN_RAIL_STEP = EXTERNAL_CAD_DIR / "din rail.step"
DIN_CLIP_STEP = EXTERNAL_CAD_DIR / "din_clip_heat_insert.step"
LRS_STEP = EXTERNAL_CAD_DIR / "lrs 200 24.step"
PMT_STEP = EXTERNAL_CAD_DIR / "PMT-xxV200W2Bx_assy_asm.stp"
SSR_STEP = EXTERNAL_CAD_DIR / "SSR.step"
OCTOPUS_STEP = EXTERNAL_CAD_DIR / "Octopus_Pro - beta.stp"
RPI4_STEP = EXTERNAL_CAD_DIR / "Raspberry Pi 4 Model B.STEP"
WS7040_STEP = EXTERNAL_CAD_DIR / "10WS7040.step"
CPAP_DRIVER_STEP = EXTERNAL_CAD_DIR / "CPAP driver enclosure.step"


def _ensure_part_steps() -> None:
    """Build any missing dependency .step files before assembling."""
    needed = {
        "vertex_lower": ("cad.solidcraft.vertex", "build", {"position": "lower"}),
        "vertex_upper": ("cad.solidcraft.vertex", "build", {"position": "upper"}),
        "motor_mount_lower": ("cad.solidcraft.motor_mount_lower", "build", {}),
        "motor_mount_upper": ("cad.solidcraft.motor_mount_upper", "build", {}),
        "carriage": ("cad.solidcraft.carriage", "build", {}),
        "barbell": ("cad.solidcraft.barbell", "build", {}),
        "belt_cover": ("cad.solidcraft.belt_cover", "build", {}),
        "tension_tool": ("cad.solidcraft.tension_tool", "build", {}),
        "plate_eho24": ("cad.solidcraft.plate", "build", {"eho": 24.0, "pt": 3.0}),
        "lower_plate": ("cad.solidcraft.lower_plate", "build_lower_plate", {}),
        "lower_plate_insert": ("cad.solidcraft.lower_plate", "build_lower_plate_insert", {}),
        "skirt": ("cad.solidcraft.skirt", "build", {}),
        "kinematic_bed_mount": ("cad.solidcraft.kinematic_bed_mount", "build", {}),
        "rod_end": ("cad.solidcraft.rod_end", "build", {}),
        "bed_corner_cover": ("cad.solidcraft.bed_corner_cover", "build", {}),
        "bed_corner_cover_left": ("cad.solidcraft.bed_corner_cover", "build", {"with_purge_station": True}),
        "purge_bucket": ("cad.solidcraft.purge_bucket", "build", {}),
        "foot_sleeve": ("cad.solidcraft.foot_sleeve", "build", {}),
        "backpack_bottom": ("cad.solidcraft.backpack", "build_bottom", {}),
        "backpack_mid": ("cad.solidcraft.backpack", "build_mid", {}),
        "backpack_top": ("cad.solidcraft.backpack", "build_top", {}),
        "backpack_cover_bottom": ("cad.solidcraft.backpack", "build_cover_bottom", {}),
        "backpack_cover_mid": ("cad.solidcraft.backpack", "build_cover_mid", {}),
        "backpack_cover_top": ("cad.solidcraft.backpack", "build_cover_top", {}),
        "din_mount_lrs200": ("cad.solidcraft.din_mounts", "build_lrs200", {}),
        "din_mount_pmt200": ("cad.solidcraft.din_mounts", "build_pmt200", {}),
        "din_mount_octopus": ("cad.solidcraft.din_mounts", "build_octopus", {}),
        "din_mount_rpi4": ("cad.solidcraft.din_mounts", "build_rpi4", {}),
        "din_mount_ws7040": ("cad.solidcraft.din_mounts", "build_ws7040", {}),
        "din_mount_cpap_driver": ("cad.solidcraft.din_mounts", "build_cpap_driver", {}),
        "bottom_cover_sector": ("cad.solidcraft.bottom_cover", "build_sector", {}),
        "bottom_cover_backpack": ("cad.solidcraft.bottom_cover", "build_backpack_sector", {}),
        "bottom_cable_duct": ("cad.solidcraft.bottom_cover", "build_cable_duct", {}),
    }
    import importlib

    for name, (mod_name, fn_name, kwargs) in needed.items():
        sp = STEP_DIR / f"{name}.step"
        if not sp.exists():
            mod = importlib.import_module(mod_name)
            steps = getattr(mod, fn_name)(**kwargs)
            run_solidcraft(steps, export_step=sp)


def _circles_convex_hull_poly(circles: list[tuple[float, float, float]], n_arc: int = 16) -> list[list[float]]:
    """Return closed 2D polygon approximating the convex hull of CCW-ordered circles (cx, cy, r)."""
    n = len(circles)
    edge_angles: list[float] = []
    for i in range(n):
        xi, yi, ri = circles[i]
        xj, yj, rj = circles[(i + 1) % n]
        dx, dy = xj - xi, yj - yi
        dist = math.hypot(dx, dy)
        phi = math.atan2(dy, dx)
        a = phi - math.pi / 2.0 + math.asin((ri - rj) / dist)
        edge_angles.append(a)

    pts: list[list[float]] = []
    for i in range(n):
        xi, yi, ri = circles[i]
        a_in = edge_angles[(i - 1) % n]
        a_out = edge_angles[i]
        da = (a_out - a_in) % (2.0 * math.pi)
        for k in range(n_arc + 1):
            ang = a_in + da * (k / n_arc)
            pts.append([round(xi + ri * math.cos(ang), 6), round(yi + ri * math.sin(ang), 6)])
    return pts


def _draw_profile_2020_with_offset(b: SolidCraftBuilder, cy: float) -> None:
    """Draw 2020 T-slot profile centered at (0, cy) using closed perimeter."""
    # Single outer loop tracing 20x20 square with 4 T-slots (depth 6, outer neck 6, inner T 12 wide)
    # Top (+Y) slot points: [-3,10],[-3,8],[-6,8],[-6,7],[-3,4],[3,4],[6,7],[6,8],[3,8],[3,10]
    side_pts = [[-3.0, 10.0], [-3.0, 8.0], [-6.0, 8.0], [-6.0, 7.0], [-3.0, 4.0], [3.0, 4.0], [6.0, 7.0], [6.0, 8.0], [3.0, 8.0], [3.0, 10.0]]
    pts: list[list[float]] = []
    # Trace clockwise or CCW around 4 sides (a = 0, -90, -180, -270)
    for deg in (0.0, -90.0, -180.0, -270.0):
        rad = math.radians(deg)
        c, s = math.cos(rad), math.sin(rad)
        # Corner before side (e.g. (-10, 10) at deg=0)
        cx0, cy0 = -10.0 * c - 10.0 * s, -10.0 * s + 10.0 * c
        pts.append([round(cx0, 6), round(cy + cy0, 6)])
        for px, py in side_pts:
            rx = px * c - py * s
            ry = px * s + py * c
            pts.append([round(rx, 6), round(cy + ry, 6)])
    b.sketch_polygon(pts, closed=True)


def _nema17_oct_pts(inset: float = 0.0) -> list[list[float]]:
    w_long = 21.0
    w_short = (32.0 - inset) / 2.0
    return [
        [w_short, w_long],
        [-w_short, w_long],
        [-w_long, w_short],
        [-w_long, -w_short],
        [-w_short, -w_long],
        [w_short, -w_long],
        [w_long, -w_short],
        [w_long, w_short],
    ]


def _rig_delta_kinematics(
    b: SolidCraftBuilder,
    h: float,
    rail_len: float,
    r_car: float,
    eho: float,
    z_eff_balls: float,
    z_car: float,
    nozzle_z: float,
) -> None:
    """Create components, rigid groups, grounding, and closed-loop Delta joints."""
    static_occurrences: list[str] = [
        "backpack_bottom:1",
        "backpack_mid:1",
        "backpack_top:1",
        "backpack_cover_bottom:1",
        "backpack_cover_mid:1",
        "backpack_cover_top:1",
        "lrs_200_24:1",
        "pmt_36v200:1",
        "ssr:1",
        "octopus_pro:1",
        "rpi4:1",
        "cpap_driver:1",
        "ws7040:1",
        "bottom_cover_backpack:1",
        "bottom_cable_duct:1",
    ]
    for idx in range(2):
        static_occurrences.append(f"bottom_cover_sector_{idx}:1")
    for mount_key in ("lrs200", "pmt200", "octopus", "rpi4", "ws7040", "cpap_driver"):
        static_occurrences.append(f"din_mount_{mount_key}:1")
    for clip_i in range(14):
        static_occurrences.append(f"din_clip_{clip_i}:1")
    for idx in range(3):
        static_occurrences.extend([
            f"vertex_lower_{idx}:1",
            f"foot_sleeve_{idx}:1",
            f"vertex_upper_{idx}:1",
            f"motor_mount_lower_{idx}:1",
            f"motor_mount_upper_{idx}:1",
            f"tension_tool_{idx}:1",
            f"kinematic_bed_mount_{idx}:1",
        ])
        if idx == 1:
            static_occurrences.extend(["bed_corner_cover_left:1", "purge_bucket:1"])
        else:
            static_occurrences.append(f"bed_corner_cover_{idx}:1")

    for occ in static_occurrences:
        b.cmd("occurrence.ground", occurrence=occ, grounded=True)

    # Effector component: unground multi-body hotend STEP so it moves rigidly with the effector
    b.cmd("component.create", name="Effector", parent="root", activate=False)
    b.cmd(
        "component.move_bodies",
        bodies=["nozzle_extender", "nozzle_extender_sock", "v6_nozzle"],
        component="Effector",
    )
    b.cmd("occurrence.ground", occurrence="effector_hotend:1", grounded=False)
    b.cmd(
        "joint.rigid_group",
        occurrences=[
            "Effector:1",
            "effector_skirt:1",
            "effector_lower_plate:1",
            "effector_lower_plate_insert:1",
            "effector_plate:1",
            "effector_hotend:1",
            "effector_barbell_0:1",
            "effector_barbell_1:1",
            "effector_barbell_2:1",
        ],
    )

    z_rail_min = (h - 10.0 - rail_len) + 20.0
    # Optical endstop sensor beam sits at Z = h - 8.0; carriage flag top edge is z_car + 23.5
    z_endstop = (h - 8.0) - 23.5
    slide_limits = [[round(z_rail_min - z_car, 3), round(z_endstop - z_car, 3)]]

    # Virtual Z-floor guide prevents nozzle from moving below bed height (z_bed_top)
    b.cmd("component.create", name="Z_Floor_Guide", parent="root", activate=False)
    b.cmd(
        "joint.create",
        type="slider",
        name="Bed_Z_Floor",
        flip=True,
        limits=[[round(-nozzle_z, 3), round((z_endstop - z_car) + 50.0, 3)]],
        a={"occurrence": "root", "point": [0.0, 0.0, z_eff_balls], "z": [0.0, 0.0, 1.0]},
        b={"occurrence": "Z_Floor_Guide", "point": [0.0, 0.0, z_eff_balls], "z": [0.0, 0.0, 1.0]},
        quiet=True,
    )
    b.cmd(
        "joint.create",
        type="planar",
        name="Effector_XY_Plane",
        flip=True,
        a={"occurrence": "Z_Floor_Guide", "point": [0.0, 0.0, z_eff_balls], "z": [0.0, 0.0, 1.0]},
        b={"occurrence": "Effector", "point": [0.0, 0.0, z_eff_balls], "z": [0.0, 0.0, 1.0]},
        quiet=True,
    )

    for idx, a_deg in enumerate((0.0, 120.0, 240.0)):
        t_tower = Mat4.rotate_z(a_deg)
        car_name = f"Carriage_{idx}"
        b.cmd("component.create", name=car_name, parent="root", activate=False)
        b.cmd("component.move_bodies", bodies=[f"mgn_block_t{idx}"], component=car_name)
        b.cmd(
            "joint.rigid_group",
            occurrences=[
                f"{car_name}:1",
                f"carriage_{idx}:1",
                f"belt_cover_{idx}:1",
                f"barbell_{idx}:1",
            ],
        )
        car_origin = (t_tower @ Mat4.translate(0.0, r_car, z_car)).point()
        b.cmd(
            "joint.create",
            type="slider",
            name=f"Tower_{idx}_Slide",
            flip=True,
            limits=slide_limits,
            a={"occurrence": "root", "point": car_origin, "z": [0.0, 0.0, 1.0]},
            b={"occurrence": car_name, "point": car_origin, "z": [0.0, 0.0, 1.0]},
            quiet=True,
        )

        for rod_idx, sign in enumerate((-1.0, 1.0)):
            arm_name = f"Arm_{idx}_{rod_idx}"
            b.cmd("component.create", name=arm_name, parent="root", activate=False)
            b.cmd("component.move_bodies", bodies=[f"rod_t{idx}_{rod_idx}"], component=arm_name)
            b.cmd(
                "joint.rigid_group",
                occurrences=[
                    f"{arm_name}:1",
                    f"rod_end_top_t{idx}_{rod_idx}:1",
                    f"rod_end_bot_t{idx}_{rod_idx}:1",
                ],
            )
            p_top = (t_tower @ Mat4.translate(25.0 * sign, r_car, z_car)).point()
            p_bot = (t_tower @ Mat4.translate(25.0 * sign, eho, z_eff_balls)).point()
            b.cmd(
                "joint.create",
                type="ball",
                name=f"Arm_Top_{idx}_{rod_idx}",
                flip=True,
                a={"occurrence": car_name, "point": p_top, "z": [0.0, 0.0, 1.0]},
                b={"occurrence": arm_name, "point": p_top, "z": [0.0, 0.0, 1.0]},
                quiet=True,
            )
            b.cmd(
                "joint.create",
                type="ball",
                name=f"Arm_Bot_{idx}_{rod_idx}",
                flip=True,
                a={"occurrence": arm_name, "point": p_bot, "z": [0.0, 0.0, 1.0]},
                b={"occurrence": "Effector", "point": p_bot, "z": [0.0, 0.0, 1.0]},
                quiet=True,
            )


def build(
    h: float = 600.0,
    d: float | None = None,
    bd: float = 270.0,
    sl: float = 270.0,
    arm_length: float = 290.0,
    eho: float = 24.0,
    belt_width: int = 9,
    nozzle_z: float = 0.0,
    kinematics: bool = True,
) -> list[dict[str, Any]]:
    _ensure_part_steps()

    if d is None:
        d = 332.0 + (sl - 250.0) * 2.0 / math.sqrt(3.0)

    b = SolidCraftBuilder()
    b.add_param("h", h, "mm", "Frame height")
    b.add_param("d", d, "mm", "Inner extrusion circle diameter")
    b.add_param("bd", bd, "mm", "Build plate diameter")
    b.add_param("sl", sl, "mm", "Horizontal 2040 length")
    b.add_param("arm_length", arm_length, "mm", "Diagonal arm center-to-center length")
    b.add_param("eho", eho, "mm", "Effector horizontal joint offset")
    b.add_param("belt_width", belt_width, "mm", "GT2 belt width")
    b.add_param("nozzle_z", nozzle_z, "mm", "Nozzle height above build plate")

    nteeth = 16
    k = d / 4.0 + 10.0 * (2.0 + math.sqrt(3.0))

    # Build reusable extrusion / rail / motor master bodies first?
    # Better: build each extrusion/rail/motor directly or copy via solid.move(copy=True)!
    # Note: solid.move(copy=True) with body_names is super clean and fast.
    # Let's build master vertical 2040, horizontal 2040, rail_mockup, motor_mockup, then copy & move for each of 3 towers!

    # Master 2040 profile (two 2020 profiles at y=-10, +10)
    def make_2040(length: float, name: str, center_z: bool = False) -> None:
        sk = b.create_sketch("XY", name=f"sk_{name}")
        _draw_profile_2020_with_offset(b, -10.0)
        _draw_profile_2020_with_offset(b, 10.0)
        b.finish_sketch()
        b.extrude(sk, distance=length, operation="new", direction="symmetric" if center_z else "positive", body_name=name, touching="one_body")

    make_2040(h, "col_2040_0", center_z=False)
    make_2040(sl, "horiz_2040_0", center_z=True)

    # Master MGN12 rail with 25 mm pitch M3 counterbored mounting holes
    rail_len = h - 100.0
    b.box(12.0, 8.0, rail_len, center=[0.0, -4.0, -rail_len / 2.0 - 10.0], operation="new", body_name="rail_0")
    for i in range(int(rail_len // 25.0)):
        z_hole = -10.0 - 12.5 - 25.0 * i
        b.cylinder(diameter=3.5, height=9.0, base=[0.0, 0.5, z_hole], axis=[0.0, -1.0, 0.0], operation="cut", targets=["rail_0"])
        b.cylinder(diameter=6.0, height=5.0, base=[0.0, -3.5, z_hole], axis=[0.0, -1.0, 0.0], operation="cut", targets=["rail_0"])

    # Detailed MGN12C block centered at z=0 (positioned at carriage z_car)
    b.box(27.0, 10.0, 34.7, center=[0.0, -8.0, 0.0], operation="new", body_name="mgn_block_0")
    b.box(12.4, 5.2, 36.0, center=[0.0, -5.5, 0.0], operation="cut", targets=["mgn_block_0"])
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            b.cylinder(
                diameter=3.0,
                height=4.1,
                base=[sx * 10.0, -13.1, sz * 7.5],
                axis=[0.0, 1.0, 0.0],
                operation="cut",
                targets=["mgn_block_0"],
            )

    # Master GT2 6 mm belt loop (from motion/belt_path.scad)
    l_belt = (h + 34.0) - 125.0
    bt, th, pld = 1.38, 0.75, 0.254
    belt_pitch_circles = [
        (20.0, -25.0, nteeth / math.pi),
        (10.0 + (nteeth - 20.0) / math.pi, l_belt, nteeth / math.pi),
        (10.0, 0.0, 20.0 / math.pi),
    ]
    belt_outer = _circles_convex_hull_poly([(cx, cy, r + (bt - pld - th)) for cx, cy, r in belt_pitch_circles])
    belt_inner = _circles_convex_hull_poly([(cx, cy, r - (pld + th)) for cx, cy, r in belt_pitch_circles])
    sk_belt = b.create_sketch("XY", name="sk_belt_0")
    b.sketch_polygon(belt_outer, closed=True)
    b.sketch_polygon(belt_inner, closed=True)
    b.finish_sketch()
    b.extrude(sk_belt, distance=float(belt_width), operation="new", body_name="belt_0")

    # Master carbon fiber rod (pure 270 mm hollow tube; rod_end.step with ao=10 added at each end)
    tube_len = arm_length - 20.0
    sk_rod = b.create_sketch("XY", offset=-tube_len / 2.0, name="sk_rod_0")
    b.sketch_circle([0.0, 0.0], diameter=6.0)
    b.sketch_circle([0.0, 0.0], diameter=4.0)
    b.finish_sketch()
    b.extrude(sk_rod, distance=tube_len, operation="new", body_name="rod_0")

    # Master 3x20 mm steel dowel pin (in kinematic_bed_mount frame, center Z=7.5)
    b.cylinder(diameter=3.0, height=20.0, base=[0.0, -10.0, 7.5], axis="Y", operation="new", body_name="dowel_pin_0")

    # Master 8x3 mm neodymium retention magnet (in kinematic_bed_mount frame, z in [2.5, 5.5])
    b.cylinder(diameter=8.0, height=3.0, base=[0.0, 1.1, 2.5], axis="Z", operation="new", body_name="magnet_0")

    # Master 6x3 mm purge bucket magnet
    b.cylinder(diameter=6.0, height=3.0, base=[0.0, 0.0, 0.0], axis="Z", operation="new", body_name="purge_magnet_0_master")

    # Master Voron Ø30x20 mm rubber amplifier foot (bottom face at z=0, top face at z=20)
    b.cone(
        diameter=30.0,
        top_diameter=28.0,
        height=20.0,
        base=[0.0, 0.0, 0.0],
        axis="Z",
        operation="new",
        body_name="foot_rubber_0",
    )
    b.cylinder(diameter=10.5, height=8.0, base=[0.0, 0.0, 12.5], axis="Z", operation="cut", targets=["foot_rubber_0"])

    # Master M3 DIN 1587 acorn/dome nut (origin at bed underside, dome extending -Z)
    from cad.solidcraft.common import hexagon_points

    sk_nut = b.create_sketch("XY", offset=-2.4, name="sk_acorn_hex")
    b.sketch_polygon(hexagon_points(w=5.5), closed=True)
    b.finish_sketch()
    b.extrude(sk_nut, distance=2.4, operation="new", body_name="acorn_nut_0")
    b.cylinder(diameter=5.5, height=1.85, base=[0.0, 0.0, -4.25], axis="Z", operation="join", targets=["acorn_nut_0"])
    b.sphere(diameter=5.5, center=[0.0, 0.0, -4.25], operation="join", targets=["acorn_nut_0"])

    # Master 695ZZ bearing (5x13x4 mm)
    sk_br = b.create_sketch("XY", name="sk_bearing_695zz")
    b.sketch_circle([0.0, 0.0], diameter=13.0)
    b.sketch_circle([0.0, 0.0], diameter=5.0)
    b.finish_sketch()
    b.extrude(sk_br, distance=4.0, operation="new", body_name="bearing_695zz_0")

    # Master standard flanged 16T GT2 pulley (for belt_width, 5 mm bore)
    tooth_w = float(belt_width) + 0.5
    b.cylinder(diameter=13.0, height=1.0, base=[0.0, 0.0, 0.0], axis="Z", operation="new", body_name="pulley_16t_0")
    b.cylinder(diameter=9.68, height=tooth_w, base=[0.0, 0.0, 1.0], axis="Z", operation="join", targets=["pulley_16t_0"])
    b.cylinder(diameter=13.0, height=6.5, base=[0.0, 0.0, 1.0 + tooth_w], axis="Z", operation="join", targets=["pulley_16t_0"])
    b.cylinder(diameter=5.0, height=9.5 + tooth_w, base=[0.0, 0.0, -1.0], axis="Z", operation="cut", targets=["pulley_16t_0"])

    # Master 20T GT2 toothed idler (for belt_width, 5 mm bore)
    b.cylinder(diameter=16.0, height=1.0, base=[0.0, 0.0, 0.0], axis="Z", operation="new", body_name="idler_20t_0")
    b.cylinder(diameter=12.73, height=tooth_w, base=[0.0, 0.0, 1.0], axis="Z", operation="join", targets=["idler_20t_0"])
    b.cylinder(diameter=16.0, height=1.0, base=[0.0, 0.0, 1.0 + tooth_w], axis="Z", operation="join", targets=["idler_20t_0"])
    b.cylinder(diameter=5.0, height=4.0 + tooth_w, base=[0.0, 0.0, -1.0], axis="Z", operation="cut", targets=["idler_20t_0"])

    # Master motor mockup at [0, 0, 0] with 24 mm shaft
    b.cylinder(diameter=5.0, height=25.0, base=[0.0, 0.0, -24.0], axis="Z", operation="new", body_name="motor_0")
    b.cylinder(diameter=22.0, height=1.0, base=[0.0, 0.0, -1.0], axis="Z", operation="join", targets=["motor_0"])
    sk_m1 = b.create_sketch("XY", offset=0.0, name="sk_m_front")
    b.sketch_polygon(_nema17_oct_pts(0.0), closed=True)
    b.finish_sketch()
    b.extrude(sk_m1, distance=10.0, operation="join", targets=["motor_0"])
    sk_m2 = b.create_sketch("XY", offset=10.0, name="sk_m_mid")
    b.sketch_polygon(_nema17_oct_pts(3.0), closed=True)
    b.finish_sketch()
    b.extrude(sk_m2, distance=12.0, operation="join", targets=["motor_0"])
    sk_m3 = b.create_sketch("XY", offset=22.0, name="sk_m_back")
    b.sketch_polygon(_nema17_oct_pts(0.0), closed=True)
    b.finish_sketch()
    b.extrude(sk_m3, distance=12.0, operation="join", targets=["motor_0"])

    # Build plate (bed) resting on 3 Maxwell kinematic mounts (acorn dome tangent on 3 mm dowel pins)
    z_bed_bottom = 47.5 + math.sqrt(4.25**2 - 2.75**2) + 4.25
    z_bed_top = z_bed_bottom + 8.0
    t_bed = Mat4.translate(0.0, 0.0, z_bed_bottom - 66.0)
    b.cmd("file.insert_step", path=str(BED_STEP), name="bed", matrix=t_bed.flat16(), link=False)

    r_car = d / 2.0 - 22.5
    r_delta = r_car - eho
    dz = math.sqrt(arm_length**2 - r_delta**2)
    skirt_bottom_offset = 13.0 + 3.0 + 8.0 * math.cos(math.radians(30.0)) + 1.0 + 5.0 * math.sin(math.radians(30.0))
    nozzle_below_skirt = 28.90 - skirt_bottom_offset
    z_eff_balls = z_bed_top + nozzle_z + nozzle_below_skirt + skirt_bottom_offset + 3.55
    z_car = z_eff_balls + dz
    tilt_deg = math.degrees(math.atan2(r_delta, dz))

    # Place copies & STEP parts around 3 towers (0, 120, 240 deg)
    # We'll place copies of master templates first, then remove the unplaced masters at origin!
    for idx, a_deg in enumerate((0.0, 120.0, 240.0)):
        t_tower = Mat4.rotate_z(a_deg)

        # 1. Lower vertex
        t_vl = t_tower @ Mat4.translate(0.0, d / 2.0 + 20.0, 0.0) @ Mat4.rotate((45.0, 0.0, 0.0))
        b.cmd("file.insert_step", path=str(STEP_DIR / "vertex_lower.step"), name=f"vertex_lower_{idx}", matrix=t_vl.flat16(), link=False)

        # 1b. Direct-mount Voron Ø30x20 mm rubber foot + M5 crush-limiter sleeve at outer M5 bore (y = d/2 + 30)
        b.cmd(
            "file.insert_step",
            path=str(STEP_DIR / "foot_sleeve.step"),
            name=f"foot_sleeve_{idx}",
            matrix=(t_tower @ Mat4.translate(0.0, d / 2.0 + 30.0, -5.0)).flat16(),
            link=False,
        )
        b.move_matrix(
            ["foot_rubber_0"],
            t_tower @ Mat4.translate(0.0, d / 2.0 + 30.0, -25.0),
            copy=True,
            body_names=[f"foot_rubber_t{idx}"],
        )

        # 2. Upper vertex
        t_vu = t_tower @ Mat4.translate(0.0, d / 2.0 + 20.0, h - 40.0) @ Mat4.rotate((0.0, 180.0, 0.0)) @ Mat4.rotate((45.0, 0.0, 0.0))
        b.cmd("file.insert_step", path=str(STEP_DIR / "vertex_upper.step"), name=f"vertex_upper_{idx}", matrix=t_vu.flat16(), link=False)

        # 3. Carriage
        t_car = (
            t_tower
            @ Mat4.translate(10.0, d / 2.0, z_car)
            @ Mat4.rotate_z(90.0)
            @ Mat4.rotate((-90.0, 0.0, 0.0))
            @ Mat4.rotate_z(180.0)
        )
        b.cmd("file.insert_step", path=str(STEP_DIR / "carriage.step"), name=f"carriage_{idx}", matrix=t_car.flat16(), link=False)

        # 3b. Belt cover
        t_bc = (
            t_tower
            @ Mat4.translate(10.0, d / 2.0, z_car)
            @ Mat4.rotate_z(90.0)
            @ Mat4.translate(0.0, -13.5 - float(belt_width - 6), 7.0)
            @ Mat4.rotate((90.0, 0.0, 0.0))
        )
        b.cmd("file.insert_step", path=str(STEP_DIR / "belt_cover.step"), name=f"belt_cover_{idx}", matrix=t_bc.flat16(), link=False)

        # 4. Barbell
        t_bb = t_tower @ Mat4.translate(0.0, d / 2.0 - 22.5, z_car) @ Mat4.rotate((-90.0, 0.0, 180.0))
        b.cmd("file.insert_step", path=str(STEP_DIR / "barbell.step"), name=f"barbell_{idx}", matrix=t_bb.flat16(), link=False)

        # 5. Lower motor mount
        t_mml = t_tower @ Mat4.translate(10.0, d / 2.0 + 20.0, 100.0) @ Mat4.rotate_z(-90.0)
        b.cmd("file.insert_step", path=str(STEP_DIR / "motor_mount_lower.step"), name=f"motor_mount_lower_{idx}", matrix=t_mml.flat16(), link=False)

        # 6. Upper motor mount (note motor_mount_upper.step is already rotated [90,0,0], matching m45.scad!)
        t_mmu = t_tower @ Mat4.translate(10.0, d / 2.0, h + 13.0)
        b.cmd("file.insert_step", path=str(STEP_DIR / "motor_mount_upper.step"), name=f"motor_mount_upper_{idx}", matrix=t_mmu.flat16(), link=False)

        # 7. Vertical 2040 column
        t_col = t_tower @ Mat4.translate(0.0, d / 2.0 + 20.0, 0.0)
        b.move_matrix(["col_2040_0"], t_col, copy=True, body_names=[f"col_2040_t{idx}"])

        # 8. Rail + MGN12C block
        t_rail = t_tower @ Mat4.translate(0.0, d / 2.0, h)
        b.move_matrix(["rail_0"], t_rail, copy=True, body_names=[f"rail_t{idx}"])
        t_mgn = t_tower @ Mat4.translate(0.0, d / 2.0, z_car)
        b.move_matrix(["mgn_block_0"], t_mgn, copy=True, body_names=[f"mgn_block_t{idx}"])

        # 8b. Belt path
        t_belt = (
            t_tower
            @ Mat4.translate(10.0, d / 2.0, 125.0)
            @ Mat4.rotate_z(90.0)
            @ Mat4.translate(0.0, -5.0, 0.0)
            @ Mat4.rotate((90.0, 0.0, 0.0))
        )
        b.move_matrix(["belt_0"], t_belt, copy=True, body_names=[f"belt_t{idx}"])

        # 8c. Tensioning tool on outer-right 2040 column corner
        t_tt = (
            t_tower
            @ Mat4.translate(10.0, d / 2.0 + 40.0, 165.0)
            @ Mat4.rotate_z(180.0)
            @ Mat4.rotate_z(-225.0)
            @ Mat4.rotate((-90.0, 0.0, 0.0))
        )
        b.cmd("file.insert_step", path=str(STEP_DIR / "tension_tool.step"), name=f"tension_tool_{idx}", matrix=t_tt.flat16(), link=False)

        # 8d. Pair of carbon fiber rods + printed rod ends connecting carriage to effector
        for rod_idx, sign in enumerate((-1.0, 1.0)):
            t_rod = (
                t_tower
                @ Mat4.translate(25.0 * sign, (r_car + eho) / 2.0, (z_car + z_eff_balls) / 2.0)
                @ Mat4.rotate((-tilt_deg, 0.0, 0.0))
            )
            b.move_matrix(["rod_0"], t_rod, copy=True, body_names=[f"rod_t{idx}_{rod_idx}"])
            t_re_top = (
                t_rod
                @ Mat4.translate(0.0, 0.0, arm_length / 2.0)
                @ Mat4.rotate_z(90.0 * sign)
                @ Mat4.rotate_x(-90.0)
            )
            b.cmd("file.insert_step", path=str(STEP_DIR / "rod_end.step"), name=f"rod_end_top_t{idx}_{rod_idx}", matrix=t_re_top.flat16(), link=False)
            t_re_bot = (
                t_rod
                @ Mat4.translate(0.0, 0.0, -arm_length / 2.0)
                @ Mat4.rotate_z(-90.0 * sign)
                @ Mat4.rotate_x(90.0)
            )
            b.cmd("file.insert_step", path=str(STEP_DIR / "rod_end.step"), name=f"rod_end_bot_t{idx}_{rod_idx}", matrix=t_re_bot.flat16(), link=False)

        # 9. Lower & upper motors (+4 mm standoff for 24 mm shaft)
        t_ml = t_tower @ Mat4.translate(10.0, d / 2.0 + 20.0, 100.0) @ Mat4.translate(25.0, 0.0, 0.0) @ Mat4.rotate((0.0, 90.0, 0.0))
        b.move_matrix(["motor_0"], t_ml, copy=True, body_names=[f"motor_lower_t{idx}"])

        t_mu = (
            t_tower
            @ Mat4.translate(10.0, d / 2.0, h + 13.0)
            @ Mat4.translate(0.0, 10.0 + (nteeth - 20.0) / math.pi, 0.0)
            @ Mat4.translate(-3.2, 0.0, 21.0)
            @ Mat4.rotate((0.0, -90.0, 0.0))
        )
        b.move_matrix(["motor_0"], t_mu, copy=True, body_names=[f"motor_upper_t{idx}"])

        # 10. Two horizontal 2040 beams (bottom & top)
        for z_idx, z_beam in enumerate((20.0, h - 20.0)):
            t_hz = t_tower @ Mat4.translate(0.0, -k, z_beam) @ Mat4.rotate((90.0, 0.0, 90.0))
            b.move_matrix(["horiz_2040_0"], t_hz, copy=True, body_names=[f"horiz_2040_t{idx}_{z_idx}"])

        # 11. Kinematic bed mount, 2x dowel pins, 8x3 magnet, bed corner cover, keeper tab, and bed underside M3 acorn nut
        t_kbm = t_tower @ Mat4.translate(0.0, -k, 40.0)
        b.cmd("file.insert_step", path=str(STEP_DIR / "kinematic_bed_mount.step"), name=f"kinematic_bed_mount_{idx}", matrix=t_kbm.flat16(), link=False)
        for p_idx, sx in enumerate((-1.0, 1.0)):
            b.move_matrix(["dowel_pin_0"], t_kbm @ Mat4.translate(sx * 2.75, 0.0, 0.0), copy=True, body_names=[f"dowel_pin_t{idx}_{p_idx}"])
        b.move_matrix(["magnet_0"], t_kbm, copy=True, body_names=[f"magnet_t{idx}"])
        b.move_matrix(["acorn_nut_0"], t_tower @ Mat4.translate(0.0, -125.0, z_bed_bottom), copy=True, body_names=[f"acorn_nut_t{idx}"])

        t_bcc = t_tower @ Mat4.translate(0.0, 0.0, 40.0)
        if idx == 1:
            from cad.solidcraft.bed_corner_cover import left_purge_geometry

            b.cmd(
                "file.insert_step",
                path=str(STEP_DIR / "bed_corner_cover_left.step"),
                name="bed_corner_cover_left",
                matrix=t_bcc.flat16(),
                link=False,
            )
            b.cmd(
                "file.insert_step",
                path=str(STEP_DIR / "purge_bucket.step"),
                name="purge_bucket",
                matrix=(t_tower @ Mat4.translate(0.0, 0.0, 44.0)).flat16(),
                link=False,
            )
            purge_geom = left_purge_geometry(sl=sl)
            sk_brush = b.create_sketch("XY", offset=purge_geom["brush_pocket_z"], name="sk_nozzle_brush")
            b.sketch_polygon(purge_geom["brush_pad_poly"], closed=True)
            b.finish_sketch()
            b.extrude(sk_brush, distance=purge_geom["brush_pad_h"], operation="new", body_name="nozzle_brush")
            b.move_matrix(["nozzle_brush"], t_bcc, copy=False)

            pm_idx = 0
            for mx, my in purge_geom["magnet_centers"]:
                b.move_matrix(
                    ["purge_magnet_0_master"],
                    t_tower @ Mat4.translate(mx, my, 41.0),
                    copy=True,
                    body_names=[f"purge_magnet_{pm_idx}"],
                )
                pm_idx += 1
                b.move_matrix(
                    ["purge_magnet_0_master"],
                    t_tower @ Mat4.translate(mx, my, 44.0),
                    copy=True,
                    body_names=[f"purge_magnet_{pm_idx}"],
                )
                pm_idx += 1
        else:
            b.cmd(
                "file.insert_step",
                path=str(STEP_DIR / "bed_corner_cover.step"),
                name=f"bed_corner_cover_{idx}",
                matrix=t_bcc.flat16(),
                link=False,
            )

        # 11b. 3-piece interlocking bottom cover (Z=-4..0) + backpack-side under-beam cable duct
        if idx == 2:
            b.cmd(
                "file.insert_step",
                path=str(STEP_DIR / "bottom_cover_backpack.step"),
                name="bottom_cover_backpack",
                matrix=(t_tower @ Mat4.translate(0.0, 0.0, -4.0)).flat16(),
                link=False,
            )
            b.cmd(
                "file.insert_step",
                path=str(STEP_DIR / "bottom_cable_duct.step"),
                name="bottom_cable_duct",
                matrix=(t_tower @ Mat4.translate(0.0, 0.0, -18.0)).flat16(),
                link=False,
            )
        else:
            b.cmd(
                "file.insert_step",
                path=str(STEP_DIR / "bottom_cover_sector.step"),
                name=f"bottom_cover_sector_{idx}",
                matrix=(t_tower @ Mat4.translate(0.0, 0.0, -4.0)).flat16(),
                link=False,
            )

        # 12. 695ZZ double-shear bearings, standard flanged 16T pulleys, and 20T toothed idlers
        b.move_matrix(["bearing_695zz_0"], t_mml @ Mat4.rotate((-90.0, 0.0, 0.0)), copy=True, body_names=[f"bearing_695zz_lower_t{idx}"])
        b.move_matrix(
            ["pulley_16t_0"],
            t_mml @ Mat4.translate(0.0, 4.0, 0.0) @ Mat4.rotate((-90.0, 0.0, 0.0)),
            copy=True,
            body_names=[f"pulley_16t_lower_t{idx}"],
        )
        b.move_matrix(
            ["idler_20t_0"],
            t_mml @ Mat4.translate(10.0, 4.0, 25.0) @ Mat4.rotate((-90.0, 0.0, 0.0)),
            copy=True,
            body_names=[f"idler_20t_t{idx}"],
        )
        y_umot = d / 2.0 + 10.0 + (nteeth - 20.0) / math.pi
        z_umot = h + 13.0 + 21.0
        b.move_matrix(
            ["bearing_695zz_0"],
            t_tower @ Mat4.translate(10.0 + 19.3, y_umot, z_umot) @ Mat4.rotate((0.0, 90.0, 0.0)),
            copy=True,
            body_names=[f"bearing_695zz_upper_t{idx}"],
        )
        b.move_matrix(
            ["pulley_16t_0"],
            t_tower @ Mat4.translate(10.0 + 6.0 + tooth_w, y_umot, z_umot) @ Mat4.rotate((0.0, -90.0, 0.0)),
            copy=True,
            body_names=[f"pulley_16t_upper_t{idx}"],
        )

    # Effector subassembly centered at XY=0, z_eff_origin = z_eff_balls - 3.55
    z_eff_origin = z_eff_balls - 3.55
    t_eff = Mat4.translate(0.0, 0.0, z_eff_origin) @ Mat4.rotate_z(180.0)
    b.cmd("file.insert_step", path=str(STEP_DIR / "skirt.step"), name="effector_skirt", matrix=t_eff.flat16(), link=False)
    b.cmd("file.insert_step", path=str(STEP_DIR / "lower_plate.step"), name="effector_lower_plate", matrix=t_eff.flat16(), link=False)
    b.cmd(
        "file.insert_step",
        path=str(STEP_DIR / "lower_plate_insert.step"),
        name="effector_lower_plate_insert",
        matrix=(t_eff @ Mat4.translate(0.0, 0.0, -3.0)).flat16(),
        link=False,
    )
    b.cmd(
        "file.insert_step",
        path=str(STEP_DIR / "plate_eho24.step"),
        name="effector_plate",
        matrix=(t_eff @ Mat4.translate(0.0, 0.0, 7.1)).flat16(),
        link=False,
    )
    # Mellow All Metal NF-Crazy-Volcano hotend seated on top of effector_plate (z_eff=10.1)
    t_hotend = t_eff @ Mat4.translate(-9.5, -13.25, 10.1 - 16.0)
    b.cmd("file.insert_step", path=str(HOTEND_STEP), name="effector_hotend", matrix=t_hotend.flat16(), link=False)

    # 9 mm Volcano nozzle extender + Ø13.80 mm orange silicone sock + V6 nozzle
    b.cylinder(
        diameter=10.0,
        height=9.0,
        base=[0.0, 0.0, z_eff_origin - 23.90],
        axis="Z",
        operation="new",
        body_name="nozzle_extender",
    )
    b.cylinder(
        diameter=6.0,
        height=15.5,
        base=[0.0, 0.0, z_eff_origin - 14.90],
        axis="Z",
        operation="join",
        targets=["nozzle_extender"],
    )

    sk_sock = b.create_sketch(
        plane={"origin": [0.0, 0.0, z_eff_origin - 23.90], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_extender_sock",
    )
    b.sketch_polygon([[5.0, 0.0], [5.4, 0.0], [6.4, 2.0], [6.4, 6.5], [6.9, 7.2], [6.9, 9.0], [5.0, 9.0]], closed=True)
    b.finish_sketch()
    b.cmd("solid.revolve", sketch=sk_sock, axis="Z", angle=360.0, operation="new", body_name="nozzle_extender_sock")

    sk_v6 = b.create_sketch("XY", offset=z_eff_origin - 26.90, name="sk_v6_nozzle")
    b.sketch_polygon(hexagon_points(w=7.0), closed=True)
    b.finish_sketch()
    b.extrude(sk_v6, distance=3.0, operation="new", body_name="v6_nozzle")
    b.cone(
        diameter=1.0,
        top_diameter=5.0,
        height=2.0,
        base=[0.0, 0.0, z_eff_origin - 28.90],
        axis="Z",
        operation="join",
        targets=["v6_nozzle"],
    )

    for idx, a_deg in enumerate((0.0, 120.0, 240.0)):
        t_ebb = t_eff @ Mat4.rotate_z(a_deg) @ Mat4.translate(0.0, -eho, 7.1 / 2.0)
        b.cmd("file.insert_step", path=str(STEP_DIR / "barbell.step"), name=f"effector_barbell_{idx}", matrix=t_ebb.flat16(), link=False)

    # Modular 3-section Flat-Twin side-mount backpack on Left side face (idx=2, 240 deg)
    # Monolithic 50 mm spacers on bottom & top shells + 2 internal vertical TS35x7.5 DIN rails (x = +/-65 mm)
    from cad.solidcraft import backpack as bp

    t_left = Mat4.rotate_z(240.0)
    v_horiz_outer = k + 10.0  # 136.094 mm when sl=270
    v_bp_back_outer = v_horiz_outer + bp.STANDOFF_DEPTH  # 186.094 mm
    rot_side = Mat4.rotate_x(90.0)
    t_bp_base = t_left @ Mat4.translate(0.0, -v_bp_back_outer, 0.0) @ rot_side

    # Master 580 mm TS35x7.5 slotted steel DIN rail built from External Cad Parts/din rail.step
    # Two 370 mm copies offset +225 mm (9 * 25 mm slot pitch -> 595 mm), joined & trimmed 7.5 mm/end -> [0, 580]
    t_din_a = (
        Mat4.translate(136.5940757, -10.0001845 - 7.5, -506.55)
        @ Mat4.rotate_z(90.0)
        @ Mat4.rotate_y(180.0)
    )
    t_din_b = Mat4.translate(0.0, 225.0, 0.0) @ t_din_a
    b.cmd("file.insert_step", path=str(DIN_RAIL_STEP), name="din_rail_seg_a", matrix=t_din_a.flat16(), link=False)
    b.cmd("file.insert_step", path=str(DIN_RAIL_STEP), name="din_rail_seg_b", matrix=t_din_b.flat16(), link=False)
    b.combine(target="DIN3 Rail", tools=["DIN3 Rail (2)"], operation="join")
    b.box(40.0, bp.DIN_RAIL_L, 12.0, corner=[-20.0, 0.0, -2.0], operation="intersect", targets=["DIN3 Rail"])

    for i, dx in enumerate(bp.DIN_XS):
        b.move_matrix(
            ["DIN3 Rail"],
            t_bp_base @ Mat4.translate(dx, 10.0, bp.BACK_T),
            copy=True,
            body_names=[f"din_rail_{i}"],
        )

    shell_matrices = {
        "bottom": t_left @ Mat4.translate(0.0, -v_horiz_outer, 0.0) @ Mat4.rotate_z(180.0),
        "mid": t_left @ Mat4.translate(0.0, -v_bp_back_outer, bp.Z_BASE_MID) @ rot_side,
        "top": t_left @ Mat4.translate(0.0, -v_horiz_outer, 600.0) @ Mat4.rotate_x(180.0),
    }
    for sec_name, z_base in (
        ("bottom", bp.Z_BASE_BOTTOM),
        ("mid", bp.Z_BASE_MID),
        ("top", bp.Z_BASE_TOP),
    ):
        b.cmd(
            "file.insert_step",
            path=str(STEP_DIR / f"backpack_{sec_name}.step"),
            name=f"backpack_{sec_name}",
            matrix=shell_matrices[sec_name].flat16(),
            link=False,
        )
        t_cov = t_left @ Mat4.translate(0.0, -(v_bp_back_outer + bp.SHELL_DEPTH), z_base) @ rot_side
        b.cmd(
            "file.insert_step",
            path=str(STEP_DIR / f"backpack_cover_{sec_name}.step"),
            name=f"backpack_cover_{sec_name}",
            matrix=t_cov.flat16(),
            link=False,
        )

    # Electronics, DIN clips, and printable DIN mounts in Left-face (x_left, z_asm, z_s) -> world via t_bp_base
    from cad.solidcraft import din_mounts as dm

    # 1. AdamsTech / JR-101-1F combo fused+switched AC inlet in right outer wall (x_left = +113)
    b.box(
        3.0,
        50.8,
        30.2,
        center=[bp.HALF_W + 1.5, bp.AC_Z_ASM, bp.AC_Z_S],
        operation="new",
        body_name="ac_inlet_adamstech",
    )
    b.box(
        22.5,
        47.0,
        26.2,
        center=[bp.HALF_W - 11.25, bp.AC_Z_ASM, bp.AC_Z_S],
        operation="join",
        targets=["ac_inlet_adamstech"],
    )
    # 2. 2x Voron Keystone jacks (USB + RJ45 Ethernet) in left outer wall (x_left = -113)
    for ks_name, z_s in (("keystone_usb", bp.KEYSTONE_Z_S[0]), ("keystone_ethernet", bp.KEYSTONE_Z_S[1])):
        b.box(
            22.0,
            21.0,
            14.7,
            center=[-bp.HALF_W + 10.5, bp.KEYSTONE_Z_ASM, z_s],
            operation="new",
            body_name=ks_name,
        )
    b.move_matrix(
        ["ac_inlet_adamstech", "keystone_usb", "keystone_ethernet"],
        t_bp_base,
        copy=False,
    )

    # 3. 14x din_clip_heat_insert.step + 6x printable din_mount_*.step
    clip_idx = 0
    for mount_key in ("lrs200", "pmt200", "octopus", "rpi4", "ws7040", "cpap_driver"):
        spec = dm.MOUNT_SPECS[mount_key]
        t_mount = t_bp_base @ Mat4.translate(spec["cx"], spec["cz"], dm.DIN_CLIP_Z_FLAT)
        b.cmd(
            "file.insert_step",
            path=str(STEP_DIR / f"din_mount_{mount_key}.step"),
            name=f"din_mount_{mount_key}",
            matrix=t_mount.flat16(),
            link=False,
        )
        for cx_rail, cz_clip in dm.clip_coords_for(mount_key):
            t_clip = (
                t_bp_base
                @ Mat4.translate(cx_rail - 30.21, cz_clip, dm.DIN_CLIP_Z_FLAT)
                @ Mat4.rotate_x(180.0)
            )
            b.cmd(
                "file.insert_step",
                path=str(DIN_CLIP_STEP),
                name=f"din_clip_{clip_idx}",
                matrix=t_clip.flat16(),
                link=False,
            )
            clip_idx += 1

    # 4. MeanWell LRS-200-24 (strip Voron brackets/stabilizer so it sits low-profile on din_mount_lrs200)
    lrs_z0 = dm.DIN_CLIP_Z_FLAT + dm.MOUNT_SPECS["lrs200"]["plate_t"]
    t_lrs = (
        t_bp_base
        @ Mat4.translate(252.0 + bp.LRS_CX, -134.5 + dm.MOUNT_SPECS["lrs200"]["cz"], lrs_z0 - 528.65)
        @ Mat4.rotate_z(90.0)
        @ Mat4.rotate_y(180.0)
    )
    b.cmd("file.insert_step", path=str(LRS_STEP), name="lrs_200_24", matrix=t_lrs.flat16(), link=False)
    b.cmd(
        "solid.remove",
        bodies=[
            "PSU_Stabilizer",
            "LRS PSU Bracket",
            "LRS PSU Bracket (2)",
            "M4x6 BHCS (lrs_200_24:1/Electronics:1 (3)/Meanwell LRS-200-24:1/LRS PSU Bracket:2/M4x6 BHCS:1 (2))",
            "M4x6 BHCS (lrs_200_24:1/Electronics:1 (3)/Meanwell LRS-200-24:1/LRS PSU Bracket:2/M4x6 BHCS:2 (2))",
            "M4x6 BHCS (lrs_200_24:1/Electronics:1 (3)/Meanwell LRS-200-24:1/LRS PSU Bracket:1/M4x6 BHCS:1)",
            "M4x6 BHCS (lrs_200_24:1/Electronics:1 (3)/Meanwell LRS-200-24:1/LRS PSU Bracket:1/M4x6 BHCS:2)",
            "M5x10 BHCS",
            "M4x6 BHCS",
        ],
    )

    # 5. Delta PMT-36V200W2BR on din_mount_pmt200
    pmt_z0 = dm.DIN_CLIP_Z_FLAT + dm.MOUNT_SPECS["pmt200"]["plate_t"]
    t_pmt = (
        t_bp_base
        @ Mat4.translate(bp.PMT_CX, dm.MOUNT_SPECS["pmt200"]["cz"], pmt_z0)
        @ Mat4.rotate_z(90.0)
    )
    b.cmd("file.insert_step", path=str(PMT_STEP), name="pmt_36v200", matrix=t_pmt.flat16(), link=False)

    # 6. Omron SSR with native metal DIN mount directly on right DIN rail (x = +65)
    t_ssr = (
        t_bp_base
        @ Mat4.translate(252.01 + bp.SSR_CX, -287.32 + 0.5 * (bp.SSR_Z_MIN + bp.SSR_Z_MAX), (bp.BACK_T + bp.DIN_RAIL_D) - 514.05)
        @ Mat4.rotate_z(90.0)
        @ Mat4.rotate_y(180.0)
    )
    b.cmd("file.insert_step", path=str(SSR_STEP), name="ssr", matrix=t_ssr.flat16(), link=False)

    # 7. BTT Octopus Pro on din_mount_octopus (strip 2 corrupted SMD LED bodies that fail mass_properties)
    oct_z0 = dm.DIN_CLIP_Z_FLAT + dm.MOUNT_SPECS["octopus"]["plate_t"] + 6.0
    t_oct = t_bp_base @ Mat4.translate(bp.OCTOPUS_CX - 80.0, dm.MOUNT_SPECS["octopus"]["cz"] - 70.04, oct_z0 + 0.73)
    b.cmd("file.insert_step", path=str(OCTOPUS_STEP), name="octopus_pro", matrix=t_oct.flat16(), link=False)
    b.cmd(
        "solid.remove",
        bodies=[
            "User_Library-ESP8266-12E_Surface_Mount_Chip_LED_3.2x1.6mm (6)",
            "User_Library-ESP8266-12E_Surface_Mount_Chip_LED_3.2x1.6mm (9)",
        ],
    )

    # 8. Raspberry Pi 4 Model B on din_mount_rpi4
    rpi_z0 = dm.DIN_CLIP_Z_FLAT + dm.MOUNT_SPECS["rpi4"]["plate_t"] + 5.0
    t_rpi = (
        t_bp_base
        @ Mat4.translate(bp.RPI_CX, dm.MOUNT_SPECS["rpi4"]["cz"], rpi_z0 + 0.8)
        @ Mat4.rotate_x(90.0)
    )
    b.cmd("file.insert_step", path=str(RPI4_STEP), name="rpi4", matrix=t_rpi.flat16(), link=False)

    # 9. CPAP driver enclosure on din_mount_cpap_driver
    drv_z0 = dm.DIN_CLIP_Z_FLAT + dm.MOUNT_SPECS["cpap_driver"]["plate_t"]
    t_drv = (
        t_bp_base
        @ Mat4.translate(bp.DRIVER_CX, dm.MOUNT_SPECS["cpap_driver"]["cz"], drv_z0 + 14.55)
        @ Mat4.rotate_x(180.0)
    )
    b.cmd("file.insert_step", path=str(CPAP_DRIVER_STEP), name="cpap_driver", matrix=t_drv.flat16(), link=False)

    # 10. 10WS7040 CPAP Blower on din_mount_ws7040 (outlet straight +Z into backpack_top Ø23 port)
    t_ws = (
        t_bp_base
        @ Mat4.translate(bp.WS7040_CX, dm.MOUNT_SPECS["ws7040"]["cz"], bp.WS7040_OUTLET_Z_S)
        @ Mat4.rotate_x(90.0)
        @ Mat4.rotate_y(90.0)
    )
    b.cmd("file.insert_step", path=str(WS7040_STEP), name="ws7040", matrix=t_ws.flat16(), link=False)

    # Remove the master template bodies at the origin and stock VolcanoNozzle
    b.cmd(
        "solid.remove",
        bodies=[
            "col_2040_0",
            "horiz_2040_0",
            "rail_0",
            "mgn_block_0",
            "motor_0",
            "belt_0",
            "rod_0",
            "dowel_pin_0",
            "magnet_0",
            "purge_magnet_0_master",
            "foot_rubber_0",
            "acorn_nut_0",
            "bearing_695zz_0",
            "pulley_16t_0",
            "idler_20t_0",
            "DIN3 Rail",
            "VolcanoNozzle",
        ],
    )

    def _numbered(base: str, count: int) -> list[str]:
        return [base] + [f"{base} ({i})" for i in range(2, count + 1)]

    # Assign color/PBR appearances across all 123 assembly bodies
    b.assign_appearance(
        [f"col_2040_t{i}" for i in range(3)]
        + [f"horiz_2040_t{i}_{j}" for i in range(3) for j in range(2)],
        "extrusion_silver",
    )
    b.assign_appearance(
        _numbered("vertex_lower", 3)
        + _numbered("vertex_upper", 3)
        + _numbered("motor_mount_lower", 3)
        + _numbered("motor_mount_upper", 3)
        + _numbered("bed_corner_cover", 2)
        + _numbered("foot_sleeve", 3)
        + _numbered("bottom_cover_sector", 2)
        + [
            "bed_corner_cover_left",
            "purge_bucket",
            "plate",
            "lower_plate",
            "backpack_bottom",
            "backpack_mid",
            "backpack_top",
            "backpack_cover_bottom",
            "backpack_cover_mid",
            "backpack_cover_top",
            "bottom_cover_backpack",
            "bottom_cable_duct",
            "ac_inlet_adamstech",
            "din_mount_lrs200",
            "din_mount_pmt200",
            "din_mount_octopus",
            "din_mount_rpi4",
            "din_mount_ws7040",
            "din_mount_cpap_driver",
            "CPAP driver top",
            "CPAP driver bottom",
            "10WS7040 v7",
        ],
        "printed_black",
    )
    b.assign_appearance(
        _numbered("carriage", 3)
        + ["skirt"]
        + _numbered("kinematic_bed_mount", 3)
        + _numbered("tension_tool", 3)
        + ["keystone_usb"],
        "printed_green",
    )
    b.assign_appearance(
        _numbered("belt_cover", 3)
        + _numbered("rod_end", 12)
        + _numbered("spring_din_clip_heat_insert v3", 14)
        + ["lower_plate_insert", "keystone_ethernet"],
        "printed_purple",
    )
    b.assign_appearance([f"rail_t{i}" for i in range(3)], "steel_rail")
    b.assign_appearance([f"mgn_block_t{i}" for i in range(3)] + ["Main Relay Body"], "gunmetal")
    b.assign_appearance(["nozzle_brush"], "gunmetal")
    b.assign_appearance([f"belt_t{i}" for i in range(3)] + [f"foot_rubber_t{i}" for i in range(3)], "rubber_black")
    b.assign_appearance([f"rod_t{i}_{j}" for i in range(3) for j in range(2)], "carbon_fiber")
    b.assign_appearance(
        [f"motor_lower_t{i}" for i in range(3)] + [f"motor_upper_t{i}" for i in range(3)],
        "motor_black",
    )
    b.assign_appearance(
        [f"dowel_pin_t{i}_{j}" for i in range(3) for j in range(2)]
        + [f"magnet_t{i}" for i in range(3)]
        + [f"purge_magnet_{i}" for i in range(4)]
        + [f"acorn_nut_t{i}" for i in range(3)]
        + [f"bearing_695zz_lower_t{i}" for i in range(3)]
        + [f"bearing_695zz_upper_t{i}" for i in range(3)]
        + _numbered("barbell", 6)
        + [f"din_rail_{i}" for i in range(2)]
        + [
            "3x10",
            "3x10 (effector_hotend:1/MellowNFCrazyVolcano:1/M3x10_buttonHead:2)",
            "3x5",
            "M1.6x17_1",
            "M1.6x17_2",
            "T1",
            "T2",
            "T3",
            "T4",
            "nozzle_extender",
            "SSR Mount Bracket",
        ],
        "steel_bright",
    )
    b.assign_appearance(
        [f"pulley_16t_lower_t{i}" for i in range(3)]
        + [f"pulley_16t_upper_t{i}" for i in range(3)]
        + [f"idler_20t_t{i}" for i in range(3)]
        + ["vBlock", "radiator", "heatbreakFins", "centreTube", "hiFlow", "Meanwell LRS-200-24", "P150W_CHASSIS"],
        "aluminum_brushed",
    )
    b.assign_appearance(["Bed"], "bed_aluminum")
    b.assign_appearance(["v6_nozzle"], "brass")
    b.assign_appearance(["heater", "thermistor"], "copper")
    b.assign_appearance(["sock", "hiFlowInsulator"], "silicone_black")
    b.assign_appearance(["nozzle_extender_sock"], "silicone_orange")

    if kinematics:
        _rig_delta_kinematics(
            b=b,
            h=h,
            rail_len=rail_len,
            r_car=r_car,
            eho=eho,
            z_eff_balls=z_eff_balls,
            z_car=z_car,
            nozzle_z=nozzle_z,
        )

    return b.steps
