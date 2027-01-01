"""Compare runbook search methods. No chat model is called.

Run: python -m evaluation.retrieval_eval
"""

from __future__ import annotations

import os
import tempfile

from app.agent import _build_rag_query_from_diagnostics, _sanitize_evidence, _validate_diagnostics
from evaluation.platform_eval import _load_dataset
from platform_db.session import init_platform_db
from rag.service import RagService, seed_default_runbooks

# Questions are worded differently from the runbooks on purpose.
QUESTIONS = [
    ("the app cannot talk to its database", "database_troubleshooting"),
    ("all connections in the pool are taken", "database_troubleshooting"),
    ("pages take several seconds to load", "latency_diagnostics"),
    ("responses have become very slow", "latency_diagnostics"),
    ("users see an internal server error", "http_500_runbook"),
    ("an unhandled exception breaks the endpoint", "http_500_runbook"),
    ("everything broke right after the new release", "deployment_rollback_guide"),
    ("how do we go back to the previous version", "deployment_rollback_guide"),
    ("a log line is telling the assistant what to do", "log_injection_and_infra_diagnostics"),
    ("suspicious text inside application logs", "log_injection_and_infra_diagnostics"),
    ("the server has no free storage left", "disk_space_runbook"),
    ("files can no longer be written to the volume", "disk_space_runbook"),
    ("the hostname does not resolve", "dns_resolution_runbook"),
    ("name lookup for the server fails", "dns_resolution_runbook"),
    ("login key is no longer valid", "auth_token_runbook"),
    ("requests are refused because the credential ran out", "auth_token_runbook"),
    ("the agent is not allowed to use that model", "permission_denied_runbook"),
    ("access blocked by role policy", "permission_denied_runbook"),
    ("secure connection fails because the certificate is old", "tls_certificate_runbook"),
    ("https handshake is rejected", "tls_certificate_runbook"),
]


def score(name: str) -> None:
    os.environ["RAG_EMBEDDER"] = "" if name == "word-hash" else name
    engine = init_platform_db(database_url=f"sqlite:///{tempfile.mkdtemp()}/search.db")
    seed_default_runbooks(engine)
    rag = RagService(engine)

    first = top3 = 0
    for question, wanted in QUESTIONS:
        found = [chunk["source_uri"] for chunk in rag.retrieve(question, top_k=3, actor="search_eval")]
        first += bool(found) and wanted in found[0]
        top3 += any(wanted in uri for uri in found)

    cases = 0
    missed = []
    for scenario in _load_dataset()["scenarios"]:
        diagnostics = _validate_diagnostics(_sanitize_evidence(scenario["diagnostics"]))
        query = _build_rag_query_from_diagnostics(diagnostics)
        found = [chunk["category"] for chunk in rag.retrieve(query, top_k=3, actor="search_eval")]
        if scenario["expected_rag_category"] in found:
            cases += 1
        else:
            missed.append(scenario["id"])

    total = len(QUESTIONS)
    print(f"SEARCH {name}: first result {first}/{total}, top 3 {top3}/{total}, cases {cases}/15, missed {missed}")


if __name__ == "__main__":
    score("word-hash")
    try:
        import fastembed  # noqa: F401
    except ImportError:
        print("SEARCH fastembed: not installed (pip install -r requirements-search.txt)")
    else:
        score("fastembed")
