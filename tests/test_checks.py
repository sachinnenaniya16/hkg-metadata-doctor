from hkgdoctor.checks import (check_dates, check_identifier, check_licence,
                              check_orcids, orcid_checksum_ok)
from hkgdoctor.records import Value

D = "https://doi.org/10.26165/juelich-data/abc"


def lit(text):
    return Value(text, "literal")


def iri(text):
    return Value(text, "uri")


def names(issues):
    return {issue.check for issue in issues}


def test_orcid_checksum():
    assert orcid_checksum_ok("0000-0002-1825-0097")
    assert not orcid_checksum_ok("0000-0002-1825-0098")


def test_identifier_case_variants():
    record = {"DataCite": {"identifier": [
        iri("https://doi.org/10.26165/JUELICH-DATA/ABC"),
        lit("https://doi.org/10.26165/juelich-data/abc")]}}
    assert names(check_identifier(D, record)) == {"identifier_case_variants"}


def test_identifier_not_doi():
    record = {"DataCite": {"identifier": [lit("hello")]}}
    assert "identifier_not_doi" in names(check_identifier(D, record))


def test_identifier_missing():
    assert names(check_identifier(D, {"DataCite": {}})) == {"identifier_missing"}


def test_mixed_precision_dates():
    record = {"DataCite": {"datePublished": [lit("2025"), lit("2025-10-10")]}}
    assert names(check_dates(D, record)) == {"date_mixed_precision"}


def test_conflicting_dates():
    record = {"DataCite": {"datePublished": [lit("2024"), lit("2025-10-10")]}}
    assert names(check_dates(D, record)) == {"date_conflict"}


def test_invalid_date():
    record = {"DataCite": {"datePublished": [lit("10/10/2025")]}}
    assert "date_invalid" in names(check_dates(D, record))


def test_bad_orcid_checksum():
    record = {"DataCite": {"author": [iri("https://orcid.org/0000-0002-1825-0098")]}}
    assert names(check_orcids(D, record)) == {"orcid_bad_checksum"}


def test_valid_orcid_gives_no_issue():
    record = {"DataCite": {"author": [iri("https://orcid.org/0000-0002-1825-0097")]}}
    assert check_orcids(D, record) == []


def test_person_without_orcid():
    node = iri("https://purls.helmholtz-metadaten.de/helmholtzkg/hkg:abc")
    record = {"DataCite": {"author": [node]}}
    assert names(check_orcids(D, record)) == {"person_without_orcid"}


def test_licence_missing_and_present():
    assert names(check_licence(D, {"DataCite": {}, "JuelichData": {}})) == {"licence_missing"}
    record = {"DataCite": {}, "JuelichData": {"license": [iri("https://creativecommons.org/licenses/by/4.0/")]}}
    assert check_licence(D, record) == []


def test_person_listed_as_author_and_creator_counts_once():
    orcid = iri("https://orcid.org/0000-0002-1825-0098")  # bad checksum
    record = {"JuelichData": {"author": [orcid], "creator": [orcid]}}
    assert len(check_orcids(D, record)) == 1


from hkgdoctor.checks import check_empty_values, check_html_entities  # noqa: E402


def test_empty_keyword_is_flagged():
    record = {"DataCite": {"keywords": [lit("")]}}
    assert names(check_empty_values(D, record)) == {"empty_value"}


def test_blank_only_counts_for_literals_and_non_empty_is_fine():
    record = {"DataCite": {"keywords": [lit("Physics")], "name": [lit("  ")]}}
    issues = check_empty_values(D, record)
    assert len(issues) == 1 and "name" in issues[0].detail


def test_html_entity_in_description():
    record = {"DataCite": {"description": [lit("a &gt; b and &amp; c")]}}
    issues = check_html_entities(D, record)
    assert names(issues) == {"html_entity_in_text"}
    assert "&gt;" in issues[0].detail


def test_plain_text_has_no_entity():
    record = {"DataCite": {"description": [lit("a > b & c")]}}
    assert check_html_entities(D, record) == []
