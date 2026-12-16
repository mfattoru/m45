# M45 Printed Parts Guide


## Printed Parts BOM

- Lower vertex from `vertex.scad` (3)
- Upper vertex from `vertex.scad` (3)
- Lower motor mount from `motor_mount_lower.scad` (3)
- Upper motor mount from `motor_mount_upper.scad` (3)
- Carriage from `carriage.scad` (3)
- Carriage belt cover from `belt_cover.scad` (3)
- Ball cup end from out-of-tree `ballcupend.scad` (12)
- `foot_sleeve` M5 crush limiter from `cad/solidcraft/foot_sleeve.py` (3)
- Modular Left-side Flat-Twin backpack from `cad/solidcraft/backpack.py`:
  - `backpack_bottom` (1, `226 × 116 × 200 mm`, prints standing on bottom end cap; integrated 50 mm spacer, AdamsTech AC inlet + 2× keystone pockets)
  - `backpack_mid` (1, `226 × 200 × 66 mm`, prints flat on backplate)
  - `backpack_top` (1, `226 × 116 × 200 mm`, prints standing on top end cap; integrated 50 mm spacer + top `Ø23` CPAP port)
  - `backpack_cover_bottom` (1, `226 × 200 × 4 mm`)
  - `backpack_cover_mid` (1, `226 × 200 × 4 mm`, with `6015` fan mount)
  - `backpack_cover_top` (1, `226 × 200 × 4 mm`, with WS7040 intake grille)
- 3-piece interlocking bottom cover & under-beam cable duct from `cad/solidcraft/bottom_cover.py`:
  - `bottom_cover_sector` (2, `~250 × 134 × 8 mm`, prints flat on bottom face with ribs facing up, zero supports)
  - `bottom_cover_backpack` (1, `~250 × 134 × 9 mm`, prints flat on bottom face with wire slot & M3 insert bosses facing up, zero supports)
  - `bottom_cable_duct` (1, `80 × 153 × 20 mm`, prints flat on bottom floor with U-channel walls facing up)
- Semitruck Prime + Noncannonical (HGX v1) extruder & 6-rod hexapod top motor mount (`cad/solidcraft/semitruck_*.py`):
  - `semitruck_noncannonical_bottom` (1), `semitruck_noncannonical_top` (1), `semitruck_noncannonical_insert` (1), `semitruck_noncannonical_insert_cover` (1) — print inserts at `0.1 mm` layer height, `100%` infill, creep-resistant non-PLA material (PET/ABS/ASA/PC); minor supports on housing bolt/nut pockets
  - `semitruck_wormwheel_hgxv1` (1) — **PET (not PETG)** recommended (grease-compatible), `0.14 mm` layer height, `100%` infill, **random seams**
  - `semitruck_telescope_housing` (1), `semitruck_telescope_insert` (4), `semitruck_telescope_stabilizer` (1)
  - `semitruck_ujoint_center` (2), `semitruck_ujoint_arm` (1), `semitruck_ujoint_big` (1), `semitruck_ujoint_motorend` (1), `semitruck_ujoint_3mmend` (1)
  - `semitruck_prime_hub` (1, `~121 × 105 × 24 mm`, prints upside-down flat on motor face `Z=0` with 45° gable arches, zero supports; centered on bed `(0, 0)`)
  - `semitruck_prime_foot_l` (3), `semitruck_prime_foot_r` (3) (`44 × 28 × 20 mm` chamfered pyramidal buttresses, print flat on `Z=0`, zero supports)

Effector parts pending release are missing from the above list.
Likewise are a number of cosmetic and quality-of-life parts for
mounting wiring and electronics, CPAP blower, etc.

Ball cup ends are available from
<https://github.com/richfelker/delta-ballcup>.

Semitruck extruder (optional) is available from
<https://github.com/richfelker/semitruck>.


## General Concepts

All structural and motion system parts should be printed with
sufficiently many perimeters to ensure all screw-clamped faces consist
entirely of perimeters (no infill zone). With 0.5 mm extrusion line
width, 4 or more perimeters are recommended. Infill density is not
critical, but 25-30% is recommended.

All parts are oriented as intended for printing when rendered and
exported from OpenSCAD. Printing orientation is important so that Z
reproducibility and bed flatness do not affect dimensions relevant to
frame or motion system squareness or mechanical function. In
particular, the vertices are intended to print on a corner tilted at a
45° angle. Attempting to print them flat will result in sockets that
do not fit the 2040 extrusions correctly and will break the
self-squaring property of the frame if this is merely "fixed in
postprocessing". If bed adhesion is a problem due to the small contact
surface, a brim or support structure can be used.

Design dimensions reflect actual intended dimensions of the printed
part; they do not include fudge factors for shrinkage, etc. If
printing with a material that will undergo any significant shrinking,
or that will be annealed after printing, compensation for this should
be calibrated in the slicer and tested before printing large parts.

Print material should be rigid, non-creeping, and capable of handling
the temperatures it will be exposed to. With the motors in the BOM
running at 48V, motor mounts should be expected to handle at least
60°C in open air, higher if enclosed. The rest of the frame and motion
components should only see ambient/enclosure temperature.


## Specific Ball Cup Requirements

The ball cup ends for the delta arms MUST NOT be printed in abrasive
materials. No glass or carbon fiber fills. They pivot on precision
machined aluminum balls, and if they are abrasive, they will quickly
ruin the balls.

For smooth operation, it is recommended to print them with 0.1 mm
layer height.

For maximum rigidity, it is recommended to use 100% rectilinear infill
in alternating directions and just 2 perimeters, rather than using a
larger number of perimeters to make the part solid.


## OpenSCAD Usage

Until there are packaged releases with prebuilt STL files, parts need
to be exported using OpenSCAD for printing. `vertex.scad` can be used
to obtain both the upper and lower versions by selecting the
positional variant in the customizer tab of the OpenSCAD user
interface. The other files are all individual parts.
