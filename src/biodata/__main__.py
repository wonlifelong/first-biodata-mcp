"""Chinese quick start for public metadata searches."""

import argparse
import sys

from .adapters import adapters
from .server import fetch_sample_metadata, generate_download_manifest, search_datasets


def printable(value):
    return "".join(c if c.isprintable() else " " for c in str(value))


def main():
    parser = argparse.ArgumentParser(
        description="查公开数据，只读取元数据。无参数时检查六个数据库。"
    )
    parser.add_argument("database", nargs="?", choices=[*adapters, "sample"])
    parser.add_argument("query", nargs="?", help="公开英文检索词或编号")
    args = parser.parse_args()
    if args.database and (
        not args.query or not args.query.strip() or len(args.query) > 500
    ):
        parser.error(
            '请提供 1 至 500 个字符的公开检索词，例如 sra "Quercus AND germination"'
        )
    if args.database == "sample":
        from pydantic import TypeAdapter, ValidationError

        from .server import Acc

        try:
            acc = TypeAdapter(Acc).validate_python(args.query)
        except ValidationError:
            parser.error("请填写有效的公开编号，例如 DRR001165")
        res = fetch_sample_metadata(acc, limit=1)
        if not res.ok:
            sys.exit(res.error)
        if not res.data["records"]:
            sys.exit("未找到公开样本。请核实编号或改查 BioSample。")
        if res.data.get("next_offset") is not None:
            print("仅展示首条记录，不能代表整个项目。")
        for warning in res.data.get("warnings", []):
            print(printable(warning))
        item = res.data["records"][0]
        for name, value in item["normalized"].items():
            print(name, printable(value or "待核实"), item["evidence"][name]["status"])
        inventory = generate_download_manifest([item["original"]])
        if not inventory.ok:
            sys.exit(inventory.error)
        manifest = inventory.data
        for warning in manifest["warnings"]:
            print(printable(warning))
        if not manifest["files"]:
            print("未找到可核实的文件链接，无法估计数据量。")
            return
        print(
            "清单文件数",
            len(manifest["files"]),
            "已知字节数",
            manifest["known_bytes"],
            "大小未知",
            manifest["unknown_sizes"],
            "未下载文件",
        )
        return
    failed = False
    for db in [args.database] if args.database else adapters:
        term = args.query or ("tax_eq(3702)" if db == "ena" else "Arabidopsis thaliana")
        res = search_datasets(db, term, limit=3 if args.database else 1)
        if not res.ok:
            print(db, "请求失败", res.error)
            failed = True
            continue
        if res.data.get("next_offset") is not None or res.data.get("truncated"):
            print("只显示部分记录，请用 MCP 工具分页核查。")
        print(db, "返回记录数", len(res.data["records"]))
        for row in res.data["records"]:
            title = row.get("title") or row.get("scientific_name") or ""
            text = " ".join(
                str(x)
                for x in [
                    row.get("accession") or row.get("run_accession") or row.get("uid"),
                    row.get("project") or "",
                    row.get("biosample") or "",
                    row.get("sample_row", {}).get("scientific_name") or "",
                    title,
                ]
            )
            print("  ", "".join(c if c.isprintable() else " " for c in text)[:300])
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
