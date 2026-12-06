"""Download the Juelich DATA slice of the Helmholtz Knowledge Graph.

Step 1 lists the dataset IRIs. Step 2 fetches their properties in small
batches, which avoids deep OFFSET paging on the Virtuoso endpoint.
"""
import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ENDPOINT = "https://virtuoso.unhide.helmholtz-metadaten.de/sparql"
LIST_QUERY = Path("queries/01_list_datasets.rq")
TRIPLES_QUERY = Path("queries/02_dataset_triples.rq")
OUT_DIR = Path("data/raw")


def run_query(session, query, endpoint=ENDPOINT, timeout=120, retries=3):
    """Run a SPARQL SELECT and return its bindings, retrying on failure."""
    for attempt in range(1, retries + 1):
        try:
            response = session.post(
                endpoint,
                data={"query": query},
                headers={"Accept": "application/sparql-results+json"},
                timeout=timeout,
            )
            response.raise_for_status()
            return response.json()["results"]["bindings"]
        except requests.RequestException as exc:
            if attempt == retries:
                raise
            wait = 2 ** attempt
            print(f"  attempt {attempt} failed ({exc.__class__.__name__}); "
                  f"retrying in {wait}s")
            time.sleep(wait)


def flatten(binding):
    """Turn one SPARQL binding into a flat dict, keeping value type info."""
    row = {}
    for var, cell in binding.items():
        row[var] = cell["value"]
        row[f"{var}_type"] = cell["type"]  # "uri", "literal" or "bnode"
        if "datatype" in cell:
            row[f"{var}_datatype"] = cell["datatype"]
        if "xml:lang" in cell:
            row[f"{var}_lang"] = cell["xml:lang"]
    return row


def batches(items, size):
    for start in range(0, len(items), size):
        yield items[start:start + size]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch-size", type=int, default=100)
    parser.add_argument("--expected-datasets", type=int, default=1428)
    parser.add_argument("--expected-rows", type=int, default=22069,
                        help="row count seen on QLever, used as a sanity check")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers["User-Agent"] = "hkg-metadata-doctor/0.1 (research prototype)"

    list_query = LIST_QUERY.read_text(encoding="utf-8")
    template = TRIPLES_QUERY.read_text(encoding="utf-8")

    dataset_ids = [b["d"]["value"] for b in run_query(session, list_query)]
    print(f"Found {len(dataset_ids)} datasets")

    rows = []
    for number, chunk in enumerate(batches(dataset_ids, args.batch_size), start=1):
        values = " ".join(f"<{iri}>" for iri in chunk)
        query = template.replace("__VALUES__", values)
        bindings = run_query(session, query)
        rows.extend(flatten(b) for b in bindings)
        print(f"batch {number}: {len(chunk)} datasets, {len(bindings)} rows "
              f"(total {len(rows)})")
        time.sleep(0.5)

    out_file = OUT_DIR / "hkg_juelich_triples.jsonl"
    with out_file.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    meta = {
        "endpoint": ENDPOINT,
        "queries": [str(LIST_QUERY), str(TRIPLES_QUERY)],
        "harvested_at_utc": datetime.now(timezone.utc).isoformat(),
        "datasets": len(dataset_ids),
        "rows": len(rows),
    }
    (OUT_DIR / "hkg_juelich_meta.json").write_text(
        json.dumps(meta, indent=2), encoding="utf-8")

    print(f"\nSaved {len(rows)} rows to {out_file}")
    if len(dataset_ids) != args.expected_datasets:
        print(f"NOTE: expected {args.expected_datasets} datasets, "
              f"got {len(dataset_ids)}")
    if len(rows) != args.expected_rows:
        print(f"NOTE: QLever showed {args.expected_rows} rows; difference is "
              f"{len(rows) - args.expected_rows:+d}. Check before trusting counts.")


if __name__ == "__main__":
    main()
