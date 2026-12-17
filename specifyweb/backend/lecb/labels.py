"""Printable herbarium labels and barcode stickers for LECB specimens.

Two layouts on one HTML page, printed from the browser:

* ``label``   – herbarium label like in "HERBARIUM UNIVERSITATIS PETROPOLITANAE_Example.docx";
* ``barcode`` – stickers like in "штрихкоды LECB2.xlsm".

The barcode is Code 128 (set B).
"""

from __future__ import annotations

import re
from html import escape

# collections

# Catalog number prefix : collection name (from DataBaseLECB_10_2026).
COLLECTION_NAMES = {
    'LECB': 'Herbarium of vascular plants',
    'LECB B': 'Bryological herbarium',
    'LECB A': 'Phycological collection',
    'LECB F': 'Mycological collection',
    'LECB L': 'Lichenological collection',
}
UNIVERSITY = 'Saint Petersburg State University'
HERBARIUM_TITLE = 'HERBARIUM UNIVERSITATIS PETROPOLITANAE'

ACRONYM_RE = re.compile(r'^(LECB(?: [A-Z])?)(?=\s+\d)')


def collection_acronym(catalog_number: str, collection=None) -> str:
    """Prefix of the catalog number. For example 'LECB F 000500' -> 'LECB F'."""
    match = ACRONYM_RE.match(catalog_number or '')
    if match:
        return match.group(1)
    code = (getattr(collection, 'code', None) or '').strip()
    return code if code in COLLECTION_NAMES else 'LECB'


def _has_acronym(catalog_number: str, collection=None) -> bool:
    """Checks if we know the collection."""
    code = (getattr(collection, 'code', None) or '').strip()
    return bool(ACRONYM_RE.match(catalog_number or '')) or code in COLLECTION_NAMES


def collection_caption(acronym: str | None, collection=None) -> str:
    """Second line of the label. For example 'Mycological collection of Saint Petersburg State University'."""
    return f'{COLLECTION_NAMES.get(acronym or "", "Herbarium")} of {UNIVERSITY}'


# Code 128

# All 107 Code 128 symbols (1 - bar, 0 - space).
# 104 - Start B, 106 - Stop.
CODE128 = (
    '11011001100', '11001101100', '11001100110', '10010011000', '10010001100', '10001001100',
    '10011001000', '10011000100', '10001100100', '11001001000', '11001000100', '11000100100',
    '10110011100', '10011011100', '10011001110', '10111001100', '10011101100', '10011100110',
    '11001110010', '11001011100', '11001001110', '11011100100', '11001110100', '11101101110',
    '11101001100', '11100101100', '11100100110', '11101100100', '11100110100', '11100110010',
    '11011011000', '11011000110', '11000110110', '10100011000', '10001011000', '10001000110',
    '10110001000', '10001101000', '10001100010', '11010001000', '11000101000', '11000100010',
    '10110111000', '10110001110', '10001101110', '10111011000', '10111000110', '10001110110',
    '11101110110', '11010001110', '11000101110', '11011101000', '11011100010', '11011101110',
    '11101011000', '11101000110', '11100010110', '11101101000', '11101100010', '11100011010',
    '11101111010', '11001000010', '11110001010', '10100110000', '10100001100', '10010110000',
    '10010000110', '10000101100', '10000100110', '10110010000', '10110000100', '10011010000',
    '10011000010', '10000110100', '10000110010', '11000010010', '11001010000', '11110111010',
    '11000010100', '10001111010', '10100111100', '10010111100', '10010011110', '10111100100',
    '10011110100', '10011110010', '11110100100', '11110010100', '11110010010', '11011011110',
    '11011110110', '11110110110', '10101111000', '10100011110', '10001011110', '10111101000',
    '10111100010', '11110101000', '11110100010', '10111011110', '10111101110', '11101011110',
    '11110101110', '11010000100', '11010010000', '11010011100', '11000111010',
)
START_B, STOP = 104, 106
TERMINATION_BAR = '11'  # last bar after Stop


