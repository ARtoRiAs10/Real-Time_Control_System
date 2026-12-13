"""Tests for the growth features: projects 08 (MPC) and 09 (BMS) + unified runner."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent


# --- 08 MPC -------------------------------------------------------------------


def test_mpc_tracks_each_setpoint_segment(mpc):
    df = mpc.simulate_mpc(seed=13)
    for lo, hi, target in [(8, 10, 1.5), (18, 20, 3.0), (28, 30, 2.0)]:
        seg = df[(df.t >= lo) & (df.t < hi)]
        assert seg.x.mean() == pytest.approx(target, abs=0.15)


def test_mpc_respects_input_limit(mpc):
    df = mpc.simulate_mpc(u_max=6.0, seed=13)
    assert df.u.abs().max() <= 6.0 + 1e-9


def test_mpc_respects_soft_position_limit(mpc):
    df = mpc.simulate_mpc(seed=13)
    assert df.x.max() < 4.0  # soft limit in the default scenario


def test_mpc_is_deterministic(mpc):
    a = mpc.simulate_mpc(duration_s=5.0, seed=3)
    b = mpc.simulate_mpc(duration_s=5.0, seed=3)
    pd.testing.assert_frame_equal(a, b)


# --- 09 BMS -------------------------------------------------------------------


def test_bms_soc_and_voltage_bounds(bms):
    df = bms.simulate_bms(seed=21)
    assert df.soc_mean_pct.between(0, 100).all()
    assert df.soc_min_pct.between(0, 100).all()
    assert (df.v_pack > 30).all() and (df.v_pack < 55).all()
    assert np.isfinite(df.temp_c).all()


def test_bms_balancing_narrows_soc_spread(bms):
    bal = bms.simulate_bms(balancing=True, seed=21)
    unbal = bms.simulate_bms(balancing=False, seed=21)
    assert bal.soc_spread_pct.iloc[-1] < unbal.soc_spread_pct.iloc[-1]


def test_bms_degraded_cell_trips_alarms(bms):
    healthy = bms.simulate_bms(inject_fault=False, seed=21)
    faulty = bms.simulate_bms(inject_fault=True, seed=21)
    assert not healthy.alarm_overtemp.any()
    assert faulty.alarm_overtemp.any()
    assert faulty.temp_c.max() > healthy.temp_c.max() + 10
    assert faulty.v_cell_min.min() < healthy.v_cell_min.min()


def test_bms_ocv_curve_monotonic(bms):
    soc = np.linspace(0, 1, 50)
    v = bms.ocv(soc)
    assert np.all(np.diff(v) > -1e-9)
    assert 3.5 < bms.ocv(0.5) < 4.1


# --- unified CLI runner ---------------------------------------------------------


def run_tool(*args):
    return subprocess.run(
        [sys.executable, str(ROOT / "tools" / "run_simulation.py"), *args],
        capture_output=True,
        text=True,
        timeout=180,
        cwd=ROOT,
    )


def test_runner_lists_all_nine_projects():
    r = run_tool("--list")
    assert r.returncode == 0
    for name in [
        "flight_controller",
        "motor_control",
        "can_diagnostics",
        "arm_ik",
        "grid_balancer",
        "kalman_nav",
        "plant_simulator",
        "mpc_control",
        "bms",
    ]:
        assert name in r.stdout


def test_runner_csv_export(tmp_path):
    out = tmp_path / "flight.csv"
    r = run_tool("--project", "flight_controller", "--seed", "42", "--kw", '{"duration_s": 3}', "--output", str(out))
    assert r.returncode == 0, r.stderr
    df = pd.read_csv(out)
    assert len(df) == 150 and "altitude" in df.columns


def test_runner_json_export_with_tuple_result(tmp_path):
    out = tmp_path / "can.json"
    r = run_tool(
        "--project", "can_diagnostics", "--kw", '{"duration_s": 5, "inject_faults": false}', "--output", str(out)
    )
    assert r.returncode == 0, r.stderr
    payload = json.loads(out.read_text())
    assert payload["project"] == "can_diagnostics"
    assert payload["rows"] > 0
    assert payload["extra"] == []  # faults disabled -> empty DTC list in the JSON envelope


def test_runner_rejects_unknown_kwarg():
    r = run_tool("--project", "bms", "--kw", '{"nope": 1}')
    assert r.returncode != 0
