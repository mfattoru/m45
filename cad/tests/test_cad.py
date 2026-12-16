"""TDD verification suite for M45 SolidCraft CAD models."""

from __future__ import annotations

import json
import math
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cad.build import OUT_DIR, build_part  # noqa: E402
from cad.solidcraft.common import SOLIDCRAFT_CLI, eval_solidcraft  # noqa: E402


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


class TestFeetAndBackpack(unittest.TestCase, CadVerificationMixin):
    def _assert_fits_print_bed(self, ev: dict, name: str) -> None:
        b = ev["bodies"][0]
        dx = b["bbox"]["max"][0] - b["bbox"]["min"][0]
        dy = b["bbox"]["max"][1] - b["bbox"]["min"][1]
        self.assertLessEqual(dx, 240.05, f"{name} X={dx} exceeds 240 mm bed")
        self.assertLessEqual(dy, 200.05, f"{name} Y={dy} exceeds 200 mm bed")

    def test_foot_sleeve(self) -> None:
        self.verify_part(
            "foot_sleeve",
            expected_bbox_min=(-5.15, -5.15, 0.0),
            expected_bbox_max=(5.15, 5.15, 5.0),
            min_volume=230.0,
            max_volume=330.0,
        )

    def test_backpack_bottom(self) -> None:
        ev = self.verify_part(
            "backpack_bottom",
            expected_bbox_min=(-115.0, 0.0, 0.0),
            expected_bbox_max=(115.0, 128.0, 203.0),
            min_volume=420000.0,
            max_volume=1100000.0,
        )
        self._assert_fits_print_bed(ev, "backpack_bottom")

    def test_backpack_mid(self) -> None:
        ev = self.verify_part(
            "backpack_mid",
            expected_bbox_min=(-115.0, 0.0, 0.0),
            expected_bbox_max=(115.0, 200.0, 78.0),
            min_volume=320000.0,
            max_volume=800000.0,
        )
        self._assert_fits_print_bed(ev, "backpack_mid")

    def test_backpack_top(self) -> None:
        ev = self.verify_part(
            "backpack_top",
            expected_bbox_min=(-115.0, 0.0, 0.0),
            expected_bbox_max=(115.0, 128.0, 203.0),
            min_volume=420000.0,
            max_volume=1100000.0,
        )
        self._assert_fits_print_bed(ev, "backpack_top")

    def test_backpack_cover_bottom(self) -> None:
        ev = self.verify_part(
            "backpack_cover_bottom",
            expected_bbox_min=(-115.0, 0.0, 0.0),
            expected_bbox_max=(115.0, 200.0, 5.0),
            min_volume=60000.0,
            max_volume=220000.0,
        )
        self._assert_fits_print_bed(ev, "backpack_cover_bottom")

    def test_backpack_cover_mid(self) -> None:
        ev = self.verify_part(
            "backpack_cover_mid",
            expected_bbox_min=(-115.0, 0.0, 0.0),
            expected_bbox_max=(115.0, 200.0, 5.0),
            min_volume=60000.0,
            max_volume=220000.0,
        )
        self._assert_fits_print_bed(ev, "backpack_cover_mid")

    def test_backpack_cover_top(self) -> None:
        ev = self.verify_part(
            "backpack_cover_top",
            expected_bbox_min=(-115.0, 0.0, 0.0),
            expected_bbox_max=(115.0, 200.0, 5.0),
            min_volume=60000.0,
            max_volume=220000.0,
        )
        self._assert_fits_print_bed(ev, "backpack_cover_top")


