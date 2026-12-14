"""SolidCraft model for effector/lower_plate.scad (lower_plate and lower_plate_insert)."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder, ngon_points
from cad.solidcraft.plate import build_effector_plate_body, cooling_hole_polygon, rot2d


def _convex_hull_2d(points: list[list[float]]) -> list[list[float]]:
    """Andrew's monotone chain 2D convex hull."""
    pts = sorted({(round(p[0], 7), round(p[1], 7)) for p in points})
    if len(pts) <= 2:
        return [list(p) for p in pts]

    def cross(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[float, float]] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 1e-9:
            lower.pop()
        lower.append(p)
    upper: list[tuple[float, float]] = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 1e-9:
            upper.pop()
        upper.append(p)
    return [list(p) for p in (lower[:-1] + upper[:-1])]


def _build_lower_plate_base(b: SolidCraftBuilder, eho: float, pt: float, z_bot: float, body_name: str) -> None:
    """Build lower_plate_base_profile extruded from z_bot to z_bot+pt."""
    build_effector_plate_body(
        b,
        eho=eho,
        pt=pt,
        offcenter=0.0,
        cuts=False,
        holes=True,
        z_bot=z_bot,
        body_name=body_name,
    )

    # Subtract hull() of 3 rotated cooling_hole_profile(eho=eho, w=9, l=12+2*cos(30)*(eho-22.5))
    l_val = 12.0 + 2.0 * math.cos(math.radians(30.0)) * (eho - 22.5)
    base_ch = cooling_hole_polygon(eho=eho, w=9.0, l=l_val)
    all_pts: list[list[float]] = []
    for deg in (0.0, 120.0, 240.0):
        all_pts.extend(rot2d(base_ch, deg))
    hull_pts = _convex_hull_2d(all_pts)

    sk_hull = b.create_sketch("XY", offset=z_bot - 0.5, name=f"sk_{body_name}_center_hull")
    b.sketch_polygon(hull_pts, closed=True)
    b.finish_sketch()
    tmp_hull = f"__tmp_{body_name}_chull"
    b.extrude(sk_hull, distance=pt + 1.0, operation="new", body_name=tmp_hull)
    # Round convex corners of the cooling hole hull by r=1
    edges = [[p[0], p[1], z_bot + pt / 2.0] for p in hull_pts]
    b.cmd("solid.fillet", edges=edges, radius=1.0, body=tmp_hull, tangent_chain=False)
    b.combine(body_name, [tmp_hull], operation="cut")


def _insert_pocket_polys(inset: float = 0.0) -> list[list[list[float]]]:
    """Return the 3 local hull polygons (for i=-1, i=1, and center) per arm before rotating a=[0,120,240] and translating [*, -eho].

    Actually returns polygons in the arm-local frame centered at [0, -eho]:
    Each hexagon ngon(6, 6.5) has vertices w/sqrt(3) * [cos, sin].
    offset(r=1) offset(r=-1) rounds convex corners by r=1; inset (-0.075) shrinks radially.
    """
    w = 6.5 + 2.0 * inset  # shrinking hexagon width by 2*0.075 = 0.15
    polys: list[list[list[float]]] = []
    # Two side pockets at [12*i, -eho], hull with [12*i + i*-2, -eho]
    for i in (-1.0, 1.0):
        p1 = [[p[0] + 12.0 * i, p[1]] for p in ngon_points(6, w)]
        p2 = [[p[0] + 12.0 * i + i * (-2.0), p[1]] for p in ngon_points(6, w)]
        polys.append(_convex_hull_2d(p1 + p2))
    # Center pocket at [0, -eho], hull of j=[-1, 1] at [j*1, 0]
    c1 = [[p[0] - 1.0, p[1]] for p in ngon_points(6, w)]
    c2 = [[p[0] + 1.0, p[1]] for p in ngon_points(6, w)]
    polys.append(_convex_hull_2d(c1 + c2))
    return polys


