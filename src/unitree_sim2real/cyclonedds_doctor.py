"""Pure-Python stdlib CycloneDDS & ROS 2 network diagnostic doctor and XML/Docker generator.

Solves Day-1 Unitree G1 / H2-X / Go2 / B2 ROS 2 + CycloneDDS networking pitfalls:
  - Discovers local NICs, operstate, MTU (<1500 fragmentation warning), multicast flags, and virtual/Wi-Fi traps
  - Probes real OS UDP loopback & host-local multicast (TTL=0) round-trip latency + Linux rmem_max buffer
  - Audits RMW_IMPLEMENTATION, CYCLONEDDS_URI, ROS_DOMAIN_ID, ROS_LOCALHOST_ONLY, ROS_AUTOMATIC_DISCOVERY_RANGE
  - Generates validated CycloneDDS 0.10.x XML configs & turnkey ROS 2 Humble/Jazzy docker-compose stacks
"""

from __future__ import annotations

import json
import os
import platform
import re
import socket
import struct
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple
from urllib.parse import unquote, urlparse
from xml.sax.saxutils import escape as xml_escape
from xml.sax.saxutils import quoteattr as xml_quoteattr

from unitree_sim2real.io_safety import InputValidationError

# Safe interface name pattern (Linux/macOS/Windows friendly, no whitespace or XML/shell metacharacters)
_IFACE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:@-]{0,63}$")
_IPV4_RE = re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}$")
_VIRTUAL_PREFIXES = ("docker", "br-", "veth", "virbr", "cni", "flannel", "cali", "tailscale", "wg", "tun", "tap", "kube")
_WIFI_PREFIXES = ("wl", "wifi", "wi-fi", "ath", "ra")

ROBOT_DDS_PROFILES: Dict[str, Dict[str, Any]] = {
    "g1": {
        "canonical_profile": "g1_29dof",
        "display_name": "Unitree G1 (29-DoF Humanoid)",
        "default_domain_id": 0,
        "recommended_rmem_bytes": 10 * 1024 * 1024,
        "recommended_mtu": 1500,
        "low_level_hz": 500,
        "key_topics": ["rt/lowstate", "rt/lowcmd", "rt/arm_sdk", "rt/sportmodestate"],
        "notes": "500 Hz rt/lowstate requires wired Ethernet (avoid Wi-Fi) and >= 10 MB UDP receive buffer.",
    },
    "h2x": {
        "canonical_profile": "h2_x_31dof",
        "display_name": "Unitree H2-X (31-DoF Humanoid)",
        "default_domain_id": 0,
        "recommended_rmem_bytes": 10 * 1024 * 1024,
        "recommended_mtu": 1500,
        "low_level_hz": 500,
        "key_topics": ["rt/lowstate", "rt/lowcmd", "rt/sportmodestate"],
        "notes": "Research and static display scope; bind wired NIC explicitly in CycloneDDS XML.",
    },
    "go2": {
        "canonical_profile": "go2_12dof",
        "display_name": "Unitree Go2 (12-DoF Quadruped)",
        "default_domain_id": 0,
        "recommended_rmem_bytes": 8 * 1024 * 1024,
        "recommended_mtu": 1500,
        "low_level_hz": 500,
        "key_topics": ["rt/lowstate", "rt/sportmodestate", "rt/utlidar/cloud"],
        "notes": "Explicit wired Ethernet NIC binding prevents Docker/Wi-Fi multicast leaks.",
    },
    "b2": {
        "canonical_profile": "b2_12dof",
        "display_name": "Unitree B2 (12-DoF Industrial Quadruped)",
        "default_domain_id": 0,
        "recommended_rmem_bytes": 10 * 1024 * 1024,
        "recommended_mtu": 1500,
        "low_level_hz": 500,
        "key_topics": ["rt/lowstate", "rt/sportmodestate", "rt/lf/bmsstate"],
        "notes": "Use wired NIC with MTU >= 1500 and peer unicast if industrial switches block multicast.",
    },
    "r1": {
        "canonical_profile": "r1_26dof",
        "display_name": "Unitree R1 / R1-D (26-DoF Humanoid)",
        "default_domain_id": 0,
        "recommended_rmem_bytes": 10 * 1024 * 1024,
        "recommended_mtu": 1500,
        "low_level_hz": 500,
        "key_topics": ["rt/lowstate", "rt/lowcmd", "rt/arm_sdk"],
        "notes": "Compact R&D humanoid; bind wired Ethernet NIC for deterministic 500 Hz feedback.",
    },
    "r1-7a": {
        "canonical_profile": "r1_7a_14dof",
        "display_name": "Unitree R1-7a Dual 7-DoF Arm Kit (14-DoF)",
        "default_domain_id": 0,
        "recommended_rmem_bytes": 8 * 1024 * 1024,
        "recommended_mtu": 1500,
        "low_level_hz": 500,
        "key_topics": ["rt/arm_sdk", "rt/lowstate", "rt/hand_state"],
        "notes": "Bimanual 7-DoF manipulation bench for tabletop & household skill validation.",
    },
}

