# Advanced Projects Portfolio — 21 Full Implementations

Three categories, 7 projects each — every project is a **self-contained, runnable Python
package** with working core logic, a **Streamlit dashboard** that visualizes it live, tested
end-to-end in a real environment (not pseudocode).

```
advanced_projects_portfolio/
├── README.md                                  <- you are here
├── real_time_control_systems/
│   ├── 01_rtos_drone_flight_controller/
│   ├── 02_fpga_motor_control/
│   ├── 03_can_bus_diagnostics/
│   ├── 04_robotic_arm_ik/
│   ├── 05_smart_grid_load_balancing/
│   ├── 06_auv_uav_navigation_kalman/
│   └── 07_industrial_hmi_dashboard/

```

Every single project folder is **identical in structure**:

```
<project_folder>/
├── requirements.txt      <- exact pip dependencies
├── <core_logic>.py        <- the algorithm/simulation/pipeline, runnable standalone
├── streamlit_app.py       <- interactive dashboard visualizing it live
└── README.md               <- project-specific setup, run commands, and scope notes
```

## Quick Start (any single project)

```bash
cd <category>/<project_folder>
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python3 <core_logic>.py           # run the core pipeline/simulation from the CLI
streamlit run streamlit_app.py    # launch the interactive dashboard
```

The dashboard opens automatically at `http://localhost:8501`.

## Run everything at once (optional helper)

A `run_all.sh` script is included at the repo root. It creates one shared virtual
environment, installs every project's dependencies, and prints the exact `streamlit run`
command for each project (run one at a time — each uses port 8501 by default; pass
`--server.port XXXX` to run several simultaneously):

```bash
bash run_all.sh
```


## Category summaries

**Real-Time & Control Systems** — PID control, sensor fusion (complementary filter,
Kalman filter), inverse kinematics, deterministic/fixed-point control loops, CAN bus
protocol decoding, and SCADA-style HMI alarm/monitoring logic.

**Machine Learning & Predictive Modeling** — multi-horizon quantile forecasting, Bayesian
(bootstrap-ensemble) uncertainty quantification, genetic-algorithm feature engineering,
concept-drift-adaptive fraud detection, multi-label stacked ensembles, causal uplift
modeling (T-learner + Qini curves), and Optuna+SHAP AutoML.

**Big Data & MLOps** — MLflow-tracked CI/CD promotion pipelines, streaming
recommendation systems, Dask distributed processing, a point-in-time-correct feature
store, PSI/KS drift monitoring, sequential A/B testing + Thompson Sampling bandits, and a
DuckDB-powered Bronze/Silver/Gold lakehouse with lineage tracking.

## Requirements

Python 3.10+ recommended. Each project's `requirements.txt` is self-contained — install
per-project (recommended) rather than globally, since some projects pull in heavier
libraries (mlflow, dask, optuna, shap, duckdb) only where needed.
