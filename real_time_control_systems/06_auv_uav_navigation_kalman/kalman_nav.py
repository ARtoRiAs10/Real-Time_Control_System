"""
Autonomous UAV/AUV Navigation with Kalman Filter Sensor Fusion
--------------------------------------------------------------------
Simulates a vehicle following waypoints while fusing noisy, low-rate GPS (or
acoustic USBL for AUVs) fixes with high-rate but drifting IMU dead-reckoning,
using a linear Kalman Filter (constant-velocity motion model). This is the
standard approach used in real UAV/AUV navigation stacks (e.g. ArduPilot EKF,
AUV USBL+DVL fusion) to get a smooth, accurate position estimate.
"""

import numpy as np
import pandas as pd


class KalmanFilter2D:
    """Constant-velocity Kalman filter for 2D position+velocity tracking."""

    def __init__(self, dt, process_var=0.5, gps_var=4.0):
        self.dt = dt
        # state: [x, y, vx, vy]
        self.x = np.zeros(4)
        self.P = np.eye(4) * 10

        self.F = np.array(
            [
                [1, 0, dt, 0],
                [0, 1, 0, dt],
                [0, 0, 1, 0],
                [0, 0, 0, 1],
            ]
        )
        q = process_var
        self.Q = q * np.array(
            [
                [dt**4 / 4, 0, dt**3 / 2, 0],
                [0, dt**4 / 4, 0, dt**3 / 2],
                [dt**3 / 2, 0, dt**2, 0],
                [0, dt**3 / 2, 0, dt**2],
            ]
        )
        self.H = np.array([[1, 0, 0, 0], [0, 1, 0, 0]])  # GPS measures position only
        self.R = np.eye(2) * gps_var
        # Control-input matrix is constant for a given dt: build once here
        # instead of allocating a new array on every predict() step.
        self.B = np.array([[0.5 * self.dt**2, 0], [0, 0.5 * self.dt**2], [self.dt, 0], [0, self.dt]])

    def predict(self, accel=None):
        if accel is None:
            accel = np.zeros(2)
        self.x = self.F @ self.x + self.B @ accel
        self.P = self.F @ self.P @ self.F.T + self.Q

    def update(self, z):
        y = z - self.H @ self.x
        S = self.H @ self.P @ self.H.T + self.R
        K = self.P @ self.H.T @ np.linalg.inv(S)
        self.x = self.x + K @ y
        self.P = (np.eye(4) - K @ self.H) @ self.P


def generate_waypoint_path(waypoints, speed=3.0, dt=0.1):
    """True vehicle trajectory: constant-speed straight-line legs between waypoints."""
    positions, velocities = [], []
    for i in range(len(waypoints) - 1):
        p0, p1 = np.array(waypoints[i]), np.array(waypoints[i + 1])
        leg_vec = p1 - p0
        leg_len = np.linalg.norm(leg_vec)
        direction = leg_vec / leg_len
        n_steps = max(1, int(leg_len / speed / dt))
        for s in range(n_steps):
            positions.append(p0 + direction * speed * s * dt)
            velocities.append(direction * speed)
    positions.append(np.array(waypoints[-1]))
    velocities.append(velocities[-1] if velocities else np.zeros(2))
    return np.array(positions), np.array(velocities)


def simulate_navigation(
    waypoints=None, speed=3.0, dt=0.1, gps_hz=1, gps_noise_std=3.0, imu_accel_noise_std=0.4, seed=5
):
    if waypoints is None:
        waypoints = [(0, 0), (40, 10), (60, 50), (20, 70), (0, 30), (0, 0)]

    rng = np.random.default_rng(seed)
    true_pos, true_vel = generate_waypoint_path(waypoints, speed=speed, dt=dt)
    n = len(true_pos)

    kf = KalmanFilter2D(dt=dt, process_var=0.4, gps_var=gps_noise_std**2)
    kf.x[:2] = true_pos[0]

    dead_reckon_pos = true_pos[0].copy()
    dead_reckon_vel = np.zeros(2)

    gps_interval = max(1, int(1 / (gps_hz * dt)))
    log = []

    for i in range(n):
        # true acceleration derived from velocity change (finite-difference), plus IMU noise
        true_accel = (true_vel[i] - (true_vel[i - 1] if i > 0 else true_vel[i])) / dt
        imu_accel = true_accel + rng.normal(0, imu_accel_noise_std, 2)

        kf.predict(accel=imu_accel)

        dead_reckon_vel += imu_accel * dt
        dead_reckon_pos += dead_reckon_vel * dt  # pure dead reckoning drifts without correction

        gps_available = i % gps_interval == 0
        if gps_available:
            gps_measurement = true_pos[i] + rng.normal(0, gps_noise_std, 2)
            kf.update(gps_measurement)
        else:
            gps_measurement = np.array([np.nan, np.nan])

        log.append(
            {
                "step": i,
                "true_x": true_pos[i, 0],
                "true_y": true_pos[i, 1],
                "kf_x": kf.x[0],
                "kf_y": kf.x[1],
                "dead_reckon_x": dead_reckon_pos[0],
                "dead_reckon_y": dead_reckon_pos[1],
                "gps_x": gps_measurement[0],
                "gps_y": gps_measurement[1],
                "gps_available": gps_available,
                "kf_error": np.linalg.norm(kf.x[:2] - true_pos[i]),
                "dr_error": np.linalg.norm(dead_reckon_pos - true_pos[i]),
            }
        )

    return pd.DataFrame(log), waypoints


if __name__ == "__main__":
    df, wps = simulate_navigation()
    print(df.tail())
    print(f"Mean KF position error: {df.kf_error.mean():.2f}  |  Mean dead-reckon error: {df.dr_error.mean():.2f}")