_ROBOT_ALIASES = {
    "g1": "g1",
    "g1_29dof": "g1",
    "h2x": "h2x",
    "h2-x": "h2x",
    "h2_x_31dof": "h2x",
    "h2x_31dof": "h2x",
    "go2": "go2",
    "go2_12dof": "go2",
    "b2": "b2",
    "b2_12dof": "b2",
    "r1": "r1",
    "r1_26dof": "r1",
    "r1-d": "r1",
    "r1-7a": "r1-7a",
    "r1_7a": "r1-7a",
    "r1_7a_14dof": "r1-7a",
}


def normalize_robot_key(robot: str) -> str:
    key = _ROBOT_ALIASES.get(str(robot).strip().lower())
    if not key:
        raise InputValidationError(
            "INVALID_ROBOT_PROFILE",
            f"Unsupported robot {robot!r}; expected one of g1, h2x, go2, b2.",
        )
    return key


def validate_interface_name(iface: str) -> str:
    if not isinstance(iface, str) or not _IFACE_RE.fullmatch(iface.strip()):
        raise InputValidationError(
            "INVALID_INTERFACE_NAME",
            f"Invalid network interface name {iface!r}; expected alphanumeric/._:@- (1..64 chars).",
        )
    return iface.strip()


def validate_domain_id(domain_id: int) -> int:
    if isinstance(domain_id, bool) or not isinstance(domain_id, int) or domain_id < 0 or domain_id > 232:
        raise InputValidationError(
            "INVALID_DOMAIN_ID",
            f"ROS_DOMAIN_ID must be an integer in [0, 232] (DDS standard limit), got {domain_id!r}.",
        )
    return domain_id


def validate_ipv4(addr: str) -> str:
    s = str(addr).strip()
    if not _IPV4_RE.fullmatch(s):
        raise InputValidationError("INVALID_PEER_IP", f"Invalid IPv4 address: {addr!r}")
    parts = [int(p) for p in s.split(".")]
    if any(p < 0 or p > 255 for p in parts):
        raise InputValidationError("INVALID_PEER_IP", f"IPv4 octet out of range [0, 255]: {addr!r}")
    return s


def _classify_iface(name: str, is_loopback: bool) -> str:
    low = name.lower()
    if is_loopback or low == "lo" or low.startswith("lo"):
        return "loopback"
    if any(low.startswith(p) for p in _VIRTUAL_PREFIXES):
        return "virtual"
    if any(low.startswith(p) for p in _WIFI_PREFIXES):
        return "wifi"
    return "wired_or_other"


def _redact_ip(ip: str, redact: bool) -> str:
    if not redact or not ip:
        return ip
    if ip == "127.0.0.1":
        return ip
    parts = ip.split(".")
    if len(parts) == 4:
        return f"{parts[0]}.x.x.{parts[3]}"
    return "<redacted>"


