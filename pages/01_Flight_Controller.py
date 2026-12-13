"""Multipage wrapper: executes the standalone 01_rtos_drone_flight_controller dashboard unchanged."""

import runpy
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent / "real_time_control_systems" / "01_rtos_drone_flight_controller"
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

runpy.run_path(str(PROJECT_DIR / "streamlit_app.py"), run_name="__main__")
