import plotly.graph_objects as go
import streamlit as st
from motor_control import simulate_motor
from plotly.subplots import make_subplots

st.set_page_config(page_title="FPGA Motor Control", layout="wide")
st.title("⚙️ FPGA-Style Precision Motor Control — Fixed-Point PID @ 20kHz")

st.markdown("""
Emulates an FPGA hardware control core: a **deterministic, jitter-free 20kHz PWM control loop**,
**fixed-point (quantized) PID arithmetic** (like a hardware DSP slice), and **quadrature encoder**
feedback discretization — the reasons a designer would pick FPGA fabric over an MCU/RTOS for
motor control (hard real-time determinism, no scheduler jitter).
""")

with st.sidebar:
    st.header("Motor Profile")
    rpm1 = st.slider("Target RPM (0-1s)", 0, 5000, 1500, 100)
    rpm2 = st.slider("Target RPM (1-2s)", 0, 5000, 3000, 100)
    rpm3 = st.slider("Target RPM (2-3s)", 0, 5000, 800, 100)
    load = st.slider("Load torque step at t=1.5s (Nm)", 0.0, 0.15, 0.06, 0.01)
    pwm_hz = st.select_slider("PWM control frequency (Hz)", options=[5000, 10000, 20000, 40000], value=20000)
    frac_bits = st.slider("Fixed-point fractional bits (precision)", 4, 16, 12)
    run = st.button("▶ Run Simulation", type="primary", use_container_width=True)


def target_rpm_profile(t):
    if t < 1.0:
        return rpm1
    elif t < 2.0:
        return rpm2
    else:
        return rpm3


def load_profile(t):
    return 0.02 if t < 1.5 else load


if "motor_df" not in st.session_state or run:
    st.session_state.motor_df = simulate_motor(
        duration_s=3.0,
        pwm_hz=pwm_hz,
        target_rpm_profile=target_rpm_profile,
        load_torque_profile=load_profile,
    )

df = st.session_state.motor_df

c1, c2, c3 = st.columns(3)
c1.metric("Final Speed", f"{df['actual_rpm'].iloc[-1]:.0f} RPM", f"target {rpm3} RPM")
c2.metric("Steady-State Error", f"{abs(df['actual_rpm'].iloc[-1] - rpm3):.1f} RPM")
c3.metric("Peak Current", f"{df['current_A'].max():.2f} A")

fig = make_subplots(rows=2, cols=1, subplot_titles=("Speed Tracking", "Voltage Command & Current"), shared_xaxes=True)
fig.add_trace(
    go.Scatter(x=df.t, y=df.target_rpm, name="Target RPM", line={"color": "crimson", "dash": "dash"}), row=1, col=1
)
fig.add_trace(go.Scatter(x=df.t, y=df.actual_rpm, name="Actual RPM", line={"color": "royalblue"}), row=1, col=1)
fig.add_trace(go.Scatter(x=df.t, y=df.voltage_cmd, name="Voltage Cmd (V)", line={"color": "darkorange"}), row=2, col=1)
fig.add_trace(go.Scatter(x=df.t, y=df.current_A, name="Current (A)", line={"color": "seagreen"}), row=2, col=1)
fig.update_layout(height=600, margin={"t": 50, "b": 20})
st.plotly_chart(fig, use_container_width=True)

st.caption(
    f"Control loop period = {1 / pwm_hz * 1e6:.1f} µs (deterministic, no OS jitter) · "
    f"Fixed-point precision = Q8.{frac_bits}"
)

with st.expander("Raw control-loop log"):
    st.dataframe(df, use_container_width=True)

st.download_button(
    "⬇ Download simulation log (CSV)", df.to_csv(index=False), file_name="motor_control.csv", mime="text/csv"
)
