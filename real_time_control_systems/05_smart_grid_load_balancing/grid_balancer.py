"""
Smart Grid Real-Time Load Balancing Controller
----------------------------------------------------
Simulates a microgrid with multiple consumer loads, renewable (solar) generation,
a dispatchable generator, and a battery storage system. A real-time controller
balances supply/demand each control tick using a priority-based demand-response +
battery dispatch strategy, similar to what a smart-grid EMS (Energy Management
System) controller running on an RTU/PLC would execute.
"""

import numpy as np
import pandas as pd


def simulate_grid(
    duration_hr=24,
    dt_min=5,
    seed=11,
    battery_capacity_kwh=50,
    battery_max_rate_kw=20,
    solar_capacity_kw=40,
    generator_capacity_kw=30,
    n_consumers=5,
):
    rng = np.random.default_rng(seed)
    steps = int(duration_hr * 60 / dt_min)
    dt_hr = dt_min / 60.0

    t_hours = np.linspace(0, duration_hr, steps)

    # baseline household/industrial load profiles (kW), each with own peak time
    consumer_peaks = rng.uniform(6, 20, n_consumers)
    consumer_peak_times = rng.uniform(7, 21, n_consumers)
    loads = np.zeros((steps, n_consumers))
    for c in range(n_consumers):
        loads[:, c] = consumer_peaks[c] * np.exp(-0.5 * ((t_hours - consumer_peak_times[c]) / 3.5) ** 2) + rng.normal(
            0, 0.5, steps
        ).clip(min=-2)
    loads = np.clip(loads, 0.5, None)

    # solar generation profile (bell curve around noon, zero at night)
    solar = solar_capacity_kw * np.clip(np.sin(np.pi * (t_hours - 6) / 12), 0, 1)
    solar += rng.normal(0, 1.0, steps) * (solar > 0)
    solar = np.clip(solar, 0, solar_capacity_kw)

    battery_soc = battery_capacity_kwh * 0.5  # start at 50%
    battery_log, generator_log, grid_import_log, shed_log = [], [], [], []
    soc_log = []

    for i in range(steps):
        total_demand = loads[i].sum()
        net_demand = total_demand - solar[i]  # positive = need more supply

        battery_action = 0.0  # + = discharge (supplies power), - = charge
        generator_output = 0.0
        grid_import = 0.0
        shed = 0.0

        if net_demand > 0:
            # 1) discharge battery first (if available) up to max rate / remaining energy
            max_discharge = min(battery_max_rate_kw, battery_soc / dt_hr)
            battery_action = min(net_demand, max_discharge)
            remaining = net_demand - battery_action

            # 2) dispatch local generator
            if remaining > 0:
                generator_output = min(remaining, generator_capacity_kw)
                remaining -= generator_output

            # 3) demand response: shed lowest-priority load (simulate 10% sheddable)
            if remaining > 0:
                sheddable = 0.10 * total_demand
                shed = min(remaining, sheddable)
                remaining -= shed

            # 4) import remainder from main grid
            if remaining > 0:
                grid_import = remaining

        else:
            # surplus solar -> charge battery
            surplus = -net_demand
            max_charge = min(battery_max_rate_kw, (battery_capacity_kwh - battery_soc) / dt_hr)
            battery_action = -min(surplus, max_charge)

        battery_soc += -battery_action * dt_hr  # discharge reduces SOC, charge increases
        battery_soc = np.clip(battery_soc, 0, battery_capacity_kwh)

        battery_log.append(battery_action)
        generator_log.append(generator_output)
        grid_import_log.append(grid_import)
        shed_log.append(shed)
        soc_log.append(battery_soc)

    df = pd.DataFrame(
        {
            "t_hr": t_hours,
            "total_demand_kw": loads.sum(axis=1),
            "solar_kw": solar,
            "battery_action_kw": battery_log,  # +discharge / -charge
            "generator_kw": generator_log,
            "grid_import_kw": grid_import_log,
            "load_shed_kw": shed_log,
            "battery_soc_kwh": soc_log,
            "battery_soc_pct": np.array(soc_log) / battery_capacity_kwh * 100,
        }
    )
    return df


if __name__ == "__main__":
    df = simulate_grid()
    print(df.describe())
    print(f"Total energy imported from main grid: {df.grid_import_kw.sum() * (5 / 60):.1f} kWh")
    print(f"Total load shed: {df.load_shed_kw.sum() * (5 / 60):.1f} kWh")