def discover_interfaces(redact_ips: bool = False) -> List[Dict[str, Any]]:
    """Discover local network interfaces, operstate, MTU, multicast flag, and IPv4 addresses."""
    ifaces: List[Dict[str, Any]] = []
    sys_net = Path("/sys/class/net")
    ipv4_by_iface: Dict[str, List[str]] = {}

    if sys_net.is_dir():
        # Best-effort IPv4 map via `ip -j -4 addr show`
        try:
            proc = subprocess.run(
                ["ip", "-j", "-4", "addr", "show"],
                capture_output=True,
                text=True,
                timeout=3.0,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                data = json.loads(proc.stdout)
                if isinstance(data, list):
                    for entry in data:
                        nm = entry.get("ifname")
                        if not isinstance(nm, str):
                            continue
                        addrs = []
                        for ai in entry.get("addr_info", []):
                            loc = ai.get("local")
                            if isinstance(loc, str) and loc:
                                addrs.append(loc)
                        ipv4_by_iface[nm] = addrs
        except Exception:
            pass

        for entry in sorted(sys_net.iterdir(), key=lambda p: p.name):
            name = entry.name
            try:
                operstate = (entry / "operstate").read_text(encoding="utf-8").strip().lower()
            except OSError:
                operstate = "unknown"
            try:
                mtu = int((entry / "mtu").read_text(encoding="utf-8").strip())
            except (OSError, ValueError):
                mtu = 0
            try:
                flags_int = int((entry / "flags").read_text(encoding="utf-8").strip(), 16)
            except (OSError, ValueError):
                flags_int = 0
            is_up = bool(flags_int & 0x1)
            is_loopback = bool(flags_int & 0x8)
            multicast = bool(flags_int & 0x1000)
            has_device = (entry / "device").exists()
            has_wireless = (entry / "wireless").is_dir()
            if is_loopback or name.lower() == "lo":
                kind = "loopback"
            elif has_wireless:
                kind = "wifi"
            elif not has_device:
                kind = "virtual"
            else:
                kind = _classify_iface(name, False)
            addrs = [_redact_ip(a, redact_ips) for a in ipv4_by_iface.get(name, [])]
            ifaces.append({
                "name": name,
                "kind": kind,
                "physical": has_device,
                "operstate": operstate,
                "is_up": is_up,
                "mtu": mtu,
                "multicast": multicast,
                "ipv4": addrs,
            })
        return ifaces

    # Portable fallback for macOS / Windows using stdlib socket
    if hasattr(socket, "if_nameindex"):
        try:
            for _, name in socket.if_nameindex():
                kind = _classify_iface(name, name.lower().startswith("lo"))
                ifaces.append({
                    "name": name,
                    "kind": kind,
                    "physical": None,
                    "operstate": "unknown",
                    "is_up": None,
                    "mtu": None,
                    "multicast": None,
                    "ipv4": [],
                })
        except OSError:
            pass
    if not ifaces:
        ifaces.append({
            "name": "lo",
            "kind": "loopback",
            "physical": False,
            "operstate": "up",
            "is_up": True,
            "mtu": 65536,
            "multicast": True,
            "ipv4": ["127.0.0.1"],
        })
    return ifaces


def read_linux_socket_buffers() -> Dict[str, Optional[int]]:
    """Read Linux kernel net.core.rmem_max and net.core.wmem_max (bytes) if available."""
    out: Dict[str, Optional[int]] = {"rmem_max_bytes": None, "wmem_max_bytes": None}
    for key, sysctl_path in (
        ("rmem_max_bytes", Path("/proc/sys/net/core/rmem_max")),
        ("wmem_max_bytes", Path("/proc/sys/net/core/wmem_max")),
    ):
        if sysctl_path.is_file():
            try:
                out[key] = int(sysctl_path.read_text(encoding="utf-8").strip())
            except (OSError, ValueError):
                out[key] = None
    return out


def read_linux_rmem_max() -> Optional[int]:
    return read_linux_socket_buffers()["rmem_max_bytes"]


def probe_udp_loopback(timeout_s: float = 0.4) -> Dict[str, Any]:
    """Verify real OS UDP loopback socket send/receive and round-trip latency on 127.0.0.1."""
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        rx.settimeout(timeout_s)
        rx.bind(("127.0.0.1", 0))
        port = rx.getsockname()[1]
        payload = b"GUMA_DDS_LOOPBACK_PROBE_V2"
        t0 = time.perf_counter()
        tx.sendto(payload, ("127.0.0.1", port))
        data, _ = rx.recvfrom(256)
        rtt_ms = (time.perf_counter() - t0) * 1000.0
        ok = data == payload
        return {
            "passed": ok,
            "port": port,
            "rtt_ms": round(rtt_ms, 3),
            "error": None if ok else "payload_mismatch",
        }
    except OSError as exc:
        return {"passed": False, "port": None, "rtt_ms": None, "error": f"{exc.__class__.__name__}: {exc}"}
    finally:
        rx.close()
        tx.close()


def probe_udp_multicast(
    group: str = "239.255.0.1",
    timeout_s: float = 0.4,
) -> Dict[str, Any]:
    """Verify host-local UDP multicast (239.255.0.1, TTL=0, IP_MULTICAST_LOOP=1) without leaking to LAN."""
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    try:
        rx.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if hasattr(socket, "SO_REUSEPORT"):
            try:
                rx.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            except OSError:
                pass
        rx.settimeout(timeout_s)
        rx.bind(("", 0))
        port = rx.getsockname()[1]
        mreq = struct.pack("4s4s", socket.inet_aton(group), socket.inet_aton("127.0.0.1"))
        rx.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)

        # Strictly TTL=0 + loopback interface so ZERO packets leave this host
        tx.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 0)
        tx.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_LOOP, 1)
        tx.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton("127.0.0.1"))

        payload = b"GUMA_DDS_MULTICAST_PROBE_V2"
        t0 = time.perf_counter()
        tx.sendto(payload, (group, port))
        data, _ = rx.recvfrom(256)
        rtt_ms = (time.perf_counter() - t0) * 1000.0
        ok = data == payload
        return {
            "passed": ok,
            "scope": "host_local_loopback_socket",
            "group": group,
            "port": port,
            "ttl": 0,
            "rtt_ms": round(rtt_ms, 3),
            "error": None if ok else "payload_mismatch",
        }
    except OSError as exc:
        return {
            "passed": False,
            "scope": "host_local_loopback_socket",
            "group": group,
            "port": None,
            "ttl": 0,
            "rtt_ms": None,
            "error": f"{exc.__class__.__name__}: {exc}",
        }
    finally:
        rx.close()
        tx.close()


