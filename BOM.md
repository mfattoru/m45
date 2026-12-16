
## Bill of Materials - DRAFT

This document is a work in progress and is based on the current state
of the M45 public release. It does not match the earlier as-is STL
files. It may still contain known or unknown omissions. In particular,
the electronics/wiring is not covered, and general-purpose fastners
have not been counted.

This version of the BOM reflects the updated 600 mm vertical /
270 mm horizontal frame with the 270 mm bed (`bed final v1.1.step`)
and 290 mm center-to-center diagonal arms.


### Frame

- 600 mm 2040 T slot extrusions, ends M5-tapped (3)
- 270 mm 2040 T slot extrusions (6)

### Motion system

- 500 mm MGN12C rails (3)
- GT2 belts, 9mm (3 pieces, 1200 mm each)
- 16T GT2 pulleys for 9mm belt (6)
- 20T GT2 toothed idler for 9mm belt (3)
- 42-34 0.8A NEMA17 stepper motors, 24 mm shaft (6)
- 695ZZ (5x13x4) bearings (6) (3 upper + 3 lower double-shear; replaces MF148ZZ)
- Optical endstops (3) ("RAMPS 1.4" module, 33.12x10.13 mm board, 19 mm M3 hole spacing)
- SeeMeCNC aluminum delta joint barbells (6, sold as a set)
- Extension springs - 0.8 mm wire diameter, 6 mm OD, 25 mm length (6)
- 270 mm carbon fiber tubes, 6 mm OD, 4 mm ID (6) (for 290 mm center-to-center arm length with `ballcupend.scad` `ao=10`)
- Printed delta arm ball-cup rod ends (12)

### Effector

- 3 mm CNC aluminum effector top & lower plates (2)
- Delta 5V 2510 fan (1)
- VolcoMosq hotend (1)

### Part Cooling

- BTT Universal Turbo Kit (WS7040 24V centrifugal blower + driver PCB) (1) *(note: optional WS9290 upgrade supported externally if desired)*
- 19mm ID CPAP hose (1)
- 15mm ID CPAP hose (2, 550 mm each)

### Feet

- Voron rubber amplifier feet, Ø30×20 mm (3, direct-mounted to outer M5 tapped 2040 holes)
- Printed `foot_sleeve` M5 crush limiters (3)
- 30mm M5 socket head screws (3, through rubber foot + crush sleeve into 2040 column)
- M5 washers (3, inside rubber foot bore)

### Bed

- 270 mm diameter, 8 mm thickness bed (bed final v1.1) (1)
- 3 mm × 20 mm steel dowel pins for kinematic bed mounts (6)
- M3 DIN 1587 acorn/dome nuts for kinematic bed mounts (3)
- Round kapton heater, 24v, 260-270 mm diameter (1)
- Adhesive magnetic sheet and spring steel plate, 270 mm diameter (1)

### General fastners (copious quantities)

- 8mm M3 socket head screws
- 8mm M5 socket head screws
- 10mm M5 socket head screws
- M2.5 nuts
- M3 nuts
- M3 T nuts
- M5 T nuts
- M5 washers

### Special-purpose fastners

- 6mm M3 socket head screws (motors) (15)
- 6mm M3 button head screws (carriages to blocks) (12)
- 10mm M3 button head screws (bed mounting) (3)
- 14mm M3 screws (effector barbells) (6)
- 20mm M3 socket head screws (lower motor mounts) (9)
- 6mm M2.5 button head screws (VolcoMosq to effector plate) (2)
- 16mm M2.5 button head screws (carriage belt coupling) (21)
- 16mm M2.5 button head screws (hotend fan and frame) (4)

### Extruder (Semitruck Prime + Noncannonical HGX v1)

- Leadshine 42CM06 2.5A NEMA17 stepper motor (`42 × 42 × 48 mm`, 24 mm 5 mm D-shaft) (1)
- HGX v1 extruder parts set (hob + 3×15.8 mm shaft + needle bearing; separate hob from spur gear) (1)
- 0.5 module 2-start brass worm gear, `7 mm` OD × `12 mm` length (1)
- `3 mm` steel worm shaft, `35 mm` length (1)
- `6 × 6 mm` OD × `4 mm` round ID square carbon fiber tube, cut to **`267 mm`** (`h_shaft - 33`, for `h_shaft = 300 mm`) (1)
- `10 × 10 mm` OD × `8.5 × 8.5 mm` square ID carbon fiber tube, cut to **`248 mm`** (`h_shaft - 52`, for `h_shaft = 300 mm`) (1)
- `F3-8M` (`3 × 8 × 3.5 mm`) thrust bearings (4 — 2× worm, 2× hob/wormwheel)
- `MR63` (`3 × 6 × 2 mm`) radial bearings (10 — 8× U-joints, 2× idler)
- `603ZZ` (`3 × 9 × 5 mm`) bearings (4 — telescoping coupler)
- Extruder & U-joint fasteners:
  - M2.5 × 6 mm button head screws (4 — 2× NF-Crazy heatsink mount, 2× U-joint pinch clamps) + M2.5 nuts (2)
  - M2.5 × 25 mm screws (3) + M2.5 nuts (3) (Noncannonical housing)
  - M3 × 10 mm socket head screws (4 — Leadshine 42CM06 to `semitruck_prime_hub`, 5.5 mm flange / 4.5 mm motor engagement)
  - M3 × 10 mm button head screws (2) + M3 nuts (2) (idler cover)
