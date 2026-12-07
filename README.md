# Unitree Sim2Real Pre-Flight Bench (`unitree-sim2real-preflight-bench`)

**`unitree-sim2real-preflight-bench` (`v1.0.0`)** is a zero-runtime-dependency, pure-Python 3.10+ stdlib offline Sim2Real pre-flight validator (`unitree-sim2real`) exposing **5 offline subcommands** (`profiles`, `check-mapping`, `check-gains`, `check-obs`, `audit-bundle`) verified by **24 offline unit tests** across all **4 canonical complete Unitree platforms** (`g1_29dof`, `h2_x_31dof`, `go2_12dof`, `b2_12dof`) before moving Isaac Lab 3.0 or MuJoCo RL policies onto `unitree_sdk2`. Every check runs strictly offline on local regular JSON files (capped at `2 MiB`, exact `Decimal -> Fraction` bounds, `0.90x` conservative default safety scaling, zero application network calls, zero actuator writes).

## 1. Per-Command Pre-Flight Coverage (`5` Subcommands)

| Command | Failure Mode Caught Before Hardware Boot | Supported Profiles | Exact Offline Verification |
| --- | --- | --- | --- |
| `unitree-sim2real profiles` | Wrong DoF, control rate, or gantry expectation | `g1_29dof`, `h2_x_31dof`, `go2_12dof`, `b2_12dof` | Immutable `MappingProxyType` QA profiles filtered by `--morphology` |
| `unitree-sim2real check-mapping` | Breadth-first Isaac Lab vs. leg-by-leg `unitree_sdk2` joint-index scramble | All 4 profiles | Exact 1-to-1 bijection, canonical SDK2 order, `sim_to_sdk2_map` permutation, `0.90x` pose & `action_scale` |
| `unitree-sim2real check-gains` | Over-stiff `kp`, undamped `kd=0`, torque overshoot, or non-integer decimation (e.g. `500Hz/60Hz`) phase jitter | All 4 profiles | Exact rational `0.90x` `kp`/`kd`/`torque_limits_nm`, exact `low_level_hz % policy_hz == 0` (e.g. `500Hz/50Hz = 10`), damping E-stop floor |
| `unitree-sim2real check-obs` | Silent ONNX/JIT shape mismatch or `xyzw`/`wxyz` IMU quaternion attitude flip | All 4 profiles | `sum(obs_terms) * history_len == expected_obs_dim`, `expected_action_dim == dof`, `clip_*`, quaternion remap guard |
| `unitree-sim2real audit-bundle` | Skipping MuJoCo dry-run, wired E-stop, or humanoid overhead gantry | Complete deployment bundle | All 3 checks + cross-section profile consistency + mandatory physical safety checklist |

## 2. Architecture & Safety Boundary Diagrams

![unitree-sim2real-preflight-bench Pipeline Architecture](docs/arch_pipeline.svg)

![Fail-Closed Pre-Flight Safety Boundary](docs/safety_gate_flow.svg)

![Open-Source Toolkit vs Optional Commercial Software](docs/opencore_scope.svg)

## 3. Quickstart & One-Line Install (`pip` / Pure Stdlib)

- **Runtime requirement**: **Python 3.10+ standard library only** (`dependencies = []`, zero third-party runtime packages).
- **One-line install into a virtualenv**:

```bash
# Install directly from GitHub (zero third-party runtime dependencies)
pip install --no-deps git+https://github.com/guma-robots/unitree-sim2real-preflight-bench.git
# Or from a local clone (using `--no-build-isolation` requires `setuptools>=68` in the active env):
pip install --no-deps --no-build-isolation .

# Run all 5 offline pre-flight commands against bundled G1 synthetic examples (--strict CI mode)
unitree-sim2real profiles
unitree-sim2real check-mapping examples/sample_g1_mapping.json --strict
unitree-sim2real check-gains examples/sample_g1_gains.json --strict
unitree-sim2real check-obs examples/sample_g1_obs.json --strict
unitree-sim2real audit-bundle examples/sample_g1_bundle.json --strict

# Execute the offline unit test suite without installing (zero bytecode written)
python3 -IB -m unittest discover -s tests -v
```

### Structured Exit Codes

- `0`: All Sim2Real pre-flight checks passed (or non-strict report mode completed without input errors).
- `1`: Mapping, gain, observation, or physical checklist gate failed under `--strict`.
- `2`: Fail-closed argument or input error (invalid CLI flag, `NaN`/out-of-range `--safety-scale`, missing file, symlink/UNC/device path, >2 MiB file, binary NUL byte, duplicate JSON key, lone UTF-16 surrogate, or malformed JSON), emitted as ASCII-safe JSON (`allow_nan=False`).

## 4. Open-Source Toolkit vs. Optional Commercial Software (`GUMA Robots`)

- **Open-Source (`Apache-2.0`, this repository)**: Offline Sim2Real pre-flight CLI, immutable synthetic QA profiles, and test fixtures under [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE). Part of the **GUMA Robots** open-source suite (`github.com/guma-robots`), alongside [`guma-unitree-devkit`](https://github.com/guma-robots/guma-unitree-devkit).
- **Optional Commercial Software**: **GUMA Robots Studio** (commercial fleet mapping, electronic geofencing, and showroom navigation console) and **GUMA Motion Studio** (commercial 7-mode choreography console backed by simulation-screened motion workflows; physical floor rehearsal required before live stage events). See [`COMMERCIAL_LICENSE.md`](COMMERCIAL_LICENSE.md).

## 5. Live 3D Sandbox, Experience Center & Commercial Desk

- **Open-Source Ecosystem Hub**: <https://www.lllrobots.com/en/opensource-hub.html?utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench>

- **Zero-Login 3D Virtual Sandbox**: [Launch GUMA Robots Studio 3D Sandbox](https://www.lllrobots.com/studio-demo/?lang=en&utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench)

- **Shanghai Experience Center**: [Book an On-Site Visit or Video Walkthrough](https://www.lllrobots.com/en/shanghai-showroom.html?utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench) — 1F, Bldg 3, Zone B, Lane 188 Yizhou Rd, Shanghai

- **Request a Written Unitree Complete-Robot Quote (EXW / FOB / DDP)**: <https://www.lllrobots.com/en/contact.html?source=g1-edu&utm_source=github&utm_medium=readme&utm_campaign=unitree-sim2real-preflight-bench#rfq-form>

- **Overseas WhatsApp Business**: [+86 199 0379 9558](https://wa.me/8619903799558?text=Hi%20GUMA%20Robots%2C%20I%20found%20unitree-sim2real-preflight-bench%20on%20GitHub%20and%20would%20like%20a%20Unitree%20quote.) · **Hotline**: `+86 400-160-6010`

## 6. Honest Engineering & Physical Safety Boundaries

Built-in `kp`, `kd`, torque, and joint soft-limit numbers are **synthetic conservative offline QA defaults**, not vendor-certified actuator ratings. Passing this offline CLI gate does not authorize unattended physical robot execution: real-robot deployment remains `PENDING` until validated against official Unitree SKU datasheets, `unitree_mujoco` simulation dry-runs, a wired hardware emergency stop, and a load-rated overhead gantry for bipedal humanoids (`Unitree G1` / `H2` / `H2-X`). Unitree H2 / H2-X remains scoped to bipedal research and static display rather than commercial stage dancing.