def run_udp_probe_suite(count: int = 5, skip_multicast: bool = False) -> Dict[str, Any]:
    """Run multi-sample host-local UDP loopback & multicast (TTL=0) latency probes."""
    if isinstance(count, bool) or not isinstance(count, int) or count < 1 or count > 50:
        raise InputValidationError("INVALID_PROBE_COUNT", "count must be an integer in [1, 50].")
    lo_rtts: List[float] = []
    lo_errs = 0
    for _ in range(count):
        r = probe_udp_loopback()
        if r["passed"] and r["rtt_ms"] is not None:
            lo_rtts.append(float(r["rtt_ms"]))
        else:
            lo_errs += 1

    mc_summary: Dict[str, Any]
    if skip_multicast:
        mc_summary = {"skipped": True, "passed": True}
    else:
        mc_rtts: List[float] = []
        mc_errs = 0
        for _ in range(count):
            r = probe_udp_multicast()
            if r["passed"] and r["rtt_ms"] is not None:
                mc_rtts.append(float(r["rtt_ms"]))
            else:
                mc_errs += 1
        mc_summary = {
            "passed": mc_errs == 0 and len(mc_rtts) == count,
            "scope": "host_local_loopback_socket",
            "group": "239.255.0.1",
            "ttl": 0,
            "samples": count,
            "loss_pct": round(100.0 * mc_errs / count, 1),
            "min_ms": round(min(mc_rtts), 3) if mc_rtts else None,
            "avg_ms": round(sum(mc_rtts) / len(mc_rtts), 3) if mc_rtts else None,
            "max_ms": round(max(mc_rtts), 3) if mc_rtts else None,
        }

    lo_summary = {
        "passed": lo_errs == 0 and len(lo_rtts) == count,
        "scope": "host_local_loopback_socket",
        "samples": count,
        "loss_pct": round(100.0 * lo_errs / count, 1),
        "min_ms": round(min(lo_rtts), 3) if lo_rtts else None,
        "avg_ms": round(sum(lo_rtts) / len(lo_rtts), 3) if lo_rtts else None,
        "max_ms": round(max(lo_rtts), 3) if lo_rtts else None,
    }
    return {
        "schema": "unitree_cyclonedds_udp_probe/2.0",
        "passed": lo_summary["passed"] and (skip_multicast or mc_summary["passed"]),
        "note": "Host-local OS socket verification (127.0.0.1 & TTL=0); does not inject packets onto LAN switches.",
        "loopback": lo_summary,
        "multicast": mc_summary,
    }


def _read_bounded_xml_file(path: Path, max_bytes: int = 256 * 1024) -> str:
    with path.open("rb") as fp:
        raw = fp.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError(f"CycloneDDS XML file exceeds {max_bytes} byte safety limit.")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"CycloneDDS XML file is not valid UTF-8: {exc}") from exc


def _resolve_file_uri(uri_str: str) -> Path:
    if uri_str.startswith("file://"):
        rest = unquote(uri_str[7:])
        if rest.lower().startswith("localhost/"):
            rest = rest[len("localhost"):]
        # Normalize Windows file:///C:/... and file://C:\... URIs
        if len(rest) >= 3 and rest[0] == "/" and rest[2] == ":" and rest[1].isalpha():
            rest = rest[1:]
        if len(rest) >= 2 and rest[1] == ":" and rest[0].isalpha():
            return Path(rest)
        if rest:
            return Path(rest)
    parsed = urlparse(uri_str)
    raw_path = unquote(parsed.path)
    if parsed.netloc and len(parsed.netloc) == 2 and parsed.netloc[1] == ":" and parsed.netloc[0].isalpha():
        raw_path = parsed.netloc + raw_path
    if len(raw_path) >= 3 and raw_path[0] == "/" and raw_path[2] == ":" and raw_path[1].isalpha():
        raw_path = raw_path[1:]
    return Path(raw_path)


def _parse_cyclonedds_xml_safe(xml_text: str) -> ET.Element:
    if len(xml_text.encode("utf-8")) > 256 * 1024:
        raise ValueError("CycloneDDS XML exceeds 256 KB safety limit.")
    upper = xml_text.upper()
    if "<!DOCTYPE" in upper or "<!ENTITY" in upper:
        raise ValueError("DTD / ENTITY declarations are forbidden in CycloneDDS XML.")
    root = ET.fromstring(xml_text)
    root_tag = root.tag.split("}")[-1]
    if root_tag != "CycloneDDS":
        raise ValueError(f"Root element must be <CycloneDDS>, got <{root_tag}>.")
    return root


