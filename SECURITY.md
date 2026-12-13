# Security

This is a local simulation/teaching portfolio: no network calls in the core
simulators, no secrets, no user data, no authentication surface.

- Dependencies are pinned by range in each project's `requirements.txt` (and the root `requirements.txt`); upgrade promptly when advisories land (`pip-audit -r requirements.txt`).
- Streamlit dashboards bind to localhost by default — do not expose them publicly without adding authentication; treat all simulation inputs as local-only.
- Report vulnerabilities by opening a private security advisory on GitHub.
