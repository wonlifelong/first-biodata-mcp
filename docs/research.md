# A first oak germination search

Ask your MCP client to find public Quercus germination RNA-seq studies and list evidence for treatment and biological replication. Keep a query log and follow each page before making study-level claims.

1. Call search_datasets with `{"database":"geo","query":"Quercus AND germination AND GSE[ETYP]"}`. Broaden germination to seed if needed. A real broad-query hit, [GSE277279](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE277279), concerns seedling defense priming. Its title alone does not establish germination sampling.
2. Try `{"database":"sra","query":"Quercus AND (germination OR acorn) AND RNA-Seq"}`. Inspect links in the original summaries. Pass reported study and run IDs to resolve_accessions. Use get_dataset_details to review candidate records. If no appropriate records appear, document the gap.
3. Call fetch_sample_metadata on a verified project or run. Collect each records[i].original across pages. If truncated is true, mark the study incomplete. Inspect excluded_rows and warnings before drawing conclusions. Review the attributes for tissue, stage, treatments and experimental units. Check linked PMIDs from GEO with find_related_publications. Accession mention searches can miss papers. Verify methods manually.
4. Give those objects as rows to summarize_experimental_groups and check_replicate_metadata. Call assess_dataset_suitability with the same rows and research_terms set to ["Quercus","seed","germination","RNA-Seq"]. Check for batch separation, pooled tissues and repeated measurements.
5. Call export_sample_sheet with the reviewed rows. Save data.csv as UTF-8 text and import accession columns as text. Keep the original JSON and provenance. For ENA rows use generate_download_manifest. Check unknown_sizes before budgeting disk space. No transfer is started.

## Offline exercise

[These three synthetic rows](../tests/synthetic.json) use fictional identifiers and a fictional organism label. Never submit them to public databases. From the project root run

```sh
uv run python -c "import json,pathlib,biodata.server as s; rows=json.loads(pathlib.Path('tests/synthetic.json').read_text()); print(s.check_replicate_metadata(rows).data); print(s.export_sample_sheet(rows).data['csv'])"
```

DEMO-A has two runs but only one reported biological label. DEMO-B has only a technical label. Water and cold occur in different batches. Hold the comparison pending clarification. Neither the run count nor the row count establishes sample size.
