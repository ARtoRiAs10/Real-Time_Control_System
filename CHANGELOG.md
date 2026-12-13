# Changelog

## [1.4.0] - Public repo + unified one-link app
- Repository made **public** (history secret-scan clean beforehand); branch protection enabled via API (required checks: test (3.11), test (3.12), strict).
- Unified multipage Streamlit app: root `streamlit_app.py` + `pages/` wrappers executing each project dashboard unchanged — one URL for all 9 dashboards, one free hosting service.
- Fixed multipage session collisions: per-app unique session_state keys (flight_df, motor_df, grid_df, kalman_df, plant_df).
- `render.yaml` is now a single free Docker service (`rtcs-dashboards`); Dockerfile default CMD + COPY include the unified app; compose gains `unified` service on :8510.
- `.streamlit/config.toml` added (Streamlit Community Cloud-ready; repo public makes it eligible).
- `HOSTING.md` rewritten: Streamlit Cloud (recommended free) / Render single-service steps.
- Boot suite now covers 19 scripts (root + 9 wrappers + 9 standalone); tests 44 → 49.


## [1.3.1] - Hosting-ready (Render free tier)
- `render.yaml`: Render Blueprint with 9 free Docker web services (one per dashboard, `/healthz` checks, `$PORT`-aware command).
- Dockerfile CMD now shell-form honoring `$PORT` (Render/Railway/Fly) with 8501 default — verified both modes serving 200.
- `HOSTING.md`: Vercel-vs-Render verdict and free-tier realities (spin-down, instance hours, 512 MB).


## [1.3.0] - Completion release
- CI now boot-tests all 9 dashboards by executing them (streamlit AppTest, `scripts/boot_test_dashboards.py`) — 9/9 clean.
- Type gate: mypy (check_untyped_defs) over cores+tools+benchmarks+scripts+tests — clean (16 files). Streamlit apps excluded (duplicate module names).
- CAN: Engine RPM is now a true 16-bit little-endian OBD-II PID 0x0C signal (no byte wrap); the RPM-instability diagnostic now fires on the real rpm scale.
- Flight controller: GPS alpha-beta velocity correction now scaled by the GPS period (`correct(pos, dt=dt_gps)`), fixing the constant-divisor quirk.
- CAN hardware transport: `hardware_interface.py` with DictTransport (mock/HIL loopback) and optional python-can backend.
- Deployment verified end-to-end: `docker compose up` — all 9 services `/healthz` 200. Rollback/deployment runbook in `OPERATIONS.md`.
- Branch protection attempted via API: blocked by GitHub plan (private repo needs Pro) — payload documented in OPERATIONS.md.
- Tests 39 → 44.


## [1.2.0] - Growth release
- New projects: `08_mpc_predictive_control` (receding-horizon MPC) and `09_bms_battery_management` (Li-ion pack BMS with balancing + fault injection). Portfolio 7 → 9 projects.
- New unified CLI runner `tools/run_simulation.py` (seed/kwargs injection, CSV/JSON export, tuple-result normalisation).
- CSV download button added to all 9 Streamlit dashboards; new dashboards cache simulations with `st.cache_data`.
- Docker: multi-service `Dockerfile` + `docker-compose.yml` (ports 8501-8509), verified building and serving.
- `Makefile` with test/lint/bench/smoke/list/dashboards targets.
- Tests 27 → 39; coverage held at 92% over 562 core statements.


## [1.1.0] - Production upgrade
- Added automated test suite (27 tests, 92% coverage of the 7 core simulators).
- Added CI (`.github/workflows/ci.yml`): ruff, compile-all, pytest+coverage, CLI smoke runs (py3.11/3.12).
- Added `pyproject.toml`, root `requirements.txt`/`requirements-dev.txt`, `.gitignore`, `.pre-commit-config.yaml`.
- Fixed all 64 ruff findings; applied `ruff format`.
- Kalman filter: precompute constant `B` matrix in `__init__`; `predict(accel=None)` replaces mutable default.
- Removed dead code (unused `raw_rpm` computation, unused `struct` import); `zip(..., strict=True)` in arm IK.
- README corrected to the actual 7 projects (previously claimed 21 incl. unavailable ML/Big-Data portfolios); `run_all.sh` text corrected.
- Added `AUDIT.md`, `BENCHMARKS.md`, `CONTRIBUTING.md`, `SECURITY.md`, `benchmarks/bench.py`.

## [1.0.0]
- Initial release: 7 real-time control simulations with Streamlit dashboards.
