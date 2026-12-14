"""SolidCraft model for motion/motor_mount_upper.scad."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder


def build(
    print_orientation: bool = True,
    nteeth: int = 16,
    motor_offset: float = -3.2,
    belt_width: int = 9,
    styled: bool = True,
) -> list[dict[str, Any]]:
    b = SolidCraftBuilder()
    b.add_param("nteeth", nteeth, "", "Pulley tooth count")
    b.add_param("motor_offset", motor_offset, "mm", "Motor flange offset")
    b.add_param("belt_width", belt_width, "mm", "Belt width")

    extra_bw = float(belt_width - 6)
    x_pulley_wall = 7.5 - extra_bw
    z_shift = -(10.0 + (nteeth - 20.0) / math.pi)

    # 1. Bottom + main block intersected with XY clip polygon
    b.box(20.0 + 2.0 + 22.0 + 2.0, 8.0 - 0.2, 42.0, corner=[-20.0, -8.0, -21.0], operation="new", body_name="motor_mount_upper")

    b.box(2.0 + 22.0 + 2.0 - motor_offset, 42.0 + 8.0, 42.0, corner=[motor_offset, -8.0, -21.0], operation="new", body_name="__main_blk")
    b.box(6.0, 10.0, 22.2, corner=[18.0, 21.0 + 2.0, -11.1], operation="cut", targets=["__main_blk"])
    b.combine("motor_mount_upper", ["__main_blk"], operation="join")

    clip_poly = [
        [-36.0, -8.0],
        [26.0, -8.0],
        [26.0, 21.0],
        [x_pulley_wall, 36.0],
        [x_pulley_wall, 42.0],
        [motor_offset, 42.0],
        [motor_offset, 0.0],
        [-36.0, 0.0],
    ]
    sk_clip = b.create_sketch("XY", offset=-50.0, name="sk_upper_clip")
    b.sketch_polygon(clip_poly, closed=True)
    b.finish_sketch()
    b.extrude(sk_clip, distance=100.0, operation="intersect", targets=["motor_mount_upper"])

    # 2. Bearing holder: flat-topped 45-deg chamfered rectangular bridge (replaces cracked round d=18 arch)
    sk_bh = b.create_sketch(
        plane={"origin": [18.3, 0.0, 0.0], "x_dir": [0.0, 1.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_bearing_bridge",
    )
    b.sketch_polygon(
        [
            [12.0, -12.0],
            [28.0, -12.0],
            [32.0, -8.0],
            [32.0, 8.0],
            [28.0, 12.0],
            [12.0, 12.0],
        ],
        closed=True,
    )
    b.finish_sketch()
    b.extrude(sk_bh, distance=7.7, operation="join", targets=["motor_mount_upper"])

    # 3. Second top column mount point:
    # translate([-10, -0.2, -21]) rotate([90,0,0]) linear_extrude(height=7.8)
    # hull { translate([-10,0]) square([20,1]); translate([0, (nteeth-20)/PI]) circle(d=14); }
    # Exact hull in XZ plane: rect x in [-20, 0], z in [-21, -20] and circle d=14 (r=7) centered at [-10, -21 + (nteeth-20)/PI]
    cz = -21.0 + (nteeth - 20.0) / math.pi  # -22.27324
    # Tangent from P=(0, -21) to circle at (-10, cz), r=7:
    # Wait: P is at (-0, -21), circle center C is at (-10, cz) -> dx=10, dz=-21-cz=+1.27324
    dx = 10.0
    dz = -21.0 - cz
    dist = math.hypot(dx, dz)
    ang = math.atan2(dz, dx)
    alpha = math.acos(7.0 / dist)
    # Right tangent point (bottom-right of circle):
    rx_t = -10.0 + 7.0 * math.cos(ang - alpha)
    rz_t = cz + 7.0 * math.sin(ang - alpha)
    # Left tangent point symmetric across x=-10:
    lx_t = -20.0 - (rx_t - 0.0)  # wait: symmetric across x=-10 -> -10 - (rx_t - (-10)) = -20 - rx_t
    lz_t = rz_t

    sk_tab = b.create_sketch(
        plane={"origin": [0.0, -0.2, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_top_tab",
    )
    b.cmd(
        "sketch.line",
        points=[
            [lx_t, lz_t],
            [-20.0, -21.0],
            [-20.0, -20.0],
            [0.0, -20.0],
            [0.0, -21.0],
            [rx_t, rz_t],
        ],
        closed=False,
        infer=False,
    )
    b.cmd("sketch.arc.center_point", center=[-10.0, cz], start=[rx_t, rz_t], end=[lx_t, lz_t], clockwise=True)
    b.finish_sketch()
    # Normal of (x=[1,0,0], y=[0,0,1]) is (0, -1, 0), so positive extrude goes -Y from -0.2 to -8.0 (height 7.8)
    b.extrude(sk_tab, distance=7.8, operation="join", targets=["motor_mount_upper"])

    # --- Subtractions ---
    # 4. Belt hole
    b.box(14.0 + extra_bw, 31.0, 22.2, corner=[0.0, -10.0, -11.1], operation="cut", targets=["motor_mount_upper"])

    # 5. Pulley access hole: hull(y=[0,100]) cylinder(d=22.2, h=19.3-x_pulley_wall) at [x_pulley_wall, 21+y, 0]
    sk_pa = b.create_sketch(
        plane={"origin": [x_pulley_wall, 0.0, 0.0], "x_dir": [0.0, 1.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_pulley_access",
    )
    b.cmd("sketch.slot.center_to_center", p0=[21.0, 0.0], p1=[121.0, 0.0], width=22.2)
    b.finish_sketch()
    b.extrude(sk_pa, distance=19.3 - x_pulley_wall, operation="cut", targets=["motor_mount_upper"])

    # 6. Bearing hole: translate([19.3-1, 21, 0]) rotate([0, 90, 0]) { tdcyl(d=13, h=5, f=1.5); translate([0,0,-5]) cylinder(d=9, h=15); }
    t_br = Mat4.translate(18.3, 21.0, 0.0) @ Mat4.rotate((0.0, 90.0, 0.0))
    b.cut_tdcyl(t_br, d=13.0, h=5.0, a=0.0, f=1.5, target="motor_mount_upper")
    b.cylinder(diameter=9.0, height=15.0, base=[18.3 - 5.0, 21.0, 0.0], axis="X", operation="cut", targets=["motor_mount_upper"])

    # 7. Chamfers
    s2 = math.sqrt(2.0)
    for x in (-20.0, 26.0):
        for z in (-21.0, 21.0):
            if x > 0 or z > 0:
                t_ch = Mat4.translate(x, 0.0, z) @ Mat4.rotate((0.0, 45.0, 0.0))
                b.extrude_t(
                    t_ch,
                    lambda bld: bld.sketch_rect_center(0.0, 0.0, s2 * 4.0, s2 * 100.0),
                    distance=s2 * 4.0,
                    center=True,
                    operation="cut",
                    targets=["motor_mount_upper"],
                )
    for z in (-21.0, 21.0):
        t_ch2 = Mat4.translate(0.0, 42.0, z) @ Mat4.rotate((45.0, 0.0, 0.0))
        b.extrude_t(
            t_ch2,
            lambda bld: bld.sketch_rect_center(0.0, 0.0, s2 * 100.0, s2 * 4.0),
            distance=s2 * 4.0,
            center=True,
            operation="cut",
            targets=["motor_mount_upper"],
        )

    # 8. Side recessed panel: hull { translate([24, -8, -10]) cube([2,20,20]); translate([26, -10, -12]) cube([2,24,24]); }
    # Loft from x=24 (20x20 at y=2, z=0) to x=26 (24x24 at y=2, z=0), plus box [26..28, -10..14, -12..12]
    sk_p1 = b.create_sketch(
        plane={"origin": [24.0, 2.0, 0.0], "x_dir": [0.0, 1.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_panel_1",
    )
    b.sketch_rect_center(0.0, 0.0, 20.0, 20.0)
    b.finish_sketch()
    sk_p2 = b.create_sketch(
        plane={"origin": [26.0, 2.0, 0.0], "x_dir": [0.0, 1.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_panel_2",
    )
    b.sketch_rect_center(0.0, 0.0, 24.0, 24.0)
    b.finish_sketch()
    b.cmd("solid.loft", sections=[{"sketch": sk_p1}, {"sketch": sk_p2}], operation="cut", targets=["motor_mount_upper"])
    b.box(2.0, 24.0, 24.0, corner=[26.0, -10.0, -12.0], operation="cut", targets=["motor_mount_upper"])

    # 9. Motor cooling grooves: for z in [-13, -3, 6, 14]
    for z in (-13.0, -3.0, 6.0, 14.0):
        x_off = -100.0 - (-2.0 if abs(z) < 10.0 else 4.0)
        t_gr = Mat4.translate(0.0, 0.0, z) @ Mat4.rotate((45.0, 0.0, 0.0)) @ Mat4.translate(x_off, -2.0, -2.0)
        b.extrude_t(
            t_gr,
            lambda bld: bld.sketch_rect_two_point(0.0, 0.0, 100.0, 4.0),
            distance=4.0,
            operation="cut",
            targets=["motor_mount_upper"],
        )

    # 10. Motor shaft & pulley hole: extend outward for negative motor_offset (-4 mm standoff)
    extra = max(0.0, 0.8 - motor_offset)
    t_ms = Mat4.translate(motor_offset - 1.0, 21.0, 0.0) @ Mat4.rotate((0.0, 90.0, 0.0))
    b.cut_tdcyl(t_ms, d=22.0, h=15.0 + extra, a=0.0, f=1.25, target="motor_mount_upper")
    b.box(2.0 + extra, 21.0, 22.0, corner=[motor_offset - 1.0, 0.0, -11.0], operation="cut", targets=["motor_mount_upper"])

    # 11. NEMA17 screw holes: translate([motor_offset, 21, 0])
    for i in (-1.0, 1.0):
        for j in (-1.0, 1.0):
            t_sc = Mat4.translate(motor_offset, 21.0 + 15.5 * i, 15.5 * j) @ Mat4.rotate((0.0, 90.0, 0.0))
            b.cut_tdcyl(t_sc, d=3.2, h=100.0, a=0.0, f=1.0, center=True, target="motor_mount_upper")
            b.cut_tdcyl(t_sc @ Mat4.translate(0.0, 0.0, 4.0), d=5.8, h=100.0, a=0.0, f=1.0, target="motor_mount_upper")

    # 12. Column end mount screw holes: translate([-10, 0, (nteeth-20)/PI])
    for z in (0.0, -20.0):
        pz = (nteeth - 20.0) / math.pi + z
        b.cylinder(diameter=10.5, height=50.0, base=[-10.0, -6.2, pz], axis="Y", operation="cut", targets=["motor_mount_upper"])
        b.cylinder(diameter=5.3, height=100.0, base=[-10.0, -50.0, pz], axis="Y", operation="cut", targets=["motor_mount_upper"])

    if styled:
        # 13a. Bearing bridge outer 45° chamfers (x=26 side & y=32 brow)
        t_bb_y = Mat4.translate(26.0, 32.0, 0.0) @ Mat4.rotate((0.0, 45.0, 0.0))
        b.extrude_t(
            t_bb_y,
            lambda bld: bld.sketch_rect_center(0.0, 0.0, s2 * 2.5, s2 * 30.0),
            distance=s2 * 2.5,
            center=True,
            operation="cut",
            targets=["motor_mount_upper"],
        )
        for sz in (-1.0, 1.0):
            t_bb_z = Mat4.translate(26.0, 22.0, sz * 12.0) @ Mat4.rotate((0.0, 45.0, 0.0))
            b.extrude_t(
                t_bb_z,
                lambda bld: bld.sketch_rect_center(0.0, 0.0, s2 * 2.5, 24.0),
                distance=s2 * 2.5,
                center=True,
                operation="cut",
                targets=["motor_mount_upper"],
            )
        # 13b. Vertical corner chamfers at top motor flange corners (y=42)
        for x_edge in (motor_offset, x_pulley_wall):
            t_vc = Mat4.translate(x_edge, 42.0, 0.0) @ Mat4.rotate_z(45.0)
            b.extrude_t(
                t_vc,
                lambda bld: bld.sketch_rect_center(0.0, 0.0, s2 * 2.5, s2 * 2.5),
                distance=50.0,
                center=True,
                operation="cut",
                targets=["motor_mount_upper"],
            )
        # 13c. Matching 45° V-grooves on flat top of bearing bridge (y=32)
        for z_gr in (-4.0, 0.0, 4.0):
            t_bgr = Mat4.translate(22.15, 32.0, z_gr) @ Mat4.rotate((0.0, 90.0, 0.0)) @ Mat4.rotate_z(45.0)
            b.extrude_t(
                t_bgr,
                lambda bld: bld.sketch_rect_center(0.0, 0.0, 2.0, 2.0),
                distance=10.0,
                center=True,
                operation="cut",
                targets=["motor_mount_upper"],
            )
        # 13d. Entry bevels on NEMA17 outer counterbores (x=26, y=5.5 only; y=36.5 is clipped) and column mount counterbores (y=-8)
        for j in (-1.0, 1.0):
            b.cone(
                diameter=5.8,
                top_diameter=7.2,
                height=0.7,
                base=[25.4, 21.0 - 15.5, 15.5 * j],
                axis="X",
                operation="cut",
                targets=["motor_mount_upper"],
            )
        for z in (0.0, -20.0):
            pz = (nteeth - 20.0) / math.pi + z
            b.cone(
                diameter=10.5,
                top_diameter=12.1,
                height=0.8,
                base=[-10.0, -7.3, pz],
                axis=[0.0, -1.0, 0.0],
                operation="cut",
                targets=["motor_mount_upper"],
            )

    # Apply final Z shift and optional print orientation
    t_final = Mat4.translate(0.0, 0.0, z_shift)
    if print_orientation:
        t_final = Mat4.rotate((90.0, 0.0, 0.0)) @ t_final
    b.move_t(["motor_mount_upper"], t_final)

    b.assign_appearance(["motor_mount_upper"], "printed_black")
    return b.steps
