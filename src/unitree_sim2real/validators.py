"""Offline fail-closed Sim2Real pre-flight validators (mapping, PD gains, obs contract, full bundle)."""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

from unitree_sim2real.io_safety import (
    MAX_ID_LEN,
    InputValidationError,
    is_finite_number,
    load_json_exact,
    require_strict_bool,
    validate_safety_scale,
)
from unitree_sim2real.profiles import SIM2REAL_PROFILES

MAX_REPORTED_ERRORS = 100
MAX_OBS_TERMS = 128
MAX_HISTORY_LEN = 64
MAX_JOINT_LIST_LEN = 64
VALID_QUAT_ORDERS = frozenset({"wxyz", "xyzw"})


class _ErrorSink:
    """Strictly cap reported errors to MAX_REPORTED_ERRORS (100 entries max, never 101)."""

    def __init__(self, cap: int = MAX_REPORTED_ERRORS) -> None:
        self._cap = cap
        self.items: List[str] = []
        self._truncated = False

    def add(self, msg: str) -> None:
        if len(self.items) < self._cap:
            self.items.append(msg)
        elif not self._truncated:
            self.items[-1] = f"Diagnostic error limit ({self._cap}) reached; remaining errors truncated."
            self._truncated = True


def _validate_id_str(raw: Any, label: str, sink: _ErrorSink) -> Optional[str]:
    """Validate string type -> raw length <= MAX_ID_LEN BEFORE .strip() -> non-blank."""
    if not isinstance(raw, str):
        sink.add(f"{label} must be a non-empty string.")
        return None
    if len(raw) > MAX_ID_LEN:
        sink.add(f"{label} exceeds {MAX_ID_LEN}-character limit.")
        return None
    val = raw.strip()
    if not val:
        sink.add(f"{label} must not be blank.")
        return None
    return val


def _lookup_profile(doc: Mapping[str, Any], sink: _ErrorSink) -> Tuple[Optional[str], Optional[Mapping[str, Any]]]:
    raw_prof = doc.get("robot_profile")
    prof_id = _validate_id_str(raw_prof, "Field 'robot_profile'", sink)
    if prof_id is None:
        return None, None
    key = prof_id.lower()
    spec = SIM2REAL_PROFILES.get(key)
    if spec is None:
        sink.add(f"Unsupported robot_profile; expected one of {sorted(SIM2REAL_PROFILES)}.")
        return key, None
    return key, spec


