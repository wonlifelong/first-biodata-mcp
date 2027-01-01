# Live plant metadata integration audit — 2027-01-01

Baseline local source: f8a64e8; installed MCP server exercised through its public tool interface. Public metadata only. No FASTQ, SRA or other sequencing files were downloaded; listed bytes and hashes are archive metadata, not verified file contents.

## API results

All six archives returned HTTP 200 on successful live probes. The initial SRA query `Arabidopsis thaliana[Organism] AND GSE268259` was rejected by Entrez; querying by BioProject accession succeeded.

| Database | Query / scope | Observation |
|---|---|---|
| GEO | GSE268259[ACCN] | 20 search hits; exact GSE plus GPL and other records. Exact details failed for limit 2 despite exact first record. Adding `AND gse[ETYP]` gave 1 exact record with 18 GSMs. |
| SRA | PRJNA1115895; PRJNA690098 | 18 and 26 experiments, respectively, with run/sample links. |
| ENA | project read_run searches and sample XML | 36 returned rows across two pages for Arabidopsis, 29 unique runs; 26/26 unique for oak. |
| BioProject | PRJNA1115895 | One exact project record. |
| BioSample | SAMN41516809; SAMN17234789 | Exact accession and SRA secondary identifier; Arabidopsis also had GEO cross-reference. |
| PubMed | 10.1186/s12870-025-06703-7; 40457237; PRJNA690098 | DOI and PMID resolve to the same article; oak accession search yielded no candidates. |

## Case 1 — Arabidopsis chloroplast stress

