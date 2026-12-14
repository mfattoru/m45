"""SolidCraft model for motion/carriage.scad."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder, hexagon_points


def _belt_teardrop_loops(bt: float = 1.38, tt: float = 0.75, r: float = 2.626, length: float = 100.0) -> tuple[list[list[float]], list[list[float]]]:
    """Return approximate-free outer & inner polygon loops for belt_teardrop_profile.

    belt_teardrop_pitch_profile(r):
      center C = (r, -(1+sqrt(2))*r), radius r.
      Top tangent point on line y=-x is P_tan = (r*(1+1/sqrt(2)), -r*(1+1/sqrt(2))).
      Left vertical wall x=0 from (0,0) down to (0, cy).
      Wait: difference { offset(bt-tt) pitch; offset(-tt) pitch } + tail [-(bt-tt)..bt, -(bt-tt/2)..length].
      Notice the channel is an open-ended U-loop around the center pin!
      Let's compute the exact outer & inner boundary of the belt channel!
    """
    cy = -(1.0 + math.sqrt(2.0)) * r
    cx = r
    r_out = r + (bt - tt)   # 2.626 + 0.63 = 3.256
    r_in = r - tt           # 2.626 - 0.75 = 1.876
    x_tail_left = -(bt - tt)  # -0.63
    x_tail_right = bt         # +1.38
    y_top = length            # +100

    # Sample the outer arc from left (-180 deg) CCW around bottom to 45 deg (tangent to y = -x + sqrt(2)*r_out? Wait: tangent to y=-x shifted by +(bt-tt)):
    # At angle theta from +X around C=(cx, cy):
    # theta_left = pi (-180 deg) -> (cx - r_out, cy) = (2.626 - 3.256, cy) = (-0.63, cy)! Matches x_tail_left EXACTLY!
    # theta_right = pi/4 (45 deg) -> (cx + r_out/sqrt(2), cy + r_out/sqrt(2)).
    # Tangent line at 45 deg has normal (1/sqrt(2), 1/sqrt(2)) -> goes back up-left at slope -1 to meet x = x_tail_right!
    # Check where line through (cx + r_out/sqrt(2), cy + r_out/sqrt(2)) with direction (-1, 1) hits x = x_tail_right:
    # x + y = cx + cy + sqrt(2)*r_out -> at x = x_tail_right, y = cx + cy + sqrt(2)*r_out - x_tail_right!
    # Wait: let's trace outer loop CCW starting from top-left of tail:
    outer: list[list[float]] = [[x_tail_left, y_top]]
    # Down left side to (x_tail_left, cy)
    n_arc = 28
    for k in range(n_arc + 1):
        ang = math.pi + (1.25 * math.pi) * (k / n_arc)  # 180 deg -> 405 deg (45 deg)
        outer.append([round(cx + r_out * math.cos(ang), 6), round(cy + r_out * math.sin(ang), 6)])
    # Line along 45-deg tangent back to x = x_tail_right (actually offset(r=bt-tt) of y=-x hits x = x_tail_right at y_join)
    # Wait: original y=-x offset by +(bt-tt) is x + y = sqrt(2)*(bt-tt).
    # At x = x_tail_right = bt: y_join = sqrt(2)*(bt-tt) - bt = 0.8909 - 1.38 = -0.489!
    y_join_out = math.sqrt(2.0) * (bt - tt) - x_tail_right
    outer.append([x_tail_right, round(y_join_out, 6)])
    outer.append([x_tail_right, y_top])

    # Inner island (the pin left untouched inside the belt loop):
    # Bounded on left by x = +tt = 0.75 (wait: offset(-tt) of x=0 is x = +tt = 0.75!)
    # Bounded on top-right by offset(-tt) of y=-x: x + y = -sqrt(2)*tt = -1.06066!
    # Wait: at x = tt = 0.75, y = -sqrt(2)*tt - tt = -(1+sqrt(2))*tt = -1.81066!
    # And circle(r_in) around C=(r, -(1+sqrt(2))*r):
    # Left point at theta=180 deg: (r - r_in, cy) = (tt, cy)! Matches x = tt EXACTLY!
    # 45-deg tangent point at theta=45 deg: (r + r_in/sqrt(2), cy + r_in/sqrt(2)), tangent line x+y = -sqrt(2)*tt!
    inner: list[list[float]] = [[tt, round(-(1.0 + math.sqrt(2.0)) * tt, 6)]]
    for k in range(n_arc + 1):
        ang = math.pi + (1.25 * math.pi) * (k / n_arc)
        inner.append([round(cx + r_in * math.cos(ang), 6), round(cy + r_in * math.sin(ang), 6)])

    return outer, inner


def build(
    print_orientation: bool = True,
    th: float = 0.75,
    bt: float = 1.38,
    pld: float = 0.254,
    belt_width: int = 9,
) -> list[dict[str, Any]]:
    b = SolidCraftBuilder()
    b.add_param("th", th, "mm", "Belt tooth height")
    b.add_param("bt", bt, "mm", "Belt total thickness")
    b.add_param("pld", pld, "mm", "Pitch line distance")
    b.add_param("belt_width", belt_width, "mm", "Belt width")

    extra_bw = float(belt_width - 6)
    ex = 14.0
    h_tot = 34.0 + ex  # 48.0
    z_mid = ex / 2.0   # +7.0

    # Base profile extruded z in [-17, +31]
    # profile(): base rect x in [-19.5, 11.15], y in [-13.5 - extra_bw, 30.0]
    b.box(19.5 + 11.15, 13.5 + extra_bw + 30.0, h_tot, corner=[-19.5, -13.5 - extra_bw, z_mid - h_tot / 2.0], operation="new", body_name="carriage")

    # Ball cup clearance circles: ofs=1, r=9.5 at [-23.05, 10 + 25*i]
    for i in (-1.0, 1.0):
        b.cylinder(
            diameter=2.0 * 9.5,
            height=h_tot + 2.0,
            base=[-13.0 - 5.5 + 0.05 - 7.1 / 2.0 - 1.0, 10.0 + 25.0 * i, z_mid - h_tot / 2.0 - 1.0],
            axis="Z",
            operation="cut",
            targets=["carriage"],
        )

    # Rail block cutout: [-13, -3.5] square([10.1, 27.0])
    b.box(10.1, 27.0, h_tot + 2.0, corner=[-13.0, -3.5, z_mid - h_tot / 2.0 - 1.0], operation="cut", targets=["carriage"])

    # Back reinforcement plate cutout: [-3, -4.7] square(100)
    b.box(100.0, 100.0, h_tot + 2.0, corner=[-3.0, -4.7, z_mid - h_tot / 2.0 - 1.0], operation="cut", targets=["carriage"])

    # 2040 with 1mm clearance cutout: [-13, -1] square(100)
    b.box(100.0, 100.0, h_tot + 2.0, corner=[-13.0, -1.0, z_mid - h_tot / 2.0 - 1.0], operation="cut", targets=["carriage"])

    # Barbell alignment groove: translate([-5.5-2-13+0.05, -50, -50+4]) cube([2.0, 100, 50])
    b.box(2.0, 100.0, 50.0, corner=[-20.45, -50.0, -46.0], operation="cut", targets=["carriage"])

    # Block mount screw holes: translate([0, 10, 0])
    for i in (-1.0, 1.0):
        for j in (-1.0, 1.0):
            t_bm = (
                Mat4.translate(-13.0, 10.0 + 10.0 * i, 7.5 * j)
                @ Mat4.rotate((0.0, -90.0, 0.0))
            )
            l2 = 4.5 - 0.7 - (0.0 if j > 0 else 1.0)
            b.cut_screwhole(t_bm, d1=3.4, d2=6.0, l1=2.7, l2=l2, a=0.0, target="carriage")

    # Printability cut for top screw holes:
    # translate([-18.45, 10, 0]) for i in [-1, 1] hull(z=[0,-10]) at [0, 10*i, 7.5+z] rotate([0,-90,0]) cylinder(d1=4, d2=7, h=1.2)
    for idx, i in enumerate((-1.0, 1.0)):
        cy = 10.0 + 10.0 * i
        sk1 = b.create_sketch("YZ", offset=-18.45, name=f"sk_print_slot_in_{idx}")
        # YZ plane: sketch x=+Y, y=+Z -> slot along Z from z=-2.5 to z=7.5, r=2 (d=4)
        b.cmd("sketch.slot.center_to_center", p0=[cy, -2.5], p1=[cy, 7.5], width=4.0)
        b.finish_sketch()
        sk2 = b.create_sketch("YZ", offset=-19.65, name=f"sk_print_slot_out_{idx}")
        b.cmd("sketch.slot.center_to_center", p0=[cy, -2.5], p1=[cy, 7.5], width=7.0)
        b.finish_sketch()
        b.cmd(
            "solid.loft",
            sections=[{"sketch": sk1}, {"sketch": sk2}],
            operation="cut",
            targets=["carriage"],
        )

    # Barbell mount holes: translate([0, 10, 0]) for i in [-1, 1] translate([-13, 12*i, 0]) rotate([0, -90, 0])
    for i in (-1.0, 1.0):
        t_bb = Mat4.translate(-13.0, 10.0 + 12.0 * i, 0.0) @ Mat4.rotate((0.0, -90.0, 0.0))
        b.cut_screwhole(t_bb @ Mat4.translate(0.0, 0.0, 5.5 - 1.6), d1=3.1, d2=3.1, l1=1.6, l2=0.0, a=0.0, target="carriage")
        b.extrude_t(
            t_bb @ Mat4.translate(0.0, 0.0, -2.5),
            lambda bld: bld.sketch_polygon(hexagon_points(5.5, rot_deg=30.0), closed=True),
            distance=5.5 - 1.6 + 2.5,
            operation="cut",
            targets=["carriage"],
        )

    # Belt attachment (top & bottom mirror along Z around z = +7)
    outer_bt, inner_bt = _belt_teardrop_loops(bt=bt, tt=th, r=2.626, length=100.0)
    belt_x = 10.0 - 20.0 / math.pi + pld
    for mir_z in (False, True):
        t_bt = Mat4.translate(0.0, 0.0, z_mid)
        if mir_z:
            t_bt = t_bt @ Mat4.mirror((0.0, 0.0, 1.0))
        t_bt = (
            t_bt
            @ Mat4.translate(belt_x, 0.0, -11.0)
            @ Mat4.mirror((0.0, 0.0, 1.0))
            @ Mat4.rotate((90.0, 0.0, 0.0))
        )
        # belt_teardrop_profile extruded from z_local=slot_depth back to 0
        slot_depth = 11.1 + extra_bw
        t_prof = t_bt @ Mat4.translate(0.0, 0.0, slot_depth) @ Mat4.mirror((0.0, 0.0, 1.0))

        def _draw_bt(bld: SolidCraftBuilder) -> None:
            bld.sketch_polygon(outer_bt, closed=True)
            bld.sketch_polygon(inner_bt, closed=True)

        b.extrude_t(t_prof, _draw_bt, distance=slot_depth, operation="cut", targets=["carriage"])

        # Clamp screw at [2.626, -6.35, 0] in t_bt frame
        t_sc = t_bt @ Mat4.translate(2.626, -6.35, 0.0)
        p0 = t_sc.point((0.0, 0.0, 0.0))
        p1 = t_sc.point((0.0, 0.0, 1.0))
        ax = [p1[k] - p0[k] for k in range(3)]
        b.cylinder(diameter=2.8, height=100.0, base=p0, axis=ax, operation="cut", targets=["carriage"])
        p_cb = t_sc.point((0.0, 0.0, 14.0 + extra_bw - 1.7))
        b.cylinder(diameter=4.9, height=2.0, base=p_cb, axis=ax, operation="cut", targets=["carriage"])

    # Belt cover screw holes: rotate([90,0,0]) for y in [7, -10, 24] ...
    for y_val in (7.0, -10.0, 24.0):
        xs = [0.4] if y_val == 7.0 else [0.4, 7.6]
        for x_val in xs:
            t_cv = Mat4.rotate((90.0, 0.0, 0.0)) @ Mat4.translate(x_val, y_val, 0.0)
            p0 = t_cv.point((0.0, 0.0, 0.0))
            p1 = t_cv.point((0.0, 0.0, 1.0))
            ax = [p1[k] - p0[k] for k in range(3)]
            b.cylinder(diameter=2.8, height=100.0, base=p0, axis=ax, operation="cut", targets=["carriage"])
            p_cb = t_cv.point((0.0, 0.0, 14.0 + extra_bw - 1.7))
            b.cylinder(diameter=4.9, height=2.0, base=p_cb, axis=ax, operation="cut", targets=["carriage"])

    # Front cutout above rail block: translate([-2.99, 0, 17]) ... [-40..0, -50..50, 0..40]
    b.box(40.0, 100.0, 40.0, corner=[-42.99, -50.0, 17.0], operation="cut", targets=["carriage"])

    # Flag: translate([-19.5, 10 - 1.1, 17]) hull { translate([-11,0,0]) cube([6.5,2.2,6.5]); translate([0,0,-6.5]) cube([6.5,2.2,6.5]); }
    # Exact 6-vertex XZ polygon extruded along +Y from y=8.9 to 11.1
    flag_xz = [
        [-19.5 - 11.0, 17.0],
        [-19.5 - 11.0, 17.0 + 6.5],
        [-19.5 - 11.0 + 6.5, 17.0 + 6.5],
        [-19.5 + 6.5, 17.0],
        [-19.5 + 6.5, 17.0 - 6.5],
        [-19.5, 17.0 - 6.5],
    ]
    sk_flag = b.create_sketch("XZ", offset=-8.9, name="sk_flag")
    # Note: XZ plane has sketch x=+X, y=-Z! Wait: let's use explicit plane so x=+X, y=+Z!
    b.steps.pop()  # remove create_sketch("XZ")
    t_flag = Mat4.translate(0.0, 10.0 - 2.2 / 2.0, 0.0) @ Mat4.rotate((-90.0, 0.0, 0.0))
    # Rotate(-90,0,0): x->x, y->z, z->-y -> extrude along +Z_local goes along -Y! Let's use Mat4.rotate((90,0,0))?
    # Wait: rotate((90,0,0)): (x,y,z) -> (x,-z,y), so Z_local -> +Y, Y_local -> -Z.
    # Let's just construct explicit sketch plane {origin:[0, 8.9, 0], x_dir:[1,0,0], y_dir:[0,0,1]}! Normal = x_dir x y_dir = (0, -1, 0), so direction="negative" extrudes +Y!
    sk_flag = b.create_sketch(
        plane={"origin": [0.0, 8.9, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_flag",
    )
    b.sketch_polygon(flag_xz, closed=True)
    b.finish_sketch()
    b.extrude(sk_flag, distance=2.2, direction="negative", operation="join", targets=["carriage"])

    if print_orientation:
        b.move_t(["carriage"], Mat4.rotate((90.0, 0.0, 180.0)))

    b.assign_appearance(["carriage"], "printed_green")
    return b.steps
