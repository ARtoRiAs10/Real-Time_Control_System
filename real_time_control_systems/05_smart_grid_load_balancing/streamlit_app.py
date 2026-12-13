import plotly.graph_objects as go
import streamlit as st
from grid_balancer import simulate_grid
from plotly.subplots import make_subplots

st.set_page_config(page_title="Smart Grid Load Balancer", layout="wide")
st.title("🔋 Smart Grid Real-Time Load Balancing Controller")

st.markdown("""
Simulates a microgrid EMS (Energy Management System) balancing multiple consumer loads
against solar generation using a priority dispatch order: **1) battery discharge →
2) local generator → 3) demand-response load shedding → 4) main-grid import** —
then charges the battery from solar surplus when available.
""")

with st.sidebar:
    st.header("Grid Configuration")
    n_consumers = st.slider("Number of consumer loads", 2, 10, 5)
    solar_cap = st.slider("Solar capacity (kW)", 0, 80, 40, 5)
    battery_cap = st.slider("Battery capacity (kWh)", 10, 150, 50, 10)
    battery_rate = st.slider("Battery max charge/discharge rate (kW)", 5, 50, 20, 5)
    generator_cap = st.slider("Generator capacity (kW)", 0, 80, 30, 5)
    duration = st.slider("Simulation duration (hours)", 6, 48, 24)
    seed = st.number_input("Random seed", value=11, step=1)
    run = st.button("▶ Run Simulation", type="primary", use_container_width=True)

if "grid_df" not in st.session_state or run:
    st.session_state.grid_df = simulate_grid(
        duration_hr=duration,
        seed=int(seed),
        battery_capacity_kwh=battery_cap,
        battery_max_rate_kw=battery_rate,
        solar_capacity_kw=solar_cap,
        generator_capacity_kw=generator_cap,
        n_consumers=n_consumers,
    )

df = st.session_state.grid_df
dt_hr = df.t_hr.iloc[1] - df.t_hr.iloc[0]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Demand", f"{(df.total_demand_kw.sum() * dt_hr):.1f} kWh")
c2.metric("Solar Supplied", f"{(df.solar_kw.sum() * dt_hr):.1f} kWh")
c3.metric("Grid Import", f"{(df.grid_import_kw.sum() * dt_hr):.1f} kWh")
c4.metric("Load Shed", f"{(df.load_shed_kw.sum() * dt_hr):.1f} kWh")

fig = make_subplots(
    rows=2,
    cols=1,
    shared_xaxes=True,
    subplot_titles=("Supply/Demand Stack (kW)", "Battery State of Charge (%)"),
    row_heights=[0.65, 0.35],
)

fig.add_trace(
    go.Scatter(x=df.t_hr, y=df.solar_kw, name="Solar", stackgroup="supply", line={"color": "gold"}), row=1, col=1
)
fig.add_trace(
    go.Scatter(
        x=df.t_hr,
        y=df.battery_action_kw.clip(lower=0),
        name="Battery discharge",
        stackgroup="supply",
        line={"color": "mediumpurple"},
    ),
    row=1,
    col=1,
)
fig.add_trace(
    go.Scatter(x=df.t_hr, y=df.generator_kw, name="Generator", stackgroup="supply", line={"color": "darkorange"}),
    row=1,
    col=1,
)
fig.add_trace(
    go.Scatter(x=df.t_hr, y=df.grid_import_kw, name="Grid import", stackgroup="supply", line={"color": "firebrick"}),
    row=1,
    col=1,
)
fig.add_trace(
    go.Scatter(
        x=df.t_hr, y=df.total_demand_kw, name="Total demand", line={"color": "black", "width": 2, "dash": "dash"}
    ),
    row=1,
    col=1,
)

fig.add_trace(
    go.Scatter(x=df.t_hr, y=df.battery_soc_pct, name="Battery SOC %", line={"color": "seagreen"}, fill="tozeroy"),
    row=2,
    col=1,
)
fig.update_yaxes(range=[0, 100], row=2, col=1)

fig.update_layout(height=650, margin={"t": 50, "b": 20}, xaxis2_title="Hour of day")
st.plotly_chart(fig, use_container_width=True)

with st.expander("Raw simulation log"):
    st.dataframe(df, use_container_width=True)

st.download_button(
    "⬇ Download simulation log (CSV)", df.to_csv(index=False), file_name="grid_simulation.csv", mime="text/csv"
)
