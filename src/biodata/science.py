import re
from collections import defaultdict

import pandas as pd

from .values import missing

ALIASES = {
    "species": [],
    "geo_series": [],
    "scientific_name": ["organism"],
    "taxonomy_id": ["tax_id", "taxid"],
    "tissue": ["tissue_type"],
    "developmental_stage": ["development_stage", "dev_stage"],
    "treatment": ["treatment_group"],
    "control_group": ["control"],
    "biological_replicate": ["bio_rep", "biological_replicate_id"],
    "technical_replicate": ["tech_rep", "technical_replicate_id"],
    "sequencing_platform": ["instrument_platform", "platform"],
    "library_strategy": [],
    "library_layout": [],
    "sample_accession": [],
    "run_accession": [],
    "project_accession": ["study_accession", "bioproject"],
    "publication_doi": ["doi"],
    "raw_data_availability": [],
    "batch": ["sequencing_batch"],
}


FASTQ = re.compile(
    r"ftp[.]sra[.]ebi[.]ac[.]uk/vol1/fastq/[A-Za-z0-9_./-]+[.]fastq[.]gz"
)


def valid_path(path):
    return ".." not in path and FASTQ.fullmatch(path) is not None


def normalize(row):
    if "sample_row" in row:
        raise ValueError("Use sample_row from each BioSample search result.")

    if "original" in row and "normalized" in row:
        raise ValueError(
            "Pass each record’s original object in rows, without the evidence wrapper."
        )
    values = defaultdict(list)
    for source in (row, row.get("attributes", {})):
        if not isinstance(source, dict):
            raise ValueError("attributes must be an object of reported sample fields.")
        for key, value in source.items():
            for v in value if isinstance(value, list) else [value]:
                if isinstance(v, bool) and key.lower() not in (
                    "control",
                    "control_group",
                ):
                    continue
                if not isinstance(v, (str, int, float)):
                    continue
                field = re.sub(r"[^a-z0-9]+", "_", key.lower()).strip("_")
                if not missing(v) or (
                    field in {"treatment", "treatment_group"}
                    and str(v).strip().casefold() == "none"
                ):
                    values[field].append(str(v).strip())
    fields = {}
    evidence = {}
    for name, aliases in ALIASES.items():
        hits = {k: values[k] for k in [name, *aliases] if values[k]}
        distinct = {v for group in hits.values() for v in group}
        fields[name] = next(iter(distinct)) if len(distinct) == 1 else None
        status = (
            "reported" if len(distinct) == 1 else "ambiguous" if distinct else "missing"
        )
        if name == "treatment" and any(v.casefold() == "none" for v in distinct):
            status = "ambiguous"
            fields[name] = None
        evidence[name] = dict(status=status, sources=hits)
    for key, source, val in [
        ("species", "scientific_name", fields["scientific_name"]),
        ("raw_data_availability", "fastq_ftp", "FASTQ link listed, access unverified"),
    ]:
        if (
            evidence[key]["status"] == "missing"
            and (
                key == "species"
                or any(
                    valid_path(path.removeprefix("ftp://"))
                    for value in values[source]
                    for path in value.split(";")
                )
            )
            and val
        ):
            fields[key] = val
            evidence[key] = dict(status="inferred", rule="from " + source)
    return dict(original=row, normalized=fields, evidence=evidence)


def scope(f):
    return f["project_accession"] or f["geo_series"]


def analyze(rows, group):
    records = [normalize(r) for r in rows]
    fields = [r["normalized"] for r in records]
    warnings = set()
    identities = defaultdict(set)
    factors = defaultdict(set)
    runs = defaultdict(set)
    excluded = set()
    disputed = set()
    groups = defaultdict(dict)
    # Check all source rows before filtering on the requested comparison.
    for i, (item, f) in enumerate(zip(records, fields, strict=True), 1):
        sample, run = f["sample_accession"], f["run_accession"]
        project = scope(f)
        if not project:
            warnings.add(
                "Unknown project. Verify study boundaries before interpreting labels."
            )
        if f["technical_replicate"]:
            warnings.add(
                "Technical replicate labels are excluded from biological evidence."
            )
        if not sample:
            for candidates in item["evidence"]["sample_accession"]["sources"].values():
                disputed.update(candidates)
        if sample:
            for key in (
                "scientific_name",
                "species",
                "taxonomy_id",
                "tissue",
                "developmental_stage",
                "treatment",
                "control_group",
            ):
                if item["evidence"][key]["status"] == "ambiguous":
                    disputed.add(sample)
                if f[key]:
                    factors[sample, key].add(f[key])
            if identities[sample]:
                warnings.add(
                    "Repeated sample. Multiple rows do not establish replication."
                )
            identities[sample].add((project, f[group], f["biological_replicate"]))
        if run:
            if runs[run]:
                warnings.add("Duplicate run accession. Verify duplicate rows.")
            runs[run].add(sample)
        if (
            not sample
            or not f[group]
            or any(
                item["evidence"][k]["status"] == "ambiguous"
                for k in ("project_accession", "geo_series", "run_accession")
            )
        ):
            excluded.add(i)
            disputed.add(sample)
            warnings.add(
                "Missing or ambiguous identifiers or group. Inspect excluded rows."
            )
    disputed.update(
        sample for (sample, _), values in factors.items() if len(values) > 1
    )
    for samples in runs.values():
        if len(samples) > 1:
            disputed.update(samples)
    disputed.update(s for s, values in identities.items() if len(values) > 1)
    for i, f in enumerate(fields, 1):
        sample, label = f["sample_accession"], f[group]
        if sample and label:
            members = groups[scope(f), label]
            if sample in disputed:
                excluded.add(i)
                warnings.add(
                    "Conflicting or incomplete sample assignments excluded. Check original rows."
                )
            else:
                members[sample] = f["biological_replicate"]
    result = []
    for (project, label), members in groups.items():
        labels = {v for v in members.values() if v}
        if project is None and len(members) > 1:
            labels.clear()
        if len(labels) < 2 or len(labels) != len(members):
            warnings.add(
                "Incomplete or non-unique replication evidence in at least one group."
            )
        result.append(
            dict(
                project=project,
                label=label,
                samples=sorted(members),
                reported_biological_labels=sorted(labels),
            )
        )
    return dict(
        groups=result,
        warnings=sorted(warnings),
        records=records,
        excluded_rows=sorted(excluded),
        interpretation="Labels only. Confirm independent experimental units from study methods.",
    )


