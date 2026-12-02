from specifyweb.backend.catalogue_of_life.client import ChecklistBankClient, ChecklistBankError


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code
        self.ok = status_code < 400

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs.get("params")))
        for suffix, payload in self.routes.items():
            if url.endswith(suffix):
                return payload if isinstance(payload, FakeResponse) else FakeResponse(payload)
        return FakeResponse({}, status_code=404)


def test_search_sends_prefix_query_and_kingdom_filter():
    session = FakeSession({"/nameusage/search": {"total": 1, "result": [{"id": "X"}]}})
    client = ChecklistBankClient(session=session)
    total, rows = client.search("Betula pen", kingdom="plantae")
    assert total == 1 and rows == [{"id": "X"}]
    url, params = session.calls[0]
    assert url.endswith("dataset/3LR/nameusage/search")
    assert params["type"] == "PREFIX"
    assert params["taxonId"] == "P"


def test_synonyms_are_merged_without_duplicates():
    session = FakeSession({"/synonyms": {
        "homotypic": [{"id": "a"}],
        "heterotypic": [{"id": "b"}, {"id": "a"}],
        "heterotypicGroups": [[{"id": "b"}]],
    }})
    client = ChecklistBankClient(session=session)
    assert [row["id"] for row in client.synonyms("T")] == ["a", "b"]


def test_children_pagination_stops_at_total():
    pages = iter([
        {"total": 3, "result": [{"id": "1"}, {"id": "2"}]},
        {"total": 3, "result": [{"id": "3"}]},
    ])

    class Session:
        def get(self, url, **kwargs):
            return FakeResponse(next(pages))

    client = ChecklistBankClient(session=Session())
    assert [row["id"] for row in client.children("G")] == ["1", "2", "3"]


def test_http_errors_become_readable_messages():
    session = FakeSession({"/taxon/X": FakeResponse({}, status_code=500)})
    client = ChecklistBankClient(session=session)
    try:
        client.taxon("X")
    except ChecklistBankError as error:
        assert "HTTP 500" in str(error)
    else:
        raise AssertionError("ChecklistBankError expected")