class TestCpapMufflerAndBackpack(unittest.TestCase, CadVerificationMixin):
    def _assert_fits_print_bed(self, ev: dict, name: str) -> None:
        b = ev["bodies"][0]
        dx = b["bbox"]["max"][0] - b["bbox"]["min"][0]
        dy = b["bbox"]["max"][1] - b["bbox"]["min"][1]
        self.assertLessEqual(dx, 240.05, f"{name} X={dx} exceeds 240 mm bed")
        self.assertLessEqual(dy, 200.05, f"{name} Y={dy} exceeds 200 mm bed")

    def test_cpap_muffler_intake(self) -> None:
        self.verify_part(
            "cpap_muffler_intake",
            expected_bbox_min=(-49.0, -49.0, -142.0),
            expected_bbox_max=(49.0, 49.0, 142.0),
            min_volume=188000.0,
            max_volume=195000.0,
            expected_bodies=3,
        )

    def test_cpap_muffler_exhaust(self) -> None:
        self.verify_part(
            "cpap_muffler_exhaust",
            expected_bbox_min=(-49.0, -49.0, -172.0),
            expected_bbox_max=(49.0, 49.0, 117.0),
            min_volume=178000.0,
            max_volume=185000.0,
            expected_bodies=3,
        )

    def test_muffler_cradle(self) -> None:
        ev = self.verify_part(
            "muffler_cradle",
            expected_bbox_min=(-48.0, -7.0, 0.0),
            expected_bbox_max=(48.0, 7.0, 65.0),
            min_volume=18000.0,
            max_volume=45000.0,
        )
        self._assert_fits_print_bed(ev, "muffler_cradle")

    def test_ws7040_acoustic_mount(self) -> None:
        ev = self.verify_part(
            "ws7040_acoustic_mount",
            expected_bbox_min=(-48.0, -43.0, 0.0),
            expected_bbox_max=(48.0, 43.0, 20.0),
            min_volume=25000.0,
            max_volume=75000.0,
        )
        self._assert_fits_print_bed(ev, "ws7040_acoustic_mount")

    def test_cpap_backpack_bottom(self) -> None:
        ev = self.verify_part(
            "cpap_backpack_bottom",
            expected_bbox_min=(-115.0, 0.0, 0.0),
            expected_bbox_max=(115.0, 166.0, 203.0),
            min_volume=500000.0,
            max_volume=1350000.0,
        )
        self._assert_fits_print_bed(ev, "cpap_backpack_bottom")

    def test_cpap_backpack_mid(self) -> None:
        ev = self.verify_part(
            "cpap_backpack_mid",
            expected_bbox_min=(-115.0, 0.0, 0.0),
            expected_bbox_max=(115.0, 200.0, 116.0),
            min_volume=400000.0,
            max_volume=1000000.0,
        )
        self._assert_fits_print_bed(ev, "cpap_backpack_mid")

    def test_cpap_backpack_top(self) -> None:
        ev = self.verify_part(
            "cpap_backpack_top",
            expected_bbox_min=(-115.0, 0.0, 0.0),
            expected_bbox_max=(115.0, 166.0, 203.0),
            min_volume=500000.0,
            max_volume=1350000.0,
        )
        self._assert_fits_print_bed(ev, "cpap_backpack_top")

    def test_cpap_backpack_cover_bottom(self) -> None:
        ev = self.verify_part(
            "cpap_backpack_cover_bottom",
            expected_bbox_min=(-115.0, 0.0, 0.0),
            expected_bbox_max=(115.0, 200.0, 5.0),
            min_volume=200000.0,
            max_volume=235000.0,
        )
        self._assert_fits_print_bed(ev, "cpap_backpack_cover_bottom")

    def test_cpap_backpack_cover_mid(self) -> None:
        ev = self.verify_part(
            "cpap_backpack_cover_mid",
            expected_bbox_min=(-115.0, 0.0, 0.0),
            expected_bbox_max=(115.0, 200.0, 5.0),
            min_volume=200000.0,
            max_volume=235000.0,
        )
        self._assert_fits_print_bed(ev, "cpap_backpack_cover_mid")

    def test_cpap_backpack_cover_top(self) -> None:
        ev = self.verify_part(
            "cpap_backpack_cover_top",
            expected_bbox_min=(-115.0, 0.0, 0.0),
            expected_bbox_max=(115.0, 200.0, 5.0),
            min_volume=140000.0,
            max_volume=225000.0,
        )
        self._assert_fits_print_bed(ev, "cpap_backpack_cover_top")


