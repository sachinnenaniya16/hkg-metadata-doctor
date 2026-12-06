from hkgdoctor.compare import compare_sources
from hkgdoctor.records import Value

D = "https://doi.org/10.26165/juelich-data/abc"


def lit(text):
    return Value(text, "literal")


def orcid(text):
    return Value(f"https://orcid.org/{text}", "uri")


def names(issues):
    return {i.check for i in issues}


def test_identical_sources_give_no_issues():
    props = {"name": [lit("A  Title")], "datePublished": [lit("2025-10-10")]}
    other = {"name": [lit("a title")], "datePublished": [lit("2025-10-10")]}
    assert compare_sources(D, {"DataCite": props, "JuelichData": other}) == []


def test_single_source_is_skipped():
    assert compare_sources(D, {"DataCite": {"name": [lit("A")]}}) == []


def test_different_names_are_flagged():
    record = {"DataCite": {"name": [lit("A")]}, "JuelichData": {"name": [lit("B")]}}
    assert names(compare_sources(D, record)) == {"source_differs_name"}


def test_year_conflict_and_precision_difference():
    conflict = {"DataCite": {"datePublished": [lit("2024")]},
                "JuelichData": {"datePublished": [lit("2025-10-10")]}}
    assert names(compare_sources(D, conflict)) == {"source_differs_year"}
    precision = {"DataCite": {"datePublished": [lit("2025")]},
                 "JuelichData": {"datePublished": [lit("2025-10-10")]}}
    assert names(compare_sources(D, precision)) == {"source_differs_date_precision"}


def test_orcid_sets_that_differ_are_flagged():
    record = {"DataCite": {"author": [orcid("0000-0002-1825-0097")]},
              "JuelichData": {"author": [orcid("0000-0001-6591-9462")]}}
    assert names(compare_sources(D, record)) == {"source_differs_orcids"}
