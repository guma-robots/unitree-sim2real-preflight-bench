"""Unified `unitree-sim2real` CLI entrypoint for offline Sim2Real pre-flight checks."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, NoReturn, Optional

from unitree_sim2real import __version__
from unitree_sim2real.io_safety import InputValidationError
from unitree_sim2real.profiles import list_profiles
from unitree_sim2real.validators import (
    audit_bundle_file,
    check_gains_file,
    check_mapping_file,
    check_obs_file,
)


class StructuredArgumentParser(argparse.ArgumentParser):
    """Emit ASCII-safe structured JSON on CLI argument errors and exit with code 2."""

    def error(self, message: str) -> NoReturn:
        payload = {
            "schema": "unitree_sim2real_error/1.0",
            "command": None,
            "passed": False,
            "error_code": "INVALID_CLI_ARGUMENT",
            "message": message,
        }
        print(json.dumps(payload, indent=2, ensure_ascii=True, allow_nan=False))
        raise SystemExit(2)


def _emit(payload: Dict[str, Any]) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=True, allow_nan=False))


def build_parser() -> argparse.ArgumentParser:
    parser = StructuredArgumentParser(
        prog="unitree-sim2real",
        description="Zero-dependency offline Sim2Real pre-flight validator for Isaac Lab / MuJoCo / unitree_sdk2.",
    )
    parser.add_argument("--version", action="version", version=f"unitree-sim2real-preflight-bench {__version__}")

    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_prof = sub.add_parser("profiles", help="List built-in immutable synthetic Unitree Sim2Real QA profiles.")
    p_prof.add_argument("--morphology", choices=["humanoid", "quadruped"], default=None, help="Filter by morphology.")

    p_map = sub.add_parser("check-mapping", help="Validate Sim-to-SDK2 joint order bijection, default poses, and action scale.")
    p_map.add_argument("file", type=Path, help="Path to joint mapping JSON file.")
    p_map.add_argument("--safety-scale", type=str, default="0.90", help="Exact decimal safety scale in (0, 1.0] (default: 0.90).")
    p_map.add_argument("--strict", action="store_true", help="Exit 1 if validation fails.")

    p_gain = sub.add_parser("check-gains", help="Validate PD kp/kd gains, torque caps, damping E-stop floor, and Hz decimation.")
    p_gain.add_argument("file", type=Path, help="Path to PD gains JSON file.")
    p_gain.add_argument("--safety-scale", type=str, default="0.90", help="Exact decimal safety scale in (0, 1.0] (default: 0.90).")
    p_gain.add_argument("--strict", action="store_true", help="Exit 1 if validation fails.")

    p_obs = sub.add_parser("check-obs", help="Validate policy observation dimension sum, history, clip bounds, and quaternion order.")
    p_obs.add_argument("file", type=Path, help="Path to observation contract JSON file.")
    p_obs.add_argument("--strict", action="store_true", help="Exit 1 if validation fails.")

    p_bun = sub.add_parser("audit-bundle", help="Audit a complete Sim2Real bundle (mapping + gains + obs + physical checklist).")
    p_bun.add_argument("file", type=Path, help="Path to Sim2Real bundle JSON file.")
    p_bun.add_argument("--safety-scale", type=str, default="0.90", help="Exact decimal safety scale in (0, 1.0] (default: 0.90).")
    p_bun.add_argument("--strict", action="store_true", help="Exit 1 if audit fails.")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        cmd = args.subcommand
        if cmd == "profiles":
            _emit(list_profiles(morphology=args.morphology))
            return 0
        if cmd == "check-mapping":
            res = check_mapping_file(args.file, safety_scale=args.safety_scale)
        elif cmd == "check-gains":
            res = check_gains_file(args.file, safety_scale=args.safety_scale)
        elif cmd == "check-obs":
            res = check_obs_file(args.file)
        elif cmd == "audit-bundle":
            res = audit_bundle_file(args.file, safety_scale=args.safety_scale)
        else:
            raise InputValidationError("UNKNOWN_SUBCOMMAND", f"Unknown subcommand: {cmd}")

        _emit(res)
        if getattr(args, "strict", False) and not res.get("passed", False):
            return 1
        return 0

    except InputValidationError as exc:
        err_payload = {
            "schema": "unitree_sim2real_error/1.0",
            "command": getattr(args, "subcommand", None),
            "passed": False,
            "error_code": exc.code,
            "message": exc.message,
        }
        _emit(err_payload)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
