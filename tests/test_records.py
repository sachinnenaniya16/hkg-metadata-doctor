from hkgdoctor.records import Value, build_records, short_graph, short_prop

DATASET = "https://doi.org/10.26165/juelich-data/abc"


def row(graph, prop, value, kind="literal"):
    return {
        "g": f"https://purls.helmholtz-metadaten.de/helmholtzkg/{graph}",
        "d": DATASET,
        "p": f"https://schema.org/{prop}",
        "o": value,
        "o_type": kind,
    }


def test_short_names():
    assert short_graph("https://purls.helmholtz-metadaten.de/helmholtzkg/DataCite") == "DataCite"
    assert short_prop("https://schema.org/name") == "name"


def test_groups_by_graph_and_property():
    rows = [row("DataCite", "name", "A"),
            row("JuelichData", "name", "A"),
            row("DataCite", "keywords", "x")]
    record = build_records(rows)[DATASET]
    assert set(record) == {"DataCite", "JuelichData"}
    assert record["DataCite"]["keywords"] == [Value("x", "literal")]


def test_repeated_values_are_collapsed():
    rows = [row("DataCite", "name", "A"), row("DataCite", "name", "A")]
    assert build_records(rows)[DATASET]["DataCite"]["name"] == [Value("A", "literal")]


def test_value_kind_is_kept():
    rows = [row("DataCite", "identifier", "https://doi.org/X", "uri"),
            row("DataCite", "identifier", "https://doi.org/x", "literal")]
    values = build_records(rows)[DATASET]["DataCite"]["identifier"]
    assert {v.kind for v in values} == {"uri", "literal"}
