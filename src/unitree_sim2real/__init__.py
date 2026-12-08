"""Sim2Real Pre-Flight Validator & CycloneDDS / ROS 2 Network Doctor for Unitree Robots (v2.0.0)."""

from unitree_sim2real.cyclonedds_doctor import (
    ROBOT_DDS_PROFILES,
    audit_cyclonedds_uri,
    diagnose_cyclonedds,
    discover_interfaces,
    generate_cyclonedds_xml,
    probe_udp_loopback,
    probe_udp_multicast,
    render_docker_compose,
    run_udp_probe_suite,
    scaffold_docker_stack,
)

__all__ = [
    "__version__",
    "ROBOT_DDS_PROFILES",
    "discover_interfaces",
    "probe_udp_loopback",
    "probe_udp_multicast",
    "run_udp_probe_suite",
    "audit_cyclonedds_uri",
    "diagnose_cyclonedds",
    "generate_cyclonedds_xml",
    "render_docker_compose",
    "scaffold_docker_stack",
]
__version__ = "2.0.0"
