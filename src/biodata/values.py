"""Conservative handling of absent values shared by XML and row parsers."""

PLACEHOLDERS = {
    "nan",
    "n.a.",
    "not reported",
    "not available",
    "unspecified",
    "unavailable",
    "-",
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
}


def missing(value):
    text = str(value).strip().casefold()
    return text in PLACEHOLDERS or text.startswith("missing:")
