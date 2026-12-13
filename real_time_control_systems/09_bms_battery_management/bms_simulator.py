"""
Battery Management System (BMS) Simulation
-------------------------------------------
Simulates a lithium-ion pack (12 cells in series) under a drive/charge
current profile with the signal chain a real BMS executes every tick:

  - coulomb counting SOC per cell (capacity-faded cells drift apart)
  - OCV(SOC) + I*R terminal-voltage model per cell
  - pack temperature from I^2*R heating minus ambient cooling
  - passive balancing: bleed the highest-SOC cells during charge so the
    pack spread narrows instead of the weakest cell limiting capacity
  - safety flags: over-temperature / under-voltage cell alarms

Optional fault injection (a cell with 3x internal resistance) shows how one
bad cell dominates pack voltage sag and heating — the classic BMS use case.
"""

import numpy as np
import pandas as pd


def ocv(soc):
    """Cell open-circuit voltage vs SOC (0..1), typical Li-ion curve."""
    soc = np.clip(soc, 0.0, 1.0)
    return 3.0 + 1.2 * soc + 0.15 / (1.0 + np.exp(-30 * (soc - 0.15))) - 0.1 / (1.0 + np.exp(-30 * (soc - 0.85)))


def simulate_bms(
    duration_s=1800,
    dt_s=10,
    n_cells=12,
    seed=21,
    balancing=True,
    inject_fault=False,
    temp_limit_c=45.0,
    volt_limit_v=2.8,
):
    rng = np.random.default_rng(seed)
    n_steps = int(duration_s / dt_s)

    capacities_ah = rng.normal(3.0, 0.02, n_cells)  # manufacturing spread
    capacities_ah = np.clip(capacities_ah, 2.9, 3.1)
    resistances = rng.normal(0.05, 0.004, n_cells)  # ohm per cell
    soc = np.full(n_cells, 0.80)
    if inject_fault:
        resistances[3] *= 4.0  # one degraded cell
    temp_c = 25.0
    log = []

    for i in range(n_steps):
        t = i * dt_s
        # Current profile: discharge pulses (driving) then a CC charge tail.
        if t < 900:
            current = 6.0 + 3.0 * np.sin(t / 120) + rng.normal(0, 0.4)  # A, + = discharge
        else:
            current = -4.0 + rng.normal(0, 0.2)  # charging

        # Passive balancing: bleed highest cells while charging.
        bleed = np.zeros(n_cells)
        if balancing and current < 0 and (soc.max() - soc.min()) > 0.005:
            bleed[soc >= soc.max() - 0.01] = 0.4  # A bleed on top cells

        i_cell = current + bleed
        soc = soc - i_cell * (dt_s / 3600.0) / capacities_ah
        soc = np.clip(soc, 0.0, 1.0)

        v_cell = ocv(soc) - i_cell * resistances
        # Thermal energy balance: dT = (P_heat - k*(T-T_amb)) * dt / C_th.
        # P_heat weights the hottest cell so one degraded cell shows up.
        p_cell = i_cell**2 * resistances
        p_heat = p_cell.mean() + 0.6 * (p_cell.max() - p_cell.mean())
        temp_c += (p_heat - 0.25 * (temp_c - 25.0)) / 70.0 * dt_s

        log.append(
            {
                "t_s": t,
                "current_a": current,
                "soc_mean_pct": soc.mean() * 100,
                "soc_min_pct": soc.min() * 100,
                "soc_max_pct": soc.max() * 100,
                "soc_spread_pct": (soc.max() - soc.min()) * 100,
                "v_pack": v_cell.sum(),
                "v_cell_min": v_cell.min(),
                "v_cell_max": v_cell.max(),
                "temp_c": temp_c,
                "balancing": bool(bleed.any()),
                "alarm_overtemp": bool(temp_c > temp_limit_c),
                "alarm_undervolt": bool(v_cell.min() < volt_limit_v),
            }
        )
    return pd.DataFrame(log)


if __name__ == "__main__":
    df = simulate_bms(inject_fault=True)
    print(df.iloc[::30].to_string(index=False))
    last = df.iloc[-1]
    print(
        f"\nFinal: SOC {last.soc_mean_pct:.1f}% spread {last.soc_spread_pct:.2f} pp, "
        f"pack {last.v_pack:.1f} V, temp {last.temp_c:.1f} C, "
        f"alarms overtemp={df.alarm_overtemp.any()} undervolt={df.alarm_undervolt.any()}"
    )
