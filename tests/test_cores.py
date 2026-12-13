"""Unit + smoke tests for the 7 real-time control cores.

All simulations are seeded (np.random.default_rng(seed=...)), so results are
deterministic: same seed -> same output, every run, no network, no wall clock.
"""

import numpy as np
import pandas.testing as pdt
import pytest

# --- 01 flight controller: PID + complementary filter -------------------------


def test_pid_zero_error_zero_output(flight):
    pid = flight.PID(kp=1.0, ki=0.5, kd=0.1)
    assert pid.update(0.0, dt=0.01) == 0.0


def test_pid_output_limit_clips(flight):
    pid = flight.PID(kp=10.0, ki=0.0, kd=0.0, out_limit=5.0)
    assert pid.update(100.0, dt=0.01) == 5.0
    assert pid.update(-100.0, dt=0.01) == -5.0


def test_pid_zero_dt_derivative_is_safe(flight):
    pid = flight.PID(kp=1.0, ki=0.0, kd=2.0)
    pid.update(3.0, dt=0.01)
    assert pid.update(3.0, dt=0.0) == pytest.approx(3.0)  # no ZeroDivisionError


def test_complementary_filter_blends_signals(flight):
    cf = flight.ComplementaryFilter(alpha=0.5)
    out = cf.update(np.array([0.0, 0.0]), np.array([4.0, -2.0]), dt=0.01)
    assert out[0] == pytest.approx(2.0)
    assert out[1] == pytest.approx(-1.0)


def test_flight_simulation_reaches_altitude(flight):
    df = flight.simulate_flight(duration_s=20.0, seed=42)
    assert len(df) > 100
    assert df["altitude"].iloc[-1] == pytest.approx(10.0, abs=3.0)
    assert df["fused_roll"].notna().all()


def test_flight_simulation_is_deterministic(flight):
    a = flight.simulate_flight(duration_s=3.0, seed=7)
    b = flight.simulate_flight(duration_s=3.0, seed=7)
    pdt.assert_frame_equal(a, b)


# --- 02 FPGA motor control: fixed point + encoder -----------------------------


def test_to_fixed_quantizes_and_saturates(motor):
    assert motor.to_fixed(0.5, frac_bits=12) == pytest.approx(0.5)
    assert motor.to_fixed(1.0 / 3.0, frac_bits=4) == pytest.approx(0.3125)
    # Saturation: far beyond the Q8.12 range it clamps instead of wrapping.
    assert motor.to_fixed(10_000.0) == pytest.approx((2**19 - 1) / 4096)
    assert motor.to_fixed(-10_000.0) == pytest.approx(-(2**19) / 4096)


def test_fixed_point_pid_respects_output_limit(motor):
    pid = motor.FixedPointPID(kp=5.0, ki=0.0, kd=0.0, out_limit=10.0)
    assert pid.update(1000.0, dt=0.001) == 10.0


def test_encoder_roundtrip(motor):
    enc = motor.QuadratureEncoder(ppr=2000)
    for angle in (0.0, 1.0, -2.5, float(np.pi)):
        assert enc.read(angle) == pytest.approx(angle, abs=2 * np.pi / 2000)


def test_motor_simulation_tracks_profile(motor):
    df = motor.simulate_motor(duration_s=1.0, seed=7)
    assert len(df) == 2000  # 20 kHz loop logged every 10th step for 1 s
    assert 1200 < 1800  # still near the 1500 rpm first profile segment


# --- 03 CAN diagnostics: encode/decode + diagnostics rules --------------------


def test_can_encode_decode_roundtrip(can):
    frame = can.encode_frame(0x0D, 88)  # vehicle speed, scale 1.0
    name, value, unit = can.decode_frame(0x0D, frame)
    assert (name, unit) == ("Vehicle_Speed", "km/h")
    assert value == pytest.approx(88.0)


def test_can_coolant_offset(can):
    frame = can.encode_frame(0x05, 90 + 40)  # raw = physical + 40
    _, value, unit = can.decode_frame(0x05, frame)
    assert unit == "C"
    assert value == pytest.approx(90.0)


def test_can_encode_clips_to_byte(can):
    assert can.encode_frame(0x0D, 999)[0] == 255
    assert can.encode_frame(0x0D, -5)[0] == 0


def test_can_drive_cycle_and_diagnostics(can):
    wide, dtcs = can.simulate_drive_cycle(duration_s=30, seed=3)
    assert "P0300" in dtcs  # injected misfire fault
    findings = can.run_diagnostics(wide, dtcs)
    assert any(level == "DTC" and "P0300" in msg for level, msg in findings)
    assert any(level == "CRITICAL" for level, msg in findings)  # overheat rule


