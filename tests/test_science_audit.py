import csv
import io

from biodata import server as s
from biodata.science import normalize


def row(sample="A", group="cold", rep="1", project="P", **extra):
    return dict(
        sample_accession=sample,
        treatment=group,
        biological_replicate=rep,
        project_accession=project,
        **extra,
    )


def test_hidden_conflict():
    rows = [row(), row(group=None, rep="2"), row("B", rep="2")]
    data = s.check_replicate_metadata(rows).data
    assert data["groups"][0]["reported_biological_labels"] == ["2"]
    assert data["excluded_rows"] == [1, 2]


def test_cross_project_identity():
    data = s.check_replicate_metadata([row(), row(project="Q", rep="2")]).data
    assert not any(g["reported_biological_labels"] for g in data["groups"])
    assert data["excluded_rows"] == [1, 2]


def test_conflicting_treatment():
    rows = [row(), row(group="warm")]
    data = s.assess_dataset_suitability(rows, ["cold"]).data
    assert all(not g["samples"] for g in data["groups"])
    assert any("comparison" in w for w in data["warnings"])


def test_ambiguous_ids():
    for key in ("run_accession", "project_accession", "sample_accession"):
        data = s.check_replicate_metadata([{**row(), key: ["A", "B"]}]).data
        assert not any(g["samples"] for g in data["groups"])


def test_unscoped_samples():
    data = s.check_replicate_metadata(
        [row(project=None), row("B", rep="2", project=None)]
    ).data
    assert any("project" in w.lower() for w in data["warnings"])
    assert not any(g["reported_biological_labels"] for g in data["groups"])


def test_swapped_batches():
    rows = [
        row("A", batch="a"),
        row("B", "warm", batch="b"),
        row("C", project="Q", batch="b"),
        row("D", "warm", project="Q", batch="a"),
    ]
    data = s.assess_dataset_suitability(rows, ["cold"]).data
    assert len([w for w in data["warnings"] if "shared batch" in w]) == 2


def test_false_metadata():
    n = normalize(
        dict(
            biological_replicate=True,
            technical_replicate="missing: not collected",
            fastq_ftp="unavailable",
            tissue="nan",
        )
    )
    assert all(
        n["normalized"][k] is None
        for k in (
            "biological_replicate",
            "technical_replicate",
            "raw_data_availability",
            "tissue",
        )
    )


def test_literal_terms():
    data = s.assess_dataset_suitability(
        [row(tissue="seedling", library_strategy="small RNA-Seq")],
        ["seed", "RNA-Seq", "cold 1"],
    ).data
    assert data["term_matches_by_row"] == [[]]


def test_sheet_conflict_visible():
    result = s.export_sample_sheet([row(), row(group="warm")])
    assert result.ok and result.data["warnings"]
    assert len(list(csv.DictReader(io.StringIO(result.data["csv"])))) == 2


def test_sample_wrapper():
    result = s.export_sample_sheet([{"sample_row": row(), "original": {}}])
    assert not result.ok and "sample_row" in result.error


def test_geo_scope_retained():
    data = normalize(dict(geo_series="GSE000", sample_accession="GSM000"))
    assert data["normalized"]["geo_series"] == "GSE000"
    assert data["normalized"]["project_accession"] is None


def test_inconsistent_sample_factors():
    for key in (
        "tissue",
        "scientific_name",
        "taxonomy_id",
        "developmental_stage",
        "treatment",
    ):
        rows = [dict(row(tissue="root"), **{key: value}) for value in ("x", "y")]
        result = s.check_replicate_metadata(
            rows, "tissue" if key == "treatment" else "treatment"
        )
        assert result.data["excluded_rows"] == [1, 2]


def test_none_treatment():
    item = normalize(row(group="none"))
    assert item["evidence"]["treatment"] == {
        "status": "ambiguous",
        "sources": {"treatment": ["none"]},
    }


def test_missing_unit_value():
    from biodata.adapters import measured

    assert (
        normalize({"treatment": measured("unknown", "mg")})["normalized"]["treatment"]
        is None
    )


def test_linked_conflicts():
    a = row(run_accession="R")
    uncertain = row(["A", "B"], run_accession="S")
    assert s.check_replicate_metadata([a, uncertain]).data["excluded_rows"] == [1, 2]


def test_repeated_sample_different_batch_allowed():
    data = s.check_replicate_metadata([row(batch="a"), row(batch="b")]).data
    assert data["groups"][0]["samples"] == ["A"]
    assert data["groups"][0]["reported_biological_labels"] == ["1"]
