"""All identifiers in mocked responses are synthetic placeholders."""

import asyncio
import json
import os
import sys
from pathlib import Path

import httpx
import pytest
from mcp import Client, StdioServerParameters

from biodata import server as s
from biodata import transport as net
from biodata.science import normalize

rows = json.loads(Path(__file__).with_name("synthetic.json").read_text())


@pytest.fixture
def mock(monkeypatch):
    monkeypatch.delenv("BIODATA_CACHE", raising=False)
    monkeypatch.setenv("NCBI_API_KEY", "dummy-secret")
    monkeypatch.setattr(net.time, "sleep", lambda _: None)
    calls = []

    def install(handler):
        def send(req):
            calls.append(req)
            return handler(req)

        monkeypatch.setattr(
            net, "client", httpx.Client(transport=httpx.MockTransport(send))
        )
        return calls

    return install


def test_metadata():
    item = normalize(
        dict(organism="Quercus example", attributes={"tissue": ["root", "seed"]})
    )
    assert item["evidence"]["tissue"]["status"] == "ambiguous"
    assert item["evidence"]["biological_replicate"]["status"] == "missing"
    assert item["evidence"]["species"]["status"] == "inferred"
    assert item["original"]["organism"] == "Quercus example"


def test_groups():
    assert s.summarize_experimental_groups(rows).data["groups"][0]["samples"] == [
        "DEMO-A"
    ]
    result = s.check_replicate_metadata(rows + [rows[0]]).data
    assert result["groups"][1]["reported_biological_labels"] == []
    assert any("Duplicate" in w for w in result["warnings"])
    assert any("Technical" in w for w in result["warnings"])


def test_conflict():
    result = s.check_replicate_metadata(
        [rows[0], dict(rows[0], biological_replicate="2")]
    )
    assert not result.data["groups"][0]["reported_biological_labels"]


def test_assess():
    result = s.assess_dataset_suitability(rows, ["seed"]).data
    assert any("shared batch" in w for w in result["warnings"])
    assert result["term_matches_by_row"][0] == ["seed"]


def test_export():
    assert "'=1" in s.export_sample_sheet([{"tissue": "=1"}]).data["csv"]


def test_manifest():
    row = dict(
        fastq_ftp="ftp.sra.ebi.ac.uk/vol1/fastq/example.fastq.gz", fastq_bytes="12"
    )
    data = s.generate_download_manifest(
        [row, row, dict(fastq_ftp="http://localhost")]
    ).data
    assert data["known_bytes"] == 12 and data["warnings"] and not data["downloaded"]


@pytest.mark.parametrize("db", ["geo", "sra", "pubmed"])
def test_entrez(db, mock):
    def reply(req):
        if "esearch" in req.url.path:
            return httpx.Response(
                200, json={"esearchresult": {"idlist": ["1"], "count": "4"}}
            )
        return httpx.Response(
            200,
            json={
                "result": {
                    "1": {
                        "accession": "GSE000",
                        "samples": [{"accession": "GSM000"}],
                        "runs": '<Run acc="SRR000"/>',
                        "articleids": [dict(idtype="doi", value="demo")],
                    }
                }
            },
        )

    calls = mock(reply)
    result = s.search_datasets(db, "seed", 1, 1)
    assert result.data["next_offset"] == 2 and calls[0].url.params["retstart"] == "1"
    assert "dummy-secret" not in result.model_dump_json()
    if db == "sra":
        assert result.data["records"][0]["links"][0]["accession"] == "SRR000"
    if db == "geo":
        assert (
            s.fetch_sample_metadata("GSE000").data["records"][0]["normalized"][
                "sample_accession"
            ]
            == "GSM000"
        )
    if db == "pubmed":
        assert (
            s.find_related_publications("GSE000").data["records"][0]["publication_doi"]
            == "demo"
        )


def test_ena(mock):
    def reply(req):
        if "xml" in req.url.path:
            return httpx.Response(
                200,
                text="<SAMPLE accession='SAMN000'><SAMPLE_ATTRIBUTE><TAG>tissue</TAG><VALUE>seed</VALUE></SAMPLE_ATTRIBUTE></SAMPLE>",
            )
        return httpx.Response(
            200,
            json=[
                dict(
                    study_accession="PRJNA000",
                    sample_accession="SAMN000",
                    run_accession="SRR000"
                    if "run_accession=" in req.url.params["query"]
                    else str(i),
                )
                for i in range(1 if "run_accession=" in req.url.params["query"] else 3)
            ],
        )

    calls = mock(reply)
    result = s.fetch_sample_metadata("PRJNA000", 1, 1)
    assert result.data["records"][0]["normalized"]["tissue"] == "seed"
    assert result.data["next_offset"] == 2 and calls[0].url.params["limit"] == "3"
    assert s.resolve_accessions(["SRR000"] * 2).data["duplicates"] == 1