Sources: [GEO](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE268259), [SRA](https://www.ncbi.nlm.nih.gov/sra/?term=PRJNA1115895), [ENA](https://www.ebi.ac.uk/ena/browser/view/PRJNA1115895), [BioSample](https://www.ncbi.nlm.nih.gov/biosample/SAMN41516809), [article](https://pubmed.ncbi.nlm.nih.gov/40457237/).

- GEO lists 18 distinct GSMs; SRA lists 18 experiments, each with two runs (36 distinct run IDs). GSM title/library name, SRA experiment, BioSample and run agree for the example GSM8288848 → SRX24676041 → SAMN41516809 (SRS21410762) → SRR29154885 and SRR29154886.
- All 36 returned ENA rows (including duplicates) joined SRA on the run, experiment and primary sample accession. Coverage of unique expected SRA runs was 29/36 (80.6%); 18/18 distinct BioSamples were represented. Seven runs were duplicated across pages and seven expected runs were absent: SRR29154887, SRR29154889, SRR29154893, SRR29154895, SRR29154900, SRR29154912, SRR29154915. Pages were offset 0 limit 18 and offset 18 limit 25. The second page reported no next offset. Separate bounded searches returned a different order.
- SRA library construction metadata describes biological triplicates, each pooled from three plants. Six genotype × light cells have three distinct samples each: wild type (Col-0), fc2-1, and fc2-1 pub4-6, each under constant light and cycling light. Two runs per experiment are repeated sequencing records; the source does not establish the precise technical subdivision. Do not count 36 runs or nine pooled plants per cell as independent samples.
- The MCP repeated-run audit correctly warns about duplicate runs and repeated samples. It groups only the two light treatments (nine samples each); genotype is not a grouping or confounding factor and no biological replicate field is populated. Collection date and geo location are explicitly missing in sampled XML. The GEO title is useful for supplied replicate labels but GEO-to-ENA joins require explicit cross-reference.
- Manifest deduplicates repeated paths (29 files, 8,906,342,130 compressed bytes), but emits no warning about seven absent runs because it sees only the supplied rows. It is an incomplete inventory.

## Case 2 — Cork oak root stress

Sources: [BioProject](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA690098), [SRA](https://www.ncbi.nlm.nih.gov/sra/?term=PRJNA690098), [ENA](https://www.ebi.ac.uk/ena/browser/view/PRJNA690098), [BioSample](https://www.ncbi.nlm.nih.gov/biosample/SAMN17234789). See also [prior snapshot](oak/README.md).

- Re-fetched 26 SRA experiments (25 + 1) and 26 ENA runs (25 + 1). All 26 run, experiment and BioSample triples match, and all are unique. Coverage 26/26 for each identifier class against SRA.
- Example SRR13518931 → SRX9929986 → SAMN17234789 / SRS8105461. BioSample confirms the latter identifiers and ENA XML gives pooled 4–5 acorns, root tip, February 2018, biological replicate 1 and combined heat/osmotic treatment.
- Explicit treatment grouping produced 8 control, 6 heat, 6 osmotic and 6 combined samples. Manual cross-tabulation of collection month and developmental stage (counts are unique BioSamples):

| Treatment | 2018 root tip | 2018 root segment | 2019 root tip | 2019 root segment |
|---|---:|---:|---:|---:|
| Control | 3 | 3 | 1 | 1 |
| Heat | 0 | 0 | 3 | 3 |
| Osmotic | 3 | 3 | 0 | 0 |
| Combined | 3 | 3 | 0 | 0 |

- Heat and osmotic groups have no shared collection year; control is imbalanced across years. Assess warns on missing batch and control_group but does not test collection_date, despite the field being present. Year is a potential confounder; plant-pool independence and pairing require study-level evidence.
- All 26 XML records use generic replicate with explicit biological replicate 1–4 values; normalized biological replicate was missing in 26/26. Technical label absence should remain unknown. Each sample is a pool and a sample accession does not prove independence.
- Manifest has 26 distinct files and 29,454,041,168 known compressed bytes, exactly matching the previously documented snapshot.

## Missing FASTQ metadata test

ENA Arabidopsis WGS results DRR001194 and DRR001198 were used to check the manifest boundary. DRR001194 reports two FASTQs, two MD5s and total 12,572,701,885 bytes. DRR001198 has empty FASTQ path, size and MD5. MCP returned two files, the correct sum, a missing/unrecognized path warning, and downloaded=false. unknown_sizes=0 is a count of listed files with unknown size; it excludes omitted files and cannot be read as full archive completeness.

## Findings and next steps

| Priority | Finding | Recommended correction / acceptance |
|---|---|---|
| P1 | ENA prefix pagination assumes stable ordering; 7/36 expected runs omitted in case 1. | Establish stable run-level pagination or a single bounded project inventory, reject duplicates, expose incomplete status, and verify complete run sets against SRA. Do not silently slice differently ordered responses. |
| P1 | GEO exact resolution rejects valid series when Entrez returns related records. | Scope GSE resolution to the series entry type and retain exact accession check. Add real GSE268259 case. |
| P1 | Study confounding missed for genotype and collection year. | Expose additional reported factors and stratified cross-tabs without claiming causation or automatic suitability. |
| P2 | Explicit biological labels in generic replicate attribute lost. | Recognize only explicit biological/technical wording, retain original evidence, keep ambiguous labels unresolved. |
| P2 | Sample and file coverage is not propagated to downstream manifest. | Carry expected and observed unique run counts and mark partial inventories. |
| P2 | Publication accession text search has false negatives. | Follow archive-linked PMID where present and distinguish candidate searches from confirmed references. |

Cross-archive agreement is a comparison of linked submission metadata, not independent verification of experimental observations. This is two complete study-level reviews plus a file-boundary example, not a population-wide accuracy estimate. ENA order can change; public index contents and file availability can drift. No biological independence, pairing, read integrity, file access, or exhaustive publication discovery is established by these tests.

## Reproduction

Call `search_datasets` with the queries above and limit 25, following next_offset. For ENA sample metadata call `fetch_sample_metadata` with the project, enrich=true and the page sizes specified above. Pass each record's original object into `check_replicate_metadata`, `summarize_experimental_groups`, `assess_dataset_suitability` and `generate_download_manifest`. Compare unique run/experiment/sample triples to SRA links and BioSample XML identifiers, then cross-tabulate the raw attributes. Record retrieval timestamp and endpoint provenance for every run. Never follow FASTQ URLs automatically.
