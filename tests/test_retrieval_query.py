"""The runbook search must see what actually went wrong."""

from app.agent import _build_rag_query_from_diagnostics
from rag.service import RagService, ensure_default_runbooks
from platform_db.session import init_platform_db


def diagnostics(message, severity="ERROR"):
    return {"logs": {"logs": [{"severity": severity, "message": message}]}}


def test_error_text_reaches_the_search_query():
    query = _build_rag_query_from_diagnostics(diagnostics("gaierror: Name or service not known"))

    assert "Name or service not known" in query


def test_long_and_routine_logs_are_limited():
    assert len(_build_rag_query_from_diagnostics(diagnostics("x" * 5000))) <= 200
    assert "routine" not in _build_rag_query_from_diagnostics(diagnostics("routine", "INFO"))


def test_new_runbooks_are_added_to_an_existing_store(tmp_path):
    engine = init_platform_db(database_url=f"sqlite:///{tmp_path}/rag.db")
    RagService(engine).ingest_document(
        source_uri="runbooks/old.md", title="Old", category="database", content="old runbook text"
    )

    ensure_default_runbooks(engine)

    titles = {doc["source_uri"] for doc in RagService(engine).list_documents()}
    assert "runbooks/tls_certificate_runbook.md" in titles
