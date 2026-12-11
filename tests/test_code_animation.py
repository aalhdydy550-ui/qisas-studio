#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات محرك الدمى ثنائي الأبعاد (lib.code_animation).

حتمية بلا شبكة وبلا أصول خارجية: حزمة وهمية بأطوال ثابتة
وأهداف IK ثابتة، والريندر Pillow محلي فقط.
"""
import hashlib
import io
import math
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image

from lib import code_animation as ca


def _png_hash(image):
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return hashlib.sha256(buf.getvalue()).hexdigest()


class BuildPuppetTests(unittest.TestCase):
    def test_valid_default_puppet(self):
        puppet = ca.build_puppet("راوٍ")
        self.assertEqual(puppet["name"], "راوٍ")
        for side in ("left", "right"):
            arm = puppet["arms"][side]
            self.assertEqual(len(arm["socket"]), 2)
            self.assertGreater(arm["upper"], 0)
            self.assertGreater(arm["forearm"], 0)
            self.assertIn(arm["pole"], (1, -1))
            self.assertLess(arm["angle_range"][0],
                            arm["angle_range"][1])
            self.assertGreater(arm["elbow_bend"], 0)
            leg = puppet["legs"][side]
            self.assertGreater(leg["upper"], 0)
            self.assertGreater(leg["lower"], 0)
        self.assertGreater(puppet["head"]["radius"], 0)
        self.assertEqual(puppet["assets"], {})

    def test_name_required(self):
        for bad in ("", "   ", None, 42):
            with self.assertRaises(ValueError, msg=repr(bad)):
                ca.build_puppet(bad)

    def test_non_positive_lengths_rejected(self):
        with self.assertRaises(ValueError):
            ca.build_puppet("x", arms={"left": {"upper": 0}})
        with self.assertRaises(ValueError):
            ca.build_puppet("x", arms={"right": {"forearm": -5}})
        with self.assertRaises(ValueError):
            ca.build_puppet("x", legs={"left": {"lower": 0}})

    def test_bad_pole_and_range_rejected(self):
        with self.assertRaises(ValueError):
            ca.build_puppet("x", arms={"left": {"pole": 2}})
        with self.assertRaises(ValueError):
            ca.build_puppet("x", arms={"left": {"pole": 0}})
        with self.assertRaises(ValueError):
            ca.build_puppet("x",
                            arms={"left": {"angle_range": (90, 90)}})
        with self.assertRaises(ValueError):
            ca.build_puppet("x",
                            arms={"left": {"elbow_bend": 181}})

    def test_asset_path_must_stay_inside_package(self):
        with tempfile.TemporaryDirectory() as pkg:
            with self.assertRaises(ValueError):
                ca.build_puppet("x", package_dir=pkg,
                                assets={"evil": "../outside.png"})
            with self.assertRaises(ValueError):
                ca.build_puppet("x", package_dir=pkg,
                                assets={"evil": "/etc/passwd"})
            ok = ca.build_puppet("x", package_dir=pkg,
                                 assets={"body": "body/body.png",
                                         "head": "./head.png"})
            self.assertTrue(ok["assets"]["body"].startswith(
                os.path.realpath(pkg)))
            self.assertTrue(ok["assets"]["head"].startswith(
                os.path.realpath(pkg)))

    def test_assets_without_package_dir_rejected(self):
        with self.assertRaises(ValueError):
            ca.build_puppet("x", assets={"a": "a.png"})

    def test_unknown_package_dir_rejected(self):
        with self.assertRaises(ValueError):
            ca.build_puppet("x", package_dir="/nonexistent-pkg-dir")


class PosesTests(unittest.TestCase):
    def test_five_poses_present(self):
        self.assertEqual(set(ca.POSES), set(ca.POSE_NAMES))
        self.assertEqual(len(ca.POSES), 5)
        for name in ca.POSE_NAMES:
            pose = ca.POSES[name]
            self.assertEqual(set(pose), set(ca.JOINTS))
            for value in pose.values():
                self.assertIsInstance(value, (int, float))

    def test_poses_are_distinct(self):
        seen = {tuple(sorted(p.items())) for p in ca.POSES.values()}
        self.assertEqual(len(seen), 5)

    def test_get_pose_unknown_rejected(self):
        with self.assertRaises(ValueError):
            ca.get_pose("dance")

    def test_interpolate_midpoint_deterministic(self):
        a = ca.POSES["rest"]
        b = ca.POSES["reach"]
        mid1 = ca.interpolate_pose(a, b, 0.5)
        mid2 = ca.interpolate_pose("rest", "reach", 0.5)
        self.assertEqual(mid1, mid2)
        for joint in ca.JOINTS:
            self.assertAlmostEqual(
                mid1[joint], (a[joint] + b[joint]) / 2.0)
        self.assertEqual(ca.interpolate_pose(a, b, 0.0), a)
        self.assertEqual(ca.interpolate_pose(a, b, 1.0), b)

    def test_interpolate_t_out_of_range_rejected(self):
        with self.assertRaises(ValueError):
            ca.interpolate_pose("rest", "reach", -0.1)
        with self.assertRaises(ValueError):
            ca.interpolate_pose("rest", "reach", 1.5)

    def test_interpolate_mismatched_keys_rejected(self):
        with self.assertRaises(ValueError):
            ca.interpolate_pose({"shoulder_left": 0},
                                ca.POSES["rest"], 0.5)


class IkTests(unittest.TestCase):
    SOCKET = (0.0, 0.0)
    LENGTHS = (115.0, 105.0)

    def test_reachable_target_reached_via_fk(self):
        for pole in (1, -1):
            target = (60.0, 150.0)
            shoulder, elbow = ca.solve_ik(self.SOCKET, self.LENGTHS,
                                          target, pole)
            _, wrist = ca.fk_arm(self.SOCKET, self.LENGTHS,
                                 shoulder, elbow)
            self.assertAlmostEqual(wrist[0], target[0], places=6)
            self.assertAlmostEqual(wrist[1], target[1], places=6)

    def test_unreachable_far_rejected(self):
        with self.assertRaises(ValueError):
            ca.solve_ik(self.SOCKET, self.LENGTHS, (0.0, 500.0), 1)

    def test_unreachable_too_close_rejected(self):
        # فرق الطولين 10 — هدف على بعد 5 من المقبس مستحيل.
        with self.assertRaises(ValueError):
            ca.solve_ik(self.SOCKET, self.LENGTHS, (3.0, 4.0), 1)
        with self.assertRaises(ValueError):
            ca.solve_ik(self.SOCKET, self.LENGTHS, self.SOCKET, 1)

    def test_pole_never_flips(self):
        target = (80.0, 120.0)
        for pole in (1, -1):
            _, elbow = ca.solve_ik(self.SOCKET, self.LENGTHS,
                                   target, pole)
            self.assertGreater(abs(elbow), 0.0)
            self.assertEqual(1 if elbow > 0 else -1, pole)

    def test_straight_target_zero_elbow(self):
        shoulder, elbow = ca.solve_ik(
            self.SOCKET, self.LENGTHS, (0.0, 220.0), 1)
        self.assertAlmostEqual(elbow, 0.0, places=9)
        self.assertAlmostEqual(shoulder, 0.0, places=9)

    def test_bad_pole_rejected(self):
        with self.assertRaises(ValueError):
            ca.solve_ik(self.SOCKET, self.LENGTHS, (60.0, 150.0), 0)


class FrameSequenceTests(unittest.TestCase):
    def test_smooth_sequence_accepted(self):
        frames = []
        for i in range(5):
            pose = dict(ca.POSES["rest"])
            pose["shoulder_right"] = -12.0 - i * 10.0
            frames.append(pose)
        self.assertTrue(ca.validate_frame_sequence(frames))

    def test_joint_jump_rejected_names_joint_and_frames(self):
        a = dict(ca.POSES["rest"])
        b = dict(ca.POSES["rest"])
        b["shoulder_right"] = a["shoulder_right"] - 61.0
        with self.assertRaises(ValueError) as ctx:
            ca.validate_frame_sequence([a, b])
        msg = str(ctx.exception)
        self.assertIn("shoulder_right", msg)
        self.assertIn("0", msg)
        self.assertIn("1", msg)

    def test_jump_exactly_at_limit_accepted(self):
        a = dict(ca.POSES["rest"])
        b = dict(ca.POSES["rest"])
        b["elbow_left"] = a["elbow_left"] + 60.0
        self.assertTrue(ca.validate_frame_sequence([a, b]))

    def test_empty_sequence_rejected(self):
        with self.assertRaises(ValueError):
            ca.validate_frame_sequence([])


class ContactTimelineTests(unittest.TestCase):
    def test_single_owner_and_owners_at(self):
        tl = ca.ContactTimeline()
        tl.set_owner("ورقة", "راوٍ", time=0.0)
        self.assertEqual(tl.owners_at(0.0, "ورقة"), ("راوٍ",))
        self.assertEqual(tl.owners_at(5.0, "ورقة"), ("راوٍ",))
        self.assertEqual(tl.owners_at(0.0, "غرض"), ())
        self.assertEqual(tl.owners_at(0.0),
                         {"ورقة": ("راوٍ",)})

    def test_direct_transfer_rejected(self):
        tl = ca.ContactTimeline()
        tl.set_owner("ورقة", "راوٍ", time=0.0)
        with self.assertRaises(ValueError):
            tl.set_owner("ورقة", "طفل", time=1.0)
        # والمالك لم يتغير بعد الرفض.
        self.assertEqual(tl.owners_at(1.0, "ورقة"), ("راوٍ",))

    def test_shared_period_allows_transfer(self):
        tl = ca.ContactTimeline()
        tl.set_owner("ورقة", "راوٍ", time=0.0)
        tl.begin_shared("ورقة", ("راوٍ", "طفل"), time=1.0)
        self.assertEqual(tl.owners_at(1.0, "ورقة"),
                         ("راوٍ", "طفل"))
        tl.set_owner("ورقة", "طفل", time=2.0)
        self.assertEqual(tl.owners_at(2.0, "ورقة"), ("طفل",))

    def test_begin_shared_with_second_name(self):
        tl = ca.ContactTimeline()
        tl.set_owner("غرض", "أم", time=0.0)
        tl.begin_shared("غرض", "ابن", time=1.0)
        self.assertEqual(tl.owners_at(1.0, "غرض"), ("أم", "ابن"))

    def test_shared_must_include_current_owner(self):
        tl = ca.ContactTimeline()
        tl.set_owner("ورقة", "راوٍ", time=0.0)
        with self.assertRaises(ValueError):
            tl.begin_shared("ورقة", ("طفل", "أم"), time=1.0)
        with self.assertRaises(ValueError):
            tl.set_owner("ورقة", ("طفل", "أم"), time=1.0)

    def test_leaving_shared_to_outsider_rejected(self):
        tl = ca.ContactTimeline()
        tl.set_owner("ورقة", "راوٍ", time=0.0)
        tl.begin_shared("ورقة", ("راوٍ", "طفل"), time=1.0)
        with self.assertRaises(ValueError):
            tl.set_owner("ورقة", "أم", time=2.0)

    def test_owners_before_first_is_empty(self):
        tl = ca.ContactTimeline()
        tl.set_owner("ورقة", "راوٍ", time=2.0)
        self.assertEqual(tl.owners_at(1.0, "ورقة"), ())

    def test_wrist_target_roundtrip(self):
        tl = ca.ContactTimeline()
        self.assertIsNone(tl.wrist_target_at(0.0, "left"))
        tl.set_wrist_target("left", (300.0, 600.0), time=0.0)
        self.assertEqual(tl.wrist_target_at(0.5, "left"),
                         (300.0, 600.0))


class RenderTests(unittest.TestCase):
    def test_render_evidence_all_present(self):
        puppet = ca.build_puppet("راوٍ")
        tl = ca.ContactTimeline()
        tl.set_owner("ورقة", "راوٍ", time=0.0)
        result = ca.render_frames(puppet, tl, fps=30,
                                  size=(720, 1280))
        self.assertIsInstance(result["beauty"], Image.Image)
        self.assertEqual(result["beauty"].size, (720, 1280))
        self.assertIsInstance(result["identity"], Image.Image)
        self.assertEqual(result["identity"].size, (720, 1280))
        self.assertEqual(set(result["limb_masks"]),
                         set(ca.LIMB_NAMES))
        for mask in result["limb_masks"].values():
            self.assertIsInstance(mask, Image.Image)
            self.assertEqual(mask.mode, "L")
            self.assertEqual(mask.size, (720, 1280))
        self.assertEqual(result["frame_count"], 30)
        self.assertEqual(len(result["frames"]), 30)
        qa = result["qa"]
        self.assertEqual(set(qa),
                         {"visibility_breaks", "sleeve_contact",
                          "neck_log", "sha256"})
        self.assertEqual(set(qa["visibility_breaks"]),
                         set(ca.LIMB_NAMES))
        self.assertIn("left", qa["sleeve_contact"])
        self.assertIn("right", qa["sleeve_contact"])
        self.assertEqual(len(qa["neck_log"]), 30)
        self.assertEqual(set(qa["sha256"]),
                         {"beauty", "identity"}
                         | {"limb_masks." + limb
                            for limb in ca.LIMB_NAMES})

    def test_render_hashes_deterministic_across_runs(self):
        puppet = ca.build_puppet("راوٍ")
        tl = ca.ContactTimeline()
        tl.set_owner("ورقة", "راوٍ", time=0.0)
        tl.set_wrist_target("right", (450.0, 600.0), time=0.0)
        first = ca.render_frames(puppet, tl, fps=10, size=(360, 640))
        second = ca.render_frames(puppet, tl, fps=10, size=(360, 640))
        self.assertEqual(first["qa"]["sha256"],
                         second["qa"]["sha256"])
        for f1, f2 in zip(first["frames"], second["frames"]):
            self.assertEqual(_png_hash(f1), _png_hash(f2))

    def test_render_visibility_fractions_are_real(self):
        puppet = ca.build_puppet("راوٍ")
        result = ca.render_frames(puppet, None, fps=10,
                                  size=(720, 1280))
        for limb, frac in result["qa"]["visibility_breaks"].items():
            self.assertGreaterEqual(frac, 0.0)
            self.assertLessEqual(frac, 1.0)
        # الدمية الافتراضية كلها داخل الإطار.
        self.assertTrue(all(
            frac == 1.0
            for frac in result["qa"]["visibility_breaks"].values()))

    def test_render_neck_log_connected(self):
        puppet = ca.build_puppet("راوٍ")
        result = ca.render_frames(puppet, None, fps=10,
                                  size=(720, 1280))
        self.assertTrue(all(entry["neck_connected"]
                            for entry in result["qa"]["neck_log"]))
        self.assertEqual([e["frame"] for e in result["qa"]["neck_log"]],
                         list(range(10)))

    def test_render_rejects_bad_fps_and_size(self):
        puppet = ca.build_puppet("راوٍ")
        with self.assertRaises(ValueError):
            ca.render_frames(puppet, None, fps=0)
        with self.assertRaises(ValueError):
            ca.render_frames(puppet, None, fps=30, size=(0, 1280))

    def test_render_unreachable_wrist_target_fails_closed(self):
        puppet = ca.build_puppet("راوٍ")
        tl = ca.ContactTimeline()
        tl.set_wrist_target("right", (700.0, 100.0), time=0.0)
        with self.assertRaises(ValueError):
            ca.render_frames(puppet, tl, fps=10, size=(720, 1280))

    def test_render_with_small_size(self):
        puppet = ca.build_puppet("راوٍ")
        result = ca.render_frames(puppet, None, fps=5, size=(180, 320))
        self.assertEqual(result["beauty"].size, (180, 320))
        self.assertEqual(result["frame_count"], 5)


if __name__ == "__main__":
    unittest.main()
