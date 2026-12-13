# Real-Time Control Systems — 7 Simulations with Streamlit Dashboards

Seven self-contained, runnable Python simulations of real-time / embedded
control systems — each with working core logic, a Streamlit dashboard that
visualizes it live, and automated tests. Every simulator is seeded, so its
output is deterministic: same seed, same numbers, every run.

```
Real-Time_Control_System/
├── README.md                    <- you are here
├── run_all.sh                   <- one shared venv for all 7 dashboards
├── pyproject.toml               <- project metadata + ruff/pytest config
├── requirements.txt             <- consolidated runtime deps
├── requirements-dev.txt         <- dev deps (pytest, ruff)
├── benchmarks/bench.py          <- repeatable timing harness
├── tests/                       <- 27 tests, 92% core coverage
└── real_time_control_systems/
    ├── 01_rtos_drone_flight_controller/   flight_controller.py   (cascaded PID + complementary filter)
    ├── 02_fpga_motor_control/             motor_control.py       (fixed-point PID @ 20 kHz PWM)
    ├── 03_can_bus_diagnostics/            can_diagnostics.py     (OBD-II/CAN decode + DTC rules)
    ├── 04_robotic_arm_ik/                 arm_ik.py              (analytic 3-DOF inverse kinematics)
    ├── 05_smart_grid_load_balancing/      grid_balancer.py       (battery/gen/demand-response EMS)
    ├── 06_auv_uav_navigation_kalman/      kalman_nav.py          (2-D Kalman GPS+IMU fusion)
    └── 07_industrial_hmi_dashboard/       plant_simulator.py     (SCADA-style tanks + alarms)
```

Every project folder has the same structure:

```
<project>/
├── requirements.txt      <- exact pip dependencies for this project
├── <core_logic>.py        <- algorithm/simulation, also runnable standalone as a CLI
├── streamlit_app.py       <- interactive dashboard visualizing it live
└── README.md              <- project-specific setup, run commands, scope notes
```

## Quick start (any single project)

```bash
cd real_time_control_systems/01_rtos_drone_flight_controller
python3 -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python3 flight_controller.py        # run the core simulation from the CLI
streamlit run streamlit_app.py      # launch the dashboard (http://localhost:8501)
```

Or all seven at once (one shared venv; run dashboards one at a time on port
8501, or pass `--server.port XXXX` to run several):

```bash
bash run_all.sh
```

## Tests, lint, benchmarks

```bash
pip install -r requirements-dev.txt
ruff check .                                  # lint (config in pyproject.toml)
ruff format --check .                         # formatting
python -m pytest -q --cov=real_time_control_systems --cov-report=term
python benchmarks/bench.py --repeat 20        # timing harness (see BENCHMARKS.md)
```

CI (`.github/workflows/ci.yml`, Python 3.11 + 3.12) runs exactly: ruff,
compile-all, the test suite with coverage, and a smoke run of all 7 core CLIs.

## Benchmark results (before → after the production upgrade)

Full method, caveats and per-workload table in [BENCHMARKS.md](BENCHMARKS.md).

| Metric | Before | After | Improvement |
|---|---|---|---|
| Automated tests | **0** | **27 passing** | new (was untested) |
| Core coverage (474 stmts) | 0% (untested) | **92%** | **+92 pp** |
| Ruff findings | 64 | **0** | **−100%** |
| CI | none | lint + compile + tests + 7 CLI smoke runs (py3.11/3.12) | new |
| Runtime per workload | baseline in BENCHMARKS.md | all deltas within ±20% noise | **no claim** (see below) |

## What improved (X improved Y by doing Z)

| X (before) | Improved Y (after) | By doing Z |
|---|---|---|
| 0 automated tests; control math verified only by eye | **27 tests, 92% core coverage** | Adding `tests/test_cores.py` (PID saturation, fixed-point clamping, CAN encode/decode round-trips, IK↔FK round-trip to 1e-9, grid SOC bounds, Kalman-beats-dead-reckoning, plant alarm injection, seeded determinism) |
| Ruff 64 findings | **0 findings, format-clean** | Autofixing `dict()`→literals in the 7 dashboards, removing dead code (`raw_rpm`, unused `struct`), `zip(..., strict=True)`, lambda-assignments→`def`s, then `ruff format` |
| `predict()` allocated a fresh matrix + mutable default on every step | Constant matrix precomputed once; default-arg bug gone | Building the Kalman `B` matrix in `__init__` and using `accel=None` (B008) — mean 27.71→25.39 ms (−8.4%, inside the ±20% noise band, so no speedup is claimed) |
| No CI; breakage only found by hand | Every push/PR gated | Adding GitHub Actions: ruff + compileall + pytest/coverage + smoke-running all 7 simulator CLIs on Python 3.11/3.12 |
| README claimed "21 projects" incl. ML & Big-Data portfolios absent from this repo | README/`run_all.sh` describe exactly the 7 real-time projects present | Rewriting the README from the actual tree (and noting it in AUDIT.md) |
| No `.gitignore`/root requirements; venv + caches at risk of being committed | Clean, reproducible installs | Adding `.gitignore`, root `requirements.txt` + `requirements-dev.txt`, and `pyproject.toml` |
| Runtime speed | **No claim** — all 7 workloads within ±20% noise before/after | Algorithms intentionally unchanged (seeded outputs asserted identical by tests); see BENCHMARKS.md |

## Architecture

```mermaid
flowchart LR
  P1[01 Flight controller<br/>PID + complementary filter] --> D1[Streamlit dashboard]
  P2[02 FPGA motor<br/>fixed-point PID] --> D2[Streamlit dashboard]
  P3[03 CAN diagnostics<br/>OBD-II decode + DTCs] --> D3[Streamlit dashboard]
  P4[04 Robotic arm IK<br/>law of cosines] --> D4[Streamlit dashboard]
  P5[05 Smart grid EMS<br/>battery + DR dispatch] --> D5[Streamlit dashboard]
  P6[06 Kalman navigation<br/>GPS + IMU fusion] --> D6[Streamlit dashboard]
  P7[07 HMI plant<br/>PID tanks + alarms] --> D7[Streamlit dashboard]
  T[tests/ 27 tests] --> P1 & P2 & P3 & P4 & P5 & P6 & P7
```

## Known limitations (honest scope)

- The CAN project is a byte-packing teaching demo: RPM is packed into a
  single byte, so decoded RPM wraps above ~64×0.25·255. It is not a
  bit-accurate DBC decoder. See AUDIT.md.
- Simulations are deterministic teaching models (seeded RNG), not
  hardware-in-the-loop validated controllers.

## Docs

- [AUDIT.md](AUDIT.md) — detection evidence, findings P1/P2, fixes, assumptions
- [BENCHMARKS.md](BENCHMARKS.md) — before/after quality gates + runtime table and method
- [CHANGELOG.md](CHANGELOG.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md)

Requirements: Python 3.10+. License: Apache-2.0 (see [LICENSE](LICENSE)).
