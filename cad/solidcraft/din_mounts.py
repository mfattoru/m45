"""SolidCraft printable DIN-rail mounts for electronics using din_clip_heat_insert."""

from __future__ import annotations

from typing import Any

from cad.solidcraft.backpack import BACK_T
from cad.solidcraft.common import SolidCraftBuilder

# din_clip_heat_insert.step (spring_din_clip_heat_insert v3) interface:
# Local clip: X in [0, 60], Y in [-9, 9], Z in [0, 7.5]; DIN center X = 30.21;
# M3 heat-insert bores at (5.0, 0.0) and (56.0, 0.0) -> -25.21 / +25.79 from rail centerline.
DIN_CLIP_OFFSETS_X = (-25.21, 25.79)
DIN_CLIP_WIDTH_Y = 18.0
DIN_CLIP_Z_FLAT = BACK_T + 12.1  # z_s of clip flat mounting face when hooked on TS35 flange

# Shared mount placement metadata (mount-local XY -> backpack Left-face (x_left, z_asm), Z=0 at z_s=16.1)
MOUNT_SPECS: dict[str, dict[str, Any]] = {
    "lrs200": {"cx": -50.0, "cz": 182.5, "plate_t": 5.0, "rail_dx": -15.0, "clip_ys": (-50.0, 50.0)},
    "pmt200": {"cx": 60.0, "cz": 211.5, "plate_t": 5.0, "rail_dx": 5.0, "clip_ys": (-55.0, 20.0)},
    "octopus": {"cx": 0.0, "cz": 350.0, "plate_t": 4.0, "rail_dxs": (-65.0, 65.0), "clip_ys": (-30.0, 30.0)},
    "rpi4": {"cx": -64.0, "cz": 446.0, "plate_t": 4.0, "rail_dx": -1.0, "clip_ys": (-12.0, 12.0)},
    "ws7040": {"cx": 40.0, "cz": 520.0, "plate_t": 4.0, "boss_h": 2.5, "rail_dx": 25.0, "clip_ys": (-10.0, 32.0)},
    "cpap_driver": {"cx": 65.0, "cz": 444.0, "plate_t": 4.0, "rail_dx": 0.0, "clip_ys": (-10.0, 10.0)},
}


def clip_coords_for(mount_key: str) -> list[tuple[float, float]]:
    """Return list of (x_left, z_asm) DIN clip centers in Left-face coordinates for a mount."""
    spec = MOUNT_SPECS[mount_key]
    dxs = spec["rail_dxs"] if "rail_dxs" in spec else (spec["rail_dx"],)
    return [(spec["cx"] + dx, spec["cz"] + cy) for dx in dxs for cy in spec["clip_ys"]]


def _cut_din_clip_holes(
    b: SolidCraftBuilder,
    target: str,
    rail_dxs: tuple[float, ...],
    clip_ys: tuple[float, ...],
    plate_t: float,
) -> None:
    """Cut M3 countersunk clearance holes (flush on Z=plate_t) for din_clip_heat_insert."""
    for dx in rail_dxs:
        for cy in clip_ys:
            for hx in DIN_CLIP_OFFSETS_X:
                px = dx + hx
                b.cylinder(
                    diameter=3.4,
                    height=plate_t + 1.0,
                    base=[px, cy, -0.5],
                    axis="Z",
                    operation="cut",
                    targets=[target],
                )
                b.cone(
                    diameter=3.4,
                    top_diameter=6.4,
                    height=1.6,
                    base=[px, cy, plate_t - 1.5],
                    axis="Z",
                    operation="cut",
                    targets=[target],
                )


def _cut_bottom_counterbores(
    b: SolidCraftBuilder,
    target: str,
    coords: list[tuple[float, float]],
    hole_d: float,
    cbore_d: float,
    cbore_depth: float,
    plate_t: float,
) -> None:
    """Cut underside-inserted screw holes with counterbores at Z=0 so screw tips stay <= 3 mm above plate."""
    for px, py in coords:
        b.cylinder(
            diameter=hole_d,
            height=plate_t + 1.0,
            base=[px, py, -0.5],
            axis="Z",
            operation="cut",
            targets=[target],
        )
        b.cylinder(
            diameter=cbore_d,
            height=cbore_depth + 0.5,
            base=[px, py, -0.5],
            axis="Z",
            operation="cut",
            targets=[target],
        )


def _add_standoffs(
    b: SolidCraftBuilder,
    target: str,
    coords: list[tuple[float, float]],
    plate_t: float,
    boss_d: float,
    boss_h: float,
    bore_d: float,
    bore_depth: float,
) -> None:
    """Join raised cylindrical standoffs on Z=plate_t and cut heat-set insert or clearance bores."""
    for px, py in coords:
        b.cylinder(
            diameter=boss_d,
            height=boss_h,
            base=[px, py, plate_t],
            axis="Z",
            operation="join",
            targets=[target],
        )
        b.cylinder(
            diameter=bore_d,
            height=bore_depth + 0.5,
            base=[px, py, plate_t + boss_h - bore_depth],
            axis="Z",
            operation="cut",
            targets=[target],
        )