def test_cache(mock, tmp_path, monkeypatch):
    monkeypatch.setenv("BIODATA_CACHE", str(tmp_path / "cache.sqlite"))
    calls = mock(lambda _: httpx.Response(200, json=[]))
    s.get_dataset_details("SRR000")
    assert s.get_dataset_details("SRR000").provenance[0]["cached"] and len(calls) == 1


def test_retry(mock):
    calls = mock(
        lambda _: (
            httpx.Response(429, headers={"Retry-After": "1"})
            if len(calls) == 1
            else httpx.Response(200, json=[])
        )
    )
    assert s.get_dataset_details("SRR000").ok and len(calls) == 2


def test_network(mock):
    def fail(req):
        raise httpx.ConnectError("offline")

    calls = mock(fail)
    result = s.get_dataset_details("SRR000")
    assert not result.ok and len(calls) == 3 and "retry" in result.error


def test_stdio():
    async def check():
        params = StdioServerParameters(
            command=sys.executable,
            env={
                "PYTHONPATH": os.environ.get("PYTHONPATH", str(Path("src").resolve()))
            },
            args=["-m", "biodata.server"],
        )
        async with Client(params, read_timeout_seconds=20) as client:
            tools = (await client.list_tools()).tools
            assert len(tools) == 10 and all(
                t.input_schema and t.output_schema for t in tools
            )
            result = await client.call_tool("export_sample_sheet", {"rows": rows})
            assert result.structured_content["data"]["row_count"] == 3
            assert (
                await client.call_tool(
                    "get_dataset_details", {"accession": "https://example.org"}
                )
            ).is_error

    asyncio.run(asyncio.wait_for(check(), 45))


@pytest.mark.live
@pytest.mark.skipif(os.getenv("BIODATA_LIVE") != "1", reason="opt-in network")
@pytest.mark.parametrize(
    "db", ["geo", "sra", "ena", "pubmed", "bioproject", "biosample"]
)
def test_live(db):
    result = s.search_datasets(
        db, "tax_eq(3702)" if db == "ena" else "Arabidopsis", limit=1
    )
    assert result.ok and result.data["records"], result.error


def test_duplicate_run_crosses_samples():
    other = dict(rows[0], sample_accession="DEMO-Z", biological_replicate="2")
    result = s.check_replicate_metadata([rows[0], other])
    assert result.data["groups"][0]["reported_biological_labels"] == []


def test_wrapper_rejected():
    result = s.export_sample_sheet([normalize(rows[0])])
    assert not result.ok and "original" in result.error


def test_retry_later(mock):
    calls = mock(lambda _: httpx.Response(429, headers={"Retry-After": "300"}))
    result = s.get_dataset_details("SRR000")
    assert not result.ok and len(calls) == 1 and "Retry" in result.error


def test_manifest_missing_size():
    row = {"fastq_ftp": "ftp.sra.ebi.ac.uk/vol1/fastq/demo.fastq.gz"}
    data = s.generate_download_manifest([row]).data
    assert data["unknown_sizes"] == 1 and data["files"][0]["estimated_bytes"] is None


def test_new_adapters(mock):
    def reply(req):
        if "esearch" in req.url.path:
            return httpx.Response(
                200, json={"esearchresult": {"idlist": ["1"], "count": "1"}}
            )
        row = (
            {"project_acc": "DEMO-A", "project_title": "oak"}
            if req.url.params["db"] == "bioproject"
            else {
                "accession": "DEMO-B",
                "sampledata": '<BioSample accession="DEMO-B"><Attributes><Attribute attribute_name="tissue">seed</Attribute><Attribute attribute_name="tissue">leaf</Attribute></Attributes></BioSample>',
            }
        )
        return httpx.Response(200, json={"result": {"1": row}})

    mock(reply)
    assert (
        s.search_datasets("bioproject", "oak").data["records"][0]["accession"]
        == "DEMO-A"
    )
    row = s.search_datasets("biosample", "oak").data["records"][0]["sample_row"]
    assert normalize(row)["evidence"]["tissue"]["status"] == "ambiguous"
