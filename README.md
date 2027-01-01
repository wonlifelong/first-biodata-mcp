<h1 align="center">first-biodata-mcp</h1>
<p align="center">Ask which samples you can compare before downloading the reads.</p>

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

**first-biodata-mcp** connects your MCP client to GEO, SRA, ENA, BioProject, BioSample and PubMed. Start with a question and follow the evidence down to individual samples.

## Would you download 29.45 GB for this comparison?

> Can I compare heat and osmotic stress in cork oak roots? Check the collection dates, root regions and controls in PRJNA690098. Show me the sample IDs before downloading anything.

The [public study](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA690098) looks balanced at first glance. There are **six samples per stress treatment**. Split them by collection date and a problem appears.

[![Cork oak samples by root region. All six heat samples were collected in February 2019. All six osmotic and six combined-stress samples were collected in February 2018.](docs/oak/design.svg)](docs/oak/samples.csv)

**The direct comparison mixes treatment and year.** In 2019, each root region has three heat samples and just one control. Check the experimental design and pooling before choosing a contrast. Collection date alone cannot identify a sequencing batch.

[Inspect all 26 samples](docs/oak/samples.csv) · [View the FASTQ manifest](docs/oak/manifest.csv) · [How we checked the records](docs/oak/README.md)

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

**Inspect one sample.** Run the command below to retrieve the public ENA record. Selected lines from the actual output follow. The CLI uses 待核实 for fields that need review.

```sh
uv run --locked python -m biodata sample SRR13518922
```

```text
scientific_name Quercus suber reported
tissue Root reported
developmental_stage Secondary development reported
biological_replicate 待核实 missing
sample_accession SAMN17234775 reported
run_accession SRR13518922 reported
```

**Why does the replicate look missing?** [ENA sample SAMN17234775](https://www.ebi.ac.uk/ena/browser/api/xml/SAMN17234775) says `biological replicate 3` under the generic key `replicate`. The [SRA title](https://www.ncbi.nlm.nih.gov/sra/SRX9929995) agrees. The server leaves the normalized field empty because the key alone does not specify the replicate type. The linked table keeps both values.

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

The case above uses a snapshot of public metadata. We matched 26 SRA runs to 26 ENA records by accession. The manifest lists 26 compressed FASTQ files totaling 29,454,041,168 bytes. We did not download the reads.

**What required review?** The server retrieved the records and generated the manifest. We checked the treatment labels against SRA titles and grouped samples by collection month and root region for the figure. Each sample pools material from 4–5 acorns. The 26 records alone cannot establish how many independent experimental units were used.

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