class TestDinMounts(unittest.TestCase, CadVerificationMixin):
    def test_din_mount_lrs200(self) -> None:
        self.verify_part(
            "din_mount_lrs200",
            expected_bbox_min=(-48.0, -83.0, 0.0),
            expected_bbox_max=(33.0, 83.0, 5.0),
            min_volume=25000.0,
            max_volume=60000.0,
        )

    def test_din_mount_pmt200(self) -> None:
        self.verify_part(
            "din_mount_pmt200",
            expected_bbox_min=(-42.0, -83.0, 0.0),
            expected_bbox_max=(42.0, 83.0, 8.0),
            min_volume=30000.0,
            max_volume=65000.0,
        )

    def test_din_mount_octopus(self) -> None:
        self.verify_part(
            "din_mount_octopus",
            expected_bbox_min=(-98.0, -53.0, 0.0),
            expected_bbox_max=(98.0, 53.0, 10.0),
            min_volume=35000.0,
            max_volume=75000.0,
        )

    def test_din_mount_rpi4(self) -> None:
        self.verify_part(
            "din_mount_rpi4",
            expected_bbox_min=(-46.0, -30.0, 0.0),
            expected_bbox_max=(42.0, 30.0, 9.0),
            min_volume=12000.0,
            max_volume=25000.0,
        )

    def test_din_mount_ws7040(self) -> None:
        self.verify_part(
            "din_mount_ws7040",
            expected_bbox_min=(-34.0, -36.0, 0.0),
            expected_bbox_max=(59.0, 41.0, 6.5),
            min_volume=15000.0,
            max_volume=35000.0,
        )

    def test_din_mount_cpap_driver(self) -> None:
        self.verify_part(
            "din_mount_cpap_driver",
            expected_bbox_min=(-33.0, -30.0, 0.0),
            expected_bbox_max=(33.0, 30.0, 7.0),
            min_volume=10000.0,
            max_volume=22000.0,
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
        self.assertGreater(bmax[2] - bmin[2], 795.0)
        self.assertLess(bmax[2] - bmin[2], 815.0)
        self.assertGreater(bmax[0] - bmin[0], 430.0)
        self.assertGreater(bmax[1] - bmin[1], 395.0)
        self.assertGreater(ev["total"]["volume_mm3"], 1500000.0)

        rails = [b for b in ev["bodies"] if b["name"].startswith("rail_t")]
        self.assertEqual(len(rails), 3, f"Expected 3 rails, got {len(rails)}")
        for r in rails:
            self.assertGreaterEqual(r["faces"], 60, f"Rail {r['name']} missing M3 holes: faces={r['faces']}")

        blocks = [b for b in ev["bodies"] if b["name"].startswith("mgn_block_t")]
        self.assertEqual(len(blocks), 3, f"Expected 3 MGN12C blocks, got {len(blocks)}")
        for blk in blocks:
            self.assertGreaterEqual(blk["faces"], 14, f"Block {blk['name']} missing detail: faces={blk['faces']}")
            self.assertGreater(blk["bbox"]["min"][2], 330.0)
            self.assertLess(blk["bbox"]["min"][2], 345.0)
            self.assertGreater(blk["bbox"]["max"][2], 365.0)
            self.assertLess(blk["bbox"]["max"][2], 380.0)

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
        for rod in rods:
            self.assertGreater(rod["volume_mm3"], 4150.0, f"Rod {rod['name']} volume {rod['volume_mm3']} too small")
            self.assertLess(rod["volume_mm3"], 4350.0, f"Rod {rod['name']} volume {rod['volume_mm3']} too large")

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

        foot_sleeves = [b for b in ev["bodies"] if b["name"].startswith("foot_sleeve")]
        self.assertEqual(len(foot_sleeves), 3, f"Expected 3 foot sleeves, got {len(foot_sleeves)}")

        feet = [b for b in ev["bodies"] if b["name"].startswith("foot_rubber_t")]
        self.assertEqual(len(feet), 3, f"Expected 3 rubber feet, got {len(feet)}")
        for ft in feet:
            self.assertAlmostEqual(ft["bbox"]["min"][2], -25.0, delta=0.25)
            self.assertAlmostEqual(ft["bbox"]["max"][2], -5.0, delta=0.25)

        din_brackets = [b for b in ev["bodies"] if b["name"].startswith("backpack_din_bracket")]
        self.assertEqual(len(din_brackets), 0, f"Expected 0 backpack DIN brackets, got {len(din_brackets)}")

        din_rails = [b for b in ev["bodies"] if b["name"].startswith("din_rail_")]
        self.assertEqual(len(din_rails), 2, f"Expected 2 internal DIN rails, got {len(din_rails)}")
        for rail in din_rails:
            self.assertTrue(rail["closed"], f"{rail['name']} is not closed")
            self.assertGreaterEqual(rail["faces"], 100, f"{rail['name']} missing slotted STEP detail: faces={rail['faces']}")
            self.assertAlmostEqual(rail["bbox"]["min"][2], 10.0, delta=0.25)
            self.assertAlmostEqual(rail["bbox"]["max"][2], 590.0, delta=0.25)

        for part_name in (
            "backpack_bottom",
            "backpack_mid",
            "backpack_top",
            "backpack_cover_bottom",
            "backpack_cover_mid",
            "backpack_cover_top",
            "ac_inlet_adamstech",
            "keystone_usb",
            "keystone_ethernet",
            "din_mount_lrs200",
            "din_mount_pmt200",
            "din_mount_octopus",
            "din_mount_rpi4",
            "cpap_backpack_bottom",
            "cpap_backpack_mid",
            "cpap_backpack_top",
            "cpap_backpack_cover_bottom",
            "cpap_backpack_cover_mid",
            "cpap_backpack_cover_top",
            "ws7040_acoustic_mount",
            "Meanwell LRS-200-24",
            "P150W_CHASSIS",
            "Main Relay Body",
            "BOARD_OUTLINE",
            "CPAP driver top",
            "CPAP driver bottom",
            "10WS7040 v7",
            "90 degree",
            "cpap_hose_intake_to_blower",
            "cpap_hose_blower_to_exhaust",
            "cpap_hose_exhaust_to_effector",
        ):
            matches = [b for b in ev["bodies"] if b["name"] == part_name]
            self.assertEqual(len(matches), 1, f"Expected 1 {part_name}, got {len(matches)}")
            self.assertTrue(matches[0]["closed"], f"{part_name} is not closed")

        # Verify 10x spring_din_clip_heat_insert instances on Left + 4x muffler_cradle + dual mufflers on Right
        din_clips = [b for b in ev["bodies"] if b["name"].startswith("spring_din_clip_heat_insert")]
        self.assertEqual(len(din_clips), 10, f"Expected 10 DIN clips, got {len(din_clips)}")
        cradles = [b for b in ev["bodies"] if b["name"].startswith("muffler_cradle")]
        self.assertEqual(len(cradles), 4, f"Expected 4 muffler cradles, got {len(cradles)}")
        muffler_mains = [b for b in ev["bodies"] if b["name"].startswith("main body")]
        self.assertEqual(len(muffler_mains), 2, f"Expected 2 muffler main bodies, got {len(muffler_mains)}")
        muffler_caps = [b for b in ev["bodies"] if b["name"].startswith("in/outlet")]
        self.assertEqual(len(muffler_caps), 4, f"Expected 4 muffler inlet/outlet caps, got {len(muffler_caps)}")

        # Verify Right CPAP backpack sits on Right side face (+X, +Y quadrant)
        cpap_mid = next(b for b in ev["bodies"] if b["name"] == "cpap_backpack_mid")
        rcx = 0.5 * (cpap_mid["bbox"]["min"][0] + cpap_mid["bbox"]["max"][0])
        rcy = 0.5 * (cpap_mid["bbox"]["min"][1] + cpap_mid["bbox"]["max"][1])
        self.assertGreater(rcx, 100.0, f"Expected cpap_backpack_mid on Right side (+X), got cx={rcx}")
        self.assertGreater(rcy, 50.0, f"Expected cpap_backpack_mid on Right side (+Y), got cy={rcy}")
        ssr_brackets = [b for b in ev["bodies"] if b["name"] == "SSR Mount Bracket"]
        self.assertEqual(len(ssr_brackets), 1, "Expected SSR Mount Bracket from SSR.step")
        # Ensure LRS Voron brackets/stabilizer and broken Octopus LEDs were stripped
        for removed_name in ("PSU_Stabilizer", "LRS PSU Bracket", "User_Library-ESP8266-12E_Surface_Mount_Chip_LED_3.2x1.6mm (6)"):
            self.assertEqual(len([b for b in ev["bodies"] if b["name"] == removed_name]), 0)
        # Ensure RPi4 PCB corner holes / main body present
        rpi_bodies = [b for b in ev["bodies"] if b["name"] == "Top"]
        self.assertGreaterEqual(len(rpi_bodies), 1, "Expected RPi4 STEP bodies")

        bp_bot = next(b for b in ev["bodies"] if b["name"] == "backpack_bottom")
        bp_mid = next(b for b in ev["bodies"] if b["name"] == "backpack_mid")
        bp_top = next(b for b in ev["bodies"] if b["name"] == "backpack_top")
        self.assertAlmostEqual(bp_bot["bbox"]["min"][2], 0.0, delta=0.25)
        self.assertAlmostEqual(bp_bot["bbox"]["max"][2], 203.0, delta=0.25)
        self.assertAlmostEqual(bp_mid["bbox"]["min"][2], 200.0, delta=0.25)
        self.assertAlmostEqual(bp_mid["bbox"]["max"][2], 400.0, delta=0.25)
        self.assertAlmostEqual(bp_top["bbox"]["min"][2], 397.0, delta=0.25)
        self.assertAlmostEqual(bp_top["bbox"]["max"][2], 600.0, delta=0.25)

        # Verify backpack sits on Left side face (-X, +Y quadrant) and clears horizontal 2040 by >= 50 mm
        cx = 0.5 * (bp_mid["bbox"]["min"][0] + bp_mid["bbox"]["max"][0])
        cy = 0.5 * (bp_mid["bbox"]["min"][1] + bp_mid["bbox"]["max"][1])
        self.assertLess(cx, -100.0, f"Expected backpack_mid on Left side (-X), got cx={cx}")
        self.assertGreater(cy, 50.0, f"Expected backpack_mid on Left side (+Y), got cy={cy}")

        # Verify 3-piece bottom cover + under-beam cable duct to backpack_bottom
        for body_name in ("bottom_cover_sector", "bottom_cover_sector (2)", "bottom_cover_backpack"):
            matches = [b for b in ev["bodies"] if b["name"] == body_name]
            self.assertEqual(len(matches), 1, f"Expected 1 {body_name}, got {len(matches)}")
            self.assertTrue(matches[0]["closed"], f"{body_name} is not closed")
            self.assertAlmostEqual(matches[0]["bbox"]["min"][2], -4.0, delta=0.25)
            self.assertLessEqual(matches[0]["bbox"]["max"][2], 5.5)

        duct = [b for b in ev["bodies"] if b["name"] == "bottom_cable_duct"]
        self.assertEqual(len(duct), 1, f"Expected 1 bottom_cable_duct, got {len(duct)}")
        self.assertTrue(duct[0]["closed"], "bottom_cable_duct is not closed")
        self.assertAlmostEqual(duct[0]["bbox"]["min"][2], -18.0, delta=0.25)
        self.assertAlmostEqual(duct[0]["bbox"]["max"][2], 2.0, delta=0.25)
        self.assertGreater(duct[0]["bbox"]["min"][2], -25.0 + 6.0, "Duct must clear table above feet")

        # Verify Semitruck Prime + Noncannonical extruder and telescoping shaft (1:1 OpenSCAD parts)
        for st_name in (
            "semitruck_noncannonical_bottom",
            "semitruck_noncannonical_top",
            "semitruck_noncannonical_insert",
            "semitruck_noncannonical_insert_cover",
            "semitruck_wormwheel_hgxv1",
            "semitruck_telescope_housing",
            "semitruck_telescope_stabilizer",
            "semitruck_ujoint_arm",
            "semitruck_ujoint_big",
            "semitruck_ujoint_motorend",
            "semitruck_ujoint_3mmend",
            "semitruck_prime_hub",
            "cf_tube_10x10",
            "cf_tube_6x6",
            "motor_extruder",
            "worm_gear",
            "worm_shaft_3mm",
            "hgx_hob",
        ):
            matches = [b for b in ev["bodies"] if b["name"] == st_name]
            self.assertEqual(len(matches), 1, f"Expected 1 {st_name}, got {len(matches)}")
            self.assertTrue(matches[0]["closed"], f"{st_name} is not closed")
        self.assertEqual(len([b for b in ev["bodies"] if b["name"].startswith("semitruck_prime_foot_l")]), 3)
        self.assertEqual(len([b for b in ev["bodies"] if b["name"].startswith("semitruck_prime_foot_r")]), 3)
        self.assertEqual(len([b for b in ev["bodies"] if b["name"].startswith("prime_strut_")]), 6)
        self.assertEqual(len([b for b in ev["bodies"] if b["name"].startswith("semitruck_telescope_insert")]), 4)
        self.assertEqual(len([b for b in ev["bodies"] if b["name"].startswith("semitruck_ujoint_center")]), 2)
        self.assertEqual(len([b for b in ev["bodies"] if b["name"].startswith("bearing_603zz_")]), 4)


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
        for body in (
            "bed_corner_cover",
            "bed_corner_cover (2)",
            "bed_corner_cover_left",
            "purge_bucket",
            "plate",
            "lower_plate",
            "backpack_bottom",
            "backpack_mid",
            "backpack_top",
            "backpack_cover_bottom",
            "backpack_cover_mid",
            "backpack_cover_top",
            "bottom_cover_sector",
            "bottom_cover_sector (2)",
            "bottom_cover_backpack",
            "bottom_cable_duct",
        ):
            self.assertEqual(body_colors.get(body), "#1f2124")
        self.assertEqual(body_colors.get("ac_inlet_adamstech"), "#1f2124")
        for i in range(2):
            self.assertEqual(body_colors.get(f"din_rail_{i}"), "#d4d8dc")
        for body in ("foot_sleeve", "foot_sleeve (2)", "foot_sleeve (3)"):
            self.assertEqual(body_colors.get(body), "#1f2124")
        for i in range(3):
            self.assertEqual(body_colors.get(f"foot_rubber_t{i}"), "#18191b")
        self.assertEqual(body_colors.get("nozzle_brush"), "#2b2e33")
        for i in range(4):
            self.assertEqual(body_colors.get(f"purge_magnet_{i}"), "#d4d8dc")

        # Green accent printed parts
        for base in ("carriage", "kinematic_bed_mount", "tension_tool"):
            for body in (base, f"{base} (2)", f"{base} (3)"):
                self.assertEqual(body_colors.get(body), "#22b14c")
        self.assertEqual(body_colors.get("skirt"), "#22b14c")
        self.assertEqual(body_colors.get("keystone_usb"), "#22b14c")

        # Purple detail printed parts
        for base in ("belt_cover",):
            for body in (base, f"{base} (2)", f"{base} (3)"):
                self.assertEqual(body_colors.get(body), "#7c3aed")
        for body in ["rod_end"] + [f"rod_end ({i})" for i in range(2, 13)]:
            self.assertEqual(body_colors.get(body), "#7c3aed")
        self.assertEqual(body_colors.get("lower_plate_insert"), "#7c3aed")
        self.assertEqual(body_colors.get("keystone_ethernet"), "#7c3aed")
        for body in (
            "din_mount_lrs200",
            "din_mount_pmt200",
            "din_mount_octopus",
            "din_mount_rpi4",
            "din_mount_ws7040",
            "din_mount_cpap_driver",
        ):
            self.assertEqual(body_colors.get(body), "#1f2124")


class TestBottomCover(unittest.TestCase, CadVerificationMixin):
    """Verify 3-piece interlocking bottom cover and under-beam cable duct."""

    def test_bottom_cover_sector(self) -> None:
        self.verify_part(
            "bottom_cover_sector",
            expected_bbox_min=(-124.782, -136.094, 0.0),
            expected_bbox_max=(124.882, -2.0, 8.0),
            min_volume=75000.0,
            max_volume=115000.0,
            tol=0.25,
        )

    def test_bottom_cover_backpack(self) -> None:
        self.verify_part(
            "bottom_cover_backpack",
            expected_bbox_min=(-124.782, -136.094, 0.0),
            expected_bbox_max=(124.882, -2.0, 9.0),
            min_volume=70000.0,
            max_volume=110000.0,
            tol=0.25,
        )

    def test_bottom_cable_duct(self) -> None:
        self.verify_part(
            "bottom_cable_duct",
            expected_bbox_min=(-40.0, -237.094, 0.0),
            expected_bbox_max=(40.0, -84.0, 20.0),
            min_volume=24000.0,
            max_volume=58000.0,
            tol=0.25,
        )


class TestAssemblyKinematics(unittest.TestCase):
    """Verify closed-loop Delta kinematics on m45_assembly.sc."""

    sc_path: Path

    @classmethod
    def setUpClass(cls) -> None:
        cls.sc_path = OUT_DIR / "sc" / "m45_assembly.sc"
        if not cls.sc_path.exists():
            cls.sc_path = build_part("m45_assembly", with_stl=False, with_snapshot=False)

    @staticmethod
    def _home_geometry() -> tuple[float, float, float, float, float, float, float]:
        h = 600.0
        sl = 270.0
        d = 332.0 + (sl - 250.0) * 2.0 / math.sqrt(3.0)
        arm_length = 290.0
        eho = 24.0
        z_bed_bottom = 47.5 + math.sqrt(4.25**2 - 2.75**2) + 4.25
        z_bed_top = z_bed_bottom + 8.0
        r_car = d / 2.0 - 22.5
        r_delta = r_car - eho
        dz = math.sqrt(arm_length**2 - r_delta**2)
        skirt_bottom_offset = 13.0 + 3.0 + 8.0 * math.cos(math.radians(30.0)) + 1.0 + 5.0 * math.sin(math.radians(30.0))
        nozzle_below_skirt = 28.90 - skirt_bottom_offset
        z_eff_balls = z_bed_top + 0.0 + nozzle_below_skirt + skirt_bottom_offset + 3.55
        z_car = z_eff_balls + dz
        return h, d, r_car, arm_length, eho, z_eff_balls, z_car

    def _run_commands(self, commands: list[dict]) -> list[dict]:
        proc = subprocess.run(
            [
                SOLIDCRAFT_CLI,
                "run",
                "-",
                "--in",
                str(self.sc_path),
                "--results",
                "--validation",
                "off",
            ],
            input=json.dumps({"commands": commands}),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"solidcraft-cli run failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        return json.loads(proc.stdout)

    def test_kinematics_dof_and_no_conflicts(self) -> None:
        results = self._run_commands([
            {"command": "joint.list", "params": {"moving_only": True, "summary": True}},
            {"command": "occurrence.properties", "params": {"occurrence": "Effector:1"}},
            {"command": "occurrence.properties", "params": {"occurrence": "Carriage_0:1"}},
            {"command": "occurrence.properties", "params": {"occurrence": "Carriage_1:1"}},
            {"command": "occurrence.properties", "params": {"occurrence": "Carriage_2:1"}},
        ])
        jlist = results[0]
        self.assertEqual(jlist["conflicts"], [])
        self.assertEqual(jlist["errors"], [])

        dof_by_occ = {entry["occurrence"]: entry["dof"] for entry in jlist["dof"]}
        eff_id = results[1]["occurrence"]
        self.assertEqual(dof_by_occ.get(eff_id), 3, f"Expected Effector DOF=3, got {dof_by_occ.get(eff_id)}")
        for idx in range(3):
            car_id = results[2 + idx]["occurrence"]
            self.assertEqual(dof_by_occ.get(car_id), 1, f"Expected Carriage_{idx} DOF=1, got {dof_by_occ.get(car_id)}")

        joint_types = {j["name"]: j["type"] for j in jlist["joints"]}
        for idx in range(3):
            self.assertEqual(joint_types.get(f"Tower_{idx}_Slide"), "slider")
            for rod_idx in range(2):
                self.assertEqual(joint_types.get(f"Arm_Top_{idx}_{rod_idx}"), "ball")
                self.assertEqual(joint_types.get(f"Arm_Bot_{idx}_{rod_idx}"), "ball")
        self.assertEqual(joint_types.get("Extruder_Top_Ball"), "ball")
        self.assertEqual(joint_types.get("Extruder_Telescope_Slide"), "slider")
        self.assertEqual(joint_types.get("Extruder_Bot_Ball"), "ball")

    def test_effector_reach_and_analytic_delta_ik(self) -> None:
        _, d, _, arm_length, eho, z_eff_balls, z_car = self._home_geometry()
        target = [50.0, -30.0, z_eff_balls + 40.0]

        results = self._run_commands([
            {"command": "occurrence.properties", "params": {"occurrence": "effector_hotend:1"}},
            {"command": "joint.reach", "params": {"occurrence": "Effector", "at": [0.0, 0.0, z_eff_balls], "point": target}},
            {"command": "joint.list", "params": {"moving_only": True, "summary": True}},
            {"command": "occurrence.properties", "params": {"occurrence": "Effector:1"}},
            {"command": "occurrence.properties", "params": {"occurrence": "effector_hotend:1"}},
        ])
        hotend_before, reach, jlist, eff_props, hotend_after = results

        self.assertTrue(reach.get("reached"), f"joint.reach failed: {reach}")
        self.assertLess(reach["error_mm"], 0.01)

        eff_pos = eff_props["placement"]["world"]["position"]
        for axis, exp in enumerate((50.0, -30.0, 40.0)):
            self.assertAlmostEqual(eff_pos[axis], exp, delta=0.01)
        self.assertLess(eff_props["placement"]["world"]["angle_deg"], 1e-4)

        rad_before = next(b for b in hotend_before["bodies"] if b["name"] == "radiator")
        rad_after = next(b for b in hotend_after["bodies"] if b["name"] == "radiator")
        for axis, exp in enumerate((50.0, -30.0, 40.0)):
            c_before = 0.5 * (rad_before["bbox"]["min"][axis] + rad_before["bbox"]["max"][axis])
            c_after = 0.5 * (rad_after["bbox"]["min"][axis] + rad_after["bbox"]["max"][axis])
            self.assertAlmostEqual(c_after - c_before, exp, delta=0.05)

        r_delta = (d / 2.0 - 22.5) - eho
        slides = {j["name"]: j["values"][0]["value"] for j in jlist["joints"] if j["type"] == "slider"}
        for idx, a_deg in enumerate((0.0, 120.0, 240.0)):
            rad = math.radians(a_deg)
            tx = -r_delta * math.sin(rad)
            ty = r_delta * math.cos(rad)
            h_i = math.hypot(tx - 50.0, ty - (-30.0))
            expected_slide = (z_eff_balls + 40.0 + math.sqrt(arm_length**2 - h_i**2)) - z_car
            self.assertAlmostEqual(slides[f"Tower_{idx}_Slide"], expected_slide, delta=0.02)

    def test_slider_drive_and_limits(self) -> None:
        h, _, _, _, _, _, z_car = self._home_geometry()
        expected_upper = (h - 31.5) - z_car

        results = self._run_commands([
            {"command": "joint.drive", "params": {"joint": "Tower_0_Slide", "value": 25.0}},
            {"command": "joint.drive", "params": {"joint": "Tower_0_Slide", "value": 500.0}},
        ])
        drive_25, drive_max = results
        self.assertTrue(drive_25.get("moved"), f"Tower_0_Slide did not move: {drive_25}")
        self.assertAlmostEqual(drive_25["values"][0]["value"], 25.0, delta=0.01)
        self.assertAlmostEqual(drive_max["values"][0]["value"], expected_upper, delta=0.05)
        self.assertLess(drive_max["values"][0]["value"], 215.0)

    def test_nozzle_cannot_go_below_bed(self) -> None:
        _, _, _, _, _, z_eff_balls, _ = self._home_geometry()
        results = self._run_commands([
            {"command": "joint.reach", "params": {"occurrence": "Effector", "at": [0.0, 0.0, z_eff_balls], "point": [40.0, 20.0, z_eff_balls - 25.0]}},
            {"command": "occurrence.properties", "params": {"occurrence": "Effector:1"}},
            {"command": "joint.reach", "params": {"occurrence": "Effector", "at": [0.0, 0.0, z_eff_balls], "point": [0.0, 0.0, z_eff_balls]}},
            {"command": "joint.drive", "params": {"joint": "Tower_0_Slide", "value": -20.0}},
            {"command": "occurrence.properties", "params": {"occurrence": "Effector:1"}},
        ])
        reach, eff_after_reach, _, _, eff_after_drive = results

        self.assertFalse(reach.get("reached"), f"Nozzle went below bed: {reach}")
        limits_hit = reach.get("stopped_by_limit") or []
        self.assertTrue(
            any(item.get("joint") == "Bed_Z_Floor" and item.get("limit") == "min" for item in limits_hit),
            f"Expected Bed_Z_Floor min limit stop, got {limits_hit}",
        )
        pos = eff_after_reach["placement"]["world"]["position"]
        self.assertAlmostEqual(pos[0], 40.0, delta=0.05)
        self.assertAlmostEqual(pos[1], 20.0, delta=0.05)
        self.assertGreaterEqual(pos[2], -1e-4)
        self.assertAlmostEqual(pos[2], 0.0, delta=0.05)

        pos_drive = eff_after_drive["placement"]["world"]["position"]
        self.assertGreaterEqual(pos_drive[2], -1e-4)

    def test_extruder_shaft_follows_effector(self) -> None:
        _, _, _, _, _, z_eff_balls, _ = self._home_geometry()
        dx, dy, dz = 50.0, -30.0, 40.0
        target = [dx, dy, z_eff_balls + dz]

        results = self._run_commands([
            {"command": "joint.reach", "params": {"occurrence": "Effector", "at": [0.0, 0.0, z_eff_balls], "point": target}},
            {"command": "joint.list", "params": {"moving_only": True, "summary": True}},
            {"command": "occurrence.properties", "params": {"occurrence": "Extruder_Shaft_Upper:1"}},
            {"command": "occurrence.properties", "params": {"occurrence": "Extruder_Shaft_Lower:1"}},
            {"command": "occurrence.properties", "params": {"occurrence": "effector_ujoint_3mmend:1"}},
        ])
        reach, jlist, upper_props, lower_props, uj3_props = results
        self.assertTrue(reach.get("reached"), f"joint.reach failed: {reach}")
        self.assertEqual(jlist["conflicts"], [])
        self.assertEqual(jlist["errors"], [])

        # Home shaft spans from worm U-joint (t_eff * t_nc = rot_z(270 - SA)) to centered motor U-joint (0, 0, 693)
        from cad.solidcraft import semitruck_noncannonical as nc
        from cad.solidcraft.common import Mat4

        wx, wy, _ = Mat4.rotate_z(270.0 - nc.SA).point((nc.X_WORM, nc.Y_WORM, 0.0))
        z_eff_origin_0 = z_eff_balls - 3.55
        z_worm_uj_0 = z_eff_origin_0 + 46.35 + 40.25
        p_motor_uj = (0.0, 0.0, 693.0)
        p_worm_uj_0 = (wx, wy, z_worm_uj_0)

        v_home = (
            p_motor_uj[0] - p_worm_uj_0[0],
            p_motor_uj[1] - p_worm_uj_0[1],
            p_motor_uj[2] - p_worm_uj_0[2],
        )
        v_moved = (
            p_motor_uj[0] - (p_worm_uj_0[0] + dx),
            p_motor_uj[1] - (p_worm_uj_0[1] + dy),
            p_motor_uj[2] - (p_worm_uj_0[2] + dz),
        )
        l_home = math.sqrt(sum(c * c for c in v_home))
        l_moved = math.sqrt(sum(c * c for c in v_moved))
        expected_shorten = l_home - l_moved
        u_home = tuple(c / l_home for c in v_home)
        u_moved = tuple(c / l_moved for c in v_moved)
        expected_tilt_deg = math.degrees(
            math.acos(max(-1.0, min(1.0, sum(a * b for a, b in zip(u_home, u_moved)))))
        )

        slides = {j["name"]: j["values"][0]["value"] for j in jlist["joints"] if j["type"] == "slider"}
        self.assertIn("Extruder_Telescope_Slide", slides)
        self.assertAlmostEqual(abs(slides["Extruder_Telescope_Slide"]), expected_shorten, delta=0.1)

        upper_ang = upper_props["placement"]["world"]["angle_deg"]
        lower_ang = lower_props["placement"]["world"]["angle_deg"]
        self.assertAlmostEqual(upper_ang, expected_tilt_deg, delta=0.2)
        self.assertAlmostEqual(lower_ang, expected_tilt_deg, delta=0.2)
        # Ensure lower U-joint clamp stayed rigidly attached to Effector
        uj3_pos = uj3_props["placement"]["world"]["position"]
        self.assertGreater(abs(uj3_pos[0]) + abs(uj3_pos[1]), 1.0)


class TestSemitruckTelescope(unittest.TestCase, CadVerificationMixin):
    def test_semitruck_telescope_housing(self) -> None:
        self.verify_part(
            "semitruck_telescope_housing",
            expected_bbox_min=(-14.0, -14.0, 0.0),
            expected_bbox_max=(14.0, 14.0, 27.0),
            min_volume=4200.0,
            max_volume=7200.0,
        )

    def test_semitruck_telescope_insert(self) -> None:
        self.verify_part(
            "semitruck_telescope_insert",
            expected_bbox_min=(-6.364, 0.0, -11.314),
            expected_bbox_max=(6.364, 10.0, -4.419),
            min_volume=300.0,
            max_volume=480.0,
        )

    def test_semitruck_telescope_stabilizer(self) -> None:
        self.verify_part(
            "semitruck_telescope_stabilizer",
            expected_bbox_min=(-4.28, -4.28, 0.0),
            expected_bbox_max=(4.28, 4.28, 9.0),
            min_volume=170.0,
            max_volume=330.0,
        )


class TestSemitruckUjoint(unittest.TestCase, CadVerificationMixin):
    def test_semitruck_ujoint_center(self) -> None:
        self.verify_part(
            "semitruck_ujoint_center",
            expected_bbox_min=(-6.0, -6.0, -6.0),
            expected_bbox_max=(6.0, 6.0, 6.0),
            min_volume=850.0,
            max_volume=1350.0,
        )

    def test_semitruck_ujoint_arm(self) -> None:
        self.verify_part(
            "semitruck_ujoint_arm",
            expected_bbox_min=(-9.0, -3.0, -8.0),
            expected_bbox_max=(9.0, 27.0, 8.0),
            min_volume=1500.0,
            max_volume=3300.0,
        )

    def test_semitruck_ujoint_big(self) -> None:
        self.verify_part(
            "semitruck_ujoint_big",
            expected_bbox_min=(-9.0, -3.0, -8.0),
            expected_bbox_max=(9.0, 27.0, 8.0),
            min_volume=1300.0,
            max_volume=3200.0,
        )

    def test_semitruck_ujoint_motorend(self) -> None:
        self.verify_part(
            "semitruck_ujoint_motorend",
            expected_bbox_min=(-9.0, -3.0, -8.0),
            expected_bbox_max=(9.0, 22.0, 8.0),
            min_volume=1100.0,
            max_volume=2900.0,
        )

    def test_semitruck_ujoint_3mmend(self) -> None:
        self.verify_part(
            "semitruck_ujoint_3mmend",
            expected_bbox_min=(-9.0, -3.0, -8.0),
            expected_bbox_max=(9.0, 22.0, 8.0),
            min_volume=1200.0,
            max_volume=3100.0,
        )


class TestSemitruckNoncannonical(unittest.TestCase, CadVerificationMixin):
    def test_semitruck_noncannonical_bottom(self) -> None:
        self.verify_part(
            "semitruck_noncannonical_bottom",
            expected_bbox_min=(-7.2, -16.9, -11.25),
            expected_bbox_max=(27.5, 10.704, 0.0),
            min_volume=2000.0,
            max_volume=3500.0,
        )

    def test_semitruck_noncannonical_top(self) -> None:
        self.verify_part(
            "semitruck_noncannonical_top",
            expected_bbox_min=(-27.5, -15.3, -16.25),
            expected_bbox_max=(5.0, 9.3, 0.0),
            min_volume=2800.0,
            max_volume=4200.0,
        )

    def test_semitruck_noncannonical_insert(self) -> None:
        self.verify_part(
            "semitruck_noncannonical_insert",
            expected_bbox_min=(-8.0, -12.25, -3.0),
            expected_bbox_max=(2.0, 9.25, 3.0),
            min_volume=400.0,
            max_volume=700.0,
        )

    def test_semitruck_noncannonical_insert_cover(self) -> None:
        self.verify_part(
            "semitruck_noncannonical_insert_cover",
            expected_bbox_min=(-7.5, -5.6, -9.0),
            expected_bbox_max=(7.5, 4.0, 0.0),
            min_volume=450.0,
            max_volume=1300.0,
        )


class TestSemitruckWormwheel(unittest.TestCase, CadVerificationMixin):
    def test_semitruck_wormwheel_hgxv1(self) -> None:
        self.verify_part(
            "semitruck_wormwheel_hgxv1",
            expected_bbox_min=(-9.75, -9.75, -2.36),
            expected_bbox_max=(9.75, 9.75, 4.9),
            min_volume=800.0,
            max_volume=1300.0,
        )


class TestSemitruckPrimeHexapod(unittest.TestCase, CadVerificationMixin):
    def test_semitruck_prime_hub(self) -> None:
        self.verify_part(
            "semitruck_prime_hub",
            expected_bbox_min=(-60.47, -52.5, 0.0),
            expected_bbox_max=(60.47, 52.23, 24.0),
            min_volume=50000.0,
            max_volume=120000.0,
            tol=0.35,
        )

    def test_semitruck_prime_foot_l(self) -> None:
        self.verify_part(
            "semitruck_prime_foot_l",
            expected_bbox_min=(-22.0, -10.0, 0.0),
            expected_bbox_max=(22.0, 17.52, 20.0),
            min_volume=6000.0,
            max_volume=11000.0,
            tol=0.35,
        )

    def test_semitruck_prime_foot_r(self) -> None:
        self.verify_part(
            "semitruck_prime_foot_r",
            expected_bbox_min=(-22.0, -10.0, 0.0),
            expected_bbox_max=(22.0, 17.52, 20.0),
            min_volume=6000.0,
            max_volume=11000.0,
            tol=0.35,
        )


if __name__ == "__main__":
    unittest.main()