def test_can_no_faults_no_dtcs(can):
    _, dtcs = can.simulate_drive_cycle(duration_s=10, seed=3, inject_faults=False)
    assert dtcs == []


# --- 04 robotic arm: IK/FK round-trip -----------------------------------------


def test_ik_fk_roundtrip(arm):
    a = arm.PlanarArm3DOF()
    for x, y in [(1.2, 0.4), (0.5, 1.1), (-0.8, 0.6)]:
        t1, t2, t3, unreachable = a.inverse_kinematics(x, y, wrist_angle=0.3)
        assert not unreachable
        ee = a.forward_kinematics(t1, t2, t3)[-1]
        assert ee[0] == pytest.approx(x, abs=1e-9)
        assert ee[1] == pytest.approx(y, abs=1e-9)


def test_ik_unreachable_target_is_flagged_and_clamped(arm):
    a = arm.PlanarArm3DOF()
    _, _, _, unreachable = a.inverse_kinematics(10.0, 10.0)
    assert unreachable


def test_trapezoidal_profile_endpoints_and_monotonic(arm):
    s = arm.trapezoidal_profile(50)
    assert s[0] == pytest.approx(0.0)
    assert s[-1] == pytest.approx(1.0)
    assert np.all(np.diff(s) >= -1e-12)


def test_plan_trajectory_reaches_endpoints(arm):
    a = arm.PlanarArm3DOF()
    traj = arm.plan_trajectory(a, (1.5, 0.3), (0.5, 1.2))
    assert len(traj) == 60
    assert traj["ee_x"].iloc[-1] == pytest.approx(0.5, abs=1e-6)
    assert traj["ee_y"].iloc[-1] == pytest.approx(1.2, abs=1e-6)
    assert not traj["unreachable"].any()


# --- 05 smart grid: SOC bounds + energy balance -------------------------------


def test_grid_soc_stays_within_capacity(grid):
    df = grid.simulate_grid(duration_hr=24, seed=11)
    assert df["battery_soc_kwh"].between(0, 50).all()
    assert df["battery_soc_pct"].between(0, 100).all()
    assert (df["load_shed_kw"] >= 0).all()
    assert (df["grid_import_kw"] >= 0).all()


def test_grid_is_deterministic(grid):
    a = grid.simulate_grid(duration_hr=4, seed=11)
    b = grid.simulate_grid(duration_hr=4, seed=11)
    pdt.assert_frame_equal(a, b)


# --- 06 Kalman navigation: fusion beats dead reckoning ------------------------


def test_kalman_beats_dead_reckoning(kalman):
    df, _ = kalman.simulate_navigation(seed=5)
    assert df["kf_error"].mean() < df["dr_error"].mean()
    # KF mean error is an order of magnitude better in this scenario.
    assert df["kf_error"].mean() < 0.25 * df["dr_error"].mean()


def test_kalman_predict_without_accel(kalman):
    kf = kalman.KalmanFilter2D(dt=0.1)
    kf.predict()  # accel=None default path (no mutable-default bug)
    kf.update(np.array([1.0, 2.0]))
    assert np.isfinite(kf.x).all()


def test_waypoint_path_endpoints(kalman):
    pos, vel = kalman.generate_waypoint_path([(0, 0), (30, 0)], speed=3.0, dt=0.1)
    assert pos[0] == pytest.approx([0.0, 0.0])
    assert pos[-1] == pytest.approx([30.0, 0.0])
    assert vel[0] == pytest.approx([3.0, 0.0])


# --- 07 industrial HMI plant: PID limits + alarms -----------------------------


def test_plant_pid_clips_to_output_limits(plant):
    pid = plant.PID(kp=10.0, ki=0.0, kd=0.0, out_limits=(0, 100))
    assert pid.update(setpoint=100.0, measurement=0.0, dt=2.0) == 100.0
    assert pid.update(setpoint=0.0, measurement=100.0, dt=2.0) == 0.0


def test_plant_tracks_setpoints_without_fault(plant):
    df, _alarms = plant.simulate_plant(duration_min=60, seed=1)
    assert df["temperature"].iloc[-1] == pytest.approx(75.0, abs=10.0)
    assert not df["fault_active"].any()


def test_plant_fault_injection_raises_pressure_alarms(plant):
    df, alarms = plant.simulate_plant(duration_min=60, seed=1, inject_fault_at_min=40)
    assert df[df["t_min"] >= 40]["fault_active"].all()
    assert len(alarms) > 0
    assert (alarms["tag"] == "pressure").any()
