import asyncio
import json
import os
import sys
from importlib.metadata import version
from pathlib import Path

import httpx
import pytest
from mcp import Client, StdioServerParameters

from biodata import __main__ as cli
from biodata import server as s
from biodata import transport as net


def test_local_provenance():
    a = s.assess_dataset_suitability([dict(tissue="seed")], ["seed"])
    b = s.assess_dataset_suitability([dict(tissue="leaf")], ["seed"])
    assert a.provenance[0]["version"] == version("first-biodata-mcp")
    assert a.provenance != b.provenance
    assert a.provenance[0]["parameters"] == dict(
        group_by="treatment", research_terms=["seed"]
    )


def test_csv_cr():
    result = s.export_sample_sheet([{"tissue": "leaf\r=2+2"}])
    assert "\r=2+2" not in result.data["csv"]


def test_manifest_wrapper():
    assert not s.generate_download_manifest([dict(original={}, normalized={})]).ok


def test_cli_warning(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["biodata", "sample", "SRR000"])
    monkeypatch.setattr(
        cli,
        "fetch_sample_metadata",
        lambda *a, **kw: s.Result(
            ok=True,
            data=dict(
                records=[
                    dict(
                        original={},
                        normalized=dict(tissue="\x1b[31mleaf"),
                        evidence=dict(tissue=dict(status="reported")),
                    )
                ],
                warnings=["check metadata"],
                next_offset=1,
            ),
            provenance=[],
        ),
    )
    cli.main()
    out = capsys.readouterr().out
    assert (
        "\x1b" not in out
        and "check metadata" in out
        and "Missing or unrecognized" in out
        and "首条" in out
    )


def test_cache_recovery(monkeypatch, tmp_path):
    monkeypatch.setenv("BIODATA_CACHE", str(tmp_path / "data.sqlite"))
    monkeypatch.setenv("NCBI_API_KEY", "dummy")
    monkeypatch.setattr(net.time, "sleep", lambda x: None)
    replies = iter([{"error": "busy"}, {"esearchresult": {"count": "0", "idlist": []}}])
    monkeypatch.setattr(
        net,
        "client",
        httpx.Client(
            transport=httpx.MockTransport(
                lambda r: httpx.Response(200, json=next(replies))
            )
        ),
    )
    assert not s.search_datasets("pubmed", "test").ok
    assert s.search_datasets("pubmed", "test").ok


def test_public_error_redaction(monkeypatch):
    monkeypatch.delenv("BIODATA_CACHE", raising=False)
    monkeypatch.setattr(
        net,
        "client",
        httpx.Client(
            transport=httpx.MockTransport(
                lambda r: httpx.Response(
                    429, headers={"Retry-After": "opaque-private-value"}
                )
            )
        ),
    )
    result = s.search_datasets("ena", "test")
    assert not result.ok and "opaque-private-value" not in result.error


def test_client_contract():
    async def probe():
        async with Client(
            StdioServerParameters(
                command=sys.executable, args=["-m", "biodata.server"]
            ),
            read_timeout_seconds=20,
        ) as c:
            tools = (await c.list_tools()).tools
            assert [
                t.model_dump(by_alias=True, exclude_none=True) for t in tools
            ] == json.loads(Path("docs/schemas.json").read_text(encoding="utf8"))
            rows = [
                {
                    "sample_accession": "A",
                    "treatment": "water",
                    "biological_replicate": "1",
                }
            ]
            for name in [
                "summarize_experimental_groups",
                "assess_dataset_suitability",
                "check_replicate_metadata",
                "export_sample_sheet",
                "generate_download_manifest",
            ]:
                args = {"rows": rows}
                if name.startswith("assess"):
                    args["research_terms"] = ["water"]
                result = await c.call_tool(name, args)
                assert not result.is_error and result.structured_content["ok"]
            for args in [{"rows": []}, {"rows": [{}]}, {"rows": rows * 501}]:
                assert (await c.call_tool("export_sample_sheet", args)).is_error

    asyncio.run(asyncio.wait_for(probe(), 50))


@pytest.mark.live
@pytest.mark.skipif(os.getenv("BIODATA_LIVE") != "1", reason="opt-in public metadata")
def test_live_client():
    # Use the public teaching record to check joins, not a changing result count.
    async def probe():
        env = {
            k: os.environ[k]
            for k in ("HTTPS_PROXY", "NO_PROXY", "SSL_CERT_FILE")
            if k in os.environ
        }
        params = StdioServerParameters(
            command=sys.executable, args=["-m", "biodata.server"], env=env
        )
        async with Client(params, read_timeout_seconds=110) as c:

            async def call(name, **args):
                result = await c.call_tool(name, args)
                assert not result.is_error
                payload = result.structured_content
                assert payload["ok"], payload["error"]
                assert payload["provenance"]
                return payload["data"]

            project = await call(
                "search_datasets", database="bioproject", query="PRJNA690098", limit=1
            )
            assert project["records"][0]["accession"] == "PRJNA690098"
            details = await call("get_dataset_details", accession="DRR001165", limit=1)
            assert details["records"][0]["sample_accession"] == "SAMD00009310"
            resolved = await call(
                "resolve_accessions", accessions=["DRR001165", "DRR001165"]
            )
            assert (
                resolved["duplicates"] == 1
                and resolved["matches"][0]["records"][0]["run_accession"] == "DRR001165"
            )
            sample = await call("fetch_sample_metadata", accession="DRR001165", limit=1)
            record = sample["records"][0]
            assert record["normalized"]["sample_accession"] == "SAMD00009310"
            assert record["normalized"]["taxonomy_id"] == "3702"
            assert record["original"]["attributes"]
            paper = await call("find_related_publications", accession="1", limit=1)
            assert paper["records"][0]["uid"] == "1"

    asyncio.run(asyncio.wait_for(probe(), 240))
