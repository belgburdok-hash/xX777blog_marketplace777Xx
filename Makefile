check:
	uv run ruff check src
	uv run ruff format --check src
	uv run mypy src
	uv run bandit -q -r src/blog -x src/blog/tests.py,src/blog/test_api.py,src/blog/migrations
	uv run radon cc src/blog -s -n C
	uv run pytest -q
