"""SolidCraft model for effector/plate.scad."""

from __future__ import annotations

import math
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder


def effector_outer_polygon(eho: float) -> list[list[float]]:
    """Exact 12-vertex outer boundary of union of 3 arms (35 x eho+5) and 6-gon hull (28 x eho+5)."""
    d = eho + 5.0
    y_arm_join = -d + 3.5 * math.sqrt(3.0)
    base_pts = [
        (-17.5, y_arm_join),
        (-17.5, -d),
        (17.5, -d),
        (17.5, y_arm_join),
    ]
    pts: list[list[float]] = []
    for deg in (0.0, 120.0, 240.0):
        rad = math.radians(deg)
        c, s = math.cos(rad), math.sin(rad)
        for x, y in base_pts:
            pts.append([round(x * c - y * s, 7), round(x * s + y * c, 7)])
    return pts


def cooling_hole_polygon(eho: float, w: float = 9.0, l: float = 11.0) -> list[list[float]]:
    """Return 4-vertex trapezoid of cooling_hole_profile(w, l, eho) before r=1 rounding."""
    y_off = 23.5 + math.cos(math.radians(60.0)) * (eho - 22.5)
    # square([40, w], center=true) translated [0, -w/2] -> y in [-w, 0]
    # minus angled side cuts starting at [+-l/2, 0] rotated 30 deg:
    # At y=0: x = +-l/2. At y=-w: line rotated 30 deg from vertical has dx/dy = -tan(30) outward?
    # Let's check plate.scad lines 16-20:
    # for (i=[0,1]) mirror([i,0]) translate([l/2, 0]) rotate(30) translate([30/2, 0]) square([30,50], center=true);
    # Left boundary of cut square is x_local = 0 -> vector along +y_local = (-sin 30, cos 30) = (-0.5, sqrt(3)/2).
    # For y in [-w, 0]: x_boundary(y) = l/2 + y * (-sin 30 / cos 30) = l/2 - y * tan(30)!
    # At y = 0: x = l/2; at y = -w: x = l/2 + w * tan(30) (wider at bottom!).
    tan30 = math.tan(math.radians(30.0))
    x_top = l / 2.0
    x_bot = l / 2.0 + w * tan30
    return [
        [round(-x_bot, 7), round(y_off - w, 7)],
        [round(x_bot, 7), round(y_off - w, 7)],
        [round(x_top, 7), round(y_off, 7)],
        [round(-x_top, 7), round(y_off, 7)],
    ]


def rot2d(pts: list[list[float]], deg: float) -> list[list[float]]:
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    return [[round(x * c - y * s, 7), round(x * s + y * c, 7)] for x, y in pts]


def add_rounded_polygon_cut(
    b: SolidCraftBuilder,
    pts: list[list[float]],
    r: float,
    z_bot: float,
    height: float,
    target: str,
    name: str,
) -> None:
    """Extrude polygon, round vertical edges by r (convex corners via r, or offset(r) offset(-r)), and cut."""
    sk = b.create_sketch("XY", offset=z_bot, name=f"sk_{name}")
    b.sketch_polygon(pts, closed=True)
    b.finish_sketch()
    tmp = f"__tmp_{name}"
    b.extrude(sk, distance=height, operation="new", body_name=tmp)
    if r > 0:
        edges = [[p[0], p[1], z_bot + height / 2.0] for p in pts]
        b.cmd("solid.fillet", edges=edges, radius=r, body=tmp, tangent_chain=False)
    b.combine(target, [tmp], operation="cut")


