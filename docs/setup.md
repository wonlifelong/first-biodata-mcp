# Installation and troubleshooting

Use Python 3.11+ with uv. From a local checkout run `uv sync --locked`. Use `uv run --locked pytest -q` to verify the offline suite. For an installed command use `uv tool install .` and configure the resulting executable directly.

## Client configuration

For hosts supporting mcpServers JSON replace the sample directory with the absolute project path. Forward slashes also work on Windows.

```json
{
  "mcpServers": {
    "biodata": {
      "command": "uv",
      "args": ["--directory", "C:/research/first-biodata-mcp", "run", "--locked", "first-biodata-mcp"]
    }
  }
}
```

For Codex TOML after installation into the project environment

```toml
[mcp_servers.biodata]
command = "C:/research/first-biodata-mcp/.venv/Scripts/first-biodata-mcp.exe"
```

On Unix use the executable in .venv/bin. Restart the host and inspect its tool list. Expect ten tools.

## Optional environment

Set NCBI_EMAIL to your contact address and NCBI_API_KEY to your own key in the server environment. Follow NCBI tool registration guidance before distributing a deployment. Avoid storing secrets in client files or enabling HTTP debug logs. Set BIODATA_CACHE to a writable private SQLite file to reuse public responses for one hour. Expired rows can remain on disk. Stop the service and remove your cache file to clear it.

## Troubleshooting

- Silent terminal — stdio waits for protocol requests. Try the stdio test with `uv run pytest -k stdio`.
- Command missing — use absolute executable paths and restart the host.
- 429 or timeout — respect Retry-After, reduce the page size, avoid concurrent servers and retry later. Configure HTTPS_PROXY for a required institutional proxy.
- Empty results — simplify Entrez syntax, verify ENA search fields and check public release status. An empty query result cannot establish absence.
- Missing groups — inspect original attributes and methods. Do not decode replicate numbers from titles without documentation.
- Oversized metadata — narrow the query. Individual records above the cap need manual inspection at the source.
