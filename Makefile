.PHONY: test lint format bench smoke list clean boot typecheck

test:
	python3 -m pytest -q --cov=real_time_control_systems --cov-report=term

lint:
	ruff check .
	ruff format --check .

typecheck:
	mypy real_time_control_systems tools benchmarks scripts tests

boot:
	python3 scripts/boot_test_dashboards.py

format:
	ruff format .

bench:
	python3 benchmarks/bench.py --repeat 20

smoke:
	@for f in real_time_control_systems/*/streamlit_app.py; do :; done
	@for core in $$(find real_time_control_systems -name "*.py" ! -name "streamlit_app.py" | sort); do \
		echo "== $$core"; python3 "$$core" > /dev/null || exit 1; done
	@echo "all core CLIs OK"

list:
	@python3 tools/run_simulation.py --list

dashboards:
	@echo "streamlit run streamlit_app.py  # unified: all 9 dashboards, one URL"
	@for app in $$(find real_time_control_systems -name "streamlit_app.py" | sort); do \
		echo "streamlit run $$app"; done

clean:
	find . -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null; rm -rf .pytest_cache .ruff_cache .coverage htmlcov
