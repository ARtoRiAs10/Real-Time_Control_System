# Audit — Real-Time_Control_System

Skill applied: `production-grade-repo` (SKILL.md Phase 0–2, local copy — not committed).

## Assumptions (user unreachable for clarification rounds)
- Goal: portfolio/demo-grade simulation code, made production-grade as a codebase (tests, CI, lint, docs) — not a deployed service, so no Docker/auth/payments added.
- "Correct it" = fix defects found + make docs truthful. No new features, no paid deps.

## Detected type(s) with evidence
- **Embedded / systems simulation (primary)** — folder names + docstrings: RTOS drone
  flight controller (500 Hz IMU / 250 Hz PID tasks), FPGA fixed-point motor control
  (20 kHz PWM), CAN-bus OBD-II diagnostics, 3-DOF robotic-arm IK, smart-grid EMS,
  UAV/AUV Kalman navigation, industrial HMI/SCADA plant simulator.
- **Web dashboards (secondary)** — `streamlit_app.py` + plotly in all 7 projects.
- **Data-science style simulations** — numpy/pandas Monte-Carlo loops with fixed seeds.
Evidence: 14 Python files, 1,256→1,474 statements in cores, no packaging, no tests, no CI.

## Baseline (before changes)
- All 7 core CLIs run standalone, exit 0 (0.4–1.7 s each). All 14 files parse.
- Ruff: **64 findings** (52× C408 `dict()` in dashboards, 9× imports, unused import/var,
  B008 mutable `np.zeros(2)` default, RUF046).
- No tests, no CI, no `.gitignore`, no root `requirements.txt`, no lockfile.
- README claimed "21 projects" incl. ML/Big-Data categories that do not exist in this repo (only 7 real-time projects). `run_all.sh` repeated the "21" claim.
- No secrets found (grep for key/token/password/secret: clean). License: Apache-2.0.

## Findings and fixes
| Sev | Finding | Fix |
|---|---|---|
| P1 | Zero automated tests for correctness-critical control math | Added `tests/` — 27 tests (PID limits, fixed-point saturation, CAN round-trip, IK↔FK round-trip, grid SOC bounds, Kalman-vs-dead-reckoning, plant alarms, seeded determinism) |
| P1 | README/`run_all.sh` claim 21 projects + ML/Big Data portfolios not in repo | README rewritten to the actual 7 projects; run_all.sh text corrected |
| P1 | `KalmanFilter2D.predict(accel=np.zeros(2))` mutable partern + per-step matrix allocation (B008) | `accel=None` default; `B` precomputed once in `__init__` |
| P1 | No CI / lint gate | GitHub Actions (py3.11/3.12): ruff, compileall, pytest+cov, 7 CLI smoke runs; `.pre-commit-config.yaml` |
| P2 | 64 ruff findings (dict() calls, unused vars/imports) | Autofix + manual fixes; dead `raw_rpm` line and unused `struct` import removed; `zip(..., strict=True)`; lambda assignments → `def`s |
| P2 | No `.gitignore` (venv/cache/coverage tracked-risk) | Added `.gitignore`, root `requirements.txt`/`requirements-dev.txt`, `pyproject.toml` (ruff+pytest config) |
| P2 | Unformatted code | `ruff format` applied (25 files), verified by compile + tests + dashboard boot |

## Known limitations (documented, not silently "fixed")
- CAN demo packs RPM into one byte (`rpm/0.25 % 256`), so decoded RPM wraps — it is a
  byte-packing teaching demo, not a bit-accurate DBC decoder. The RPM-instability
  diagnostic rule therefore operates on the wrapped byte scale.
- `GPSPositionFilter.correct` divides the velocity correction by a constant; kept as-is
  (algorithm behaviour preserved and locked in by tests) — flagged here for the author.
- Streamlit apps are compile-checked and project 01 was boot-tested headless; the other
  six dashboards follow the identical pattern but were not individually boot-tested.

## Gates after
lint ok (0) | types n/a (no type checker configured; strict-typed refactor out of scope) |
tests 27 passed | coverage 92% cores | build/run: 7/7 CLIs exit 0, dashboard /healthz 200

## Addendum — v1.2.0 growth
- Room for growth identified: fixed-size portfolio with no cross-project tooling, view-only dashboards, no container deployment.
- Grew it by: 2 new projects in the identical pattern (MPC, BMS), unified runner CLI with export, CSV export in all dashboards, Makefile, Docker multi-service deployment (build + /healthz verified).
- Gates after growth: lint 0 | tests 39 passed | coverage 92% (562 stmts) | 9/9 CLIs exit 0 | dashboards 01+08 boot 200 | docker build+run 200.

## Addendum — v1.3.0 completion of remaining backlog
- Dashboard boot coverage: AppTest script executes all 9 apps; 9/9 clean locally and in CI.
- Type gate: mypy with check_untyped_defs over 16 files — clean (fixed spec asserts, annotated ALARM_LIMITS, deque/list generics).
- CAN correctness: 16-bit RPM packing (was single-byte wrap); diagnostics WARNING now reachable. GPS alpha-beta velocity term now dt-scaled.
- HIL seam: hardware_interface.py DictTransport (mock) + optional python-can transport; round-trip tested.
- Deployment: docker compose all 9 services health-verified; OPERATIONS.md runbook (deploy/rollback/branch-protection payload).
- Branch protection: API 403 (GitHub Pro required for private repos) for both protection and rulesets — documented, not silently skipped.
- Gates after: lint 0 | mypy clean | tests 44 passed | coverage 91% (598 stmts) | boot 9/9 | docker 9/9 health 200 | 9/9 CLIs OK.

## Addendum — v1.4.0 public + unified hosting
- Repo made public after full-history secret scan (clean). Branch protection then applied via API (required CI checks, strict) — previously plan-blocked.
- Multipage session-collision bug found & fixed pre-emptively: 5 apps shared session_state key "df"; renamed to per-app keys, guarded by tests.
- Unified app (root + pages/ wrappers) boot-verified: boot suite 19/19 (root + wrappers + standalone).
- Dockerfile packaging bug caught by test build: root app/pages/.streamlit weren't COPYed — fixed, image verified serving /healthz 200 on injected $PORT.
- Gates after: lint 0 | mypy clean | tests 49 passed | boot 19/19 | docker unified 200 | CI green.
