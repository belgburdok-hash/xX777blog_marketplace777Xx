check:
	uv run ruff check src test
	uv run ruff format --check src test
	uv run mypy src
	uv run bandit -q -r src/blog -x src/blog/migrations
	uv run radon cc src/blog -s -n C
	uv run pytest -q
