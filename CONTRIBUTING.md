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
