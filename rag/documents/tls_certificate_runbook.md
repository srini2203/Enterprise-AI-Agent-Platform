# TLS Certificate Failure Runbook

## Scope
Diagnosing failed HTTPS or TLS connections: SSLCertVerificationError, expired certificates, wrong hostnames and untrusted issuers.

## Diagnostic Checklist
1. Record which service presented the certificate and the exact verification error.
2. Check the certificate's expiry date, subject names and issuing chain.
3. Never turn off certificate verification as a fix.
4. Propose renewing or reissuing the certificate for operator approval.
