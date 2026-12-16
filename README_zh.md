<div align="center">
  <h1>宇树 CycloneDDS 网络诊断与 Sim2Real 部署预检工具</h1>
  <p><strong>零第三方依赖的宇树 ROS 2 / CycloneDDS 第一天排障诊断 CLI（<code>cyclonedds-doctor</code>）、防踩坑 <code>cyclonedds.xml</code> 与 ROS 2 Humble/Jazzy Docker 生成器，以及面向宇树 G1、H2-X、R1 / R1-7a、Go2 与 B2 的 Isaac Lab / MuJoCo / <code>unitree_sdk2</code> Sim2Real 预检工具。</strong></p>
  <p>
    <a href="README.md">🌎 English</a> |
    <span>🇨🇳 <strong>简体中文</strong></span>
  </p>
  <p>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-2563EB?style=flat-square" alt="Apache 2.0 协议"></a>
    <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+"></a>
    <img src="https://img.shields.io/badge/Version-v2.1.0-16A34A?style=flat-square" alt="v2.1.0">
    <img src="https://img.shields.io/badge/Robots-G1_%7C_H2--X_%7C_R1_%7C_Go2_%7C_B2-0F172A?style=flat-square" alt="宇树 G1 H2-X R1 Go2 B2">
    <a href="https://github.com/guma-robots/guma-unitree-devkit"><img src="https://img.shields.io/badge/%E5%B1%9E%E4%BA%8E-GUMA_Unitree_Toolkit-F59E0B?style=flat-square" alt="GUMA Unitree Toolkit"></a>
  </p>
  <p>
    <a href="https://www.lllrobots.com/studio-demo/"><img src="https://cdn.lllrobots.com/assets/gifs/studio_ops/op_rs_06_sim2real_physical_loop.webp" width="82%" alt="Sim2Real 预检与真机验证闭环"></a><br>
    <sub>Sim2Real 预检与真机物理验证闭环工作流 — 点击打开 <a href="https://www.lllrobots.com/studio-demo/">3D Studio 交互沙箱</a></sub>
  </p>
</div>

