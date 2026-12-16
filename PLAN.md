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
│   ├── foot_sleeve.py         # M5 crush-limiter sleeve for direct-mount Voron amp feet
│   ├── backpack.py            # Modular 3-section Flat-Twin rear spine electronics backpack + covers
│   ├── cpap_muffler.py        # Dual CPAP muffler subassemblies (200mm intake + 150mm exhaust), muffler cradles, WS7040 acoustic mount
│   ├── cpap_backpack.py       # Modular 3-section Right-side 116 mm deep CPAP+muffler backpack + acoustic covers
│   ├── din_mounts.py          # Printable DIN-rail adapter mounts for din_clip_heat_insert.step
│   ├── bottom_cover.py        # 3-piece interlocking bottom cover + under-beam cable duct to backpack
│   ├── semitruck_telescope.py # Semitruck Prime telescoping coupler (housing, insert, stabilizer)
│   ├── semitruck_ujoint.py    # Semitruck Prime double-Cardan U-joint parts (center, arm, big, motorend, 3mmend)
│   ├── semitruck_noncannonical.py # Semitruck Noncannonical (HGX v1) toolhead extruder housing & inserts
│   ├── semitruck_wormwheel.py # Semitruck Noncannonical 36T 0.5m 2-start throated helical worm wheel
│   ├── semitruck_prime_hexapod.py # M45 6-rod hexapod top motor mount (hub + L/R 2040 feet for 6mm CF rods)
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
| `vertex_lower`, `vertex_upper` | `frame/vertex.scad` | `position`, `belt_width=9` (upper), `styled=True` (corner flats, 45° rim chamfers, flank grooves, cbore bevels), `print_orientation`, `sc=0.025`, `cc=0.6`, `hd1=5.3`, `hd2=10.6` |
| `skirt` | `effector/skirt.scad` | `eho=24`, `pt=3.2`, `lower=3`, `foot_length=5`, `out_angle=30`, `heat_shield`, `open_front`, `area_cooling_vents` |
| `kinematic_bed_mount` | — | `pin_d=3.0`, `pin_len=20.0`, `pin_spacing=5.5`, `screw_d=5.3`, `cbore_d=10.2`, `height=10.0`, `with_magnet=True` (`Ø8×3`), `styled=True` |
| `rod_end` | `ballcupend.scad` | `od=15.6`, `bd=9.58`, `sd=11`, `ad=6.15`, `ao=10`, `sl=20`, `cso=-5`, `lca=55` |
| `bed_corner_cover`, `bed_corner_cover_left` | — | `sl=270`, `thickness=3.0`, `r_inner=128.0`, `screw_d=5.3`, `lip_height=22.5`, `bed_gap=3.0` (`r_lip_in=138.0`), `lip_top_w=3.0`, `r_slope_out=162.0` (gentle-slope shroud + Ø10 M5 counterbores), `styled=True`; perpendicular KBM end faces (`s_start=26.3`, `0.3 mm` clearance); left variant adds nozzle brush tray (`37.6×8.4`), `Ø6×3` magnetic plinth & pocketed purge bucket bay |
| `purge_bucket` | — | Removable drop-in full-corner-deck purge bucket (~36.5 ml interior capacity, `2 mm` walls, `4 mm` floor, `18 mm` tall) with 2x symmetric `Ø6×3` bottom-loaded magnets |
| `foot_sleeve` | — | M5 crush-limiter sleeve (`OD=10.3`, `ID=5.3`, `h=5.0 mm`) for direct-mount `Ø30×20 mm` Voron amp feet in `vertex_lower` |
| `backpack_bottom` | — | `230×128×203 mm` standing-print lower shell (`6 mm` walls/back, `78 mm` shell depth, `50 mm` tapered `2040` spacer, `6× M5` frame bolts, `2× M5` DIN inserts, 6-bolt cover bosses, alignment tenons), hidden front-backplate bed & lower-stepper wire ports + integrated `50 mm` bed cable bridge w/ zip-tie slots, Voron AdamsTech / JR-101-1F AC inlet+switch cutout (right wall), and `2×` Voron snap-in keystone pockets for USB + Ethernet (left wall) |
| `backpack_mid` | — | `230×200×78 mm` flat-back mid shell (`6 mm` walls/back, `4×` flush M5 DIN-rail mounts, 6-bolt cover bosses, interlocking end mortises; solid side walls) |
| `backpack_top` | — | `230×128×203 mm` standing-print upper shell (`6 mm` walls/back, `78 mm` shell depth, `50 mm` tapered `2040` spacer, `6× M5` frame bolts, `2× M5` DIN inserts, 6-bolt cover bosses, alignment tenons), top `Ø16` umbilical exit port, and hidden front-backplate upper-stepper/endstop wire ports |
| `backpack_cover_bottom` | — | `230×200×5 mm` hex-vented 6-bolt rear cover for `backpack_bottom` with quiet `8015` 24V fan mount over PSUs/SSR |
| `backpack_cover_mid` | — | `230×200×5 mm` hex-vented 6-bolt rear cover with quiet `8015` 24V fan mount over Octopus Pro |
| `backpack_cover_top` | — | `230×200×5 mm` hex-vented 6-bolt rear cover with quiet `6015` 24V fan mount over RPi4 |
| `cpap_muffler_intake` | `External Cad Parts/Muffler` | Assembled `200 mm` intake muffler (`38 mm` inlet + `200 mm` body + `22 mm` outlet, `Ø98×284 mm`) |
| `cpap_muffler_exhaust` | `External Cad Parts/Muffler` | Assembled `150 mm` exhaust muffler (`22 mm` inlet + `150 mm` body + `22 mm` outlet, `Ø98×289 mm`) |
| `muffler_cradle` | — | Printable backplate-mounted `Ø84 mm` saddle clamp (`98×14×64 mm`, `2× M4` backplate mounts + `2× M3` strap/zip-tie ears) centering muffler at `z_s=61 mm` |
| `ws7040_acoustic_mount` | — | Printable vibration/foam-clearance backplate mount for `10WS7040` blower (`96×86×20 mm`, `4× M4` backplate mounts + `R=28.4 mm` 120° M4 heat-insert bosses, aligns outlet straight `+Z` at `z_s=61 mm`) |
| `cpap_backpack_bottom` | — | Right-side (`120°`) `230×166×203 mm` standing-print lower CPAP shell (`6 mm` walls/back, `116 mm` shell depth, `50 mm` tapered `2040` spacer, `6× M5` frame bolts, 6-bolt cover bosses, alignment tenons), backplate M4 bosses for CPAP driver & WS7040 mount, and hidden front-backplate wire port |
| `cpap_backpack_mid` | — | Right-side `230×200×116 mm` flat-back mid CPAP shell (`6 mm` walls/back, M4 backplate muffler cradle mounts, 6-bolt cover bosses, interlocking end mortises) |
| `cpap_backpack_top` | — | Right-side `230×166×203 mm` standing-print upper CPAP shell (`6 mm` walls/back, `116 mm` shell depth, `50 mm` tapered `2040` spacer, `6× M5` frame bolts, 6-bolt cover bosses, alignment tenons), top `Ø23` exhaust CPAP hose port centered on exhaust muffler outlet (`X=+54, z_s=61`), and upper muffler cradle mounts |
| `cpap_backpack_cover_bottom` | — | `230×200×5 mm` solid acoustic-containment 6-bolt rear cover for `cpap_backpack_bottom` |
| `cpap_backpack_cover_mid` | — | `230×200×5 mm` solid acoustic-containment 6-bolt rear cover for `cpap_backpack_mid` |
| `cpap_backpack_cover_top` | — | `230×200×5 mm` 6-bolt rear cover for `cpap_backpack_top` with upper intake hex grille over intake muffler (`X=-54`) |
| `din_mount_lrs200` | — | Low-profile `81×166×5 mm` H-frame DIN mount for MeanWell LRS-200-24 (`2× din_clip_heat_insert`, `4× M4` counterbored ≤2.5 mm thread engagement) |
| `din_mount_pmt200` | — | `84×166×8 mm` DIN mount for Delta PMT-36V200W2BR (`2× din_clip_heat_insert`, `2× M3` counterbored + anti-rotation end lips + rectifier cutout) |
| `din_mount_octopus` | — | Dual-rail `196×106×10 mm` open DIN carrier for BTT Octopus Pro (`4× din_clip_heat_insert`, `150×90 mm` M3 heat-insert standoffs) |
| `din_mount_rpi4` | — | `88×60×9 mm` DIN tray for Raspberry Pi 4B (`2× din_clip_heat_insert`, `58×49 mm` M2.5 heat-insert standoffs) |
| `din_mount_ws7040` | — | `93×77×6.5 mm` DIN bracket for `10WS7040` blower (`2× din_clip_heat_insert`, `R=28.4 mm` 120° M4 heat-insert bosses, aligns outlet straight `+Z`) |
| `din_mount_cpap_driver` | — | `66×60×7 mm` DIN standoff cradle for `CPAP driver enclosure` (`2× din_clip_heat_insert`, `3 mm` perimeter rails + M2.5 through-bores) |
| `bottom_cover_sector` | — | `~250×134×8 mm` (`4 mm` plate + `4 mm` ribs) 120° bottom enclosure sector with 45° beveled miter seams (`0.2 mm` gap), `2×` counterbored M5 mounts into bottom `2040` (`Z=-4..0`) |
| `bottom_cover_backpack` | — | Backpack-side `120°` bottom cover sector with chamfered `36×24 mm` wire exit slot, `2×` internal M3×5×4 insert bosses, and `2×` M5 duct-clamping through-bores |
| `bottom_cable_duct` | — | `80×153×20 mm` removable under-beam U-channel (`36×11/15 mm` internal passage, `7 mm` table clearance above feet) routing wires from `bottom_cover_backpack` under `2040` beam into `backpack_bottom` `36×16 mm` bottom slot via `2 mm` locating collar (`2× M3×8` + `2× M5×12`) |
| `semitruck_telescope_housing`, `semitruck_telescope_insert`, `semitruck_telescope_stabilizer` | `telescope.scad` | Semitruck Prime telescoping square-tube coupler (`6×6` inner CF inside `10×10` outer CF, 4× `603ZZ` bearings, `tighter=0.0`, `tighter2=0.0`) |
| `semitruck_ujoint_center`, `semitruck_ujoint_arm`, `semitruck_ujoint_big`, `semitruck_ujoint_motorend`, `semitruck_ujoint_3mmend` | `ujoint.scad` | Printed double-Cardan U-joints (`s=12`, `MR63` bearings, `6×6` / `10×10` CF sockets, 5 mm D-cut NEMA17 clamp, 3 mm worm shaft clamp) |
| `semitruck_noncannonical_bottom`, `semitruck_noncannonical_top`, `semitruck_noncannonical_insert`, `semitruck_noncannonical_insert_cover` | `noncannonical.scad` + `headcannon.scad` | HGX v1 direct-drive worm extruder housing & filament path insert (`wl=10.5`, `wbd=8`, `wbt=3.5`, `iba=28°`, `sa=-15°`, NF-Crazy top mount) |
| `semitruck_wormwheel_hgxv1` | `wormwheel-hgx.scad` + `wormwheel.scad` | 36T `0.5 mod` 2-start throated helical worm wheel (`Ø19.5×5 mm`, `wr=2.92`, HGX v1 drive pins) |
| `semitruck_prime_hub`, `semitruck_prime_foot_l`, `semitruck_prime_foot_r` | — | Faceted M45-style 6-rod hexapod top motor mount (`121 × 105 × 24 mm` 3-section truncated-triangle loft hub with central hex vault + 3× 45° gable arches centered on bed `(0, 0)`, plus `3×` L & `3×` R `44 × 28 × 20 mm` chamfered pyramidal `2040` foot blocks for `6× 153.5 mm` `Ø6×4 mm` CF strut tubes, `rise=131 mm`; home Cardan shaft tilts `~2.39°` to worm U-joint `(+0.59, -21.52, 178.49)`) |
| `m45_assembly` | `m45.scad` | `h=600`, `d=355.09`, `bd=270`, `sl=270`, `arm_length=290`, `eho=24`, `belt_width=9`, `bed final v1.1.step`, `Mellow All Metal NF-Crazy-Volcano v17.step`, kinematic mounts + Ø8×3 magnets, corner covers, rod ends, 695ZZ bearings & 16T/20T pulleys, Voron `Ø30×20` feet + `foot_sleeve`, Left-side `50 mm` integrated-spacer dual-internal-DIN-rail Flat-Twin backpack with real electronics STEP models (`LRS-200-24`, `PMT-36V200`, `SSR`, `Octopus_Pro`, `Raspberry Pi 4B`, `10WS7040`, `CPAP driver`), `din rail.step` (spliced 580 mm), `14× din_clip_heat_insert`, `6×` printable `din_mount_*` adapters, Semitruck Prime + Noncannonical extruder (`h_shaft=300`, `267/248 mm` CF tubes, Leadshine 42CM06, 6-rod `Ø6 mm` CF hexapod top mount), and interactive closed-loop Delta kinematics (`3× slider` + `12× ball` joints, telescoping extruder shaft `2× ball` + `1× slider`, grounded frame, `Carriage_0..2`, `Arm_0..2_0..1`, `Effector`) |

## Verification Strategy (TDD)
1. Write failing dimensional & B-rep tests in `cad/tests/test_cad.py` for each part before implementing it.
2. Build with `solidcraft-cli run --validation each_feature --param-check strict`.
3. Validate with `solidcraft-cli eval` (zero timeline errors, closed manifold B-rep, expected `body_count`, bounding box within ±0.2 mm, expected volume).
4. Visually inspect `solidcraft-cli snapshot` PNGs for every part and the full assembly.
