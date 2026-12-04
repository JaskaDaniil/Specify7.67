"""
Field and pick list configuration for the LECB.

The configuration is applied automatically by the ``lecb`` migrations.
"""

# Values of the substrate pick list that describe a living organism. When one
# of them is chosen the form additionally shows "Substrate host (taxon)",
# linked to the Taxon tree.
LIVING_SUBSTRATES = (
    "on another organism",
    "on tree trunk",
    "on bark",
    "on branches",
    "on leaves",
    "on mosses",
    "on lichens",
    "on fungi",
)

SUBSTRATES = (
    "on soil",
    "on sand",
    "on peat",
    "on rock",
    "on calcareous rock",
    "on decaying wood",
    "on plant debris",
    "on dung",
    "on artificial substrate",
    "in water",
    *LIVING_SUBSTRATES,
)

# Index Herbariorum acronyms of herbaria that most often hold duplicates of
# LECB gatherings. The list is editable: a new acronym typed in the form is
# offered to be added to the list.
DUPLICATE_HERBARIA = (
    ("LE", "LE — Komarov Botanical Institute, St Petersburg"),
    ("MW", "MW — Moscow State University"),
    ("MHA", "MHA — Main Botanical Garden, Moscow"),
    ("PZV", "PZV — Petrozavodsk State University"),
    ("PTZ", "PTZ — Karelian Research Centre, Petrozavodsk"),
    ("KPABG", "KPABG — Polar-Alpine Botanical Garden, Kirovsk"),
    ("SYKO", "SYKO — Institute of Biology, Syktyvkar"),
    ("NS", "NS — Central Siberian Botanical Garden, Novosibirsk"),
    ("TK", "TK — Tomsk State University"),
    ("VLA", "VLA — Botanical Garden-Institute, Vladivostok"),
    ("KW", "KW — Kholodny Institute of Botany, Kyiv"),
    ("H", "H — University of Helsinki"),
    ("TUR", "TUR — University of Turku"),
    ("OULU", "OULU — University of Oulu"),
    ("TU", "TU — University of Tartu"),
    ("UPS", "UPS — Uppsala University"),
    ("S", "S — Swedish Museum of Natural History"),
    ("O", "O — University of Oslo"),
    ("B", "B — Botanic Garden Berlin"),
    ("K", "K — Royal Botanic Gardens, Kew"),
    ("P", "P — Muséum national d'Histoire naturelle, Paris"),
)

COLLECTION_TYPES = (
    ("Herbarium of vascular plants", "Гербарий сосудистых растений (LECB)"),
    ("Bryological herbarium", "Гербарий мхов (LECB B)"),
    ("Phycological collection", "Альгологическая коллекция (LECB A)"),
    ("Mycological collection", "Микологическая коллекция (LECB F)"),
    ("Lichenological collection", "Лихенологическая коллекция (LECB L)"),
)

PICKLISTS = (
    {
        "name": "Substrate",
        "items": [(value, value) for value in SUBSTRATES],
    },
    {
        "name": "DuplicateHerbaria",
        "items": list(DUPLICATE_HERBARIA),
    },
    {
        "name": "LECBCollectionType",
        "items": [(value, f"{value} / {title}") for value, title in COLLECTION_TYPES],
    },
)

FIELDS = {
    "collectionobject": {
        "catalogNumber": {
            "desc": "LECB catalog number: collection acronym and number, e.g. "
                    "LECB 0001234 or LECB F 000500. Leave the ###### placeholder "
                    "to get the next free number automatically.",
        },
        "text3": {
            "name": "Duplicates in other herbaria",
            "desc": "Index Herbariorum acronyms of herbaria that hold duplicates "
                    "of this gathering. Several acronyms can be separated by commas.",
            "picklist": "DuplicateHerbaria",
        },
        "text4": {
            "name": "Label transcription",
            "desc": "Full text of the original label exactly as written.",
        },
        "text5": {
            "name": "Duplicate numbers in other herbaria",
            "desc": "Catalog numbers of the duplicates in other herbaria, each with "
                    "the herbarium acronym, e.g. LE 01012345; MW 0123456.",
        },
        "remarks": {"name": "Remarks", "desc": "Other information about the specimen."},
        "exsiccataItems": {"name": "Exsiccatae", "desc": "Exsiccata (replicated collection) the specimen belongs to."},
        "collectionObjectCitations": {
            "name": "Publications citing the specimen",
            "desc": "Publications in which the specimen is cited.",
        },
    },
    "collectingevent": {
        "stationFieldNumber": {
            "name": "Collector number",
            "desc": "Number given to the gathering by the collector.",
        },
        "verbatimLocality": {
            "name": "Locality as on label",
            "desc": "Locality exactly as written on the label (original language and spelling).",
        },
        "collectingTrip": {"name": "Expedition", "desc": "Expedition during which the specimen was collected."},
        "collectingEventAttribute": {"name": "Habitat and substrate", "desc": "Habitat, substrate and host."},
    },
    "collectingeventattribute": {
        "text3": {"name": "Habitat", "desc": "Habitat as described by the collector."},
        "text1": {
            "name": "Substrate",
            "desc": "Substrate on which the specimen grew. For a living substrate "
                    "the host taxon can be selected from the Taxon tree.",
            "picklist": "Substrate",
        },
        "hostTaxon": {
            "name": "Substrate host (taxon)",
            "desc": "Organism on which the specimen grew, e.g. Betula for "
                    "'on tree trunk of Betula'. Leave empty if unknown.",
        },
    },
    "agent": {
        "dateOfBirth": {
            "name": "Date of birth",
            "desc": "Full date, month and year, or year only.",
        },
        "dateOfDeath": {
            "name": "Date of death",
            "desc": "Full date, month and year, or year only.",
        },
        "jobTitle": {"name": "Position / place of work", "desc": "Position and place of work."},
        "url": {"name": "Web page", "desc": "Biography or profile page."},
        "remarks": {
            "name": "Biography and notes",
            "desc": "Places of work, expeditions, collections and other notes.",
        },
    },
    "referencework": {
        "doi": {"name": "DOI", "desc": "Digital Object Identifier, e.g. 10.1000/xyz123."},
        "url": {
            "name": "Online link",
            "desc": "Link to the publication, e.g. in an online library for historical works.",
        },
    },
    "geography": {
        "commonName": {"name": "Name (Russian)", "desc": "Russian name of the geographic object."},
        "text1": {
            "name": "Name (original language)",
            "desc": "Name in the local language, e.g. Finnish, Karelian or Swedish, "
                    "with the language in brackets.",
        },
        "text2": {
            "name": "Historical and other names",
            "desc": "Historical names and spelling variants, with years and language.",
        },
    },
    "collection": {
        "collectionType": {
            "name": "Collection Type",
            "desc": "Herbarium section of the collection.",
            "picklist": "LECBCollectionType",
        },
    },
}
