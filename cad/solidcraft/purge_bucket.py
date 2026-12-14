"""SolidCraft model for magnetic drop-in purge bucket (attaches to left bed corner cover)."""

from __future__ import annotations

from typing import Any

from cad.solidcraft.bed_corner_cover import left_purge_geometry
from cad.solidcraft.common import SolidCraftBuilder


def build(
    sl: float = 270.0,
    thickness: float = 3.0,
    floor: float = 4.0,
    magnet_d: float = 6.0,
    magnet_h: float = 3.0,
) -> list[dict[str, Any]]:
    """Build removable purge bucket with 2x bottom-loaded 6x3 mm magnet pockets."""
    geom = left_purge_geometry(sl=sl, thickness=thickness)
    bucket_h = geom["bucket_h"]

    b = SolidCraftBuilder()
    b.add_param("sl", sl, "mm", "Horizontal 2040 beam length")
    b.add_param("bucket_h", bucket_h, "mm", "Purge bucket total height")
    b.add_param("floor_t", floor, "mm", "Bucket floor thickness above plinth")
    b.add_param("magnet_d", magnet_d, "mm", "Retention magnet diameter")
    b.add_param("magnet_h", magnet_h, "mm", "Retention magnet height")

    sk_out = b.create_sketch("XY", name="sk_purge_bucket_outer")
    b.sketch_polygon(geom["bucket_outer_poly"], closed=True)
    b.finish_sketch()
    b.extrude(sk_out, distance=bucket_h, operation="new", body_name="purge_bucket")

    sk_in = b.create_sketch("XY", offset=floor, name="sk_purge_bucket_inner")
    b.sketch_polygon(geom["bucket_inner_poly"], closed=True)
    b.finish_sketch()
    b.extrude(sk_in, distance=bucket_h + 2.0, operation="cut", targets=["purge_bucket"])

    # 2x bottom-loaded press-fit 6x3 mm magnet pockets aligned with left cover plinth
    for mx, my in geom["magnet_centers"]:
        b.cylinder(
            diameter=magnet_d + 0.15,
            height=magnet_h + 0.2,
            base=[mx, my, -0.1],
            axis="Z",
            operation="cut",
            targets=["purge_bucket"],
        )

    b.assign_appearance(["purge_bucket"], "printed_black")
    return b.steps