def _check_mapping_doc(
    doc: Mapping[str, Any],
    safety_scale: Fraction,
    sink: _ErrorSink,
) -> Dict[str, Any]:
    prof_key, spec = _lookup_profile(doc, sink)
    sim_joints_raw = doc.get("sim_joint_order")
    sdk2_joints_raw = doc.get("sdk2_joint_order")

    if not isinstance(sim_joints_raw, list):
        sink.add("Field 'sim_joint_order' must be a list of joint names.")
        sim_joints_raw = []
    if not isinstance(sdk2_joints_raw, list):
        sink.add("Field 'sdk2_joint_order' must be a list of joint names.")
        sdk2_joints_raw = []

    if len(sim_joints_raw) > MAX_JOINT_LIST_LEN or len(sdk2_joints_raw) > MAX_JOINT_LIST_LEN:
        raise InputValidationError("BUDGET_EXCEEDED", f"Joint list exceeds {MAX_JOINT_LIST_LEN}-entry safety cap.")

    sim_names: List[str] = []
    sim_seen: set[str] = set()
    for idx, j in enumerate(sim_joints_raw):
        nm = _validate_id_str(j, f"sim_joint_order[{idx}]", sink)
        if nm is None:
            continue
        if nm in sim_seen:
            sink.add(f"Duplicate joint in sim_joint_order[{idx}]: '{nm}'.")
            continue
        sim_seen.add(nm)
        sim_names.append(nm)

    sdk2_names: List[str] = []
    sdk2_seen: set[str] = set()
    for idx, j in enumerate(sdk2_joints_raw):
        nm = _validate_id_str(j, f"sdk2_joint_order[{idx}]", sink)
        if nm is None:
            continue
        if nm in sdk2_seen:
            sink.add(f"Duplicate joint in sdk2_joint_order[{idx}]: '{nm}'.")
            continue
        sdk2_seen.add(nm)
        sdk2_names.append(nm)

    canonical_order_match = False
    sim_to_sdk2_indices: Optional[List[int]] = None

    if spec is not None:
        canonical = list(spec["joints"])
        dof = int(spec["dof"])
        if len(sim_joints_raw) != dof:
            sink.add(f"sim_joint_order length ({len(sim_joints_raw)}) != profile DoF ({dof}).")
        if len(sdk2_joints_raw) != dof:
            sink.add(f"sdk2_joint_order length ({len(sdk2_joints_raw)}) != profile DoF ({dof}).")

        if len(sdk2_names) == dof:
            if sdk2_names != canonical:
                sink.add("sdk2_joint_order does not match canonical unitree_sdk2 joint sequence for profile.")
            else:
                canonical_order_match = True

        if len(sim_names) == dof and len(sdk2_names) == dof:
            missing_in_sim = sorted(set(canonical) - set(sim_names))
            extra_in_sim = sorted(set(sim_names) - set(canonical))
            if missing_in_sim:
                sink.add(f"sim_joint_order missing {len(missing_in_sim)} profile joint(s) (first: '{missing_in_sim[0]}').")
            if extra_in_sim:
                sink.add(f"sim_joint_order contains {len(extra_in_sim)} unknown joint(s) (first: '{extra_in_sim[0]}').")
            if not missing_in_sim and not extra_in_sim and canonical_order_match:
                sdk2_index = {nm: i for i, nm in enumerate(sdk2_names)}
                sim_to_sdk2_indices = [sdk2_index[nm] for nm in sim_names]

        # Validate explicit sim_to_sdk2_map if provided (must exactly equal derived bijection)
        if "sim_to_sdk2_map" in doc:
            raw_map = doc["sim_to_sdk2_map"]
            if not isinstance(raw_map, list) or len(raw_map) != dof:
                sink.add(f"Field 'sim_to_sdk2_map' must be a list of {dof} integer indices.")
            else:
                parsed_map: List[int] = []
                map_ok = True
                for idx, val in enumerate(raw_map):
                    if isinstance(val, bool) or not isinstance(val, int) or not (0 <= val < dof):
                        sink.add(f"sim_to_sdk2_map[{idx}] must be an integer in [0, {dof - 1}].")
                        map_ok = False
                        break
                    parsed_map.append(val)
                if map_ok:
                    if len(set(parsed_map)) != dof:
                        sink.add("sim_to_sdk2_map is not a 1-to-1 permutation (duplicate indices).")
                    elif sim_to_sdk2_indices is not None and parsed_map != sim_to_sdk2_indices:
                        sink.add("Explicit sim_to_sdk2_map disagrees with sim_joint_order -> sdk2_joint_order bijection.")

        # Validate default_joint_pos_rad vector (exact Fraction bounds scaled by safety_scale)
        pos_cap = spec["max_abs_default_pos_rad"] * safety_scale
        def_pos = doc.get("default_joint_pos_rad")
        if not isinstance(def_pos, list) or len(def_pos) != dof:
            sink.add(f"Field 'default_joint_pos_rad' must be a list of {dof} finite numbers.")
        else:
            for idx, v in enumerate(def_pos):
                if not is_finite_number(v):
                    sink.add(f"default_joint_pos_rad[{idx}] must be a finite number.")
                elif abs(Fraction(v)) > pos_cap:
                    sink.add(f"default_joint_pos_rad[{idx}] exceeds scaled soft-limit envelope +/-{float(pos_cap):.3f} rad.")

        # Validate action_scale (scalar or per-joint vector)
        act_cap = spec["max_action_scale"] * safety_scale
        act_scale = doc.get("action_scale")
        if is_finite_number(act_scale):
            av = Fraction(act_scale)
            if av <= 0 or av > act_cap:
                sink.add(f"action_scale must be within (0, {float(act_cap):.3f}].")
        elif isinstance(act_scale, list) and len(act_scale) == dof:
            for idx, v in enumerate(act_scale):
                if not is_finite_number(v) or Fraction(v) <= 0 or Fraction(v) > act_cap:
                    sink.add(f"action_scale[{idx}] must be within (0, {float(act_cap):.3f}].")
        else:
            sink.add(f"Field 'action_scale' must be a positive finite number or length-{dof} list.")

    return {
        "robot_profile": prof_key,
        "sim_joint_count": len(sim_joints_raw),
        "sdk2_joint_count": len(sdk2_joints_raw),
        "canonical_sdk2_order_match": canonical_order_match,
        "reordered_joint_count": (
            sum(1 for i, dst in enumerate(sim_to_sdk2_indices) if i != dst)
            if sim_to_sdk2_indices is not None
            else None
        ),
    }


