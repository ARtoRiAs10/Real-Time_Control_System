# 08 — Model Predictive Control

Receding-horizon MPC for a spring-mass-damper plant. Each control step samples
candidate input sequences (warm-started from the previous solution plus an
equilibrium feedforward `u = k·target`), rolls them through the plant model,
and applies the first input of the lowest-cost sequence. Input saturation and
a soft position limit are enforced inside the optimiser — the constraint
handling plain PID cannot do.

```bash
pip install -r requirements.txt
python3 mpc_control.py          # CLI demo: tracking per setpoint segment
streamlit run streamlit_app.py  # dashboard (horizon/candidates/limits sliders)
```

Verified behaviour: mean position error < 0.03 m in the last 2 s of each
setpoint segment, `|u|` never exceeds the limit, position stays under the
soft limit. See `tests/test_growth.py`.
