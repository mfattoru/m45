"""SolidCraft CPAP muffler subassemblies (200mm intake + 150mm exhaust), muffler cradles, and WS7040 acoustic mount."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cad.solidcraft.common import Mat4, SolidCraftBuilder

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
MUFFLER_DIR = REPO_ROOT / "External Cad Parts" / "Muffler"
MUFFLER_BODY_150_STEP = MUFFLER_DIR / "bodies" / "cpap-muffler-main-body-150mm.step"
MUFFLER_BODY_200_STEP = MUFFLER_DIR / "bodies" / "cpap-muffler-main-body-200mm.step"
MUFFLER_INLET_22_STEP = MUFFLER_DIR / "inlets" / "cpap-muffler-inlet-22mm.step"
MUFFLER_INLET_38_STEP = MUFFLER_DIR / "inlets" / "cpap-muffler-inlet-38mm.step"
MUFFLER_OUTLET_22_STEP = MUFFLER_DIR / "outlets" / "cpap-muffler-outlet-22mm.step"
INTAKE_TUBE_90_STEP = MUFFLER_DIR / "cpap-intake-tube-90-degree.step"

MUFFLER_PIPE_OD = 84.0
MUFFLER_FLANGE_OD = 98.0
MUFFLER_CRADLE_Z_CENTER = 55.0  # centerline height above inner backplate (z_s = 6 + 55 = 61 mm)

# Backplate mounting hole offsets for muffler_cradle (X = +/-24 mm under pipe) and ws7040_acoustic_mount (+/-40, +/-35)
CRADLE_MOUNT_XS = (-24.0, 24.0)
WS7040_MOUNT_HOLES = [(-40.0, -35.0), (40.0, -35.0), (-40.0, 35.0), (40.0, 35.0)]


def build_intake_muffler() -> list[dict[str, Any]]:
    """Build 200 mm intake muffler subassembly: 38 mm inlet (+Z) + 200 mm body + 22 mm outlet (-Z).

    Local frame: centered at XY=(0, 0), Z in [-142, +142] (284 mm total, Ø98 mm flange OD).
    """
    b = SolidCraftBuilder()
    b.cmd(
        "file.insert_step",
        path=str(MUFFLER_BODY_200_STEP),
        name="intake_muffler_body",
        matrix=Mat4().flat16(),
        link=False,
    )
    b.cmd(
        "file.insert_step",
        path=str(MUFFLER_INLET_38_STEP),
        name="intake_muffler_inlet_38",
        matrix=Mat4().flat16(),
        link=False,
    )
    t_out = Mat4.translate(0.0, 0.0, -25.0) @ Mat4.rotate_x(180.0)
    b.cmd(
        "file.insert_step",
        path=str(MUFFLER_OUTLET_22_STEP),
        name="intake_muffler_outlet_22",
        matrix=t_out.flat16(),
        link=False,
    )
    b.assign_appearance(["main body"], "printed_black")
    b.assign_appearance(["in/outlet", "in/outlet (2)"], "printed_purple")
    return b.steps


def build_exhaust_muffler() -> list[dict[str, Any]]:
    """Build 150 mm exhaust muffler subassembly: 22 mm inlet (-Z) + 150 mm body + 22 mm outlet (+Z).

    Local frame: centered at XY=(0, 0), Z in [-172, +117] (289 mm total, Ø98 mm flange OD).
    """
    b = SolidCraftBuilder()
    b.cmd(
        "file.insert_step",
        path=str(MUFFLER_BODY_150_STEP),
        name="exhaust_muffler_body",
        matrix=Mat4().flat16(),
        link=False,
    )
    b.cmd(
        "file.insert_step",
        path=str(MUFFLER_OUTLET_22_STEP),
        name="exhaust_muffler_outlet_22",
        matrix=Mat4().flat16(),
        link=False,
    )
    t_in = Mat4.rotate_x(180.0) @ Mat4.translate(0.0, 0.0, -3.0)
    b.cmd(
        "file.insert_step",
        path=str(MUFFLER_INLET_22_STEP),
        name="exhaust_muffler_inlet_22",
        matrix=t_in.flat16(),
        link=False,
    )
    b.assign_appearance(["main body"], "printed_black")
    b.assign_appearance(["in/outlet", "in/outlet (2)"], "printed_green")
    return b.steps


def build_muffler_cradle() -> list[dict[str, Any]]:
    """Build printable backplate-mounted Ø84 mm muffler saddle cradle (96x14x65 mm).

    Print flat on Y-face or base Z=0: X in [-48, 48], Y in [-7, 7], Z in [0, 65].
    Centers Ø84 mm muffler pipe at Z = 55.0 mm above inner backplate (z_s = 61.0 mm).
    """
    b = SolidCraftBuilder()
    name = "muffler_cradle"
    b.add_param("pipe_od", MUFFLER_PIPE_OD, "mm", "Muffler main tube outer diameter")
    b.add_param("center_z", MUFFLER_CRADLE_Z_CENTER, "mm", "Muffler centerline height above inner backplate")

    # Unified saddle block: X in [-48, 48], Y in [-7, 7], Z in [0, 65]
    b.box(96.0, 14.0, 65.0, corner=[-48.0, -7.0, 0.0], operation="new", body_name=name)

    # Cut Ø84.4 mm horizontal bore for Ø84 mm muffler pipe (0.2 mm radial clearance)
    b.cylinder(
        diameter=MUFFLER_PIPE_OD + 0.4,
        height=16.0,
        base=[0.0, -8.0, MUFFLER_CRADLE_Z_CENTER],
        axis="Y",
        operation="cut",
        targets=[name],
    )
    # Open top slot above pipe centerline (Z in [55, 66], X in [-42.2, 42.2]) so muffler drops in cleanly
    b.box(84.4, 16.0, 12.0, corner=[-42.2, -8.0, MUFFLER_CRADLE_Z_CENTER], operation="cut", targets=[name])

    # 2x M4 counterbored backplate mounting holes at X = +/-24 mm (accessible from top bore before seating muffler)
    for mx in CRADLE_MOUNT_XS:
        b.cylinder(diameter=4.4, height=25.0, base=[mx, 0.0, -0.5], axis="Z", operation="cut", targets=[name])
        b.cylinder(diameter=8.2, height=20.0, base=[mx, 0.0, 6.0], axis="Z", operation="cut", targets=[name])

    # 2x zip-tie / Velcro strap retaining slots through upper cradle ears
    for sx in (-45.0, 45.0):
        b.box(2.6, 16.0, 5.5, corner=[sx - 1.3, -8.0, 55.0], operation="cut", targets=[name])

    b.assign_appearance([name], "printed_black")
    return b.steps


def build_ws7040_acoustic_mount() -> list[dict[str, Any]]:
    """Build vibration/foam-clearance backplate mount for 10WS7040 blower (96x86x20 mm).

    Local frame: X in [-48, 48], Y in [-43, 43], Z in [0, 20].
    6 mm base plate + 14 mm standoffs (total Z=20 -> WS7040 scroll centerline at z_s = 6 + 20 + 13 = 39 mm).
    Leaves 14 mm acoustic foam cavity behind blower motor hub.
    """
    b = SolidCraftBuilder()
    name = "ws7040_acoustic_mount"
    plate_t = 6.0
    boss_h = 14.0

    # Base plate: X in [-48, 48], Y in [-43, 43], Z in [0, 6]
    b.box(96.0, 86.0, plate_t, corner=[-48.0, -43.0, 0.0], operation="new", body_name=name)

    # Center weight/cooling cutout under motor hub
    b.cylinder(diameter=26.0, height=plate_t + 1.0, base=[0.0, 0.0, -0.5], axis="Z", operation="cut", targets=[name])

    # 4x M4 counterbored backplate mounting holes at (+/-40, +/-35)
    for hx, hy in WS7040_MOUNT_HOLES:
        b.cylinder(diameter=4.4, height=plate_t + 1.0, base=[hx, hy, -0.5], axis="Z", operation="cut", targets=[name])
        b.cylinder(diameter=8.2, height=3.2, base=[hx, hy, plate_t - 3.0], axis="Z", operation="cut", targets=[name])

    # 3x M4 heat-insert isolation bosses (R=28.4 mm 120-deg BC matching 10WS7040.step rotated Rx(90)@Ry(90))
    for bx, by in ((0.0, -28.4), (-24.6, 14.2), (24.6, 14.2)):
        b.cylinder(diameter=13.0, height=boss_h, base=[bx, by, plate_t], axis="Z", operation="join", targets=[name])
        b.cylinder(
            diameter=5.6,
            height=9.0,
            base=[bx, by, plate_t + boss_h - 8.5],
            axis="Z",
            operation="cut",
            targets=[name],
        )

    b.assign_appearance([name], "printed_black")
    return b.steps
