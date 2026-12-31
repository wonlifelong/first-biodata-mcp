# 第一次检索公开生物数据

## 先跑通连接

本机的项目已装好依赖。Windows 用户可以双击根目录下的 `start.cmd`，或在项目文件夹地址栏输入 `powershell` 后按回车，执行下面的命令。换电脑时先安装 [uv](https://docs.astral.sh/uv/)，解压源码并运行 `uv sync --locked`。

```powershell
uv run --locked python -m biodata
```

程序用拟南芥检查六个数据库，显示各自返回的第一条记录。看到“返回记录数 1”说明该次查询成功。0 表示没有匹配项。“请求失败”时请检查网络、代理和服务状态。只读取公开元数据，不下载测序文件。

## 按任务选择数据库

每次复制一行运行。命令行只列出前三条，完整分页和 CSV 导出使用 MCP 工具。下方查询是示范，可能返回零条。

| 我想知道什么 | 命令 |
|---|---|
| 哪些论文讨论栎属种子萌发 | `uv run python -m biodata pubmed "Quercus AND germination"` |
| 有哪些表达研究 | `uv run python -m biodata geo "Quercus AND germination AND GSE[ETYP]"` |
| 哪些测序实验涉及萌发 | `uv run python -m biodata sra "Quercus AND germination AND RNA-Seq"` |
| 项目的实际研究对象 | `uv run python -m biodata bioproject PRJNA1506078` |
| 样本所属物种与样本编号 | `uv run python -m biodata biosample "Quercus[Organism] AND seed"` |
| 已知运行编号有哪些文件 | `uv run python -m biodata ena 'run_accession="DRR001165"'` |

实测上述 SRA 检索时，前三条来自 PRJNA690098。它们是栓皮栎根组织热胁迫样本。即使标题写明了生物学重复，组织和处理也不符合种子萌发问题。可用 `uv run python -m biodata biosample SAMN17234775` 复核其中一条。结果顺序会随数据库更新而变化。

SRA 输出依次为 Entrez 数字 ID、项目编号、样本编号和标题，缺失的编号会留空。将 PRJ 开头的编号交给 bioproject，SAM 开头的编号交给 biosample。SRR、ERR、DRR 开头的运行编号可用于下面的样本查询。GSE 是 GEO 系列编号，GSM 是 GEO 样本编号。

## 试读一条真实记录

```powershell
uv run python -m biodata sample DRR001165
```

这个示例是拟南芥。看 scientific_name 确认物种，看 library_strategy 判断实验类型，看 biological_replicate 检查生物学重复。reported 表示原始记录明确报告，inferred 表示按规则推断，ambiguous 表示记录有冲突，missing 表示缺失。文件数和已知字节数只针对当前一条记录。另一个示例 PRJNA1506078 研究幼龄茎组织，应排除在专门研究种子萌发的分析之外。

## 在 MCP 客户端中用中文提问

参见[客户端配置](setup.md)。配置成功后在新会话中试用下面的提问。

> 请用 first-biodata-mcp 在 SRA 和 GEO 查找栎属种子萌发的 RNA-seq 研究。先列出三个候选，给出来源编号和原始标题。用 BioProject 核对项目说明，再用 BioSample 核对物种、组织和处理。缺失就标记待核实。对有明确分组的项目检查重复并导出 CSV。不要下载原始文件。

客户端调用 search_datasets 时可指定 bioproject 或 biosample。BioSample 的 records[i].sample_row 可直接作为本地分析工具 rows 的元素。get_dataset_details 和 fetch_sample_metadata 接收 PRJ、SAM 时仍查询 ENA 运行记录。两边收录范围不同。

## 什么时候需要密钥

个人低频检索可以直接使用。NCBI 端默认每次请求至少间隔 0.36 秒，同一网络多个程序需要合计限速。建议在 PowerShell 用 `$env:NCBI_EMAIL="你的联系邮箱"` 设置实际联系邮箱。已有 NCBI 密钥时可用 `$env:NCBI_API_KEY=Read-Host -MaskInput` 在 PowerShell 7 中输入，仅当前终端及其子进程继承。不要把密钥发进聊天或提交到 Git。ENA 公共查询无需此密钥。

在学校网络超时时先检查浏览器能否打开 [NCBI](https://www.ncbi.nlm.nih.gov/) 和 [ENA](https://www.ebi.ac.uk/ena/browser/home)。若机构要求代理，按其指引设置 HTTPS_PROXY。遇到 429 请等待后重试。
