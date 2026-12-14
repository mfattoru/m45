"""SolidCraft model for motion/motor_mount_lower.scad."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder


def build(
    belt_width: int = 9,
    nteeth: int = 16,
    upper_h: float = 31.0,
    lower_h: float = 16.0,
    idler_x: float = 10.0,
    idler_y: float = 25.0,
    motor_standoff: float = 4.0,
    styled: bool = True,
) -> list[dict[str, Any]]:
    b = SolidCraftBuilder()
    b.add_param("belt_width", belt_width, "mm", "Belt width")
    b.add_param("nteeth", nteeth, "", "Pulley tooth count")
    b.add_param("upper_h", upper_h, "mm", "Upper extension height")
    b.add_param("lower_h", lower_h, "mm", "Lower extension height")
    b.add_param("motor_standoff", motor_standoff, "mm", "Extra standoff for 24 mm motor shaft")

    y_motor = 21.0 + motor_standoff
    y_mp_inner = 17.0 if belt_width == 9 else 15.0
    mp_thick = y_motor - y_mp_inner

    bearing_od = 13.0
    belt_clearance = 3.5
    idler_start = 3.0
    idler_width = 13.0 if belt_width == 9 else 10.0

    total_h = 42.0 + upper_h + lower_h
    z_mid = upper_h / 2.0 - lower_h / 2.0

    # 1. Column plate
    b.box(40.0, 6.0, total_h, center=[0.0, 3.0, z_mid], operation="new", body_name="motor_mount_lower")

    # Cut belt/pulley/idler hull from y=belt_clearance upward (+Y)
    # Sketch on XZ-like plane at y=belt_clearance, slot from (0,0) d=18 to (idler_x, idler_y) d=14?
    # Note hull() of cylinder(d=18) and cylinder(d=14) at (idler_x, idler_y) has unequal diameters -> tangent polygon + two circles!
    # Even cleaner: loft or draw exact tangent lines + arcs in sketch!
    # Or in 2D: compute tangent lines between circle C1=(0,0,r1=9) and C2=(idler_x,idler_y,r2=7):
    r1, r2 = 9.0, 7.0
    dx, dz = idler_x, idler_y
    d_c = math.hypot(dx, dz)
    base_ang = math.atan2(dz, dx)
    # External tangents: cos(alpha) = (r1 - r2) / d_c
    alpha = math.acos((r1 - r2) / d_c)
    t1_a = [r1 * math.cos(base_ang + alpha), r1 * math.sin(base_ang + alpha)]
    t2_a = [dx + r2 * math.cos(base_ang + alpha), dz + r2 * math.sin(base_ang + alpha)]
    t1_b = [r1 * math.cos(base_ang - alpha), r1 * math.sin(base_ang - alpha)]
    t2_b = [dx + r2 * math.cos(base_ang - alpha), dz + r2 * math.sin(base_ang - alpha)]

    sk_ch = b.create_sketch(
        plane={"origin": [0.0, belt_clearance, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_col_hull",
    )
    b.cmd("sketch.line", points=[t1_b, t2_b], closed=False, infer=False)
    b.cmd("sketch.arc.center_point", center=[dx, dz], start=t2_b, end=t2_a)
    b.cmd("sketch.line", points=[t2_a, t1_a], closed=False, infer=False)
    b.cmd("sketch.arc.center_point", center=[0.0, 0.0], start=t1_a, end=t1_b)
    b.finish_sketch()
    # Normal = (0, -1, 0), so direction="negative" goes along +Y (y >= belt_clearance)
    b.extrude(sk_ch, distance=50.0, direction="negative", operation="cut", targets=["motor_mount_lower"])

    # Bearing hole (695ZZ 5x13x4 flush against 2040 column face Y=0)
    t_bh = Mat4.translate(0.0, 0.0, 0.0) @ Mat4.rotate((-90.0, 0.0, 0.0))
    b.cut_tdcyl(t_bh, d=bearing_od, h=50.0, a=180.0, f=1.5, center=True, target="motor_mount_lower")

    # Idler hole: translate([idler_x, idler_start-0.7, idler_y]) rotate([-90,0,0]) tdcyl(d=16, h=150, f=1.25, a=180)
    t_ih = Mat4.translate(idler_x, idler_start - 0.7, idler_y) @ Mat4.rotate((-90.0, 0.0, 0.0))
    b.cut_tdcyl(t_ih, d=16.0, h=150.0, a=180.0, f=1.25, center=False, target="motor_mount_lower")

    # Region needing belt clearance, aesthetic edge, useless material
    b.box(100.0, 100.0, 100.0, corner=[0.0, belt_clearance, -9.0], operation="cut", targets=["motor_mount_lower"])
    b.cylinder(radius=6.0, height=100.0, base=[idler_x + 3.0, 7.0, -9.0], axis="Z", operation="cut", targets=["motor_mount_lower"])
    b.box(100.0, 100.0, 100.0, corner=[idler_x + 3.0, -25.0, -9.0], operation="cut", targets=["motor_mount_lower"])

    # 2. Motor plate + idler shaft holder (minus idler cutout)
    c_off = 21.0 - 5.5 / 2.0  # 18.25
    oct_pts = [
        [c_off, 21.0],
        [-c_off, 21.0],
        [-21.0, c_off],
        [-21.0, -c_off],
        [-c_off, -21.0],
        [c_off, -21.0],
        [21.0, -c_off],
        [21.0, c_off],
    ]
    sk_mp = b.create_sketch(
        plane={"origin": [0.0, y_motor, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, -1.0]},
        name="sk_motor_plate",
    )
    b.sketch_polygon(oct_pts, closed=True)
    b.finish_sketch()
    # Normal = (0, 1, 0), direction="negative" goes -Y (y in [y_mp_inner, y_motor])
    b.extrude(sk_mp, distance=mp_thick, direction="negative", operation="new", body_name="__mp")

    # Idler shaft holder: translate([idler_x, y_motor, idler_y]) hull(z=[0,-10]) rotate([90,0,0]) cylinder(d=16, h=mp_thick)
    sk_ish = b.create_sketch(
        plane={"origin": [0.0, y_motor, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_idler_holder",
    )
    b.cmd("sketch.slot.center_to_center", p0=[idler_x, idler_y], p1=[idler_x, idler_y - 10.0], width=16.0)
    b.finish_sketch()
    # Normal = (0, -1, 0), positive extrudes along -Y (y in [y_mp_inner, y_motor])
    b.extrude(sk_ish, distance=mp_thick, operation="join", targets=["__mp"])

    # Cutout for idler: hull { [0,0,0], [20,0,-7] } + [idler_x, idler_start+idler_width+0.5, idler_y] cylinder(d=20, h=20) along -Y
    y_idler_cut = idler_start + idler_width + 0.5
    sk_ic = b.create_sketch(
        plane={"origin": [0.0, y_idler_cut, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_idler_cut",
    )
    b.cmd(
        "sketch.slot.center_to_center",
        p0=[idler_x, idler_y],
        p1=[idler_x + 20.0, idler_y - 7.0],
        width=20.0,
    )
    b.finish_sketch()
    b.extrude(sk_ic, distance=20.0, operation="cut", targets=["__mp"])

    b.combine("motor_mount_lower", ["__mp"], operation="join")

    # 3. Idler pulley inner race spacer
    if idler_start + idler_width + 0.5 > y_mp_inner:
        b.cone(
            diameter=9.0,
            top_diameter=8.0,
            height=0.5,
            base=[idler_x, idler_start + idler_width + 0.5, idler_y],
            axis=[0.0, -1.0, 0.0],
            operation="join",
            targets=["motor_mount_lower"],
        )
    else:
        l_sp = y_mp_inner - (idler_start + idler_width + 0.5)
        b.cone(
            diameter=8.0 + 2.0 * l_sp,
            top_diameter=8.0,
            height=l_sp,
            base=[idler_x, y_mp_inner, idler_y],
            axis=[0.0, -1.0, 0.0],
            operation="join",
            targets=["motor_mount_lower"],
        )

    # 4. Inside extrusion channel
    b.box(5.95, 6.0, total_h, center=[10.0, -3.0, z_mid], operation="join", targets=["motor_mount_lower"])

    # 5. Idler shaft mount, extrusion side: cone(d1=8+2*idler_start, d2=8, h=idler_start) & cube([5.9, 20, 20])
    b.cone(
        diameter=8.0 + 2.0 * idler_start,
        top_diameter=8.0,
        height=idler_start,
        base=[idler_x, 0.0, idler_y],
        axis=[0.0, 1.0, 0.0],
        operation="new",
        body_name="__ism",
    )
    b.box(5.9, 20.0, 20.0, center=[idler_x, 0.0, idler_y], operation="intersect", targets=["__ism"])
    b.combine("motor_mount_lower", ["__ism"], operation="join")

    # 6. Back wraparound plate
    b.box(6.0, 26.0, total_h, center=[-23.0, 6.0 - 13.0, z_mid], operation="join", targets=["motor_mount_lower"])

    # 7. Idler cover (minus idler arm opening)
    # translate([-18.25, 0, 21]) rotate([90,0,90]):
    # Mat4.rotate((90,0,90)) maps (x2d, y2d, z_ext) -> (-z_ext, x2d, y2d)? Wait let's verify:
    # Rx(90): (x, y, z) -> (x, -z, y)
    # Rz(90): (x', y', z') -> (-y', x', z') -> (z_ext, x2d, y2d)!
    # Wait: Rz(90)*Rx(90): (x,y,z) -> (x,-z,y) -> (z, x, y)!
    # So x2d -> +Y, y2d -> +Z (+21), z_ext -> +X (-18.25 .. +14.5)!
    cover_pts = [
        [y_motor, 21.0 + 0.0],
        [y_motor, 21.0 + 16.0],
        [y_motor - 5.0, 21.0 + 21.0],
        [6.0, 21.0 + 21.0],
        [6.0, 21.0 + 31.0],
        [0.0, 21.0 + 31.0],
        [0.0, 21.0 + 8.0],
        [y_motor - 5.0, 21.0 - 8.0],
    ]
    sk_cov = b.create_sketch(
        plane={"origin": [-18.25, 0.0, 0.0], "x_dir": [0.0, 1.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_idler_cover",
    )
    b.sketch_polygon(cover_pts, closed=True)
    b.finish_sketch()
    b.extrude(sk_cov, distance=18.25 + 14.5, operation="new", body_name="__cov")

    # Subtract idler arm opening: rotate([90,0,0]) linear_extrude(height=2*max(15, idler_start+idler_width+0.5), center=true) polygon([[2,0],[2,29],[17,39],[17,0]])
    open_h = 2.0 * max(15.0, idler_start + idler_width + 0.5)
    sk_open = b.create_sketch(
        plane={"origin": [0.0, 0.0, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_idler_open",
    )
    b.sketch_polygon([[2.0, 0.0], [2.0, 29.0], [17.0, 39.0], [17.0, 0.0]], closed=True)
    b.finish_sketch()
    b.extrude(sk_open, distance=open_h, direction="symmetric", operation="cut", targets=["__cov"])
    b.combine("motor_mount_lower", ["__cov"], operation="join")

    # 8. Extra side support/screw conduit (sheared cube in YZ)
    sk_con = b.create_sketch(
        plane={"origin": [-18.25, 0.0, 0.0], "x_dir": [0.0, 1.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_conduit",
    )
    b.sketch_polygon(
        [
            [0.0, 17.0],
            [20.0 + motor_standoff, 17.0 - 40.0 / 3.0],
            [20.0 + motor_standoff, 28.0 - 40.0 / 3.0],
            [0.0, 28.0],
        ],
        closed=True,
    )
    b.finish_sketch()
    b.extrude(sk_con, distance=5.5, operation="join", targets=["motor_mount_lower"])

    # 9. Bottom feet: for i in [-1, 1] at [i*31/2, 6, -42/2]
    foot_poly = [[0.0, 5.5], [0.0, -16.0], [8.5, -16.0], [14.5 + motor_standoff, 0.0], [14.5 + motor_standoff, 5.5]]
    for i in (-1.0, 1.0):
        fx = i * 15.5
        b.cylinder(diameter=6.0, height=10.0, base=[fx, 6.0, -21.0 + 5.5], axis="Y", operation="join", targets=["motor_mount_lower"])
        sk_ft = b.create_sketch(
            plane={"origin": [fx, 6.0, -21.0], "x_dir": [0.0, 1.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
            name=f"sk_foot_{int(i)}",
        )
        b.sketch_polygon(foot_poly, closed=True)
        b.finish_sketch()
        b.extrude(sk_ft, distance=6.0, direction="symmetric", operation="join", targets=["motor_mount_lower"])

    # --- Subtractions ---
    # 10. Top mounting holes
    for i in (-1.0, 1.0):
        t_top = Mat4.translate(-10.0 * i, 4.0, 21.0 + upper_h - 6.0) @ Mat4.rotate((-90.0, 0.0, 0.0))
        b.cut_tdcyl(t_top, d=3.2, h=100.0, a=180.0, center=True, target="motor_mount_lower")
        b.cut_tdcyl(t_top, d=5.7, h=100.0, a=180.0, center=False, target="motor_mount_lower")

    # 11. Bottom mounting holes
    for i in (-1.0, 1.0):
        t_bot = Mat4.translate(-10.0 * i, 4.0, -21.0 - lower_h + 7.0) @ Mat4.rotate((-90.0, 0.0, 0.0))
        b.cut_tdcyl(t_bot, d=5.2, h=100.0, a=180.0, center=True, target="motor_mount_lower")
        b.cut_tdcyl(t_bot, d=8.3, h=100.0, a=180.0, f=1.3, center=False, target="motor_mount_lower")

    # 12. Back wraparound mounting holes
    for z in (-25.0, 35.0, 5.0):
        t_bw = Mat4.translate(-22.0, -10.0, z) @ Mat4.rotate((0.0, -90.0, 0.0))
        b.cut_tdcyl(t_bw, d=5.5, h=20.0, a=-90.0, center=True, target="motor_mount_lower")
        b.cut_tdcyl(t_bw, d=10.5, h=20.0, a=-90.0, center=False, target="motor_mount_lower")

    # 13. Motor center opening: translate([0, 20, 0]) hull { rotate([90,0,0]) tdcyl(d=25,h=20,center=true,f=1.5); translate([0,0,-22]) cube([25,20,1],center=true); }
    # Exact XZ profile extruded symmetrically along Y at [0, 20, 0] (h=20 -> y in [10, 30]):
    # Top is tdcyl(d=25, f=1.5), bottom extends down to z = -22.5 with width 25 (x in [-12.5, 12.5])!
    # Wait: tdcyl(d=25, f=1.5) has r=12.5, tip_y = (12.5/sqrt(2))*(1 + 1/1.5) = 14.7314, tangent x = r*cos(alpha), y = r*sin(alpha).
    # At x = ±12.5, vertical walls run from z = -22.5 up to z = 0, then circle/teardrop top!
    from cad.solidcraft.common import tdcircle_geometry

    g_mco = tdcircle_geometry(25.0, a=0.0, f=1.5)
    sk_mco = b.create_sketch(
        plane={"origin": [0.0, 20.0 + motor_standoff, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_motor_center_open",
    )
    b.cmd(
        "sketch.line",
        points=[[-12.5, 0.0], [-12.5, -22.5], [12.5, -22.5], [12.5, 0.0]],
        closed=False,
        infer=False,
    )
    b.cmd("sketch.arc.center_point", center=[0.0, 0.0], start=[12.5, 0.0], end=g_mco["right"])
    b.cmd("sketch.line", points=[g_mco["right"], g_mco["tip"], g_mco["left"]], closed=False, infer=False)
    b.cmd("sketch.arc.center_point", center=[0.0, 0.0], start=g_mco["left"], end=[-12.5, 0.0])
    b.finish_sketch()
    b.extrude(sk_mco, distance=20.0 + motor_standoff, direction="symmetric", operation="cut", targets=["motor_mount_lower"])

    # 14. Motor screw holes
    for i in (-1.0, 1.0):
        for j in (-1.0, 1.0):
            t_ms = Mat4.translate(15.5 * i, 4.6, 15.5 * j) @ Mat4.rotate((90.0, 0.0, 0.0))
            b.cut_tdcyl(t_ms, d=3.2, h=100.0, center=True, target="motor_mount_lower")
            if i != 1.0 or j != 1.0:
                b.cut_tdcyl(t_ms, d=5.5, h=5.61, center=False, target="motor_mount_lower")
    t_ms_special = Mat4.translate(15.5, 19.0 + motor_standoff, 15.5) @ Mat4.rotate((90.0, 0.0, 0.0))
    b.cut_tdcyl(t_ms_special, d=5.5, h=4.1 + motor_standoff, center=False, target="motor_mount_lower")

    # 15. Idler shaft hole: translate([idler_x, -7, idler_y]) rotate([-90,0,0])
    t_ish_hole = Mat4.translate(idler_x, -7.0, idler_y) @ Mat4.rotate((-90.0, 0.0, 0.0))
    b.cut_tdcyl(t_ish_hole, d=5.1, h=26.0 + motor_standoff, a=180.0, f=1.5, target="motor_mount_lower")
    b.cut_tdcyl(t_ish_hole, d=3.2, h=100.0, a=180.0, f=1.5, center=True, target="motor_mount_lower")
    # Flared entry: hull { tdcyl(d=5.1, h=2, a=180, f=1.5); translate([0,0,-1]) scale([1,1.2,1]) tdcyl(d=5.1, h=1, a=180, f=1.5) }
    # Loft from z_local=-1 (scaled Y*1.2) to z_local=0 (unscaled)
    g_fl = tdcircle_geometry(5.1, a=180.0, f=1.5)
    t_fl0 = t_ish_hole @ Mat4.translate(0.0, 0.0, -1.0)
    t_fl1 = t_ish_hole
    sk_fl0, _ = b.create_sketch_t(t_fl0, name="sk_idler_flare_0")
    b.sketch_polygon(
        [
            [g_fl["right"][0], g_fl["right"][1] * 1.2],
            [g_fl["tip"][0], g_fl["tip"][1] * 1.2],
            [g_fl["left"][0], g_fl["left"][1] * 1.2],
            [0.0, 2.55 * 1.2],
        ],
        closed=True,
    )
    b.finish_sketch()
    sk_fl1, _ = b.create_sketch_t(t_fl1, name="sk_idler_flare_1")
    b.sketch_polygon(
        [g_fl["right"], g_fl["tip"], g_fl["left"], [0.0, 2.55]],
        closed=True,
    )
    b.finish_sketch()
    b.cmd("solid.loft", sections=[{"sketch": sk_fl0}, {"sketch": sk_fl1}], operation="cut", targets=["motor_mount_lower"])

    # 16. Top 45-deg chamfers: for x in [-2.6, 18.5] at z = 21 + upper_h = 52
    for x in (-2.6, 18.5):
        t_c45 = Mat4.translate(x, 0.0, 21.0 + upper_h) @ Mat4.rotate((0.0, 45.0, 0.0))
        b.extrude_t(
            t_c45,
            lambda bld: bld.sketch_rect_center(0.0, 0.0, 10.0, 100.0),
            distance=10.0,
            center=True,
            operation="cut",
            targets=["motor_mount_lower"],
        )

    # 17. Middle belt hole:
    # hull { translate([-6, belt_clearance, 0]) cube([7,7,60]); translate([-2.5,11,0]) cylinder(r=3.5,h=60); translate([-7.5, belt_clearance, 0]) cube([7.5,12,1]); }
    # Wait: the last cube is h=1 at z=0..1 while the first two are h=60 (z=0..60)!
    # A 3D hull from z=0..1 (x in [-7.5, 0], y in [3.5, 15.5]) up to z=0..60 ([-6..1, 3.5..14.5] stadium)
    # tapers from x=-7.5 at z=1 to x=-6 at z=60? Wait: no! Both start at z=0, the third cube is ONLY at z=0..1, so the 3D hull slopes from [-7.5, 3.5..15.5] at z=1 up to the top z=60 of the stadium [-6..1, 3.5..14.5]!
    # Let's model that exact 3D loft from z=0..1 (rounded/polygonal base) to z=60 (stadium)!
    # Base at z=0..1: hull of [-7.5..0, 3.5..15.5] and circle(r=3.5) at [-2.5, 11] (note 11+3.5=14.5 <= 15.5, -2.5+3.5=1.0 > 0)
    # Wait: base union/hull at z=0 is: [-7.5, 3.5] -> [1.0, 3.5] -> [1.0, 11.0] -> arc around [-2.5, 11] r=3.5 to [0.0, 14.5]? No, tangent from [0.0, 15.5] to circle([-2.5, 11], r=3.5) and [-7.5, 15.5]!
    # Even simpler: build the 3D hull cleanly by lofting z=1 to z=60 AND extruding z=0..1!
    y_mb_out_bot = 17.5 if belt_width == 9 else 15.5
    y_mb_out_top = 16.5 if belt_width == 9 else 14.5
    y_mb_right = 13.0 if belt_width == 9 else 11.0
    sk_mb_bot = b.create_sketch("XY", offset=0.0, name="sk_mb_bot")
    b.sketch_polygon(
        [
            [-7.5, belt_clearance],
            [1.0, belt_clearance],
            [1.0, y_mb_right],
            [0.0, y_mb_out_bot],
            [-7.5, y_mb_out_bot],
        ],
        closed=True,
    )
    b.finish_sketch()
    sk_mb_top = b.create_sketch("XY", offset=60.0, name="sk_mb_top")
    b.sketch_polygon(
        [
            [-6.0, belt_clearance],
            [1.0, belt_clearance],
            [1.0, y_mb_right],
            [-2.5, y_mb_out_top],
            [-6.0, y_mb_out_top],
        ],
        closed=True,
    )
    b.finish_sketch()
    b.extrude(sk_mb_bot, distance=1.0, operation="cut", targets=["motor_mount_lower"])
    b.cmd("solid.loft", sections=[{"sketch": sk_mb_bot}, {"sketch": sk_mb_top}], operation="cut", targets=["motor_mount_lower"])

    # 18. Cutout for lower T-nut in channel:
    # translate([10, -1.3, -21-lower_h+7+2.5+2.2]) translate([0, -5, -25]) hull { cube([10,10,50], center=true); translate([0,-1,25]) cube([10,1,6], center=true); }
    z_ltn = -21.0 - lower_h + 7.0 + 2.5 + 2.2 - 25.0  # -25.3 - 25 = -50.3
    # Wait: center of hull is [10, -6.3, z_ltn]; cube1 spans y in [-11.3, -1.3], z in [z_ltn-25, z_ltn+25] = [-75.3, -25.3].
    # cube2 center is [10, -7.3, z_ltn+25] -> y in [-7.8, -6.8], z in [z_ltn+22, z_ltn+28] = [-28.3, -22.3]!
    # Extrude YZ hull along X from x=5 to x=15:
    sk_ltn = b.create_sketch(
        plane={"origin": [5.0, 0.0, 0.0], "x_dir": [0.0, 1.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_lower_tnut",
    )
    b.sketch_polygon(
        [
            [-11.3, z_ltn - 25.0],
            [-1.3, z_ltn - 25.0],
            [-1.3, z_ltn + 25.0],
            [-6.8, z_ltn + 28.0],
            [-7.8, z_ltn + 28.0],
            [-11.3, z_ltn + 25.0],
        ],
        closed=True,
    )
    b.finish_sketch()
    b.extrude(sk_ltn, distance=10.0, operation="cut", targets=["motor_mount_lower"])

    # 19. Cutout for upper T-nut in channel
    z_utn = 21.0 + upper_h - 7.0 - 3.0 + 0.2  # 42.2
    b.box(10.0, 10.0, 50.0, center=[10.0, -0.7 - 5.0, z_utn + 25.0], operation="cut", targets=["motor_mount_lower"])

    if styled:
        s2 = math.sqrt(2.0)
        z_top = 21.0 + upper_h
        z_bot = -21.0 - lower_h
        # 20a. 3.0 mm 45° chamfer along full-height outer L-bracket spine (x=-26, y=6)
        t_sp = Mat4.translate(-26.0, 6.0, z_mid) @ Mat4.rotate_z(45.0)
        b.extrude_t(
            t_sp,
            lambda bld: bld.sketch_rect_center(0.0, 0.0, 3.0 * s2, 3.0 * s2),
            distance=total_h + 2.0,
            center=True,
            operation="cut",
            targets=["motor_mount_lower"],
        )
        # 20b. 2.0 mm 45° chamfer along rear edge of back wraparound (x=-26, y=-20)
        t_rear = Mat4.translate(-26.0, -20.0, z_mid) @ Mat4.rotate_z(45.0)
        b.extrude_t(
            t_rear,
            lambda bld: bld.sketch_rect_center(0.0, 0.0, 2.0 * s2, 2.0 * s2),
            distance=total_h + 2.0,
            center=True,
            operation="cut",
            targets=["motor_mount_lower"],
        )
        # 20c. 45° top & bottom tapers on back wraparound flange (y=-20)
        t_bt = Mat4.translate(-23.0, -20.0, z_top) @ Mat4.rotate((45.0, 0.0, 0.0))
        b.extrude_t(
            t_bt,
            lambda bld: bld.sketch_rect_center(0.0, 0.0, 10.0, 6.0 * s2),
            distance=6.0 * s2,
            center=True,
            operation="cut",
            targets=["motor_mount_lower"],
        )
        t_bb = Mat4.translate(-23.0, -20.0, z_bot) @ Mat4.rotate((45.0, 0.0, 0.0))
        b.extrude_t(
            t_bb,
            lambda bld: bld.sketch_rect_center(0.0, 0.0, 10.0, 5.0 * s2),
            distance=5.0 * s2,
            center=True,
            operation="cut",
            targets=["motor_mount_lower"],
        )
        # 20d. 4.0 mm 45° outer top/bottom chamfers on left edge of column plate (x=-26)
        for z_edge in (z_top, z_bot):
            t_ce = Mat4.translate(-26.0, -7.0, z_edge) @ Mat4.rotate((0.0, 45.0, 0.0))
            b.extrude_t(
                t_ce,
                lambda bld: bld.sketch_rect_center(0.0, 0.0, 4.0 * s2, 30.0),
                distance=4.0 * s2,
                center=True,
                operation="cut",
                targets=["motor_mount_lower"],
            )
        # 20e. Entry bevels on back wraparound counterbores (x=-26, y=-10)
        for z in (-25.0, 35.0, 5.0):
            b.cone(
                diameter=10.5,
                top_diameter=12.1,
                height=0.8,
                base=[-25.3, -10.0, z],
                axis=[-1.0, 0.0, 0.0],
                operation="cut",
                targets=["motor_mount_lower"],
            )

    b.assign_appearance(["motor_mount_lower"], "printed_black")
    return b.steps
