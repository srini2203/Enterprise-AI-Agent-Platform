# Expired or Invalid Token Runbook

## Scope
Diagnosing authentication failures from an expired, revoked or invalid API key or token, usually shown as HTTP 401 or 403.

## Diagnostic Checklist
1. Identify the key by its identifier only. Never log or repeat the secret value.
2. Check its expiry time and whether it was revoked.
3. Check whether every request using that key fails while other keys work.
4. Propose issuing or rotating a key for operator approval.
