"""Only adapters supply URLs. Store successful public responses for one hour."""

import hashlib
import json
import os
import sqlite3
import threading
import time
from contextlib import closing
from email.utils import parsedate_to_datetime

import httpx

lock = threading.Lock()
next_start = {}
client = httpx.Client(timeout=15, follow_redirects=False)


def cacheable(url, body):
    # Cache only recognized JSON structures. XML must pass identity checks on every retrieval.
    if "/xml/" in url:
        return False
    try:
        data = json.loads(body)
    except (ValueError, UnicodeError):
        return False
    if isinstance(data, list):
        return all(isinstance(row, dict) and row.get("run_accession") for row in data)
    if not isinstance(data, dict) or data.get("error"):
        return False
    if "esearchresult" in data:
        result = data["esearchresult"]
        return (
            isinstance(result, dict)
            and "idlist" in result
            and not result.get("errorlist")
        )
    result = data.get("result")
    return isinstance(result, dict) and not any(
        isinstance(v, dict) and "error" in v for v in result.values()
    )


def get(url, params, trace):
    ncbi = "ncbi.nlm.nih.gov" in url
    params = dict(params)
    key = hashlib.sha256(json.dumps([url, params], sort_keys=True).encode()).hexdigest()
    event = dict(endpoint=url, parameters=params.copy(), cached=False)
    trace.append(event)
    path = os.getenv("BIODATA_CACHE")
    if path:
        with closing(sqlite3.connect(path)) as db, db:
            db.execute(
                "create table if not exists metadata(k text primary key,t real,data blob)"
            )
            row = db.execute(
                "select t,data from metadata where k=? and t>?",
                (key, time.time() - 3600),
            ).fetchone()
            if row and cacheable(url, row[1]):
                event.update(cached=True, retrieved=row[0])
                return row[1]
    if ncbi:
        params["tool"] = "first-biodata-mcp"
        for name in ("email", "api_key"):
            if value := os.getenv("NCBI_" + name.upper()):
                params[name] = value
    for attempt in range(3):
        delay = 2**attempt
        with lock:
            time.sleep(max(0, next_start.get(ncbi, 0) - time.monotonic()))
            next_start[ncbi] = time.monotonic() + (0.36 if ncbi else 1.0)
        try:
            with client.stream("GET", url, params=params) as response:
                code = response.status_code
                event.update(status=code, attempts=attempt + 1)
                if code == 200:
                    body = bytearray()
                    for chunk in response.iter_bytes(65536):
                        body.extend(chunk)
                        if len(body) > 4_000_000:
                            raise ValueError(
                                "Metadata exceeds 4 MB. Reduce limit or narrow your query."
                            )
                    event["retrieved"] = time.time()
                    if path and cacheable(url, body):
                        with closing(sqlite3.connect(path)) as db, db:
                            db.execute(
                                "insert or replace into metadata values(?,?,?)",
                                (key, event["retrieved"], body),
                            )
                    return bytes(body)
                if code not in (408, 429, 500, 502, 503, 504):
                    raise ValueError(
                        f"HTTP {code}. Check public accession, query fields and credentials."
                    )
                if header := response.headers.get("retry-after"):
                    try:
                        wait = (
                            int(header)
                            if header.isdigit()
                            else parsedate_to_datetime(header).timestamp() - time.time()
                        )
                    except (TypeError, ValueError, OverflowError, OSError):
                        raise ValueError(
                            "Invalid retry interval. Retry later."
                        ) from None
                    delay = max(delay, wait)
                    if delay > 30:
                        raise ValueError(
                            f"Service busy. Retry after {int(delay) + 1} seconds."
                        )
        except httpx.TransportError:
            pass
        if attempt < 2:
            time.sleep(delay)
    raise ValueError(
        "Network or rate limit failure after three attempts. Check connection and retry later."
    )
