import numpy as np
import plotly.graph_objects as go
import streamlit as st
from kalman_nav import simulate_navigation

st.set_page_config(page_title="UAV/AUV Kalman Navigation", layout="wide")
st.title("🛰️ Autonomous UAV/AUV Navigation — Kalman Filter Sensor Fusion")

st.markdown("""
A vehicle follows a waypoint path while a **linear Kalman Filter** (constant-velocity model)
fuses high-rate, drifting IMU dead-reckoning with low-rate, noisy GPS/USBL fixes. Compare
against pure dead-reckoning (IMU only, no correction) to see why sensor fusion matters.
""")

with st.sidebar:
    st.header("Vehicle / Sensor Settings")
    speed = st.slider("Vehicle speed (m/s)", 0.5, 10.0, 3.0, 0.5)
    gps_hz = st.slider("GPS/USBL fix rate (Hz)", 0.2, 5.0, 1.0, 0.2)
    gps_noise = st.slider("GPS noise std-dev (m)", 0.5, 10.0, 3.0, 0.5)
    imu_noise = st.slider("IMU accel noise std-dev (m/s²)", 0.05, 1.5, 0.4, 0.05)
    seed = st.number_input("Random seed", value=5, step=1)
    run = st.button("▶ Run Simulation", type="primary", use_container_width=True)

if "kalman_df" not in st.session_state or run:
    st.session_state.kalman_df, st.session_state.wps = simulate_navigation(
        speed=speed, gps_hz=gps_hz, gps_noise_std=gps_noise, imu_accel_noise_std=imu_noise, seed=int(seed)
    )

df, wps = st.session_state.kalman_df, st.session_state.wps
wps = np.array(wps)

c1, c2, c3 = st.columns(3)
c1.metric("Mean Kalman-Fused Error", f"{df.kf_error.mean():.2f} m")
c2.metric("Mean Dead-Reckoning Error", f"{df.dr_error.mean():.2f} m")
c3.metric("Improvement", f"{(1 - df.kf_error.mean() / df.dr_error.mean()) * 100:.1f}% lower error")

fig = go.Figure()
fig.add_trace(
    go.Scatter(
        x=wps[:, 0],
        y=wps[:, 1],
        mode="markers+lines",
        name="Waypoints",
        marker={"size": 10, "color": "black", "symbol": "diamond"},
        line={"color": "lightgray", "dash": "dot"},
    )
)
fig.add_trace(go.Scatter(x=df.true_x, y=df.true_y, mode="lines", name="True path", line={"color": "black", "width": 2}))
fig.add_trace(
    go.Scatter(
        x=df.dead_reckon_x,
        y=df.dead_reckon_y,
        mode="lines",
        name="Dead reckoning (IMU only)",
        line={"color": "firebrick", "dash": "dash"},
    )
)
fig.add_trace(
    go.Scatter(
        x=df.kf_x, y=df.kf_y, mode="lines", name="Kalman-fused estimate", line={"color": "royalblue", "width": 2}
    )
)
gps_pts = df[df.gps_available]
fig.add_trace(
    go.Scatter(
        x=gps_pts.gps_x,
        y=gps_pts.gps_y,
        mode="markers",
        name="GPS fixes",
        marker={"size": 5, "color": "seagreen", "opacity": 0.6},
    )
)
fig.update_layout(height=600, xaxis={"scaleanchor": "y"}, title="Trajectory: True vs Dead-Reckoning vs Kalman Fusion")
st.plotly_chart(fig, use_container_width=True)

fig2 = go.Figure()
fig2.add_trace(go.Scatter(x=df.step, y=df.dr_error, name="Dead-reckoning error (m)", line={"color": "firebrick"}))
fig2.add_trace(go.Scatter(x=df.step, y=df.kf_error, name="Kalman-fused error (m)", line={"color": "royalblue"}))
fig2.update_layout(height=350, title="Position Error Over Time", xaxis_title="Step", yaxis_title="Error (m)")
st.plotly_chart(fig2, use_container_width=True)

with st.expander("Raw navigation log"):
    st.dataframe(df, use_container_width=True)

st.download_button(
    "⬇ Download simulation log (CSV)", df.to_csv(index=False), file_name="kalman_navigation.csv", mime="text/csv"
)
