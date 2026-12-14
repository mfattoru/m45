"""SolidCraft model for motion/tension_tool.scad (pusher_c)."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder, ngon_points


def build(print_orientation: bool = True) -> list[dict[str, Any]]:
    b = SolidCraftBuilder()

    # Base 2D profile of pusher_c in local XY before cutting square(24) and 45-deg plane:
    # hull { translate([-3,-3]) square(16.5); translate([-5,-5]) circle(d=12); }
    # Circle center (-5,-5), r=6 -> spans [-11..1, -11..1]
    # Square [-3..13.5, -3..13.5]
    # Exact hull corners:
    # Circle arc from 180 deg (-11,-5) to 270 deg (-5,-11) -> wait: tangent from (-5,-11) to (13.5,-3)?
    # Slope from (-5,-11) to (13.5,-3): dx=18.5, dy=8 -> below circle tangent!
    # Tangent from (13.5,-3) to circle((-5,-5), r=6) and from (-3,13.5) to circle((-5,-5), r=6):
    # Let's compute exact tangent points from P=(13.5,-3) and Q=(-3,13.5) to circle C=(-5,-5), r=6!
    cx, cy, r = -5.0, -5.0, 6.0
    # Tangent from P=(13.5, -3) to bottom-right of circle:
    dx, dy = 13.5 - cx, -3.0 - cy  # (18.5, 2.0)
    dist = math.hypot(dx, dy)
    ang = math.atan2(dy, dx)
    alpha = math.acos(r / dist)
    t_bot = [cx + r * math.cos(ang - alpha), cy + r * math.sin(ang - alpha)]
    # Tangent from Q=(-3, 13.5) to top-left of circle:
    dx2, dy2 = -3.0 - cx, 13.5 - cy  # (2.0, 18.5)
    dist2 = math.hypot(dx2, dy2)
    ang2 = math.atan2(dy2, dx2)
    alpha2 = math.acos(r / dist2)
    t_top = [cx + r * math.cos(ang2 + alpha2), cy + r * math.sin(ang2 + alpha2)]

    sk = b.create_sketch("XY", name="pusher_c_profile")
    # Trace outer perimeter CCW:
    # (13.5,-3) -> (13.5,13.5) -> (-3,13.5) -> t_top -> arc CCW to t_bot -> (13.5,-3)
    b.cmd(
        "sketch.line",
        points=[t_bot, [13.5, -3.0], [13.5, 13.5], [-3.0, 13.5], t_top],
        closed=False,
        infer=False,
    )
    b.cmd("sketch.arc.center_point", center=[cx, cy], start=t_top, end=t_bot)
    b.finish_sketch()

    b.extrude(sk, distance=20.0, direction="symmetric", operation="new", body_name="tension_tool")

    # Subtract square(24) at [0..24, 0..24]
    b.box(24.0, 24.0, 30.0, corner=[0.0, 0.0, -15.0], operation="cut", targets=["tension_tool"])

    # Subtract 45-deg cut: rotate(45) translate([50+8.5, 0, 0]) cube(100, center=true)
    t_45 = Mat4.rotate_z(45.0) @ Mat4.translate(8.5, -50.0, -50.0)
    b.extrude_t(
        t_45,
        lambda bld: bld.sketch_rect_two_point(0.0, 0.0, 100.0, 100.0),
        distance=100.0,
        operation="cut",
        targets=["tension_tool"],
    )

    # Side M3 holes: i in [0, 1], mirror([i, -i, 0]) translate([10, -2.4, 0]) rotate([90, 0, 0])
    for mirror_xy in (False, True):
        t_side = Mat4.translate(10.0, -2.4, 0.0) @ Mat4.rotate((90.0, 0.0, 0.0))
        if mirror_xy:
            t_side = Mat4.mirror((1.0, -1.0, 0.0)) @ t_side
        p0 = t_side.point((0.0, 0.0, 0.0))
        p_neg = t_side.point((0.0, 0.0, -50.0))
        p_pos = t_side.point((0.0, 0.0, 50.0))
        ax = [p_pos[k] - p0[k] for k in range(3)]
        b.cylinder(diameter=5.6, height=50.0, base=p0, axis=ax, operation="cut", targets=["tension_tool"])
        b.cylinder(diameter=3.3, height=100.0, base=p_neg, axis=ax, operation="cut", targets=["tension_tool"])

    # Central M5 / hex nut pocket at [-5, -5, -10]
    b.cylinder(diameter=10.5, height=50.0, base=[-5.0, -5.0, 1.0], axis="Z", operation="cut", targets=["tension_tool"])
    b.cylinder(diameter=5.2, height=100.0, base=[-5.0, -5.0, -50.0], axis="Z", operation="cut", targets=["tension_tool"])
    sk_hex = b.create_sketch("XY", offset=-14.0, name="pusher_c_hex")
    b.sketch_polygon(ngon_points(6, 7.95, rot_deg=-15.0), closed=True)
    # Translate by [-5, -5] -> pass centered points
    b.finish_sketch()
    # Actually let's use offset center directly:
    b.steps.pop()  # pop finish
    b.steps.pop()  # pop sketch_polygon
    hex_pts = [[p[0] - 5.0, p[1] - 5.0] for p in ngon_points(6, 7.95, rot_deg=-15.0)]
    b.sketch_polygon(hex_pts, closed=True)
    b.finish_sketch()
    b.extrude(sk_hex, distance=8.0, operation="cut", targets=["tension_tool"])

    if print_orientation:
        b.move_t(["tension_tool"], Mat4.rotate((90.0, 0.0, 0.0)) @ Mat4.rotate_z(225.0))

    b.assign_appearance(["tension_tool"], "printed_green")
    return b.steps
