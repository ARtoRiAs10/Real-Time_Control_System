"""
RTOS-style Drone Flight Controller Simulation
-----------------------------------------------
Simulates a quadrotor flight stack the way it would run as tasks under an
RTOS (e.g. FreeRTOS): a fixed-rate sensor task, a sensor-fusion task and a
PID stabilization task, each with its own "tick" period, communicating
through shared state (like RTOS queues/mutexes in real firmware).

Modules:
  - IMU + GPS sensor simulation (noisy)
  - Complementary filter sensor fusion (attitude) + simple GPS position fusion
  - Cascaded PID controllers (rate -> attitude -> position)
  - Fixed-step scheduler mimicking RTOS task periods (IMU @ 500Hz, GPS @ 5Hz, PID @ 250Hz)
"""

import numpy as np
import pandas as pd


class PID:
    def __init__(self, kp, ki, kd, out_limit=None, i_limit=None):
        self.kp, self.ki, self.kd = kp, ki, kd
        self.integral = 0.0
        self.prev_error = 0.0
        self.out_limit = out_limit
        self.i_limit = i_limit

    def update(self, error, dt):
        self.integral += error * dt
        if self.i_limit:
            self.integral = np.clip(self.integral, -self.i_limit, self.i_limit)
        derivative = (error - self.prev_error) / dt if dt > 0 else 0.0
        self.prev_error = error
        out = self.kp * error + self.ki * self.integral + self.kd * derivative
        if self.out_limit:
            out = np.clip(out, -self.out_limit, self.out_limit)
        return out


class ComplementaryFilter:
    """Fuses gyro (fast, drifts) with accelerometer (slow, noisy) for attitude."""

    def __init__(self, alpha=0.98):
        self.alpha = alpha
        self.angle = np.array([0.0, 0.0])  # roll, pitch

    def update(self, gyro_rate, accel_angle, dt):
        gyro_est = self.angle + gyro_rate * dt
        self.angle = self.alpha * gyro_est + (1 - self.alpha) * accel_angle
        return self.angle.copy()


class GPSPositionFilter:
    """Very simple alpha-beta filter fusing IMU-integrated velocity with GPS fixes."""

    def __init__(self, alpha=0.6, beta=0.3):
        self.alpha, self.beta = alpha, beta
        self.pos = np.array([0.0, 0.0])
        self.vel = np.array([0.0, 0.0])

    def predict(self, accel, dt):
        self.pos += self.vel * dt + 0.5 * accel * dt**2
        self.vel += accel * dt
        return self.pos.copy()

    def correct(self, gps_pos, dt=1.0):
        """Alpha-beta correction. The velocity term must be scaled by the
        GPS sample period (standard alpha-beta filter form): with dt in
        seconds, vel += beta * residual / dt. Default dt=1.0 keeps the
        previous behaviour for callers that do not pass a period."""
        residual = gps_pos - self.pos
        self.pos += self.alpha * residual
        self.vel += (self.beta * residual) / max(dt, 1e-3)


def simulate_flight(
    duration_s=20.0,
    imu_hz=500,
    gps_hz=5,
    pid_hz=250,
    target_roll_deg=5.0,
    target_pitch_deg=-3.0,
    target_alt_m=10.0,
    wind_gust=True,
    seed=42,
):
    rng = np.random.default_rng(seed)

    dt_imu = 1.0 / imu_hz
    dt_pid = 1.0 / pid_hz
    dt_gps = 1.0 / gps_hz

    cf = ComplementaryFilter(alpha=0.98)
    gps_filter = GPSPositionFilter()

    roll_rate_pid = PID(kp=0.9, ki=0.02, kd=0.15, out_limit=250, i_limit=50)
    pitch_rate_pid = PID(kp=0.9, ki=0.02, kd=0.15, out_limit=250, i_limit=50)
    roll_att_pid = PID(kp=4.5, ki=0.0, kd=0.2, out_limit=250)
    pitch_att_pid = PID(kp=4.5, ki=0.0, kd=0.2, out_limit=250)
    alt_pid = PID(kp=2.0, ki=0.4, kd=1.1, out_limit=15, i_limit=5)

    true_roll, true_pitch = 0.0, 0.0
    true_alt = 0.0
    roll_rate, pitch_rate = 0.0, 0.0
    true_pos = np.array([0.0, 0.0])

    log = []
    t = 0.0
    next_gps_t = 0.0
    n_imu_steps = int(duration_s / dt_imu)
    accum_pid = 0.0

    for i in range(n_imu_steps):
        t = i * dt_imu

        gust_roll = rng.normal(0, 1.5) if (wind_gust and rng.random() < 0.002) else 0.0
        gust_pitch = rng.normal(0, 1.5) if (wind_gust and rng.random() < 0.002) else 0.0

        gyro_roll_rate = roll_rate + rng.normal(0, 0.3)
        gyro_pitch_rate = pitch_rate + rng.normal(0, 0.3)
        accel_roll = true_roll + rng.normal(0, 0.8)
        accel_pitch = true_pitch + rng.normal(0, 0.8)

        fused_angle = cf.update(
            np.array([gyro_roll_rate, gyro_pitch_rate]), np.array([accel_roll, accel_pitch]), dt_imu
        )

        accum_pid += dt_imu
        if accum_pid >= dt_pid:
            accum_pid = 0.0
            roll_att_out = roll_att_pid.update(target_roll_deg - fused_angle[0], dt_pid)
            pitch_att_out = pitch_att_pid.update(target_pitch_deg - fused_angle[1], dt_pid)
            roll_motor = roll_rate_pid.update(roll_att_out - roll_rate, dt_pid)
            pitch_motor = pitch_rate_pid.update(pitch_att_out - pitch_rate, dt_pid)
            thrust_adj = alt_pid.update(target_alt_m - true_alt, dt_pid)

            roll_rate += (roll_motor * 0.02 - roll_rate * 0.5) * dt_pid + gust_roll * dt_pid
            pitch_rate += (pitch_motor * 0.02 - pitch_rate * 0.5) * dt_pid + gust_pitch * dt_pid
            true_alt += (0.5 + thrust_adj * 0.05) * dt_pid

        true_roll += roll_rate * dt_imu
        true_pitch += pitch_rate * dt_imu

        accel_body = np.array([np.sin(np.radians(true_pitch)), -np.sin(np.radians(true_roll))]) * 2.0
        gps_filter.predict(accel_body, dt_imu)

        if t >= next_gps_t:
            next_gps_t += dt_gps
            true_pos += accel_body * dt_gps * 2
            gps_reading = true_pos + rng.normal(0, 0.5, size=2)
            gps_filter.correct(gps_reading, dt=dt_gps)

        if i % max(1, imu_hz // 50) == 0:
            log.append(
                {
                    "t": t,
                    "true_roll": true_roll,
                    "true_pitch": true_pitch,
                    "fused_roll": fused_angle[0],
                    "fused_pitch": fused_angle[1],
                    "target_roll": target_roll_deg,
                    "target_pitch": target_pitch_deg,
                    "altitude": true_alt,
                    "target_alt": target_alt_m,
                    "pos_x": gps_filter.pos[0],
                    "pos_y": gps_filter.pos[1],
                }
            )

    return pd.DataFrame(log)


if __name__ == "__main__":
    df = simulate_flight()
    print(df.tail())
    print(f"Simulated {len(df)} logged samples over {df['t'].iloc[-1]:.1f}s")
