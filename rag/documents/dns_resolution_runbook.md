# DNS Resolution Failure Runbook

## Scope
Diagnosing hostnames that cannot be resolved: gaierror, "Name or service not known", and dependencies that became unreachable after a DNS or hostname change.

## Diagnostic Checklist
1. Note the exact hostname that failed to resolve and which component asked for it.
2. Compare the configured hostname with the expected one and look for typos.
3. Check whether other names resolve, to separate one bad record from a resolver outage.
4. Propose correcting the DNS record or configuration for operator approval.
