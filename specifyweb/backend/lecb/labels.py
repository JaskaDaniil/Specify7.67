"""Printable herbarium labels and barcode stickers for LECB specimens.

Two layouts are produced as a self-contained HTML page that is printed from the browser:

* ``label``   – full herbarium label;
* ``barcode`` – small stickers with a Code 39 barcode and the catalog number.

The barcode encodes the full catalog number (for example ``LECB F 000001``).
"""

from __future__ import annotations

import re
from html import escape

CODE39 = {
    '0': '101001101101', '1': '110100101011', '2': '101100101011',
    '3': '110110010101', '4': '101001101011', '5': '110100110101',
    '6': '101100110101', '7': '101001011011', '8': '110100101101',
    '9': '101100101101', 'A': '110101001011', 'B': '101101001011',
    'C': '110110100101', 'D': '101011001011', 'E': '110101100101',
    'F': '101101100101', 'G': '101010011011', 'H': '110101001101',
    'I': '101101001101', 'J': '101011001101', 'K': '110101010011',
    'L': '101101010011', 'M': '110110101001', 'N': '101011010011',
    'O': '110101101001', 'P': '101101101001', 'Q': '101010110011',
    'R': '110101011001', 'S': '101101011001', 'T': '101011011001',
    'U': '110010101011', 'V': '100110101011', 'W': '110011010101',
    'X': '100101101011', 'Y': '110010110101', 'Z': '100110110101',
    '-': '100101011011', '.': '110010101101', ' ': '100110101101',
    '$': '100100100101', '/': '100100101001', '+': '100101001001',
    '%': '101001001001', '*': '100101101101',
}

MONTHS = ('I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII')


def code39_svg(value):
    """Creates code 39 barcode svg."""

    encoded = f'*{value.upper()}*'
    if any(char not in CODE39 for char in encoded):
        return f'<div class="no-barcode">{escape(value)}</div>'
    bits = '0'.join(CODE39[char] for char in encoded)
    bars = ''.join(
        f'<rect x="{match.start()}" y="0" width="{len(match.group())}" height="40"/>'
        for match in re.finditer('1+', bits)
    )
    return (
        f'<svg class="barcode" viewBox="0 0 {len(bits)} 40" preserveAspectRatio="none" '
        f'role="img" aria-label="{escape(value)}">{bars}</svg>'
    )


def format_date(value, precision):
    """Herbarium style date: 12 VI 1925, VI 1925 or 1925."""

    if value is None:
        return ''
    if precision == 3:
        return str(value.year)
    if precision == 2:
        return f'{MONTHS[value.month - 1]} {value.year}'
    return f'{value.day} {MONTHS[value.month - 1]} {value.year}'


def _taxon_html(taxon):
    """Makes part in italics."""

    if taxon is None:
        return ''
    full = escape(taxon.fullname or taxon.name or '')
    if (taxon.rankid or 0) >= 180:
        full = f'<i>{full}</i>'
    author = f' {escape(taxon.author)}' if taxon.author else ''
    return full + author


def _agent_name(agent):
    """Format agent name."""

    if agent is None:
        return ''
    if agent.firstname and agent.lastname:
        initials = ''.join(f'{part[0]}.' for part in agent.firstname.split() if part)
        middle = f'{agent.middleinitial}.' if agent.middleinitial else ''
        return f'{initials}{middle} {agent.lastname}'.strip()
    return agent.lastname or agent.firstname or ''


def _current_determination(co):
    """Returns needed determination for taxon."""

    determinations = list(co.determinations.all())
    current = [d for d in determinations if d.iscurrent]
    return (current or determinations or [None])[0]


def _geography_path(locality):
    """Format geography path."""

    geography = getattr(locality, 'geography', None)
    names = []
    while geography is not None and geography.parent_id is not None:
        if (geography.rankid or 0) >= 200:
            names.append(geography.name)
        geography = geography.parent
    return ', '.join(reversed([n for n in names if n]))


def _coordinates(locality):
    """Format geography coordinates."""

    if locality is None or locality.latitude1 is None or locality.longitude1 is None:
        return ''
    lat, lon = float(locality.latitude1), float(locality.longitude1)
    return f"{abs(lat):.5f}°{'N' if lat >= 0 else 'S'} {abs(lon):.5f}°{'E' if lon >= 0 else 'W'}"


