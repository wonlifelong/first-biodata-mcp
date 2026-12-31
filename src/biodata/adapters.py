"""Public metadata, never data files."""

import json
import re

from defusedxml.ElementTree import fromstring

from .transport import get
from .values import missing

EUTIL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
ENA = "https://www.ebi.ac.uk/ena/"
FIELDS = "study_accession,secondary_study_accession,sample_accession,secondary_sample_accession,experiment_accession,run_accession,scientific_name,tax_id,instrument_platform,library_strategy,library_layout,fastq_ftp,fastq_bytes,fastq_md5"


MAX_OFFSET = 975


def measured(value, unit):
    if value and unit and not missing(value) and not missing(unit):
        return value.strip() + " " + unit.strip()
    return value


class Entrez:
    def call(self, method, trace, **kwargs):
        data = json.loads(
            get(
                EUTIL + method + ".fcgi",
                dict(db=self.db, retmode="json", **kwargs),
                trace,
            )
        )
        if data.get("error"):
            raise ValueError("Entrez rejected request. Check query or API key.")
        return data

    def search(self, q, start, n, trace):
        result = self.call("esearch", trace, term=q, retstart=start, retmax=n)[
            "esearchresult"
        ]
        if result.get("errorlist"):
            raise ValueError("Check Entrez fields or simplify the query.")
        ids = result["idlist"]
        rows = []
        if ids:
            data = self.call("esummary", trace, id=",".join(ids))["result"]
            for uid in ids:
                row = data[uid]
                if str(row.get("uid", uid)) != uid:
                    raise ValueError(
                        "Entrez summary UID mismatch. Retry without cache."
                    )
                if "error" in row:
                    raise ValueError("Summary unavailable. Retry this UID later.")
                rows.append(dict(uid=uid, original=row, **self.extract(row)))
        return page(rows, start, n, int(result["count"]))

    def extract(self, row):
        return dict(accession=row.get("accession"), title=row.get("title"))


class BioProject(Entrez):
    db = "bioproject"

    def extract(self, row):
        return dict(
            accession=row.get("project_acc"),
            title=row.get("project_title"),
            description=row.get("project_description"),
        )


class BioSample(Entrez):
    db = "biosample"

    def extract(self, row):
        attrs = {}
        if row.get("sampledata"):
            root = fromstring(row["sampledata"])
            if (
                root.tag != "BioSample"
                or not row.get("accession")
                or root.get("accession") != row["accession"]
            ):
                raise ValueError(
                    "BioSample XML identity mismatch. Inspect source accession."
                )
            for node in root.findall(".//Attributes/Attribute"):
                name = node.get("attribute_name") or node.get("harmonized_name")
                if name:
                    attrs.setdefault(name, []).append(
                        measured(node.text, node.get("unit") or node.get("units"))
                    )
        sample = dict(
            sample_accession=row.get("accession"),
            scientific_name=row.get("organism"),
            taxonomy_id=row.get("taxonomy"),
            attributes=attrs,
        )
        return dict(**super().extract(row), sample_row=sample)


class Geo(Entrez):
    db = "gds"

    def extract(self, row):
        return dict(
            **super().extract(row),
            samples=row.get("samples", []),
            pmids=row.get("pubmedids", []),
        )


class PubMed(Entrez):
    db = "pubmed"

    def extract(self, row):
        doi = next(
            (i["value"] for i in row.get("articleids", []) if i["idtype"] == "doi"),
            None,
        )
        return dict(title=row.get("title"), publication_doi=doi)


class Sra(Entrez):
    db = "sra"

    def extract(self, row):
        xml = fromstring(
            "<root>" + row.get("expxml", "") + row.get("runs", "") + "</root>"
        )
        return dict(
            title=xml.findtext("Summary/Title"),
            links=[
                dict(element=e.tag, accession=e.get("acc"))
                for e in xml.iter()
                if e.get("acc")
            ],
            project=xml.findtext("Bioproject"),
            biosample=xml.findtext("Biosample"),
        )


def page(rows, start, n, total=None):
    shown = rows[:n]
    cursor = start + len(shown)
    more = len(rows) > n if total is None else cursor < total
    truncated = more and (cursor > MAX_OFFSET or not shown)
    return dict(
        records=shown,
        total=total,
        next_offset=cursor if more and not truncated else None,
        truncated=truncated,
    )


class Ena:
    def search(self, q, start, n, trace):
        # Bounded prefix plus one sentinel avoids dependence on offset support.
        params = dict(
            query=q,
            result="read_run",
            fields=FIELDS,
            format="json",
            limit=start + n + 1,
        )
        rows = json.loads(get(ENA + "portal/api/search", params, trace))
        if not isinstance(rows, list):
            raise ValueError("Expected ENA run list. Check advanced search syntax.")
        if any(
            not isinstance(r, dict) or not r.get("run_accession") or r.get("error")
            for r in rows
        ):
            raise ValueError("Invalid ENA run response. Check the query and source.")
        return page(rows[start:], start, n)

    def attributes(self, acc, trace):
        if not re.fullmatch(r"(?:SAM[NED][A-Z]*|[EDS]RS)\d+", acc):
            raise ValueError("Invalid ENA sample ID. Inspect run metadata.")
        root = fromstring(get(ENA + "browser/api/xml/" + acc, {}, trace))
        samples = list(root.iter("SAMPLE"))
        if len(samples) != 1:
            raise ValueError("Expected one ENA sample. Verify source identities.")
        sample = samples[0]
        ids = {sample.get("accession")}
        for tag in ("PRIMARY_ID", "SECONDARY_ID", "EXTERNAL_ID"):
            ids.update(node.text for node in sample.findall("IDENTIFIERS/" + tag))
        if acc not in ids:
            raise ValueError("ENA sample identity mismatch. Verify source accessions.")
        result = {}
        for node in sample.iter("SAMPLE_ATTRIBUTE"):
            key = node.findtext("TAG")
            if key:
                result.setdefault(key, []).append(
                    measured(node.findtext("VALUE"), node.findtext("UNITS"))
                )
        return result


adapters = dict(
    geo=Geo(),
    sra=Sra(),
    ena=Ena(),
    pubmed=PubMed(),
    bioproject=BioProject(),
    biosample=BioSample(),
)


def lookup(acc):
    if acc.startswith(("GSE", "GSM", "GDS", "GPL")):
        return "geo", acc + "[ACCN]"
    if acc.isdigit():
        return "pubmed", acc + "[uid]"
    field = {
        "R": "run",
        "X": "experiment",
        "S": "secondary_sample",
        "P": "secondary_study",
    }.get(acc[2])
    if acc.startswith("PRJ"):
        field = "study"
    if acc.startswith("SAM"):
        field = "sample"
    return "ena", f'{field}_accession="{acc}"'
