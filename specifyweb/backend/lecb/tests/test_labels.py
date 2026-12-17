import datetime

from specifyweb.backend.lecb.fields_config import LIVING_SUBSTRATES, PICKLISTS, SUBSTRATES
from specifyweb.backend.lecb.labels import (
    barcode_svg, code128_bits, code128_values, collection_acronym, collection_caption,
    coordinates, format_date, italicize_latin,
)


def test_label_dates_are_day_month_year():
    date = datetime.date(2007, 7, 11)
    assert format_date(date, 1) == "11.07.2007"
    assert format_date(date, 2) == "07.2007"
    assert format_date(date, 3) == "2007"
    assert format_date(None, 1) == ""


def test_code128_set_b_for_catalog_numbers():
    # Start B, text, checksum
    values = code128_values("LECB F")
    assert values[0] == 104
    assert values[1:-1] == [ord(c) - 32 for c in "LECB F"]
    expected = (104 + sum(i * v for i, v in enumerate(values[1:-1], start=1))) % 103
    assert values[-1] == expected


def test_code128_numbers_use_set_b_too():
    assert code128_values("12")[:3] == [104, 17, 18]


def test_code128_bits_end_with_stop_and_termination_bar():
    bits = code128_bits("LECB F 000500")
    assert bits.endswith("11000111010" + "11")
    assert len(bits) == 11 * (len("LECB F 000500") + 3) + 2


def test_barcode_svg_and_unsupported_characters():
    svg = barcode_svg("LECB F 000500")
    assert svg.startswith("<svg") and 'aria-label="LECB F 000500"' in svg
    assert "no-barcode" in barcode_svg("LECB № 1")


def test_collection_caption_from_catalog_number():
    assert collection_acronym("LECB F 000500") == "LECB F"
    assert collection_acronym("LECB 0006080") == "LECB"
    assert collection_caption("LECB F") == "Mycological collection of Saint Petersburg State University"


def test_coordinates_have_four_decimals():
    class Locality:
        latitude1, longitude1 = 67, -88.123456
    assert coordinates(Locality) == "67.0000°N 88.1235°W"


def test_latin_names_in_biotope_are_italic():
    text = "thickets of the Calamagrostis epigeios on the bank of the Izhora river"
    html = italicize_latin(text, {"Calamagrostis"})
    assert "<i>Calamagrostis epigeios</i>" in html and "<i>Izhora" not in html


def test_living_substrates_are_in_the_pick_list():
    substrate = next(p for p in PICKLISTS if p["name"] == "Substrate")
    values = [value for value, _title in substrate["items"]]
    assert set(LIVING_SUBSTRATES) <= set(values)
    assert values == list(SUBSTRATES)


def test_numbers_without_acronym_get_a_generic_caption():
    class Collection:
        code, collectionname = "1", "1"
    assert collection_acronym("000000002", Collection) == "LECB"
    assert collection_caption(None, Collection) == "Herbarium of Saint Petersburg State University"
