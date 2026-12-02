"""Small read-only client for the Catalogue of Life API.

ChecklistBank (https://api.checklistbank.org) is the data platform behind the
Catalogue of Life. The default dataset ``3LR`` is always the latest monthly
release of the Catalogue of Life; any other ChecklistBank dataset key can be
used instead.
"""

from __future__ import annotations

import requests

COL_LATEST_RELEASE = "3LR"
DEFAULT_BASE_URL = "https://api.checklistbank.org"

# Top level groups that can be used as a search filter in the user interface.
KINGDOM_FILTERS = {
    "plantae": "P",
    "fungi": "F",
    "chromista": "C",
    "protozoa": "PR",
    "bacteria": "B",
}


class ChecklistBankError(RuntimeError):
    """Raised when ChecklistBank cannot be reached or returns an invalid answer."""


class ChecklistBankClient:
    def __init__(
        self,
        dataset_key=COL_LATEST_RELEASE,
        base_url=DEFAULT_BASE_URL,
        session=None,
        timeout=30,
    ):
        self.dataset_key = str(dataset_key or COL_LATEST_RELEASE)
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()
        self.timeout = timeout

    # low level

    def _get(self, path, **params):
        try:
            response = self.session.get(
                f"{self.base_url}/{path.lstrip('/')}",
                params={k: v for k, v in params.items() if v not in (None, "")},
                timeout=self.timeout,
                headers={"Accept": "application/json"},
            )
        except requests.RequestException as exc:
            raise ChecklistBankError(
                "Catalogue of Life is not reachable. Check the internet connection "
                "of the Specify server and try again."
            ) from exc
        if response.status_code == 404:
            raise ChecklistBankError("The record was not found in Catalogue of Life.")
        if not response.ok:
            raise ChecklistBankError(
                f"Catalogue of Life answered with an error (HTTP {response.status_code})."
            )
        try:
            return response.json()
        except ValueError as exc:
            raise ChecklistBankError("Catalogue of Life returned an invalid answer.") from exc

    def _dataset_path(self, path):
        """Adds database prefix to the path."""

        return f"dataset/{self.dataset_key}/{path.lstrip('/')}"

    # datasets

    def dataset(self):
        """Release information about the dataset. For example latest release of Catalogue of Life is ``3LR``."""

        return self._get(f"dataset/{self.dataset_key}")

    def search_datasets(self, query=None, limit=20):
        """Search others databases names from ChecklistBank starting with ``query``."""

        payload = self._get("dataset", q=query, limit=limit, offset=0)
        return [row for row in _list_payload(payload) if isinstance(row, dict)]

    # names

    def search(self, query, *, kingdom=None, limit=20,):
        """Search scientific names starting with ``query``.

        Returns ``(total, results)`` where each result is a ChecklistBank
        name usage search result (``usage`` + ``classification``).
        """

        payload = self._get(
            self._dataset_path("nameusage/search"),
            q=query,
            type="PREFIX",
            content="SCIENTIFIC_NAME",
            limit=limit,
            offset=0,
            taxonId=KINGDOM_FILTERS.get((kingdom or "").lower()),
        ) # Only official scientific names starting with query
        if not isinstance(payload, dict):
            raise ChecklistBankError("Catalogue of Life returned an invalid answer.")
        results = [row for row in payload.get("result") or [] if isinstance(row, dict)]
        return int(payload.get("total") or len(results)), results

    def taxon(self, taxon_id):
        """Works only for **ACCEPTED NAMES!**."""

        return self._get(self._dataset_path(f"taxon/{taxon_id}"))

    def name_usage(self, usage_id):
        """Return a name usage, which may be a synonym."""

        return self._get(self._dataset_path(f"nameusage/{usage_id}"))

    def classification(self, taxon_id):
        """Ancestors of a taxon, from the highest rank down to the direct parent."""

        payload = self._get(self._dataset_path(f"taxon/{taxon_id}/classification"))
        return [row for row in payload if isinstance(row, dict)] if isinstance(payload, list) else []

    def synonyms(self, taxon_id):
        """ChecklistBank returns synonyms for a taxon in different lists:

        ``homotypic`` and ``heterotypic``.
        A single entry may appear in multiple lists. We remove duplicates based on the ID,
        while preserving the original order. """

        payload = self._get(self._dataset_path(f"taxon/{taxon_id}/synonyms"))
        if not isinstance(payload, dict):
            return []
        seen = set()
        result = []
        for key in ("homotypic", "heterotypic"):
            for row in payload.get(key) or []:
                if isinstance(row, dict) and row.get("id") not in seen:
                    seen.add(row.get("id"))
                    result.append(row)
        return result

    def children_count(self, taxon_id):
        """Count how many children of a taxon in the classification tree."""

        payload = self._get(self._dataset_path(f"tree/{taxon_id}/children"), limit=1, offset=0)
        return int(payload.get("total") or 0) if isinstance(payload, dict) else 0

    def children(self, taxon_id, *, limit=1000):
        """Direct children of a taxon in the classification tree."""

        offset = 0
        while True:
            payload = self._get(
                self._dataset_path(f"tree/{taxon_id}/children"),
                limit=min(limit, 1000), # API has own restriction :(
                offset=offset,
            )
            rows = [row for row in _list_payload(payload) if isinstance(row, dict)]
            yield from rows
            total = payload.get("total") if isinstance(payload, dict) else None
            offset += len(rows)
            # Import stops if:
            # Empty page - no data left;
            # We got all we needed;
            # Limit ended.
            if not rows or (isinstance(total, int) and offset >= total) or offset >= limit:
                return


def _list_payload(payload):
    """Different ChecklistBank return a ``list`` or ``dict`` with ``result`` key."""

    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("result", "data", "results", "content"):
            value = payload.get(key)
            if isinstance(value, list):
                return value
    return []
