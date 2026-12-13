# Benchmarks — before vs after the production upgrade

Method: identical harness before and after. `benchmarks/bench.py --repeat 20`
(mean + median of 20 runs after 1 warmup, reduced durations, no network, no
Streamlit) on this shared codespace, Python 3.14. Micro-benchmarks here have
roughly ±20% run-to-run noise, so only deltas well outside that band — and the
quality gates below — are meaningful. No simulation algorithm was rewritten;
the only hot-path change is precomputing the Kalman filter's constant
control-input matrix `B` in `__init__` instead of allocating it inside every
`predict()` step.

Re-run: `python benchmarks/bench.py --repeat 20`

## Quality gates

| Metric | Before | After | Change |
|---|---|---|---|
| Automated tests | **0** (no `tests/` dir) | **27 passing** | ∞ (new) |
| Core coverage (7 simulators, 474 stmts) | 0% (untested) | **92%** (438/474) | **+92 pp** |
| Ruff findings (`ruff check .`) | 64 | **0** | **−100%** |
| Formatting | unformatted (mixed) | `ruff format` clean (25 files) | enforced |
| CI | none | GitHub Actions: lint + compile + tests + 7 CLI smoke runs, py3.11/3.12 | new |
| Every core CLI runs standalone | yes (verified) | yes (verified, exit 0 ×7) | preserved |
| Streamlit dashboard boot | unverified | verified headless (`/healthz` 200, index 200, project 01) | new evidence |

Per-module coverage after: flight_controller 97%, motor_control 96%,
kalman_nav 96%, arm_ik 92%, plant_simulator 89%, can_diagnostics 88%,
grid_balancer 86%.

## Runtime micro-benchmarks (mean ms/op, 20 reps, reduced durations)

| Workload | Before | After | Δ mean | Δ median | Note |
|---|---|---|---|---|---|
| flight_controller (5 s sim) | 117.68 | 115.19 | −2.1% | −0.4% | noise |
| motor_control (1 s @ 20 kHz) | 396.15 | 375.94 | −5.1% | −7.9% | noise |
| can_diagnostics (30 s cycle) | 14.60 | 15.88 | +8.8% | +5.1% | noise (abs +1.3 ms) |
| arm_ik (60-pt trajectory) | 1.41 | 1.54 | +9.2% | +2.1% | noise (abs +0.13 ms) |
| grid_balancer (24 h @ 5 min) | 2.51 | 2.76 | +9.9% | +1.3% | noise (abs +0.25 ms) |
| kalman_nav (full waypoint sim) | 27.71 | 25.39 | −8.4% | −0.5% | `B` precomputed in `__init__`; within noise, no regression |
| plant_simulator (30 min) | 38.06 | 42.07 | +10.6% | +2.8% | noise |

Honest summary: **no runtime improvement is claimed.** Every delta is inside
the ±20% shared-machine noise band and the simulation math is unchanged
(seeded outputs are asserted identical by the deterministic tests). The
measured wins of this upgrade are correctness assurance (0 → 27 tests,
0% → 92% core coverage), lint (64 → 0), CI that runs on every push, and
documentation that matches reality (7 projects, not "21").

## Growth release v1.2.0 (7 → 9 projects)

Quality gates: tests **27 → 39 (+44%)**, core statements 474 → 562 (+18.6%),
coverage held at **92%** (MPC 92%, BMS 89%), ruff still **0**, all 9 core CLIs
smoke-pass, projects 01 and 08 dashboards boot-verified headless, Docker image
builds and serves `/healthz` 200. New workloads (20 reps, mean ms):
`mpc_control` **57.14** (10 s sim, horizon 20 × 200 candidates), `bms` **5.49**
(900 s pack sim). The 7 original workloads re-measured within the ±20% noise
band of their v1.1.0 baselines (largest: kalman_nav 27.71 → 23.68 ms mean,
−14.5%, still inside noise) — no runtime change claimed for existing code.

## Completion release v1.3.0
- Dashboard boot (new gate): **9/9 apps execute cleanly** under AppTest (was: 2 boot-verified, 7 compile-only).
- Type gate (new): mypy `check_untyped_defs` clean over 16 files (was: no type checking).
- Tests **39 → 44**; ruff still 0; coverage **91%** over 598 core statements (incl. hardware_interface.py); all 9 core CLIs exit 0.
- Deployment: `docker compose up --build` — **9/9 services `/healthz` 200** (was: single container verified).
- CAN/GPS correctness fixes are behaviour changes locked by new tests (16-bit RPM round-trip to 6,500 rpm; GPS velocity = beta·residual/dt), not perf changes; no runtime delta claimed.
- Branch protection: attempted via API, 403 plan-gated (documented in OPERATIONS.md).

## v1.4.0 — public repo + unified app
- Boot gate extended: **19/19** scripts execute cleanly (unified root + 9 multipage wrappers + 9 standalone apps), up from 9/9.
- Tests **44 → 49** (unified-app structure, session-key uniqueness, Render/Streamlit-Cloud config guards). Coverage unchanged in substance (no new core statements; wrappers are Streamlit entry points).
- Hosting footprint: 9 free services → **1 free service** (unified app); Docker image verified on injected `$PORT` (200) and default port (200).
- Branch protection: enabled post-publication via API (required `test (3.11)`/`test (3.12)`).
