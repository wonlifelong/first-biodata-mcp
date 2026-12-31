# Architecture and upstream contracts

The [official Python SDK](https://github.com/modelcontextprotocol/python-sdk) supplies MCPServer, generated JSON Schemas, validation and stdio. The client handles natural language. No LLM dependency or model credentials are required.

- server.py registers tools and envelopes. The five analysis and export tools accept in-memory public rows and perform no network calls.
- adapters.py separates GEO (gds), SRA (sra) and PubMed (pubmed) over [Entrez](https://www.ncbi.nlm.nih.gov/home/develop/api/). ESearch selects UIDs and ESummary supplies records. See [GEO programmatic access](https://www.ncbi.nlm.nih.gov/geo/info/geo_paccess.html). SRA XML fragments expose related identifiers.
- ENA uses [Portal advanced search](https://ena-docs.readthedocs.io/en/latest/retrieval/programmatic-access/advanced-search.html) and [Browser XML](https://ena-docs.readthedocs.io/en/latest/retrieval/programmatic-access/browser-api.html). Each page requests a bounded prefix plus one sentinel record. Changing indexes may shift records across pages. Deduplicate by accession.
- transport.py uses fixed HTTPS endpoints, no redirects, 15-second HTTP timeouts and a 4 MB decoded response cap per call. Each process spaces NCBI calls by 360 ms even with a key and ENA calls by one second as a conservative client choice. Observe [NCBI usage guidance](https://www.ncbi.nlm.nih.gov/books/NBK25497/) and [EMBL-EBI terms](https://www.ebi.ac.uk/about/terms-of-use/). Coordinate aggregate limits across processes sharing an IP or key. Transient failures get two retries with exponential delays. Long Retry-After values return actionable errors.
- Optional SQLite caches recognizable JSON responses by URL and public parameters for one hour. XML bypasses the cache. Credentials are excluded from request keys and provenance. Cached records can still be stale or fail later semantic checks. Disable BIODATA_CACHE to verify against the source.
- science.py normalizes fields, retains conflicts and computes checks from explicit labels. pandas renders CSV. No command execution, arbitrary URL fetching or file downloads are exposed as tools.

BioProject and BioSample have separate Entrez search adapters. Direct PRJ and SAM detail lookups still filter ENA runs. Expression Atlas and plant-specific adapters remain future work.