def audit_cyclonedds_uri(
    uri: str,
    known_ifaces: Sequence[str],
    expected_domain_id: Optional[int] = None,
    redact_ips: bool = False,
) -> Dict[str, Any]:
    """Parse and audit CYCLONEDDS_URI (file:// path or inline XML) against CycloneDDS 0.10.x structure."""
    issues: List[str] = []
    warnings: List[str] = []
    interfaces_found: List[str] = []
    domains_found: List[str] = []
    uri_str = uri.strip()
    if not uri_str:
        return {"present": False, "passed": False, "interfaces": [], "domains": [], "issues": ["CYCLONEDDS_URI is empty."], "warnings": []}

    xml_text = ""
    source_kind = "inline"
    try:
        if uri_str.startswith("file://"):
            source_kind = "file"
            file_path = _resolve_file_uri(uri_str)
            if not file_path.is_file():
                issues.append(f"CYCLONEDDS_URI target file does not exist: {file_path}")
                return {"present": True, "source_kind": source_kind, "passed": False, "interfaces": [], "domains": [], "issues": issues, "warnings": warnings}
            xml_text = _read_bounded_xml_file(file_path)
        elif uri_str.startswith("<"):
            xml_text = uri_str
        else:
            p = Path(uri_str)
            if p.is_file():
                source_kind = "file"
                xml_text = _read_bounded_xml_file(p)
            else:
                issues.append(f"CYCLONEDDS_URI is neither inline XML nor an existing file: {uri_str!r}")
                return {"present": True, "source_kind": "unknown", "passed": False, "interfaces": [], "domains": [], "issues": issues, "warnings": warnings}

        root = _parse_cyclonedds_xml_safe(xml_text)
    except (ET.ParseError, ValueError, OSError) as exc:
        issues.append(f"Invalid CycloneDDS XML: {exc}")
        return {"present": True, "source_kind": source_kind, "passed": False, "interfaces": [], "domains": [], "issues": issues, "warnings": warnings}

    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag == "Domain":
            did = elem.attrib.get("Id") or elem.attrib.get("id") or "any"
            domains_found.append(did.strip())
        elif tag == "NetworkInterface":
            nm = elem.attrib.get("name") or elem.attrib.get("address")
            if nm:
                interfaces_found.append(nm.strip())
        elif tag == "NetworkInterfaceAddress" and elem.text and elem.text.strip():
            interfaces_found.append(elem.text.strip())

    if not domains_found:
        issues.append("CycloneDDS XML is missing a <Domain> configuration element.")
    elif expected_domain_id is not None:
        if "any" not in [d.lower() for d in domains_found] and str(expected_domain_id) not in domains_found:
            issues.append(
                f"CycloneDDS XML <Domain Id={domains_found}> does not match expected domain_id={expected_domain_id}."
            )

    if not interfaces_found:
        warnings.append("CYCLONEDDS_URI XML does not explicitly bind a <NetworkInterface>; CycloneDDS may pick Docker or Wi-Fi.")
    for ifn in interfaces_found:
        low = ifn.lower()
        if low == "auto":
            warnings.append("CycloneDDS interface is set to 'auto'; explicit wired NIC binding is recommended for Unitree robots.")
        elif known_ifaces and not _IPV4_RE.fullmatch(ifn) and ifn not in known_ifaces:
            issues.append(f"CYCLONEDDS_URI binds unknown interface {ifn!r} (not found on this host).")
        elif any(low.startswith(p) for p in _WIFI_PREFIXES):
            warnings.append(f"CYCLONEDDS_URI binds Wi-Fi interface {ifn!r}; 500 Hz rt/lowstate requires wired Ethernet.")

    out_ifaces = [_redact_ip(i, redact_ips) if _IPV4_RE.fullmatch(i) else i for i in interfaces_found]
    return {
        "present": True,
        "source_kind": source_kind,
        "passed": len(issues) == 0,
        "domains": domains_found,
        "interfaces": out_ifaces,
        "issues": issues,
        "warnings": warnings,
    }


