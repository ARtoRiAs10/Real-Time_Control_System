import plotly.graph_objects as go
import streamlit as st
from flight_controller import simulate_flight
from plotly.subplots import make_subplots

st.set_page_config(page_title="RTOS Drone Flight Controller", layout="wide")
st.title("🚁 RTOS-Style Drone Flight Controller — Sensor Fusion + Cascaded PID")

st.markdown("""
Simulates the task structure of a real flight-controller RTOS (e.g. FreeRTOS on Pixhawk/ArduPilot-class hardware):
- **IMU task** @ 500 Hz — noisy gyro + accelerometer samples
- **Sensor fusion** — complementary filter (attitude) + alpha-beta filter (GPS-corrected position)
- **PID task** @ 250 Hz — cascaded rate → attitude PID loops, plus altitude hold
- **GPS task** @ 5 Hz — slow position correction
""")

with st.sidebar:
    st.header("Flight Targets")
    target_roll = st.slider("Target Roll (deg)", -20.0, 20.0, 5.0, 0.5)
    target_pitch = st.slider("Target Pitch (deg)", -20.0, 20.0, -3.0, 0.5)
    target_alt = st.slider("Target Altitude (m)", 0.0, 50.0, 10.0, 1.0)
    duration = st.slider("Duration (s)", 5, 40, 20)
    wind = st.checkbox("Enable wind gusts", value=True)
    seed = st.number_input("Random seed", value=42, step=1)
    run = st.button("▶ Run Simulation", type="primary", use_container_width=True)

if "flight_df" not in st.session_state or run:
    st.session_state.flight_df = simulate_flight(
        duration_s=duration,
        target_roll_deg=target_roll,
        target_pitch_deg=target_pitch,
        target_alt_m=target_alt,
        wind_gust=wind,
        seed=int(seed),
    )

df = st.session_state.flight_df

c1, c2, c3 = st.columns(3)
c1.metric("Final Roll", f"{df['fused_roll'].iloc[-1]:.2f}°", f"{df['fused_roll'].iloc[-1] - target_roll:+.2f}° err")
c2.metric("Final Pitch", f"{df['fused_pitch'].iloc[-1]:.2f}°", f"{df['fused_pitch'].iloc[-1] - target_pitch:+.2f}° err")
c3.metric("Final Altitude", f"{df['altitude'].iloc[-1]:.2f} m", f"{df['altitude'].iloc[-1] - target_alt:+.2f} m err")

fig = make_subplots(
    rows=2,
    cols=2,
    subplot_titles=(
        "Roll: True vs Fused vs Target",
        "Pitch: True vs Fused vs Target",
        "Altitude Hold",
        "2D Ground Track (GPS-fused position)",
    ),
)

fig.add_trace(go.Scatter(x=df.t, y=df.true_roll, name="True Roll", line={"color": "gray", "dash": "dot"}), row=1, col=1)
fig.add_trace(go.Scatter(x=df.t, y=df.fused_roll, name="Fused Roll", line={"color": "royalblue"}), row=1, col=1)
fig.add_trace(
    go.Scatter(x=df.t, y=df.target_roll, name="Target Roll", line={"color": "crimson", "dash": "dash"}), row=1, col=1
)

fig.add_trace(
    go.Scatter(x=df.t, y=df.true_pitch, name="True Pitch", line={"color": "gray", "dash": "dot"}, showlegend=False),
    row=1,
    col=2,
)
fig.add_trace(go.Scatter(x=df.t, y=df.fused_pitch, name="Fused Pitch", line={"color": "seagreen"}), row=1, col=2)
fig.add_trace(
    go.Scatter(
        x=df.t, y=df.target_pitch, name="Target Pitch", line={"color": "crimson", "dash": "dash"}, showlegend=False
    ),
    row=1,
    col=2,
)

fig.add_trace(go.Scatter(x=df.t, y=df.altitude, name="Altitude", line={"color": "darkorange"}), row=2, col=1)
fig.add_trace(
    go.Scatter(x=df.t, y=df.target_alt, name="Target Alt", line={"color": "crimson", "dash": "dash"}, showlegend=False),
    row=2,
    col=1,
)

fig.add_trace(go.Scatter(x=df.pos_x, y=df.pos_y, name="Ground Track", line={"color": "purple"}), row=2, col=2)

fig.update_layout(height=700, showlegend=True, margin={"t": 60, "b": 20})
st.plotly_chart(fig, use_container_width=True)

with st.expander("Raw simulation log"):
    st.dataframe(df, use_container_width=True)

st.download_button(
    "⬇ Download simulation log (CSV)", df.to_csv(index=False), file_name="flight_controller.csv", mime="text/csv"
)
