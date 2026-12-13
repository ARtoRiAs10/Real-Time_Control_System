import plotly.graph_objects as go
import streamlit as st
from mpc_control import simulate_mpc

st.set_page_config(page_title="MPC Predictive Control", layout="wide")
st.title("🎛️ Model Predictive Control — Receding-Horizon Optimisation")

st.markdown("""
At every step the controller samples candidate future input sequences, rolls each
through the plant model, picks the lowest-cost sequence (tracking + effort +
soft position-limit penalty), applies only its first input, and re-optimises.
Saturation `|u| ≤ u_max` is enforced on every candidate.
""")


@st.cache_data(show_spinner=False)
def run_cached(**kwargs):
    return simulate_mpc(**kwargs)


with st.sidebar:
    st.header("MPC Settings")
    duration = st.slider("Duration (s)", 10, 60, 30)
    horizon = st.slider("Prediction horizon (steps)", 5, 40, 20)
    n_candidates = st.slider("Candidate sequences / step", 50, 400, 200, 50)
    u_max = st.slider("Input limit |u|max", 4.0, 20.0, 12.0, 1.0)
    x_limit = st.slider("Soft position limit", 2.5, 6.0, 4.0, 0.5)
    seed = st.number_input("Random seed", value=13, step=1)

df = run_cached(
    duration_s=float(duration),
    horizon=int(horizon),
    n_candidates=int(n_candidates),
    u_max=float(u_max),
    x_limit=float(x_limit),
    seed=int(seed),
)

seg = df[df.t >= df.t.max() - 2]
err = (seg.x - seg.target).abs().mean()
c1, c2, c3 = st.columns(3)
c1.metric("Final Position", f"{df.x.iloc[-1]:.2f} m", f"target {df.target.iloc[-1]:.1f} m")
c2.metric("Mean |error| (last 2 s)", f"{err:.3f} m")
c3.metric("Max |u| used", f"{df.u.abs().max():.2f}", f"limit {u_max:.1f}")

fig = go.Figure()
fig.add_trace(go.Scatter(x=df.t, y=df.x, name="Position x", line={"color": "royalblue"}))
fig.add_trace(go.Scatter(x=df.t, y=df.target, name="Target", line={"color": "crimson", "dash": "dash"}))
fig.add_hline(y=float(x_limit), line_dash="dot", annotation_text="soft limit")
fig.update_layout(height=450, xaxis_title="Time (s)", yaxis_title="Position (m)", margin={"t": 40, "b": 20})
st.plotly_chart(fig, use_container_width=True)

fig2 = go.Figure(go.Scatter(x=df.t, y=df.u, name="Control u", line={"color": "darkorange"}, fill="tozeroy"))
fig2.update_layout(height=250, xaxis_title="Time (s)", yaxis_title="u", margin={"t": 20, "b": 20})
st.plotly_chart(fig2, use_container_width=True)

st.download_button(
    "⬇ Download simulation log (CSV)", df.to_csv(index=False), file_name="mpc_simulation.csv", mime="text/csv"
)
with st.expander("Raw simulation log"):
    st.dataframe(df, use_container_width=True)
