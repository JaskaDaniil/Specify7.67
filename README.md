<img src="https://specifysoftware.org/brand/sp-logo-horz.svg" width="260" alt="Specify">

# Specify7.67

**Specify 7 adapted for the Herbarium of Saint Petersburg State University (LECB)**

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-Django-3776AB?logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-React-3178C6?logo=typescript&logoColor=white)
![MariaDB](https://img.shields.io/badge/MariaDB-11.8-003545?logo=mariadb&logoColor=white)
[![Based on Specify 7](https://img.shields.io/badge/based%20on-Specify%207-2ea44f)](https://github.com/specify/specify7)

Specify7.67 is a fork of [Specify 7](https://github.com/specify/specify7), the open-source collections management platform, extended for the needs of the LECB herbarium. It adds a built-in **Catalogue of Life** integration for the taxon tree and **printing of herbarium labels and barcodes**.

---

## Table of Contents

- [Features](#features)
  - [Catalogue of Life integration](#catalogue-of-life-integration)
  - [Label and barcode printing](#label-and-barcode-printing)
  - [LECB fields and pick lists](#lecb-fields-and-pick-lists)
- [Project structure](#project-structure)
- [Tech stack](#tech-stack)
- [Additionally](#Additionally)
- [Tests](#tests)
- [License](#license)

---

## Features

### Catalogue of Life integration

The taxon tree can be extended straight from the Specify interface.

- The **Catalogue of Life** dialog opens from the user menu and from a button in the taxon tree toolbar.
- Prefix search by Latin name, optionally limited to a group: plants, fungi, chromists, protozoa.
- Before anything is saved, a **preview** shows the whole classification with every level marked as *already in the tree*, *will be added*, or *rank not used in this tree — skipped*.
- Import a single taxon, its direct children, or the whole group, optionally with synonyms.
- **No duplicates:** existing taxa are matched by their Catalogue of Life link (the `LSID` field), and taxa entered by hand by name and rank.
- Taxa entered by hand only get an empty author filled in.
- A synonym is placed in the genus of its own name. A missing genus is imported from Catalogue of Life together with its classification.
- The whole import runs in **one database transaction**: on any error, such as a lost connection, the tree stays unchanged.

Data come from the open [ChecklistBank API](https://api.checklistbank.org). By default the latest Catalogue of Life release (dataset `3LR`) is used; any other ChecklistBank dataset can be selected in the dialog.

### Label and barcode printing

- The **Print label** button in the specimen form opens a ready-to-print herbarium label.
- The **Print labels and barcodes** tool prints in batches, from a record set or a list of catalog numbers.
- Two modes:

  | Mode | Use | Contents |
  |---|---|---|
  | **Label** | New acquisitions | Collection caption, catalog number, taxon with author, location with coordinates, biotope, substrate, date, GenBank, field no., Leg., Det. |
  | **Sticker** | Specimens that already have a paper label | "Herbarium LECB …", barcode and catalog number |

- Layouts follow the herbarium templates: labels 2 × 4 per A4 (97 × 65 mm, Times New Roman), stickers 4 × 10 per A4; label printers 58×40, 58×30 and 40×25 mm.
- Barcodes are **Code 128** with the full catalog number.
- Dates: `11.07.2007`, `07.2007`, `2007`.

Labels are a plain HTML page printed by the browser.

### LECB fields and pick lists

- Catalog number formats with auto-numbering: `LECB 0001234` (vascular plants), `LECB B`, `LECB A`, `LECB F`, `LECB L 000001`.
- **Substrate** pick list. For a living substrate (*on bark*, *on tree trunk*, …) the form shows a **host taxon** field, and the label reads *on bark of Betula pendula*.
- Fields for the full label transcription, locality as written on the label, collector number, and duplicates in other herbaria (Index Herbariorum acronyms).
- The configuration is applied automatically by the `lecb.0001` migration on the first start.

---

## Project structure

| Path | Contents |
|---|---|
| `specifyweb/backend/catalogue_of_life/` | ChecklistBank client, preview and import logic, HTTP endpoints, tests |
| `specifyweb/backend/lecb/` | Label and barcode generation, field and pick list configuration, migration, tests |
| `specifyweb/frontend/js_src/lib/components/CatalogueOfLife/` | Catalogue of Life dialog, tree toolbar button, label printing dialog |
| `specifyweb/frontend/js_src/lib/localization/catalogueOfLife.ts` | Interface texts in English and Russian |
| `config/backstop/uiformatters.xml` | LECB catalog number formats |
| `config/common/common.views.xml` | *Habitat and substrate* subform with the conditional host field |
| `config/botany/botany.views.xml` | Specimen and collecting event forms |

HTTP endpoints added:

| Endpoint | Purpose |
|---|---|
| `GET /catalogue_of_life/search/` | Search a name |
| `GET /catalogue_of_life/preview/` | Show what an import would change |
| `POST /catalogue_of_life/import/` | Import into the taxon tree |
| `GET /catalogue_of_life/trees/`, `/datasets/` | Taxon trees of the discipline, other ChecklistBank datasets |
| `GET /lecb/labels/` | Printable labels or barcode stickers |

---

## Tech stack

- **Back end:** Python, Django, `requests`
- **Front end:** TypeScript, React, Tailwind CSS
- **Database:** MariaDB
- **Deployment:** Docker Compose
- **External data:** ChecklistBank REST API (Catalogue of Life)

No new dependencies were added to Specify.

## Additionally

- Importing taxa requires the *create* and *update* permissions on the Taxon table; printing labels requires *read* on Collection Object.
- The **Print label** button follows the standard Specify rule and is shown only to users allowed to run reports.

## Tests

Unit tests cover the ChecklistBank client (with a fake HTTP session), name parsing, label dates and Code 128 barcodes:

The production image does not include pytest, so install it into the running container first:

```bash
docker compose exec specify7 ve/bin/pip install pytest==9.0.3 pytest-django==4.12.0
```

```bash
docker compose exec -w /opt/specify7 specify7 ve/bin/python -m pytest --ds=settings -p no:cacheprovider specifyweb/backend/catalogue_of_life/tests specifyweb/backend/lecb/tests -q
```

---

## License

Distributed under the [GNU General Public License v3.0](LICENSE), the same as the original Specify 7.

Specify is developed by the [Specify Collections Consortium](https://www.specifysoftware.org). This fork is not affiliated with or endorsed by the consortium.
