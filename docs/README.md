# M45 AWD Delta Printer — Documentation

M45 is an All-Wheel-Drive (AWD) linear-rail delta 3D printer featuring twin NEMA17 motors per tower, 9 mm GT2 belts with double-shear bearing support, a CNC aluminum + printed effector with CPAP part cooling, and a 270 mm heated bed on a 3-point Maxwell kinematic mount.

![M45 Delta Render 1](delta%201.png)

![M45 Delta Render 2](delta%202.png)

![M45 SolidCraft Assembly](../cad/out/snapshots/m45_assembly.png)

---

## Machine Specifications

| Subsystem | Specification |
|---|---|
| **Frame** | 2040 T-slot extrusions: 3× 600 mm vertical (M5-tapped ends) + 6× 270 mm horizontal (`d = 355.09 mm`) |
| **Linear Motion** | 3× 500 mm MGN12C rails (25 mm pitch M3 mounting) |
| **Drivetrain (AWD)** | 6× 42-34 0.8 A NEMA17 steppers (24 mm shaft), 3× 1200 mm × 9 mm GT2 belts |
| **Pulleys & Idlers** | 6× 16T GT2 pulleys (9 mm), 3× 20T GT2 toothed idlers (9 mm), 6× 695ZZ (5×13×4) double-shear bearings |
| **Diagonal Arms** | 290 mm center-to-center: 6× 270 mm Ø6×4 mm carbon fiber tubes + 12× printed `rod_end` (`ao = 10 mm`) + 6× SeeMeCNC barbells + 6× extension springs |
| **Effector & Hotend** | 3 mm CNC aluminum top `plate` & `lower_plate` (`eho = 24 mm`), `lower_plate_insert`, cooling `skirt`, Mellow NF-Crazy-Volcano (`VolcoMosq`) hotend + 9 mm Volcano extender, Delta 5V 2510 fan |
| **Part Cooling** | BTT Universal Turbo Kit (WS7040 24V blower + driver PCB), 1× 19 mm ID CPAP hose, 2× 550 mm × 15 mm ID CPAP hoses |
| **Bed & Mounting** | 270 mm × 8 mm bed (`bed final v1.1.step`) on 3× Maxwell `kinematic_bed_mount` (6× Ø3×20 mm steel dowel pins, 3× M3 DIN 1587 acorn nuts, 3× Ø8×3 mm magnets) |
| **Deck Covers & Purge** | 2× `bed_corner_cover` + 1× `bed_corner_cover_left` (37.6×8.4 mm nozzle brush tray + Ø6×3 mm magnetic plinth) + removable magnetic `purge_bucket` |
| **Feet & Electronics** | 3× Voron Ø30×20 mm rubber amp feet (`foot_sleeve` M5 crush limiters); Left-side 50 mm integrated-spacer dual-internal-DIN-rail Flat-Twin backpack (`2× 580 mm TS35×7.5` slotted `din rail.step` rails inside cavity at `x = ±65 mm`, `backpack_bottom/mid/top` + hex covers) housing LRS-200-24, PMT-36V200W2BR, Omron SSR, AdamsTech / JR-101-1F AC inlet, 2× Voron keystones (USB + Ethernet), BTT Octopus Pro, Raspberry Pi 4, and WS7040 CPAP |

---

## Repository Layout

```text
m45/
├── cad/
│   ├── solidcraft/          # Parametric Python SolidCraft CAD models + assembly.py
│   ├── build.py             # CLI builder outputting .json, .sc, .step, .stl, .png
│   ├── tests/test_cad.py    # TDD B-rep verification suite
│   └── out/                 # Pre-generated scripts/, sc/, step/, stl/, snapshots/
├── docs/
│   ├── README.md            # Project documentation (this file)
│   ├── CHANGELOG.md         # Version & design history
│   ├── delta 1.png          # Concept/assembly render 1
│   └── delta 2.png          # Concept/assembly render 2
├── External Cad Parts/      # Reference STEP/STL/SCAD files (bed, hotend, ballcupend, etc.)
├── frame/                   # Legacy OpenSCAD frame & effector mockup sources
├── motion/                  # Legacy OpenSCAD motion system sources
├── effector/                # Legacy OpenSCAD effector sources
├── m45.scad                 # Legacy OpenSCAD top-level assembly
├── BOM.md                   # Bill of Materials (draft)
├── PRINTING.md              # Printed parts guide & orientation/material rules
├── PLAN.md                  # SolidCraft CAD architecture & parameter plan
└── README.md                # Repository entry point
```

