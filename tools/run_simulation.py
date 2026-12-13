"""Unified CLI runner for all portfolio simulators.

Previously each core had to be run from its own folder with its defaults.
This runner loads any project core by name, applies a seed and/or extra
keyword arguments, and exports the resulting log as CSV or JSON:

    python tools/run_simulation.py --list
    python tools/run_simulation.py --project flight_controller --seed 42 --output flight.csv
    python tools/run_simulation.py --project bms --output bms.json --kw '{"inject_fault": true}'
    python tools/run_simulation.py --project can_diagnostics --format json --output can.json

Exit codes: 0 success, 2 usage/lookup errors (argparse convention).
"""

import argparse
import importlib.util
import inspect
import json
import sys
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent / "real_time_control_systems"
PROJECTS = {
    "flight_controller": ("01_rtos_drone_flight_controller/flight_controller.py", "simulate_flight"),
    "motor_control": ("02_fpga_motor_control/motor_control.py", "simulate_motor"),
    "can_diagnostics": ("03_can_bus_diagnostics/can_diagnostics.py", "simulate_drive_cycle"),
    "arm_ik": ("04_robotic_arm_ik/arm_ik.py", None),  # entry point built below
    "grid_balancer": ("05_smart_grid_load_balancing/grid_balancer.py", "simulate_grid"),
    "kalman_nav": ("06_auv_uav_navigation_kalman/kalman_nav.py", "simulate_navigation"),
    "plant_simulator": ("07_industrial_hmi_dashboard/plant_simulator.py", "simulate_plant"),
    "mpc_control": ("08_mpc_predictive_control/mpc_control.py", "simulate_mpc"),
    "bms": ("09_bms_battery_management/bms_simulator.py", "simulate_bms"),
}


def load_module(name):
    rel, _ = PROJECTS[name]
    spec = importlib.util.spec_from_file_location(f"rtcs_{name}", BASE / rel)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build_call(mod, name, seed, extra_kw):
    """Return a zero-arg callable invoking the project's simulation entry point."""
    _, func_name = PROJECTS[name]
    if func_name is None:  # arm_ik: entry point is plan_trajectory(arm, start, end)

        def call_arm():
            return mod.plan_trajectory(mod.PlanarArm3DOF(), (1.5, 0.3), (0.5, 1.2))

        return call_arm
    fn = getattr(mod, func_name)
    params = inspect.signature(fn).parameters
    kw = dict(extra_kw)
    if seed is not None and "seed" in params:
        kw.setdefault("seed", seed)
    unknown = set(kw) - set(params)
    if unknown:
        raise SystemExit(f"error: {func_name}() has no parameter(s) {sorted(unknown)}")
    return lambda: fn(**kw)


def normalise(result):
    """Simulation returns a DataFrame or a (DataFrame, extra) tuple."""
    if isinstance(result, tuple):
        df, extra = result
        meta = extra.to_dict(orient="records") if isinstance(extra, pd.DataFrame) else extra
        return df, meta
    return result, None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="list available projects and exit")
    ap.add_argument("--project", choices=sorted(PROJECTS), help="project key (see --list)")
    ap.add_argument("--seed", type=int, default=None, help="override the simulator seed")
    ap.add_argument("--kw", default="{}", help="extra kwargs as JSON, e.g. '{\"duration_s\": 5}'")
    ap.add_argument(
        "--format",
        choices=["csv", "json"],
        default=None,
        help="output format (default: from --output suffix, else csv)",
    )
    ap.add_argument("--output", default=None, help="output file (default: stdout summary only)")
    args = ap.parse_args(argv)

    if args.list:
        for name, (rel, fn) in PROJECTS.items():
            print(f"{name:<20} {rel}  ({fn or 'plan_trajectory'})")
        return 0
    if not args.project:
        ap.error("--project is required (or use --list)")

    try:
        extra_kw = json.loads(args.kw)
    except json.JSONDecodeError as e:
        raise SystemExit(f"error: --kw is not valid JSON: {e}") from e

    mod = load_module(args.project)
    df, meta = normalise(build_call(mod, args.project, args.seed, extra_kw)())

    fmt = args.format or (
        ("json" if args.output and args.output.endswith(".json") else "csv") if args.output else "csv"
    )
    if args.output:
        if fmt == "json":
            payload = {
                "project": args.project,
                "seed": args.seed,
                "extra_kwargs": extra_kw,
                "rows": len(df),
                "extra": meta,
                "data": df.to_dict(orient="records"),
            }
            Path(args.output).write_text(json.dumps(payload), encoding="utf-8")
        else:
            df.to_csv(args.output, index=False)
    print(
        f"{args.project}: {len(df)} rows x {len(df.columns)} cols"
        + (f" -> {args.output} ({fmt})" if args.output else " (no --output; summary only)")
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