def label_data(co):
    """All date of a label."""

    event = co.collectingevent
    locality = event.locality if event is not None else None
    attribute = event.collectingeventattribute if event is not None else None
    determination = _current_determination(co)

    substrate = (attribute.text1 or '') if attribute is not None else ''
    host = attribute.hosttaxon if attribute is not None else None
    if substrate and host is not None:
        substrate_html = f'{escape(substrate)} of {_taxon_html(host)}'
    else:
        substrate_html = escape(substrate)

    collectors = []
    if event is not None:
        collectors = [
            _agent_name(c.agent)
            for c in sorted(event.collectors.all(), key=lambda c: c.ordernumber or 0)
        ]

    locality_parts = [
        _geography_path(locality),
        locality.localityname if locality is not None else '',
    ]
    return {
        'catalog_number': co.catalognumber or '',
        'collection': co.collection.collectionname if co.collection_id else '',
        'taxon': _taxon_html(determination.taxon) if determination is not None else '',
        'determiner': _agent_name(determination.determiner) if determination is not None else '',
        'determined': format_date(determination.determineddate, determination.determineddateprecision)
        if determination is not None else '',
        'locality': escape(', '.join(p for p in locality_parts if p)),
        'verbatim_locality': escape(event.verbatimlocality or '') if event is not None else '',
        'coordinates': _coordinates(locality),
        'habitat': escape(attribute.text3 or '') if attribute is not None else '',
        'substrate': substrate_html,
        'date': format_date(event.startdate, event.startdateprecision) if event is not None else '',
        'collectors': escape(', '.join(c for c in collectors if c)),
        'collector_number': escape(event.stationfieldnumber or '') if event is not None else '',
    }


def _full_label(data):
    """Label generation."""

    def line(label, value):
        return f'<div class="row"><span class="key">{label}</span> {value}</div>' if value else ''

    collectors = data['collectors']
    if data['collector_number']:
        collectors = f"{collectors} № {data['collector_number']}".strip()
    determination = ', '.join(p for p in (data['determiner'], data['determined']) if p)
    return (
        '<article class="label">'
        '<header><div class="institution">Herbarium of Saint Petersburg State University'
        '<br><span>Гербарий Санкт-Петербургского государственного университета</span></div>'
        f'<div class="collection">{escape(data["collection"])}</div></header>'
        f'<div class="taxon">{data["taxon"] or "&nbsp;"}</div>'
        + line('Locality:', data['locality'])
        + line('', f'<span class="verbatim">{data["verbatim_locality"]}</span>' if data['verbatim_locality'] else '')
        + line('Coordinates:', data['coordinates'])
        + line('Habitat:', data['habitat'])
        + line('Substrate:', data['substrate'])
        + '<div class="row two">'
        + (f'<span><span class="key">Leg.</span> {collectors}</span>' if collectors else '<span></span>')
        + (f'<span>{data["date"]}</span>' if data['date'] else '')
        + '</div>'
        + line('Det.', determination)
        + f'<footer>{code39_svg(data["catalog_number"])}'
        f'<div class="number">{escape(data["catalog_number"])}</div></footer>'
        '</article>'
    )


def _sticker(data):
    """Sticker generation."""

    return (
        '<article class="sticker">'
        f'{code39_svg(data["catalog_number"])}'
        f'<div class="number">{escape(data["catalog_number"])}</div>'
        '</article>'
    )

# Some CSS code
STYLE = '''
@page { size: A4; margin: 8mm; }
* { box-sizing: border-box; }
body { font-family: "Times New Roman", Times, serif; margin: 0; color: #000; background: #fff; }
.toolbar { font-family: system-ui, sans-serif; padding: 12px 16px; background: #f3f4f6;
  border-bottom: 1px solid #d1d5db; display: flex; gap: 12px; align-items: center; }
.toolbar button { font: inherit; padding: 6px 16px; border-radius: 6px; border: 1px solid #2563eb;
  background: #2563eb; color: #fff; cursor: pointer; }
.toolbar .hint { color: #4b5563; font-size: 14px; }
.sheet { display: grid; gap: 4mm; padding: 4mm; }
.sheet-label { grid-template-columns: repeat(2, 1fr); }
.sheet-barcode { grid-template-columns: repeat(4, 1fr); }
.label { border: 1px solid #000; padding: 3mm 4mm; min-height: 70mm; font-size: 9.5pt;
  line-height: 1.3; break-inside: avoid; display: flex; flex-direction: column; gap: 1mm; }
.label header { text-align: center; border-bottom: 1px solid #000; padding-bottom: 1.5mm; }
.institution { font-weight: bold; font-size: 9pt; text-transform: uppercase; }
.institution span { font-weight: normal; text-transform: none; font-size: 8pt; }
.collection { font-size: 8.5pt; }
.taxon { font-size: 12pt; font-weight: bold; margin: 1mm 0; }
.key { font-weight: bold; }
.verbatim { font-style: italic; }
.row.two { display: flex; justify-content: space-between; gap: 4mm; }
.label footer { margin-top: auto; text-align: center; }
.barcode { display: block; width: 100%; max-width: 70mm; height: 11mm; margin: 0 auto; }
.number { font-family: "Courier New", monospace; font-size: 10pt; font-weight: bold; letter-spacing: .05em; }
.sticker { border: 1px dashed #999; padding: 2mm 3mm; text-align: center; break-inside: avoid; }
.sticker .barcode { height: 10mm; max-width: 40mm; }
.no-barcode { font-size: 8pt; color: #b91c1c; }
@media print { .toolbar { display: none; } .sheet { padding: 0; } }
'''


