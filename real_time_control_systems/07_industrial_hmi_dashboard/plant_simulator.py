"""
Industrial HMI Backend — Process Plant Simulator
------------------------------------------------------
Simulates a simple industrial process (a stirred-tank heating/pressure system,
similar to what a SCADA/HMI panel would monitor) with PID-controlled setpoints,
alarm thresholds, and event/alarm logging — the kind of tag database + control
loop an HMI (e.g. Ignition, WinCC, FactoryTalk) would visualize.
"""

import numpy as np
import pandas as pd


class PID:
    def __init__(self, kp, ki, kd, out_limits=(0, 100)):
        self.kp, self.ki, self.kd = kp, ki, kd
        self.integral = 0.0
        self.prev_error = 0.0
        self.out_limits = out_limits

    def update(self, setpoint, measurement, dt):
        error = setpoint - measurement
        self.integral += error * dt
        self.integral = np.clip(self.integral, -100, 100)
        derivative = (error - self.prev_error) / dt if dt > 0 else 0
        self.prev_error = error
        out = self.kp * error + self.ki * self.integral + self.kd * derivative
        return float(np.clip(out, *self.out_limits))


ALARM_LIMITS: dict[str, dict[str, float]] = {
    "temperature": {"low": 40, "high": 90, "high_high": 98},
    "pressure": {"low": 1.5, "high": 8.5, "high_high": 9.5},
    "level": {"low": 10, "high": 90, "high_high": 97},
}


def simulate_plant(
    duration_min=60,
    dt_s=2,
    seed=1,
    temp_setpoint=75.0,
    pressure_setpoint=5.0,
    level_setpoint=60.0,
    inject_fault_at_min=None,
):
    rng = np.random.default_rng(seed)
    n_steps = int(duration_min * 60 / dt_s)
    dt_hr = dt_s / 3600.0

    temp = 25.0
    pressure = 1.0
    level = 50.0

    temp_pid = PID(2.5, 0.15, 0.4, out_limits=(0, 100))  # heater power %
    pressure_pid = PID(1.8, 0.10, 0.2, out_limits=(0, 100))  # valve open %
    level_pid = PID(1.2, 0.08, 0.1, out_limits=(0, 100))  # inflow pump %

    log = []
    alarms = []
    fault_active = False

    for i in range(n_steps):
        t_min = i * dt_s / 60.0

        if inject_fault_at_min is not None and t_min >= inject_fault_at_min:
            fault_active = True

        heater_power = temp_pid.update(temp_setpoint, temp, dt_hr * 3600)
        valve_open = pressure_pid.update(pressure_setpoint, pressure, dt_hr * 3600)
        pump_speed = level_pid.update(level_setpoint, level, dt_hr * 3600)

        # simple thermal/pressure/level plant dynamics
        temp += (heater_power * 0.03 - (temp - 22) * 0.015) * dt_s + rng.normal(0, 0.05)
        pressure += (valve_open * 0.012 - pressure * 0.02) * dt_s + rng.normal(0, 0.01)
        level += (pump_speed * 0.02 - level * 0.006) * dt_s + rng.normal(0, 0.05)

        if fault_active:
            # simulate a stuck relief valve causing pressure runaway
            pressure += 0.02 * dt_s
            temp += 0.01 * dt_s

        temp = max(0, temp)
        pressure = max(0, pressure)
        level = np.clip(level, 0, 100)

        # alarm evaluation
        step_alarms = []
        for tag, value in [("temperature", temp), ("pressure", pressure), ("level", level)]:
            limits = ALARM_LIMITS[tag]
            if value >= limits["high_high"]:
                step_alarms.append((tag, "HIGH-HIGH", value))
            elif value >= limits["high"]:
                step_alarms.append((tag, "HIGH", value))
            elif value <= limits["low"]:
                step_alarms.append((tag, "LOW", value))
        for tag, level_name, value in step_alarms:
            alarms.append({"t_min": t_min, "tag": tag, "level": level_name, "value": round(value, 2)})

        log.append(
            {
                "t_min": t_min,
                "temperature": temp,
                "pressure": pressure,
                "level": level,
                "heater_power": heater_power,
                "valve_open": valve_open,
                "pump_speed": pump_speed,
                "temp_setpoint": temp_setpoint,
                "pressure_setpoint": pressure_setpoint,
                "level_setpoint": level_setpoint,
                "fault_active": fault_active,
                "n_active_alarms": len(step_alarms),
            }
        )

    return pd.DataFrame(log), pd.DataFrame(alarms)


if __name__ == "__main__":
    df, alarms = simulate_plant(inject_fault_at_min=40)
    print(df.tail())
    print(f"\nTotal alarm events: {len(alarms)}")
    if len(alarms):
        print(alarms.tail())
