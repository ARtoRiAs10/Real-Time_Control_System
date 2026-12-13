import plotly.graph_objects as go
import streamlit as st
from can_diagnostics import DTC_LIBRARY, run_diagnostics, simulate_drive_cycle
from plotly.subplots import make_subplots

st.set_page_config(page_title="CAN Bus Diagnostics", layout="wide")
st.title("🚗 CAN Bus Automotive Diagnostics & Telematics")

st.markdown("""
Simulates a virtual CAN bus carrying standard OBD-II PIDs (Engine RPM `0x0C`, Vehicle Speed `0x0D`,
Coolant Temp `0x05`, Throttle `0x11`, Fuel Level `0x2F`), decodes raw frame bytes using a DBC-style
signal map, and runs a rule-based diagnostics engine that raises DTCs (Diagnostic Trouble Codes).
""")

with st.sidebar:
    st.header("Drive Cycle Settings")
    duration = st.slider("Duration (s)", 30, 300, 120, 10)
    inject_faults = st.checkbox("Inject fault (misfire + overheat) at 60% mark", value=True)
    seed = st.number_input("Random seed", value=3, step=1)
    run = st.button("▶ Simulate Drive Cycle", type="primary", use_container_width=True)

if "wide" not in st.session_state or run:
    st.session_state.wide, st.session_state.dtcs = simulate_drive_cycle(
        duration_s=duration, inject_faults=inject_faults, seed=int(seed)
    )

wide, dtcs = st.session_state.wide, st.session_state.dtcs
findings = run_diagnostics(wide, dtcs)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Avg Speed", f"{wide['Vehicle_Speed'].mean():.1f} km/h")
c2.metric("Max Coolant Temp", f"{wide['Coolant_Temp'].max():.1f} °C")
c3.metric("Fuel Remaining", f"{wide['Fuel_Level'].iloc[-1]:.1f} %")
c4.metric("Active DTCs", len(dtcs))

st.subheader("🛠 Diagnostic Findings")
if not findings:
    st.success("No issues detected — vehicle nominal.")
for level, msg in findings:
    if level == "CRITICAL":
        st.error(f"🔴 {msg}")
    elif level == "WARNING":
        st.warning(f"🟠 {msg}")
    elif level == "DTC":
        st.error(f"🔧 DTC - {msg}")
    else:
        st.info(f"{msg}")

fig = make_subplots(
    rows=2,
    cols=2,
    subplot_titles=(
        "Engine RPM",
        "Vehicle Speed (km/h)",
        "Coolant Temp (°C)",
        "Throttle Position (%) / Fuel Level (%)",
    ),
)
fig.add_trace(go.Scatter(x=wide.t, y=wide.Engine_RPM, line={"color": "royalblue"}, name="RPM"), row=1, col=1)
fig.add_trace(go.Scatter(x=wide.t, y=wide.Vehicle_Speed, line={"color": "seagreen"}, name="Speed"), row=1, col=2)
fig.add_trace(go.Scatter(x=wide.t, y=wide.Coolant_Temp, line={"color": "crimson"}, name="Coolant"), row=2, col=1)
fig.add_hline(y=95, line_dash="dash", line_color="red", row=2, col=1)
fig.add_trace(go.Scatter(x=wide.t, y=wide.Throttle_Pos, line={"color": "darkorange"}, name="Throttle"), row=2, col=2)
fig.add_trace(go.Scatter(x=wide.t, y=wide.Fuel_Level, line={"color": "purple"}, name="Fuel"), row=2, col=2)
fig.update_layout(height=650, margin={"t": 50, "b": 20})
st.plotly_chart(fig, use_container_width=True)

with st.expander("DTC Library Reference"):
    st.table(DTC_LIBRARY)

with st.expander("Decoded CAN signal log"):
    st.dataframe(wide, use_container_width=True)

st.download_button(
    "⬇ Download simulation log (CSV)", wide.to_csv(index=False), file_name="can_signals.csv", mime="text/csv"
)