# Sticker formats for barcode printing. "a4" prints a sheet of stickers on a normal printer;
# the others print one sticker per page.
STICKER_SIZES = {
    'a4': ('A4 sheet, 4 per row', 'Лист A4, по 4 в ряд'),
    '58x40': ('Label printer 58 × 40 mm', 'Принтер этикеток 58 × 40 мм'),
    '58x30': ('Label printer 58 × 30 mm', 'Принтер этикеток 58 × 30 мм'),
    '40x25': ('Label printer 40 × 25 mm', 'Принтер этикеток 40 × 25 мм'),
}

TOOLBAR_STYLE = '''
.toolbar { flex-wrap: wrap; }
.toolbar .group { display: flex; gap: 4px; align-items: center; }
.toolbar .group span.caption { color: #374151; margin-right: 4px; }
.toolbar a.option { padding: 5px 12px; border-radius: 6px; border: 1px solid #9ca3af; color: #111827;
  text-decoration: none; background: #fff; font-size: 14px; }
.toolbar a.option.active { background: #111827; color: #fff; border-color: #111827; }
'''


def _roll_style(size):
    width, height = (int(part) for part in size.split('x'))
    return (
        f'@page {{ size: {width}mm {height}mm; margin: 0; }}'
        '@media print { body { margin: 0; } .sheet { display: block; padding: 0; }'
        f' .sticker {{ width: {width}mm; height: {height}mm; border: none; padding: 1.5mm;'
        ' display: flex; flex-direction: column; justify-content: center; break-after: page; } }'
        f' .sticker .barcode {{ max-width: {width - 6}mm; height: {round(height * 0.45)}mm; }}'
        '.sheet-roll { grid-template-columns: repeat(auto-fill, minmax(60mm, 1fr)); }'
    )


def render_labels(objects, mode='label', size='a4', base_query=''):
    """Render the printable page.

    ``base_query`` is the URL query that selects the specimens (without mode and size);
    it is used for the switches on the page toolbar.
    """

    from html import escape as _e

    data = [label_data(co) for co in objects]
    size = size if size in STICKER_SIZES else 'a4'
    extra_style = ''
    if mode == 'barcode':
        body = ''.join(_sticker(item) for item in data)
        title = 'LECB barcodes'
        sheet_class = 'sheet-barcode' if size == 'a4' else 'sheet-roll'
        if size != 'a4':
            extra_style = _roll_style(size)
    else:
        mode = 'label'
        body = ''.join(_full_label(item) for item in data)
        title = 'LECB labels'
        sheet_class = 'sheet-label'

    def link(label, active, new_mode, new_size=size):
        href = f'?{base_query}&mode={new_mode}&size={new_size}' if base_query else '#'
        return f'<a class="option{" active" if active else ""}" href="{_e(href)}">{label}</a>'

    toolbar = (
        '<div class="toolbar">'
        '<button type="button" onclick="window.print()">Print / Печать</button>'
        '<div class="group"><span class="caption">Print / Печатать:</span>'
        + link('Full labels / Полные этикетки', mode == 'label', 'label')
        + link('Barcodes only / Только штрихкоды', mode == 'barcode', 'barcode')
        + '</div>'
    )
    if mode == 'barcode':
        toolbar += '<div class="group"><span class="caption">Format / Формат:</span>' + ''.join(
            link(f'{en} / {ru}', key == size, 'barcode', key)
            for key, (en, ru) in STICKER_SIZES.items()
        ) + '</div>'
    page_hint = 'A4' if mode == 'label' or size == 'a4' else size.replace('x', ' × ') + ' mm'
    toolbar += (
        f'<span class="hint">{len(data)} · {page_hint}. Disable "Headers and footers" '
        'in the print dialog / отключите колонтитулы в окне печати.</span></div>'
    )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<title>{title}</title><style>{STYLE}{TOOLBAR_STYLE}{extra_style}</style></head><body>'
        f'{toolbar}<main class="sheet {sheet_class}">{body}</main></body></html>'
    )