def code128_values(text: str) -> list[int] | None:
    """Symbol numbers of the barcode (start, text, checksum) in set B.
    Returns None if the text can't be encoded."""
    if not text or any(not 32 <= ord(char) <= 126 for char in text):
        return None
    values = [START_B] + [ord(char) - 32 for char in text]
    checksum = (values[0] + sum(i * value for i, value in enumerate(values[1:], start=1))) % 103
    return values + [checksum]


def code128_bits(text: str) -> str | None:
    """Barcode as a string of 1 and 0."""
    values = code128_values(text)
    if values is None:
        return None
    return ''.join(CODE128[value] for value in values) + CODE128[STOP] + TERMINATION_BAR


def barcode_svg(value: str) -> str:
    """Creates code 128 barcode svg."""
    bits = code128_bits(value)
    if bits is None:
        return f'<div class="no-barcode">{escape(value)}</div>'
    bars = ''.join(
        f'<rect x="{match.start()}" y="0" width="{len(match.group())}" height="40"/>'
        for match in re.finditer('1+', bits)
    )
    return (
        f'<svg class="barcode" viewBox="0 0 {len(bits)} 40" preserveAspectRatio="none" '
        f'shape-rendering="crispEdges" role="img" aria-label="{escape(value)}">{bars}</svg>'
    )


# data

def format_date(value, precision) -> str:
    """Label date: 11.07.2007, 07.2007 or 2007."""
    if value is None:
        return ''
    if precision == 3:
        return f'{value.year:04d}'
    if precision == 2:
        return f'{value.month:02d}.{value.year:04d}'
    return f'{value.day:02d}.{value.month:02d}.{value.year:04d}'


def agent_name(agent) -> str:
    """Format agent name. For example 'O.V. Morozova'."""
    if agent is None:
        return ''
    initials = [part[0] for part in re.findall(r'[^\s.]+', agent.firstname or '')]
    if agent.middleinitial:
        initials += [part[0] for part in re.findall(r'[^\s.]+', agent.middleinitial)]
    prefix = ''.join(f'{letter.upper()}.' for letter in initials)
    if agent.lastname:
        return f'{prefix} {agent.lastname}'.strip()
    return agent.firstname or ''


def coordinates(locality) -> str:
    """Format coordinates. For example '67.0000°N 88.0000°E'."""
    if locality is None or locality.latitude1 is None or locality.longitude1 is None:
        return ''
    lat, lon = float(locality.latitude1), float(locality.longitude1)
    return f"{abs(lat):.4f}°{'N' if lat >= 0 else 'S'} {abs(lon):.4f}°{'E' if lon >= 0 else 'W'}"


def _geography_path(locality) -> str:
    """Format geography path."""
    geography = getattr(locality, 'geography', None)
    names = []
    while geography is not None and geography.parent_id is not None:
        if (geography.rankid or 0) >= 200:  # country and lower
            names.append(geography.name)
        geography = geography.parent
    return ', '.join(reversed([name for name in names if name]))


def _current_determination(co):
    """Returns needed determination for taxon."""
    determinations = list(co.determinations.all())
    current = [d for d in determinations if d.iscurrent]
    return (current or determinations or [None])[0]


LATIN_BINOMIAL = re.compile(r'\b([A-Z][a-z]{2,})(\s+[a-z][a-z-]{2,})?\b')


def italicize_latin(text: str, genera: set[str]) -> str:
    """Makes Latin names in italics (only if the genus is in the taxon tree)."""
    out = []
    position = 0
    for match in LATIN_BINOMIAL.finditer(text):
        if match.group(1) not in genera:
            continue
        out.append(escape(text[position:match.start()]))
        out.append(f'<i>{escape(match.group(0))}</i>')
        position = match.end()
    out.append(escape(text[position:]))
    return ''.join(out)


