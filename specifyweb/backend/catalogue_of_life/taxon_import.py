"""Import taxa from Catalogue of Life (ChecklistBank) into a Specify Taxon tree.

The importer works in two modes:

* ``dry_run=True`` – nothing is written; the result describes which taxa of
  the classification already exist in the Specify tree and which would be
  added. The user interface shows this as a preview.
* ``dry_run=False`` – missing taxa are created, existing taxa that came from
  Catalogue of Life are refreshed (author, status) and synonyms / child taxa
  are added on request.

New nodes are inserted without per-node renumbering and the tree is
renumbered once at the end, so even large groups are imported in seconds.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from django.db import transaction

from specifyweb.backend.trees.extras import renumber_tree, set_fullnames
from specifyweb.specify.models import Taxon, Taxontreedef

from .client import COL_LATEST_RELEASE, ChecklistBankClient, ChecklistBankError

logger = logging.getLogger(__name__)

# Maximum number of taxa added in one import, to keep a single request short.
MAX_NEW_TAXA = 3000

INFRASPECIFIC_RANKS = {"subspecies", "variety", "subvariety", "form", "subform", "infraspecific name"}

# Statuses of names that are imported as accepted taxa. The Catalogue of Life
# tree also contains "provisionally accepted" names.
# They are accepted names and must not be skipped.
ACCEPTED_STATUSES = ("accepted", "provisionally accepted")

# Catalogue of Life rank : rank names that may be used in a Specify tree.
RANK_ALIASES = {
    "phylum": ("phylum", "division"), # for example CoL uses "phylum", Specify - "division"
    "subphylum": ("subphylum", "subdivision"),
    "form": ("form", "forma"),
    "subform": ("subform", "subforma"),
    "variety": ("variety", "varietas", "var"),
    "subvariety": ("subvariety",),
    "subspecies": ("subspecies", "subsp"),
}

SOURCE = "Catalogue of Life"


class ImportProblem(ValueError):
    """A user-readable problem that prevents the import."""


@dataclass # generates __init__
class ColName:
    """A name from Catalogue of Life reduced to what the importer needs."""

    col_id: str
    scientific_name: str
    authorship: str
    rank: str
    status: str = "accepted"
    parsed: dict[str, Any] | None = None

    @property
    def node_name(self) -> str:
        """The name stored in a Specify tree node (the epithet for species and lower ranks).

        The Specify node stores only its own part of the name.
        Catalogue of Life node stores full name."""

        parsed = self.parsed or {}
        if self.rank == "species":
            return parsed.get("specificEpithet") or self.scientific_name.split()[-1]
        if self.rank in INFRASPECIFIC_RANKS:
            return parsed.get("infraspecificEpithet") or self.scientific_name.split()[-1]
        if parsed.get("uninomial"):
            return parsed["uninomial"]
        if self.rank in ("genus",):
            return parsed.get("genus") or self.scientific_name.split()[0]
        parts = self.scientific_name.split()
        return parts[-1] if len(parts) > 1 and "." in self.scientific_name else self.scientific_name

    @property
    def label(self) -> str:
        """The name with its autor for user."""

        return f"{self.scientific_name} {self.authorship}".strip()

    @classmethod
    def from_usage(cls, usage: dict[str, Any]) -> "ColName":
        """Used for search, ``taxon/{id}`` and synonyms."""

        name = usage.get("name") if isinstance(usage.get("name"), dict) else {}
        return cls(
            col_id=str(usage.get("id") or ""),
            scientific_name=name.get("scientificName") or str(usage.get("name") or ""),
            authorship=name.get("authorship") or usage.get("authorship") or "",
            rank=(name.get("rank") or usage.get("rank") or "").lower(),
            status=(usage.get("status") or "accepted").lower(),
            parsed=name or None,
        )

    @classmethod
    def from_simple(cls, row: dict[str, Any]) -> "ColName":
        """Used for classification and ``tree/{id}/children``."""

        return cls(
            col_id=str(row.get("id") or ""),
            scientific_name=str(row.get("name") or ""),
            authorship=row.get("authorship") or "",
            rank=(row.get("rank") or "").lower(),
            status=(row.get("status") or "accepted").lower(),
        )


@dataclass
class PendingNode:
    """A node that would be created for dry run – it has no database id."""

    name: str
    rankid: int
    parent: Any


@dataclass
class ImportReport:
    """*Obviously* its report for user."""

    tree_name: str
    chain: list[dict[str, Any]] = field(default_factory=list) # dataclass needs function
    created: int = 0
    updated: int = 0
    existing: int = 0
    synonyms_created: int = 0
    synonyms_skipped: list[str] = field(default_factory=list)
    children_created: int = 0
    skipped_ranks: set[str] = field(default_factory=set)
    target_id: int | None = None
    limit_reached: bool = False

    def as_json(self) -> dict[str, Any]:
        return {
            "treeName": self.tree_name,
            "chain": self.chain,
            "created": self.created,
            "updated": self.updated,
            "existing": self.existing,
            "synonymsCreated": self.synonyms_created,
            "synonymsSkipped": self.synonyms_skipped[:50],
            "synonymsSkippedCount": len(self.synonyms_skipped),
            "childrenCreated": self.children_created,
            "skippedRanks": sorted(self.skipped_ranks),
            "targetId": self.target_id,
            "limitReached": self.limit_reached,
        }


def col_link(dataset_key: str, col_id: str) -> str:
    """Link to CoL or ChecklistBank dataset.
    Writes in ``Taxon.LSID`` to serve as an *already imported* mark."""

    if dataset_key in (COL_LATEST_RELEASE, "3LXR"):
        return f"https://www.catalogueoflife.org/data/taxon/{col_id}"
    return f"https://www.checklistbank.org/dataset/{dataset_key}/taxon/{col_id}"


class TaxonTreeImporter:
    """Constructor."""

    def __init__(
        self,
        tree_def: Taxontreedef,
        client: ChecklistBankClient,
        *,
        agent=None,
        dry_run: bool = True,
        source_label: str = SOURCE,
    ) -> None:
        self.tree_def = tree_def
        self.client = client
        self.agent = agent
        self.dry_run = dry_run
        self.source_label = source_label
        self.items = list(tree_def.treedefitems.order_by("rankid"))
        if not self.items:
            raise ImportProblem(f'The taxon tree "{tree_def.name}" has no ranks.')
        self.items_by_name = {item.name.strip().lower(): item for item in self.items}
        self.root = Taxon.objects.filter(definition=tree_def, parent__isnull=True).first()
        if self.root is None:
            raise ImportProblem(f'The taxon tree "{tree_def.name}" has no root node.')
        self.report = ImportReport(tree_name=tree_def.name)
        self._new_count = 0
        self._genus_cache: dict[str, Any] = {}
        self.pending_synonyms: list[tuple[int, int]] = []

    def rank_item(self, col_rank: str):
        col_rank = col_rank.lower()
        for alias in RANK_ALIASES.get(col_rank, (col_rank,)):
            item = self.items_by_name.get(alias)
            if item is not None and item.rankid > self.items[0].rankid:
                return item
        return None

    def _lsid(self, name: ColName) -> str:
        return col_link(self.client.dataset_key, name.col_id)

    def _find_existing(self, name: ColName, item, parent):
        """Find a node for ``name`` in the tree: by Catalogue of Life link first,
        then by name and rank under the parent, then (above species) anywhere."""

        tree_nodes = Taxon.objects.filter(definition=self.tree_def)
        if name.col_id: # first - trying to filter nodes with CoL link
            node = tree_nodes.filter(lsid=self._lsid(name)).first()
            if node is not None:
                return node
        node_name = name.node_name
        if not isinstance(parent, PendingNode): # Doesn't work with pending node
            # second - using name and rank of a parent
            node = tree_nodes.filter(name=node_name, rankid=item.rankid, parent=parent).first()
            if node is not None:
                return node
        if item.rankid < self._species_rankid(): # specific epithets are repeated across different genera
            # third - in all tree with unic combination of name and rank
            candidates = list(tree_nodes.filter(name=node_name, rankid=item.rankid)[:2])
            if len(candidates) == 1: # we don't know which candidate is correct, so only unic ones.
                return candidates[0]
        return None

    def _species_rankid(self) -> int:
        item = self.items_by_name.get("species")
        return item.rankid if item is not None else 220

    def _check_limit(self) -> None:
        if self._new_count >= MAX_NEW_TAXA:
            self.report.limit_reached = True
            raise _LimitReached()

    def _create(self, name: ColName, item, parent, *, accepted=None):
        self._check_limit()
        self._new_count += 1
        if self.dry_run:
            return PendingNode(name=name.node_name, rankid=item.rankid, parent=parent)
        node = Taxon(
            name=name.node_name,
            author=(name.authorship or '')[:128] or None, # Specify's restriction
            definition=self.tree_def,
            definitionitem=item,
            rankid=item.rankid,
            parent=parent,
            isaccepted=True,
            source=self.source_label,
            colstatus=name.status,
            lsid=self._lsid(name) if name.col_id else None,
            createdbyagent=self.agent,
        )
        # The tree is renumbered once at the end of the import. The most important part of optimization
        node.save(skip_tree_extras=True)
        _audit_insert(node, self.agent)
        if accepted is not None:
            self.pending_synonyms.append((node.id, accepted.id))
        return node

    def _refresh(self, node, name: ColName) -> bool:
        """Update author/status of an existing node. Taxa created by hand are only completed (empty author)."""

        if self.dry_run or isinstance(node, PendingNode):
            return False
        changed = []
        from_col = bool(node.lsid) and node.lsid == self._lsid(name)
        if name.authorship and (from_col or not node.author) and node.author != name.authorship:
            node.author = name.authorship[:128]
            changed.append("author")
        if from_col and node.colstatus != name.status:
            node.colstatus = name.status
            changed.append("colstatus")
        if not node.lsid and name.col_id and not Taxon.objects.filter(
            definition=self.tree_def, lsid=self._lsid(name)
        ).exists():
            node.lsid = self._lsid(name)
            changed.append("lsid")
        if changed:
            node.save(skip_tree_extras=True, update_fields=changed)
        return bool(changed)

    # classification

    def resolve_chain(self, chain, *, record=False):
        """Make sure every taxon of ``chain`` (highest rank first) exists and return the node of the last one."""

        parent = self.root
        last_rankid = self.root.rankid
        for name in chain:
            item = self.rank_item(name.rank)
            entry = {
                "name": name.scientific_name,
                "author": name.authorship,
                "rank": name.rank,
                "specifyRank": item.title or item.name if item is not None else None,
                "colId": name.col_id,
                "taxonId": None,
            }
            if item is None or item.rankid <= last_rankid:
                self.report.skipped_ranks.add(name.rank)
                if record:
                    self.report.chain.append({**entry, "state": "skipped"})
                continue
            node = self._find_existing(name, item, parent)
            if node is None:
                node = self._create(name, item, parent)
                self.report.created += 1
                state = "new"
            else:
                if getattr(node, "acceptedtaxon_id", None) is not None: # synonym and accepted name conflict
                    accepted = node.acceptedtaxon
                    raise ImportProblem(
                        f'"{node.fullname or node.name}" is a synonym of '
                        f'"{accepted.fullname or accepted.name}" in your tree, but it is '
                        "an accepted name in Catalogue of Life. Resolve this in the tree "
                        "first (Desynonymize), then repeat the import."
                    )
                state = "updated" if self._refresh(node, name) else "exists"
                if state == "updated":
                    self.report.updated += 1
                else:
                    self.report.existing += 1
            if record:
                self.report.chain.append(
                    {**entry, "state": state, "taxonId": getattr(node, "id", None)}
                )
            parent = node
            last_rankid = item.rankid
        return parent

    def full_chain(self, taxon_id):
        usage = self.client.taxon(taxon_id)
        ancestors = [ColName.from_simple(row) for row in self.client.classification(taxon_id)]
        return [*ancestors, ColName.from_usage(usage)]

    # synonyms

    def _genus_node(self, genus, kingdom):
        """Find the genus in the tree, or import it with its classification."""

        if genus in self._genus_cache:
            return self._genus_cache[genus]
        item = self.rank_item("genus")
        node = None
        if item is not None:
            node = (
                Taxon.objects.filter(definition=self.tree_def, rankid=item.rankid, name=genus)
                .order_by("acceptedtaxon_id")
                .first()
            )
        if node is None:
            _total, results = self.client.search(genus, kingdom=kingdom, limit=10)
            match = next(
                (
                    row["usage"] for row in results
                    if (row.get("usage") or {}).get("status") in ACCEPTED_STATUSES
                    and ((row["usage"].get("name") or {}).get("rank") == "genus")
                    and (row["usage"].get("name") or {}).get("scientificName") == genus
                ),
                None,
            )
            if match is not None:
                node = self.resolve_chain(self.full_chain(match["id"]))
        self._genus_cache[genus] = node
        return node

    def add_synonyms(self, accepted_name, accepted_node, kingdom):
        """Creates synonyms in Catalogue of Life."""

        if isinstance(accepted_node, PendingNode) and not self.dry_run:
            return
        for usage in self.client.synonyms(accepted_name.col_id):
            name = ColName.from_usage(usage)
            name.status = "synonym"
            item = self.rank_item(name.rank)
            if item is None:
                self.report.synonyms_skipped.append(f"{name.label} (rank {name.rank} is not in the tree)")
                continue
            parsed = name.parsed or {}
            if name.rank == "species":
                parent = self._genus_node(parsed.get("genus") or name.scientific_name.split()[0], kingdom)
            elif name.rank in INFRASPECIFIC_RANKS:
                genus = self._genus_node(parsed.get("genus") or name.scientific_name.split()[0], kingdom)
                species_item = self.rank_item("species")
                parent = None
                if genus is not None and species_item is not None and not isinstance(genus, PendingNode):
                    parent = Taxon.objects.filter(
                        definition=self.tree_def,
                        parent=genus,
                        rankid=species_item.rankid,
                        name=parsed.get("specificEpithet"),
                        acceptedtaxon__isnull=True,
                    ).first()
            else:
                parent = accepted_node.parent if not isinstance(accepted_node, PendingNode) else accepted_node.parent
            if parent is None or getattr(parent, "acceptedtaxon_id", None) is not None:
                self.report.synonyms_skipped.append(name.label)
                continue
            if not isinstance(parent, PendingNode) and item.rankid <= parent.rankid:
                self.report.synonyms_skipped.append(name.label)
                continue
            existing = self._find_existing(name, item, parent)
            if existing is not None:
                if (
                    not self.dry_run
                    and existing.id != getattr(accepted_node, "id", None)
                    and existing.acceptedtaxon_id is None
                    and not existing.children.exists()
                    and existing.lsid == self._lsid(name)
                ):
                    existing.acceptedtaxon = accepted_node
                    existing.isaccepted = False
                    existing.save(skip_tree_extras=True, update_fields=["acceptedtaxon", "isaccepted"])
                continue
            self._create(name, item, parent, accepted=None if self.dry_run else accepted_node)
            self.report.synonyms_created += 1

    # children

    def add_children(self, col_id, node, *, recursive, with_synonyms, kingdom):
        for row in self.client.children(col_id, limit=MAX_NEW_TAXA):
            child = ColName.from_simple(row)
            if child.status not in ACCEPTED_STATUSES:
                continue
            item = self.rank_item(child.rank)
            parent_rankid = getattr(node, "rankid", 0)
            if item is None or item.rankid <= parent_rankid:
                # Rank not used in this tree (for example subfamily):
                # attach its children directly to the current node.
                self.report.skipped_ranks.add(child.rank)
                if recursive:
                    self.add_children(child.col_id, node, recursive=True, with_synonyms=with_synonyms, kingdom=kingdom)
                continue
            existing = self._find_existing(child, item, node)
            if existing is None:
                child_node = self._create(child, item, node)
                self.report.children_created += 1
            else:
                child_node = existing
                if getattr(existing, "acceptedtaxon_id", None) is not None:
                    continue
                self._refresh(existing, child)
            if with_synonyms and child.rank in ("species", *INFRASPECIFIC_RANKS) and not self.dry_run:
                self.add_synonyms(child, child_node, kingdom)
            if recursive and row.get("childCount"):
                self.add_children(child.col_id, child_node, recursive=True, with_synonyms=with_synonyms, kingdom=kingdom)

    # entry point

    def run(self, taxon_id, *, synonyms, children):
        chain = self.full_chain(taxon_id)
        kingdom = next((name.scientific_name.lower() for name in chain if name.rank == "kingdom"), None)
        # line above makes sure that identical names from different kingdoms won't cause a problem.
        target = self.resolve_chain(chain, record=True)
        self.report.target_id = getattr(target, "id", None)
        try:
            if children in ("direct", "all"):
                self.add_children(
                    chain[-1].col_id, target,
                    recursive=children == "all",
                    with_synonyms=synonyms,
                    kingdom=kingdom,
                )
            if synonyms and not self.dry_run:
                self.add_synonyms(chain[-1], target, kingdom)
        except _LimitReached:
            pass
        return self.report


class _LimitReached(Exception):
    pass


def _audit_insert(node, agent):
    try:
        from specifyweb.backend.workbench.upload.auditlog import auditlog
        auditlog.insert(node, agent)
    except Exception:  # the audit log must never break the import
        logger.exception("Could not write the audit log for %s", node)


def import_taxon(
    tree_def,
    taxon_id,
    *,
    dataset_key=COL_LATEST_RELEASE,
    synonyms=True,
    children="none",
    agent=None,
    dry_run=False,
    client=None,
):
    """Imports taxon from Catalogue Of Life."""

    client = client or ChecklistBankClient(dataset_key=dataset_key)
    try:
        dataset = client.dataset()
        version = dataset.get("version") or dataset.get("alias") or ""
    except ChecklistBankError:
        version = ""
    source = f"{SOURCE} {version}".strip() if dataset_key == COL_LATEST_RELEASE else (
        f"ChecklistBank {dataset_key} {version}".strip()
    )
    importer = TaxonTreeImporter(tree_def, client, agent=agent, dry_run=dry_run, source_label=source)
    if dry_run:
        return importer.run(taxon_id, synonyms=False, children="none")
    with transaction.atomic():
        report = importer.run(taxon_id, synonyms=synonyms, children=children)
        if report.created or report.children_created or report.synonyms_created:
            renumber_tree("taxon") # Finally renumbering tree (was skipped previously for performance purposes)
            set_fullnames(tree_def, null_only=True) # Calculates new full names
        for synonym_id, accepted_id in importer.pending_synonyms:
            Taxon.objects.filter(id=synonym_id).update(acceptedtaxon_id=accepted_id, isaccepted=False)
    return report
