"""SolidCraft model for effector/barbell.scad."""

from __future__ import annotations

from typing import Any

from cad.solidcraft.common import SolidCraftBuilder


def build(ball_d: float = 3.0 / 8.0 * 25.4, span: float = 50.0) -> list[dict[str, Any]]:
    b = SolidCraftBuilder()
    b.add_param("ball_d", ball_d, "mm", "3/8 inch precision ball diameter")
    b.add_param("span", span, "mm", "Center-to-center ball distance")

    # Central intersection: cube([34.3, 16, 7.1], center=true) & rotate([0,90,0]) cylinder(d=11, h=100, center=true)
    b.box(34.3, 16.0, 7.1, center=[0.0, 0.0, 0.0], operation="new", body_name="barbell")
    b.cylinder(
        diameter=11.0,
        height=100.0,
        base=[-50.0, 0.0, 0.0],
        axis="X",
        operation="intersect",
        targets=["barbell"],
    )

    # Lower-back cutout: translate([0,-3.95,-2.15]) translate([-50,0,0]) mirror([0,1,0]) mirror([0,0,1]) cube(100)
    # Cuts x in [-50, 50], y in [-103.95, -3.95], z in [-102.15, -2.15]
    b.box(
        100.0,
        100.0,
        100.0,
        corner=[-50.0, -103.95, -102.15],
        operation="cut",
        targets=["barbell"],
    )

    # End shafts & balls (join first so holes cut cleanly if needed, though holes are at x=+-12)
    for sign in (-1.0, 1.0):
        b.cylinder(
            diameter=4.75,
            height=10.0,
            base=[17.0 * sign, 0.0, 0.0],
            axis=[sign, 0.0, 0.0],
            operation="join",
            targets=["barbell"],
        )
        b.sphere(
            diameter=ball_d,
            center=[(span / 2.0) * sign, 0.0, 0.0],
            operation="join",
            targets=["barbell"],
        )

    # Mounting screw counterbored holes at x = +-12
    for sign in (-1.0, 1.0):
        b.cylinder(
            diameter=3.5,
            height=100.0,
            base=[12.0 * sign, 0.0, -50.0],
            axis="Z",
            operation="cut",
            targets=["barbell"],
        )
        b.cylinder(
            diameter=6.31,
            height=100.0,
            base=[12.0 * sign, 0.0, -1.445],
            axis="Z",
            operation="cut",
            targets=["barbell"],
        )

    b.assign_appearance(["barbell"], "steel_bright")
    return b.steps
