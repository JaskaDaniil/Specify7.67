"""HTTP endpoints used by the "Catalogue of Life" dialog of Specify 7."""

from __future__ import annotations

import json
import logging

from django import http
from django.views.decorators.http import require_GET, require_POST

from specifyweb.backend.permissions.permissions import check_table_permissions
from specifyweb.specify.models import Taxon, Taxontreedef
from specifyweb.specify.views import login_maybe_required

from .client import COL_LATEST_RELEASE, ChecklistBankClient, ChecklistBankError
from .taxon_import import ColName, ImportProblem, col_link, import_taxon

logger = logging.getLogger(__name__)


def _json(data, status=200):
    return http.JsonResponse(data, status=status, safe=False)


def _error(message, status=400):
    return _json({"error": message}, status=status)


def _dataset(request):
    """Checks ``dataset`` variable."""

    value = request.GET.get("dataset") or COL_LATEST_RELEASE
    return value.strip() or COL_LATEST_RELEASE


def _tree_defs(collection):
    """Taxon trees available in the current discipline."""

    discipline = collection.discipline
    trees = Taxontreedef.objects.filter(discipline=discipline)
    if discipline.taxontreedef_id is not None:
        trees = trees | Taxontreedef.objects.filter(id=discipline.taxontreedef_id)
    return trees.distinct().order_by("name")


def _get_tree_def(request, value):
    trees = _tree_defs(request.specify_collection)
    try:
        return trees.get(id=int(value)) if value else trees.get(id=request.specify_collection.discipline.taxontreedef_id)
    except (Taxontreedef.DoesNotExist, ValueError, TypeError):
        raise ImportProblem("Choose a taxon tree of the current discipline.")


def _usage_json(dataset_key, row):
    usage = row.get("usage") or {}
    name = ColName.from_usage(usage)
    accepted = usage.get("accepted") if isinstance(usage.get("accepted"), dict) else None
    return {
        "id": name.col_id,
        "scientificName": name.scientific_name,
        "authorship": name.authorship,
        "rank": name.rank,
        "status": name.status,
        "accepted": None if accepted is None else {
            "id": accepted.get("id"),
            "label": accepted.get("label") or (accepted.get("name") or {}).get("scientificName"),
        },
        "classification": [
            {"name": item.get("name"), "rank": item.get("rank")}
            for item in row.get("classification") or []
            if isinstance(item, dict) and item.get("id") != name.col_id
        ],
        "link": col_link(dataset_key, name.col_id),
    }


@login_maybe_required
@require_GET
def trees(request):
    """Taxon trees of the discipline the import can write to."""

    discipline = request.specify_collection.discipline
    return _json([
        {
            "id": tree.id,
            "name": tree.name,
            "isDefault": tree.id == discipline.taxontreedef_id,
            "ranks": list(tree.treedefitems.order_by("rankid").values_list("name", flat=True)),
        }
        for tree in _tree_defs(request.specify_collection)
    ])


@login_maybe_required
@require_GET
def datasets(request):
    """Search ChecklistBank datasets."""

    client = ChecklistBankClient()
    try:
        rows = client.search_datasets(request.GET.get("q") or None, limit=20)
    except ChecklistBankError as exc:
        return _error(str(exc), status=502)
    return _json([
        {
            "key": str(row.get("key")),
            "title": row.get("title") or row.get("alias") or str(row.get("key")),
            "alias": row.get("alias"),
            "version": row.get("version"),
            "size": row.get("size"),
        }
        for row in rows
    ])


@login_maybe_required
@require_GET
def search(request):
    """Searching data if 2 or more symbols are typed."""

    query = (request.GET.get("q") or "").strip()
    if len(query) < 2:
        return _json({"total": 0, "results": []})
    dataset_key = _dataset(request)
    client = ChecklistBankClient(dataset_key=dataset_key)
    try:
        total, rows = client.search(query, kingdom=request.GET.get("kingdom"), limit=25)
    except ChecklistBankError as exc:
        return _error(str(exc), status=502)
    return _json({"total": total, "results": [_usage_json(dataset_key, row) for row in rows]})


@login_maybe_required
@require_GET
def preview(request):
    """Show what an import of one taxon would change in the selected tree."""

    taxon_id = (request.GET.get("id") or "").strip()
    if not taxon_id:
        return _error("No taxon selected.")
    dataset_key = _dataset(request)
    client = ChecklistBankClient(dataset_key=dataset_key)
    try:
        tree_def = _get_tree_def(request, request.GET.get("tree"))
        report = import_taxon(tree_def, taxon_id, dataset_key=dataset_key, dry_run=True, client=client)
        synonyms = client.synonyms(taxon_id)
        children_total = client.children_count(taxon_id)
    except ImportProblem as exc:
        return _error(str(exc))
    except ChecklistBankError as exc:
        return _error(str(exc), status=502)
    data = report.as_json()
    data["synonymsAvailable"] = len(synonyms)
    data["childrenAvailable"] = children_total
    return _json(data)


@login_maybe_required # не вошёл в систему -> 403
@require_POST
def import_view(request):
    """Import taxons into database."""
    
    try:
        body = json.loads(request.body or b"{}")
    except ValueError:
        return _error("Invalid request.")
    taxon_id = str(body.get("id") or "").strip()
    if not taxon_id:
        return _error("No taxon selected.")
    children = body.get("children") or "none"
    if children not in ("none", "direct", "all"):
        return _error("Invalid children option.")

    check_table_permissions(request.specify_collection, request.specify_user, Taxon, "create")
    check_table_permissions(request.specify_collection, request.specify_user, Taxon, "update")

    dataset_key = str(body.get("dataset") or COL_LATEST_RELEASE)
    try:
        tree_def = _get_tree_def(request, body.get("tree"))
        report = import_taxon(
            tree_def,
            taxon_id,
            dataset_key=dataset_key,
            synonyms=bool(body.get("synonyms", True)),
            children=children,
            agent=request.specify_user_agent,
        )
    except ImportProblem as exc:
        return _error(str(exc))
    except ChecklistBankError as exc:
        return _error(str(exc), status=502)
    logger.info("Catalogue of Life import of %s into tree %s: %s", taxon_id, tree_def.id, report.as_json())
    return _json(report.as_json())
