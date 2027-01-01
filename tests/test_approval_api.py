"""The requester's API token must not be able to approve its own request."""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

API = {"Authorization": "Bearer requester-token"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTSHIELD_API_TOKEN", "requester-token")
    monkeypatch.setenv("AGENTSHIELD_APPROVER_TOKEN", "approver-token")
    monkeypatch.delenv("AGENTSHIELD_DISABLE_REMEDIATION", raising=False)
    with TestClient(create_app(tmp_path / "api.db")) as test_client:
        yield test_client


def request_fix(client):
    response = client.post(
        "/api/approvals",
        headers=API,
        json={"incident": "database_failure", "action": "restore_database"},
    )
    return {"approval_id": response.json()["approval_id"]}


def approve(client, body, token):
    return client.post(
        "/api/approvals/approve",
        headers={**API, "X-Approver-Token": token},
        json=body,
    )


def test_requester_cannot_approve(client):
    body = request_fix(client)

    assert approve(client, body, "requester-token").status_code == 401
    execute = client.post("/api/remediation/execute", headers=API, json=body)
    assert execute.status_code == 400


def test_approver_can_approve(client):
    body = request_fix(client)

    assert approve(client, body, "approver-token").json() == {"status": "approved"}


def test_same_token_for_both_roles_is_refused(client, monkeypatch):
    body = request_fix(client)
    monkeypatch.setenv("AGENTSHIELD_APPROVER_TOKEN", "requester-token")

    assert approve(client, body, "requester-token").status_code == 503


def test_approval_is_blocked_when_remediation_is_disabled(client, monkeypatch):
    body = request_fix(client)
    monkeypatch.setenv("AGENTSHIELD_DISABLE_REMEDIATION", "true")

    assert approve(client, body, "approver-token").status_code == 503