def _cut_rects(
    b: SolidCraftBuilder,
    target: str,
    windows: list[tuple[float, float, float, float]],
    plate_t: float,
) -> None:
    """Cut rectangular through-windows (x0, y0, x1, y1) for weight relief and airflow."""
    for x0, y0, x1, y1 in windows:
        b.box(
            x1 - x0,
            y1 - y0,
            plate_t + 1.0,
            corner=[x0, y0, -0.5],
            operation="cut",
            targets=[target],
        )


def build_lrs200() -> list[dict[str, Any]]:
    """Build low-profile DIN mount for MeanWell LRS-200-24 using 2x din_clip_heat_insert."""
    b = SolidCraftBuilder()
    name = "din_mount_lrs200"
    spec = MOUNT_SPECS["lrs200"]
    pt = spec["plate_t"]

    # Base H-frame plate: X in [-48, 33] (81 mm), Y in [-83, 83] (166 mm), Z in [0, 5]
    b.box(81.0, 166.0, pt, corner=[-48.0, -83.0, 0.0], operation="new", body_name=name)
    _cut_rects(b, name, [(-34.0, -36.0, 19.0, 36.0)], pt)

    # 4x M3 countersunk holes for 2x din_clip_heat_insert at y = +/-50 (clear of LRS M4 at +/-75)
    _cut_din_clip_holes(b, name, (spec["rail_dx"],), spec["clip_ys"], pt)

    # 4x M4 bottom-counterbored holes (2.5 mm web -> M4x5 BHCS protrudes <= 2.5 mm into PSU)
    _cut_bottom_counterbores(
        b,
        name,
        [(-25.0, -75.0), (25.0, -75.0), (-25.0, 75.0), (25.0, 75.0)],
        hole_d=4.4,
        cbore_d=8.2,
        cbore_depth=2.5,
        plate_t=pt,
    )

    b.assign_appearance([name], "printed_black")
    return b.steps


def build_pmt200() -> list[dict[str, Any]]:
    """Build DIN mount for Delta PMT-36V200W2BR using 2x din_clip_heat_insert."""
    b = SolidCraftBuilder()
    name = "din_mount_pmt200"
    spec = MOUNT_SPECS["pmt200"]
    pt = spec["plate_t"]

    # Base plate: X in [-42, 42] (84 mm, fits inside 97 mm PSU), Y in [-83, 83] (166 mm), Z in [0, 5]
    b.box(84.0, 166.0, pt, corner=[-42.0, -83.0, 0.0], operation="new", body_name=name)
    # 3.0 mm anti-rotation end-lips cradling PMT chassis Y = +/-79.5 ends (Z in [5, 8])
    for y0 in (-83.0, 79.8):
        b.box(50.0, 3.2, 3.0, corner=[-25.0, y0, pt], operation="join", targets=[name])

    # Center weight-relief + BD1_1 bridge-rectifier clearance window (BD1_1 sits in X=[13.7, 36], Y=[-4.6, -1.0])
    _cut_rects(b, name, [(-6.0, -34.0, 36.0, 5.0)], pt)

    # 4x M3 countersunk holes for 2x din_clip_heat_insert at y = -55, +20
    _cut_din_clip_holes(b, name, (spec["rail_dx"],), spec["clip_ys"], pt)

    # 2x M3 bottom-counterbored holes matching PMT P150W_CHASSIS (-22.5, 16.5) & (55.5, 16.5) rotated +90 deg Z
    _cut_bottom_counterbores(
        b,
        name,
        [(-16.5, -22.5), (-16.5, 55.5)],
        hole_d=3.4,
        cbore_d=7.0,
        cbore_depth=2.5,
        plate_t=pt,
    )

    b.assign_appearance([name], "printed_black")
    return b.steps


def build_octopus() -> list[dict[str, Any]]:
    """Build dual-rail DIN carrier for BTT Octopus Pro using 4x din_clip_heat_insert."""
    b = SolidCraftBuilder()
    name = "din_mount_octopus"
    spec = MOUNT_SPECS["octopus"]
    pt = spec["plate_t"]

    # Open frame spanning both DIN rails: X in [-98, 98] (196 mm), Y in [-53, 53] (106 mm), Z in [0, 4]
    b.box(196.0, 106.0, pt, corner=[-98.0, -53.0, 0.0], operation="new", body_name=name)
    _cut_rects(
        b,
        name,
        [
            (-32.0, -39.0, 32.0, 39.0),
            (-82.0, -17.0, -48.0, 17.0),
            (48.0, -17.0, 82.0, 17.0),
        ],
        pt,
    )

    # 8x M3 countersunk holes for 4x din_clip_heat_insert (2 on left rail, 2 on right rail)
    _cut_din_clip_holes(b, name, spec["rail_dxs"], spec["clip_ys"], pt)

    # 4x M3 heat-insert standoffs (150 x 90 mm pitch, 6 mm tall -> Z=10 mm clears -4.8 mm underside pins)
    _add_standoffs(
        b,
        name,
        [(-75.0, -45.0), (75.0, -45.0), (-75.0, 45.0), (75.0, 45.0)],
        plate_t=pt,
        boss_d=8.5,
        boss_h=6.0,
        bore_d=4.6,
        bore_depth=5.5,
    )

    b.assign_appearance([name], "printed_black")
    return b.steps


