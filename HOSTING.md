# Hosting — one link for all 9 dashboards (free tiers)

The repo now contains a **unified multipage Streamlit app** (`streamlit_app.py`
+ `pages/01…09_*.py` wrappers that execute each project's dashboard unchanged).
One deployment = one URL, sidebar navigation between all 9 dashboards.
Standalone per-project apps still work (`streamlit run <project>/streamlit_app.py`).

## Verdict

| Platform | Works? | Shape |
|---|---|---|
| **Streamlit Community Cloud (free)** | ✅ Recommended | Repo is now **public** → deploy `streamlit_app.py` from `main`. Root `requirements.txt` + `.streamlit/config.toml` are already Community-Cloud-ready. |
| **Render (free)** | ✅ | `render.yaml` = **one** free Docker web service (`rtcs-dashboards`) running the unified app. |
| Hugging Face Spaces (free) | ✅ | Push this repo (or the app files) to a Space with the Streamlit SDK; sleeps after inactivity. |
| **Vercel** | ❌ No | Serverless/frontend platform; cannot run a long-running Streamlit WebSocket server. At most a static landing page linking to the deployed app. |

## Option A — Streamlit Community Cloud (free, ~2 minutes, needs your login)

1. Go to <https://share.streamlit.io> and **Sign in with GitHub** (account `ARtoRiAs10`).
2. **Create app → Deploy a public app from GitHub.**
3. Repository: `ARtoRiAs10/Real-Time_Control_System` · Branch: `main` ·
   Main file path: `streamlit_app.py` · App URL: your choice (e.g. `rtcs-dashboards`).
4. **Deploy.** Streamlit Cloud installs the root `requirements.txt`
   (numpy/pandas/streamlit/plotly) and serves
   `https://<your-app>.streamlit.app` — all 9 dashboards in the sidebar.

(An agent cannot do this step for you: it requires your browser GitHub OAuth
session. Everything the deploy needs is already in the repo.)

## Option B — Render free tier (one service)

1. Render → **New → Blueprint** → connect this (now public) repo.
2. Apply the Blueprint: one free Docker service `rtcs-dashboards` from
   `render.yaml`; it runs `streamlit run streamlit_app.py --server.port=$PORT`
   with health check `/healthz`. URL: `https://rtcs-dashboards.onrender.com`.

Free-tier realities: services spin down after ~15 min idle (cold start
~30–60 s), monthly instance-hour allowance, 512 MB RAM / shared CPU. The
unified app is one process — MPC is the heaviest page (~57 ms per sim at
defaults) and fits comfortably. Stateless: no disk/secrets to configure.

## Option C — Docker anywhere / local

```bash
docker compose up --build   # unified app on :8510 + 9 standalone apps on :8501-8509
# or single container:
docker run -e PORT=8501 -p 8501:8501 rtcs-dashboards  # after docker build -t rtcs-dashboards .
```

All verified locally: image builds, `/healthz` 200 in both `$PORT`-injected and
default-port modes, and all 9 dashboards + root app pass the AppTest boot suite
(`scripts/boot_test_dashboards.py`, also in CI).
