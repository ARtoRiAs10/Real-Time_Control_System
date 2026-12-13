"""
Model Predictive Control (MPC) Simulation
------------------------------------------
Receding-horizon control of a spring-mass-damper plant: at every control
step the controller optimises a short future input sequence by rolling out
sampled candidate sequences against the plant model (deterministic random
shooting), applies only the first input, then re-optimises — exactly the
measure-optimise-apply loop a real MPC runs on an ECU/PLC.

Constraints handled explicitly (the thing plain PID cannot do):
  - input saturation  |u| <= u_max
  - soft position limit x <= x_limit (penalised in the cost)
Objective: track a step setpoint while penalising control effort and
terminal error.
"""

import numpy as np
import pandas as pd


class SpringMassDamper:
    """Plant: m*x'' + c*x' + k*x = u, integrated with semi-implicit Euler."""

    def __init__(self, mass=1.0, damping=0.4, stiffness=2.0, dt=0.1):
        self.m, self.c, self.k, self.dt = mass, damping, stiffness, dt

    def step(self, state, u):
        x, v = state
        a = (u - self.c * v - self.k * x) / self.m
        v = v + a * self.dt
        return np.array([x + v * self.dt, v])


def _rollout_cost(plant, state, seq, target, horizon, x_limit, w_u=0.005, w_lim=50.0):
    """Vectorised cost over candidate sequences: seq shape (n_candidates, horizon)."""
    x = np.full(len(seq), state[0])
    v = np.full(len(seq), state[1])
    dt = plant.dt
    cost = np.zeros(len(seq))
    for h in range(horizon):
        u = seq[:, h]
        a = (u - plant.c * v - plant.k * x) / plant.m
        v = v + a * dt
        x = x + v * dt
        cost += (x - target) ** 2 + w_u * u**2 + w_lim * np.clip(x - x_limit, 0, None) ** 2
    cost += 25.0 * (x - target) ** 2  # terminal weight
    return cost


def simulate_mpc(duration_s=30.0, dt=0.1, horizon=20, n_candidates=200, u_max=12.0, x_limit=4.0, seed=13):
    """Run the receding-horizon loop; returns a per-step log DataFrame."""
    rng = np.random.default_rng(seed)
    plant = SpringMassDamper(dt=dt)
    state = np.array([0.0, 0.0])
    prev_seq = np.zeros(horizon)
    n_steps = int(duration_s / dt)
    log = []

    for i in range(n_steps):
        t = i * dt
        target = 1.5 if t < 10 else (3.0 if t < 20 else 2.0)  # step setpoint profile

        # Candidate sequences: perturbations of the previous solution
        # (warm start) plus zero/shifted variants — deterministic via seed.
        cand = np.clip(prev_seq[None, :] + rng.normal(0, 2.0, (n_candidates, horizon)), -u_max, u_max)
        cand[0] = prev_seq
        cand[1] = np.clip(np.concatenate([prev_seq[1:], [0.0]]), -u_max, u_max)
        # Equilibrium feedforward: u = k*target holds the plant at target.
        cand[2] = np.clip(plant.k * target + prev_seq, -u_max, u_max)
        cand[3] = np.clip(np.full(horizon, plant.k * target), -u_max, u_max)
        costs = _rollout_cost(plant, state, cand, target, horizon, x_limit)
        best = int(np.argmin(costs))
        prev_seq = cand[best]

        u = float(np.clip(prev_seq[0], -u_max, u_max))
        state = plant.step(state, u)
        log.append({"t": t, "x": state[0], "v": state[1], "u": u, "target": target, "cost": float(costs[best])})
    return pd.DataFrame(log)


if __name__ == "__main__":
    df = simulate_mpc()
    print(df.tail())
    final = df.iloc[-1]
    print(
        f"Final x={final.x:.2f} (target {final.target}), max|u|={df.u.abs().max():.2f}, "
        f"max x={df.x.max():.2f} (soft limit 4.0)"
    )
