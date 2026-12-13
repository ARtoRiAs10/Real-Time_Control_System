# Contributing

```bash
pip install -r requirements-dev.txt
pre-commit install          # optional: ruff lint+format on commit
ruff check . && ruff format --check . && mypy real_time_control_systems tools benchmarks scripts tests && python scripts/boot_test_dashboards.py
python -m pytest -q --cov=real_time_control_systems
python benchmarks/bench.py --repeat 20
```

- Keep each project self-contained: core logic runnable as `python3 <core>.py`, no cross-project imports.
- Simulations must stay seeded/deterministic — add tests asserting determinism for new simulators.
- Run the full test suite and update BENCHMARKS.md if you change a hot loop.
