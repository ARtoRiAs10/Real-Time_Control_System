import plotly.graph_objects as go
import streamlit as st
from bms_simulator import simulate_bms
from plotly.subplots import make_subplots

st.set_page_config(page_title="BMS Battery Management", layout="wide")
st.title("🔋 Battery Management System — SOC, Balancing & Safety")

st.markdown("""
Per-cell coulomb counting, an OCV(SOC) - I*R terminal-voltage model, passive
balancing of the top cells during charge, and thermal/voltage safety flags —
the loop a real BMS runs on every tick. Inject the degraded-cell fault to see
one bad cell dominate pack sag and heating.
""")


@st.cache_data(show_spinner=False)
def run_cached(**kwargs):
    return simulate_bms(**kwargs)


with st.sidebar:
    st.header("Pack Settings")
    duration = st.slider("Duration (min)", 10, 60, 30)
    balancing = st.checkbox("Passive balancing", value=True)
    fault = st.checkbox("Inject degraded cell (4x resistance)", value=False)
    seed = st.number_input("Random seed", value=21, step=1)

df = run_cached(duration_s=int(duration) * 60, balancing=bool(balancing), inject_fault=bool(fault), seed=int(seed))

c1, c2, c3 = st.columns(3)
c1.metric("Final SOC", f"{df.soc_mean_pct.iloc[-1]:.1f}%")
c2.metric("Final SOC spread", f"{df.soc_spread_pct.iloc[-1]:.2f} pp")
c3.metric(
    "Peak temperature", f"{df.temp_c.max():.1f} °C", "overtemp alarm" if df.alarm_overtemp.any() else "within limits"
)

fig = make_subplots(
    rows=2, cols=2, subplot_titles=("SOC per pack (mean / min / max)", "SOC spread", "Pack voltage", "Temperature")
)
fig.add_trace(go.Scatter(x=df.t_s, y=df.soc_mean_pct, name="Mean", line={"color": "royalblue"}), row=1, col=1)
fig.add_trace(go.Scatter(x=df.t_s, y=df.soc_min_pct, name="Min", line={"color": "crimson"}), row=1, col=1)
fig.add_trace(go.Scatter(x=df.t_s, y=df.soc_max_pct, name="Max", line={"color": "seagreen"}), row=1, col=1)
fig.add_trace(go.Scatter(x=df.t_s, y=df.soc_spread_pct, name="Spread", line={"color": "darkorange"}), row=1, col=2)
fig.add_trace(go.Scatter(x=df.t_s, y=df.v_pack, name="V pack", line={"color": "purple"}), row=2, col=1)
fig.add_trace(go.Scatter(x=df.t_s, y=df.temp_c, name="Temp", line={"color": "gray"}), row=2, col=2)
fig.add_hline(y=45, row=2, col=2, line_dash="dot", annotation_text="45 °C limit")
fig.update_layout(height=700, showlegend=True, margin={"t": 60, "b": 20})
st.plotly_chart(fig, use_container_width=True)

st.download_button(
    "⬇ Download simulation log (CSV)", df.to_csv(index=False), file_name="bms_simulation.csv", mime="text/csv"
)
with st.expander("Raw simulation log"):
    st.dataframe(df, use_container_width=True)
