# Operations — deployment, rollback, branch protection

## Deploy on Render (free tier) — see HOSTING.md
`render.yaml` is a ready Blueprint: 9 free Docker web services from this repo.
New → Blueprint in Render, apply, done. Free services spin down after ~15 min
idle (cold start ~30–60 s); delete services you don't need to save instance hours.
Vercel cannot run these apps (no long-running Streamlit/WebSocket servers).

## Deploy locally (all 9 dashboards)
```bash
docker compose up -d --build
# flight-controller 8501 | motor-control 8502 | can-diagnostics 8503
# robotic-arm-ik   8504 | smart-grid      8505 | kalman-nav      8506
# hmi-plant        8507 | mpc             8508 | bms             8509
for p in 8501 8502 8503 8504 8505 8506 8507 8508 8509; do curl -s http://localhost:$p/healthz; done  # expect 200 x9
docker compose down
```
Verified 2026-12-13: image builds, all 9 services reach `/healthz` 200.
The dashboards are unauthenticated Streamlit apps by design (local simulation
tools) — put them behind your own reverse proxy/auth before exposing them
beyond localhost. No state is stored in containers; restart is safe.

## Rollback
Code is the state (git is the backup — there is no database).
```bash
git revert <bad-sha>            # or reset to the last green CI commit
git push origin main
docker compose up -d --build    # redeploy
for p in 8501 8502 8503 8504 8505 8506 8507 8508 8509; do curl -sf http://localhost:$p/healthz || exit 1; done
```

## Branch protection (blocked by plan, ready to enable)
Private repos on the free plan cannot use branch protection or rulesets
(API returns 403 "Upgrade to GitHub Pro or make this repository public").
Attempted 2026-12-13 via REST (both endpoints). When on Pro — or if the repo
goes public — apply:
```bash
curl -X PUT https://api.github.com/repos/ARtoRiAs10/Real-Time_Control_System/branches/main/protection \
  -H "Authorization: token $TOKEN" -d '{"required_status_checks":{"strict":true,
  "contexts":["test (3.11)","test (3.12)"]},"enforce_admins":false,
  "required_pull_request_reviews":null,"restrictions":null}'
```
Until then CI is advisory: check the green run before merging.

## Hardware path (CAN)
`03_can_bus_diagnostics/hardware_interface.py` provides the transport seam:
`DictTransport` (in-memory mock/HIL for CI) and `PythonCanTransport`
(optional python-can; virtual bus or real channel e.g. PEAK/socketcan).
Signal helpers reuse the same encode/decode as the simulator.
