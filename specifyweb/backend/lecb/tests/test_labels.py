import datetime

from specifyweb.backend.lecb.fields_config import LIVING_SUBSTRATES, PICKLISTS, SUBSTRATES
from specifyweb.backend.lecb.labels import code39_svg, format_date


def test_herbarium_dates_use_roman_months():
    date = datetime.date(1925, 6, 12)
    assert format_date(date, 1) == "12 VI 1925"
    assert format_date(date, 2) == "VI 1925"
    assert format_date(date, 3) == "1925"
    assert format_date(None, 1) == ""


def test_barcode_encodes_catalog_number():
    svg = code39_svg("LECB F 000001")
    assert svg.startswith("<svg") and 'aria-label="LECB F 000001"' in svg


def test_unsupported_characters_do_not_break_the_page():
    assert "no-barcode" in code39_svg("LECB № 1")


def test_living_substrates_are_in_the_pick_list():
    substrate = next(p for p in PICKLISTS if p["name"] == "Substrate")
    values = [value for value, _title in substrate["items"]]
    assert set(LIVING_SUBSTRATES) <= set(values)
    assert values == list(SUBSTRATES)