> **⚡ 1 行命令 30 秒跑通（零第三方依赖）**：`pip install git+https://github.com/guma-robots/unitree-sim2real-preflight-bench.git && cyclonedds-doctor diagnose --robot g1`  
> **⭐ 点击右上角 Star 收藏**追踪 ROS 2 / CycloneDDS 排障更新 · **💬 [ROS 2 联调问答](https://github.com/guma-robots/unitree-sim2real-preflight-bench/discussions)** · **📦 [EDU 开发版整机采购报价](https://www.lllrobots.com/contact.html?utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench)** · **🔍 [48 项二手验机指南](https://robotandpet.com/guides/48-point-video-inspection.html?utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench)**

## ⚡ 30 秒本地跑通（`v2.1.0`）

纯 **Python `3.10+` 标准库（零第三方依赖）**：

```bash
# 1. 安装
pip install git+https://github.com/guma-robots/unitree-sim2real-preflight-bench.git

# 2. 一键体检本机网卡、MTU、本机 UDP 套接字、内核 rmem/wmem 与 RMW_IMPLEMENTATION 冲突
cyclonedds-doctor diagnose --robot g1

# 3. 多次采样实测本机 UDP 回环与组播（TTL=0）延迟与丢包
cyclonedds-doctor udp-probe --count 5

# 4. 按有线网卡与目标机型生成防踩坑 CycloneDDS 0.10.x 配置（交换机禁组播时可追加 --peer-ip）
cyclonedds-doctor generate-xml --iface eth0 --robot r1-7a --domain-id 0 --out cyclonedds.xml

# 5. 一键生成开箱即跑的 ROS 2 Humble / Jazzy + CycloneDDS Docker 环境
cyclonedds-doctor init-docker --out-dir ./unitree-ros2-stack --iface eth0 --robot g1 --ros-distro humble
# -> cd unitree-ros2-stack && docker compose --profile doctor run --rm dds-doctor

# 6. 运行 Sim2Real 关节映射、PD 增益、观测契约与全预设自检（仓库检出目录）
unitree-sim2real profiles
unitree-sim2real audit-bundle examples/sample_g1_bundle.json --strict
unitree-sim2real audit-bundle examples/sample_h2x_bundle.json --strict
unitree-sim2real audit-bundle examples/sample_r1_7a_bundle.json --strict
unitree-sim2real check-presets --strict
```

## ✨ `v2.1.0` 核心能力

- **对齐上游 `h2x_YH.urdf` 与新增 Unitree `R1` / `R1-7a` 预设**：同步 `unitreerobotics/unitree_ros` 中 `h2_x_31dof` 头部关节顺序（`head_pitch_joint`、`head_yaw_joint`），新增 `r1_26dof` 与 `r1_7a_14dof` 双臂操作预设、可运行示例 `examples/sample_h2x_bundle.json` / `examples/sample_r1_7a_bundle.json`，并提供 `unitree-sim2real check-presets --strict` 一键校验。
- **跨平台 `CYCLONEDDS_URI` 解析修复**：修复 Windows 盘符路径 `file://C:\...` 与 `file:///C:/...` 在 XML 体检中的路径解析。
- **实时 CycloneDDS / ROS 2 排障医生（`cyclonedds-doctor diagnose`）**：实测本机网卡（UP/DOWN、MTU `< 1500` 分片风险、组播标志、Wi-Fi/Docker 网桥误绑）、真实 OS UDP 回环与本机组播（`239.255.0.1`, `TTL=0`）延迟探测、Linux `net.core.rmem_max` 接收缓冲检查，并直接揪出 `RMW_IMPLEMENTATION` 冲突、`ROS_LOCALHOST_ONLY=1` 与 Jazzy `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` 等第一天高频坑。
- **防踩坑 `cyclonedds.xml` 生成器与 Docker 栈（`generate-xml` / `init-docker`）**：针对宇树 **G1 / H2-X / R1 / R1-7a / Go2 / B2** 生成经 XML 自检的 CycloneDDS 0.10.x 配置（显式绑定 `eth0/enp*`、`10MB` UDP 接收缓冲、`FragmentSize=1400B`、可选 `--peer-ip` 单播发现），并一键生成 ROS 2 Humble / Jazzy Docker Compose 环境。
- **Sim2Real 预检命令全覆盖**：完整保留 `profiles`、`check-mapping`、`check-gains`、`check-obs`、`audit-bundle` 精确有理数校验与全部单测。

本仓库是开源工具箱 **[GUMA Unitree Toolkit（`guma-unitree-devkit`）](https://github.com/guma-robots/guma-unitree-devkit)** 的核心模块之一。

## ⚠️ 安全边界说明

- `cyclonedds-doctor` 的 UDP 探测严格限定在 `127.0.0.1` 回环与本机组播（`TTL=0`），绝不向局域网或真机电机发送任何控制报文。
- 策略上真机前务必先经 `unitree_mujoco` 仿真验证，并在真机侧接入龙门保护吊架与有线硬件急停开关（H2-X 仅限双足科研与静态展示场景）。

## 📄 开源协议与维护方

代码与文档按 **Apache-2.0 协议**（[`LICENSE`](LICENSE)）开源，安全报告见 [`SECURITY.md`](SECURITY.md)。
由 [GUMA Robots](https://www.lllrobots.com/) 维护 — 商业车队与动作软件：Robots Studio &amp; Motion Studio。

---

## 配套开源生态与免登录在线工作台

- **免登录在线交互工作台**：[Robots Studio](https://www.lllrobots.com/studio-demo/) · [Motion Studio](https://www.lllrobots.com/motion-demo/) · [DAQ Center](https://www.lllrobots.com/daq-demo/)
- **2026 选型问答中心与开源工具**：[`lllrobots.com/guides/`](https://www.lllrobots.com/guides/?utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench)（8 大赛道全指南） · [`humanoid-daq-audit`](https://github.com/guma-robots/humanoid-daq-audit)（`v1.0.0` 具身数采质检） · [`unitree-used-inspection-cli`](https://github.com/guma-robots/unitree-used-inspection-cli)（`v1.0.0` 48 项二手验机） · [`awesome-unitree-robotics`](https://github.com/guma-robots/awesome-unitree-robotics)（`v1.1.0` 全栈索引）
- **Hugging Face 开源基准数据集**：[`zbr/unitree-sim2real-preflight-bench`](https://huggingface.co/datasets/zbr/unitree-sim2real-preflight-bench) · [`zbr/unitree-2026-tco-roi-benchmark`](https://huggingface.co/datasets/zbr/unitree-2026-tco-roi-benchmark) · [`zbr/humanoid-stage-choreography-bench`](https://huggingface.co/datasets/zbr/humanoid-stage-choreography-bench) · [`zbr/used-embodied-robot-valuation-48pt-bench`](https://huggingface.co/datasets/zbr/used-embodied-robot-valuation-48pt-bench)
- **整机采购与维保生态**：[鼓马机器人商务报价 (`EXW/FOB/DDP`)](https://www.lllrobots.com/contact.html?utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench) · [GoomRobot](https://goomrobot.com/?utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench) · [机复宝 JiFuBao (`48 项验机`)](https://robotandpet.com/guides/48-point-video-inspection.html?utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench)
