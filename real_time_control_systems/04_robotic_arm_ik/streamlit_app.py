import numpy as np
import plotly.graph_objects as go
import streamlit as st
from arm_ik import PlanarArm3DOF, plan_trajectory

st.set_page_config(page_title="Robotic Arm IK Controller", layout="wide")
st.title("🦾 Robotic Arm Controller — Inverse Kinematics + Trajectory Planning")

st.markdown("""
3-DOF planar robotic arm with **analytic inverse kinematics** (law-of-cosines two-link solve
+ wrist joint) and a **trapezoidal (accel/cruise/decel) joint trajectory planner** — the same
approach used on embedded arm controllers driving servo/stepper joints.
""")

with st.sidebar:
    st.header("Arm Geometry")
    l1 = st.slider("Link 1 length", 0.3, 2.0, 1.0, 0.1)
    l2 = st.slider("Link 2 length", 0.3, 2.0, 0.8, 0.1)
    l3 = st.slider("Wrist/gripper length", 0.1, 1.0, 0.3, 0.05)

    st.header("Target Pose")
    start_x = st.slider("Start X", -2.0, 2.0, 1.5, 0.1)
    start_y = st.slider("Start Y", -2.0, 2.0, 0.3, 0.1)
    end_x = st.slider("End X", -2.0, 2.0, 0.5, 0.1)
    end_y = st.slider("End Y", -2.0, 2.0, 1.2, 0.1)
    wrist_angle = st.slider("Wrist angle (deg)", -180, 180, 0)

    run = st.button("▶ Plan Trajectory", type="primary", use_container_width=True)

arm = PlanarArm3DOF(l1=l1, l2=l2, l3=l3)

if "traj" not in st.session_state or run:
    st.session_state.traj = plan_trajectory(
        arm, (start_x, start_y), (end_x, end_y), n_points=60, wrist_angle=np.radians(wrist_angle)
    )

traj = st.session_state.traj
max_reach = l1 + l2 + l3

c1, c2, c3 = st.columns(3)
c1.metric("Max Reach", f"{max_reach:.2f} units")
c2.metric("Target Unreachable?", "Yes ⚠️" if traj["unreachable"].any() else "No ✅")
c3.metric(
    "Final Joint Angles",
    f"θ1={traj.theta1_deg.iloc[-1]:.1f}° θ2={traj.theta2_deg.iloc[-1]:.1f}° θ3={traj.theta3_deg.iloc[-1]:.1f}°",
)

step = st.slider("Animation step", 0, len(traj) - 1, len(traj) - 1)
row = traj.iloc[step]

fig = go.Figure()
# reach envelope
theta_circ = np.linspace(0, 2 * np.pi, 100)
fig.add_trace(
    go.Scatter(
        x=max_reach * np.cos(theta_circ),
        y=max_reach * np.sin(theta_circ),
        mode="lines",
        line={"color": "lightgray", "dash": "dot"},
        name="Max reach",
    )
)
# full path
fig.add_trace(go.Scatter(x=traj.ee_x, y=traj.ee_y, mode="lines", line={"color": "lightblue"}, name="Planned path"))
# arm linkage at current step
fig.add_trace(
    go.Scatter(
        x=[0, row.j1_x, row.j2_x, row.ee_x],
        y=[0, row.j1_y, row.j2_y, row.ee_y],
        mode="lines+markers",
        line={"color": "royalblue", "width": 6},
        marker={"size": 10, "color": ["black", "orange", "orange", "red"]},
        name="Arm",
    )
)
fig.add_trace(
    go.Scatter(
        x=[start_x], y=[start_y], mode="markers", marker={"symbol": "x", "size": 12, "color": "green"}, name="Start"
    )
)
fig.add_trace(
    go.Scatter(
        x=[end_x],
        y=[end_y],
        mode="markers",
        marker={"symbol": "star", "size": 14, "color": "crimson"},
        name="End target",
    )
)

fig.update_layout(
    height=600,
    xaxis={"scaleanchor": "y", "range": [-max_reach - 0.3, max_reach + 0.3]},
    yaxis={"range": [-max_reach - 0.3, max_reach + 0.3]},
    title="Arm Configuration & Trajectory (top-down view)",
)
st.plotly_chart(fig, use_container_width=True)

st.subheader("Joint Angle Profiles")
fig2 = go.Figure()
fig2.add_trace(go.Scatter(x=traj.step, y=traj.theta1_deg, name="θ1 (shoulder)"))
fig2.add_trace(go.Scatter(x=traj.step, y=traj.theta2_deg, name="θ2 (elbow)"))
fig2.add_trace(go.Scatter(x=traj.step, y=traj.theta3_deg, name="θ3 (wrist)"))
fig2.update_layout(height=350, xaxis_title="Trajectory step", yaxis_title="Angle (deg)")
st.plotly_chart(fig2, use_container_width=True)

with st.expander("Trajectory data"):
    st.dataframe(traj, use_container_width=True)

st.download_button(
    "⬇ Download simulation log (CSV)", traj.to_csv(index=False), file_name="arm_trajectory.csv", mime="text/csv"
)