- 6-rod hexapod top motor mount (`semitruck_prime_hub` + `3× semitruck_prime_foot_l` + `3× semitruck_prime_foot_r`):
  - `6×` carbon fiber tubes, `6 mm` OD × `4 mm` ID, cut to **`153.5 mm`** (`L_rod = 153.43 mm` epoxied/press-fit into `Ø6.15` sockets)
  - M5 × 10 mm socket head screws (12) + M5 T-nuts (12) (6 feet to top 2040 extrusions)

### Electronics and wiring

- BTT Octopus Pro mainboard (`160 × 100 mm`, 7+ stepper drivers for 6× AWD + extruder) (1)
- Raspberry Pi 4 host SBC (1)
- MeanWell LRS-200-24 24V 200W PSU (1, `215 × 115 × 30 mm`)
- Delta PMT-36V200W2BR 36V 200W PSU (1, `159 × 97 × 30 mm`)
- Omron G3NA SSR (1, `58 × 43 × 27 mm`, AC bed control)
- AdamsTech / JR-101-1F combo fused+switched IEC C14 AC inlet (1, Voron snap-in `47.2 × 26.4 mm` cutout in `backpack_bottom` right wall)
- Keystone snap-in couplers: 1× USB passthrough + 1× RJ45 Ethernet (2, Voron keystone pockets in `backpack_bottom` left wall)
- 6015 24V cooling fan (`50 mm` hole pitch, mounts on `backpack_cover_mid` over Octopus Pro) (1)
- Backpack & internal dual-DIN-rail mounting hardware:
  - 580 mm × 35 mm × 7.5 mm (TS35×7.5) slotted steel DIN rails (2, `din rail.step` spliced to 580 mm, internal at `x = ±65 mm`, flush inside backpack cavity)
  - Printed `din_clip_heat_insert` (`spring_din_clip_heat_insert v3`, 14) + `28×` M3×5×4 mm heat-set inserts + `28×` M3×8 countersunk screws
  - Printed `din_mount_*` adapters (`din_mount_lrs200`, `din_mount_pmt200`, `din_mount_octopus`, `din_mount_rpi4`, `din_mount_ws7040`, `din_mount_cpap_driver`; SSR uses its included metal DIN mount)
  - M3/M4 heat-set inserts for PCB/blower standoffs (`4×` M3 for Octopus, `4×` M2.5 for RPi 4, `3×` M4 for WS7040)
  - M5×10 / M5×12 socket head screws + M5 T-nuts (12, mounts integrated 50 mm spacers on `backpack_bottom` and `backpack_top` to Left horizontal 2040 beams)
  - M5×7×5 mm heat-set inserts + M5×10 screws (4, anchors ends of both internal DIN rails into integrated spacers)
  - M5×8 countersunk screws + M5 DIN-rail slide/T-nuts (8, flush rear tie-points on `backpack_bottom`, `backpack_mid`, `backpack_top`)
  - M3×5×4 mm heat-set inserts (12, corner cover bosses in shells)
  - M3×8 countersunk screws (12, outer covers to shells)
  - M4×6 / M3×6 / M2.5×6 screws (mounting electronics onto DIN-rail clips; *keep LRS-200-24 / PMT screw depth ≤ 3 mm into PSU chassis!*)
- Bottom cover & under-beam wire duct hardware:
  - M5×10 socket head screws + M5 T-nuts (6, mounts 3× bottom cover sectors to bottom 2040 beams)
  - M5×12 socket head screws + M5 T-nuts (2, clamps `bottom_cable_duct` + `bottom_cover_backpack` to Left 2040 beam)
  - M3×5×4 mm heat-set inserts (2, top bosses of `bottom_cover_backpack`)
  - M3×8 socket head screws (2, front mounting ears of `bottom_cable_duct`)
