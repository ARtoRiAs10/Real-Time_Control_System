import plotly.graph_objects as go
import streamlit as st
from plant_simulator import ALARM_LIMITS, simulate_plant
from plotly.subplots import make_subplots

st.set_page_config(page_title="Industrial HMI", layout="wide")
st.title("🏭 Industrial HMI — Process Plant Control Panel")

st.markdown("""
Simulates a SCADA/HMI-style process panel: a stirred-tank system with **PID-controlled
temperature, pressure, and level loops**, real-time trend charts, and an **alarm/event log**
— the same tag-database concept used in Ignition/WinCC/FactoryTalk HMI systems.
""")

with st.sidebar:
    st.header("Setpoints")
    temp_sp = st.slider("Temperature Setpoint (°C)", 30, 95, 75)
    pressure_sp = st.slider("Pressure Setpoint (bar)", 2.0, 9.0, 5.0, 0.5)
    level_sp = st.slider("Level Setpoint (%)", 20, 90, 60)
    duration = st.slider("Duration (min)", 10, 120, 60, 10)
    inject_fault = st.checkbox("Inject relief-valve fault", value=False)
    fault_time = st.slider("Fault start time (min)", 5, 100, 40) if inject_fault else None
    seed = st.number_input("Random seed", value=1, step=1)
    run = st.button("▶ Run Simulation", type="primary", use_container_width=True)

if "plant_df" not in st.session_state or run:
    st.session_state.plant_df, st.session_state.alarms = simulate_plant(
        duration_min=duration,
        temp_setpoint=temp_sp,
        pressure_setpoint=pressure_sp,
        level_setpoint=level_sp,
        inject_fault_at_min=fault_time,
        seed=int(seed),
    )

df, alarms = st.session_state.plant_df, st.session_state.alarms


def status_light(value, tag):
    lim = ALARM_LIMITS[tag]
    if value >= lim["high_high"] or value <= lim["low"] * 0.5:
        return "🔴"
    elif value >= lim["high"] or value <= lim["low"]:
        return "🟠"
    return "🟢"


last = df.iloc[-1]
c1, c2, c3, c4 = st.columns(4)
c1.metric(
    f"{status_light(last.temperature, 'temperature')} Temperature", f"{last.temperature:.1f} °C", f"SP {temp_sp}°C"
)
c2.metric(f"{status_light(last.pressure, 'pressure')} Pressure", f"{last.pressure:.2f} bar", f"SP {pressure_sp} bar")
c3.metric(f"{status_light(last.level, 'level')} Level", f"{last.level:.1f} %", f"SP {level_sp}%")
c4.metric("Active Alarms (session)", len(alarms))

fig = make_subplots(
    rows=3, cols=1, shared_xaxes=True, subplot_titles=("Temperature (°C)", "Pressure (bar)", "Level (%)")
)
fig.add_trace(go.Scatter(x=df.t_min, y=df.temperature, name="Temp", line={"color": "firebrick"}), row=1, col=1)
fig.add_trace(
    go.Scatter(x=df.t_min, y=df.temp_setpoint, name="Temp SP", line={"color": "gray", "dash": "dash"}), row=1, col=1
)
fig.add_hline(y=ALARM_LIMITS["temperature"]["high_high"], line_color="red", line_dash="dot", row=1, col=1)

fig.add_trace(go.Scatter(x=df.t_min, y=df.pressure, name="Pressure", line={"color": "royalblue"}), row=2, col=1)
fig.add_trace(
    go.Scatter(x=df.t_min, y=df.pressure_setpoint, name="Pressure SP", line={"color": "gray", "dash": "dash"}),
    row=2,
    col=1,
)
fig.add_hline(y=ALARM_LIMITS["pressure"]["high_high"], line_color="red", line_dash="dot", row=2, col=1)

fig.add_trace(go.Scatter(x=df.t_min, y=df.level, name="Level", line={"color": "seagreen"}), row=3, col=1)
fig.add_trace(
    go.Scatter(x=df.t_min, y=df.level_setpoint, name="Level SP", line={"color": "gray", "dash": "dash"}), row=3, col=1
)

fig.update_layout(height=700, margin={"t": 50, "b": 20}, xaxis3_title="Time (min)")
st.plotly_chart(fig, use_container_width=True)

st.subheader("🚨 Alarm & Event Log")
if len(alarms):
    st.dataframe(alarms.sort_values("t_min", ascending=False), use_container_width=True, height=250)
else:
    st.success("No alarms triggered during this run.")

with st.expander("Actuator outputs (heater / valve / pump)"):
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=df.t_min, y=df.heater_power, name="Heater power %"))
    fig2.add_trace(go.Scatter(x=df.t_min, y=df.valve_open, name="Valve open %"))
    fig2.add_trace(go.Scatter(x=df.t_min, y=df.pump_speed, name="Pump speed %"))
    fig2.update_layout(height=350, xaxis_title="Time (min)", yaxis_title="% output")
    st.plotly_chart(fig2, use_container_width=True)

st.download_button(
    "⬇ Download simulation log (CSV)", df.to_csv(index=False), file_name="plant_simulation.csv", mime="text/csv"
)
