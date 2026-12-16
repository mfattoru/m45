#!/usr/bin/env python3
"""Build all M45 SolidCraft CAD designs (.sc, .step, .stl, snapshots)."""

from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path
from typing import Callable

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cad.solidcraft.common import run_solidcraft, snapshot_solidcraft  # noqa: E402

OUT_DIR = REPO_ROOT / "cad" / "out"

PART_SPECS: dict[str, tuple[str, str, dict]] = {
    "belt_cover": ("cad.solidcraft.belt_cover", "build", {}),
    "barbell": ("cad.solidcraft.barbell", "build", {}),
    "plate": ("cad.solidcraft.plate", "build", {}),
    "lower_plate": ("cad.solidcraft.lower_plate", "build_lower_plate", {}),
    "lower_plate_insert": ("cad.solidcraft.lower_plate", "build_lower_plate_insert", {}),
    "tension_tool": ("cad.solidcraft.tension_tool", "build", {}),
    "carriage": ("cad.solidcraft.carriage", "build", {}),
    "motor_mount_upper": ("cad.solidcraft.motor_mount_upper", "build", {}),
    "motor_mount_lower": ("cad.solidcraft.motor_mount_lower", "build", {}),
    "vertex_lower": ("cad.solidcraft.vertex", "build", {"position": "lower"}),
    "vertex_upper": ("cad.solidcraft.vertex", "build", {"position": "upper"}),
    "skirt": ("cad.solidcraft.skirt", "build", {}),
    "kinematic_bed_mount": ("cad.solidcraft.kinematic_bed_mount", "build", {}),
    "rod_end": ("cad.solidcraft.rod_end", "build", {}),
    "bed_corner_cover": ("cad.solidcraft.bed_corner_cover", "build", {}),
    "bed_corner_cover_left": ("cad.solidcraft.bed_corner_cover", "build", {"with_purge_station": True}),
    "purge_bucket": ("cad.solidcraft.purge_bucket", "build", {}),
    "foot_sleeve": ("cad.solidcraft.foot_sleeve", "build", {}),
    "backpack_bottom": ("cad.solidcraft.backpack", "build_bottom", {}),
    "backpack_mid": ("cad.solidcraft.backpack", "build_mid", {}),
    "backpack_top": ("cad.solidcraft.backpack", "build_top", {}),
    "backpack_cover_bottom": ("cad.solidcraft.backpack", "build_cover_bottom", {}),
    "backpack_cover_mid": ("cad.solidcraft.backpack", "build_cover_mid", {}),
    "backpack_cover_top": ("cad.solidcraft.backpack", "build_cover_top", {}),
    "cpap_muffler_intake": ("cad.solidcraft.cpap_muffler", "build_intake_muffler", {}),
    "cpap_muffler_exhaust": ("cad.solidcraft.cpap_muffler", "build_exhaust_muffler", {}),
    "muffler_cradle": ("cad.solidcraft.cpap_muffler", "build_muffler_cradle", {}),
    "ws7040_acoustic_mount": ("cad.solidcraft.cpap_muffler", "build_ws7040_acoustic_mount", {}),
    "cpap_backpack_bottom": ("cad.solidcraft.cpap_backpack", "build_bottom", {}),
    "cpap_backpack_mid": ("cad.solidcraft.cpap_backpack", "build_mid", {}),
    "cpap_backpack_top": ("cad.solidcraft.cpap_backpack", "build_top", {}),
    "cpap_backpack_cover_bottom": ("cad.solidcraft.cpap_backpack", "build_cover_bottom", {}),
    "cpap_backpack_cover_mid": ("cad.solidcraft.cpap_backpack", "build_cover_mid", {}),
    "cpap_backpack_cover_top": ("cad.solidcraft.cpap_backpack", "build_cover_top", {}),
    "din_mount_lrs200": ("cad.solidcraft.din_mounts", "build_lrs200", {}),
    "din_mount_pmt200": ("cad.solidcraft.din_mounts", "build_pmt200", {}),
    "din_mount_octopus": ("cad.solidcraft.din_mounts", "build_octopus", {}),
    "din_mount_rpi4": ("cad.solidcraft.din_mounts", "build_rpi4", {}),
    "din_mount_ws7040": ("cad.solidcraft.din_mounts", "build_ws7040", {}),
    "din_mount_cpap_driver": ("cad.solidcraft.din_mounts", "build_cpap_driver", {}),
    "bottom_cover_sector": ("cad.solidcraft.bottom_cover", "build_sector", {}),
    "bottom_cover_backpack": ("cad.solidcraft.bottom_cover", "build_backpack_sector", {}),
    "bottom_cable_duct": ("cad.solidcraft.bottom_cover", "build_cable_duct", {}),
    "semitruck_telescope_housing": ("cad.solidcraft.semitruck_telescope", "build_housing", {}),
    "semitruck_telescope_insert": ("cad.solidcraft.semitruck_telescope", "build_insert", {}),
    "semitruck_telescope_stabilizer": ("cad.solidcraft.semitruck_telescope", "build_stabilizer", {}),
    "semitruck_ujoint_center": ("cad.solidcraft.semitruck_ujoint", "build_center", {}),
    "semitruck_ujoint_arm": ("cad.solidcraft.semitruck_ujoint", "build_arm", {"sw": 6.0}),
    "semitruck_ujoint_big": ("cad.solidcraft.semitruck_ujoint", "build_arm", {"sw": 10.0}),
    "semitruck_ujoint_motorend": ("cad.solidcraft.semitruck_ujoint", "build_end", {"d_cut": True, "shaft_depth": 100.0, "shaft_diameter": 5.05}),
    "semitruck_ujoint_3mmend": ("cad.solidcraft.semitruck_ujoint", "build_end", {"d_cut": False, "shaft_depth": 8.0, "shaft_diameter": 3.0}),
    "semitruck_noncannonical_bottom": ("cad.solidcraft.semitruck_noncannonical", "build_bottom", {}),
    "semitruck_noncannonical_top": ("cad.solidcraft.semitruck_noncannonical", "build_top", {}),
    "semitruck_noncannonical_insert": ("cad.solidcraft.semitruck_noncannonical", "build_insert", {}),
    "semitruck_noncannonical_insert_cover": ("cad.solidcraft.semitruck_noncannonical", "build_insert_cover", {}),
    "semitruck_wormwheel_hgxv1": ("cad.solidcraft.semitruck_wormwheel", "build", {}),
    "semitruck_prime_hub": ("cad.solidcraft.semitruck_prime_hexapod", "build_hub", {}),
    "semitruck_prime_foot_l": ("cad.solidcraft.semitruck_prime_hexapod", "build_foot", {"mirror": True}),
    "semitruck_prime_foot_r": ("cad.solidcraft.semitruck_prime_hexapod", "build_foot", {"mirror": False}),
    "m45_assembly": ("cad.solidcraft.assembly", "build", {}),
}