def _make_insert_pockets_tool(
    b: SolidCraftBuilder,
    eho: float,
    z_bot: float,
    height: float,
    inset: float,
    tool_name: str,
) -> None:
    """Create a single solid body containing all 9 rounded insert pockets."""
    local_polys = _insert_pocket_polys(inset=inset)
    first = True
    idx = 0
    for deg in (0.0, 120.0, 240.0):
        t = Mat4.translate(0.0, 0.0, z_bot) @ Mat4.rotate_z(deg) @ Mat4.translate(0.0, -eho, 0.0)
        for poly in local_polys:
            idx += 1
            sub = f"__ins_{tool_name}_{idx}"
            sk, _ = b.create_sketch_t(t, name=f"sk_{tool_name}_{idx}")
            b.sketch_polygon(poly, closed=True)
            b.finish_sketch()
            b.extrude(sk, distance=height, operation="new", body_name=sub)
            edges = [t.point((p[0], p[1], height / 2.0)) for p in poly]
            b.cmd("solid.fillet", edges=edges, radius=max(0.5, 1.0 + inset), body=sub, tangent_chain=False)
            if first:
                b.cmd("body.rename", body=sub, name=tool_name)
                first = False
            else:
                b.combine(tool_name, [sub], operation="join")


def build_lower_plate(eho: float = 24.0, lpt: float = 3.0) -> list[dict[str, Any]]:
    b = SolidCraftBuilder()
    b.add_param("eho", eho, "mm", "Effector hole offset")
    b.add_param("lpt", lpt, "mm", "Lower plate thickness")

    _build_lower_plate_base(b, eho=eho, pt=lpt, z_bot=-lpt, body_name="lower_plate")
    _make_insert_pockets_tool(
        b,
        eho=eho,
        z_bot=-lpt - 0.5,
        height=lpt + 1.0,
        inset=0.0,
        tool_name="__tmp_lp_pockets",
    )
    b.combine("lower_plate", ["__tmp_lp_pockets"], operation="cut")
    b.assign_appearance(["lower_plate"], "printed_black")
    return b.steps