def _taxon_name_html(taxon) -> str:
    """Makes name in italics, author stays upright."""
    if taxon is None:
        return ''
    name = escape(taxon.fullname or taxon.name or '')
    if (taxon.rankid or 0) >= 180:
        name = f'<i>{name}</i>'
    author = f' <span class="author">{escape(taxon.author)}</span>' if taxon.author else ''
    return name + author


def _genera_in_texts(texts) -> set[str]:
    """Finds genera from the texts in the taxon tree (one query for all labels)."""
    candidates = {match.group(1) for text in texts if text for match in LATIN_BINOMIAL.finditer(text)}
    if not candidates:
        return set()
    from specifyweb.specify.models import Taxon

    return set(Taxon.objects.filter(name__in=candidates, rankid=180).values_list('name', flat=True))


def label_data(co, genera: set[str] | None = None) -> dict:
    """All data of a label.
    Location - Locality Name and coordinates;
    Biotope - Locality and Habitat Notes (or Habitat if empty);
    Field no. - Collector number;
    GenBank - DNA Sequence;
    Leg - Collectors, Det - Determiner."""
    event = co.collectingevent
    locality = event.locality if event is not None else None
    attribute = event.collectingeventattribute if event is not None else None
    determination = _current_determination(co)
    genera = genera or set()

    location = (locality.localityname or '').strip() if locality is not None else ''
    if not location and locality is not None:
        location = _geography_path(locality)
    coords = coordinates(locality)

    biotope = ''
    if event is not None and (event.remarks or '').strip():
        biotope = event.remarks.strip()
    elif attribute is not None and (attribute.text3 or '').strip():
        biotope = attribute.text3.strip()

    substrate = (attribute.text1 or '').strip() if attribute is not None else ''
    host = attribute.hosttaxon if attribute is not None else None
    substrate_html = escape(substrate)
    if substrate and host is not None:
        substrate_html += f' of {_taxon_name_html(host)}'

    collectors = []
    if event is not None:
        collectors = [
            agent_name(c.agent) for c in sorted(event.collectors.all(), key=lambda c: c.ordernumber or 0)
        ]

    sequences = []
    for sequence in co.dnasequences.all():
        if sequence.genbankaccessionnumber:
            marker = f' ({sequence.targetmarker})' if sequence.targetmarker else ''
            sequences.append(f'{sequence.genbankaccessionnumber}{marker}')

    acronym = collection_acronym(co.catalognumber or '', co.collection)
    return {
        'catalog_number': escape(co.catalognumber or ''),
        'catalog_number_raw': co.catalognumber or '',
        'acronym': escape(acronym),
        'caption': escape(collection_caption(
            acronym if _has_acronym(co.catalognumber or '', co.collection) else None, co.collection,
        )),
        'taxon': _taxon_name_html(determination.taxon) if determination is not None else '',
        'location': escape(', '.join(part for part in (location, coords) if part)),
        'biotope': italicize_latin(biotope, genera),
        'substrate': substrate_html,
        'date': format_date(event.startdate, event.startdateprecision) if event is not None else '',
        'genbank': escape(', '.join(sequences)),
        'field_number': escape(event.stationfieldnumber or '') if event is not None else '',
        'collectors': escape(', '.join(name for name in collectors if name)),
        'determiner': escape(agent_name(determination.determiner)) if determination is not None else '',
    }


# markup

def _full_label(data: dict) -> str:
    """Label generation. Empty fields are skipped."""

    def field(caption, value):
        return f'<p class="field">{caption}: {value}</p>' if value else ''

    right = ''
    if data['genbank']:
        right += f'<p class="right small">GenBank {data["genbank"]}</p>'
    if data['field_number']:
        right += f'<p class="right">Field no.:{data["field_number"]}</p>'
    people = ''
    if data['collectors']:
        people += f'<p class="person"><span>Leg:</span>{data["collectors"]}</p>'
    if data['determiner']:
        people += f'<p class="person"><span>Det:</span>{data["determiner"]}</p>'
    return (
        '<article class="label">'
        f'<p class="center herbarium">{HERBARIUM_TITLE}</p>'
        f'<p class="center caption"><b>{data["caption"]}</b></p>'
        f'<p class="right">{data["catalog_number"]}</p>'
        f'<p class="center taxon">{data["taxon"] or "&nbsp;"}</p>'
        '<div class="body">'
        + field('Location', data['location'])
        + field('Biotope', data['biotope'])
        + field('Substrate', data['substrate'])
        + field('Collection date', data['date'])
        + '</div><div class="bottom">'
        + right + people
        + '</div></article>'
    )


