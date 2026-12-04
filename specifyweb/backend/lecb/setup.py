"""Apply the LECB field and pick list configuration to a database.

Used by the ``lecb`` data migrations.
"""

import logging

from .fields_config import FIELDS, PICKLISTS

logger = logging.getLogger(__name__)


def _set_string(Splocaleitemstr, item, relation, text):
    """Set the English label (relation='itemname') or description ('itemdesc')."""

    rows = Splocaleitemstr.objects.filter(**{relation: item}, language="en")
    if rows.exists():
        rows.update(text=text)
    else:
        Splocaleitemstr.objects.create(**{relation: item}, language="en", text=text)


def apply_field_config(apps, only=None):
    Discipline = apps.get_model("specify", "Discipline")
    Splocalecontaineritem = apps.get_model("specify", "Splocalecontaineritem")
    Splocaleitemstr = apps.get_model("specify", "Splocaleitemstr")

    for discipline in Discipline.objects.all():
        for table, fields in FIELDS.items():
            for field, config in fields.items():
                if only is not None and field not in only.get(table, ()):
                    continue
                items = Splocalecontaineritem.objects.filter(
                    container__discipline=discipline,
                    container__schematype=0,
                    container__name=table,
                    name__iexact=field,
                )
                if not items.exists():
                    logger.warning(
                        "LECB: no schema entry for %s.%s in discipline %s",
                        table, field, discipline.id,
                    )
                    continue
                update = {"ishidden": False}
                if "picklist" in config:
                    update["picklistname"] = config["picklist"]
                items.update(**update)
                for item in items:
                    if "name" in config:
                        _set_string(Splocaleitemstr, item, "itemname", config["name"])
                    if "desc" in config:
                        _set_string(Splocaleitemstr, item, "itemdesc", config["desc"])


def apply_picklists(apps):
    """Create the LECB pick lists in every collection; add missing items only."""

    Collection = apps.get_model("specify", "Collection")
    Picklist = apps.get_model("specify", "Picklist")
    Picklistitem = apps.get_model("specify", "Picklistitem")

    for collection in Collection.objects.all():
        for definition in PICKLISTS:
            picklist = (
                Picklist.objects.filter(collection=collection, name=definition["name"])
                .order_by("id")
                .first()
            )
            if picklist is None:
                picklist = Picklist.objects.create(
                    collection=collection,
                    name=definition["name"],
                    type=0,  # user-defined items
                    issystem=False,
                    readonly=False,  # users may add new values from the form
                    sizelimit=-1,
                    sorttype=0,
                )
            existing = set(picklist.picklistitems.values_list("value", flat=True))
            for ordinal, (value, title) in enumerate(definition["items"]):
                if value not in existing:
                    Picklistitem.objects.create(
                        picklist=picklist, value=value, title=title, ordinal=ordinal
                    )


def apply_all(apps, schema_editor=None):
    apply_picklists(apps)
    apply_field_config(apps)
