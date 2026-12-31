<h1 align="center">first-biodata-mcp</h1>
<p align="center">Find public studies, inspect sample metadata, and check the evidence for a comparison.</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-14766e?style=flat-square"></a>
  <a href="pyproject.toml"><img alt="Python 3.11 or newer" src="https://img.shields.io/badge/Python-3.11%2B-316b94?style=flat-square"></a>
  <a href="https://github.com/wonlifelong/first-biodata-mcp/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/wonlifelong/first-biodata-mcp/actions/workflows/ci.yml/badge.svg"></a>
  <a href="src/biodata/server.py"><img alt="MCP over stdio" src="https://img.shields.io/badge/MCP-stdio-315c63?style=flat-square"></a>
</p>

<p align="center">
  <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a>
</p>
<p align="center">
  <a href="#quick-start">Quick start</a> &nbsp;·&nbsp;
  <a href="docs/tools.md">Tool reference</a> &nbsp;·&nbsp;
  <a href="docs/research.md">Oak walkthrough</a> &nbsp;·&nbsp;
  <a href="docs/limitations.md">Scientific limits</a>
</p>

---

> Find public RNA-seq studies of seed germination in *Quercus*. Which treatments have a control and at least three documented biological replicates? Show the sample IDs and flag anything I need to verify before downloading.

A search hit can describe the right species and the wrong tissue. Three sequencing runs can come from one sample. **first-biodata-mcp** connects a Model Context Protocol (MCP) client to six public databases so you can trace a study from its title to individual samples before choosing a comparison.

## Quick start

Install [uv](https://docs.astral.sh/uv/) and use Python 3.11 or newer. Open a terminal in the folder containing `pyproject.toml`. The first command installs the locked dependencies. The second runs the offline tests.

```sh
uv sync --locked
uv run --locked pytest -q
```

**Try a real project.** This read-only NCBI query needs an internet connection. Occasional public searches work without an API key. The CLI uses Chinese status labels.

```sh
uv run --locked python -m biodata bioproject PRJNA690098
```

```text
bioproject 返回记录数 1
   PRJNA690098    Transcriptomic analysis of cork oak tap roots in response to osmotic, heat and combined (heat and osmotic) stress
```

**Screening decision** · The query returned one record. [PRJNA690098](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA690098) studies stress in cork oak tap roots. Exclude it from a seed germination comparison. Keep the accession and reason in your screening log.

## Connect an MCP client

For clients that read `mcpServers` JSON, replace the directory below with the absolute path to your checkout. The client must be able to find `uv`. It starts the server over standard input and output.

```json
{
  "mcpServers": {
    "first-biodata-mcp": {
      "command": "uv",
      "args": ["--directory", "C:/research/first-biodata-mcp", "run", "--locked", "first-biodata-mcp"]
    }
  }
}
```

Restart the client, check for `search_datasets` among the ten tools, then paste the research question above. Your client translates the question into tool calls. [Codex configuration and troubleshooting](docs/setup.md)

## What the tools do

| Task | Tools | Evidence returned |
| --- | --- | --- |
| Discover | `search_datasets` · `find_related_publications` | Study summaries, candidate papers and reported DOIs |
| Trace IDs | `resolve_accessions` · `get_dataset_details` | Matching records and linked identifiers where available |
| Inspect samples | `fetch_sample_metadata` · `summarize_experimental_groups` | Original fields, normalized values and explicit group labels |
| Review design | `check_replicate_metadata` · `assess_dataset_suitability` | Repeated samples, missing labels and possible confounding |
| Prepare files | `export_sample_sheet` · `generate_download_manifest` | CSV text, FASTQ links, known bytes and unknown sizes |

**Implemented** · All ten tools are callable. **Experimental** · Suitability warnings use literal term matches and comparisons of observed metadata. Treat them as prompts for manual review.

## Architecture

```mermaid
flowchart TB
    A["MCP client"] -->|stdio| B["first-biodata-mcp"]
    B --> C["Public queries"]
    C --> D["NCBI Entrez<br/>GEO · SRA · PubMed<br/>BioProject · BioSample"]
    C --> E["ENA<br/>Portal · Browser"]
    C -.-> F[("Optional SQLite cache")]
    B --> G["Local sample checks"]
    G --> H["CSV and file manifest"]
```

Pass each fetched record’s `original` object into the local tools as an element of `rows`. For BioSample search results, use `sample_row`. Keep the retrieval provenance with your export. [Data flow](docs/architecture.md) · [JSON schemas](docs/schemas.json)

## Scientific validation and limits

**Can two runs count as two biological replicates?** In the [synthetic fixture](tests/synthetic.json), both water runs share the same sample. The cold sample has only a technical replicate label. This example runs locally with no database calls.

```sh
uv run --locked python -c "import json,pathlib; from biodata.server import check_replicate_metadata; print(json.dumps(check_replicate_metadata(json.loads(pathlib.Path('tests/synthetic.json').read_text())).data['groups'],ensure_ascii=False))"
```

The check returned this `groups` array. Only the formatting has changed.

```json
[
  {
    "project": null,
    "label": "water",
    "samples": ["DEMO-A"],
    "reported_biological_labels": ["1"]
  },
  {
    "project": null,
    "label": "cold",
    "samples": ["DEMO-B"],
    "reported_biological_labels": []
  }
]
```

The water group has one reported biological label. The empty cold array means the evidence is missing. Neither group establishes independent replication. Water and cold also occur in different batches, so treatment and batch effects cannot be separated in this example.

- **Evidence** · Each normalized field is marked `reported`, `inferred`, `ambiguous` or `missing`. Check source attributes when labels conflict.
- **Coverage** · GEO summaries can omit experimental details. Confirm pooling, treatment allocation and independent units in the paper. Review compatibility before combining studies.
- **Testing** · The [test suite](tests/test_tools.py) checks software behavior, including stdio discovery and invocation. Six live search checks and a live stdio integration test are opt-in. [CI](.github/workflows/ci.yml) runs offline tests on Linux, Windows and macOS with Python 3.11 and 3.14. These checks provide no accuracy estimate for study selection.

[Scientific limitations](docs/limitations.md) · [Testing instructions](CONTRIBUTING.md)

## Privacy and security

Send only public search terms and identifiers. Providers receive the queries you make. Your MCP client may forward conversation content to a model provider. Keep unpublished data and credentials out of prompts.

Sample checks run locally. Optional SQLite caching stores public responses on disk. Treat returned text as untrusted data. File manifests list metadata only. Review access rights, sizes and checksums before initiating a download yourself.

## Roadmap

**Planned** · Evaluate Expression Atlas and plant-specific databases for documented APIs, reuse terms and sample-level coverage before adding adapters.

## First Research

| Related project | When to use it |
| --- | --- |
| [my-first-rnaseq](https://github.com/wonlifelong/my-first-rnaseq) | Reproduce a bulk RNA-seq analysis after checking the sample design. |
| [first-gwas-skill](https://github.com/wonlifelong/first-gwas-skill) | Explore genotype–phenotype association workflows. |

These are independent projects. Choose the workflow that matches your data.

## Contributing and citation

Start with the [contribution guide](CONTRIBUTING.md). Include a synthetic test case for new metadata rules and document the source API for adapter changes.

**Suggested citation** · first-biodata-mcp contributors. *first-biodata-mcp* (version 0.1.1, development snapshot) [software]. MIT. Include the commit or archived copy you used. Cite the original studies and accessions separately, with retrieval dates.

[Changelog](CHANGELOG.md) · [MIT license](LICENSE)
