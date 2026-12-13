"""Multipage wrapper: executes the standalone 06_auv_uav_navigation_kalman dashboard unchanged."""

import runpy
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent / "real_time_control_systems" / "06_auv_uav_navigation_kalman"
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

runpy.run_path(str(PROJECT_DIR / "streamlit_app.py"), run_name="__main__")
