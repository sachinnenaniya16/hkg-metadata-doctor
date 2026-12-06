"""Run all checks on the harvested data and write a CSV report.

Usage (from the project root):
    PYTHONPATH=src python -m hkgdoctor.run
"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

from hkgdoctor.checks import run_checks
from hkgdoctor.compare import run_comparison
from hkgdoctor.records import build_records, load_rows


def write_csv(issues, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["dataset", "check", "severity", "graph", "detail"])
        for issue in issues:
            writer.writerow([issue.dataset, issue.check, issue.severity,
                             issue.graph, issue.detail])


def summary_table(issues):
    """Markdown table: issues and affected datasets per check."""
    rows = defaultdict(lambda: [0, set()])
    for issue in issues:
        entry = rows[(issue.check, issue.severity, issue.graph)]
        entry[0] += 1
        entry[1].add(issue.dataset)
    lines = ["| Check | Severity | Where | Issues | Datasets |",
             "| --- | --- | --- | ---: | ---: |"]
    for (check, severity, graph), (count, datasets) in sorted(rows.items()):
        lines.append(f"| {check} | {severity} | {graph} | {count} | {len(datasets)} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/raw/hkg_juelich_triples.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("data/processed/issues.csv"))
    args = parser.parse_args()

    records = build_records(load_rows(args.input))
    issues = run_checks(records) + run_comparison(records)
    write_csv(issues, args.out)

    print(f"{len(records)} datasets, {len(issues)} issues -> {args.out}\n")
    print(summary_table(issues))


if __name__ == "__main__":
    main()
