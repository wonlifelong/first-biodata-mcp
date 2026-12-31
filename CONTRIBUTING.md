# Contributing

Use Python 3.11+ and uv. Run these checks before opening a pull request.

```sh
uv sync --locked
uv run ruff format --check
uv run ruff check
uv run pytest -q
```

Use synthetic fixtures for regression tests. To exercise public search explicitly, set BIODATA_LIVE=1 in your environment and run `uv run pytest -m live`. On PowerShell use `$env:BIODATA_LIVE="1"`. Unset it afterwards. Avoid live queries in routine CI.

Document API terms, rate limits and sample-level evidence for new adapters. Keep original values, describe inference rules, and test missing and ambiguous fields. Regenerate docs/schemas.json from server.list_tools when schemas change. Never commit credentials, cache files or unpublished data.

The [CI workflow](.github/workflows/ci.yml) runs on pull requests to main and pushes to main. It checks the lock, installed dependencies, Ruff, offline tests (including MCP stdio) and wheel builds on Linux, macOS and Windows. To reproduce the test selection run `uv run --locked pytest -q -m "not live"`.
