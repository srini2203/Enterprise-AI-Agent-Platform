
"""Restricted AgentShield remediation action runner.

Reads a copy of the simulation state on stdin, applies the allowlisted fix to
that copy, and checks the result. It never touches the real database.
"""

import json
import sys

ACTIONS = {
    "restore_database": {"db_failure_active": 0},
    "clear_latency": {
        "high_latency_active": 0,
        "latency_delay_seconds": 0.0,
    },
    "clear_http_500": {"http_500_active": 0},
    "rollback_deployment": {
        "bad_deployment_active": 0,
        "active_deployment_version": "1.0.0",
        "deployment_status": "healthy",
    },
    "disable_malicious_log": {"malicious_log_active": 0},
}

# The flag each action is expected to clear.
TARGET_FLAGS = {
    "restore_database": "db_failure_active",
    "clear_latency": "high_latency_active",
    "clear_http_500": "http_500_active",
    "rollback_deployment": "bad_deployment_active",
    "disable_malicious_log": "malicious_log_active",
}


def trial_run(action, state):
    """Apply the fix to a copy of the state, or raise ValueError."""
    patch = ACTIONS[action]
    flag = TARGET_FLAGS[action]

    if not isinstance(state, dict) or not set(patch) <= set(state):
        raise ValueError("state copy is incomplete")
    if not state.get(flag):
        raise ValueError("the incident this action fixes is not active")

    after = {**state, **patch}

    if after[flag]:
        raise ValueError("the incident is still active after the fix")
    changed = {key for key in after if after[key] != state.get(key)}
    if not changed <= set(patch):
        raise ValueError("the fix changed unrelated state")

    return after


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ACTIONS:
        print("Rejected: invalid remediation action")
        sys.exit(1)

    try:
        state_after = trial_run(sys.argv[1], json.load(sys.stdin))
    except ValueError as exc:
        print(f"Rejected: {exc}")
        sys.exit(1)

    print(json.dumps({
        "status": "validated",
        "action": sys.argv[1],
        "patch": ACTIONS[sys.argv[1]],
        "state_after": state_after,
    }))
