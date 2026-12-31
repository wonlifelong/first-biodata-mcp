"""Public metadata, never data files."""

import json
import re

from defusedxml.ElementTree import fromstring

from .transport import get

EUTIL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
ENA = "https://www.ebi.ac.uk/ena/"
FIELDS = "study_accession,secondary_study_accession,sample_accession,secondary_sample_accession,experiment_accession,run_accession,scientific_name,tax_id,instrument_platform,library_strategy,library_layout,fastq_ftp,fastq_bytes,fastq_md5"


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
            for node in root.findall(".//Attributes/Attribute"):
                name = node.get("attribute_name") or node.get("harmonized_name")
                if name:
                    attrs.setdefault(name, []).append(node.text)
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
    more = len(rows) > n if total is None else start + len(rows) < total
    return dict(
        records=rows[:n], total=total, next_offset=start + n if more and rows else None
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
        return page(rows[start:], start, n)

    def attributes(self, acc, trace):
        if not re.fullmatch(r"(?:SAM[NED][A-Z]*|[EDS]RS)\d+", acc):
            raise ValueError("Invalid ENA sample ID. Inspect run metadata.")
        root = fromstring(get(ENA + "browser/api/xml/" + acc, {}, trace))
        result = {}
        for node in root.iter("SAMPLE_ATTRIBUTE"):
            key = node.findtext("TAG")
            if key:
                result.setdefault(key, []).append(node.findtext("VALUE"))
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
