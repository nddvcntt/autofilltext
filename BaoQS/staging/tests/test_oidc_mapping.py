"""Username mapping checks use a synthetic directory and no real personnel data."""
import pytest
from staging import store


class DirectoryConnection:
    def __init__(self, rows):
        self.rows = rows
        self.queries = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def execute(self, query, params=None):
        self.queries.append((query, params))
        return self

    def fetchall(self):
        return self.rows


def test_username_mapping_uses_live_local_identity(monkeypatch):
    connection = DirectoryConnection([dict(id=7, username="Fixture.User")])
    monkeypatch.setattr(store, "_connect", lambda: connection)
    actor = dict(id=7, username="Fixture.User", unit_id=999, sso_sub="stale-directory-subject")
    monkeypatch.setattr(store, "_actor", lambda conn, user_id: actor if user_id == 7 else None)
    assert store.bind_oidc_username("fixture.user") == actor
    queries = " ".join(query for query, _ in connection.queries).lower()
    assert "lower(username)" in queries and "is_active" in queries
    assert not any("sso_sub" in query.lower() for query, _ in connection.queries)


@pytest.mark.parametrize("rows", [[], [dict(id=1), dict(id=2)]])
def test_missing_or_ambiguous_username_denied(monkeypatch, rows):
    monkeypatch.setattr(store, "_connect", lambda: DirectoryConnection(rows))
    monkeypatch.setattr(store, "_actor", lambda *args: pytest.fail("Ambiguous identity must not be loaded"))
    with pytest.raises(PermissionError):
        store.bind_oidc_username("fixture.user")


def test_inactive_actor_denied(monkeypatch):
    monkeypatch.setattr(store, "_connect", lambda: DirectoryConnection([dict(id=7, username="fixture.user")]))
    def inactive(*args):
        raise PermissionError("inactive")
    monkeypatch.setattr(store, "_actor", inactive)
    with pytest.raises(PermissionError):
        store.bind_oidc_username("fixture.user")