def _sticker(data: dict) -> str:
    """Sticker generation."""
    return (
        '<article class="sticker">'
        f'<p class="university">{UNIVERSITY}</p>'
        f'<p class="herbarium">Herbarium {data["acronym"]}</p>'
        f'{barcode_svg(data["catalog_number_raw"])}'
        f'<p class="number">{data["catalog_number"]}</p>'
        '</article>'
    )


STYLE = '''
* { box-sizing: border-box; }
body { margin: 0; color: #000; background: #fff; }
p { margin: 0; }
.no-barcode { font: 8pt sans-serif; color: #b91c1c; }

/* Labels: 2 x 4 on A4, 97 x 65 mm (like in Word). */
.sheet-label { display: grid; grid-template-columns: repeat(2, 97mm); grid-auto-rows: 64.8mm;
  width: 194mm; margin: 0 auto; font-family: "Times New Roman", Times, serif; font-size: 10pt;
  line-height: 1.12; }
.label { border: 0.2mm solid #000; padding: 1.5mm 2.5mm 1.2mm; overflow: hidden; break-inside: avoid;
  display: flex; flex-direction: column; margin: -0.1mm 0 0 -0.1mm; }
.label .center { text-align: center; }
.label .right { text-align: right; }
.label .herbarium { margin-top: 0.5mm; }
.label .caption { margin-top: 0.3mm; }
.label .taxon { font-size: 12pt; font-weight: bold; margin-bottom: 1.5mm; }
.label .taxon .author { font-style: normal; }
.label .field { margin-top: 0.3mm; }
.label .bottom { margin-top: auto; }
.label .small { font-size: 9pt; }
.label .person { display: flex; }
.label .person span { flex: 0 0 8mm; }

/* Stickers: 4 x 10 on A4 (like in Excel). */
.sheet-barcode { display: grid; grid-template-columns: repeat(4, 48mm); grid-auto-rows: 26.5mm;
  width: 192mm; margin: 0 auto; }
.sticker { padding: 0.8mm 1.5mm; overflow: hidden; break-inside: avoid; outline: 0.1mm dashed #bbb;
  font-family: "Segoe UI", Arial, sans-serif; font-weight: bold; display: flex; flex-direction: column; }
.sticker .university { font-size: 5pt; text-align: center; line-height: 1.2; }
.sticker .herbarium { font-size: 11.5pt; text-align: center; line-height: 1.15; }
.sticker .barcode { display: block; width: 100%; height: 8.5mm; margin-top: 0.5mm; }
.sticker .number { font-size: 8pt; line-height: 1.2; margin-top: 0.3mm; }

.toolbar { font-family: system-ui, sans-serif; padding: 12px 16px; background: #f3f4f6;
  border-bottom: 1px solid #d1d5db; display: flex; flex-wrap: wrap; gap: 12px; align-items: center; }
.toolbar button { font: inherit; padding: 6px 16px; border-radius: 6px; border: 1px solid #2563eb;
  background: #2563eb; color: #fff; cursor: pointer; }
.toolbar .hint { color: #4b5563; font-size: 14px; }
.toolbar .group { display: flex; gap: 4px; align-items: center; }
.toolbar .group span.caption { color: #374151; margin-right: 4px; }
.toolbar a.option { padding: 5px 12px; border-radius: 6px; border: 1px solid #9ca3af; color: #111827;
  text-decoration: none; background: #fff; font-size: 14px; }
.toolbar a.option.active { background: #111827; color: #fff; border-color: #111827; }
@media screen { main { padding: 6mm 0; } }
@media print { .toolbar { display: none; } .sticker { outline: none; } }
'''

