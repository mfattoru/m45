"""TDD verification suite for M45 SolidCraft CAD models."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cad.build import OUT_DIR, build_part  # noqa: E402
from cad.solidcraft.common import eval_solidcraft  # noqa: E402


class CadVerificationMixin:
    def verify_part(
        self,
        name: str,
        expected_bbox_min: tuple[float, float, float],
        expected_bbox_max: tuple[float, float, float],
        min_volume: float,
        max_volume: float,
        expected_bodies: int = 1,
        tol: float = 0.25,
    ) -> dict:
        sc_path = build_part(name, with_stl=True, with_snapshot=False)
        step_path = OUT_DIR / "step" / f"{name}.step"
        self.assertTrue(sc_path.exists() and sc_path.stat().st_size > 0, f"Missing {sc_path}")
        self.assertTrue(step_path.exists() and step_path.stat().st_size > 0, f"Missing {step_path}")

        ev = eval_solidcraft(sc_path)
        for feat in ev["timeline"]:
            self.assertIsNone(feat["error"], f"{name} feature {feat['name']} error: {feat['error']}")

        self.assertEqual(ev["body_count"], expected_bodies, f"{name} body count mismatch")
        for body in ev["bodies"]:
            self.assertTrue(body["closed"], f"{name} body {body['name']} is not closed")

        bmin = ev["bodies"][0]["bbox"]["min"]
        bmax = ev["bodies"][0]["bbox"]["max"]
        if expected_bodies > 1:
            bmin = [min(b["bbox"]["min"][i] for b in ev["bodies"]) for i in range(3)]
            bmax = [max(b["bbox"]["max"][i] for b in ev["bodies"]) for i in range(3)]

        for axis in range(3):
            self.assertAlmostEqual(
                bmin[axis],
                expected_bbox_min[axis],
                delta=tol,
                msg=f"{name} bbox.min[{axis}]={bmin[axis]} != {expected_bbox_min[axis]}",
            )
            self.assertAlmostEqual(
                bmax[axis],
                expected_bbox_max[axis],
                delta=tol,
                msg=f"{name} bbox.max[{axis}]={bmax[axis]} != {expected_bbox_max[axis]}",
            )

        vol = ev["total"]["volume_mm3"]
        self.assertGreater(vol, min_volume, f"{name} volume {vol} too small")
        self.assertLess(vol, max_volume, f"{name} volume {vol} too large")
        return ev


class TestSimpleParts(unittest.TestCase, CadVerificationMixin):
    def test_belt_cover(self) -> None:
        # 14x48x4.4 plate at [-2.9, -24, 0]..[11.1, 24, 4.4]
        self.verify_part(
            "belt_cover",
            expected_bbox_min=(-2.9, -24.0, 0.0),
            expected_bbox_max=(11.1, 24.0, 4.4),
            min_volume=2400.0,
            max_volume=2900.0,
        )

    def test_barbell(self) -> None:
        self.verify_part(
            "barbell",
            expected_bbox_min=(-29.7625, -5.5, -4.7625),
            expected_bbox_max=(29.7625, 5.5, 4.7625),
            min_volume=2500.0,
            max_volume=4200.0,
        )

    def test_plate(self) -> None:
        self.verify_part(
            "plate",
            expected_bbox_min=(-31.834, -27.5, 0.0),
            expected_bbox_max=(31.834, 28.173, 3.0),
            min_volume=4200.0,
            max_volume=5500.0,
        )

    def test_lower_plate(self) -> None:
        self.verify_part(
            "lower_plate",
            expected_bbox_min=(-33.133, -29.0, -3.0),
            expected_bbox_max=(33.133, 28.923, 0.0),
            min_volume=1800.0,
            max_volume=3800.0,
        )

    def test_lower_plate_insert(self) -> None:
        self.verify_part(
            "lower_plate_insert",
            expected_bbox_min=(-33.133, -29.0, -1.6),
            expected_bbox_max=(33.133, 28.923, 8.0),
            min_volume=2500.0,
            max_volume=4500.0,
        )

    def test_kinematic_bed_mount(self) -> None:
        self.verify_part(
            "kinematic_bed_mount",
            expected_bbox_min=(-26.0, -10.0, 0.0),
            expected_bbox_max=(26.0, 13.0, 10.0),
            min_volume=5500.0,
            max_volume=9500.0,
        )

    def test_rod_end(self) -> None:
        self.verify_part(
            "rod_end",
            expected_bbox_min=(-7.8, -7.8, -4.505),
            expected_bbox_max=(7.8, 30.0, 6.75),
            min_volume=1800.0,
            max_volume=4200.0,
        )

    def test_bed_corner_cover(self) -> None:
        self.verify_part(
            "bed_corner_cover",
            expected_bbox_min=(-102.98, 85.41, 0.0),
            expected_bbox_max=(102.98, 169.44, 22.5),
            min_volume=65000.0,
            max_volume=150000.0,
            tol=0.5,
        )

    def test_bed_corner_cover_left(self) -> None:
        self.verify_part(
            "bed_corner_cover_left",
            expected_bbox_min=(-102.98, 85.41, 0.0),
            expected_bbox_max=(102.98, 169.44, 22.5),
            min_volume=42000.0,
            max_volume=100000.0,
            tol=0.5,
        )

    def test_purge_bucket(self) -> None:
        self.verify_part(
            "purge_bucket",
            expected_bbox_min=(-69.17, 132.41, 0.0),
            expected_bbox_max=(69.17, 166.44, 18.0),
            min_volume=18000.0,
            max_volume=26000.0,
            tol=0.5,
        )

    def test_vertex_accent_inlay(self) -> None:
        self.verify_part(
            "vertex_accent_inlay",
            expected_bbox_min=(-7.65, -12.65, 0.0),
            expected_bbox_max=(7.65, 12.65, 1.5),
            min_volume=400.0,
            max_volume=600.0,
        )

    def test_tension_tool(self) -> None:
        self.verify_part(
            "tension_tool",
            expected_bbox_min=(-11.667, -10.0, -8.5),
            expected_bbox_max=(11.667, 10.0, 13.071),
            min_volume=3500.0,
            max_volume=4500.0,
        )


class TestMotionAndFrameParts(unittest.TestCase, CadVerificationMixin):
    def test_carriage(self) -> None:
        self.verify_part(
            "carriage",
            expected_bbox_min=(-11.15, -17.0, -16.5),
            expected_bbox_max=(30.5, 31.0, 30.0),
            min_volume=10000.0,
            max_volume=28000.0,
        )

    def test_motor_mount_upper(self) -> None:
        self.verify_part(
            "motor_mount_upper",
            expected_bbox_min=(-20.0, -12.273, -8.0),
            expected_bbox_max=(26.0, 38.0, 42.0),
            min_volume=15000.0,
            max_volume=50000.0,
        )

    def test_motor_mount_lower(self) -> None:
        self.verify_part(
            "motor_mount_lower",
            expected_bbox_min=(-26.0, -20.0, -37.0),
            expected_bbox_max=(21.0, 25.0, 52.0),
            min_volume=20000.0,
            max_volume=95000.0,
        )

    def test_vertex_lower(self) -> None:
        self.verify_part(
            "vertex_lower",
            expected_bbox_min=(-70.0, -41.719, -16.0),
            expected_bbox_max=(70.0, 50.205, 50.0),
            min_volume=185000.0,
            max_volume=350000.0,
        )

    def test_vertex_upper(self) -> None:
        self.verify_part(
            "vertex_upper",
            expected_bbox_min=(-70.0, -70.004, -44.284),
            expected_bbox_max=(70.0, 21.920, 41.719),
            min_volume=135000.0,
            max_volume=280000.0,
        )

    def test_vertex_unstyled_compat(self) -> None:
        from cad.solidcraft.common import run_solidcraft
        from cad.solidcraft.vertex import build as build_vertex

        sc_path = OUT_DIR / "sc" / "vertex_lower_unstyled_test.sc"
        run_solidcraft(build_vertex(position="lower", styled=False), save_sc=sc_path)
        ev = eval_solidcraft(sc_path)
        for feat in ev["timeline"]:
            self.assertIsNone(feat["error"])
        self.assertEqual(ev["body_count"], 1)
        self.assertTrue(ev["bodies"][0]["closed"])
        self.assertGreater(ev["total"]["volume_mm3"], 200000.0)


class TestEffectorSkirt(unittest.TestCase, CadVerificationMixin):
    def test_skirt(self) -> None:
        self.verify_part(
            "skirt",
            expected_bbox_min=(-25.785, -29.0, -26.428),
            expected_bbox_max=(25.785, 25.5, 7.3),
            min_volume=20000.0,
            max_volume=28000.0,
            tol=1.0,
        )


class TestFullAssembly(unittest.TestCase):
    def test_m45_assembly(self) -> None:
        sc_path = build_part("m45_assembly", with_stl=False, with_snapshot=False)
        step_path = OUT_DIR / "step" / "m45_assembly.step"
        self.assertTrue(sc_path.exists() and sc_path.stat().st_size > 0)
        self.assertTrue(step_path.exists() and step_path.stat().st_size > 0)

        ev = eval_solidcraft(sc_path)
        for feat in ev["timeline"]:
            self.assertIsNone(feat["error"], f"assembly feature {feat['name']} error: {feat['error']}")

        self.assertGreaterEqual(ev["body_count"], 100)
        for body in ev["bodies"]:
            self.assertTrue(body["closed"], f"assembly body {body['name']} is not closed")
        bmin = [min(b["bbox"]["min"][i] for b in ev["bodies"]) for i in range(3)]
        bmax = [max(b["bbox"]["max"][i] for b in ev["bodies"]) for i in range(3)]
        self.assertGreater(bmax[2] - bmin[2], 650.0)
        self.assertLess(bmax[2] - bmin[2], 670.0)
        self.assertGreater(bmax[0] - bmin[0], 430.0)
        self.assertGreater(bmax[1] - bmin[1], 385.0)
        self.assertGreater(ev["total"]["volume_mm3"], 1500000.0)

        rails = [b for b in ev["bodies"] if b["name"].startswith("rail_t")]
        self.assertEqual(len(rails), 3, f"Expected 3 rails, got {len(rails)}")
        for r in rails:
            self.assertGreaterEqual(r["faces"], 60, f"Rail {r['name']} missing M3 holes: faces={r['faces']}")

        blocks = [b for b in ev["bodies"] if b["name"].startswith("mgn_block_t")]
        self.assertEqual(len(blocks), 3, f"Expected 3 MGN12C blocks, got {len(blocks)}")
        for blk in blocks:
            self.assertGreaterEqual(blk["faces"], 14, f"Block {blk['name']} missing detail: faces={blk['faces']}")
            self.assertGreater(blk["bbox"]["min"][2], 340.0)
            self.assertLess(blk["bbox"]["min"][2], 355.0)
            self.assertGreater(blk["bbox"]["max"][2], 375.0)
            self.assertLess(blk["bbox"]["max"][2], 390.0)

        belts = [b for b in ev["bodies"] if b["name"].startswith("belt_t")]
        self.assertEqual(len(belts), 3, f"Expected 3 belts, got {len(belts)}")
        belt0 = next(b for b in belts if b["name"] == "belt_t0")
        self.assertAlmostEqual(belt0["bbox"]["max"][0] - belt0["bbox"]["min"][0], 9.0, delta=0.2)

        belt_covers = [b for b in ev["bodies"] if "belt_cover" in b["name"].lower()]
        self.assertEqual(len(belt_covers), 3, f"Expected 3 belt covers, got {len(belt_covers)}")

        tension_tools = [b for b in ev["bodies"] if "tension_tool" in b["name"].lower()]
        self.assertEqual(len(tension_tools), 3, f"Expected 3 tension tools, got {len(tension_tools)}")

        rods = [b for b in ev["bodies"] if b["name"].startswith("rod_t")]
        self.assertEqual(len(rods), 6, f"Expected 6 carbon rods, got {len(rods)}")

        skirts = [b for b in ev["bodies"] if "skirt" in b["name"].lower()]
        self.assertEqual(len(skirts), 1, f"Expected 1 skirt, got {len(skirts)}")
        self.assertGreater(skirts[0]["bbox"]["min"][2], 63.0)
        self.assertLess(skirts[0]["bbox"]["min"][2], 66.0)
        self.assertLess(skirts[0]["bbox"]["max"][2], 102.0)

        lower_plates = [b for b in ev["bodies"] if "lower_plate" in b["name"].lower()]
        self.assertGreaterEqual(len(lower_plates), 2, f"Expected lower_plate + insert, got {len(lower_plates)}")

        plates = [b for b in ev["bodies"] if b["name"].lower().startswith("plate")]
        self.assertGreaterEqual(len(plates), 1, f"Expected effector top plate, got {len(plates)}")

        radiators = [b for b in ev["bodies"] if b["name"] == "radiator"]
        self.assertEqual(len(radiators), 1, f"Expected 1 radiator, got {len(radiators)}")
        rad = radiators[0]
        self.assertTrue(rad["closed"], "radiator is not closed")
        for axis, exp_min, exp_max in zip(range(3), (-12.5, -6.5, 101.99), (12.5, 6.5, 126.99)):
            self.assertAlmostEqual(rad["bbox"]["min"][axis], exp_min, delta=0.25)
            self.assertAlmostEqual(rad["bbox"]["max"][axis], exp_max, delta=0.25)

        self.assertEqual(len([b for b in ev["bodies"] if b["name"] == "VolcanoNozzle"]), 0)

        extenders = [b for b in ev["bodies"] if b["name"] == "nozzle_extender"]
        self.assertEqual(len(extenders), 1, f"Expected 1 nozzle_extender, got {len(extenders)}")
        ext = extenders[0]
        self.assertTrue(ext["closed"], "nozzle_extender is not closed")
        self.assertAlmostEqual(ext["bbox"]["min"][0], -5.0, delta=0.25)
        self.assertAlmostEqual(ext["bbox"]["max"][0], 5.0, delta=0.25)
        self.assertAlmostEqual(ext["bbox"]["min"][1], -5.0, delta=0.25)
        self.assertAlmostEqual(ext["bbox"]["max"][1], 5.0, delta=0.25)
        self.assertAlmostEqual(ext["bbox"]["min"][2], 67.99, delta=0.25)
        self.assertAlmostEqual(ext["bbox"]["max"][2], 92.49, delta=0.25)

        socks = [b for b in ev["bodies"] if b["name"] == "nozzle_extender_sock"]
        self.assertEqual(len(socks), 1, f"Expected 1 nozzle_extender_sock, got {len(socks)}")
        sock = socks[0]
        self.assertTrue(sock["closed"], "nozzle_extender_sock is not closed")
        self.assertAlmostEqual(sock["bbox"]["min"][0], -6.9, delta=0.25)
        self.assertAlmostEqual(sock["bbox"]["max"][0], 6.9, delta=0.25)
        self.assertAlmostEqual(sock["bbox"]["min"][1], -6.9, delta=0.25)
        self.assertAlmostEqual(sock["bbox"]["max"][1], 6.9, delta=0.25)
        self.assertAlmostEqual(sock["bbox"]["min"][2], 67.99, delta=0.25)
        self.assertAlmostEqual(sock["bbox"]["max"][2], 76.99, delta=0.25)

        v6_nozzles = [b for b in ev["bodies"] if b["name"] == "v6_nozzle"]
        self.assertEqual(len(v6_nozzles), 1, f"Expected 1 v6_nozzle, got {len(v6_nozzles)}")
        v6 = v6_nozzles[0]
        self.assertTrue(v6["closed"], "v6_nozzle is not closed")
        self.assertAlmostEqual(v6["bbox"]["min"][2], 62.99, delta=0.25)
        self.assertAlmostEqual(v6["bbox"]["max"][2], 67.99, delta=0.25)
        self.assertAlmostEqual(skirts[0]["bbox"]["min"][2] - v6["bbox"]["min"][2], 2.47, delta=0.25)

        for part_name in ("vBlock", "sock"):
            matches = [b for b in ev["bodies"] if b["name"] == part_name]
            self.assertEqual(len(matches), 1, f"Expected 1 {part_name}, got {len(matches)}")
            self.assertTrue(matches[0]["closed"], f"{part_name} is not closed")

        barbells = [b for b in ev["bodies"] if "barbell" in b["name"].lower()]
        self.assertEqual(len(barbells), 6, f"Expected 6 barbells (3 carriage + 3 effector), got {len(barbells)}")

        rod_ends = [b for b in ev["bodies"] if "rod_end" in b["name"].lower()]
        self.assertEqual(len(rod_ends), 12, f"Expected 12 rod ends, got {len(rod_ends)}")

        kbms = [b for b in ev["bodies"] if "kinematic_bed_mount" in b["name"].lower()]
        self.assertEqual(len(kbms), 3, f"Expected 3 kinematic bed mounts, got {len(kbms)}")

        dowel_pins = [b for b in ev["bodies"] if b["name"].startswith("dowel_pin_t")]
        self.assertEqual(len(dowel_pins), 6, f"Expected 6 dowel pins, got {len(dowel_pins)}")

        acorn_nuts = [b for b in ev["bodies"] if b["name"].startswith("acorn_nut_t")]
        self.assertEqual(len(acorn_nuts), 3, f"Expected 3 acorn nuts, got {len(acorn_nuts)}")

        corner_covers = [b for b in ev["bodies"] if b["name"].startswith("bed_corner_cover") and "left" not in b["name"]]
        self.assertEqual(len(corner_covers), 2, f"Expected 2 standard bed corner covers, got {len(corner_covers)}")

        left_covers = [b for b in ev["bodies"] if b["name"].startswith("bed_corner_cover_left")]
        self.assertEqual(len(left_covers), 1, f"Expected 1 left bed corner cover, got {len(left_covers)}")

        keeper_tabs = [b for b in ev["bodies"] if "bed_keeper_tab" in b["name"].lower()]
        self.assertEqual(len(keeper_tabs), 0, f"Expected 0 bed keeper tabs, got {len(keeper_tabs)}")

        purge_buckets = [b for b in ev["bodies"] if b["name"].startswith("purge_bucket")]
        self.assertEqual(len(purge_buckets), 1, f"Expected 1 purge bucket, got {len(purge_buckets)}")
        self.assertAlmostEqual(purge_buckets[0]["bbox"]["min"][2], 44.0, delta=0.25)
        self.assertAlmostEqual(purge_buckets[0]["bbox"]["max"][2], 62.0, delta=0.25)

        brushes = [b for b in ev["bodies"] if b["name"] == "nozzle_brush"]
        self.assertEqual(len(brushes), 1, f"Expected 1 nozzle_brush, got {len(brushes)}")
        self.assertAlmostEqual(brushes[0]["bbox"]["max"][2], 63.3, delta=0.25)

        purge_magnets = [b for b in ev["bodies"] if b["name"].startswith("purge_magnet_")]
        self.assertEqual(len(purge_magnets), 4, f"Expected 4 purge magnets, got {len(purge_magnets)}")

        magnets = [b for b in ev["bodies"] if b["name"].startswith("magnet_t")]
        self.assertEqual(len(magnets), 3, f"Expected 3 retention magnets, got {len(magnets)}")

        inlays = [b for b in ev["bodies"] if "vertex_accent_inlay" in b["name"].lower()]
        self.assertEqual(len(inlays), 12, f"Expected 12 vertex accent inlays, got {len(inlays)}")

        bearings = [b for b in ev["bodies"] if b["name"].startswith("bearing_695zz_")]
        self.assertEqual(len(bearings), 6, f"Expected 6 695ZZ bearings, got {len(bearings)}")

        pulleys = [b for b in ev["bodies"] if b["name"].startswith("pulley_16t_")]
        self.assertEqual(len(pulleys), 6, f"Expected 6 16T pulleys, got {len(pulleys)}")

        idlers = [b for b in ev["bodies"] if b["name"].startswith("idler_20t_")]
        self.assertEqual(len(idlers), 3, f"Expected 3 20T idlers, got {len(idlers)}")

        bed_bodies = [b for b in ev["bodies"] if b["name"].lower() == "bed"]
        self.assertEqual(len(bed_bodies), 1, f"Expected 1 bed body, got {len(bed_bodies)}")
        bed = bed_bodies[0]
        self.assertTrue(bed["closed"], "Bed body is not closed")
        for axis, exp_min, exp_max in zip(range(3), (-135.0, -135.0, 54.99), (135.0, 135.0, 62.99)):
            self.assertAlmostEqual(bed["bbox"]["min"][axis], exp_min, delta=0.25)
            self.assertAlmostEqual(bed["bbox"]["max"][axis], exp_max, delta=0.25)
        self.assertGreater(bed["volume_mm3"], 455000.0)
        self.assertLess(bed["volume_mm3"], 457500.0)
        self.assertGreaterEqual(bed["faces"], 20)


class TestAppearances(unittest.TestCase):
    def test_part_scripts_assign_appearances(self) -> None:
        import importlib
        import re
        from cad.build import PART_SPECS

        for name, (mod_name, fn_name, kwargs) in PART_SPECS.items():
            if name == "m45_assembly":
                continue
            mod = importlib.import_module(mod_name)
            steps = getattr(mod, fn_name)(**kwargs)
            assigns = [s for s in steps if s["command"] == "appearance.assign"]
            self.assertGreaterEqual(len(assigns), 1, f"{name} missing appearance.assign step")
            target_bodies = {b for s in assigns for b in s["params"].get("bodies", [])}
            self.assertIn(name, target_bodies, f"{name} appearance.assign missing body {name!r}")
            for s in assigns:
                color = s["params"].get("color", "")
                self.assertRegex(color, r"^#[0-9a-fA-F]{6}$", f"{name} invalid color {color!r}")
                pbr = s["params"].get("pbr")
                self.assertIsInstance(pbr, dict, f"{name} missing pbr dict")
                self.assertEqual(set(pbr.keys()), {"metallic", "roughness", "dielectric_ior"})

    def test_assembly_assigns_palette_colors(self) -> None:
        from cad.solidcraft.assembly import build as build_assembly

        steps = build_assembly()
        assigns = [s for s in steps if s["command"] == "appearance.assign"]
        body_colors: dict[str, str] = {}
        for s in assigns:
            color = s["params"]["color"]
            pbr = s["params"].get("pbr")
            self.assertIsInstance(pbr, dict)
            self.assertEqual(set(pbr.keys()), {"metallic", "roughness", "dielectric_ior"})
            for body in s["params"]["bodies"]:
                body_colors[body] = color

        # Silver extrusions
        for i in range(3):
            self.assertEqual(body_colors.get(f"col_2040_t{i}"), "#c8cdd2")
            for j in range(2):
                self.assertEqual(body_colors.get(f"horiz_2040_t{i}_{j}"), "#c8cdd2")

        # Black main printed parts
        for base in ("vertex_lower", "vertex_upper", "motor_mount_lower", "motor_mount_upper"):
            for body in (base, f"{base} (2)", f"{base} (3)"):
                self.assertEqual(body_colors.get(body), "#1f2124")
        for body in ("bed_corner_cover", "bed_corner_cover (2)", "bed_corner_cover_left", "purge_bucket", "plate", "lower_plate"):
            self.assertEqual(body_colors.get(body), "#1f2124")
        self.assertEqual(body_colors.get("nozzle_brush"), "#2b2e33")
        for i in range(4):
            self.assertEqual(body_colors.get(f"purge_magnet_{i}"), "#d4d8dc")

        # Green accent printed parts
        for base in ("carriage", "kinematic_bed_mount", "tension_tool"):
            for body in (base, f"{base} (2)", f"{base} (3)"):
                self.assertEqual(body_colors.get(body), "#22b14c")
        for body in ["vertex_accent_inlay"] + [f"vertex_accent_inlay ({i})" for i in range(2, 13)]:
            self.assertEqual(body_colors.get(body), "#22b14c")
        self.assertEqual(body_colors.get("skirt"), "#22b14c")

        # Purple detail printed parts
        for base in ("belt_cover",):
            for body in (base, f"{base} (2)", f"{base} (3)"):
                self.assertEqual(body_colors.get(body), "#7c3aed")
        for body in ["rod_end"] + [f"rod_end ({i})" for i in range(2, 13)]:
            self.assertEqual(body_colors.get(body), "#7c3aed")
        self.assertEqual(body_colors.get("lower_plate_insert"), "#7c3aed")


if __name__ == "__main__":
    unittest.main()
