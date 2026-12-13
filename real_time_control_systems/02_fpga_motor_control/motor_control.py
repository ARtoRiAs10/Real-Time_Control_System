"""
FPGA-style Precision Motor Control Simulation
------------------------------------------------
Emulates the kind of fixed-point, cycle-accurate PWM/motor control loop that
would be implemented in FPGA fabric (e.g. Xilinx/Intel FPGA with a hardware
PID core + PWM generator + quadrature encoder decoder), rather than in a
general-purpose CPU. Key FPGA-relevant characteristics modeled here:

  - Fixed high-frequency control clock (e.g. 20 kHz PWM update, deterministic)
  - Fixed-point arithmetic emulation (quantized PID, like a hardware core)
  - Quadrature encoder feedback (discretized position/speed measurement)
  - Deterministic, jitter-free timing (the reason FPGA is chosen over MCU/RTOS)
"""

import numpy as np
import pandas as pd


def to_fixed(x, frac_bits=12, int_bits=8):
    """Quantize a float to a Qm.n fixed-point representation, like an FPGA core would."""
    scale = 1 << frac_bits
    max_val = (1 << (int_bits + frac_bits - 1)) - 1
    min_val = -(1 << (int_bits + frac_bits - 1))
    q = round(x * scale)
    q = max(min_val, min(max_val, q))
    return q / scale


class FixedPointPID:
    """PID core emulating an FPGA fixed-point implementation."""

    def __init__(self, kp, ki, kd, frac_bits=12, out_limit=100.0):
        self.kp, self.ki, self.kd = kp, ki, kd
        self.frac_bits = frac_bits
        self.integral = 0.0
        self.prev_error = 0.0
        self.out_limit = out_limit

    def update(self, error, dt):
        error = to_fixed(error, self.frac_bits)
        self.integral = to_fixed(self.integral + error * dt, self.frac_bits)
        self.integral = np.clip(self.integral, -50, 50)
        derivative = to_fixed((error - self.prev_error) / dt, self.frac_bits) if dt > 0 else 0.0
        self.prev_error = error
        out = self.kp * error + self.ki * self.integral + self.kd * derivative
        out = to_fixed(out, self.frac_bits)
        return float(np.clip(out, -self.out_limit, self.out_limit))


class QuadratureEncoder:
    """Discretizes true angular position into encoder counts (ppr = pulses per rev)."""

    def __init__(self, ppr=2000):
        self.ppr = ppr

    def read(self, true_angle_rad):
        counts = round(true_angle_rad / (2 * np.pi) * self.ppr)
        return counts / self.ppr * 2 * np.pi


def simulate_motor(duration_s=3.0, pwm_hz=20000, target_rpm_profile=None, load_torque_profile=None, seed=7):
    rng = np.random.default_rng(seed)
    dt = 1.0 / pwm_hz  # deterministic FPGA control-loop period

    J = 0.002  # rotor inertia (kg.m^2)
    b = 0.0008  # viscous friction
    K_t = 0.08  # torque constant (Nm/A)
    R = 1.2  # winding resistance (ohm)

    encoder = QuadratureEncoder(ppr=4000)
    speed_pid = FixedPointPID(kp=0.9, ki=1.6, kd=0.002, out_limit=24.0)  # outputs voltage command

    if target_rpm_profile is None:

        def target_rpm_profile(t):
            return 1500 if t < 1.0 else (3000 if t < 2.0 else 800)

    if load_torque_profile is None:

        def load_torque_profile(t):
            return 0.02 if t < 1.5 else 0.06

    theta = 0.0
    omega = 0.0  # rad/s

    n_steps = int(duration_s / dt)
    log = []
    log_every = max(1, pwm_hz // 2000)  # downsample logging for plotting

    for i in range(n_steps):
        t = i * dt
        target_rpm = target_rpm_profile(t)
        target_omega = target_rpm * 2 * np.pi / 60.0

        measured_theta = encoder.read(theta)
        measured_omega = omega + rng.normal(0, 0.5)  # small encoder-derived speed noise

        voltage_cmd = speed_pid.update(target_omega - measured_omega, dt)
        current = voltage_cmd / R  # simplified electrical dynamics (steady-state approx)
        torque = K_t * current
        load = load_torque_profile(t)

        alpha = (torque - load - b * omega) / J
        omega += alpha * dt
        theta += omega * dt

        if i % log_every == 0:
            log.append(
                {
                    "t": t,
                    "target_rpm": target_rpm,
                    "actual_rpm": omega * 60 / (2 * np.pi),
                    "voltage_cmd": voltage_cmd,
                    "current_A": current,
                    "load_torque": load,
                    "encoder_theta": measured_theta,
                }
            )

    return pd.DataFrame(log)


if __name__ == "__main__":
    df = simulate_motor()
    print(df.tail())
    print(f"PWM control loop ran at 20kHz, deterministic dt, {len(df)} logged points")