def _check_gains_doc(
    doc: Mapping[str, Any],
    safety_scale: Fraction,
    sink: _ErrorSink,
) -> Dict[str, Any]:
    prof_key, spec = _lookup_profile(doc, sink)

    policy_hz = doc.get("policy_hz")
    low_hz = doc.get("low_level_hz")
    decimation: Optional[int] = None

    pol_ok = (not isinstance(policy_hz, bool)) and isinstance(policy_hz, int) and policy_hz > 0
    low_ok = (not isinstance(low_hz, bool)) and isinstance(low_hz, int) and low_hz > 0
    if not pol_ok:
        sink.add("Field 'policy_hz' must be a positive integer (Hz).")
    if not low_ok:
        sink.add("Field 'low_level_hz' must be a positive integer (Hz).")

    if spec is not None:
        if pol_ok and not (spec["min_policy_hz"] <= policy_hz <= spec["max_policy_hz"]):
            sink.add(f"policy_hz={policy_hz} outside supported range [{spec['min_policy_hz']}, {spec['max_policy_hz']}] Hz.")
        if low_ok and low_hz not in spec["supported_low_level_hz"]:
            sink.add(f"low_level_hz={low_hz} not in supported set {list(spec['supported_low_level_hz'])} Hz.")
        if pol_ok and low_ok:
            if low_hz < policy_hz or (low_hz % policy_hz) != 0:
                sink.add(f"Non-integer control decimation: low_level_hz ({low_hz}) must be an exact positive multiple of policy_hz ({policy_hz}).")
            else:
                decimation = low_hz // policy_hz

        dof = int(spec["dof"])
        kp_cap = spec["max_kp"] * safety_scale
        kd_cap = spec["max_kd"] * safety_scale
        trq_cap = spec["max_torque_nm"] * safety_scale

        kp_list = doc.get("kp")
        kd_list = doc.get("kd")
        trq_list = doc.get("torque_limits_nm")

        kp_valid: Optional[List[Fraction]] = None
        if not isinstance(kp_list, list) or len(kp_list) != dof:
            sink.add(f"Field 'kp' must be a list of {dof} finite numbers.")
        else:
            kp_valid = []
            for idx, v in enumerate(kp_list):
                if not is_finite_number(v) or Fraction(v) < 0:
                    sink.add(f"kp[{idx}] must be a finite non-negative number.")
                    kp_valid = None
                    break
                fv = Fraction(v)
                if fv > kp_cap:
                    sink.add(f"kp[{idx}]={float(fv):.2f} exceeds scaled cap {float(kp_cap):.2f}.")
                kp_valid.append(fv)

        kd_valid: Optional[List[Fraction]] = None
        if not isinstance(kd_list, list) or len(kd_list) != dof:
            sink.add(f"Field 'kd' must be a list of {dof} finite numbers.")
        else:
            kd_valid = []
            for idx, v in enumerate(kd_list):
                if not is_finite_number(v) or Fraction(v) < 0:
                    sink.add(f"kd[{idx}] must be a finite non-negative number.")
                    kd_valid = None
                    break
                fv = Fraction(v)
                if fv > kd_cap:
                    sink.add(f"kd[{idx}]={float(fv):.2f} exceeds scaled cap {float(kd_cap):.2f}.")
                kd_valid.append(fv)

        if kp_valid is not None and kd_valid is not None:
            for idx in range(dof):
                if kp_valid[idx] > 0 and kd_valid[idx] == 0:
                    sink.add(f"Joint {idx} has kp > 0 with zero damping kd == 0 (undamped oscillation risk).")

        if not isinstance(trq_list, list) or len(trq_list) != dof:
            sink.add(f"Field 'torque_limits_nm' must be a list of {dof} finite numbers.")
        else:
            for idx, v in enumerate(trq_list):
                if not is_finite_number(v) or Fraction(v) <= 0:
                    sink.add(f"torque_limits_nm[{idx}] must be a finite positive number.")
                elif Fraction(v) > trq_cap:
                    sink.add(f"torque_limits_nm[{idx}]={float(v):.2f} exceeds scaled cap {float(trq_cap):.2f} Nm.")

        # Safe damping E-stop floor
        estop_kd = doc.get("damping_estop_kd")
        if not is_finite_number(estop_kd):
            sink.add("Field 'damping_estop_kd' must be a finite number.")
        else:
            ekd = Fraction(estop_kd)
            if ekd < spec["min_damping_estop_kd"] or ekd > kd_cap:
                sink.add(
                    f"damping_estop_kd={float(ekd):.2f} must be within [{float(spec['min_damping_estop_kd']):.2f}, {float(kd_cap):.2f}]."
                )

    return {
        "robot_profile": prof_key,
        "policy_hz": policy_hz if pol_ok else None,
        "low_level_hz": low_hz if low_ok else None,
        "decimation": decimation,
        "safety_scale": float(safety_scale),
    }


