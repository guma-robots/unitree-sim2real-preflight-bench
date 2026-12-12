"""Unified `unitree-sim2real` & `cyclonedds-doctor` CLI entrypoints (v2.0.0)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, NoReturn, Optional

from unitree_sim2real import __version__
from unitree_sim2real.cyclonedds_doctor import (
    diagnose_cyclonedds,
    generate_cyclonedds_xml,
    run_udp_probe_suite,
    scaffold_docker_stack,
)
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


def _add_diagnose_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--iface", type=str, default=None, help="Target robot-facing NIC (e.g. eth0, enp3s0).")
    p.add_argument("--robot", type=str, default="g1", help="Target Unitree robot: g1, h2x, go2, b2 (default: g1).")
    p.add_argument("--domain-id", type=int, default=0, help="Expected ROS_DOMAIN_ID (default: 0).")
    p.add_argument("--skip-multicast", action="store_true", help="Skip host-local UDP multicast probe.")
    p.add_argument("--redact-ips", action="store_true", help="Redact non-loopback IPv4 octets before sharing diagnostics.")
    p.add_argument("--strict", action="store_true", help="Exit 1 if any diagnostic error is found.")


def _add_generate_xml_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--iface", type=str, required=True, help="Wired robot-facing NIC name (e.g. eth0, enp3s0).")
    p.add_argument("--robot", type=str, default="g1", help="Target Unitree robot: g1, h2x, go2, b2 (default: g1).")
    p.add_argument("--domain-id", type=int, default=0, help="CycloneDDS / ROS_DOMAIN_ID (default: 0).")
    p.add_argument("--multicast", choices=["default", "true", "false"], default="default", help="Multicast policy (default: default).")
    p.add_argument("--peer-ip", action="append", default=[], help="Optional unicast peer IPv4 (repeatable for switches blocking multicast).")
    p.add_argument("--min-rcvbuf-mb", type=int, default=None, help="Optional hard SocketReceiveBufferSize min in MB (only set after tuning sysctl rmem_max/wmem_max).")
    p.add_argument("--out", type=Path, default=None, help="Write generated cyclonedds.xml to file.")
    p.add_argument("--raw-xml", action="store_true", help="Print raw XML instead of JSON metadata.")


def _add_udp_probe_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--count", type=int, default=5, help="Number of host-local UDP probe samples in [1, 50] (default: 5).")
    p.add_argument("--skip-multicast", action="store_true", help="Skip host-local multicast (TTL=0) probe.")
    p.add_argument("--strict", action="store_true", help="Exit 1 if any UDP probe fails.")


def _add_init_docker_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--out-dir", type=Path, required=True, help="Directory to write cyclonedds.xml, docker-compose.yml & env.sh.")
    p.add_argument("--iface", type=str, required=True, help="Wired robot-facing NIC name (e.g. eth0, enp3s0).")
    p.add_argument("--robot", type=str, default="g1", help="Target Unitree robot: g1, h2x, go2, b2 (default: g1).")
    p.add_argument("--domain-id", type=int, default=0, help="ROS_DOMAIN_ID (default: 0).")
    p.add_argument("--ros-distro", choices=["humble", "jazzy"], default="humble", help="ROS 2 distro (default: humble).")
    p.add_argument("--peer-ip", action="append", default=[], help="Optional unicast peer IPv4 (repeatable).")


def build_parser() -> argparse.ArgumentParser:
    parser = StructuredArgumentParser(
        prog="unitree-sim2real",
        description="Sim2Real pre-flight validator & CycloneDDS/ROS 2 network doctor for Unitree G1, H2-X, Go2, and B2.",
    )
    parser.add_argument("--version", action="version", version=f"unitree-sim2real-preflight-bench {__version__}")

    sub = parser.add_subparsers(dest="subcommand", required=True)

    # v1.0.0 backward-compatible commands
    p_prof = sub.add_parser("profiles", help="List built-in immutable synthetic Unitree Sim2Real QA profiles.")
    p_prof.add_argument("--morphology", choices=["humanoid", "quadruped", "bimanual_arm"], default=None, help="Filter by morphology.")

    p_pre = sub.add_parser("check-presets", help="Run Sim2Real preflight checks across all built-in example bundles (G1, H2-X, R1-7a).")
    p_pre.add_argument("--examples-dir", type=Path, default=None, help="Optional examples directory containing sample_*_bundle.json.")
    p_pre.add_argument("--safety-scale", type=str, default="0.90", help="Exact decimal safety scale in (0, 1.0] (default: 0.90).")
    p_pre.add_argument("--strict", action="store_true", help="Exit 1 if any bundle fails audit.")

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

    # v2.0.0 CycloneDDS Doctor commands
    _add_diagnose_args(sub.add_parser("dds-diagnose", help="Diagnose local NICs, MTU, UDP loopback/multicast & RMW_IMPLEMENTATION conflicts."))
    _add_generate_xml_args(sub.add_parser("dds-xml", help="Generate a pitfall-proof cyclonedds.xml for Unitree G1/H2-X/Go2/B2."))
    _add_udp_probe_args(sub.add_parser("dds-udp-probe", help="Run multi-sample host-local UDP loopback & multicast (TTL=0) latency probes."))
    _add_init_docker_args(sub.add_parser("dds-init-docker", help="Scaffold a turnkey ROS 2 Humble/Jazzy + CycloneDDS docker-compose stack."))

    return parser


def build_doctor_parser() -> argparse.ArgumentParser:
    parser = StructuredArgumentParser(
        prog="cyclonedds-doctor",
        description="Diagnose Unitree ROS 2 / CycloneDDS NIC, MTU, UDP multicast & RMW issues, generate cyclonedds.xml & Docker stacks.",
    )
    parser.add_argument("--version", action="version", version=f"cyclonedds-doctor {__version__}")
    sub = parser.add_subparsers(dest="subcommand", required=True)
    _add_diagnose_args(sub.add_parser("diagnose", help="Diagnose local NICs, MTU, UDP loopback/multicast & RMW_IMPLEMENTATION conflicts."))
    _add_generate_xml_args(sub.add_parser("generate-xml", help="Generate a pitfall-proof cyclonedds.xml for Unitree G1/H2-X/Go2/B2."))
    _add_udp_probe_args(sub.add_parser("udp-probe", help="Run multi-sample host-local UDP loopback & multicast (TTL=0) latency probes."))
    _add_init_docker_args(sub.add_parser("init-docker", help="Scaffold a turnkey ROS 2 Humble/Jazzy + CycloneDDS docker-compose stack."))
    return parser


def _dispatch(args: argparse.Namespace) -> int:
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
    elif cmd == "check-presets":
        ex_dir = args.examples_dir or (Path(__file__).resolve().parents[2] / "examples")
        if not ex_dir.is_dir():
            raise InputValidationError("FILE_NOT_FOUND", f"Examples directory not found: {ex_dir}")
        bundles = sorted(ex_dir.glob("sample_*_bundle.json"))
        if not bundles:
            raise InputValidationError("FILE_NOT_FOUND", f"No sample_*_bundle.json files found in {ex_dir}")
        results = []
        for bp in bundles:
            aud = audit_bundle_file(bp, safety_scale=args.safety_scale)
            results.append({"file": bp.name, "robot_profile": aud.get("robot_profile"), "passed": aud.get("passed"), "error_count": len(aud.get("errors", []))})
        res = {
            "schema": "unitree_sim2real_presets/2.1",
            "examples_dir": str(ex_dir),
            "total": len(results),
            "passed_count": sum(1 for r in results if r["passed"]),
            "passed": all(r["passed"] for r in results),
            "bundles": results,
        }
    elif cmd in ("diagnose", "dds-diagnose"):
        res = diagnose_cyclonedds(
            iface=args.iface,
            expected_domain_id=args.domain_id,
            robot=args.robot,
            skip_multicast=args.skip_multicast,
            redact_ips=args.redact_ips,
        )
    elif cmd in ("generate-xml", "dds-xml"):
        res = generate_cyclonedds_xml(
            iface=args.iface,
            robot=args.robot,
            domain_id=args.domain_id,
            multicast=args.multicast,
            peer_ips=args.peer_ip,
            min_rcvbuf_mb=args.min_rcvbuf_mb,
            out_path=args.out,
        )
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(res["xml"], encoding="utf-8")
            res["output_file"] = str(args.out)
        if args.raw_xml:
            print(res["xml"], end="")
            return 0
    elif cmd in ("udp-probe", "dds-udp-probe"):
        res = run_udp_probe_suite(count=args.count, skip_multicast=args.skip_multicast)
    elif cmd in ("init-docker", "dds-init-docker"):
        res = scaffold_docker_stack(
            out_dir=args.out_dir,
            iface=args.iface,
            robot=args.robot,
            domain_id=args.domain_id,
            ros_distro=args.ros_distro,
            peer_ips=args.peer_ip,
        )
    else:
        raise InputValidationError("UNKNOWN_SUBCOMMAND", f"Unknown subcommand: {cmd}")

    _emit(res)
    if getattr(args, "strict", False) and not res.get("passed", False):
        return 1
    return 0


def _run_with_parser(parser: argparse.ArgumentParser, argv: Optional[List[str]]) -> int:
    args = parser.parse_args(argv)
    try:
        return _dispatch(args)
    except InputValidationError as exc:
        _emit({
            "schema": "unitree_sim2real_error/1.0",
            "command": getattr(args, "subcommand", None),
            "passed": False,
            "error_code": exc.code,
            "message": exc.message,
        })
        return 2
    except OSError as exc:
        _emit({
            "schema": "unitree_sim2real_error/1.0",
            "command": getattr(args, "subcommand", None),
            "passed": False,
            "error_code": "OS_ERROR",
            "message": str(exc),
        })
        return 2


def main(argv: Optional[List[str]] = None) -> int:
    return _run_with_parser(build_parser(), argv)


def doctor_main(argv: Optional[List[str]] = None) -> int:
    return _run_with_parser(build_doctor_parser(), argv)


if __name__ == "__main__":
    raise SystemExit(main())
