# Changelog

All notable changes to the M45 AWD delta printer project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

---

## [Unreleased]

#### Added
- 3-piece interlocking bottom enclosure cover & under-beam wire duct ([`cad/solidcraft/bottom_cover.py`](../cad/solidcraft/bottom_cover.py)): `bottom_cover_sector` (`2×`), `bottom_cover_backpack` (`1×`, with chamfered `36×24 mm` wire exit slot + `2×` M3 insert bosses), and `bottom_cable_duct` (`1×`, routing under the Left `2040` beam into `backpack_bottom`'s `36×16 mm` bottom service slot with `7 mm` table clearance above feet).
- Printable DIN-rail adapter mounts ([`cad/solidcraft/din_mounts.py`](../cad/solidcraft/din_mounts.py)) bolted to `14×` [`External Cad Parts/din_clip_heat_insert.step`](../External%20Cad%20Parts/din_clip_heat_insert.step) clips (`51.0 mm` M3 pitch, `z_s = 16.1 mm` datum): `din_mount_lrs200`, `din_mount_pmt200`, `din_mount_octopus`, `din_mount_rpi4`, `din_mount_ws7040`, and `din_mount_cpap_driver`.
- Extracted `External Cad Parts/PMT-xxV200W2Bx_assy_asm.stp` from archive.

#### Changed
- Replaced all dummy backpack electronics boxes in [`cad/solidcraft/assembly.py`](../cad/solidcraft/assembly.py) with real CAD STEP files (`lrs 200 24.step`, `PMT-xxV200W2Bx_assy_asm.stp`, `SSR.step` with native metal DIN mount, `Octopus_Pro - beta.stp`, `Raspberry Pi 4 Model B.STEP`, `10WS7040.step`, and `CPAP driver enclosure.step`).
- Replaced `lrs 200 24.step`'s Voron `LRS PSU Bracket` + `PSU_Stabilizer` with low-profile `din_mount_lrs200` + `2× din_clip_heat_insert`, keeping `14.9 mm` cover clearance and avoiding backplate interference.
- Updated [`cad/solidcraft/backpack.py`](../cad/solidcraft/backpack.py) layout coordinates (`SSR` above AC inlet, `PMT-200`, `CPAP driver`, `WS7040`) and aligned `backpack_top` `Ø23 mm` CPAP exit collar (`x = 62.4 mm`, `z_s = 35.6 mm`) directly with `10WS7040.step`'s outlet nozzle.
- Redesigned electronics backpack (`cad/solidcraft/backpack.py`, `assembly.py`) to move dual `580 mm` TS35×7.5 DIN rails (`x = ±65 mm`) inside the shell cavity and integrate monolithic tapered `50 mm` 2040 spacers (`196 mm` vertex-clearing nose, `6× M5` frame mounts, `45°` gussets) directly into `backpack_bottom` and `backpack_top` (`226×116×200 mm` standing print orientation, `SECTION_H = 200 mm`).
- Added Voron AdamsTech / JR-101-1F combo AC inlet+switch snap-in cutout (right wall) and `2×` Voron snap-in keystone pockets for USB + RJ45 Ethernet (left wall) on `backpack_bottom` (from `External Cad Parts/keystone and ac outlet skirts.step`), shifting PSUs/Octopus/RPi/WS7040 cleanly up the internal DIN rails.

#### Removed
- Removed separate `backpack_din_bracket` parts and external triple-DIN-rail standoffs.
- Removed `vertex_accent_inlay` plates and front spine accent pockets from `vertex_lower` / `vertex_upper` and `m45_assembly`.

### 2026-12-14 — SolidCraft CAD & M45-270/9mm Upgrade (`e2faaa4`, `604fca2`)

#### Added
- Full parametric SolidCraft CAD recreation in `cad/solidcraft/` covering frame, motion, effector, bed mounting, deck covers, and full assembly (`assembly.py`).
- CLI build script [`cad/build.py`](../cad/build.py) and prebuilt `.sc`, `.step`, `.stl`, and `.png` snapshot outputs under `cad/out/`.
- TDD B-rep verification suite [`cad/tests/test_cad.py`](../cad/tests/test_cad.py) validating timeline errors, closed manifold B-reps, body counts, bounding boxes (±0.25 mm), and part volumes.
- Custom SolidCraft parts:
  - `kinematic_bed_mount`: 3-point Maxwell kinematic bed mount with Ø3×20 mm dowel pins and Ø8×3 mm retention magnet.
  - `bed_corner_cover` and `bed_corner_cover_left`: printable deck corner shrouds with retaining lip, gentle-slope shroud, Ø10 mm M5 counterbores, and left-side 37.6×8.4 mm nozzle brush tray + Ø6×3 mm magnetic purge bay.
  - `purge_bucket`: removable 5-sided drop-in purge bucket with 2× Ø6×3 mm bottom-loaded magnets.
  - `vertex_accent_inlay`: snap-in beveled accent plates for vertex front spine pockets.
  - `rod_end`: SolidCraft recreation of `ballcupend.scad` (`ao=10 mm`).
- Reference CAD files in `External Cad Parts/` (`bed final v1.1.step`, `Mellow All Metal NF-Crazy-Volcano v17.step`, `ballcupend.scad`, `3x_motor_mount_lower_thicker.stl`, `3x_motor_mount_upper_thicker.stl`, `FLSUN T1 Max - Shorter waste wollection box.stl`).
- Project documentation: [`PLAN.md`](../PLAN.md), [`docs/README.md`](README.md), [`docs/CHANGELOG.md`](CHANGELOG.md), and renders [`delta 1.png`](delta%201.png) and [`delta 2.png`](delta%202.png).

#### Changed
- Scaled frame from 550 mm vertical / 250 mm horizontal to **600 mm vertical / 270 mm horizontal** 2040 T-slot extrusions (`d=355.09 mm`).
- Upgraded linear rails from 450 mm to **500 mm MGN12C**.
- Upgraded drivetrain from 6 mm (1100 mm) to **9 mm GT2 belts (1200 mm × 3)** with matching 16T pulleys, 20T toothed idlers, and 24 mm shaft NEMA17 motors.
- Replaced MF148ZZ flanged bearings with **6× 695ZZ (5×13×4) double-shear bearings** (3 upper + 3 lower).
- Extended diagonal arms to **300 mm center-to-center** (280 mm Ø6×4 mm CF tubes with `ao=10 mm` rod ends, replacing 246 mm tubes).
- Updated carriage belt coupling screws from 12 mm to **16 mm M2.5 button head screws**.
- Upgraded bed from 250 mm × 4 mm borosilicate glass to **270 mm × 8 mm bed** (`bed final v1.1`) on kinematic dowel-pin + M3 DIN 1587 acorn nut mounts, with 260–270 mm kapton heater and 270 mm spring steel plate.
- Extended 15 mm ID CPAP hoses from 500 mm to **550 mm** (2×).
- Added styled 45° chamfers, recessed pockets, flank grooves, bridge V-grooves, and truss cutouts across vertices and motor mounts.
- Updated `.gitignore` to ignore CAD `*.lock` files.

---

## Historical OpenSCAD Milestones

### 2025-10-08 – 2025-10-12 — Printed Parts Guide & Vertex Customizer (`dac3889`..`e3f62b9`)
- Added [`PRINTING.md`](../PRINTING.md) covering print orientation, perimeters/infill, thermal limits, and non-abrasive ball-cup requirements.
- Added OpenSCAD customizer parameters to `frame/vertex.scad` to select upper/lower position and print orientation (`45°` corner).
- Added effector `barbell.scad` mockup and cleaned up `motion/carriage.scad`.
- Corrected carriage belt coupling screw length in [`BOM.md`](../BOM.md).

### 2025-09-22 – 2025-09-30 — Full OpenSCAD Assembly & Public Release Docs (`a658083`..`0f43598`)
- Added top-level `m45.scad` full printer assembly with motor mounts, carriages, barbells, and motor mockups.
- Added and updated initial public release [`BOM.md`](../BOM.md) and [`README.md`](../README.md).

### 2025-06-24 — Effector Skirt & Vertex Refactor (`e2d509d`..`6109c75`)
- Added effector cooling `skirt.scad` and made front area cooling vents optional (`open_front`, `area_cooling_vents`).
- Refactored and simplified `frame/vertex.scad`.

### 2025-04-21 – 2025-05-06 — Initial OpenSCAD Motion & Frame Components (`2a2e305`..`330e32d`)
- Initial versions of `motor_mount_upper.scad`, `motor_mount_lower.scad`, `carriage.scad`, `belt_cover.scad`, `belt_path.scad`, and `vertex.scad`.
- Factored shared `belt_path.scad` mockup; fixed GT2 belt pitch line differential (PLD) alignment at carriage and motor mounts.
- Improved double-shear bearing engagement on upper motor mount and switched lower motor mount to 695ZZ flange-replacement bearings.
- Fixed carriage interference with ball cups at steep arm angles and improved barbell alignment ridge printability.