def build_effector_plate_body(
    b: SolidCraftBuilder,
    eho: float = 22.5,
    pt: float = 3.0,
    offcenter: float = 0.0,
    cuts: bool = True,
    holes: bool = True,
    z_bot: float = 0.0,
    body_name: str = "plate",
) -> None:
    """Create effector_plate solid in b with given body_name."""
    outer_pts = effector_outer_polygon(eho)
    sk_outer = b.create_sketch("XY", offset=z_bot, name=f"sk_{body_name}_outer")
    b.sketch_polygon(outer_pts, closed=True)
    b.finish_sketch()
    b.extrude(sk_outer, distance=pt, operation="new", body_name=body_name)

    # Round all 12 vertical corners by r=2 (equivalent to offset(r=2) offset(r=-4) offset(r=2))
    outer_edges = [[p[0], p[1], z_bot + pt / 2.0] for p in outer_pts]
    b.cmd("solid.fillet", edges=outer_edges, radius=2.0, body=body_name, tangent_chain=False)

    # Holes + slots that can be cut directly via a single sketch
    sk_cuts = b.create_sketch("XY", offset=z_bot - 0.5, name=f"sk_{body_name}_holes")
    if holes:
        for deg in (0.0, 120.0, 240.0):
            rad = math.radians(deg)
            c, s = math.cos(rad), math.sin(rad)
            for i in (-1.0, 1.0):
                px, py = 12.0 * i, -eho
                b.sketch_circle([px * c - py * s, px * s + py * c], diameter=3.1)

    if cuts:
        for deg in (0.0, 120.0, 240.0):
            # 18 x 4 rounded rect r=1 centered at [0, -eho] rotated by deg
            t = Mat4.rotate_z(deg) @ Mat4.translate(0.0, -eho, 0.0)
            # Draw directly using rotated points via rounded_rect_points or separate sketch
            # Better: draw in separate or transformed sketch; let's use separate sketch or simple rotated cuts below
            pass
    b.finish_sketch()
    if holes:
        b.extrude(sk_cuts, distance=pt + 1.0, operation="cut", targets=[body_name])

    if cuts:
        for idx, deg in enumerate((0.0, 120.0, 240.0)):
            t = Mat4.translate(0.0, 0.0, z_bot - 0.5) @ Mat4.rotate_z(deg) @ Mat4.translate(0.0, -eho, 0.0)
            b.extrude_t(
                t,
                lambda bld: bld.sketch_rounded_rect(18.0, 4.0, r=1.0),
                distance=pt + 1.0,
                operation="cut",
                targets=[body_name],
            )

        # Front cut: translate([-18/2, 13/2+2.5+10]) square([18, 4]) -> center [0, 21]
        sk_fc = b.create_sketch("XY", offset=z_bot - 0.5, name=f"sk_{body_name}_front_cut")
        b.sketch_rounded_rect(18.0, 4.0, r=1.0, cx=0.0, cy=13.0 / 2.0 + 2.5 + 10.0 + 2.0)
        b.finish_sketch()
        b.extrude(sk_fc, distance=pt + 1.0, operation="cut", targets=[body_name])

    # Cooling holes at a = 120, 240
    for deg in (120.0, 240.0):
        cpts = rot2d(cooling_hole_polygon(eho), deg)
        add_rounded_polygon_cut(b, cpts, r=1.0, z_bot=z_bot - 0.5, height=pt + 1.0, target=body_name, name=f"{body_name}_cool_{int(deg)}")

    # Hotend mount cutout: hull minus two d=5 ears, plus two d=2.6 holes
    # hull { translate([0, 1.25]) square([18.8, 15.5], center=true); translate([0, -6.5]) square([18.8-6, 6*sqrt(3)], center=true) }
    # Top rect: x in [-9.4, 9.4], y in [-6.5, 9.0]
    # Bottom rect: x in [-6.4, 6.4], y in [-6.5 - 3*sqrt(3), -6.5 + 3*sqrt(3)] = [-11.696152, -1.303848]
    # Exact hull is 6-gon:
    hm_pts = [
        [-6.4, -6.5 - 3.0 * math.sqrt(3.0) + offcenter],
        [6.4, -6.5 - 3.0 * math.sqrt(3.0) + offcenter],
        [9.4, -6.5 + offcenter],
        [9.4, 9.0 + offcenter],
        [-9.4, 9.0 + offcenter],
        [-9.4, -6.5 + offcenter],
    ]
    sk_hm = b.create_sketch("XY", offset=z_bot - 0.5, name=f"sk_{body_name}_hotend_cut")
    b.sketch_polygon(hm_pts, closed=True)
    b.finish_sketch()
    tmp_hm = f"__tmp_{body_name}_hm"
    b.extrude(sk_hm, distance=pt + 1.0, operation="new", body_name=tmp_hm)
    hm_edges = [[p[0], p[1], z_bot + pt / 2.0] for p in hm_pts]
    b.cmd("solid.fillet", edges=hm_edges, radius=1.0, body=tmp_hm, tangent_chain=False)
    # Subtract the two d=5 mounting ears from the hotend cutout tool (so they remain in the plate)
    for i in (-1.0, 1.0):
        b.cylinder(
            diameter=5.0,
            height=pt + 2.0,
            base=[10.5 * i, offcenter, z_bot - 1.0],
            axis="Z",
            operation="cut",
            targets=[tmp_hm],
        )
    b.combine(body_name, [tmp_hm], operation="cut")

    # Drill d=2.6 screw holes through the d=5 ears
    for i in (-1.0, 1.0):
        b.cylinder(
            diameter=2.6,
            height=pt + 1.0,
            base=[10.5 * i, offcenter, z_bot - 0.5],
            axis="Z",
            operation="cut",
            targets=[body_name],
        )


def build(eho: float = 22.5, pt: float = 3.0, offcenter: float = 0.0) -> list[dict[str, Any]]:
    b = SolidCraftBuilder()
    b.add_param("eho", eho, "mm", "Effector hole offset")
    b.add_param("pt", pt, "mm", "Plate thickness")
    b.add_param("offcenter", offcenter, "mm", "Hotend mount Y offset")

    build_effector_plate_body(
        b,
        eho=eho,
        pt=pt,
        offcenter=offcenter,
        cuts=True,
        holes=True,
        z_bot=0.0,
        body_name="plate",
    )
    b.assign_appearance(["plate"], "printed_black")
    return b.steps
