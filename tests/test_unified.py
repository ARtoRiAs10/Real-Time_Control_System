"""Unified multipage app: one entry point serving all 9 dashboards.

Guards the two failure modes specific to multipage mode:
  1. a missing wrapper page for a project, and
  2. shared generic session_state keys leaking one project's DataFrame
     into another project's page when the user navigates the sidebar.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECTS = sorted(p.name for p in (ROOT / "real_time_control_systems").iterdir() if p.is_dir())


def test_unified_entry_and_all_nine_pages_exist():
    assert (ROOT / "streamlit_app.py").is_file()
    pages = sorted((ROOT / "pages").glob("*.py"))
    assert len(pages) == len(PROJECTS) == 9
    page_text = "\n".join(p.read_text() for p in pages)
    for proj in PROJECTS:
        assert proj in page_text


def test_no_generic_df_session_key_remains():
    offenders = []
    for app in (ROOT / "real_time_control_systems").glob("*/streamlit_app.py"):
        if '"df" not in st.session_state' in app.read_text():
            offenders.append(app.parent.name)
    assert offenders == []


def test_session_keys_unique_per_app():
    keys: dict[str, str] = {}
    for app in (ROOT / "real_time_control_systems").glob("*/streamlit_app.py"):
        for key in re.findall(r'"(\w+)" not in st\.session_state', app.read_text()):
            assert key not in keys, f"session key {key!r} shared by {keys[key]} and {app.parent.name}"
            keys[key] = app.parent.name


def test_streamlit_cloud_config_is_headless():
    assert "headless = true" in (ROOT / ".streamlit" / "config.toml").read_text()


def test_render_blueprint_is_single_free_service():
    text = (ROOT / "render.yaml").read_text()
    assert text.count("- type: web") == 1
    assert "plan: free" in text
    assert "streamlit run streamlit_app.py" in text
