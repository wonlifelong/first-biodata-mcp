# Scientific limitations

- Reported means an explicit recognized field. Matching ignores case and punctuation in keys. Distinct conflicting values become ambiguous. Blank values and common placeholders become missing. Original values remain available. Review unusual placeholders manually.
- Inference copies a scientific name to species and flags listed FASTQ links. No taxonomic resolution, access test or independent verification is performed. Sample XML enrichment retains tag values, not a complete archival XML document.
- No groups or biological labels are inferred from titles, run counts or generic replicate fields. Labels may restart in each treatment. Confirm randomization, pooling, repeated measures, blocking and the experimental unit with the authors.
- Completeness counts rows. Term matching uses case-insensitive substrings in normalized fields. Confounding checks highlight absent shared factor levels. Partial confounding and interactions can be missed. Review the design matrix before modeling. Separate unknown projects before grouping.
- Review protocol, reference build, quantification, units and covariates across studies. No pooling recommendation or quality score is produced.
- PubMed searches detect indexed mentions. GEO summaries may omit samples or attributes. ENA mirrored accessions may lag. No protected-data login or raw file access is implemented.
- CSV retains one row per input. Formula-like prefixes are escaped. Import as text and inspect before reuse. Manifest sizes refer only to listed compressed FASTQ files. Additional workspace and decompression may require much more storage.
