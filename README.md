> **⭐ Part of the All-in-One [GUMA Unitree Toolkit (`guma-unitree-devkit`)](https://github.com/guma-robots/guma-unitree-devkit)** — install the complete Unitree engineering stack with one command, or try the **[Zero-Login 3D Sandbox](https://www.lllrobots.com/studio-demo/?lang=en&utm_source=github&utm_medium=module_banner)**.

<div align="center">
  <h1>Unitree Sim2Real Deployment Checker</h1>
  <p><strong>Catch joint-order mismatches, unsafe PD gains, decimation bugs, and quaternion sign errors between Isaac Lab 3.0, MuJoCo &amp; <code>unitree_sdk2</code> before powering on your robot.</strong></p>
  <p>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-2563EB?style=flat-square" alt="License"></a>
    <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+">
    <img src="https://img.shields.io/badge/Robots-G1_%7C_H2--X_%7C_Go2_%7C_B2-0F172A?style=flat-square" alt="Unitree G1 H2-X Go2 B2">
    <a href="https://github.com/guma-robots/guma-unitree-devkit"><img src="https://img.shields.io/badge/Toolkit-guma--unitree--devkit-16A34A?style=flat-square" alt="GUMA Unitree Toolkit"></a>
  </p>
  <p>
    <a href="https://www.lllrobots.com/assets/github-media/vid_g1_sim2real_robustness_1080p.mp4"><img src="https://www.lllrobots.com/assets/github-media/gif_g1_sim2real_robustness.gif" width="82%" alt="Unitree G1 Sim-to-Real Push Recovery and MuJoCo Alignment"></a><br>
    <sub>Click the animation to watch the full 1080p Unitree G1 Sim-to-Real recovery clip</sub>
  </p>
</div>

## What It Checks

- **Joint Mapping (`check-mapping`)**: Verifies 1-to-1 Sim-to-SDK2 joint order bijection, default joint poses, and action scales for `g1_29dof`, `h2_x_31dof`, `go2_12dof`, and `b2_12dof`.
- **PD Gains &amp; Control Rate (`check-gains`)**: Screens `kp` / `kd` / torque caps (`0.90x` margin), flags undamped `kp > 0, kd == 0`, checks damping E-stop floors, and verifies exact `low_level_hz % policy_hz == 0` decimation.
- **Observation Alignment (`check-obs`)**: Catches observation vector length drift and `wxyz` / `xyzw` quaternion ordering bugs before hardware runs.
- **Full Bundle Audit (`audit-bundle`)**: Runs all checks together with a physical deployment safety checklist (MuJoCo check, overhead gantry, wired E-stop).

## ⚡ Quickstart

```bash
pip install --no-deps git+https://github.com/guma-robots/unitree-sim2real-preflight-bench.git
unitree-sim2real profiles
unitree-sim2real audit-bundle examples/sample_g1_bundle.json --strict
```

## 🤖 Supported Unitree Whole-Robot Profiles

<p align="center">
  <img src="https://www.lllrobots.com/assets/github-media/hardware_support_matrix.png" width="96%" alt="Supported Unitree Whole-Robot Matrix">
</p>

This module powers `guma sim2real` inside **[GUMA Unitree Toolkit](https://github.com/guma-robots/guma-unitree-devkit)**.

<details>
<summary><strong>Development &amp; Local Tests</strong></summary>

```bash
python3 -IB -m unittest discover -s tests -v
```

- Pure Python 3.10+ standard library; runs locally or in CI without GPU or live robot hardware.
- Always run a full `unitree_mujoco` verification and use a load-rated gantry + wired E-stop on physical humanoids.

</details>

## License

Code and documentation are released under [Apache-2.0](LICENSE). Commercial software &amp; hardware licensing details are in [`COMMERCIAL_LICENSE.md`](COMMERCIAL_LICENSE.md).
