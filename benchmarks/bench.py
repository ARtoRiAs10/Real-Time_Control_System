"""Repeatable micro-benchmarks for the 9 core simulators (no network, no Streamlit).

Usage: python benchmarks/bench.py [--repeat N]
Modules are loaded by file path (projects are standalone scripts, not a package).
Reduced durations keep one pass under ~30s while exercising the same hot loops.
"""

import argparse
import importlib.util
import statistics
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "real_time_control_systems"
CORES = {
    "flight_controller": (
        "01_rtos_drone_flight_controller/flight_controller.py",
        lambda m: m.simulate_flight(duration_s=5.0),
    ),
    "motor_control": ("02_fpga_motor_control/motor_control.py", lambda m: m.simulate_motor(duration_s=1.0)),
    "can_diagnostics": ("03_can_bus_diagnostics/can_diagnostics.py", lambda m: m.simulate_drive_cycle(duration_s=30)),
    "arm_ik": ("04_robotic_arm_ik/arm_ik.py", lambda m: m.plan_trajectory(m.PlanarArm3DOF(), (1.5, 0.3), (0.5, 1.2))),
    "grid_balancer": ("05_smart_grid_load_balancing/grid_balancer.py", lambda m: m.simulate_grid(duration_hr=24)),
    "kalman_nav": ("06_auv_uav_navigation_kalman/kalman_nav.py", lambda m: m.simulate_navigation()),
    "plant_simulator": ("07_industrial_hmi_dashboard/plant_simulator.py", lambda m: m.simulate_plant(duration_min=30)),
    "mpc_control": ("08_mpc_predictive_control/mpc_control.py", lambda m: m.simulate_mpc(duration_s=10.0)),
    "bms": ("09_bms_battery_management/bms_simulator.py", lambda m: m.simulate_bms(duration_s=900)),
}


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def bench(fn, repeat):
    fn()  # warmup
    ts = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t0) * 1000)
    return statistics.mean(ts), statistics.median(ts)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeat", type=int, default=20)
    a = ap.parse_args()
    print(f"{'workload':<22} {'mean_ms':>10} {'median_ms':>10} reps={a.repeat}")
    for name, (rel, call) in CORES.items():
        mod = load(name, rel)
        mean, med = bench(lambda c=call, m=mod: c(m), a.repeat)
        print(f"{name:<22} {mean:>10.2f} {med:>10.2f}")
