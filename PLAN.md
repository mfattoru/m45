# M45 Delta 3D Printer — SolidCraft CAD Recreation Plan

## Overview
This plan recreates all OpenSCAD designs in the `m45` repository as native parametric SolidCraft CAD models (`.sc`), universal B-rep `.step` files, and `.stl` meshes, built and verified via `solidcraft-cli`.

## Architecture
```
cad/
├── solidcraft/
│   ├── __init__.py
│   ├── common.py              # Mat4 transforms, SolidCraftBuilder, tdcyl, hexagons, extrusion_slot, CLI runner
│   ├── belt_cover.py          # motion/belt_cover.scad
│   ├── barbell.py             # effector/barbell.scad
│   ├── plate.py               # effector/plate.scad
│   ├── lower_plate.py         # effector/lower_plate.scad (lower_plate + lower_plate_insert)
│   ├── tension_tool.py        # motion/tension_tool.scad (pusher_c)
│   ├── carriage.py            # motion/carriage.scad
│   ├── motor_mount_upper.py   # motion/motor_mount_upper.scad
│   ├── motor_mount_lower.py   # motion/motor_mount_lower.scad
│   ├── vertex.py              # frame/vertex.scad (lower & upper variants)
│   ├── skirt.py               # effector/skirt.scad
│   ├── kinematic_bed_mount.py # Maxwell 3-point kinematic bed mount
│   ├── rod_end.py             # Printed delta arm ball-cup rod end
│   ├── bed_corner_cover.py    # Printable corner deck cover with retaining lip & left purge station
│   ├── purge_bucket.py        # Magnetic removable left-side purge bucket
│   └── assembly.py            # m45.scad full printer assembly
├── build.py                   # CLI builder outputting .json, .sc, .step, .stl, .png
├── tests/
│   └── test_cad.py            # TDD B-rep verification suite (closure, timeline, bbox, volume)
└── out/                       # Generated artifacts (scripts/, sc/, step/, stl/, snapshots/)
```

## Parts & Parameters
| Part | Source `.scad` | Key Parameters |
|---|---|---|
| `belt_cover` | `motion/belt_cover.scad` | `pld=0.254` |
| `barbell` | `effector/barbell.scad` | `ball_d=9.525`, `span=50` |
| `plate` | `effector/plate.scad` | `eho=22.5`, `pt=3.0`, `offcenter=0` |
| `lower_plate`, `lower_plate_insert` | `effector/lower_plate.scad` | `eho=24`, `lpt=3.0`, `ipt=1.6` |
| `tension_tool` | `motion/tension_tool.scad` | `pusher_c` print orientation |
| `carriage` | `motion/carriage.scad` | `th=0.75`, `bt=1.38`, `pld=0.254`, `belt_width=9`, `print_orientation` |
| `motor_mount_upper` | `motion/motor_mount_upper.scad` | `nteeth=16`, `motor_offset=-3.2`, `belt_width=9`, `styled=True` (45° chamfers, bridge V-grooves, truss cutout), `print_orientation` |
| `motor_mount_lower` | `motion/motor_mount_lower.scad` | `belt_width=9`, `nteeth=16`, `upper_h=31`, `lower_h=16`, `motor_standoff=4.0`, `695ZZ` (`Ø13`), `styled=True` (spine chamfer, 45° flange tapers) |
| `vertex_lower`, `vertex_upper` | `frame/vertex.scad` | `position`, `belt_width=9` (upper), `styled=True` (corner flats, 45° rim chamfers, recessed pockets, flank grooves, cbore bevels), `print_orientation`, `sc=0.025`, `cc=0.6`, `hd1=5.3`, `hd2=10.6` |
| `vertex_accent_inlay` | — | Printable snap-in accent plate for `vertex` front spine pockets (`15.4×25.4×1.5`, 45° beveled perimeter) |
| `skirt` | `effector/skirt.scad` | `eho=24`, `pt=3.2`, `lower=3`, `foot_length=5`, `out_angle=30`, `heat_shield`, `open_front`, `area_cooling_vents` |
| `kinematic_bed_mount` | — | `pin_d=3.0`, `pin_len=20.0`, `pin_spacing=5.5`, `screw_d=5.3`, `cbore_d=10.2`, `height=10.0`, `with_magnet=True` (`Ø8×3`), `styled=True` |
| `rod_end` | `ballcupend.scad` | `od=15.6`, `bd=9.58`, `sd=11`, `ad=6.15`, `ao=10`, `sl=20`, `cso=-5`, `lca=55` |
| `bed_corner_cover`, `bed_corner_cover_left` | — | `sl=270`, `thickness=3.0`, `r_inner=128.0`, `screw_d=5.3`, `lip_height=22.5`, `bed_gap=3.0` (`r_lip_in=138.0`), `lip_top_w=3.0`, `r_slope_out=162.0` (gentle-slope shroud + Ø10 M5 counterbores), `styled=True`; perpendicular KBM end faces (`s_start=26.3`, `0.3 mm` clearance); left variant adds nozzle brush tray (`37.6×8.4`), `Ø6×3` magnetic plinth & pocketed purge bucket bay |
| `purge_bucket` | — | Removable drop-in full-corner-deck purge bucket (~36.5 ml interior capacity, `2 mm` walls, `4 mm` floor, `18 mm` tall) with 2x symmetric `Ø6×3` bottom-loaded magnets |
| `m45_assembly` | `m45.scad` | `h=600`, `d=355.09`, `bd=270`, `sl=270`, `arm_length=300`, `eho=24`, `belt_width=9`, `bed final v1.1.step`, `Mellow All Metal NF-Crazy-Volcano v17.step`, kinematic mounts + Ø8×3 magnets, corner covers (2x standard + 1x left w/ brush & Ø6×3 magnetic purge bucket), vertex accent inlays, rod ends, 695ZZ bearings & 16T/20T pulleys |

## Verification Strategy (TDD)
1. Write failing dimensional & B-rep tests in `cad/tests/test_cad.py` for each part before implementing it.
2. Build with `solidcraft-cli run --validation each_feature --param-check strict`.
3. Validate with `solidcraft-cli eval` (zero timeline errors, closed manifold B-rep, expected `body_count`, bounding box within ±0.2 mm, expected volume).
4. Visually inspect `solidcraft-cli snapshot` PNGs for every part and the full assembly.
