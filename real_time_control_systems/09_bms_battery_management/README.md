# 09 — Battery Management System

12-cell Li-ion pack simulator: per-cell coulomb counting with capacity spread,
OCV(SOC) − I·R terminal voltage, pack thermal energy balance, passive
balancing during charge, and over-temperature / under-voltage safety flags.

```bash
pip install -r requirements.txt
python3 bms_simulator.py        # CLI demo with the degraded-cell fault injected
streamlit run streamlit_app.py  # dashboard (balancing + fault toggles)
```

Verified behaviour: balancing narrows final SOC spread vs unbalanced
(0.39 pp vs ~0.9 pp in the test scenario); the injected 4×-resistance cell
drives peak temperature from ~35 °C to ~54 °C and trips both alarms, while the
healthy pack stays alarm-free.
