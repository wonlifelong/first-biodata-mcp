# Tool reference

[Machine-readable discovery output](schemas.json) includes all input and output schemas. Each result contains ok, data, provenance and nullable error. Check ok first. Invalid parameters can raise an MCP validation error before invocation. Network provenance includes endpoint, public parameters, cache state and retrieval epoch seconds on success. Local provenance includes the installed package version, rule revision, row count, analysis parameters and SHA-256 of ordered rows serialized as compact ASCII JSON with sorted keys. The digest cannot recover upstream provenance. Retain the original retrieval provenance alongside exports.

| Tool | Required inputs | Main data fields |
| --- | --- | --- |
| search_datasets | database (geo, sra, ena, pubmed, bioproject or biosample), query | records, total, next_offset |
| get_dataset_details | accession | database, query_accession, records, next_offset |
| resolve_accessions | accessions, 1–10 IDs | matches capped at five records per ID, duplicates |
| fetch_sample_metadata | accession except PMID | records containing original, normalized, evidence and page-level warnings |
| summarize_experimental_groups | rows | groups, records, warnings, interpretation |
| check_replicate_metadata | rows | groups, per_row, warnings, interpretation |
| assess_dataset_suitability | rows, research_terms (1–20 strings) | groups, missing_or_ambiguous, term_matches_by_row, observed, questions, warnings |
| find_related_publications | accession | records including uid, title, publication_doi and original |
| export_sample_sheet | rows | csv string, row_count |
| generate_download_manifest | rows | files, known_bytes, unknown_sizes, warnings, downloaded=false |

BioProject search yields accession, title, description and original. BioSample search yields accession, title, original and sample_row for analysis. Search by public identifier or Entrez terms. Check the returned accession before joining records.

## Reading the audit fields

- excluded_rows lists one-based input positions withheld from group membership. Empty sample lists preserve disputed labels for review. Ignore them when assessing contrasts. Completeness and term matches still describe every input row.
- Groups use project_accession, falling back to geo_series. A null project signals unknown scope. With several unscoped samples in a group the label list is suppressed. Check evidence on individual records. Never interpret the list length as the number of independent units.
- export_sample_sheet keeps all rows, including disputes. Check warnings and excluded_from_treatment_groups before analysis. The export audits treatment even if a previous analysis grouped by tissue. Carriage returns become line feeds and formula-like values are escaped. Archive original JSON separately.
- The GEO total may exceed accessible references. ENA enrichment requires a matching sample identifier. Where XML provides a unit it is appended to the reported value without conversion.

## Parameters

- Search, details, sample and publication tools accept offset 0–975 and limit 1–25. Defaults are 0 and 10, except sample limit 5. Follow next_offset until null and check truncated. A true flag means the source summary or pagination window is incomplete. Narrow searches beyond offset 975. ENA total is unknown. Sample enrich defaults to true for ENA XML.
- Use uppercase accessions. GEO identifiers query gds and numeric identifiers mean PMIDs. SRR/ERR/DRR, experiment, sample, project and study accessions filter ENA runs. Coverage varies. GEO series are preferred over individual sample IDs. Summary matches are candidates.
- Queries and research terms are 1–500 characters. Entrez accepts fielded terms. ENA requires a read_run expression such as `tax_eq(3702)`.
- rows contains 1–500 nonempty public objects, typically each fetched record's original object. Supply flat fields or an attributes object containing scalar values or lists. Use the [field aliases](../src/biodata/science.py). Do not pass the entire response wrapper. Manifest rows need ENA fastq_ftp and optionally aligned semicolon-separated fastq_bytes and fastq_md5.
- Group, replicate and suitability tools accept group_by with treatment (default), tissue, developmental_stage or control_group. Include a sample_accession and verify the project boundary before interpreting groups.
