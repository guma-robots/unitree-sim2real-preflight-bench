"""Comprehensive offline unit tests for unitree-sim2real-preflight-bench (24 tests, zero external deps)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
EXAMPLES_DIR = REPO_ROOT / "examples"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from unitree_sim2real.io_safety import (
    InputValidationError,
    is_finite_number,
    load_json_exact,
    read_text_bounded,
    validate_safety_scale,
)
from unitree_sim2real.profiles import SIM2REAL_PROFILES, list_profiles
from unitree_sim2real.validators import (
    audit_bundle_file,
    check_gains_file,
    check_mapping_file,
    check_obs_file,
)


class TestIOSafetyAndProfiles(unittest.TestCase):
    def test_profiles_are_immutable_and_filterable(self) -> None:
        all_p = list_profiles()
        self.assertEqual(all_p["count"], 6)
        hum = list_profiles(morphology="humanoid")
        self.assertEqual({p["profile"] for p in hum["profiles"]}, {"g1_29dof", "h2_x_31dof", "r1_26dof"})
        bimanual = list_profiles(morphology="bimanual_arm")
        self.assertEqual({p["profile"] for p in bimanual["profiles"]}, {"r1_7a_14dof"})
        self.assertEqual(
            SIM2REAL_PROFILES["h2_x_31dof"]["joints"][15:17],
            ("head_pitch_joint", "head_yaw_joint"),
        )
        with self.assertRaises(TypeError):
            SIM2REAL_PROFILES["g1_29dof"]["dof"] = 99  # type: ignore[index]

    def test_finite_number_and_safety_scale_guards(self) -> None:
        self.assertTrue(is_finite_number(0))
        self.assertFalse(is_finite_number(True))
        self.assertFalse(is_finite_number(float("nan")))
        self.assertFalse(is_finite_number(float("inf")))
        self.assertFalse(is_finite_number(10 ** 400))
        for bad in (0.0, -0.5, 1.01, float("nan"), float("inf"), True):
            with self.assertRaises(InputValidationError):
                validate_safety_scale(bad)

    def test_rejects_unc_dev_oversize_binary_and_root_escape(self) -> None:
        for unsafe in (Path("\\\\server\\share\\x.json"), Path("/dev/null")):
            with self.assertRaises(InputValidationError) as ctx:
                read_text_bounded(unsafe)
            self.assertEqual(ctx.exception.code, "UNSAFE_PATH_REJECTED")

        with tempfile.TemporaryDirectory() as td:
            p_bin = Path(td) / "bin.json"
            p_bin.write_bytes(b"{\x00}")
            with self.assertRaises(InputValidationError) as c_bin:
                load_json_exact(p_bin)
            self.assertEqual(c_bin.exception.code, "BINARY_INPUT_REJECTED")

            p_big = Path(td) / "big.json"
            p_big.write_text("{" + " " * 128 + "}", encoding="utf-8")
            with self.assertRaises(InputValidationError) as c_big:
                read_text_bounded(p_big, max_bytes=64)
            self.assertEqual(c_big.exception.code, "FILE_TOO_LARGE")

            sub = Path(td) / "sub"
            sub.mkdir()
            with self.assertRaises(InputValidationError) as c_esc:
                read_text_bounded(p_big, root_dir=sub)
            self.assertEqual(c_esc.exception.code, "PATH_OUTSIDE_ROOT")

    def test_json_rejects_dup_keys_nan_and_lone_surrogate_first(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p_dup = Path(td) / "dup.json"
            p_dup.write_text('{"a": 1, "a": 2}', encoding="utf-8")
            with self.assertRaises(InputValidationError) as c1:
                load_json_exact(p_dup)
            self.assertEqual(c1.exception.code, "DUPLICATE_JSON_KEY")

            p_nan = Path(td) / "nan.json"
            p_nan.write_text('{"a": NaN}', encoding="utf-8")
            with self.assertRaises(InputValidationError) as c2:
                load_json_exact(p_nan)
            self.assertEqual(c2.exception.code, "NONSTANDARD_JSON_CONSTANT")

            p_sur = Path(td) / "sur.json"
            p_sur.write_text('{"\\ud800": 1, "\\ud800": 2}', encoding="utf-8")
            with self.assertRaises(InputValidationError) as c3:
                load_json_exact(p_sur)
            self.assertEqual(c3.exception.code, "INVALID_UNICODE_SURROGATE")

            # Bounded parse_int rejects >64-digit integers before int() conversion
            p_huge_int = Path(td) / "huge_int.json"
            p_huge_int.write_text('{"n": ' + ("9" * 80) + "}", encoding="utf-8")
            with self.assertRaises(InputValidationError) as c4:
                load_json_exact(p_huge_int)
            self.assertEqual(c4.exception.code, "NON_FINITE_NUMBER")

    def test_windows_reserved_device_names_rejected_when_on_nt(self) -> None:
        if os.name != "nt":
            return
        for dev in ("CONIN$", "CONOUT$", "COM\u00b9", "LPT\u00b2", "NUL.json", "NUL:", "CON:"):
            with self.assertRaises(InputValidationError) as ctx:
                read_text_bounded(Path(dev))
            self.assertEqual(ctx.exception.code, "UNSAFE_PATH_REJECTED")


class TestMappingValidator(unittest.TestCase):
    def test_sample_g1_mapping_passes_and_counts_reordered_joints(self) -> None:
        res = check_mapping_file(EXAMPLES_DIR / "sample_g1_mapping.json")
        self.assertTrue(res["passed"])
        self.assertTrue(res["canonical_sdk2_order_match"])
        self.assertEqual(res["reordered_joint_count"], 2)

    def test_mapping_rejects_bad_permutation_and_overlong_joint_name(self) -> None:
        doc = json.loads((EXAMPLES_DIR / "sample_g1_mapping.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            d1 = dict(doc, sim_to_sdk2_map=list(range(29)))  # disagrees with swapped hip joints
            p1 = Path(td) / "bad_perm.json"
            p1.write_text(json.dumps(d1), encoding="utf-8")
            self.assertFalse(check_mapping_file(p1)["passed"])

            d2 = dict(doc)
            d2["sim_joint_order"] = [" " * 140] + doc["sim_joint_order"][1:]
            p2 = Path(td) / "long_j.json"
            p2.write_text(json.dumps(d2), encoding="utf-8")
            r2 = check_mapping_file(p2)
            self.assertFalse(r2["passed"])
            self.assertTrue(any("128-character" in e for e in r2["errors"]))

    def test_mapping_exact_rational_soft_limit_no_float_collapse(self) -> None:
        # action_scale cap at safety_scale=0.90 for g1_29dof is exact 0.90; 0.9000000000000000000000001 must FAIL
        doc = json.loads((EXAMPLES_DIR / "sample_g1_mapping.json").read_text(encoding="utf-8"))
        raw = json.dumps(doc).replace('"action_scale": 0.25', '"action_scale": 0.9000000000000000000000001')
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "exact_scale.json"
            p.write_text(raw, encoding="utf-8")
            self.assertFalse(check_mapping_file(p, safety_scale=0.90)["passed"])

    def test_mapping_rejects_oversized_joint_list_budget(self) -> None:
        doc = json.loads((EXAMPLES_DIR / "sample_g1_mapping.json").read_text(encoding="utf-8"))
        doc["sim_joint_order"] = [f"j{i}" for i in range(65)]
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "too_many_j.json"
            p.write_text(json.dumps(doc), encoding="utf-8")
            with self.assertRaises(InputValidationError) as ctx:
                check_mapping_file(p)
            self.assertEqual(ctx.exception.code, "BUDGET_EXCEEDED")


class TestGainsValidator(unittest.TestCase):
    def test_sample_g1_gains_passes_with_decimation_10(self) -> None:
        res = check_gains_file(EXAMPLES_DIR / "sample_g1_gains.json")
        self.assertTrue(res["passed"])
        self.assertEqual(res["decimation"], 10)

    def test_gains_rejects_non_integer_decimation_and_undamped_kp(self) -> None:
        doc = json.loads((EXAMPLES_DIR / "sample_g1_gains.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            d1 = dict(doc, policy_hz=60, low_level_hz=500)
            p1 = Path(td) / "bad_dec.json"
            p1.write_text(json.dumps(d1), encoding="utf-8")
            self.assertFalse(check_gains_file(p1)["passed"])

            d2 = dict(doc, kd=[0.0] + doc["kd"][1:])
            p2 = Path(td) / "undamped.json"
            p2.write_text(json.dumps(d2), encoding="utf-8")
            r2 = check_gains_file(p2)
            self.assertFalse(r2["passed"])
            self.assertTrue(any("undamped" in e for e in r2["errors"]))

    def test_gains_rejects_excess_torque_and_low_estop_damping(self) -> None:
        doc = json.loads((EXAMPLES_DIR / "sample_g1_gains.json").read_text(encoding="utf-8"))
        doc["torque_limits_nm"][0] = 108.5  # > 120 * 0.90 = 108.0
        doc["damping_estop_kd"] = 0.5  # < min_damping_estop_kd (2.0)
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad_trq.json"
            p.write_text(json.dumps(doc), encoding="utf-8")
            res = check_gains_file(p, safety_scale=0.90)
            self.assertFalse(res["passed"])
            self.assertGreaterEqual(len(res["errors"]), 2)

    def test_gains_exact_rational_boundary_at_090x_torque(self) -> None:
        doc = json.loads((EXAMPLES_DIR / "sample_g1_gains.json").read_text(encoding="utf-8"))
        raw_ok = json.dumps(doc).replace("88.0", "108.0", 1)
        raw_bad = json.dumps(doc).replace("88.0", "108.0000000000000000000000001", 1)
        with tempfile.TemporaryDirectory() as td:
            p_ok = Path(td) / "trq_ok.json"
            p_ok.write_text(raw_ok, encoding="utf-8")
            self.assertTrue(check_gains_file(p_ok, safety_scale=0.90)["passed"])
            p_bad = Path(td) / "trq_bad.json"
            p_bad.write_text(raw_bad, encoding="utf-8")
            self.assertFalse(check_gains_file(p_bad, safety_scale=0.90)["passed"])


class TestObsContractValidator(unittest.TestCase):
    def test_sample_g1_obs_passes(self) -> None:
        res = check_obs_file(EXAMPLES_DIR / "sample_g1_obs.json")
        self.assertTrue(res["passed"])
        self.assertEqual(res["computed_obs_dim"], 96)

    def test_obs_rejects_dim_mismatch_and_wrong_action_dim(self) -> None:
        doc = json.loads((EXAMPLES_DIR / "sample_g1_obs.json").read_text(encoding="utf-8"))
        doc["expected_obs_dim"] = 95
        doc["expected_action_dim"] = 23
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "dim_bad.json"
            p.write_text(json.dumps(doc), encoding="utf-8")
            res = check_obs_file(p)
            self.assertFalse(res["passed"])
            self.assertGreaterEqual(len(res["errors"]), 2)

    def test_obs_quaternion_mismatch_and_double_swap_guards(self) -> None:
        doc = json.loads((EXAMPLES_DIR / "sample_g1_obs.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            # xyzw -> wxyz without remap: FAIL
            d1 = dict(doc, sim_quat_order="xyzw", sdk2_quat_order="wxyz", quat_remap_enabled=False)
            p1 = Path(td) / "q_no_remap.json"
            p1.write_text(json.dumps(d1), encoding="utf-8")
            self.assertFalse(check_obs_file(p1)["passed"])

            # xyzw -> wxyz WITH remap: PASS
            d2 = dict(doc, sim_quat_order="xyzw", sdk2_quat_order="wxyz", quat_remap_enabled=True)
            p2 = Path(td) / "q_remap_ok.json"
            p2.write_text(json.dumps(d2), encoding="utf-8")
            self.assertTrue(check_obs_file(p2)["passed"])

            # wxyz -> wxyz WITH remap: FAIL (double-swap hazard)
            d3 = dict(doc, sim_quat_order="wxyz", sdk2_quat_order="wxyz", quat_remap_enabled=True)
            p3 = Path(td) / "q_double.json"
            p3.write_text(json.dumps(d3), encoding="utf-8")
            self.assertFalse(check_obs_file(p3)["passed"])

    def test_obs_rejects_over_cap_terms(self) -> None:
        doc = json.loads((EXAMPLES_DIR / "sample_g1_obs.json").read_text(encoding="utf-8"))
        doc["obs_terms"] = [{"name": f"t{i}", "dim": 1} for i in range(129)]
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "many_terms.json"
            p.write_text(json.dumps(doc), encoding="utf-8")
            with self.assertRaises(InputValidationError) as ctx:
                check_obs_file(p)
            self.assertEqual(ctx.exception.code, "BUDGET_EXCEEDED")


class TestBundleAndCLI(unittest.TestCase):
    def _run_cli(self, *cli_args: str) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ)
        env["PYTHONPATH"] = str(SRC_DIR)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return subprocess.run(
            [sys.executable, "-B", "-m", "unitree_sim2real", *cli_args],
            capture_output=True, text=True, env=env, timeout=20,
        )

    def test_sample_g1_bundle_passes(self) -> None:
        res = audit_bundle_file(EXAMPLES_DIR / "sample_g1_bundle.json")
        self.assertTrue(res["passed"])
        self.assertTrue(res["physical_checklist_passed"])

    def test_bundle_rejects_missing_gantry_on_humanoid_but_allows_quadruped_without_gantry(self) -> None:
        doc = json.loads((EXAMPLES_DIR / "sample_g1_bundle.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            d1 = json.loads(json.dumps(doc))
            d1["physical_checklist"]["overhead_gantry_ready"] = False
            p1 = Path(td) / "no_gantry_g1.json"
            p1.write_text(json.dumps(d1), encoding="utf-8")
            self.assertFalse(audit_bundle_file(p1)["passed"])

            go2_j = list(SIM2REAL_PROFILES["go2_12dof"]["joints"])
            d2 = {
                "bundle_id": "synthetic_go2_walk_v1",
                "robot_profile": "go2_12dof",
                "mapping": {
                    "sim_joint_order": go2_j,
                    "sdk2_joint_order": go2_j,
                    "default_joint_pos_rad": [0.0] * 12,
                    "action_scale": 0.25,
                },
                "gains": {
                    "policy_hz": 50,
                    "low_level_hz": 500,
                    "kp": [30.0] * 12,
                    "kd": [1.0] * 12,
                    "torque_limits_nm": [30.0] * 12,
                    "damping_estop_kd": 2.0,
                },
                "obs_contract": {
                    "history_len": 1,
                    "expected_obs_dim": 45,
                    "expected_action_dim": 12,
                    "clip_obs": 50.0,
                    "clip_actions": 10.0,
                    "sim_quat_order": "wxyz",
                    "sdk2_quat_order": "wxyz",
                    "quat_remap_enabled": False,
                    "obs_terms": [
                        {"name": "ang_vel", "dim": 3},
                        {"name": "gravity", "dim": 3},
                        {"name": "cmd", "dim": 3},
                        {"name": "dof_pos", "dim": 12},
                        {"name": "dof_vel", "dim": 12},
                        {"name": "actions", "dim": 12},
                    ],
                },
                "physical_checklist": {
                    "mujoco_dry_run_passed": True,
                    "wired_estop_verified": True,
                    "overhead_gantry_ready": False,
                },
            }
            p2 = Path(td) / "go2_ok.json"
            p2.write_text(json.dumps(d2), encoding="utf-8")
            self.assertTrue(audit_bundle_file(p2)["passed"])

    def test_h2x_and_b2_bundles_pass_validation(self) -> None:
        h2x_j = list(SIM2REAL_PROFILES["h2_x_31dof"]["joints"])
        b2_j = list(SIM2REAL_PROFILES["b2_12dof"]["joints"])
        h2x_bundle = {
            "bundle_id": "synthetic_h2x_walk_v1",
            "robot_profile": "h2_x_31dof",
            "mapping": {
                "sim_joint_order": h2x_j,
                "sdk2_joint_order": h2x_j,
                "default_joint_pos_rad": [0.0] * 31,
                "action_scale": 0.25,
            },
            "gains": {
                "policy_hz": 50,
                "low_level_hz": 500,
                "kp": [180.0] * 12 + [120.0] * 3 + [50.0] * 16,
                "kd": [5.0] * 12 + [4.0] * 3 + [2.0] * 16,
                "torque_limits_nm": [120.0] * 12 + [70.0] * 3 + [35.0] * 16,
                "damping_estop_kd": 6.0,
            },
            "obs_contract": {
                "history_len": 1,
                "expected_obs_dim": 102,
                "expected_action_dim": 31,
                "clip_obs": 100.0,
                "clip_actions": 10.0,
                "sim_quat_order": "wxyz",
                "sdk2_quat_order": "wxyz",
                "quat_remap_enabled": False,
                "obs_terms": [
                    {"name": "base_ang_vel", "dim": 3},
                    {"name": "projected_gravity", "dim": 3},
                    {"name": "velocity_commands", "dim": 3},
                    {"name": "joint_pos_rel", "dim": 31},
                    {"name": "joint_vel", "dim": 31},
                    {"name": "last_actions", "dim": 31},
                ],
            },
            "physical_checklist": {
                "mujoco_dry_run_passed": True,
                "wired_estop_verified": True,
                "overhead_gantry_ready": True,
            },
        }
        b2_bundle = {
            "bundle_id": "synthetic_b2_patrol_v1",
            "robot_profile": "b2_12dof",
            "mapping": {
                "sim_joint_order": b2_j,
                "sdk2_joint_order": b2_j,
                "default_joint_pos_rad": [0.0] * 12,
                "action_scale": 0.25,
            },
            "gains": {
                "policy_hz": 50,
                "low_level_hz": 500,
                "kp": [160.0] * 12,
                "kd": [5.0] * 12,
                "torque_limits_nm": [150.0] * 12,
                "damping_estop_kd": 4.0,
            },
            "obs_contract": {
                "history_len": 1,
                "expected_obs_dim": 45,
                "expected_action_dim": 12,
                "clip_obs": 80.0,
                "clip_actions": 10.0,
                "sim_quat_order": "wxyz",
                "sdk2_quat_order": "wxyz",
                "quat_remap_enabled": False,
                "obs_terms": [
                    {"name": "ang_vel", "dim": 3},
                    {"name": "gravity", "dim": 3},
                    {"name": "cmd", "dim": 3},
                    {"name": "dof_pos", "dim": 12},
                    {"name": "dof_vel", "dim": 12},
                    {"name": "actions", "dim": 12},
                ],
            },
            "physical_checklist": {
                "mujoco_dry_run_passed": True,
                "wired_estop_verified": True,
                "overhead_gantry_ready": False,
            },
        }
        with tempfile.TemporaryDirectory() as td:
            p_h2x = Path(td) / "h2x_ok.json"
            p_h2x.write_text(json.dumps(h2x_bundle), encoding="utf-8")
            self.assertTrue(audit_bundle_file(p_h2x)["passed"])

            p_b2 = Path(td) / "b2_ok.json"
            p_b2.write_text(json.dumps(b2_bundle), encoding="utf-8")
            self.assertTrue(audit_bundle_file(p_b2)["passed"])

    def test_bundle_rejects_profile_mismatch_across_sections(self) -> None:
        doc = json.loads((EXAMPLES_DIR / "sample_g1_bundle.json").read_text(encoding="utf-8"))
        doc["gains"]["robot_profile"] = "h2_x_31dof"
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "mismatch.json"
            p.write_text(json.dumps(doc), encoding="utf-8")
            self.assertFalse(audit_bundle_file(p)["passed"])

    def test_bundle_caps_errors_strictly_at_100(self) -> None:
        doc = json.loads((EXAMPLES_DIR / "sample_g1_bundle.json").read_text(encoding="utf-8"))
        # Generate >100 errors via bad obs_terms (128 malformed terms)
        doc["obs_contract"]["obs_terms"] = [{"name": "", "dim": -1} for _ in range(128)]
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "many_errs.json"
            p.write_text(json.dumps(doc), encoding="utf-8")
            res = audit_bundle_file(p)
            self.assertFalse(res["passed"])
            self.assertEqual(len(res["errors"]), 100)
            self.assertIn("truncated", res["errors"][-1])

    def test_cli_exit_0_across_all_5_subcommands(self) -> None:
        cmds = [
            ["profiles"],
            ["check-mapping", str(EXAMPLES_DIR / "sample_g1_mapping.json"), "--strict"],
            ["check-gains", str(EXAMPLES_DIR / "sample_g1_gains.json"), "--strict"],
            ["check-obs", str(EXAMPLES_DIR / "sample_g1_obs.json"), "--strict"],
            ["audit-bundle", str(EXAMPLES_DIR / "sample_g1_bundle.json"), "--strict"],
            ["audit-bundle", str(EXAMPLES_DIR / "sample_h2x_bundle.json"), "--strict"],
            ["audit-bundle", str(EXAMPLES_DIR / "sample_r1_7a_bundle.json"), "--strict"],
            ["check-presets", "--strict"],
        ]
        for c in cmds:
            proc = self._run_cli(*c)
            self.assertEqual(proc.returncode, 0, f"CLI failed for {c}: {proc.stdout} {proc.stderr}")
            self.assertIsInstance(json.loads(proc.stdout), dict)

    def test_cli_exit_1_under_strict_and_exit_2_on_input_error(self) -> None:
        doc = json.loads((EXAMPLES_DIR / "sample_g1_gains.json").read_text(encoding="utf-8"))
        doc["policy_hz"] = 60  # non-integer decimation with 500 Hz
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad_hz.json"
            p.write_text(json.dumps(doc), encoding="utf-8")
            p1 = self._run_cli("check-gains", str(p), "--strict")
            self.assertEqual(p1.returncode, 1)
            self.assertFalse(json.loads(p1.stdout)["passed"])

            p0 = self._run_cli("check-gains", str(p))
            self.assertEqual(p0.returncode, 0)
            self.assertFalse(json.loads(p0.stdout)["passed"])

        p2 = self._run_cli("check-gains", str(EXAMPLES_DIR / "missing.json"), "--strict")
        self.assertEqual(p2.returncode, 2)
        self.assertEqual(json.loads(p2.stdout)["error_code"], "FILE_NOT_FOUND")

        p3 = self._run_cli("check-gains", str(EXAMPLES_DIR / "sample_g1_gains.json"), "--safety-scale", "nan", "--strict")
        self.assertEqual(p3.returncode, 2)
        self.assertEqual(json.loads(p3.stdout)["error_code"], "INVALID_LIMIT")


if __name__ == "__main__":
    unittest.main()
