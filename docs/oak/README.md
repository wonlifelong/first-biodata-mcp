# PRJNA690098 · Cork oak root RNA-seq

[English homepage](../../README.md) · [中文首页](../../README.zh-CN.md) · [Samples](samples.csv) · [File manifest](manifest.csv)

## What the figure counts · 图中数字的含义

Each dot represents one BioSample accession. Counts below are grouped by the reported month and stage. The two tissue regions are root tips (primary development) and segments below the root collar (secondary development).

每个点代表一个 BioSample 编号。按采集月份和发育阶段分层，分别统计根尖和近根颈根段。零表示该项目快照中没有对应记录。

| Treatment / 处理 | 2018-02 · 根尖 / Tip | 2018-02 · 根段 / Segment | 2019-02 · 根尖 / Tip | 2019-02 · 根段 / Segment |
| --- | ---: | ---: | ---: | ---: |
| Control / 对照 | 3 | 3 | 1 | 1 |
| Heat / 高温 | 0 | 0 | 3 | 3 |
| Osmotic / 渗透胁迫 | 3 | 3 | 0 | 0 |
| Heat + osmotic / 联合胁迫 | 3 | 3 | 0 | 0 |

## Trace the evidence · 如何复核

1. Search [BioProject](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA690098) and [SRA](https://www.ncbi.nlm.nih.gov/sra/?term=PRJNA690098) for PRJNA690098. Compare the set of run IDs with [ENA](https://www.ebi.ac.uk/ena/browser/view/PRJNA690098). The snapshot contains 26 unique runs, experiments and BioSample accessions, one of each per row. The archives can share a submission source.
2. Follow each row’s `sra_url` and `ena_xml`. Compare the SRA title with the ENA treatment, dev_stage, sample_type and replicate attributes. The shorter `treatment_review` labels are editorial groupings. Collection month comes from `collection_date`. Check the XML retrieval time in `retrieved_utc`. Indexes may change.
3. Cross-tabulate by `treatment_review`, `collection_date` and `dev_stage`. Count distinct sample IDs. The chart uses this cross-tabulation, separate from MCP’s default single-field grouping.
4. Join the file manifest by `run`. Each row lists one compressed FASTQ file. The sum of `estimated_bytes` is 29,454,041,168 bytes (29.45 decimal GB). Paths, sizes and MD5 values come from ENA. No read files were downloaded or independently verified.

在 SRA 和 ENA 对照运行编号、实验编号和样本编号。打开样本表中每行的两个来源链接，核对实验标题、处理、发育阶段、样本类型和重复标签。按 `treatment_review`、`collection_date` 和 `dev_stage` 交叉汇总，统计不同样本编号，再按 `run` 关联文件清单。两库可能来自同一次提交。图中处理简称和分层统计是额外整理的结果。

## Interpretation · 解读边界

The study concerns root responses after germination. Within this snapshot, heat alone and osmotic stress alone have no shared collection year. Controls span years, with only one control per region in 2019. Confirm pooling, pairing and assumptions about year effects before any formal analysis.

All 26 metadata records have a generic `replicate` attribute with a biological label. The original MCP export marked the normalized biological replicate field as missing in all 26 rows. The table keeps both. Neither matching labels nor a shared collection month proves independence.

本研究关注萌发后的根系响应。单独高温与单独渗透胁迫没有共同采样年份，对照跨两个年份。26 份样本均报告混样，通用重复字段也都有作者标签。表中保留了程序判定和作者标签，不能据编号认定根区配对或样本池独立。

Metadata snapshot collected with [first-biodata-mcp at 4eb8227](https://github.com/wonlifelong/first-biodata-mcp/tree/4eb8227993646919dcd30326d43477640dfac720). Cite the study and archive accessions when reusing these public records.
