# Changelog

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
