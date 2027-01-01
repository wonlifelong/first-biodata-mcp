<h1 align="center">first-biodata-mcp</h1>
<p align="center">先看哪些样本能比较，再决定要不要下载测序数据。</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-14766e?style=flat-square"></a>
  <a href="pyproject.toml"><img alt="Python 3.11 or newer" src="https://img.shields.io/badge/Python-3.11%2B-316b94?style=flat-square"></a>
  <a href="https://github.com/wonlifelong/first-biodata-mcp/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/wonlifelong/first-biodata-mcp/actions/workflows/ci.yml/badge.svg"></a>
  <a href="src/biodata/server.py"><img alt="MCP over stdio" src="https://img.shields.io/badge/MCP-stdio-315c63?style=flat-square"></a>
</p>

<p align="center">
  <a href="README.md">English</a> · <strong>简体中文</strong>
</p>
<p align="center">
  <a href="#快速开始">快速开始</a> &nbsp;·&nbsp;
  <a href="docs/tools.md">工具参考</a> &nbsp;·&nbsp;
  <a href="docs/quickstart.zh-CN.md">新手教程</a> &nbsp;·&nbsp;
  <a href="docs/limitations.md">科学局限</a>
</p>

**first-biodata-mcp** 让你的 MCP 客户端连接 GEO、SRA、ENA、BioProject、BioSample 和 PubMed。从一个研究问题出发，沿着项目编号查到每一份样本。

## 为了这次比较，值得下载 29.45 GB 吗？

> 我想比较栓皮栎根系对高温和渗透胁迫的响应。请查一下 PRJNA690098 的采样时间、根区和对照组，列出样本编号，先不要下载测序文件。

[这个公开项目](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA690098)的三个胁迫组**每组都有 6 份样本**。看起来很均衡，按采样时间拆开，问题就出现了。

[![栓皮栎样本分布。高温组 6 份样本均采于 2019 年 2 月，渗透胁迫组和联合胁迫组各 6 份均采于 2018 年 2 月。](docs/oak/design.zh-CN.svg)](docs/oak/samples.csv)

**直接比较高温组与渗透胁迫组，会把处理差异和年份差异混在一起。** 单看 2019 年，每个根区有 3 份高温样本，却只有 1 份同期对照。确定比较方案前，还要核对实验设计和混样方式。采样年月本身无法说明测序批次。

[逐条核对 26 份样本](docs/oak/samples.csv) · [查看 FASTQ 文件清单](docs/oak/manifest.csv) · [查看数据来源与核查方法](docs/oak/README.md)

## 快速开始

