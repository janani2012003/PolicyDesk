"""Data access, tenant isolation and the audit chain."""

import pytest

from app import repo


def doc_ids(services, user) -> set[str]:
    with services.db.session() as conn:
        return {row["id"] for row in repo.list_documents(conn, user)}


@pytest.mark.req("FR-02")
def test_department_documents_are_hidden_from_others(services, users):
    assert "vendor-payments" in doc_ids(services, users["farid"])
    assert "vendor-payments" not in doc_ids(services, users["asha"])
    assert "oncall-policy" in doc_ids(services, users["asha"])


@pytest.mark.req("NFR-SEC-02")
def test_one_organisation_never_sees_another(services, users):
    assert doc_ids(services, users["gita"]) == {"leave-policy"}
    with services.db.session() as conn:
        chunks = repo.readable_chunks(conn, users["gita"], services.embedder.name)
    assert chunks and all("Globex" in c.doc_title for c in chunks)


@pytest.mark.req("NFR-REL-01")
def test_a_failed_transaction_changes_nothing(services):
    with pytest.raises(RuntimeError):
        with services.db.session(write=True) as conn:
            repo.add_tenant(conn, "temp", "Temporary")
            raise RuntimeError("boom")
    with services.db.session() as conn:
        assert not conn.execute("SELECT 1 FROM tenants WHERE id = 'temp'").fetchone()


@pytest.mark.req("NFR-MNT-02")
def test_migrations_run_once(services):
    assert services.db.migrate() == []


@pytest.mark.req("FR-10")
def test_editing_the_audit_log_is_detected(services):
    with services.db.session() as conn:
        assert repo.verify_audit_chain(conn)
    with services.db.session(write=True) as conn:
        conn.execute("UPDATE audit_log SET detail = 'changed' WHERE seq = 2")
    with services.db.session() as conn:
        assert not repo.verify_audit_chain(conn)