def _check_obs_doc(doc: Mapping[str, Any], sink: _ErrorSink) -> Dict[str, Any]:
    prof_key, spec = _lookup_profile(doc, sink)

    terms_raw = doc.get("obs_terms")
    if not isinstance(terms_raw, list) or not terms_raw:
        sink.add("Field 'obs_terms' must be a non-empty list of {name, dim} objects.")
        terms_raw = []
    if len(terms_raw) > MAX_OBS_TERMS:
        raise InputValidationError("BUDGET_EXCEEDED", f"obs_terms count ({len(terms_raw)}) exceeds cap ({MAX_OBS_TERMS}).")

    hist = doc.get("history_len")
    hist_ok = (not isinstance(hist, bool)) and isinstance(hist, int) and (1 <= hist <= MAX_HISTORY_LEN)
    if not hist_ok:
        sink.add(f"Field 'history_len' must be an integer in [1, {MAX_HISTORY_LEN}].")

    exp_obs = doc.get("expected_obs_dim")
    exp_obs_ok = (not isinstance(exp_obs, bool)) and isinstance(exp_obs, int) and (1 <= exp_obs <= 1_000_000)
    if not exp_obs_ok:
        sink.add("Field 'expected_obs_dim' must be a positive integer.")

    exp_act = doc.get("expected_action_dim")
    exp_act_ok = (not isinstance(exp_act, bool)) and isinstance(exp_act, int) and (1 <= exp_act <= MAX_JOINT_LIST_LEN)
    if not exp_act_ok:
        sink.add("Field 'expected_action_dim' must be a positive integer.")

    seen_terms: set[str] = set()
    step_dim = 0
    terms_valid = True
    for idx, term in enumerate(terms_raw):
        if not isinstance(term, dict):
            sink.add(f"obs_terms[{idx}] must be a JSON object.")
            terms_valid = False
            continue
        tname = _validate_id_str(term.get("name"), f"obs_terms[{idx}].name", sink)
        if tname is None:
            terms_valid = False
        elif tname in seen_terms:
            sink.add(f"Duplicate observation term name at obs_terms[{idx}]: '{tname}'.")
            terms_valid = False
        else:
            seen_terms.add(tname)

        tdim = term.get("dim")
        if isinstance(tdim, bool) or not isinstance(tdim, int) or not (1 <= tdim <= 10_000):
            sink.add(f"obs_terms[{idx}].dim must be an integer in [1, 10000].")
            terms_valid = False
        else:
            step_dim += tdim

    computed_obs_dim: Optional[int] = None
    if terms_valid and terms_raw and hist_ok:
        computed_obs_dim = step_dim * hist
        if exp_obs_ok and computed_obs_dim != exp_obs:
            sink.add(
                f"Observation dimension mismatch: sum(obs_terms) * history_len = {step_dim} * {hist} = {computed_obs_dim} != expected_obs_dim ({exp_obs})."
            )

    if spec is not None and exp_act_ok and exp_act != int(spec["dof"]):
        sink.add(f"expected_action_dim ({exp_act}) != profile DoF ({int(spec['dof'])}).")

    clip_obs = doc.get("clip_obs")
    if not is_finite_number(clip_obs) or Fraction(clip_obs) <= 0 or Fraction(clip_obs) > Fraction("1000"):
        sink.add("Field 'clip_obs' must be a finite number in (0, 1000].")

    clip_act = doc.get("clip_actions")
    if not is_finite_number(clip_act) or Fraction(clip_act) <= 0 or Fraction(clip_act) > Fraction("100"):
        sink.add("Field 'clip_actions' must be a finite number in (0, 100].")

    sim_q = _validate_id_str(doc.get("sim_quat_order"), "Field 'sim_quat_order'", sink)
    sdk2_q = _validate_id_str(doc.get("sdk2_quat_order"), "Field 'sdk2_quat_order'", sink)
    sim_q_l = sim_q.lower() if sim_q else None
    sdk2_q_l = sdk2_q.lower() if sdk2_q else None

    if sim_q_l is not None and sim_q_l not in VALID_QUAT_ORDERS:
        sink.add(f"Unsupported sim_quat_order; expected one of {sorted(VALID_QUAT_ORDERS)}.")
    if sdk2_q_l is not None and sdk2_q_l not in VALID_QUAT_ORDERS:
        sink.add(f"Unsupported sdk2_quat_order; expected one of {sorted(VALID_QUAT_ORDERS)}.")
    if spec is not None and sdk2_q_l in VALID_QUAT_ORDERS and sdk2_q_l != spec["sdk2_quat_order"]:
        sink.add(f"sdk2_quat_order='{sdk2_q_l}' disagrees with unitree_sdk2 convention '{spec['sdk2_quat_order']}'.")

    try:
        quat_remap = require_strict_bool(doc.get("quat_remap_enabled"), "quat_remap_enabled")
    except InputValidationError as exc:
        sink.add(exc.message)
        quat_remap = False

    if sim_q_l in VALID_QUAT_ORDERS and sdk2_q_l in VALID_QUAT_ORDERS:
        if sim_q_l != sdk2_q_l and not quat_remap:
            sink.add(f"Quaternion order mismatch (sim={sim_q_l}, sdk2={sdk2_q_l}) with quat_remap_enabled=false.")
        if sim_q_l == sdk2_q_l and quat_remap:
            sink.add(f"quat_remap_enabled=true when sim and sdk2 already share '{sim_q_l}' (double-swap hazard).")

    return {
        "robot_profile": prof_key,
        "term_count": len(terms_raw),
        "history_len": hist if hist_ok else None,
        "computed_obs_dim": computed_obs_dim,
        "expected_obs_dim": exp_obs if exp_obs_ok else None,
        "expected_action_dim": exp_act if exp_act_ok else None,
        "quat_remap_enabled": quat_remap,
    }


