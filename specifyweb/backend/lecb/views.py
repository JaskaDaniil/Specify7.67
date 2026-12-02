"""Label printing endpoint for the LECB."""

import re

from django import http
from django.views.decorators.http import require_GET

from specifyweb.backend.permissions.permissions import check_table_permissions
from specifyweb.specify.models import Collectionobject, Recordsetitem
from specifyweb.specify.views import login_maybe_required

from .labels import render_labels

MAX_LABELS = 2000


def _ids(value):
    return [int(part) for part in re.findall(r'\d+', value or '')][:MAX_LABELS]


@login_maybe_required
@require_GET
def labels(request):
    """Printable labels for collection objects of the current collection.

    Query parameters (one of them is required):
     * ids=1,2,3             collection object ids
     * recordset=ID          a record set of collection objects
     * catalog_numbers=...   catalog numbers, one per line or comma separated
    mode=label|barcode      full herbarium labels (default) or barcode stickers
    size=a4|58x40|58x30|40x25  sticker format for barcodes (sheet or label printer)
    """

    collection = request.specify_collection
    check_table_permissions(collection, request.specify_user, Collectionobject, 'read')

    queryset = Collectionobject.objects.filter(collection=collection)
    if request.GET.get('ids'):
        queryset = queryset.filter(id__in=_ids(request.GET['ids']))
    elif request.GET.get('recordset'):
        recordset_ids = Recordsetitem.objects.filter(
            recordset_id=int(request.GET['recordset']),
            recordset__dbtableid=Collectionobject.specify_model.tableId,
        ).values_list('recordid', flat=True)
        queryset = queryset.filter(id__in=list(recordset_ids)[:MAX_LABELS])
    elif request.GET.get('catalog_numbers'):
        numbers = [
            ' '.join(line.split())
            for line in re.split(r'[,;\n]+', request.GET['catalog_numbers'])
            if line.strip()
        ][:MAX_LABELS]
        queryset = queryset.filter(catalognumber__in=numbers)
    else:
        return http.HttpResponseBadRequest('Choose specimens to print.')

    objects = list(
        queryset.select_related(
            'collection',
            'collectingevent__locality__geography',
            'collectingevent__collectingeventattribute__hosttaxon',
        )
        .prefetch_related(
            'determinations__taxon', 'determinations__determiner',
            'collectingevent__collectors__agent',
        )
        .order_by('catalognumber', 'id')
    )
    if not objects:
        return http.HttpResponse(
            '<!doctype html><meta charset="utf-8"><p style="font-family:sans-serif">'
            'No specimens found / Образцы не найдены.</p>',
            content_type='text/html; charset=utf-8', status=404,
        )
    mode = 'barcode' if request.GET.get('mode') == 'barcode' else 'label'
    selection = request.GET.copy()
    for key in ('mode', 'size'):
        selection.pop(key, None)
    return http.HttpResponse(
        render_labels(objects, mode, request.GET.get('size', 'a4'), selection.urlencode()),
        content_type='text/html; charset=utf-8',
    )