def matches(term, f):
    term = term.strip().casefold()
    for k in (
        "species",
        "scientific_name",
        "tissue",
        "developmental_stage",
        "treatment",
        "control_group",
        "library_layout",
        "library_strategy",
        "sequencing_platform",
    ):
        value = (f[k] or "").casefold()
        if k == "library_strategy" or term.endswith("-seq"):
            if value == term:
                return True
        elif re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", value):
            return True
    return False


def assess(rows, group, terms):
    data = analyze(rows, group)
    fields = [r["normalized"] for r in data.pop("records")]
    data["missing_or_ambiguous"] = {
        k: sum(f[k] is None for f in fields) for k in ALIASES
    }
    data["term_matches_by_row"] = [[t for t in terms if matches(t, f)] for f in fields]
    data["observed"] = {
        k: sorted({f[k] for f in fields if f[k]})
        for k in (
            "project_accession",
            "scientific_name",
            "batch",
            "raw_data_availability",
            "library_layout",
            "library_strategy",
            "control_group",
        )
    }
    data["questions"] = [
        "Are labels independent biological units?",
        "Do treatments and controls match the intended contrast?",
        "Are file permissions and links current?",
        "Are protocols, units and references comparable across studies?",
    ]
    warnings = data["warnings"]
    if not any(data["term_matches_by_row"]):
        warnings.append(
            "No requested terms in normalized fields. Inspect original study text."
        )
    excluded = set(data["excluded_rows"])
    projects = defaultdict(list)
    for i, f in enumerate(fields, 1):
        projects[scope(f)]
        if i not in excluded:
            projects[scope(f)].append(f)
    for project, subset in projects.items():
        prefix = f"{project or 'Unassigned rows'}: "
        if len({f[group] for f in subset}) < 2:
            warnings.append(prefix + "Fewer than two explicit comparison levels.")
        for k in (
            "batch",
            "tissue",
            "developmental_stage",
            "scientific_name",
            "library_strategy",
            "library_layout",
        ):
            if k == group:
                continue
            levels = defaultdict(set)
            for f in subset:
                if f[k]:
                    levels[f[group]].add(f[k])
            if len(levels) > 1 and not set.intersection(*levels.values()):
                warnings.append(
                    prefix
                    + "No shared "
                    + k
                    + " across observed groups. Check confounding."
                )
    if len(projects) > 1 and all(
        len({f[group] for f in subset}) < 2 for subset in projects.values()
    ):
        warnings.append("No within-study contrast. Check project confounding.")
    for k in ("batch", "raw_data_availability", "control_group", "project_accession"):
        if data["missing_or_ambiguous"][k]:
            warnings.append("Verify missing or ambiguous " + k + ".")
    if len(data["observed"]["project_accession"]) > 1:
        warnings.append(
            "Multiple projects. Harmonization and study-specific contrasts need review."
        )
    return data


def sheet(rows):
    def safe(x):
        if isinstance(x, str):
            x = x.replace("\r\n", "\n").replace("\r", "\n")

        return (
            "'" + x if isinstance(x, str) and re.match(r"^[\s\ufeff]*[=+@-]", x) else x
        )

    table = []
    for row in rows:
        item = normalize(row)
        table.append(
            {
                **{k: safe(v) for k, v in item["normalized"].items()},
                **{k + "_status": v["status"] for k, v in item["evidence"].items()},
            }
        )
    return pd.DataFrame(table).to_csv(index=False, lineterminator="\n")


def manifest(rows):
    files = {}
    warnings = []
    for row in rows:
        if "sample_row" in row or ("original" in row and "normalized" in row):
            raise ValueError("Pass each ENA record's original object with fastq_ftp.")
        paths = str(row.get("fastq_ftp") or "").split(";")
        sizes = str(row.get("fastq_bytes") or "").split(";")
        hashes = str(row.get("fastq_md5") or "").split(";")
        for i, path in enumerate(paths):
            path = path.removeprefix("ftp://")
            if not valid_path(path):
                warnings.append(
                    "Missing or unrecognized ENA FASTQ path. Inspect source."
                )
                continue
            size = (
                int(sizes[i])
                if len(sizes) == len(paths) and re.fullmatch("[0-9]{1,18}", sizes[i])
                else None
            )
            md5 = (
                hashes[i]
                if len(hashes) == len(paths)
                and re.fullmatch("[0-9a-fA-F]{32}", hashes[i])
                else None
            )
            entry = dict(
                url="https://" + path,
                estimated_bytes=size,
                md5=md5,
                run=row.get("run_accession"),
            )
            if path in files and files[path] != entry:
                raise ValueError("Conflicting file metadata. Recheck source records.")
            files[path] = entry
    return dict(
        files=list(files.values()),
        known_bytes=sum(x["estimated_bytes"] or 0 for x in files.values()),
        unknown_sizes=sum(x["estimated_bytes"] is None for x in files.values()),
        warnings=warnings,
        downloaded=False,
    )