def check_mapping_file(
    path: Path,
    safety_scale: float = 0.90,
    root_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Validate a standalone Sim2Real joint mapping JSON file."""
    scale = validate_safety_scale(safety_scale, "safety_scale")
    doc = load_json_exact(path, root_dir=root_dir)
    sink = _ErrorSink()
    meta = _check_mapping_doc(doc, scale, sink)
    return {
        "schema": "unitree_sim2real_mapping/1.0",
        "command": "check-mapping",
        "file": path.name,
        "safety_scale": float(scale),
        **meta,
        "passed": len(sink.items) == 0,
        "errors": sink.items,
    }


def check_gains_file(
    path: Path,
    safety_scale: float = 0.90,
    root_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Validate a standalone Sim2Real PD gain & decimation JSON file."""
    scale = validate_safety_scale(safety_scale, "safety_scale")
    doc = load_json_exact(path, root_dir=root_dir)
    sink = _ErrorSink()
    meta = _check_gains_doc(doc, scale, sink)
    return {
        "schema": "unitree_sim2real_gains/1.0",
        "command": "check-gains",
        "threshold_basis": "synthetic_qa_defaults (confirm against official Unitree SKU specs before hardware runs)",
        "file": path.name,
        **meta,
        "passed": len(sink.items) == 0,
        "errors": sink.items,
    }


def check_obs_file(path: Path, root_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Validate a standalone Sim2Real observation/action contract JSON file."""
    doc = load_json_exact(path, root_dir=root_dir)
    sink = _ErrorSink()
    meta = _check_obs_doc(doc, sink)
    return {
        "schema": "unitree_sim2real_obs/1.0",
        "command": "check-obs",
        "file": path.name,
        **meta,
        "passed": len(sink.items) == 0,
        "errors": sink.items,
    }


def audit_bundle_file(
    path: Path,
    safety_scale: float = 0.90,
    root_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Audit a complete Sim2Real deployment bundle (mapping + gains + obs + physical safety checklist)."""
    scale = validate_safety_scale(safety_scale, "safety_scale")
    doc = load_json_exact(path, root_dir=root_dir)
    sink = _ErrorSink()

    bundle_id = _validate_id_str(doc.get("bundle_id"), "Field 'bundle_id'", sink)
    prof_key, spec = _lookup_profile(doc, sink)

    def _sub_obj(section_name: str) -> Optional[Dict[str, Any]]:
        sec = doc.get(section_name)
        if not isinstance(sec, dict):
            sink.add(f"Bundle missing required '{section_name}' object.")
            return None
        if "robot_profile" in sec:
            sub_prof = _validate_id_str(sec.get("robot_profile"), f"{section_name}.robot_profile", sink)
            if sub_prof is not None and prof_key is not None and sub_prof.lower() != prof_key:
                sink.add(f"{section_name}.robot_profile ('{sub_prof.lower()}') disagrees with bundle robot_profile ('{prof_key}').")
        merged = dict(sec)
        if "robot_profile" not in merged and prof_key is not None:
            merged["robot_profile"] = prof_key
        return merged

    map_sec = _sub_obj("mapping")
    gain_sec = _sub_obj("gains")
    obs_sec = _sub_obj("obs_contract")

    map_meta = _check_mapping_doc(map_sec, scale, sink) if map_sec is not None else None
    gain_meta = _check_gains_doc(gain_sec, scale, sink) if gain_sec is not None else None
    obs_meta = _check_obs_doc(obs_sec, sink) if obs_sec is not None else None

    # Physical pre-deployment safety checklist (fail-closed)
    checklist = doc.get("physical_checklist")
    checklist_ok = False
    if not isinstance(checklist, dict):
        sink.add("Bundle missing required 'physical_checklist' object.")
    else:
        mujoco_ok = False
        estop_ok = False
        gantry_ok = False
        try:
            mujoco_ok = require_strict_bool(checklist.get("mujoco_dry_run_passed"), "physical_checklist.mujoco_dry_run_passed")
            if not mujoco_ok:
                sink.add("physical_checklist.mujoco_dry_run_passed must be true before physical deployment.")
        except InputValidationError as exc:
            sink.add(exc.message)

        try:
            estop_ok = require_strict_bool(checklist.get("wired_estop_verified"), "physical_checklist.wired_estop_verified")
            if not estop_ok:
                sink.add("physical_checklist.wired_estop_verified must be true before physical deployment.")
        except InputValidationError as exc:
            sink.add(exc.message)

        try:
            gantry_ok = require_strict_bool(checklist.get("overhead_gantry_ready"), "physical_checklist.overhead_gantry_ready")
            if spec is not None and spec["gantry_required"] and not gantry_ok:
                sink.add("Bipedal humanoid profile requires physical_checklist.overhead_gantry_ready=true.")
        except InputValidationError as exc:
            sink.add(exc.message)

        checklist_ok = mujoco_ok and estop_ok and (gantry_ok or (spec is not None and not spec["gantry_required"]))

    return {
        "schema": "unitree_sim2real_bundle/1.0",
        "command": "audit-bundle",
        "threshold_basis": "synthetic_qa_defaults (confirm against official Unitree SKU specs and unitree_mujoco before physical deployment)",
        "file": path.name,
        "bundle_id": bundle_id,
        "robot_profile": prof_key,
        "safety_scale": float(scale),
        "mapping": map_meta,
        "gains": gain_meta,
        "obs_contract": obs_meta,
        "physical_checklist_passed": checklist_ok,
        "passed": len(sink.items) == 0,
        "errors": sink.items,
    }