def diagnose_cyclonedds(
    iface: Optional[str] = None,
    expected_domain_id: int = 0,
    robot: str = "g1",
    env: Optional[Mapping[str, str]] = None,
    skip_multicast: bool = False,
    redact_ips: bool = False,
) -> Dict[str, Any]:
    """Run full CycloneDDS & ROS 2 network health diagnostics on the current host."""
    robot_key = normalize_robot_key(robot)
    validate_domain_id(expected_domain_id)
    target_iface = validate_interface_name(iface) if iface else None
    environ = dict(os.environ) if env is None else dict(env)

    errors: List[str] = []
    warnings: List[str] = []
    recommendations: List[str] = []

    interfaces = discover_interfaces(redact_ips=redact_ips)
    iface_map = {d["name"]: d for d in interfaces}
    known_names = list(iface_map.keys())

    # 1. Select & consistently audit target NIC
    selected_iface_info: Optional[Dict[str, Any]] = None
    if target_iface is not None:
        if target_iface not in iface_map:
            errors.append(f"Requested interface {target_iface!r} not found on host (available: {known_names}).")
        else:
            selected_iface_info = iface_map[target_iface]
    else:
        wired_up = [d for d in interfaces if d["kind"] == "wired_or_other" and d["is_up"] is not False and d["operstate"] != "down"]
        if wired_up:
            selected_iface_info = wired_up[0]
            recommendations.append(f"Detected active wired candidate NIC: {selected_iface_info['name']} (MTU={selected_iface_info['mtu']}).")
        else:
            warnings.append("No active wired Ethernet NIC detected; pass --iface <nic> once connected to the Unitree robot.")

    if selected_iface_info is not None:
        sn = selected_iface_info["name"]
        if selected_iface_info["is_up"] is False or selected_iface_info["operstate"] == "down":
            errors.append(f"Interface {sn!r} is DOWN (operstate={selected_iface_info['operstate']}).")
        if selected_iface_info["mtu"] is not None and 0 < selected_iface_info["mtu"] < 1500:
            warnings.append(f"Interface {sn!r} MTU={selected_iface_info['mtu']} < 1500; DDS fragmentation risk.")
        if selected_iface_info["multicast"] is False:
            warnings.append(f"Interface {sn!r} lacks IFF_MULTICAST flag; configure explicit <Peers> unicast.")
        if selected_iface_info["kind"] == "wifi":
            warnings.append(f"Interface {sn!r} looks like Wi-Fi; use wired Ethernet for 500 Hz Unitree control.")
        elif selected_iface_info["kind"] == "virtual":
            warnings.append(f"Interface {sn!r} looks like a virtual/container bridge, not a physical robot NIC.")
        elif selected_iface_info["kind"] == "loopback":
            warnings.append(f"Interface {sn!r} is loopback-only (suitable for local tests, cannot reach a physical robot).")
        if not selected_iface_info["ipv4"] and platform.system() == "Linux":
            warnings.append(f"Interface {sn!r} has no IPv4 address assigned yet.")

    # 2. Audit RMW & ROS 2 environment variables
    rmw = environ.get("RMW_IMPLEMENTATION", "").strip()
    if not rmw:
        warnings.append("RMW_IMPLEMENTATION is unset (ROS 2 defaults to FastDDS, not CycloneDDS). Set RMW_IMPLEMENTATION=rmw_cyclonedds_cpp.")
        recommendations.append("export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp")
    elif rmw != "rmw_cyclonedds_cpp":
        errors.append(f"RMW_IMPLEMENTATION conflict: found {rmw!r}, but Unitree SDK2/ROS 2 requires 'rmw_cyclonedds_cpp'.")
        recommendations.append("export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp")

    localhost_only = environ.get("ROS_LOCALHOST_ONLY", "").strip()
    if localhost_only == "1":
        errors.append("ROS_LOCALHOST_ONLY=1 blocks all traffic to external Unitree robots! Unset it or set ROS_LOCALHOST_ONLY=0.")
        recommendations.append("export ROS_LOCALHOST_ONLY=0")

    disc_range = environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE", "").strip().upper()
    if disc_range in ("LOCALHOST", "OFF"):
        errors.append(f"ROS_AUTOMATIC_DISCOVERY_RANGE={disc_range} blocks robot discovery on ROS 2 Jazzy+; set to SUBNET.")
        recommendations.append("export ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET")

    raw_dom = environ.get("ROS_DOMAIN_ID", "").strip()
    env_domain_id: Optional[int] = None
    effective_domain_id = 0
    if raw_dom:
        try:
            env_domain_id = int(raw_dom)
            effective_domain_id = env_domain_id
        except ValueError:
            errors.append(f"Malformed ROS_DOMAIN_ID={raw_dom!r}; expected integer in [0, 232].")
            effective_domain_id = -1
    if effective_domain_id >= 0 and effective_domain_id != expected_domain_id:
        errors.append(
            f"Effective ROS_DOMAIN_ID={effective_domain_id} does not match expected robot domain_id={expected_domain_id}."
        )
        recommendations.append(f"export ROS_DOMAIN_ID={expected_domain_id}")

    # 3. Audit CYCLONEDDS_URI if set
    uri_val = environ.get("CYCLONEDDS_URI", "").strip()
    uri_audit: Dict[str, Any]
    if uri_val:
        uri_audit = audit_cyclonedds_uri(
            uri_val,
            known_names,
            expected_domain_id=expected_domain_id,
            redact_ips=redact_ips,
        )
        errors.extend(uri_audit["issues"])
        warnings.extend(uri_audit["warnings"])
    else:
        uri_audit = {"present": False, "passed": True, "domains": [], "interfaces": [], "issues": [], "warnings": []}
        warnings.append("CYCLONEDDS_URI is unset; generate an explicit cyclonedds.xml with `cyclonedds-doctor generate-xml`.")

    # 4. Linux kernel UDP receive & send buffer check
    bufs = read_linux_socket_buffers()
    rmem_max = bufs["rmem_max_bytes"]
    wmem_max = bufs["wmem_max_bytes"]
    rec_rmem = ROBOT_DDS_PROFILES[robot_key]["recommended_rmem_bytes"]
    rec_wmem = 2 * 1024 * 1024
    if rmem_max is not None and rmem_max < rec_rmem:
        warnings.append(
            f"Linux net.core.rmem_max={rmem_max} bytes is below recommended {rec_rmem} bytes for 500 Hz rt/lowstate."
        )
    if wmem_max is not None and wmem_max < rec_wmem:
        warnings.append(
            f"Linux net.core.wmem_max={wmem_max} bytes is below recommended {rec_wmem} bytes for DDS burst traffic."
        )
    if (rmem_max is not None and rmem_max < rec_rmem) or (wmem_max is not None and wmem_max < rec_wmem):
        recommendations.append("sudo sysctl -w net.core.rmem_max=10485760 net.core.rmem_default=10485760 net.core.wmem_max=2097152")

    # 5. Real host-local OS UDP loopback & multicast socket probes
    loopback_probe = probe_udp_loopback()
    if not loopback_probe["passed"]:
        errors.append(f"Host-local UDP loopback socket probe failed: {loopback_probe['error']}")

    if skip_multicast:
        multicast_probe: Dict[str, Any] = {"skipped": True, "passed": True}
    else:
        multicast_probe = probe_udp_multicast()
        if not multicast_probe["passed"]:
            warnings.append(
                f"Host-local UDP multicast socket probe failed ({multicast_probe['error']}); check local OS multicast routes/firewall."
            )

    return {
        "schema": "unitree_cyclonedds_doctor/2.0",
        "passed": len(errors) == 0,
        "robot": robot_key,
        "robot_display": ROBOT_DDS_PROFILES[robot_key]["display_name"],
        "platform": platform.system(),
        "expected_domain_id": expected_domain_id,
        "env_audit": {
            "RMW_IMPLEMENTATION": rmw or None,
            "ROS_DOMAIN_ID": env_domain_id,
            "effective_domain_id": effective_domain_id,
            "ROS_LOCALHOST_ONLY": localhost_only or None,
            "ROS_AUTOMATIC_DISCOVERY_RANGE": disc_range or None,
            "cyclonedds_uri": uri_audit,
        },
        "kernel_rmem_max_bytes": rmem_max,
        "kernel_wmem_max_bytes": wmem_max,
        "selected_interface": selected_iface_info,
        "interfaces": interfaces,
        "udp_loopback_probe": loopback_probe,
        "udp_multicast_probe": multicast_probe,
        "errors": errors,
        "warnings": warnings,
        "recommendations": recommendations,
    }