PAGE_STYLE = {
    'label': '@page { size: A4; margin: 10mm; }',
    'a4': '@page { size: A4; margin: 9mm; }',
}

# Sticker formats. "a4" - sheet for usual printer, others - label printer (one sticker per page).
STICKER_SIZES = {
    'a4': ('A4 sheet, 4 × 10', 'Лист A4, 4 × 10'),
    '58x40': ('Label printer 58 × 40 mm', 'Принтер этикеток 58 × 40 мм'),
    '58x30': ('Label printer 58 × 30 mm', 'Принтер этикеток 58 × 30 мм'),
    '40x25': ('Label printer 40 × 25 mm', 'Принтер этикеток 40 × 25 мм'),
}


def _roll_style(size: str) -> str:
    width, height = (int(part) for part in size.split('x'))
    return (
        f'@page {{ size: {width}mm {height}mm; margin: 0; }}'
        f'.sheet-barcode {{ grid-template-columns: {width}mm; grid-auto-rows: {height}mm; width: {width}mm; }}'
        f'.sticker {{ justify-content: center; padding: 1.5mm 2mm; }}'
        f'.sticker .barcode {{ height: {round(height * 0.4)}mm; }}'
        '@media print { .sticker { break-after: page; } }'
    )


def render_labels(objects, mode: str = 'label', size: str = 'a4', base_query: str = '') -> str:
    """Render the printable page.
    ``base_query`` - selected specimens, used for the switches on the toolbar."""
    objects = list(objects)
    size = size if size in STICKER_SIZES else 'a4'
    genera = set()
    if mode != 'barcode':
        mode = 'label'
        texts = []
        for co in objects:
            event = co.collectingevent
            if event is not None:
                texts.append(event.remarks)
                attribute = event.collectingeventattribute
                if attribute is not None:
                    texts.append(attribute.text3)
        genera = _genera_in_texts(texts)
    data = [label_data(co, genera) for co in objects]

    if mode == 'barcode':
        body = ''.join(_sticker(item) for item in data)
        title = 'LECB barcodes'
        page_style = PAGE_STYLE['a4'] if size == 'a4' else _roll_style(size)
    else:
        body = ''.join(_full_label(item) for item in data)
        title = 'LECB labels'
        page_style = PAGE_STYLE['label']

    def link(label: str, active: bool, new_mode: str, new_size: str = size) -> str:
        href = f'?{base_query}&mode={new_mode}&size={new_size}' if base_query else '#'
        return f'<a class="option{" active" if active else ""}" href="{escape(href)}">{label}</a>'

    toolbar = (
        '<div class="toolbar">'
        '<button type="button" onclick="window.print()">Print / Печать</button>'
        '<div class="group"><span class="caption">Print / Печатать:</span>'
        + link('Labels / Этикетки', mode == 'label', 'label')
        + link('Barcodes / Штрихкоды', mode == 'barcode', 'barcode')
        + '</div>'
    )
    if mode == 'barcode':
        toolbar += '<div class="group"><span class="caption">Format / Формат:</span>' + ''.join(
            link(f'{en} / {ru}', key == size, 'barcode', key)
            for key, (en, ru) in STICKER_SIZES.items()
        ) + '</div>'
    page_hint = 'A4' if mode == 'label' or size == 'a4' else size.replace('x', ' × ') + ' mm'
    toolbar += (
        f'<span class="hint">{len(data)} · {page_hint}. Scale 100 %, disable "Headers and footers" / '
        'масштаб 100 %, отключите колонтитулы.</span></div>'
    )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<title>{title}</title><style>{page_style}{STYLE}</style></head><body>'
        f'{toolbar}<main class="sheet sheet-{"barcode" if mode == "barcode" else "label"}">{body}</main>'
        '</body></html>'
    )
