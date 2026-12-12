"""Immutable synthetic conservative offline QA profiles for Unitree Sim2Real pre-flight checks.

Numeric envelopes are synthetic offline QA defaults rather than vendor-certified hardware
ratings; confirm all limits against official Unitree SKU datasheets and unitree_mujoco
before running on physical hardware.
"""

from __future__ import annotations

from fractions import Fraction
from types import MappingProxyType
from typing import Any, Dict, List, Mapping, Optional, Tuple

_G1_29DOF_JOINTS: Tuple[str, ...] = (
    "left_hip_pitch_joint", "left_hip_roll_joint", "left_hip_yaw_joint",
    "left_knee_joint", "left_ankle_pitch_joint", "left_ankle_roll_joint",
    "right_hip_pitch_joint", "right_hip_roll_joint", "right_hip_yaw_joint",
    "right_knee_joint", "right_ankle_pitch_joint", "right_ankle_roll_joint",
    "waist_yaw_joint", "waist_roll_joint", "waist_pitch_joint",
    "left_shoulder_pitch_joint", "left_shoulder_roll_joint", "left_shoulder_yaw_joint",
    "left_elbow_joint", "left_wrist_roll_joint", "left_wrist_pitch_joint", "left_wrist_yaw_joint",
    "right_shoulder_pitch_joint", "right_shoulder_roll_joint", "right_shoulder_yaw_joint",
    "right_elbow_joint", "right_wrist_roll_joint", "right_wrist_pitch_joint", "right_wrist_yaw_joint",
)

# Exact 31 actuated joints from unitreerobotics/unitree_ros: robots/h2x_description/h2x_YH.urdf (51 links, 50 joints total)
_H2X_31DOF_JOINTS: Tuple[str, ...] = (
    "left_hip_pitch_joint", "left_hip_roll_joint", "left_hip_yaw_joint",
    "left_knee_joint", "left_ankle_pitch_joint", "left_ankle_roll_joint",
    "right_hip_pitch_joint", "right_hip_roll_joint", "right_hip_yaw_joint",
    "right_knee_joint", "right_ankle_pitch_joint", "right_ankle_roll_joint",
    "waist_yaw_joint", "waist_roll_joint", "waist_pitch_joint",
    "head_pitch_joint", "head_yaw_joint",
    "left_shoulder_pitch_joint", "left_shoulder_roll_joint", "left_shoulder_yaw_joint",
    "left_elbow_joint", "left_wrist_roll_joint", "left_wrist_pitch_joint", "left_wrist_yaw_joint",
    "right_shoulder_pitch_joint", "right_shoulder_roll_joint", "right_shoulder_yaw_joint",
    "right_elbow_joint", "right_wrist_roll_joint", "right_wrist_pitch_joint", "right_wrist_yaw_joint",
)

_R1_26DOF_JOINTS: Tuple[str, ...] = (
    "left_hip_pitch_joint", "left_hip_roll_joint", "left_hip_yaw_joint",
    "left_knee_joint", "left_ankle_pitch_joint", "left_ankle_roll_joint",
    "right_hip_pitch_joint", "right_hip_roll_joint", "right_hip_yaw_joint",
    "right_knee_joint", "right_ankle_pitch_joint", "right_ankle_roll_joint",
    "waist_yaw_joint", "waist_pitch_joint",
    "left_shoulder_pitch_joint", "left_shoulder_roll_joint", "left_shoulder_yaw_joint",
    "left_elbow_joint", "left_wrist_roll_joint", "left_wrist_yaw_joint",
    "right_shoulder_pitch_joint", "right_shoulder_roll_joint", "right_shoulder_yaw_joint",
    "right_elbow_joint", "right_wrist_roll_joint", "right_wrist_yaw_joint",
)

# Dual 7-DoF manipulation arms (Unitree R1-7a household & bimanual skill suite)
_R1_7A_14DOF_JOINTS: Tuple[str, ...] = (
    "left_arm_j1_joint", "left_arm_j2_joint", "left_arm_j3_joint",
    "left_arm_j4_joint", "left_arm_j5_joint", "left_arm_j6_joint", "left_arm_j7_joint",
    "right_arm_j1_joint", "right_arm_j2_joint", "right_arm_j3_joint",
    "right_arm_j4_joint", "right_arm_j5_joint", "right_arm_j6_joint", "right_arm_j7_joint",
)

_QUADRUPED_12DOF_JOINTS: Tuple[str, ...] = (
    "FR_hip_joint", "FR_thigh_joint", "FR_calf_joint",
    "FL_hip_joint", "FL_thigh_joint", "FL_calf_joint",
    "RR_hip_joint", "RR_thigh_joint", "RR_calf_joint",
    "RL_hip_joint", "RL_thigh_joint", "RL_calf_joint",
)

