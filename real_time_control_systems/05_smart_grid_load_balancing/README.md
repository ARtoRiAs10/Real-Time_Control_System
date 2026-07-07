# Smart Grid Real-Time Load Balancing Controller

Microgrid EMS simulation: multiple consumer loads, solar generation, battery storage,
backup generator, and a priority-dispatch balancing controller.

## Setup
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

## Run core simulation (CLI)
```bash
python3 grid_balancer.py
```

## Run dashboard
```bash
streamlit run streamlit_app.py
```
Tune solar/battery/generator capacity in the sidebar and watch the dispatch stack and
battery SOC respond in real time.

## Scope note
Dispatch logic is a deterministic rule-based controller (battery → generator → demand
response → grid import). A production EMS would add forecasting-based optimization
(e.g. MPC / mixed-integer LP) instead of the greedy per-tick rule used here.
