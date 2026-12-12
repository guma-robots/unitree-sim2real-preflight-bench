"""v2.0.0 tests for CycloneDDS Doctor, XML generator, Docker scaffold & dual CLI entrypoints."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from unitree_sim2real import __version__
from unitree_sim2real.cli import doctor_main
from unitree_sim2real.cli import main as sim2real_main
from unitree_sim2real.cyclonedds_doctor import (
    audit_cyclonedds_uri,
    diagnose_cyclonedds,
    discover_interfaces,
    generate_cyclonedds_xml,
    probe_udp_loopback,
    probe_udp_multicast,
    scaffold_docker_stack,
)
from unitree_sim2real.io_safety import InputValidationError


class TestCycloneDdsDoctor(unittest.TestCase):
    def test_version_is_2_1_0(self) -> None:
        self.assertEqual(__version__, "2.1.0")

    def test_discover_interfaces_and_real_udp_probes(self) -> None:
        ifaces = discover_interfaces(redact_ips=True)
        self.assertGreaterEqual(len(ifaces), 1)
        lo_probe = probe_udp_loopback()
        self.assertTrue(lo_probe["passed"], lo_probe)
        self.assertIsNotNone(lo_probe["rtt_ms"])

        mc_probe = probe_udp_multicast()
        self.assertEqual(mc_probe["ttl"], 0)
        self.assertIn("passed", mc_probe)

    def test_diagnose_catches_rmw_conflict_localhost_only_and_jazzy_range(self) -> None:
        bad_env = {
            "RMW_IMPLEMENTATION": "rmw_fastrtps_cpp",
            "ROS_LOCALHOST_ONLY": "1",
            "ROS_AUTOMATIC_DISCOVERY_RANGE": "LOCALHOST",
            "ROS_DOMAIN_ID": "7",
        }
        rep = diagnose_cyclonedds(robot="g1", expected_domain_id=0, env=bad_env, skip_multicast=True)
        self.assertFalse(rep["passed"])
        self.assertTrue(any("rmw_fastrtps_cpp" in e for e in rep["errors"]))
        self.assertTrue(any("ROS_LOCALHOST_ONLY=1" in e for e in rep["errors"]))
        self.assertTrue(any("ROS_AUTOMATIC_DISCOVERY_RANGE" in e for e in rep["errors"]))
        self.assertTrue(any("ROS_DOMAIN_ID=7" in e for e in rep["errors"]))

    def test_diagnose_passes_clean_env_with_valid_xml_file(self) -> None:
        ifaces = discover_interfaces()
        lo_name = next((d["name"] for d in ifaces if d["kind"] == "loopback"), ifaces[0]["name"])
        xml_res = generate_cyclonedds_xml(iface=lo_name, robot="g1", domain_id=0)
        with tempfile.TemporaryDirectory() as td:
            xml_path = Path(td) / "cyclonedds.xml"
            xml_path.write_text(xml_res["xml"], encoding="utf-8")
            good_env = {
                "RMW_IMPLEMENTATION": "rmw_cyclonedds_cpp",
                "ROS_LOCALHOST_ONLY": "0",
                "ROS_AUTOMATIC_DISCOVERY_RANGE": "SUBNET",
                "ROS_DOMAIN_ID": "0",
                "CYCLONEDDS_URI": f"file://{xml_path}",
            }
            rep = diagnose_cyclonedds(iface=lo_name, robot="g1", expected_domain_id=0, env=good_env, skip_multicast=True)
            self.assertTrue(rep["passed"], rep)
            self.assertEqual(rep["errors"], [])

    def test_audit_cyclonedds_uri_rejects_xxe_dtd_and_missing_file(self) -> None:
        xxe = '<!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><CycloneDDS/>'
        res = audit_cyclonedds_uri(xxe, ["eth0"])
        self.assertFalse(res["passed"])
        self.assertTrue(any("DTD" in e for e in res["issues"]))

        missing = audit_cyclonedds_uri("file:///nonexistent_path_guma_test.xml", ["eth0"])
        self.assertFalse(missing["passed"])

        # Reject non-CycloneDDS root element & domain mismatch
        bad_root = audit_cyclonedds_uri("<OtherConfig/>", ["eth0"])
        self.assertFalse(bad_root["passed"])
        wrong_dom = audit_cyclonedds_uri('<CycloneDDS><Domain Id="9"/></CycloneDDS>', ["eth0"], expected_domain_id=0)
        self.assertFalse(wrong_dom["passed"])

        # Redact IPv4 addresses inside XML bindings when redact_ips=True
        ip_xml = '<CycloneDDS><Domain Id="0"><General><Interfaces><NetworkInterface address="198.51.100.42"/></Interfaces></General></Domain></CycloneDDS>'
        red = audit_cyclonedds_uri(ip_xml, ["eth0"], expected_domain_id=0, redact_ips=True)
        self.assertTrue(red["passed"], red)
        self.assertEqual(red["interfaces"], ["198.x.x.42"])

    def test_generate_xml_all_4_robots_and_unicast_peers_and_validation(self) -> None:
        for rob in ("g1", "h2x", "r1", "r1-7a", "go2", "b2"):
            res = generate_cyclonedds_xml(
                iface="enp3s0",
                robot=rob,
                domain_id=0,
                peer_ips=["198.51.100.10"],
            )
            self.assertTrue(res["passed"])
            self.assertEqual(res["allow_multicast"], "false")
            root = ET.fromstring(res["xml"])
            self.assertTrue(root.tag.endswith("CycloneDDS"))
            self.assertIn('name="enp3s0"', res["xml"])
            self.assertIn('Address="198.51.100.10"', res["xml"])

        with self.assertRaises(InputValidationError):
            generate_cyclonedds_xml(iface="eth0; rm -rf /")
        with self.assertRaises(InputValidationError):
            generate_cyclonedds_xml(iface="eth0", domain_id=999)
        with self.assertRaises(InputValidationError):
            generate_cyclonedds_xml(iface="eth0", peer_ips=["999.0.0.1"])

    def test_scaffold_docker_stack_humble_and_jazzy(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            for distro in ("humble", "jazzy"):
                out = Path(td) / f"stack_{distro}"
                res = scaffold_docker_stack(out, iface="eth0", robot="go2", domain_id=0, ros_distro=distro)
                self.assertTrue(res["passed"])
                compose = (out / "docker-compose.yml").read_text(encoding="utf-8")
                self.assertIn(f"image: ros:{distro}-ros-base", compose)
                self.assertIn("network_mode: host", compose)
                self.assertIn("rmw_cyclonedds_cpp", compose)
                self.assertTrue((out / "cyclonedds.xml").is_file())
                self.assertTrue((out / "env.sh").is_file())

    def test_dual_cli_entrypoints_cyclonedds_doctor_and_unitree_sim2real(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            xml_out = Path(td) / "cdds.xml"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = doctor_main(["generate-xml", "--iface", "eth0", "--robot", "g1", "--out", str(xml_out)])
            self.assertEqual(rc, 0)
            self.assertTrue(xml_out.is_file())
            self.assertTrue(json.loads(buf.getvalue())["passed"])

            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                rc2 = doctor_main(["diagnose", "--robot", "g1", "--skip-multicast", "--redact-ips"])
            self.assertEqual(rc2, 0)
            self.assertIn("udp_loopback_probe", json.loads(buf2.getvalue()))

            buf3 = io.StringIO()
            with redirect_stdout(buf3):
                rc3 = sim2real_main(["dds-xml", "--iface", "eth0", "--robot", "b2", "--raw-xml"])
            self.assertEqual(rc3, 0)
            self.assertIn("<CycloneDDS", buf3.getvalue())

            buf4 = io.StringIO()
            with redirect_stdout(buf4):
                rc4 = doctor_main(["generate-xml", "--iface", "bad iface!"])
            self.assertEqual(rc4, 2)
            self.assertEqual(json.loads(buf4.getvalue())["error_code"], "INVALID_INTERFACE_NAME")

            buf5 = io.StringIO()
            with redirect_stdout(buf5):
                rc5 = doctor_main(["udp-probe", "--count", "3", "--strict"])
            self.assertEqual(rc5, 0)
            p5 = json.loads(buf5.getvalue())
            self.assertTrue(p5["passed"])
            self.assertEqual(p5["loopback"]["samples"], 3)


if __name__ == "__main__":
    unittest.main()
