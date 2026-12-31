import re
from collections import defaultdict

import pandas as pd

ALIASES = {
    "species": [],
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


def normalize(row):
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
                if isinstance(v, (str, int, float)) and str(v).strip().lower() not in {
                    "",
                    "na",
                    "n/a",
                    "unknown",
                    "not applicable",
                    "not provided",
                    "not collected",
                    "missing",
                    "null",
                    "none",
                }:
                    values[re.sub(r"[^a-z0-9]+", "_", key.lower()).strip("_")].append(
                        str(v).strip()
                    )
    fields = {}
    evidence = {}
    for name, aliases in ALIASES.items():
        hits = {k: values[k] for k in [name, *aliases] if values[k]}
        distinct = {v for group in hits.values() for v in group}
        fields[name] = next(iter(distinct)) if len(distinct) == 1 else None
        status = (
            "reported" if len(distinct) == 1 else "ambiguous" if distinct else "missing"
        )
        evidence[name] = dict(status=status, sources=hits)
    for key, source, val in [
        ("species", "scientific_name", fields["scientific_name"]),
        ("raw_data_availability", "fastq_ftp", "FASTQ link listed, access unverified"),
    ]:
        if (
            evidence[key]["status"] == "missing"
            and (key == "species" or values[source])
            and val
        ):
            fields[key] = val
            evidence[key] = dict(status="inferred", rule="from " + source)
    return dict(original=row, normalized=fields, evidence=evidence)


def analyze(rows, group):
    records = [normalize(r) for r in rows]
    groups = defaultdict(lambda: defaultdict(set))
    samples = defaultdict(set)
    runs = defaultdict(set)
    for record in records:
        f = record["normalized"]
        if f["run_accession"]:
            runs[f["run_accession"]].add(f["sample_accession"])
    conflicts = set()
    for identities in runs.values():
        if len(identities) > 1:
            conflicts.update(identities)
    seen = set()
    warnings = set()
    for record in records:
        f = record["normalized"]
        g, s, b, r = (
            f[k]
            for k in (
                group,
                "sample_accession",
                "biological_replicate",
                "run_accession",
            )
        )
        if r and r in seen:
            warnings.add("Duplicate run accession. Verify duplicate rows.")
        if r:
            seen.add(r)
        if not g or not s:
            warnings.add(
                "Missing or ambiguous group or sample. Excluded from grouping."
            )
            continue
        identity = (f["project_accession"], s)
        if samples[identity]:
            warnings.add("Repeated sample. Multiple rows do not establish replication.")
        samples[identity].add((g, b))
        groups[(identity[0], g)][s].add(b)
        if f["technical_replicate"]:
            warnings.add(
                "Technical replicate labels are excluded from biological evidence."
            )
    result = []
    for (project, label), members in groups.items():
        labels = []
        for s, bs in members.items():
            if s in conflicts or len(samples[project, s]) != 1 or None in bs:
                warnings.add(
                    "Missing or conflicting biological labels or sample groups. Verify experimental units."
                )
            else:
                labels.extend(bs)
        if len(set(labels)) < 2 or len(set(labels)) != len(members):
            warnings.add(
                "Incomplete or non-unique replication evidence in at least one group."
            )
        result.append(
            dict(
                project=project,
                label=label,
                samples=sorted(members),
                reported_biological_labels=sorted(set(labels)),
            )
        )
    return dict(
        groups=result,
        warnings=sorted(warnings),
        records=records,
        interpretation="Labels only. Confirm independent experimental units from study methods.",
    )


def assess(rows, group, terms):
    data = analyze(rows, group)
    fields = [r["normalized"] for r in data.pop("records")]
    data["missing_or_ambiguous"] = {
        k: sum(f[k] is None for f in fields) for k in ALIASES
    }
    data["term_matches_by_row"] = [
        [
            t
            for t in terms
            if t.casefold() in " ".join(str(v) for v in f.values() if v).casefold()
        ]
        for f in fields
    ]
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
    if not any(
        len({g["label"] for g in data["groups"] if g["project"] == project}) >= 2
        for project in {g["project"] for g in data["groups"]}
    ):
        warnings.append("Fewer than two explicit comparison levels.")
    for k in (
        "batch",
        "project_accession",
        "tissue",
        "developmental_stage",
        "scientific_name",
        "library_strategy",
        "library_layout",
    ):
        if k == group:
            continue
        levels = defaultdict(set)
        for f in fields:
            if f[group] and f[k]:
                levels[f[group]].add(f[k])
        if len(levels) > 1 and not set.intersection(*levels.values()):
            warnings.append(
                "No shared " + k + " across observed groups. Check confounding."
            )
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
        paths = str(row.get("fastq_ftp") or "").split(";")
        sizes = str(row.get("fastq_bytes") or "").split(";")
        hashes = str(row.get("fastq_md5") or "").split(";")
        for i, path in enumerate(paths):
            path = path.removeprefix("ftp://")
            if (
                not re.fullmatch(
                    r"ftp\.sra\.ebi\.ac\.uk/vol1/fastq/[A-Za-z0-9_./-]+\.fastq\.gz",
                    path,
                )
                or ".." in path
            ):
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