---

## CAD Parts Catalog

All 29 build targets defined in [`cad/build.py`](../cad/build.py):

| Part Target | SolidCraft Module | Legacy `.scad` Origin | Qty | Key Parameters |
|---|---|---|---|---|
| `belt_cover` | `cad.solidcraft.belt_cover` | `motion/belt_cover.scad` | 3 | `pld=0.254` |
| `barbell` | `cad.solidcraft.barbell` | `effector/barbell.scad` | 6 *(hw)* | `ball_d=9.525`, `span=50` |
| `plate` | `cad.solidcraft.plate` | `effector/plate.scad` | 1 *(CNC)* | `eho=22.5` (`24.0` in assembly), `pt=3.0`, `offcenter=0` |
| `lower_plate` | `cad.solidcraft.lower_plate` | `effector/lower_plate.scad` | 1 *(CNC)* | `eho=24`, `lpt=3.0` |
| `lower_plate_insert` | `cad.solidcraft.lower_plate` | `effector/lower_plate.scad` | 1 | `eho=24`, `ipt=1.6` |
| `tension_tool` | `cad.solidcraft.tension_tool` | `motion/tension_tool.scad` | 1–3 | `pusher_c` print orientation |
| `carriage` | `cad.solidcraft.carriage` | `motion/carriage.scad` | 3 | `th=0.75`, `bt=1.38`, `pld=0.254`, `belt_width=9`, `print_orientation` |
| `motor_mount_upper` | `cad.solidcraft.motor_mount_upper` | `motion/motor_mount_upper.scad` | 3 | `nteeth=16`, `motor_offset=-3.2`, `belt_width=9`, `styled=True`, `print_orientation` |
| `motor_mount_lower` | `cad.solidcraft.motor_mount_lower` | `motion/motor_mount_lower.scad` | 3 | `belt_width=9`, `nteeth=16`, `upper_h=31`, `lower_h=16`, `motor_standoff=4.0`, `695ZZ` (`Ø13`), `styled=True` |
| `vertex_lower` | `cad.solidcraft.vertex` | `frame/vertex.scad` | 3 | `position="lower"`, `styled=True`, `print_orientation`, `sc=0.025`, `cc=0.6`, `hd1=5.3`, `hd2=10.6` |
| `vertex_upper` | `cad.solidcraft.vertex` | `frame/vertex.scad` | 3 | `position="upper"`, `belt_width=9`, `styled=True`, `print_orientation` |
| `skirt` | `cad.solidcraft.skirt` | `effector/skirt.scad` | 1 | `eho=24`, `pt=3.2`, `lower=3`, `foot_length=5`, `out_angle=30`, `heat_shield`, `open_front`, `area_cooling_vents` |
| `kinematic_bed_mount` | `cad.solidcraft.kinematic_bed_mount` | *Custom* | 3 | `pin_d=3.0`, `pin_len=20.0`, `pin_spacing=5.5`, `screw_d=5.3`, `cbore_d=10.2`, `height=10.0`, `with_magnet=True` (`Ø8×3`), `styled=True` |
| `rod_end` | `cad.solidcraft.rod_end` | `External Cad Parts/ballcupend.scad` | 12 | `od=15.6`, `bd=9.58`, `sd=11`, `ad=6.15`, `ao=10`, `sl=20`, `cso=-5`, `lca=55` |
| `bed_corner_cover` | `cad.solidcraft.bed_corner_cover` | *Custom* | 2 | `sl=270`, `thickness=3.0`, `r_inner=128.0`, `screw_d=5.3`, `lip_height=22.5`, `bed_gap=3.0` (`r_lip_in=138.0`), `lip_top_w=3.0`, `r_slope_out=162.0`, `styled=True` |
| `bed_corner_cover_left` | `cad.solidcraft.bed_corner_cover` | *Custom* | 1 | Same as `bed_corner_cover` (`with_purge_station=True`) + `37.6×8.4` mm brush tray, `Ø6×3` magnetic plinth & purge bay |
| `purge_bucket` | `cad.solidcraft.purge_bucket` | *Custom* | 1 | 5-sided removable drop-in bucket (`2 mm` walls, `4 mm` floor, `18 mm` tall) with 2× `Ø6×3` mm magnets |
| `foot_sleeve` | `cad.solidcraft.foot_sleeve` | *Custom* | 3 | `od=10.3`, `id_hole=5.3`, `height=5.0`, `chamfer=0.4` (M5 crush limiter for `Ø30×20` Voron amp feet) |
| `backpack_bottom` | `cad.solidcraft.backpack` | *Custom* | 1 | `226×116×200 mm` standing-print lower shell with integrated `50 mm` tapered spacer (`196 mm` nose, `6× M5` frame bolts), Voron AdamsTech AC inlet+switch cutout, and `2×` Voron keystone pockets (USB + Ethernet) |
| `backpack_mid` | `cad.solidcraft.backpack` | *Custom* | 1 | `226×200×66 mm` flat-back mid shell (`4×` flush M5 DIN mounts, side wire slots) |
| `backpack_top` | `cad.solidcraft.backpack` | *Custom* | 1 | `226×116×200 mm` standing-print upper shell with integrated `50 mm` tapered spacer (`6× M5` frame bolts), top `Ø23` CPAP port, side wire slots |
| `backpack_cover_bottom` | `cad.solidcraft.backpack` | *Custom* | 1 | `226×200×4 mm` hex-vented rear cover (`backpack_bottom`) |
| `backpack_cover_mid` | `cad.solidcraft.backpack` | *Custom* | 1 | `226×200×4 mm` hex-vented rear cover with `6015` fan mount |
| `backpack_cover_top` | `cad.solidcraft.backpack` | *Custom* | 1 | `226×200×4 mm` hex-vented rear cover with WS7040 intake grille |
| `bottom_cover_sector` | `cad.solidcraft.bottom_cover` | *Custom* | 2 | `~250×134×8 mm` 120° solid bottom cover sector with 45° beveled miter seams & `2× M5` beam mounts |
| `bottom_cover_backpack` | `cad.solidcraft.bottom_cover` | *Custom* | 1 | Backpack-side `120°` bottom cover sector with `36×24 mm` chamfered wire slot, `2× M3` insert bosses, `2× M5` duct bores |
| `bottom_cable_duct` | `cad.solidcraft.bottom_cover` | *Custom* | 1 | `80×153×20 mm` under-beam cable duct to `backpack_bottom` `36×16 mm` bottom slot (`7 mm` ground clearance) |
| `m45_assembly` | `cad.solidcraft.assembly` | `m45.scad` | 1 | `h=600`, `d=355.09`, `bd=270`, `sl=270`, `arm_length=290`, `eho=24`, `belt_width=9` |

