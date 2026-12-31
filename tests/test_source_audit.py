import json

import pytest

from biodata import adapters as a
from biodata import server as s


def install(monkeypatch, rows, xml=b""):
    def fake(url, params, trace):
        if "xml/" in url:
            return xml
        return json.dumps(rows).encode()

    monkeypatch.setattr(a, "get", fake)


def test_wrong_run(monkeypatch):
    install(monkeypatch, [dict(run_accession="SRR002")])
    assert not s.get_dataset_details("SRR001").ok


@pytest.mark.parametrize(
    "xml",
    [
        b'<SAMPLE accession="SAMN002"><SAMPLE_ATTRIBUTE><TAG>tissue</TAG><VALUE>leaf</VALUE></SAMPLE_ATTRIBUTE></SAMPLE>',
        b'<SAMPLE_SET><SAMPLE accession="SAMN001"/><SAMPLE accession="SAMN002"/></SAMPLE_SET>',
        b"<ERROR/>",
    ],
)
def test_wrong_sample(monkeypatch, xml):
    install(
        monkeypatch, [dict(run_accession="SRR001", sample_accession="SAMN001")], xml
    )
    result = s.fetch_sample_metadata("SRR001")
    assert not result.ok


def test_biosample_mismatch():
    with pytest.raises(ValueError):
        a.BioSample().extract(
            dict(accession="SAMN001", sampledata='<BioSample accession="SAMN002"/>')
        )


def test_units(monkeypatch):
    xml = b'<SAMPLE accession="SAMN001"><SAMPLE_ATTRIBUTE><TAG>treatment</TAG><VALUE>5</VALUE><UNITS>mg</UNITS></SAMPLE_ATTRIBUTE></SAMPLE>'
    install(
        monkeypatch, [dict(sample_accession="SAMN001", run_accession="SRR001")], xml
    )
    assert (
        s.fetch_sample_metadata("SRR001").data["records"][0]["normalized"]["treatment"]
        == "5 mg"
    )
    row = a.BioSample().extract(
        dict(
            accession="SAMN001",
            sampledata='<BioSample accession="SAMN001"><Attributes><Attribute attribute_name="treatment" unit="g">5</Attribute></Attributes></BioSample>',
        )
    )
    assert row["sample_row"]["attributes"]["treatment"] == ["5 g"]


def test_page_cap():
    result = a.page([1, 2], 975, 1, 2000)
    assert result["next_offset"] is None and result["truncated"]


def test_short_page():
    assert a.page([1], 0, 5, 20)["next_offset"] == 1


def test_geo_partial(monkeypatch):
    monkeypatch.setattr(
        a.adapters["geo"],
        "search",
        lambda *args: a.page(
            [
                dict(
                    accession="GSE000",
                    original={"n_samples": 3},
                    samples=[{"accession": "GSM000"}],
                )
            ],
            0,
            1,
            1,
        ),
    )
    result = s.fetch_sample_metadata("GSE000")
    assert result.data["truncated"] and result.data["total"] == 3


def test_malformed_ena(monkeypatch):
    install(monkeypatch, [{"error": "unknown query"}])
    assert not s.search_datasets("ena", "tax_eq(3702)").ok


def test_entrez_uid(monkeypatch):
    def call(method, *args, **kw):
        if method == "esearch":
            return {"esearchresult": {"count": "1", "idlist": ["1"]}}
        return {"result": {"1": {"uid": "2"}}}

    monkeypatch.setattr(a.adapters["pubmed"], "call", call)
    assert not s.search_datasets("pubmed", "oak").ok
