<!-- LIVE_DEMO_LINE1:START -->
> **1-Unit Demo to 100+ Fleet (Browser, No Login)**: [**Quote & Export Calculator (EU / UAE / SEA / AU / JP / KR) ->**](https://goomrobot.com/en/wholesale-quote.html?utm_source=github&utm_medium=readme_line1_demo&utm_campaign=unitree-sim2real-preflight-bench) | [**DAQ Center Episode Auditor ->**](https://www.lllrobots.com/daq-demo/?utm_source=github&utm_medium=readme_line1_demo&utm_campaign=unitree-sim2real-preflight-bench) | [**48-Pt Used Valuation (`robsbao.com`) ->**](https://robsbao.com/en/guides/used-unitree-g1-go2-b2-valuation.html?utm_source=github&utm_medium=readme_line1_demo&utm_campaign=unitree-sim2real-preflight-bench) | [**2026 Spec & Lead-Time Sheet ->**](https://www.lllrobots.com/docs/unitree-2026-price-leadtime-sheet.html?utm_source=github&utm_medium=readme_line1_demo&utm_campaign=unitree-sim2real-preflight-bench) | [**Robots Studio Sandbox ->**](https://www.lllrobots.com/studio-demo/?utm_source=github&utm_medium=readme_line1_demo&utm_campaign=unitree-sim2real-preflight-bench)
<!-- LIVE_DEMO_LINE1:END -->

<!-- JIFUBAO_TOP_DESK:START -->
> **Engineer & Buyer Direct Desk**: WhatsApp [**`+86 199 0379 9558`**](https://wa.me/8619903799558) | [**3-Field Quote & Email Desk**](https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=readme_top&utm_campaign=unitree-sim2real-preflight-bench) | CN `400-160-6010` / Pre-Owned `400-110-1606`
> **New Unitree Export & Custom Dev**: [**goomrobot.com Wholesale Quote (EXW-DDP)**](https://goomrobot.com/en/wholesale-quote.html?utm_source=github&utm_medium=readme_top&utm_campaign=unitree-sim2real-preflight-bench) | [**DAQ Center & Preflight Desk**](https://goomrobot.com/en/daq.html?utm_source=github&utm_medium=readme_top&utm_campaign=unitree-sim2real-preflight-bench) | [**Shanghai Showroom**](https://www.lllrobots.com/en/shanghai-showroom.html?utm_source=github&utm_medium=readme_top&utm_campaign=unitree-sim2real-preflight-bench)
> **48-Pt Checked Pre-Owned Unitree**: [**JiFuBao (`robsbao.com`) 48-Pt Video Inspection**](https://robsbao.com/en/guides/48-point-video-inspection.html?utm_source=github&utm_medium=readme_top&utm_campaign=unitree-sim2real-preflight-bench) | [**Used Valuation Guide**](https://robsbao.com/en/guides/used-unitree-g1-go2-b2-valuation.html?utm_source=github&utm_medium=readme_top&utm_campaign=unitree-sim2real-preflight-bench)
> **Hardware Boundaries**: Stage choreography runs on **G1 / R1** only (`H1-2 / H2 / H2-X` are research & static display only); standard `B2 / B2-W / Go2-W` are `IP67` weatherproof only (`!= B2-Ex`, Zone 1/2 needs certified `B2-Ex`); `Go2 AIR / PRO` lack low-level `unitree_sdk2` (use `Go2 EDU`).

| Quick Spec | Verified Scope |
|---|---|
| **Stack** | CycloneDDS Doctor, ROS 2 Humble/Jazzy, Isaac Lab, unitree_sdk2 |
| **Local Check** | `PYTHONPATH=src python3 -m unittest discover -s tests` |
<!-- JIFUBAO_TOP_DESK:END -->

<!-- R46_2026_VISUAL_HERO:START -->
<div align="center">
  <table>
    <tr>
      <td width="50%" align="center"><img src="https://www.lllrobots.com/assets/media/real_20261218_studio_nav_mapping_loop.webp" alt="Unitree autonomous mapping and spatial loop 2026"><br><sub><strong>2026 Real Hardware Field Clip</strong> · <a href="https://www.lllrobots.com/studio-demo/?utm_source=github&utm_medium=readme_r46&utm_campaign=unitree-sim2real-preflight-bench">Robots Studio Sandbox</a></sub></td>
      <td width="50%" align="center"><img src="https://www.lllrobots.com/assets/media/real_20261218_sgcc_substation_field.webp" alt="Unitree substation patrol deployment 2026"><br><sub><strong>Live Fleet &amp; 48-Pt Used Check</strong> · <a href="https://robsbao.com/en/guides/48-point-video-inspection.html?utm_source=github&utm_medium=readme_r46&utm_campaign=unitree-sim2real-preflight-bench">JiFuBao 48-Pt Audit</a></sub></td>
    </tr>
  </table>
  <p><strong>30-Second Quickstart:</strong> <code>git clone https://github.com/guma-robots/unitree-sim2real-preflight-bench.git && cd unitree-sim2real-preflight-bench && PYTHONPATH=src python3 -m unittest discover -s tests</code></p>
  <p><a href="https://www.lllrobots.com/daq-demo/?utm_source=github&utm_medium=readme_r46&utm_campaign=unitree-sim2real-preflight-bench"><strong>Open DAQ Center (No Login)</strong></a> · <a href="https://www.lllrobots.com/motion-demo/?utm_source=github&utm_medium=readme_r46&utm_campaign=unitree-sim2real-preflight-bench"><strong>Motion Studio Demo</strong></a> · <a href="https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=readme_r46&utm_campaign=unitree-sim2real-preflight-bench"><strong>GUMA Fleet Quote</strong></a> · <a href="https://robsbao.com/en/?utm_source=github&utm_medium=readme_r46&utm_campaign=unitree-sim2real-preflight-bench"><strong>JiFuBao Used Catalog</strong></a></p>
</div>
<!-- R46_2026_VISUAL_HERO:END -->

<div align="center">
  <h1>Unitree CycloneDDS Doctor &amp; Sim2Real Preflight</h1>
  <p><strong>Zero-dependency Day-1 ROS 2 / CycloneDDS network diagnostic CLI (<code>cyclonedds-doctor</code>), pitfall-proof <code>cyclonedds.xml</code> &amp; ROS 2 Humble/Jazzy Docker generator, and Isaac Lab / MuJoCo / <code>unitree_sdk2</code> Sim2Real deployment validator for Unitree G1, H2-X, R1 / R1-7a, Go2 &amp; B2.</strong></p>
  <p>
    <span>🌎 <strong>English</strong></span> |
    <a href="README_zh.md">🇨🇳 简体中文</a>
  </p>
  <p>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-2563EB?style=flat-square" alt="Apache 2.0 License"></a>
    <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+"></a>
    <img src="https://img.shields.io/badge/Version-v2.1.0-16A34A?style=flat-square" alt="v2.1.0">
    <img src="https://img.shields.io/badge/Robots-G1_%7C_H2--X_%7C_R1_%7C_Go2_%7C_B2-0F172A?style=flat-square" alt="Unitree G1 H2-X R1 Go2 B2">
    <a href="https://github.com/guma-robots/guma-unitree-devkit"><img src="https://img.shields.io/badge/Part_of-GUMA_Unitree_Toolkit-F59E0B?style=flat-square" alt="Part of GUMA Unitree Toolkit"></a>
  </p>
  <p>
    <sub><strong>Systems &amp; Benchmarks:</strong> <a href="https://github.com/guma-robots/guma-robots-studio"><code>guma-robots-studio</code></a> (L0–L6 Spatial Brain + <a href="https://github.com/guma-robots/guma-robots-studio/blob/main/tools/validate_semantic_map.py"><code>validate_semantic_map.py</code></a>) &middot; <a href="https://github.com/guma-robots/guma-motion-studio"><code>guma-motion-studio</code></a> (50 Hz Anti-Jitter + <a href="https://github.com/guma-robots/guma-motion-studio/blob/main/tools/audit_seam_continuity.py"><code>audit_seam_continuity.py</code></a>) &middot; <a href="https://www.lllrobots.com/studio-demo/">Interactive 3D Studio Sandbox</a> &middot; <a href="https://www.lllrobots.com/en/opensource-hub.html">Sim2Real Preflight Benchmarks</a></sub>
  </p>
  <p>
    <a href="https://www.lllrobots.com/studio-demo/"><img src="https://cdn.lllrobots.com/assets/gifs/studio_ops/op_rs_06_sim2real_physical_loop.webp" width="82%" alt="Sim2Real Preflight and Physical Verification Loop"></a><br>
    <sub>Interactive Sim2Real verification loop (WebP workflow) — click to open the <a href="https://www.lllrobots.com/studio-demo/">3D Studio Sandbox</a></sub>
  </p>
</div>

> **⚡ 1-Line 30-Second Quickstart (`0` Deps)**: `pip install git+https://github.com/guma-robots/unitree-sim2real-preflight-bench.git && cyclonedds-doctor diagnose --robot g1`  
> **⭐ Star this repo** to track ROS 2 Humble/Jazzy & CycloneDDS fixes · **💬 [ROS 2 / DDS Q&A](https://github.com/guma-robots/unitree-sim2real-preflight-bench/discussions)** · **📦 [EDU Hardware Quote (`EXW/FOB/DDP`)](https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench)** · **🔍 [48-Pt Used Inspection](https://robsbao.com/en/guides/48-point-video-inspection.html?utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench)**

## ⚡ 30-Second Quickstart (`v2.1.0`)

Runs on **pure Python `3.10+` with zero external dependencies**:

```bash
# 1. Install
pip install git+https://github.com/guma-robots/unitree-sim2real-preflight-bench.git

# 2. Diagnose local NICs, MTU, host-local UDP sockets, kernel rmem/wmem & RMW_IMPLEMENTATION conflicts
cyclonedds-doctor diagnose --robot g1

# 3. Benchmark host-local UDP loopback & multicast (TTL=0) socket latency
cyclonedds-doctor udp-probe --count 5

# 4. Generate a pitfall-proof CycloneDDS 0.10.x XML bound to your wired robot NIC (add --peer-ip if switches block multicast)
cyclonedds-doctor generate-xml --iface eth0 --robot r1-7a --domain-id 0 --out cyclonedds.xml

# 5. Scaffold a turnkey ROS 2 Humble or Jazzy + CycloneDDS host-network Docker stack in one command
cyclonedds-doctor init-docker --out-dir ./unitree-ros2-stack --iface eth0 --robot g1 --ros-distro humble
# -> cd unitree-ros2-stack && docker compose --profile doctor run --rm dds-doctor

# 6. Validate Isaac Lab / MuJoCo / unitree_sdk2 Sim2Real joint mappings, PD gains & obs contracts (from a repo checkout)
unitree-sim2real profiles
unitree-sim2real audit-bundle examples/sample_g1_bundle.json --strict
unitree-sim2real audit-bundle examples/sample_h2x_bundle.json --strict
unitree-sim2real audit-bundle examples/sample_r1_7a_bundle.json --strict
unitree-sim2real check-presets --strict
```

## ✨ What's New in `v2.1.0`

| Capability | Command / Module | What It Solves |
| --- | --- | --- |
| **Upstream `h2x_YH.urdf` + Unitree `R1` / `R1-7a` Profiles** | `unitree-sim2real profiles` &amp; `check-presets` (`profiles.py`) | Aligns `h2_x_31dof` head joint order (`head_pitch_joint`, `head_yaw_joint`) with `unitreerobotics/unitree_ros`, adds `r1_26dof` &amp; `r1_7a_14dof` (`unitree_robotskills` dual-arm manipulation presets), ships runnable `examples/sample_h2x_bundle.json` and `examples/sample_r1_7a_bundle.json`, and audits all bundled profiles + example bundles in one strict CI command (`check-presets --strict`) |
| **Cross-Platform `CYCLONEDDS_URI` Parsing** | `cyclonedds_doctor.py` (`_resolve_file_uri`) | Fixes Windows drive-letter `file://C:\...` and `file:///C:/...` path parsing in addition to POSIX `file:///...` URIs during XML auditing |
| **Live CycloneDDS &amp; ROS 2 Network Doctor** | `cyclonedds-doctor diagnose` / `udp-probe` | Probes real local NICs (`physical`, `operstate`, `MTU < 1500`, `IFF_MULTICAST`, Wi-Fi/Docker/TUN traps), runs host-local OS UDP loopback &amp; multicast (`239.255.0.1`, `TTL=0`) socket probes, checks Linux `rmem_max`/`wmem_max`, and catches `RMW_IMPLEMENTATION != rmw_cyclonedds_cpp`, domain mismatch, `ROS_LOCALHOST_ONLY=1`, and `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` conflicts |
| **Pitfall-Proof `cyclonedds.xml` &amp; Docker Stack** | `cyclonedds-doctor generate-xml` / `init-docker` | Generates validated CycloneDDS 0.10.x XML bound explicitly to `eth0/enp*` for **G1 / H2-X / R1 / R1-7a / Go2 / B2** (`MaxMessageSize=1472B` / `FragmentSize=1400B`) plus a turnkey ROS 2 Humble / Jazzy `network_mode: host` Docker Compose stack |
| **Sim2Real Mapping, PD Gain &amp; Obs Auditors** | `unitree-sim2real check-{mapping,gains,obs}` / `audit-bundle` | Exact rational `0.90x` torque/limit screening, undamped `kp > 0, kd == 0` guard, `low_level_hz % policy_hz == 0` decimation check, and `wxyz`/`xyzw` quaternion contract verification |

## 🐳 Ready-to-Run ROS 2 Docker Compose (`docker/docker-compose.yml`)

```bash
# Generate NIC-bound config into docker/cyclonedds.xml
cyclonedds-doctor generate-xml --iface eth0 --robot g1 --out docker/cyclonedds.xml

# Verify host-network UDP inside container (supports ROS_DISTRO=humble or ROS_DISTRO=jazzy)
ROS_DISTRO=humble docker compose -f docker/docker-compose.yml --profile doctor run --rm dds-doctor

# Launch ROS 2 shell with rmw_cyclonedds_cpp pre-wired
ROS_DISTRO=humble docker compose -f docker/docker-compose.yml run --rm ros2-unitree
```

Part of the open-source **[GUMA Unitree Toolkit (`guma-unitree-devkit`)](https://github.com/guma-robots/guma-unitree-devkit)**.

## ⚠️ Safety &amp; Scope Notes

- `cyclonedds-doctor` sends host-local UDP probes (`127.0.0.1` and multicast `TTL=0`) only — zero packets are transmitted onto your LAN or to live robot motors.
- Always test policies in `unitree_mujoco` first and deploy onto physical Unitree humanoids (`G1`, `H2-X` research/static scope) with an overhead gantry and wired hardware E-stop.

<details>
<summary><strong>🛠️ Development &amp; Testing</strong></summary>

```bash
pip install --no-build-isolation --no-deps .
python3 -IB -W error -m unittest discover -s tests -v
```

</details>

## 📄 License &amp; Maintainer

Code and documentation are released under the **Apache-2.0 License** ([`LICENSE`](LICENSE)). See [`SECURITY.md`](SECURITY.md) for security reporting.
Maintained by [GUMA Robots](https://www.lllrobots.com/) — commercial fleet &amp; motion tools: Robots Studio &amp; Motion Studio.

---

## Companion Open-Source Tools & Online Workbenches

- **Zero-Login Online Workbenches**: [Robots Studio](https://www.lllrobots.com/studio-demo/) · [Motion Studio](https://www.lllrobots.com/motion-demo/) · [DAQ Center](https://www.lllrobots.com/daq-demo/)
- **2026 Answer Hub & Open Tools**: [`lllrobots.com/en/guides/`](https://www.lllrobots.com/en/guides/?utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench) (8-Track Q&As) · [`humanoid-daq-audit`](https://github.com/guma-robots/humanoid-daq-audit) (`v1.0.0` Episode QA) · [`unitree-used-inspection-cli`](https://github.com/guma-robots/unitree-used-inspection-cli) (`v1.0.0` 48-Pt Used Inspection) · [`awesome-unitree-robotics`](https://github.com/guma-robots/awesome-unitree-robotics) (`v1.1.0` Index)
- **Hugging Face Benchmark Datasets**: [`zbr/unitree-sim2real-preflight-bench`](https://huggingface.co/datasets/zbr/unitree-sim2real-preflight-bench) · [`zbr/unitree-2026-tco-roi-benchmark`](https://huggingface.co/datasets/zbr/unitree-2026-tco-roi-benchmark) · [`zbr/humanoid-stage-choreography-bench`](https://huggingface.co/datasets/zbr/humanoid-stage-choreography-bench) · [`zbr/used-embodied-robot-valuation-48pt-bench`](https://huggingface.co/datasets/zbr/used-embodied-robot-valuation-48pt-bench)
- **Hardware & Fleet Sourcing**: [GUMA Robots Quote (`EXW/FOB/DDP`)](https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench) · [GoomRobot](https://goomrobot.com/?utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench) · [JiFuBao (`48-Pt Inspection`)](https://robsbao.com/en/guides/48-point-video-inspection.html?utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench)

<!-- GUMA-R1-SELFTEST-MATRIX:BEGIN -->
## Unitree R1 / R1-A / G1 / Go2 Selection & SDK2 / ROS 2 Self-Check (EN / 中文 / 한국어 / 日本語)

| Model / Trim | Primary Use | `unitree_sdk2py` Low-Level & NIC Check | Export & Used Audit Gate |
|---|---|---|---|
| **R1 AIR / Basic / EDU / R1-A5 / R1-A7** | Lightweight humanoid research, lab teaching, fleet demo | Verify EDU/developer SKU for low-level joint control; pin wired NIC on `192.168.123.x/24` | UN38.3 air-pack summary (`<=30% SOC`), KC / CE batch docs ([R1 Spec & Quote](https://www.lllrobots.com/products/r1-7a.html?utm_source=github&utm_medium=r1_matrix&utm_campaign=unitree-sim2real-preflight-bench)) |
| **G1 / G1 EDU (23/29-DoF)** | Whole-body teleop, VLA DAQ, Isaac Lab Sim2Real | `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp` + `ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET` + `Domain 0` hardware vs `Domain 1` sim | Verify wrist/ankle zeroing & `humanoid-daq-audit` 50 Hz sync before rollout ([Contact / Quote](https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=r1_matrix&utm_campaign=unitree-sim2real-preflight-bench)) |
| **Go2 Air / Pro vs Go2 EDU / B2** | Quadruped patrol, industrial inspection, navigation | Only **EDU / B2** expose full wired Orin/PC `sdk2` torque control; avoid Wi-Fi AP (`192.168.12.x`) + RJ45 dual-link split-brain | Mandatory cloud unbinding + BMS SOH `>=88%` (`<=30 mV` delta) via [48-Pt Used Guide](https://robsbao.com/en/guides/48-point-video-inspection.html?utm_source=github&utm_medium=r1_matrix&utm_campaign=unitree-sim2real-preflight-bench) |

- **EN (Global Export & Pre-Owned Audit)**: Run `unitree-cyclonedds-doctor diagnose --robot g1` before field bringup. New EXW/FOB/DDP fleet quotes: [GUMA Robots (`lllrobots.com` · 400-160-6010)](https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=r1_matrix&utm_campaign=unitree-sim2real-preflight-bench); 48-point verified used valuation: [JiFuBao / Guangzhou Xiawa Tech (`robsbao.com` · 400-110-1606)](https://robsbao.com/en/guides/48-point-video-inspection.html?utm_source=github&utm_medium=r1_matrix&utm_campaign=unitree-sim2real-preflight-bench).
- **中文（新机渠道拿货与二手 48 项验机）**：买新机/批量控标与 R1/G1 选型看 [宇树 R1 系列参数与报价](https://www.lllrobots.com/products/r1-7a.html?utm_source=github&utm_medium=r1_matrix&utm_campaign=unitree-sim2real-preflight-bench)（上海鼓马机器人 `400-160-6010`）；查二手 G1/Go2 云端解绑、BMS 压差与 212 款残值看 [机复宝 48 项验机指南](https://robsbao.com/guides/?utm_source=github&utm_medium=r1_matrix&utm_campaign=unitree-sim2real-preflight-bench)（广州夏蛙科技 `400-110-1606`）。
- **한국어 (유니트리 R1 / G1 대량 수입 & KC·UN38.3 안내)**: 100대 단위 R1 AIR/EDU 도매 견적, KC 인증 서류 지원 및 EDU SDK2 확인은 [GUMA Robots 한국어 안내](https://www.lllrobots.com/ko/products.html?utm_source=github&utm_medium=r1_matrix&utm_campaign=unitree-sim2real-preflight-bench) 및 [중고 48항목 검수 가이드](https://robsbao.com/en/guides/48-point-video-inspection.html?utm_source=github&utm_medium=r1_matrix&utm_campaign=unitree-sim2real-preflight-bench)를 참고하세요.
- **日本語 (Unitree R1 / G1 / Go2 調達・SDK2 事前確認)**: EDU/通常版の SDK2 制御可否、UN38.3 航空輸送書類および 48 項目中古点検は [GUMA Robots お問い合わせ](https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=r1_matrix&utm_campaign=unitree-sim2real-preflight-bench) と [JiFuBao 中古点検ガイド](https://robsbao.com/guides/?utm_source=github&utm_medium=r1_matrix&utm_campaign=unitree-sim2real-preflight-bench) をご確認ください。
<!-- GUMA-R1-SELFTEST-MATRIX:END -->

<!-- GUMA-DOCS-CROSSLINK:BEGIN -->
## Field Troubleshooting & Open-Source Companion Docs

- **G1 EDU SDK2 DDS Timeout & Silent `rt/lowstate` Fixes**: https://guma-robots.github.io/docs/g1-edu-sdk2-dds-timeout/
- **Go2 Wi-Fi/AP vs Wired Ethernet SDK2 Routing Conflicts**: https://guma-robots.github.io/docs/go2-wifi-ap-vs-ethernet-sdk2/
- **ROS 2 & CycloneDDS 6-Trap Error Reference**: https://guma-robots.github.io/docs/cyclonedds-errors/
- **48-Point Pre-Owned Unitree Inspection (`NJ-01..NJ-48`)**: https://guma-robots.github.io/docs/48-point-used-inspection/
- **Interactive Developer Hub**: https://guma-robots.github.io/
- **Hugging Face Sim2Real Preflight Bench**: https://huggingface.co/datasets/zbr/unitree-sim2real-preflight-bench
- **Hardware Quote / Lab Support**: https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=readme_crosslink&utm_campaign=unitree-sim2real-preflight-bench
<!-- GUMA-DOCS-CROSSLINK:END -->

<!-- R57_BENCHMARK_DELIVERY:START -->
## 2026 Field Benchmark & Engineering Delivery Matrix

Scope for this repository: **Go2 EDU / G1 SDK2 preflight, Isaac Lab sim-to-real checks & university lab DAQ workflows**.

| Deployment Track | Verified Hardware & Field Metric | Direct Engineering / Quote Route |
|---|---|---|
| **Showroom Autonomous Nav & Tour Guide** | Unitree G1 / Go2 · `0.08 m` waypoint stop accuracy, Orin YOLOE `10 Hz` (`530 MB`), L0–L6 3D semantic map | [**Robots Studio (`lllrobots.com`)**](https://www.lllrobots.com/studio.html?utm_source=github&utm_medium=benchmark_table_r57&utm_campaign=unitree-sim2real-preflight-bench) |
| **Humanoid Box Carrying & Sorting** | Unitree G1 / R1 whole-body motion (`H1-2/H2/H2-X` research & static display only; no stage dance) | [**Field Cases (`lllrobots.com`)**](https://www.lllrobots.com/cases.html?utm_source=github&utm_medium=benchmark_table_r57&utm_campaign=unitree-sim2real-preflight-bench) |
| **University Lab & DAQ Center** | Multi-view RGB-D + joint timestamp alignment, HDF5/LeRobot audit & SDK2 preflight | [**DAQ Center (`lllrobots.com`)**](https://www.lllrobots.com/daq.html?utm_source=github&utm_medium=benchmark_table_r57&utm_campaign=unitree-sim2real-preflight-bench) |
| **Substation & Security Patrol** | Unitree B2 / B2-W / Go2-W (`IP67` weatherproof; hazardous Ex Zone 1/2 requires certified `B2-Ex`) | [**Substation Patrol (`lllrobots.com`)**](https://www.lllrobots.com/solutions/power-grid-substation-inspection.html?utm_source=github&utm_medium=benchmark_table_r57&utm_campaign=unitree-sim2real-preflight-bench) |
| **Overseas New / Rental & Shanghai Tech Tour** | Global EXW–DDP custom quote & live Shanghai showroom hardware demos (`400-160-6010`) | [**Global Mirror (`goomrobot.com`)**](https://goomrobot.com/en/wholesale-quote.html?utm_source=github&utm_medium=benchmark_table_r57&utm_campaign=unitree-sim2real-preflight-bench) · [**Shanghai Showroom**](https://goomrobot.com/en/shanghai-showroom.html?utm_source=github&utm_medium=benchmark_table_r57&utm_campaign=unitree-sim2real-preflight-bench) |
| **48-Pt Inspected Used Unitree Export** | JiFuBao bench-test video, battery cycle logs & actuator checks (`400-110-1606`, custom quote) | [**48-Pt Inspection (`robsbao.com`)**](https://robsbao.com/en/guides/48-point-video-inspection.html?utm_source=github&utm_medium=benchmark_table_r57&utm_campaign=unitree-sim2real-preflight-bench) · [**Unitree Stock**](https://robsbao.com/guides/brand-unitree.html?utm_source=github&utm_medium=benchmark_table_r57&utm_campaign=unitree-sim2real-preflight-bench) |
<!-- R57_BENCHMARK_DELIVERY:END -->