SIM2REAL_PROFILES: Mapping[str, Mapping[str, Any]] = MappingProxyType({
    "g1_29dof": MappingProxyType({
        "platform": "Unitree G1 / G1 EDU / G1+ (29-DoF)",
        "morphology": "humanoid",
        "gantry_required": True,
        "dof": 29,
        "joints": _G1_29DOF_JOINTS,
        "max_kp": Fraction("300"),
        "max_kd": Fraction("15"),
        "min_damping_estop_kd": Fraction("2"),
        "max_torque_nm": Fraction("120"),
        "max_action_scale": Fraction("1.0"),
        "max_abs_default_pos_rad": Fraction("3.15"),
        "min_policy_hz": 20,
        "max_policy_hz": 200,
        "supported_low_level_hz": (200, 500, 1000),
        "sdk2_quat_order": "wxyz",
    }),
    "h2_x_31dof": MappingProxyType({
        "platform": "Unitree H2 / H2-X (31-DoF · h2x_YH.urdf)",
        "morphology": "humanoid",
        "gantry_required": True,
        "dof": 31,
        "urdf_source_ref": "unitreerobotics/unitree_ros:robots/h2x_description/h2x_YH.urdf",
        "joints": _H2X_31DOF_JOINTS,
        "max_kp": Fraction("400"),
        "max_kd": Fraction("20"),
        "min_damping_estop_kd": Fraction("3"),
        "max_torque_nm": Fraction("180"),
        "max_action_scale": Fraction("1.0"),
        "max_abs_default_pos_rad": Fraction("3.15"),
        "min_policy_hz": 20,
        "max_policy_hz": 200,
        "supported_low_level_hz": (200, 500, 1000),
        "sdk2_quat_order": "wxyz",
    }),
    "r1_26dof": MappingProxyType({
        "platform": "Unitree R1 / R1-D (26-DoF Compact Humanoid)",
        "morphology": "humanoid",
        "gantry_required": True,
        "dof": 26,
        "joints": _R1_26DOF_JOINTS,
        "max_kp": Fraction("180"),
        "max_kd": Fraction("10"),
        "min_damping_estop_kd": Fraction("1.5"),
        "max_torque_nm": Fraction("80"),
        "max_action_scale": Fraction("1.0"),
        "max_abs_default_pos_rad": Fraction("3.15"),
        "min_policy_hz": 20,
        "max_policy_hz": 200,
        "supported_low_level_hz": (200, 500),
        "sdk2_quat_order": "wxyz",
    }),
    "r1_7a_14dof": MappingProxyType({
        "platform": "Unitree R1-7a Dual 7-DoF Arm Kit (14-DoF)",
        "morphology": "bimanual_arm",
        "gantry_required": False,
        "dof": 14,
        "joints": _R1_7A_14DOF_JOINTS,
        "max_kp": Fraction("120"),
        "max_kd": Fraction("8"),
        "min_damping_estop_kd": Fraction("1"),
        "max_torque_nm": Fraction("50"),
        "max_action_scale": Fraction("0.8"),
        "max_abs_default_pos_rad": Fraction("3.15"),
        "min_policy_hz": 20,
        "max_policy_hz": 200,
        "supported_low_level_hz": (200, 500),
        "sdk2_quat_order": "wxyz",
    }),
    "go2_12dof": MappingProxyType({
        "platform": "Unitree Go2 EDU (12-DoF)",
        "morphology": "quadruped",
        "gantry_required": False,
        "dof": 12,
        "joints": _QUADRUPED_12DOF_JOINTS,
        "max_kp": Fraction("80"),
        "max_kd": Fraction("5"),
        "min_damping_estop_kd": Fraction("1"),
        "max_torque_nm": Fraction("45"),
        "max_action_scale": Fraction("0.8"),
        "max_abs_default_pos_rad": Fraction("3.15"),
        "min_policy_hz": 25,
        "max_policy_hz": 200,
        "supported_low_level_hz": (200, 500),
        "sdk2_quat_order": "wxyz",
    }),
    "b2_12dof": MappingProxyType({
        "platform": "Unitree B2 / B2-Ex (12-DoF)",
        "morphology": "quadruped",
        "gantry_required": False,
        "dof": 12,
        "joints": _QUADRUPED_12DOF_JOINTS,
        "max_kp": Fraction("300"),
        "max_kd": Fraction("15"),
        "min_damping_estop_kd": Fraction("2"),
        "max_torque_nm": Fraction("200"),
        "max_action_scale": Fraction("0.8"),
        "max_abs_default_pos_rad": Fraction("3.15"),
        "min_policy_hz": 25,
        "max_policy_hz": 200,
        "supported_low_level_hz": (200, 500),
        "sdk2_quat_order": "wxyz",
    }),
})


def list_profiles(morphology: Optional[str] = None) -> Dict[str, Any]:
    """Return defensive JSON-safe copies of all immutable Sim2Real profiles."""
    morph_norm = (morphology or "").strip().lower()
    rows: List[Dict[str, Any]] = []
    for slug, spec in SIM2REAL_PROFILES.items():
        if morph_norm and spec["morphology"] != morph_norm:
            continue
        rows.append({
            "profile": slug,
            "platform": spec["platform"],
            "morphology": spec["morphology"],
            "gantry_required": spec["gantry_required"],
            "dof": spec["dof"],
            "max_kp": float(spec["max_kp"]),
            "max_kd": float(spec["max_kd"]),
            "min_damping_estop_kd": float(spec["min_damping_estop_kd"]),
            "max_torque_nm": float(spec["max_torque_nm"]),
            "supported_low_level_hz": list(spec["supported_low_level_hz"]),
            "sdk2_quat_order": spec["sdk2_quat_order"],
            "joint_count": len(spec["joints"]),
        })
    return {
        "schema": "unitree_sim2real_profiles/1.0",
        "threshold_basis": "synthetic_qa_defaults (confirm against official Unitree SKU specs and unitree_mujoco before physical deployment)",
        "filter_morphology": morph_norm or None,
        "count": len(rows),
        "profiles": rows,
    }
