"""Boot-test every Streamlit dashboard headlessly via streamlit.testing.AppTest.

`streamlit run` + curl /healthz only proves the server starts — it does not
execute the app script. AppTest actually runs each script top-to-bottom with
default widget values and surfaces exceptions, which is the closest CI-safe
equivalent of opening the page. Exits non-zero if any app raises.

Usage: python scripts/boot_test_dashboards.py
"""

import sys
import time
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
APPS = [
    ROOT / "streamlit_app.py",  # unified multipage entry point
    *sorted((ROOT / "pages").glob("*.py")),  # multipage wrappers (exec the project apps)
    *sorted((ROOT / "real_time_control_systems").glob("*/streamlit_app.py")),  # standalone apps
]


def main():
    failures = []
    for app in APPS:
        t0 = time.time()
        at = AppTest.from_file(str(app), default_timeout=120).run()
        errors = [str(e.value) for e in at.exception]
        status = "FAIL" if errors else "OK"
        print(f"{status} {app.relative_to(ROOT)} ({time.time() - t0:.1f}s)")
        for err in errors:
            print(f"     {err}")
            failures.append((app, err))
    print(f"\n{len(APPS) - len({a for a, _ in failures})}/{len(APPS)} dashboards boot cleanly")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
