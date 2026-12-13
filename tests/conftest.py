"""Load the 7 standalone project cores by file path.

Each project folder is a self-contained script (not an installable package),
so tests import the core module directly from its folder — the same way its
Streamlit app does (`from flight_controller import ...`).
"""

import importlib.util
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parent.parent / "real_time_control_systems"
MODULES = {
    "flight": "01_rtos_drone_flight_controller/flight_controller.py",
    "motor": "02_fpga_motor_control/motor_control.py",
    "can": "03_can_bus_diagnostics/can_diagnostics.py",
    "arm": "04_robotic_arm_ik/arm_ik.py",
    "grid": "05_smart_grid_load_balancing/grid_balancer.py",
    "kalman": "06_auv_uav_navigation_kalman/kalman_nav.py",
    "plant": "07_industrial_hmi_dashboard/plant_simulator.py",
    "mpc": "08_mpc_predictive_control/mpc_control.py",
    "bms": "09_bms_battery_management/bms_simulator.py",
}


def load(name):
    spec = importlib.util.spec_from_file_location(name, BASE / MODULES[name])
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="session")
def flight():
    return load("flight")


@pytest.fixture(scope="session")
def motor():
    return load("motor")


@pytest.fixture(scope="session")
def can():
    return load("can")


@pytest.fixture(scope="session")
def arm():
    return load("arm")


@pytest.fixture(scope="session")
def grid():
    return load("grid")


@pytest.fixture(scope="session")
def kalman():
    return load("kalman")


@pytest.fixture(scope="session")
def plant():
    return load("plant")


@pytest.fixture(scope="session")
def mpc():
    return load("mpc")


@pytest.fixture(scope="session")
def bms():
    return load("bms")