def build_lower_plate_insert(eho: float = 24.0, ipt: float = 1.6, lpt: float = 3.0) -> list[dict[str, Any]]:
    """Build module lower_plate_insert(eho=24, ipt=1.6, lpt=3.0) spanning z in [-ipt, lpt + 5.0]."""
    b = SolidCraftBuilder()
    b.add_param("eho", eho, "mm", "Effector hole offset")
    b.add_param("ipt", ipt, "mm", "Insert base thickness")
    b.add_param("lpt", lpt, "mm", "Lower plate thickness")

    # Base plate from z=-ipt to 0
    _build_lower_plate_base(b, eho=eho, pt=ipt, z_bot=-ipt, body_name="lower_plate_insert")

    # Insert bosses from z=0 to lpt (inset -0.075)
    _make_insert_pockets_tool(
        b,
        eho=eho,
        z_bot=0.0,
        height=lpt,
        inset=-0.075,
        tool_name="__tmp_bosses",
    )
    b.combine("lower_plate_insert", ["__tmp_bosses"], operation="join")

    # Cut magnet holes, wire holes, nut slots per arm (in frame translated by [0, 0, -ipt])
    for idx, deg in enumerate((0.0, 120.0, 240.0)):
        t_arm = Mat4.translate(0.0, 0.0, -ipt) @ Mat4.rotate_z(deg) @ Mat4.translate(0.0, -eho, 0.0)

        # Countersunk magnet mounting/nut holes at z_local = 0.6
        t_mag = t_arm @ Mat4.translate(0.0, 0.0, 0.6)
        b.extrude_t(
            t_mag,
            lambda bld: bld.sketch_polygon(ngon_points(6, 5.0), closed=True),
            distance=10.0,
            operation="cut",
            targets=["lower_plate_insert"],
        )
        p_mag_bot = t_arm.point((0.0, 0.0, -20.0))
        p_mag_top = t_arm.point((0.0, 0.0, 20.0))
        axis_z = [p_mag_top[k] - p_mag_bot[k] for k in range(3)]
        b.cylinder(
            diameter=2.7,
            height=40.0,
            base=p_mag_bot,
            axis=axis_z,
            operation="cut",
            targets=["lower_plate_insert"],
        )

        # Wire hole: translate([0, eho/2+2, 0.6+1.4/2]) rotate([90, 45, 0]) cylinder(d=1.4, h=eho, center=true)
        t_wire = (
            t_arm
            @ Mat4.translate(0.0, eho / 2.0 + 2.0, 0.6 + 0.7)
            @ Mat4.rotate((90.0, 45.0, 0.0))
        )
        w0 = t_wire.point((0.0, 0.0, -eho / 2.0))
        w1 = t_wire.point((0.0, 0.0, eho / 2.0))
        w_ax = [w1[k] - w0[k] for k in range(3)]
        b.cylinder(
            diameter=1.4,
            height=eho,
            base=w0,
            axis=w_ax,
            operation="cut",
            targets=["lower_plate_insert"],
        )

        # Nut slots at x = 12*i, z_local = -1
        for i in (-1.0, 1.0):
            t_nut = t_arm @ Mat4.translate(12.0 * i, 0.0, -1.0)
            # j=0: full hex ngon(6, 5.5) h=3.4
            b.extrude_t(
                t_nut,
                lambda bld: bld.sketch_polygon(ngon_points(6, 5.5), closed=True),
                distance=3.4,
                operation="cut",
                targets=["lower_plate_insert"],
            )
            # j=1: hex intersected with square([10, 3.2]) h=3.6 -> clipped hex!
            # Intersect ngon(6, 5.5) with |y| <= 1.6:
            # Vertex radius r = 5.5/sqrt(3) = 3.1754; at y = +-1.6, line from [r,0] to [r/2, 5.5/2]:
            # x(y) = r - (r/2)*(y / (5.5/2)) = 5.5/sqrt(3) - 1.6/sqrt(3) = 3.9/sqrt(3) = 2.251666
            r_hex = 5.5 / math.sqrt(3.0)
            x_clip = (5.5 - 3.2) / math.sqrt(3.0)
            clip_pts = [
                [r_hex, 0.0],
                [x_clip, 1.6],
                [-x_clip, 1.6],
                [-r_hex, 0.0],
                [-x_clip, -1.6],
                [x_clip, -1.6],
            ]
            b.extrude_t(
                t_nut,
                lambda bld, pts=clip_pts: bld.sketch_polygon(pts, closed=True),
                distance=3.6,
                operation="cut",
                targets=["lower_plate_insert"],
            )
            # square(3.2, center=true) h=3.8
            b.extrude_t(
                t_nut,
                lambda bld: bld.sketch_rect_center(0.0, 0.0, 3.2, 3.2),
                distance=3.8,
                operation="cut",
                targets=["lower_plate_insert"],
            )
            # cylinder(d=3.2, h=100, center=true)
            n0 = t_nut.point((0.0, 0.0, -20.0))
            n1 = t_nut.point((0.0, 0.0, 20.0))
            b.cylinder(
                diameter=3.2,
                height=40.0,
                base=n0,
                axis=[n1[k] - n0[k] for k in range(3)],
                operation="cut",
                targets=["lower_plate_insert"],
            )

    # Barbell interface posts (outside translate([0,0,-ipt]), so base z = lpt)
    for deg in (0.0, 120.0, 240.0):
        t_post = Mat4.rotate_z(deg)
        for i in (-1.0, 1.0):
            base_pt = t_post.point((12.0 * i, -eho, lpt))
            b.cone(
                diameter=6.28,
                top_diameter=6.0,
                height=5.0,
                base=base_pt,
                axis="Z",
                operation="join",
                targets=["lower_plate_insert"],
            )
            hole_pt = t_post.point((12.0 * i, -eho, -5.0))
            b.cylinder(
                diameter=3.2,
                height=20.0,
                base=hole_pt,
                axis="Z",
                operation="cut",
                targets=["lower_plate_insert"],
            )

    b.assign_appearance(["lower_plate_insert"], "printed_purple")
    return b.steps
