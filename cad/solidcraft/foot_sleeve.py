"""SolidCraft model for M5 crush-limiter sleeve for direct-mount Voron amp feet."""

from __future__ import annotations

from typing import Any

from cad.solidcraft.common import SolidCraftBuilder


def build(
    od: float = 10.3,
    id_hole: float = 5.3,
    height: float = 5.0,
    chamfer: float = 0.4,
) -> list[dict[str, Any]]:
    """Build an M5 crush-limiter sleeve sized for the vertex_lower outer counterbore."""
    b = SolidCraftBuilder()
    b.add_param("od", od, "mm", "Outer diameter fitting vertex_lower hd2=10.6 mm bore")
    b.add_param("id_hole", id_hole, "mm", "M5 screw clearance bore")
    b.add_param("height", height, "mm", "Sleeve height matching 5 mm vertex lip")
    b.add_param("chamfer", chamfer, "mm", "45-degree entry bevel")

    r_in = id_hole / 2.0
    r_out = od / 2.0
    c = min(chamfer, (r_out - r_in) / 3.0, height / 3.0)

    sk = b.create_sketch(
        plane={"origin": [0.0, 0.0, 0.0], "x_dir": [1.0, 0.0, 0.0], "y_dir": [0.0, 0.0, 1.0]},
        name="sk_foot_sleeve",
    )
    b.sketch_polygon(
        [
            [r_in + c, 0.0],
            [r_out - c, 0.0],
            [r_out, c],
            [r_out, height - c],
            [r_out - c, height],
            [r_in + c, height],
            [r_in, height - c],
            [r_in, c],
        ],
        closed=True,
    )
    b.finish_sketch()
    b.cmd("solid.revolve", sketch=sk, axis="Z", angle=360.0, operation="new", body_name="foot_sleeve")
    b.assign_appearance(["foot_sleeve"], "printed_black")
    return b.steps
