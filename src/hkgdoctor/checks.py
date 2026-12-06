"""Metadata quality checks on per-dataset records.

Each check takes a dataset IRI and its record ({graph: {property: [Value]}})
and returns a list of Issue objects. Checks only report; they never change data.
"""
import re
from dataclasses import dataclass

DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")
DATE_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")
ORCID_RE = re.compile(r"^https://orcid\.org/(\d{4}-\d{4}-\d{4}-\d{3}[\dX])$")
DOI_PREFIX_RE = re.compile(r"^https?://(dx\.)?doi\.org/", re.IGNORECASE)

PEOPLE_PROPERTIES = ("author", "creator")


@dataclass(frozen=True)
class Issue:
    dataset: str
    check: str
    severity: str  # "error", "warning" or "info"
    graph: str     # source graph, or "all" for cross-graph checks
    detail: str


def orcid_checksum_ok(orcid):
    """ISO 7064 mod 11-2 check, as documented by ORCID. Input like 0000-0002-1825-0097."""
    digits = orcid.replace("-", "")
    total = 0
    for char in digits[:-1]:
        total = (total + int(char)) * 2
    result = (12 - total % 11) % 11
    expected = "X" if result == 10 else str(result)
    return digits[-1] == expected


def check_identifier(dataset, record):
    issues = []
    for graph, props in record.items():
        values = props.get("identifier", [])
        if not values:
            issues.append(Issue(dataset, "identifier_missing", "error", graph, "no identifier"))
            continue
        for value in values:
            bare = DOI_PREFIX_RE.sub("", value.text)
            if not DOI_RE.match(bare):
                issues.append(Issue(dataset, "identifier_not_doi", "warning", graph, value.text))
        texts = {v.text for v in values}
        if len(texts) > 1 and len({t.lower() for t in texts}) == 1:
            kinds = sorted({v.kind for v in values})
            issues.append(Issue(dataset, "identifier_case_variants", "info", graph,
                                f"{len(texts)} spellings of one identifier ({', '.join(kinds)})"))
    return issues


def check_dates(dataset, record):
    issues = []
    for graph, props in record.items():
        texts = [v.text for v in props.get("datePublished", [])]
        valid = []
        for text in texts:
            if DATE_RE.match(text):
                valid.append(text)
            else:
                issues.append(Issue(dataset, "date_invalid", "error", graph, text))
        if len({len(t) for t in valid}) > 1:
            years = {t[:4] for t in valid}
            if len(years) > 1:
                issues.append(Issue(dataset, "date_conflict", "warning", graph,
                                    ", ".join(sorted(valid))))
            else:
                issues.append(Issue(dataset, "date_mixed_precision", "info", graph,
                                    ", ".join(sorted(valid))))
    return issues


def check_orcids(dataset, record):
    issues = []
    for graph, props in record.items():
        without = 0
        people = []
        for prop in PEOPLE_PROPERTIES:
            for value in props.get(prop, []):
                if value not in people:  # one person can be listed as author and creator
                    people.append(value)
        for value in people:
            if "orcid.org" not in value.text.lower():
                without += 1
                continue
            match = ORCID_RE.match(value.text)
            if not match:
                issues.append(Issue(dataset, "orcid_malformed", "warning", graph, value.text))
            elif not orcid_checksum_ok(match.group(1)):
                issues.append(Issue(dataset, "orcid_bad_checksum", "error", graph, value.text))
        if without:
            issues.append(Issue(dataset, "person_without_orcid", "info", graph,
                                f"{without} people without an ORCID"))
    return issues


def check_licence(dataset, record):
    if any(props.get("license") for props in record.values()):
        return []
    return [Issue(dataset, "licence_missing", "warning", "all", "no licence in any source graph")]


ENTITY_RE = re.compile(r"&(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);")
TEXT_FIELDS = ("name", "description")


def check_empty_values(dataset, record):
    """Flag properties whose value is an empty or blank literal."""
    issues = []
    for graph, props in record.items():
        for prop, values in props.items():
            empty = [v for v in values if v.kind == "literal" and not v.text.strip()]
            if empty:
                issues.append(Issue(dataset, "empty_value", "warning", graph,
                                    f"{prop}: {len(empty)} empty value(s)"))
    return issues


def check_html_entities(dataset, record):
    """Flag HTML entities such as &gt; left in name or description text."""
    issues = []
    for graph, props in record.items():
        for field in TEXT_FIELDS:
            for value in props.get(field, []):
                found = sorted(set(ENTITY_RE.findall(value.text)))
                if found:
                    issues.append(Issue(dataset, "html_entity_in_text", "info", graph,
                                        f"{field}: {', '.join(found)}"))
    return issues


ALL_CHECKS = (check_identifier, check_dates, check_orcids, check_licence,
              check_empty_values, check_html_entities)


def run_checks(records):
    """Run every check on every dataset and return a flat list of issues."""
    issues = []
    for dataset in sorted(records):
        for check in ALL_CHECKS:
            issues.extend(check(dataset, records[dataset]))
    return issues