def build_part(name: str, with_stl: bool = True, with_snapshot: bool = False) -> Path:
    if name not in PART_SPECS:
        raise KeyError(f"Unknown part {name!r}; available: {', '.join(PART_SPECS)}")

    mod_name, fn_name, kwargs = PART_SPECS[name]
    mod = importlib.import_module(mod_name)
    steps = getattr(mod, fn_name)(**kwargs)
    script_path = OUT_DIR / "scripts" / f"{name}.json"
    sc_path = OUT_DIR / "sc" / f"{name}.sc"
    step_path = OUT_DIR / "step" / f"{name}.step"
    stl_path = (OUT_DIR / "stl" / f"{name}.stl") if (with_stl and name != "m45_assembly") else None

    run_solidcraft(
        steps,
        save_sc=sc_path,
        export_step=step_path,
        export_stl=stl_path,
        script_out=script_path,
    )
    if with_snapshot:
        snapshot_solidcraft(sc_path, OUT_DIR / "snapshots" / f"{name}.png")
    return sc_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Build M45 SolidCraft CAD parts.")
    parser.add_argument("--part", action="append", help="Part name to build (repeatable)")
    parser.add_argument("--all", action="store_true", help="Build all parts + assembly")
    parser.add_argument("--no-stl", action="store_true", help="Skip STL export")
    parser.add_argument("--snapshots", action="store_true", help="Render PNG snapshots")
    args = parser.parse_args()

    targets = list(PART_SPECS.keys()) if (args.all or not args.part) else args.part
    for name in targets:
        print(f"Building {name}...", flush=True)
        sc = build_part(name, with_stl=not args.no_stl, with_snapshot=args.snapshots)
        print(f"  -> {sc.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
