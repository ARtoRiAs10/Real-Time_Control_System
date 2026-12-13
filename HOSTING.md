# Hosting — Vercel vs Render (free tier)

## Verdict

| Platform | Streamlit dashboards? | Why |
|---|---|---|
| **Vercel** | ❌ No | Vercel hosts serverless functions / static + frontend apps. A Streamlit app is a long-running Python WebSocket server — that model doesn't run there. (A static landing page linking out could live on Vercel, but the dashboards themselves cannot.) |
| **Render (free)** | ✅ Yes | Native Docker web services. This repo ships a ready Blueprint (`render.yaml`): 9 free web services, one per dashboard. |
| Hugging Face Spaces (free) | ✅ Yes | Native Streamlit runtime; needs the code pushed to a Space repo per app (or one multipage Space). Sleeps after inactivity. |
| Streamlit Community Cloud (free) | ✅ Yes | Native Streamlit hosting, best free UX — but free apps are from **public** repos; this repo is private, so treat as an option only if you make it public. |

## Render free tier — deploy in ~5 minutes

1. Push this repo (done — `main` is current).
2. In Render: **New → Blueprint**, connect `ARtoRiAs10/Real-Time_Control_System`
   (grant the Render GitHub App access to this private repo when prompted).
3. Render reads `render.yaml` and proposes 9 services (`rtcs-*`, plan: **free**,
   runtime: Docker). **Apply.**
4. Each service builds the same image (`Dockerfile`) and starts its dashboard with
   `streamlit run <app> --server.port=$PORT` (Render injects `$PORT`; the
   Dockerfile also defaults to 8501 locally). Health check: `/healthz`.
5. Open e.g. `https://rtcs-mpc.onrender.com` — first load cold-starts (below).

Local equivalent (unchanged): `docker compose up --build` → ports 8501–8509.
See OPERATIONS.md for rollback.

### Free-tier realities (read before relying on it)

- **Spin-down:** free web services sleep after ~15 min without traffic and take
  ~30–60 s to wake (image pull + Streamlit boot). Fine for demos/portfolio clicks.
- **Instance hours:** free services have a monthly instance-hour allowance.
  **Delete blueprint services you don't need** (Render dashboard → service → ⋯ →
  Delete) — e.g. keep only `rtcs-mpc` + `rtcs-flight-controller` and add the rest later.
- **Resources:** free = 512 MB RAM / shared CPU per service. All 9 dashboards were
  boot-tested within this class locally (MPC is the heaviest: 200 candidates ×
  horizon-20 rollouts, still ~57 ms/sim). Avoid raising MPC candidates to the max
  slider on free if you also open the other dashboards.
- **No persistent disk / no secrets needed:** the apps are stateless simulations;
  nothing to configure. Private-repo access is handled by the GitHub App grant in step 2.
- **Custom domains** are available on Render; TLS is automatic on `*.onrender.com`.

## Alternative: one service instead of nine

If free instance-hours bite, the cheapest shape is **one** Render/HF service
running a single dashboard (pick via `dockerCommand`) — or, as a future refactor,
merge the 9 apps into one Streamlit multipage app (`pages/`) served by one
process. The cores are already import-safe for that (unique module names per
project folder); the per-project `streamlit_app.py` files would become pages.
Not done yet — say the word and it can be built (est. one session, tests included).
