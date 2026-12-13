"""
Robotic Arm Controller with Inverse Kinematics
---------------------------------------------------
3-DOF planar robotic arm: analytic inverse kinematics (law-of-cosines, 2-link)
plus a wrist joint, trajectory interpolation (joint-space trapezoidal-like
smoothing), and forward-kinematics-based trajectory visualization — the kind
of controller that would run on an embedded processor driving stepper/servo
motors via a joint-space trajectory planner.
"""

import numpy as np
import pandas as pd


class PlanarArm3DOF:
    def __init__(self, l1=1.0, l2=0.8, l3=0.3):
        self.l1, self.l2, self.l3 = l1, l2, l3

    def forward_kinematics(self, theta1, theta2, theta3):
        x1 = self.l1 * np.cos(theta1)
        y1 = self.l1 * np.sin(theta1)
        x2 = x1 + self.l2 * np.cos(theta1 + theta2)
        y2 = y1 + self.l2 * np.sin(theta1 + theta2)
        x3 = x2 + self.l3 * np.cos(theta1 + theta2 + theta3)
        y3 = y2 + self.l3 * np.sin(theta1 + theta2 + theta3)
        return np.array([[0, 0], [x1, y1], [x2, y2], [x3, y3]])

    def inverse_kinematics(self, x, y, wrist_angle=0.0, elbow_up=True):
        """Analytic 2-link IK (law of cosines) for the wrist-center, plus wrist joint."""
        wx = x - self.l3 * np.cos(wrist_angle)
        wy = y - self.l3 * np.sin(wrist_angle)

        r2 = wx**2 + wy**2
        r = np.sqrt(r2)
        max_reach = self.l1 + self.l2
        if r > max_reach:
            scale = (max_reach - 1e-6) / r
            wx, wy = wx * scale, wy * scale
            r2 = wx**2 + wy**2

        cos_theta2 = (r2 - self.l1**2 - self.l2**2) / (2 * self.l1 * self.l2)
        cos_theta2 = np.clip(cos_theta2, -1.0, 1.0)
        theta2 = np.arccos(cos_theta2)
        if elbow_up:
            theta2 = -theta2

        k1 = self.l1 + self.l2 * np.cos(theta2)
        k2 = self.l2 * np.sin(theta2)
        theta1 = np.arctan2(wy, wx) - np.arctan2(k2, k1)

        theta3 = wrist_angle - theta1 - theta2
        return theta1, theta2, theta3, (r > max_reach)


def trapezoidal_profile(n_points):
    """Smooth 0->1 motion profile (accel / cruise / decel), like a real joint trajectory planner."""
    t = np.linspace(0, 1, n_points)
    s = np.where(
        t < 0.3,
        0.5 * (t / 0.3) ** 2 * 0.3,
        np.where(t < 0.7, 0.3 + (t - 0.3), 0.3 + 0.4 + 0.5 * (1 - ((1 - t) / 0.3) ** 2) * 0.3),
    )
    return s / s[-1]


def plan_trajectory(arm: PlanarArm3DOF, start_xy, end_xy, n_points=60, wrist_angle=0.0):
    profile = trapezoidal_profile(n_points)
    xs = start_xy[0] + (end_xy[0] - start_xy[0]) * profile
    ys = start_xy[1] + (end_xy[1] - start_xy[1]) * profile

    rows = []
    for i, (x, y) in enumerate(zip(xs, ys, strict=True)):
        t1, t2, t3, unreachable = arm.inverse_kinematics(x, y, wrist_angle=wrist_angle)
        joints = arm.forward_kinematics(t1, t2, t3)
        end_effector = joints[-1]
        rows.append(
            {
                "step": i,
                "target_x": x,
                "target_y": y,
                "theta1_deg": np.degrees(t1),
                "theta2_deg": np.degrees(t2),
                "theta3_deg": np.degrees(t3),
                "ee_x": end_effector[0],
                "ee_y": end_effector[1],
                "j1_x": joints[1][0],
                "j1_y": joints[1][1],
                "j2_x": joints[2][0],
                "j2_y": joints[2][1],
                "unreachable": unreachable,
            }
        )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    arm = PlanarArm3DOF()
    traj = plan_trajectory(arm, (1.5, 0.3), (0.5, 1.2))
    print(traj.tail())
    print("Any unreachable points:", traj["unreachable"].any())