*(Note: `barbell` is machined aluminum hardware and `plate` / `lower_plate` are 3 mm CNC aluminum plates in the BOM; SolidCraft models are provided for assembly, clearance checks, and prototyping.)*

---

## Building & Verifying CAD Models

Prebuilt `.sc`, `.step`, `.stl`, and `.png` snapshot artifacts live in [`cad/out/`](../cad/out/). To rebuild locally with `solidcraft-cli`:

```bash
# Build all parts and full assembly (.sc, .step, .stl)
python3 cad/build.py --all

# Build specific part(s) (repeatable)
python3 cad/build.py --part vertex_lower --part vertex_upper

# Build all parts and render PNG snapshots
python3 cad/build.py --all --snapshots

# Skip STL export (faster B-rep / STEP-only iteration)
python3 cad/build.py --part m45_assembly --no-stl
```

Run the TDD B-rep verification suite (checks zero timeline errors, closed manifold B-reps, expected body counts, bounding boxes within ±0.25 mm, and volume bounds):

```bash
python3 -m unittest cad/tests/test_cad.py
```

---

## Related Documents

- [Changelog](CHANGELOG.md) — design milestones and commit history
- [Bill of Materials](../BOM.md) — frame, motion, effector, CPAP, bed, and fastener counts
- [Printed Parts Guide](../PRINTING.md) — print orientation, perimeter/infill, temperature, and ball-cup material rules (also covers SolidCraft-added printed parts: `kinematic_bed_mount`, `bed_corner_cover`, `bed_corner_cover_left`, `purge_bucket`, `rod_end`, `skirt`, `tension_tool`)
- [SolidCraft CAD Plan](../PLAN.md) — SolidCraft module layout, part parameters, and verification strategy
