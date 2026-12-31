# Scientific and software correctness audit

**Baseline** [7051f95](https://github.com/wonlifelong/first-biodata-mcp/tree/7051f95b5ce5609cd7e6cf72b73c56ccbc266066) matched the remote main branch at inspection. All locations below refer to that commit. Source paths are relative to `src/biodata/`. Test names refer to the corrected tree. Each named regression contains the full executable reproducer. Run a single case with `uv run --locked pytest -q -k test_swapped_batches`, substituting its test name.

## Summary

The most consequential failures were misassigned sample attributes, treatment values stripped of their units, and conflicting experimental units retained in comparisons. The checks below demonstrate failure modes with controlled inputs. They do not establish that a particular upstream study is corrupted.

The code implements descriptive metadata checks. No statistical estimation, significance tests, adjusted p-values, model selection, power computations or pooling algorithm were present. Label counts cannot establish biological independence. The compressed-byte total covers unique recognized paths with known sizes. It excludes absent links, unknown sizes and decompression overhead.

## Findings and regression index

For short examples, A and B are fictional samples, P and Q are distinct projects, and R is a fictional run. Give each sample an explicit treatment and biological label unless specified. The last column gives the implemented correction and its regression test.

### P0 · Silent scientific corruption

| Baseline location | Trigger and minimal example | Expected | Observed and impact | Correction and regression |
|---|---|---|---|---|
| adapters.py 63–70, 143–153 | Request SAMN001 and supply XML for SAMN002 or two SAMPLE nodes | Reject an unverified join | Attributes from a different sample could be assigned to the requested run | Require one matching sample and check BioSample root identity. `test_wrong_sample`, `test_biosample_mismatch` |
| adapters.py 70, 152 | Two treatment values of 5 with units mg and g | Preserve distinct doses | Both became 5, collapsing unequal exposures | Retain value and unit together, without conversion. Preserve placeholder status. `test_units`, `test_missing_unit_value` |
| science.py 108–132 | A appears as cold and warm, or as cold label 1 and missing treatment label 2 | Withhold disputed assignments from comparisons | Both groups retained A, or the incomplete row disappeared before consistency checks. A contrast could consist entirely of one specimen | Index all rows first, retain disputed labels with empty membership, report one-based exclusions and preserve source rows. `test_hidden_conflict`, `test_conflicting_treatment`, `test_inconsistent_sample_factors` |

### P1 · Major incorrect results

| Baseline location | Trigger and minimal example | Expected | Observed and impact | Correction and regression |
|---|---|---|---|---|
| server.py 66–70, adapters.py 39, 138–141 | Ask for SRR001, return SRR002, a list containing an error object, or a summary whose UID differs from the lookup key | Reject mismatched detail results | A successful envelope could point to an unrelated record | Check requested field, run list structure and supplied UID. `test_wrong_run`, `test_malformed_ena`, `test_entrez_uid` |
| science.py 6–24, 82–118 | A appears in P and Q, or has two possible run IDs, or is named in an ambiguous sample list | Flag uncertain identity before counting labels | Project partitioning hid collisions and ambiguous IDs resembled absent fields. GEO series context was lost in export | Quarantine conflicts, retain geo_series separately and warn on unknown study boundaries. `test_cross_project_identity`, `test_ambiguous_ids`, `test_linked_conflicts`, `test_unscoped_samples`, `test_geo_scope_retained` |
| science.py 189–212 | P has cold in batch a and warm in b. Q reverses these assignments | Warn within both projects | Pooling factor levels concealed both instances of complete batch separation | Compare eligible rows within scope and warn on absent contrasts. `test_swapped_batches` |
| science.py 37–72 | Biological replicate true, tissue nan, treatment none, fastq_ftp unavailable | Withhold false labels and access claims. Preserve ambiguous treatment text | Boolean became a label, placeholders became values, none disappeared and arbitrary text implied a file | Share missing-value rules, mark none treatment ambiguous and require recognized FASTQ paths. `test_false_metadata`, `test_none_treatment` |
| server.py 121–135, adapters.py 121–125 | GEO declares three samples but lists one. Another source returns one of five requested records | Distinguish missing references and resume after the last returned record | GEO reported one as complete. Short pages skipped records. Offset 975 could emit an invalid next cursor | Compare counts, advance by returned length and signal truncation explicitly. `test_geo_partial`, `test_short_page`, `test_page_cap` |
| science.py 223–247, server.py 210–218 | Pass a BioSample result wrapper into CSV, a normalized wrapper into manifest, or export A with conflicting treatments | Reject wrong shapes or preserve rows with warnings | Blank exports and unchecked conflicting memberships could look usable | Reject wrappers with guidance, attach exclusion indices and warnings while retaining every input. `test_sample_wrapper`, `test_manifest_wrapper`, `test_sheet_conflict_visible` |
| science.py 223–238 | A tissue cell contains leaf, a bare carriage return, then =2+2 | Keep one logical record and escape dangerous prefixes | LF-only writer could emit an unquoted CR and split a row in common readers | Canonicalize CR to LF before CSV quoting. Import as text. `test_csv_cr`, `test_export` |

### P2 · Reproducibility and edge cases

| Baseline location | Trigger and minimal example | Expected | Observed and impact | Correction and regression |
|---|---|---|---|---|
| science.py 158–165 | Search seed in seedling or RNA-Seq in small RNA-Seq | Separate distinct tissue terms and strategies | Substrings and joined fields inflated apparent relevance | Match whole terms per field and strategies exactly. `test_literal_terms` |
| server.py 44–47 | Assess leaf then seed with identical terms | Distinguish inputs and processing parameters | Both returned the same local trace with an unexplained 0.1.0 rule label | Record package version, rule revision, ordered row digest, count and arguments. `test_local_provenance` |
| transport.py 26–37, 61–68 | HTTP 200 containing an error object followed by a valid reply for the same query | Recover on next request | Cached error masked recovery for an hour | Check JSON structure on write and read, bypass XML cache. `test_cache_recovery` |
| transport.py 72–81, server.py 54–62 | HTTP 429 with an invalid Retry-After date | Return safe retry guidance | Parser exception reflected untrusted header text | Convert parse failures into fixed messages. `test_public_error_redaction` |
| tests/test_tools.py 176–211 | Change a published schema or break an accession join while live search remains nonempty | Detect contract drift and verify linked IDs | Existing stdio test exercised one valid tool. Live checks used direct search functions only | Compare all published schemas and exercise all ten tools through the SDK, including a live accession chain. `test_client_contract`, `test_live_client` |

### P3 · Beginner guidance

| Baseline location | Trigger and minimal example | Expected | Observed and impact | Correction and regression |
|---|---|---|---|---|
| __main__.py 33–53 | Preview a multi-run project with no FASTQ paths and a control character in the tissue field | State scope, show warnings and render plain text | First record and zero bytes could look like a project total. Sample values reached the terminal unsanitized | Mark partial previews, distinguish absent links from measured sizes, print warnings and strip nonprinting characters. `test_cli_warning` |

## Verification and remaining limits

- Windows, CPython 3.11.2, locked dependencies. The original offline suite passed 19 tests and skipped six live checks. New failing cases were run before each repair. The science group then passed 29 offline checks and the adapter group passed 40, both excluding the stdio test. Later full runs included stdio.
- The corrected suite passed 60 tests with live access enabled. The seven opt-in tests cover six public searches plus an end-to-end stdio call sequence. The SDK connected to ENA run DRR001165, sample SAMD00009310 and taxonomy 3702. Separate manual probes checked GEO GSE277279 and ENA project PRJDB2206. No reads were downloaded.
- The original assertions remain. Three mocked source responses were updated to carry identifiers needed for verified joins. The new negative cases exercise absent, conflicting and duplicate identities. See [science tests](tests/test_science_audit.py), [adapter tests](tests/test_source_audit.py) and [client and privacy tests](tests/test_boundary_audit.py).
- No hosted CI workflow exists in the baseline. The checks are local. The lock and installed dependencies passed consistency checks. No dependency vulnerability scan, external client matrix or hosted operating-system matrix was run.
- No arbitrary command or download tool was found. Queries and identifiers leave the machine. A configured cache persists public responses. Treat the MCP host, its environment and debug logs as separate trust boundaries. The local digest is a fingerprint, not a substitute for original data, retrieval traces or study methods.
- Exact identifier checks may reject valid alternative identifiers. Resolve those explicitly with the provider. Quarantining repeated measures is conservative. Unknown-project records still need manual separation. Changes in public search order and omitted source metadata can affect coverage. No completeness guarantee follows from a successful request.

- A second environment installed the built wheel with hash-checked dependencies. All 53 offline tests passed and seven network tests were skipped. Ruff lint, formatting and wheel build passed.