def generate_cyclonedds_xml(
    iface: str,
    robot: str = "g1",
    domain_id: int = 0,
    multicast: str = "default",
    peer_ips: Optional[Sequence[str]] = None,
    min_rcvbuf_mb: Optional[int] = None,
    out_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Generate a validated CycloneDDS 0.10.x XML configuration safe on both stock and sysctl-tuned Linux."""
    nic = validate_interface_name(iface)
    robot_key = normalize_robot_key(robot)
    dom = validate_domain_id(domain_id)
    if multicast not in ("default", "true", "false"):
        raise InputValidationError("INVALID_MULTICAST", "multicast must be 'default', 'true', or 'false'.")
    if min_rcvbuf_mb is not None:
        if isinstance(min_rcvbuf_mb, bool) or not isinstance(min_rcvbuf_mb, int) or min_rcvbuf_mb < 1 or min_rcvbuf_mb > 128:
            raise InputValidationError("INVALID_BUFFER_SIZE", "min_rcvbuf_mb must be an integer in [1, 128].")

    validated_peers: List[str] = [validate_ipv4(ip) for ip in (peer_ips or [])]
    allow_mc = "false" if (multicast == "false" or (validated_peers and multicast != "true")) else "default"

    peers_block = ""
    if validated_peers:
        peer_lines = "\n".join(f'          <Peer Address={xml_quoteattr(ip)}/>' for ip in validated_peers)
        peers_block = f"\n        <Peers>\n{peer_lines}\n        </Peers>"

    internal_block = ""
    if min_rcvbuf_mb is not None:
        internal_block = (
            "\n    <Internal>\n"
            f'      <SocketReceiveBufferSize min="{min_rcvbuf_mb}MB"/>\n'
            '      <SocketSendBufferSize min="2MB"/>\n'
            "    </Internal>"
        )

    # Cap MaxMessageSize at 1472B (1500B MTU - 20B IPv4 - 8B UDP) to avoid IP fragmentation on standard Ethernet
    xml_text = (
        '<?xml version="1.0" encoding="UTF-8" ?>\n'
        f'<!-- Generated by unitree-sim2real / cyclonedds-doctor v2.0.0 for {xml_escape(ROBOT_DDS_PROFILES[robot_key]["display_name"])} -->\n'
        '<CycloneDDS xmlns="https://cdds.io/config">\n'
        f'  <Domain Id={xml_quoteattr(str(dom))}>\n'
        '    <General>\n'
        '      <Interfaces>\n'
        f'        <NetworkInterface name={xml_quoteattr(nic)} priority="default" multicast={xml_quoteattr(multicast)}/>\n'
        '      </Interfaces>\n'
        f'      <AllowMulticast>{allow_mc}</AllowMulticast>\n'
        '      <MaxMessageSize>1472B</MaxMessageSize>\n'
        '      <FragmentSize>1400B</FragmentSize>\n'
        f'    </General>{internal_block}\n'
        '    <Discovery>\n'
        '      <ParticipantIndex>auto</ParticipantIndex>\n'
        f'      <MaxAutoParticipantIndex>64</MaxAutoParticipantIndex>{peers_block}\n'
        '    </Discovery>\n'
        '  </Domain>\n'
        '</CycloneDDS>\n'
    )

    _parse_cyclonedds_xml_safe(xml_text)

    uri_target = f"file://{out_path.resolve()}" if out_path is not None else "file://$PWD/cyclonedds.xml"
    return {
        "schema": "unitree_cyclonedds_xml/2.0",
        "passed": True,
        "robot": robot_key,
        "robot_display": ROBOT_DDS_PROFILES[robot_key]["display_name"],
        "interface": nic,
        "domain_id": dom,
        "allow_multicast": allow_mc,
        "min_rcvbuf_mb": min_rcvbuf_mb,
        "peer_ips": validated_peers,
        "xml": xml_text,
        "exports": [
            "export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp",
            f"export ROS_DOMAIN_ID={dom}",
            "export ROS_LOCALHOST_ONLY=0",
            "export ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET",
            f'export CYCLONEDDS_URI="{uri_target}"',
        ],
    }


def render_docker_compose(ros_distro: str = "humble", domain_id: int = 0) -> str:
    """Render an out-of-the-box ROS 2 Humble/Jazzy + CycloneDDS host-network docker-compose.yml."""
    distro = str(ros_distro).strip().lower()
    if distro not in ("humble", "jazzy"):
        raise InputValidationError("INVALID_ROS_DISTRO", f"ros_distro must be 'humble' or 'jazzy', got {ros_distro!r}.")
    dom = validate_domain_id(domain_id)
    return f"""# Out-of-the-box ROS 2 ({distro.capitalize()}) + CycloneDDS Stack for Unitree G1 / H2-X / Go2 / B2
# Usage:
#   1) Run host-local UDP socket probe inside container:
#        docker compose --profile doctor run --rm dds-doctor
#   2) Launch interactive ROS 2 shell with CycloneDDS pre-wired (do NOT append 'bash' override):
#        docker compose run --rm ros2-unitree

services:
  ros2-unitree:
    image: ros:{distro}-ros-base
    network_mode: host
    ipc: host
    stdin_open: true
    tty: true
    environment:
      RMW_IMPLEMENTATION: rmw_cyclonedds_cpp
      CYCLONEDDS_URI: file:///etc/cyclonedds/cyclonedds.xml
      ROS_DOMAIN_ID: "{dom}"
      ROS_LOCALHOST_ONLY: "0"
      ROS_AUTOMATIC_DISCOVERY_RANGE: SUBNET
    volumes:
      - ./cyclonedds.xml:/etc/cyclonedds/cyclonedds.xml:ro
    command:
      - bash
      - -lc
      - >-
        apt-get update -qq &&
        apt-get install -y -qq ros-{distro}-rmw-cyclonedds-cpp iproute2 >/dev/null &&
        source /opt/ros/{distro}/setup.bash &&
        echo "[OK] ROS 2 {distro} + rmw_cyclonedds_cpp ready (ROS_DOMAIN_ID={dom})" &&
        ros2 topic list &&
        exec bash

  dds-doctor:
    image: python:3.12-slim
    profiles: ["doctor"]
    network_mode: host
    environment:
      RMW_IMPLEMENTATION: rmw_cyclonedds_cpp
      CYCLONEDDS_URI: file:///etc/cyclonedds/cyclonedds.xml
      ROS_DOMAIN_ID: "{dom}"
      ROS_LOCALHOST_ONLY: "0"
      ROS_AUTOMATIC_DISCOVERY_RANGE: SUBNET
    volumes:
      - ./cyclonedds.xml:/etc/cyclonedds/cyclonedds.xml:ro
    command:
      - python3
      - -c
      - >-
        import os, socket;
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM);
        s.settimeout(1.0);
        s.bind(("127.0.0.1", 0));
        p = s.getsockname()[1];
        s.sendto(b"ok", ("127.0.0.1", p));
        assert s.recvfrom(8)[0] == b"ok";
        print("DDS_CONTAINER_LOCAL_UDP_OK", os.environ.get("RMW_IMPLEMENTATION"), os.environ.get("CYCLONEDDS_URI"))
