"""Turn flat triple rows into per-dataset, per-graph records."""
import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

SCHEMA = "https://schema.org/"


@dataclass(frozen=True)
class Value:
    """One value of a property. kind is "uri", "literal" or "bnode"."""
    text: str
    kind: str


def short_graph(iri):
    return iri.rsplit("/", 1)[-1]


def short_prop(iri):
    return iri.removeprefix(SCHEMA)


def load_rows(path):
    with Path(path).open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def build_records(rows):
    """Return {dataset: {graph: {property: [Value, ...]}}} without repeats."""
    records = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for row in rows:
        value = Value(row["o"], row["o_type"])
        bucket = records[row["d"]][short_graph(row["g"])][short_prop(row["p"])]
        if value not in bucket:
            bucket.append(value)
    return records
