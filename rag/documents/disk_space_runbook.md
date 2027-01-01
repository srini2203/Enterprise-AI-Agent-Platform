# Disk Space Exhaustion Runbook

## Scope
Diagnosing a full disk or storage volume: "No space left on device" (Errno 28), failed writes, and databases that stop accepting connections because the volume is full.

## Diagnostic Checklist
1. Find which volume or mount path is full and how much space and how many inodes remain.
2. Identify what is growing: logs, temporary files, database write-ahead logs or backups.
3. Check whether failed requests started when writes began to fail.
4. Propose freeing space or growing the volume for operator approval. Do not delete database files by hand.
