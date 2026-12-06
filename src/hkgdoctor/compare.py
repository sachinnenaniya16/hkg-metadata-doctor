"""Compare what the two source graphs say about the same dataset."""
import re

from hkgdoctor.checks import DATE_RE, ORCID_RE, PEOPLE_PROPERTIES, Issue

SOURCE_A = "DataCite"
SOURCE_B = "JuelichData"
PAIR = f"{SOURCE_A} vs {SOURCE_B}"


def normalise(text):
    return re.sub(r"\s+", " ", text).strip().casefold()


def normalised_texts(props, name):
    return {normalise(v.text) for v in props.get(name, [])}


def short(items, width=70):
    return [item[:width] for item in sorted(items)[:3]]


def orcids(props):
    found = set()
    for prop in PEOPLE_PROPERTIES:
        for value in props.get(prop, []):
            match = ORCID_RE.match(value.text)
            if match:
                found.add(match.group(1))
    return found


def compare_sources(dataset, record):
    """Return issues for fields where the two graphs disagree."""
    if SOURCE_A not in record or SOURCE_B not in record:
        return []
    a, b = record[SOURCE_A], record[SOURCE_B]
    issues = []

    for field in ("name", "description", "keywords", "identifier"):
        left, right = normalised_texts(a, field), normalised_texts(b, field)
        if left != right:
            detail = (f"only {SOURCE_A}: {short(left - right)} | "
                      f"only {SOURCE_B}: {short(right - left)}")
            issues.append(Issue(dataset, f"source_differs_{field}", "warning", PAIR, detail))

    dates_a = {v.text for v in a.get("datePublished", []) if DATE_RE.match(v.text)}
    dates_b = {v.text for v in b.get("datePublished", []) if DATE_RE.match(v.text)}
    if dates_a and dates_b and dates_a != dates_b:
        years_a, years_b = {d[:4] for d in dates_a}, {d[:4] for d in dates_b}
        if years_a != years_b:
            issues.append(Issue(dataset, "source_differs_year", "warning", PAIR,
                                f"{SOURCE_A}: {sorted(dates_a)} | {SOURCE_B}: {sorted(dates_b)}"))
        else:
            issues.append(Issue(dataset, "source_differs_date_precision", "info", PAIR,
                                f"{SOURCE_A}: {sorted(dates_a)} | {SOURCE_B}: {sorted(dates_b)}"))

    ids_a, ids_b = orcids(a), orcids(b)
    if (ids_a or ids_b) and ids_a != ids_b:
        issues.append(Issue(dataset, "source_differs_orcids", "warning", PAIR,
                            f"only {SOURCE_A}: {sorted(ids_a - ids_b)[:3]} | "
                            f"only {SOURCE_B}: {sorted(ids_b - ids_a)[:3]}"))
    return issues


def run_comparison(records):
    issues = []
    for dataset in sorted(records):
        issues.extend(compare_sources(dataset, records[dataset]))
    return issues