"""


def scaffold_docker_stack(
    out_dir: Path,
    iface: str,
    robot: str = "g1",
    domain_id: int = 0,
    ros_distro: str = "humble",
    peer_ips: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Write a complete runnable cyclonedds.xml + docker-compose.yml + portable env.sh bundle."""
    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    xml_path = target_dir / "cyclonedds.xml"
    xml_res = generate_cyclonedds_xml(
        iface=iface, robot=robot, domain_id=domain_id, peer_ips=peer_ips, out_path=xml_path
    )
    compose_txt = render_docker_compose(ros_distro=ros_distro, domain_id=domain_id)

    compose_path = target_dir / "docker-compose.yml"
    env_path = target_dir / "env.sh"

    xml_path.write_text(xml_res["xml"], encoding="utf-8")
    compose_path.write_text(compose_txt, encoding="utf-8")
    portable_env = (
        "#!/usr/bin/env bash\n"
        '_GUMA_DDS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"\n'
        "export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp\n"
        f"export ROS_DOMAIN_ID={xml_res['domain_id']}\n"
        "export ROS_LOCALHOST_ONLY=0\n"
        "export ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET\n"
        'export CYCLONEDDS_URI="file://${_GUMA_DDS_DIR}/cyclonedds.xml"\n'
    )
    env_path.write_text(portable_env, encoding="utf-8")

    return {
        "schema": "unitree_cyclonedds_docker_scaffold/2.0",
        "passed": True,
        "out_dir": str(target_dir),
        "ros_distro": ros_distro,
        "robot": xml_res["robot"],
        "interface": xml_res["interface"],
        "domain_id": xml_res["domain_id"],
        "files": [str(xml_path), str(compose_path), str(env_path)],
    }
