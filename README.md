# Real-Time Control Systems — 9 Simulations with Streamlit Dashboards

Nine self-contained, runnable Python simulations of real-time / embedded
control systems — each with working core logic, a Streamlit dashboard that
visualizes it live, and automated tests. Every simulator is seeded, so its
output is deterministic: same seed, same numbers, every run.

```
Real-Time_Control_System/
├── README.md                    <- you are here
├── streamlit_app.py               <- unified app: all 9 dashboards, one URL (pages/)
├── pages/                         <- multipage wrappers (01…09)
├── .streamlit/config.toml         <- Streamlit Cloud config
├── render.yaml                    <- Render free single-service blueprint
├── run_all.sh                     <- one shared venv for all 9 dashboards
├── tools/run_simulation.py      <- unified CLI runner (CSV/JSON export)
├── Makefile                     <- make test/lint/bench/smoke/dashboards
├── scripts/boot_test_dashboards.py <- CI: executes all 9 dashboards headlessly
├── OPERATIONS.md                <- deploy/rollback/branch-protection runbook
├── Dockerfile + docker-compose.yml <- all 9 dashboards as containers (ports 8501-8509)
├── pyproject.toml               <- project metadata + ruff/pytest config
├── requirements.txt             <- consolidated runtime deps
├── requirements-dev.txt         <- dev deps (pytest, ruff)
├── benchmarks/bench.py          <- repeatable timing harness
├── tests/                       <- 49 tests, 91% core coverage
└── real_time_control_systems/
    ├── 01_rtos_drone_flight_controller/   flight_controller.py   (cascaded PID + complementary filter)
    ├── 02_fpga_motor_control/             motor_control.py       (fixed-point PID @ 20 kHz PWM)
    ├── 03_can_bus_diagnostics/            can_diagnostics.py     (OBD-II/CAN decode + DTC rules)
    ├── 04_robotic_arm_ik/                 arm_ik.py              (analytic 3-DOF inverse kinematics)
    ├── 05_smart_grid_load_balancing/      grid_balancer.py       (battery/gen/demand-response EMS)
    ├── 06_auv_uav_navigation_kalman/      kalman_nav.py          (2-D Kalman GPS+IMU fusion)
    ├── 07_industrial_hmi_dashboard/       plant_simulator.py     (SCADA-style tanks + alarms)
    ├── 08_mpc_predictive_control/         mpc_control.py         (receding-horizon MPC)
    └── 09_bms_battery_management/         bms_simulator.py       (Li-ion pack BMS + balancing)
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
mypy, compile-all, the test suite with coverage, a boot-test executing all
9 dashboards, and a smoke run of all 9 core CLIs.

## Benchmark results (before → after the production upgrade)

Full method, caveats and per-workload table in [BENCHMARKS.md](BENCHMARKS.md).

| Metric | Before | After | Improvement |
|---|---|---|---|
| Automated tests | **0** | **44 passing** | new (was untested) |
| Core coverage (562 stmts) | 0% (untested) | **92%** | **+92 pp** |
| Ruff findings | 64 | **0** | **−100%** |
| CI | none | lint + compile + tests + 9 CLI smoke runs (py3.11/3.12) | new |
| Runtime per workload | baseline in BENCHMARKS.md | all deltas within ±20% noise | **no claim** (see below) |

## What improved (X improved Y by doing Z)

| X (before) | Improved Y (after) | By doing Z |
|---|---|---|
| 0 automated tests; control math verified only by eye | **39 tests, 92% core coverage** | Adding `tests/test_cores.py` (PID saturation, fixed-point clamping, CAN encode/decode round-trips, IK↔FK round-trip to 1e-9, grid SOC bounds, Kalman-beats-dead-reckoning, plant alarm injection, seeded determinism) |
| Ruff 64 findings | **0 findings, format-clean** | Autofixing `dict()`→literals in the 7 dashboards, removing dead code (`raw_rpm`, unused `struct`), `zip(..., strict=True)`, lambda-assignments→`def`s, then `ruff format` |
| `predict()` allocated a fresh matrix + mutable default on every step | Constant matrix precomputed once; default-arg bug gone | Building the Kalman `B` matrix in `__init__` and using `accel=None` (B008) — mean 27.71→25.39 ms (−8.4%, inside the ±20% noise band, so no speedup is claimed) |
| No CI; breakage only found by hand | Every push/PR gated | Adding GitHub Actions: ruff + compileall + pytest/coverage + smoke-running all 9 simulator CLIs on Python 3.11/3.12 |
| README claimed "21 projects" incl. ML & Big-Data portfolios absent from this repo | README/`run_all.sh` describe exactly the 7 real-time projects present | Rewriting the README from the actual tree (and noting it in AUDIT.md) |
| No `.gitignore`/root requirements; venv + caches at risk of being committed | Clean, reproducible installs | Adding `.gitignore`, root `requirements.txt` + `requirements-dev.txt`, and `pyproject.toml` |
| Runtime speed | **No claim** — all 9 workloads within ±20% noise before/after | Algorithms intentionally unchanged (seeded outputs asserted identical by tests); see BENCHMARKS.md |


## Growth in v1.2.0 (what was added and what it improved)

| Growth area | What now exists | By doing what |
|---|---|---|
| Portfolio 7 → **9 projects (+28.6%)** | `08_mpc_predictive_control` (receding-horizon MPC, constraint-aware) and `09_bms_battery_management` (Li-ion pack, balancing, safety alarms) | Implementing both in the established per-project pattern (core CLI + Streamlit dashboard + README + requirements), with tests: MPC mean segment error < 0.03 m, `|u|` never exceeds limit; BMS balancing 0.39 pp spread vs ~0.9 pp unbalanced, faulted cell 54.4 °C/alarm vs healthy 35.5 °C |
| Every core had to be run from its own folder with fixed defaults | **Unified runner** `tools/run_simulation.py` — `--list`, `--seed`, `--kw '<JSON>'`, CSV/JSON export for all 9 projects | Loading cores by path with signature-aware kwarg injection; tuple results normalised into a JSON envelope (`extra` holds DTCs/alarms/waypoints) |
| Dashboards were view-only; results could not leave the page | **CSV download button in all 9 dashboards** | One `st.download_button(df.to_csv(...))` per app (new apps also use `@st.cache_data` keyed on widget params, so slider tweaks no longer recompute needlessly) |
| No container story | `Dockerfile` (python:3.12-slim, non-root) + `docker-compose.yml` with 9 services on ports 8501–8509 | Single image, per-service command override; verified: image builds and `/healthz` returns 200 |
| No task shortcuts | `Makefile` (`make test/lint/bench/smoke/list/dashboards`) | Wrapping the exact CI commands locally |

Tests grew **27 → 49 (+81%)** and core coverage held at **91%** while the
core grew 474 → 598 statements (+26%, incl. the CAN hardware transport). Runtime of the 7 original workloads
is unchanged within noise (see BENCHMARKS.md growth section); the two new
workloads measure 57.14 ms (MPC, 10 s sim) and 5.49 ms (BMS, 900 s sim) mean.

Run everything containerised:

```bash
docker compose up --build     # 9 dashboards on http://localhost:8501 … 8509
# Free hosting (repo is public): Streamlit Community Cloud deploy of streamlit_app.py,
# or Render single free service via render.yaml — see HOSTING.md (Vercel cannot run Streamlit)
make smoke                    # or: run all 9 core CLIs locally
python tools/run_simulation.py --project mpc_control --output mpc.csv
```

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
  P8[08 MPC predictive<br/>control] --> D8[Streamlit dashboard]
  P9[09 BMS battery<br/>management] --> D9[Streamlit dashboard]
  T[tests/ 49 tests] --> P1 & P2 & P3 & P4 & P5 & P6 & P7 & P8 & P9
```

## Known limitations (honest scope)

- The CAN project uses a simplified signal map (not a full DBC file), but
  Engine RPM is now a true 16-bit OBD-II PID 0x0C signal; a hardware
  transport seam (`hardware_interface.py`: mock DictTransport + optional
  python-can backend) is included for HIL work. See AUDIT.md / OPERATIONS.md.
- Simulations are deterministic teaching models (seeded RNG), not
  hardware-in-the-loop validated controllers.

## Docs

- [AUDIT.md](AUDIT.md) — detection evidence, findings P1/P2, fixes, assumptions
- [BENCHMARKS.md](BENCHMARKS.md) — before/after quality gates + runtime table and method
- [OPERATIONS.md](OPERATIONS.md) — deploy/rollback/branch-protection runbook
- [HOSTING.md](HOSTING.md) — one-link free hosting: Streamlit Cloud / Render (Vercel verdict inside)
- [CHANGELOG.md](CHANGELOG.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md)

Requirements: Python 3.10+. License: Apache-2.0 (see [LICENSE](LICENSE)).
