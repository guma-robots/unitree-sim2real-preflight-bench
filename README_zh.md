<div align="center">
  <h1>宇树 CycloneDDS 网络诊断与 Sim2Real 部署预检工具</h1>
  <p><strong>零第三方依赖的宇树 ROS 2 / CycloneDDS 第一天排障诊断 CLI（<code>cyclonedds-doctor</code>）、防踩坑 <code>cyclonedds.xml</code> 与 ROS 2 Humble/Jazzy Docker 生成器，以及面向宇树 G1、H2-X、Go2 与 B2 的 Isaac Lab / MuJoCo / <code>unitree_sdk2</code> Sim2Real 预检工具。</strong></p>
  <p>
    <a href="README.md">🌎 English</a> |
    <span>🇨🇳 <strong>简体中文</strong></span>
  </p>
  <p>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-2563EB?style=flat-square" alt="Apache 2.0 协议"></a>
    <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+"></a>
    <img src="https://img.shields.io/badge/Version-v2.0.0-16A34A?style=flat-square" alt="v2.0.0">
    <img src="https://img.shields.io/badge/Robots-G1_%7C_H2--X_%7C_Go2_%7C_B2-0F172A?style=flat-square" alt="宇树 G1 H2-X Go2 B2">
    <a href="https://github.com/guma-robots/guma-unitree-devkit"><img src="https://img.shields.io/badge/%E5%B1%9E%E4%BA%8E-GUMA_Unitree_Toolkit-F59E0B?style=flat-square" alt="GUMA Unitree Toolkit"></a>
  </p>
  <p>
    <a href="https://www.lllrobots.com/assets/github-media/vid_g1_sim2real_robustness_1080p.mp4"><img src="https://www.lllrobots.com/assets/github-media/gif_g1_sim2real_robustness.gif" width="80%" alt="宇树 G1 Sim-to-Real 抗推搡恢复与 MuJoCo 对齐"></a><br>
    <sub>点击动图观看 1080P 宇树 G1 Sim-to-Real 抗扰动恢复实拍</sub>
  </p>
</div>

## ⚡ 30 秒本地跑通（`v2.0.0`）

纯 **Python `3.10+` 标准库（零第三方依赖）**：

```bash
# 1. 安装
pip install git+https://github.com/guma-robots/unitree-sim2real-preflight-bench.git

# 2. 一键体检本机网卡、MTU、本机 UDP 套接字、内核 rmem/wmem 与 RMW_IMPLEMENTATION 冲突
cyclonedds-doctor diagnose --robot g1

# 3. 多次采样实测本机 UDP 回环与组播（TTL=0）延迟与丢包
cyclonedds-doctor udp-probe --count 5

# 4. 按有线网卡与目标机型生成防踩坑 CycloneDDS 0.10.x 配置（交换机禁组播时可追加 --peer-ip）
cyclonedds-doctor generate-xml --iface eth0 --robot g1 --domain-id 0 --out cyclonedds.xml

# 5. 一键生成开箱即跑的 ROS 2 Humble / Jazzy + CycloneDDS Docker 环境
cyclonedds-doctor init-docker --out-dir ./unitree-ros2-stack --iface eth0 --robot g1 --ros-distro humble
# -> cd unitree-ros2-stack && docker compose --profile doctor run --rm dds-doctor

# 6. 运行 v1.0.0 Sim2Real 关节映射、PD 增益与观测契约预检（仓库检出目录）
unitree-sim2real profiles
unitree-sim2real audit-bundle examples/sample_g1_bundle.json --strict
```

## ✨ `v2.0.0` 核心能力

- **实时 CycloneDDS / ROS 2 排障医生（`cyclonedds-doctor diagnose`）**：实测本机网卡（UP/DOWN、MTU `< 1500` 分片风险、组播标志、Wi-Fi/Docker 网桥误绑）、真实 OS UDP 回环与本机组播（`239.255.0.1`, `TTL=0`）延迟探测、Linux `net.core.rmem_max` 接收缓冲检查，并直接揪出 `RMW_IMPLEMENTATION` 冲突、`ROS_LOCALHOST_ONLY=1` 与 Jazzy `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` 等第一天高频坑。
- **防踩坑 `cyclonedds.xml` 生成器（`cyclonedds-doctor generate-xml`）**：针对宇树 **G1 / H2-X / Go2 / B2** 生成经 XML 自检的 CycloneDDS 0.10.x 配置（显式绑定 `eth0/enp*`、`10MB` UDP 接收缓冲、`FragmentSize=1400B`、可选 `--peer-ip` 单播发现与即复制环境变量脚本）。
- **开箱即跑的 ROS 2 Humble / Jazzy Docker Compose（`docker/docker-compose.yml` &amp; `init-docker`）**：内置 `network_mode: host` + `ipc: host` + `rmw_cyclonedds_cpp` + 只读挂载 `cyclonedds.xml`，支持一条命令切换 Humble / Jazzy。
- **100% 兼容 `v1.0.0` Sim2Real 预检命令**：完整保留 `profiles`、`check-mapping`、`check-gains`、`check-obs`、`audit-bundle` 精确有理数校验与全部 24 项原有单测。

本仓库是开源工具箱 **[GUMA Unitree Toolkit（`guma-unitree-devkit`）](https://github.com/guma-robots/guma-unitree-devkit)** 的核心模块之一。

## ⚠️ 安全边界说明

- `cyclonedds-doctor` 的 UDP 探测严格限定在 `127.0.0.1` 回环与本机组播（`TTL=0`），绝不向局域网或真机电机发送任何控制报文。
- 策略上真机前务必先经 `unitree_mujoco` 仿真验证，并在真机侧接入龙门保护吊架与有线硬件急停开关（H2-X 仅限双足科研与静态展示场景）。

## 📄 开源协议与维护方

代码与文档按 **Apache-2.0 协议**（[`LICENSE`](LICENSE)）开源，安全报告见 [`SECURITY.md`](SECURITY.md)。
由 [GUMA Robots](https://www.lllrobots.com/) 维护 — 商业车队与动作软件：GUMA Robots Studio &amp; GUMA Motion Studio。
