
"""Integration tests for approval-gated remediation."""

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.approvals import approve_approval, create_approval, init_approvals
from app.database import get_app_state, init_db, update_app_state
from app.remediation import execute_remediation


def setup_database(tmp_path):
    db_path = tmp_path / "remediation_test.db"
    init_db(db_path)
    init_approvals(db_path)
    return db_path


def activate_database_failure(db_path):
    update_app_state(db_path, {"db_failure_active": 1})


def valid_sandbox_response(*args, **kwargs):
    state_after = {**json.loads(kwargs["input"]), "db_failure_active": 0}
    return SimpleNamespace(
        returncode=0,
        stdout=json.dumps({
            "status": "validated",
            "action": "restore_database",
            "patch": {"db_failure_active": 0},
            "state_after": state_after,
        }),
        stderr="",
    )


def test_approved_remediation_updates_application_state(
    tmp_path, monkeypatch
):
    db_path = setup_database(tmp_path)
    activate_database_failure(db_path)

    approval = create_approval(
        db_path, "database_failure", "restore_database"
    )
    assert approve_approval(db_path, approval["approval_id"])

    monkeypatch.setattr(
        "app.remediation.subprocess.run",
        valid_sandbox_response,
    )

    result = execute_remediation(db_path, approval["approval_id"])

    state = get_app_state(db_path)

    assert result["status"] == "remediated"
    assert result["incident"] == "database_failure"
    assert result["action"] == "restore_database"
    assert state["db_failure_active"] == 0


def test_invalid_sandbox_response_does_not_change_state(
    tmp_path, monkeypatch
):
    db_path = setup_database(tmp_path)
    activate_database_failure(db_path)

    approval = create_approval(
        db_path, "database_failure", "restore_database"
    )
    assert approve_approval(db_path, approval["approval_id"])

    invalid_response = SimpleNamespace(
        returncode=0,
        stdout=json.dumps({
            "status": "validated",
            "action": "restore_database",
            "patch": {"db_failure_active": 0, "unexpected": 1},
        }),
        stderr="",
    )

    monkeypatch.setattr(
        "app.remediation.subprocess.run",
        lambda *args, **kwargs: invalid_response,
    )

    with pytest.raises(RuntimeError, match="Invalid sandbox response"):
        execute_remediation(db_path, approval["approval_id"])

    state = get_app_state(db_path)
    assert state["db_failure_active"] == 1


def test_docker_failure_does_not_change_application_state(
    tmp_path, monkeypatch
):
    db_path = setup_database(tmp_path)
    activate_database_failure(db_path)

    approval = create_approval(
        db_path, "database_failure", "restore_database"
    )
    assert approve_approval(db_path, approval["approval_id"])

    failed_result = SimpleNamespace(
        returncode=1,
        stdout="",
        stderr="Docker execution failed",
    )

    monkeypatch.setattr(
        "app.remediation.subprocess.run",
        lambda *args, **kwargs: failed_result,
    )

    with pytest.raises(RuntimeError, match="Sandbox rejected remediation"):
        execute_remediation(db_path, approval["approval_id"])

    state = get_app_state(db_path)
    assert state["db_failure_active"] == 1


def test_remediation_approval_cannot_be_replayed(
    tmp_path, monkeypatch
):
    db_path = setup_database(tmp_path)
    activate_database_failure(db_path)

    approval = create_approval(
        db_path, "database_failure", "restore_database"
    )
    assert approve_approval(db_path, approval["approval_id"])

    calls = []

    def mock_docker(*args, **kwargs):
        calls.append(1)
        return valid_sandbox_response(*args, **kwargs)

    monkeypatch.setattr(
        "app.remediation.subprocess.run",
        mock_docker,
    )

    first_result = execute_remediation(
        db_path, approval["approval_id"]
    )

    assert first_result["status"] == "remediated"

    with pytest.raises(
        ValueError,
        match="missing, rejected, or already used",
    ):
        execute_remediation(db_path, approval["approval_id"])

    assert len(calls) == 1
    assert get_app_state(db_path)["db_failure_active"] == 0


SANDBOX_SCRIPT = Path(__file__).resolve().parents[1] / "sandbox" / "remediate.py"
REAL_RUN = subprocess.run


def run_real_sandbox(command, **kwargs):
    """Run the real sandbox script without Docker."""
    return REAL_RUN(
        [sys.executable, str(SANDBOX_SCRIPT), command[-1]], **kwargs
    )


def test_real_sandbox_script_validates_an_active_incident(tmp_path, monkeypatch):
    db_path = setup_database(tmp_path)
    activate_database_failure(db_path)
    approval = create_approval(
        db_path, "database_failure", "restore_database"
    )
    assert approve_approval(db_path, approval["approval_id"])
    monkeypatch.setattr("app.remediation.subprocess.run", run_real_sandbox)

    execute_remediation(db_path, approval["approval_id"])

    assert get_app_state(db_path)["db_failure_active"] == 0


def test_real_sandbox_script_refuses_an_inactive_incident(tmp_path, monkeypatch):
    db_path = setup_database(tmp_path)
    approval = create_approval(
        db_path, "database_failure", "restore_database"
    )
    assert approve_approval(db_path, approval["approval_id"])
    monkeypatch.setattr("app.remediation.subprocess.run", run_real_sandbox)

    with pytest.raises(RuntimeError, match="Sandbox rejected remediation"):
        execute_remediation(db_path, approval["approval_id"])
