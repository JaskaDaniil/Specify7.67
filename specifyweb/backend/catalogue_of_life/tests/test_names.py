from specifyweb.backend.catalogue_of_life.taxon_import import ColName, col_link


def test_species_node_name_is_the_epithet():
    usage = {
        "id": "LPCQ",
        "status": "accepted",
        "name": {
            "scientificName": "Betula pendula",
            "authorship": "Roth",
            "rank": "species",
            "genus": "Betula",
            "specificEpithet": "pendula",
        },
    }
    name = ColName.from_usage(usage)
    assert name.node_name == "pendula"
    assert name.authorship == "Roth"
    assert name.label == "Betula pendula Roth"


def test_infraspecific_and_classification_names():
    assert ColName.from_simple({"name": "Betula pendula subsp. mandshurica", "rank": "subspecies"}).node_name == "mandshurica"
    assert ColName.from_simple({"name": "Betula pendula", "rank": "species"}).node_name == "pendula"
    assert ColName.from_simple({"name": "Betulaceae", "rank": "family"}).node_name == "Betulaceae"
    assert ColName.from_simple({"name": "Betula", "rank": "genus"}).node_name == "Betula"


def test_links_point_to_catalogue_of_life_or_checklistbank():
    assert col_link("3LR", "LPCQ") == "https://www.catalogueoflife.org/data/taxon/LPCQ"
    assert col_link("1141", "X") == "https://www.checklistbank.org/dataset/1141/taxon/X"