安装 [uv](https://docs.astral.sh/uv/)，使用 Python 3.11 或更高版本。在包含 `pyproject.toml` 的项目目录打开终端。第一行安装锁定版本的依赖，第二行运行离线测试。

```sh
uv sync --locked
uv run --locked pytest -q
```

**试查一个真实项目。** 这条命令需要联网，只读取 NCBI 公开信息。个人低频检索无需申请 API 密钥。

```sh
uv run --locked python -m biodata bioproject PRJNA690098
```

```text
bioproject 返回记录数 1
   PRJNA690098    Transcriptomic analysis of cork oak tap roots in response to osmotic, heat and combined (heat and osmotic) stress
```

**再查一份样本。** 运行下面的命令读取 ENA 记录。以下摘录保留了命令行的实际输出。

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

**为什么生物学重复显示“待核实”？** 打开 [ENA 样本 SAMN17234775](https://www.ebi.ac.uk/ena/browser/api/xml/SAMN17234775)，会看到作者在通用字段 `replicate` 下写了 `biological replicate 3`，[SRA 实验标题](https://www.ncbi.nlm.nih.gov/sra/SRX9929995)也有相同记录。仅凭字段名无法区分生物学重复和技术重复，因此程序将标准化字段留空。上面的样本表同时保留了作者原文和程序判定。

## 连接 MCP 客户端

如果客户端支持 `mcpServers` 格式，请把示例路径替换为项目的绝对路径。确保客户端能找到 `uv`。客户端会自动启动服务，通过标准输入输出通信。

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

重启客户端，在十个工具中找到 `search_datasets`，再粘贴页首的研究问题。客户端负责把自然语言转换成工具调用。参阅 [Codex 配置与故障排查](docs/setup.md)。

## 工具与功能

| 任务 | 工具 | 返回内容 |
| --- | --- | --- |
| 检索 | `search_datasets` · `find_related_publications` | 项目摘要、候选论文和已报告的 DOI |
| 追踪编号 | `resolve_accessions` · `get_dataset_details` | 匹配记录及来源提供的关联编号 |
| 核对样本 | `fetch_sample_metadata` · `summarize_experimental_groups` | 原始字段、标准化结果与明确报告的分组 |
| 审查设计 | `check_replicate_metadata` · `assess_dataset_suitability` | 重复样本、缺失标签与潜在混杂 |
| 整理文件 | `export_sample_sheet` · `generate_download_manifest` | CSV 文本、FASTQ 链接、已知字节数与大小未知的文件数 |

**已实现** · 十个工具均可调用。**实验性功能** · 适用性检查按字面匹配关键词并比较已记录的因素水平。请结合论文方法逐项复核警告。

## 架构

```mermaid
flowchart TB
    A["MCP 客户端"] -->|stdio| B["first-biodata-mcp"]
    B --> C["公开查询"]
    C --> D["NCBI Entrez<br/>GEO · SRA · PubMed<br/>BioProject · BioSample"]
    C --> E["ENA<br/>Portal · Browser"]
    C -.-> F[("可选 SQLite 缓存")]
    B --> G["本地样本核查"]
    G --> H["CSV 与文件清单"]
```

将每条样本记录的 `original` 对象放入本地工具的 `rows` 数组。BioSample 检索结果使用 `sample_row`。导出时一并保存查询来源。[数据流程](docs/architecture.md) · [JSON 参数定义](docs/schemas.json)

## 科学验证与局限

上面的案例来自公开数据库快照。26 个 SRA 运行编号均与 ENA 记录匹配。清单中 26 个压缩 FASTQ 文件合计 29,454,041,168 字节。核查过程中没有下载测序文件。

**哪些环节需要额外核查？** 服务负责读取样本记录、生成文件清单。我们另行对照 SRA 实验标题整理处理名称，按采样年月和根区汇总绘图。每份样本混合了 4–5 颗橡子的材料，仅凭 26 个样本编号无法确定独立实验单位的数量。

- **字段证据** · 标准化字段分为直接报告 `reported`、规则推断 `inferred`、存在歧义 `ambiguous` 和缺失 `missing`。遇到冲突请回查原始属性。
- **数据覆盖** · GEO 摘要可能缺少实验细节。请阅读论文方法，核实混样方式、处理分配和独立实验单位。跨研究合并前需要另行评估兼容性。
- **软件验证** · [测试套件](tests/test_tools.py)覆盖 stdio 工具发现与调用等行为。六项联网检索测试和一项 stdio 联网集成测试需主动开启。[CI](.github/workflows/ci.yml) 在 Linux、Windows 和 macOS 上使用 Python 3.11 和 3.14 运行离线测试。软件测试结果无法衡量研究筛选的准确率。

[科学局限](docs/limitations.md) · [测试说明](CONTRIBUTING.md)

## 隐私与安全

仅提交公开检索词和编号。数据库会收到相应查询，MCP 客户端也可能将对话发送给模型提供方。请勿在提示词中放入未发表数据或密钥。

样本检查在本地运行。可选的 SQLite 缓存会把公开响应保存在磁盘上。外部文本只作为数据处理，切勿执行其中的指令。文件清单仅包含元数据。自行下载前请核实访问权限、文件大小和校验值。

## 开发计划

**计划中** · 评估 Expression Atlas 和植物专用数据库的接口文档、再利用条款及样本信息覆盖范围，再决定接入哪些数据源。

## First Research 系列

| 相关项目 | 适用场景 |
| --- | --- |
| [my-first-rnaseq](https://github.com/wonlifelong/my-first-rnaseq) | 核实样本设计后，复现 bulk RNA-seq 分析。 |
| [first-gwas-skill](https://github.com/wonlifelong/first-gwas-skill) | 学习基因型与表型的关联分析流程。 |

两个项目独立维护，请根据数据类型选择工作流程。

## 参与贡献与引用

请先阅读[贡献指南](CONTRIBUTING.md)。新增元数据规则时请附模拟测试，修改适配器时请注明对应的官方接口文档。

**建议引用格式** · first-biodata-mcp contributors. *first-biodata-mcp* (version 0.1.1, development snapshot) [software]. MIT. 请补充实际使用的提交编号或存档信息，并单独引用原始论文、数据集编号和检索日期。

[更新记录](CHANGELOG.md) · [MIT 许可证](LICENSE)