def build_rpi4() -> list[dict[str, Any]]:
    """Build DIN tray for Raspberry Pi 4 Model B using 2x din_clip_heat_insert."""
    b = SolidCraftBuilder()
    name = "din_mount_rpi4"
    spec = MOUNT_SPECS["rpi4"]
    pt = spec["plate_t"]

    # Base tray: X in [-46, 42] (88 mm), Y in [-30, 30] (60 mm), Z in [0, 4]
    b.box(88.0, 60.0, pt, corner=[-46.0, -30.0, 0.0], operation="new", body_name=name)

    # 4x M3 countersunk holes for 2x din_clip_heat_insert at y = +/-12 (clear of RPi4 standoffs at +/-24.5)
    _cut_din_clip_holes(b, name, (spec["rail_dx"],), spec["clip_ys"], pt)

    # 4x M2.5 heat-insert standoffs matching RPi4 STEP holes (-39.0/+19.0 x +/-24.5, 5 mm tall -> Z=9 mm)
    _add_standoffs(
        b,
        name,
        [(-39.0, -24.5), (19.0, -24.5), (-39.0, 24.5), (19.0, 24.5)],
        plate_t=pt,
        boss_d=6.5,
        boss_h=5.0,
        bore_d=3.6,
        bore_depth=4.5,
    )

    b.assign_appearance([name], "printed_black")
    return b.steps


def build_ws7040() -> list[dict[str, Any]]:
    """Build DIN bracket for 10WS7040 CPAP blower using 2x din_clip_heat_insert."""
    b = SolidCraftBuilder()
    name = "din_mount_ws7040"
    spec = MOUNT_SPECS["ws7040"]
    pt = spec["plate_t"]
    bh = spec["boss_h"]

    # Base plate: X in [-34, 59] (93 mm), Y in [-36, 41] (77 mm), Z in [0, 4]
    b.box(93.0, 77.0, pt, corner=[-34.0, -36.0, 0.0], operation="new", body_name=name)
    # Center motor hub airflow/clearance cutout (clear of clip screws at x=-0.21, y=-10)
    b.cylinder(diameter=18.0, height=pt + 1.0, base=[0.0, 6.0, -0.5], axis="Z", operation="cut", targets=[name])

    # 4x M3 countersunk holes for 2x din_clip_heat_insert at y = -10, +32
    _cut_din_clip_holes(b, name, (spec["rail_dx"],), spec["clip_ys"], pt)

    # 3x M4 heat-insert bosses (R=28.4 mm 120-deg BC matching 10WS7040.step rotated Rx(90)@Ry(90))
    _add_standoffs(
        b,
        name,
        [(0.0, -28.4), (-24.6, 14.2), (24.6, 14.2)],
        plate_t=pt,
        boss_d=10.0,
        boss_h=bh,
        bore_d=5.6,
        bore_depth=5.5,
    )

    b.assign_appearance([name], "printed_black")
    return b.steps


def build_cpap_driver() -> list[dict[str, Any]]:
    """Build DIN standoff cradle for CPAP driver enclosure using 2x din_clip_heat_insert."""
    b = SolidCraftBuilder()
    name = "din_mount_cpap_driver"
    spec = MOUNT_SPECS["cpap_driver"]
    pt = spec["plate_t"]

    # Base plate: X in [-33, 33] (66 mm), Y in [-30, 30] (60 mm), Z in [0, 4]
    b.box(66.0, 60.0, pt, corner=[-33.0, -30.0, 0.0], operation="new", body_name=name)
    # 3.0 mm perimeter cradle rails along +X corners (clear of clip screws at y=+/-10), -Y, +Y; -X open for clip tab
    b.box(3.0, 11.0, 3.0, corner=[22.3, -30.0, pt], operation="join", targets=[name])
    b.box(3.0, 11.0, 3.0, corner=[22.3, 19.0, pt], operation="join", targets=[name])
    b.box(47.3, 3.0, 3.0, corner=[-22.0, -30.0, pt], operation="join", targets=[name])
    b.box(47.3, 3.0, 3.0, corner=[-22.0, 27.0, pt], operation="join", targets=[name])

    # 4x M3 countersunk holes for 2x din_clip_heat_insert at y = +/-10 (clear of +/-23.15 enclosure bores)
    _cut_din_clip_holes(b, name, (spec["rail_dx"],), spec["clip_ys"], pt)

    # 4x M2.2 bottom-counterbored holes matching CPAP driver enclosure corner lid screws (+/-18.15, +/-23.15)
    _cut_bottom_counterbores(
        b,
        name,
        [(-18.15, -23.15), (18.15, -23.15), (-18.15, 23.15), (18.15, 23.15)],
        hole_d=2.6,
        cbore_d=5.0,
        cbore_depth=2.0,
        plate_t=pt,
    )

    b.assign_appearance([name], "printed_black")
    return b.steps
