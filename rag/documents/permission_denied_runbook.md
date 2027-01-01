# Permission Denied and Access Policy Runbook

## Scope
Diagnosing requests blocked by an authorization or role-based access (RBAC) policy, such as an agent asking for a model or resource it is not allowed to use.

## Diagnostic Checklist
1. Identify who was denied, what they asked for and which policy applied.
2. Decide whether the block is the policy working as intended or a wrong permission.
3. Do not widen permissions to clear an alert.
4. Propose either changing the caller or a reviewed policy change.
