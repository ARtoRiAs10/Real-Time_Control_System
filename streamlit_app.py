"""Unified entry point: all 9 real-time control dashboards in one Streamlit app.

Run locally:  streamlit run streamlit_app.py
Free hosting: Streamlit Community Cloud (public repo) or the single Render
service in render.yaml — see HOSTING.md. Each sidebar page executes the
corresponding per-project streamlit_app.py unchanged (pages/*.py wrappers).
"""

import streamlit as st

st.set_page_config(page_title="Real-Time Control Systems", layout="wide")
st.title("🕹️ Real-Time Control Systems — 9 Simulations, One App")
st.markdown("""
Nine self-contained real-time / embedded control simulations. Pick a project
in the sidebar — each page is the same dashboard that also runs standalone
from its project folder.

| # | Dashboard | Technique |
|---|---|---|
| 01 | RTOS Drone Flight Controller | Cascaded PID + complementary filter @ 500 Hz/250 Hz/5 Hz tasks |
| 02 | FPGA Motor Control | Fixed-point PID @ 20 kHz PWM + quadrature encoder |
| 03 | CAN Bus Diagnostics | OBD-II 16-bit RPM decode, DTC rule engine, hardware transport |
| 04 | Robotic Arm IK | Analytic 3-DOF inverse kinematics (law of cosines) |
| 05 | Smart Grid Load Balancing | Battery + generator + demand-response dispatch |
| 06 | UAV/AUV Kalman Navigation | GPS + IMU Kalman fusion vs dead reckoning |
| 07 | Industrial HMI Plant | PID tank/pressure/level control with alarms |
| 08 | MPC Predictive Control | Receding-horizon optimisation with constraints |
| 09 | BMS Battery Management | Coulomb counting, passive balancing, fault alarms |

Every dashboard exports its simulation log as CSV. Core simulators are seeded
and deterministic; the test suite (44 tests, 91% coverage) lives in `tests/`.
""")
st.info("👈 Use the sidebar pages to open a dashboard. Locally: `streamlit run streamlit_app.py`.")
