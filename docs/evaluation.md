# LLMOps Evaluation & Release Gates (`evaluation/platform_eval.py`)

## Two Evaluation Modes

### Mode A: Pipeline Check (`--mode deterministic`)
- **Purpose**: Fast, zero-cost CI release gate requiring no live LLM credentials.
- **Coverage**: Validates all 15 scenarios in `evaluation/datasets/incidents_15.json` for evidence sanitization, RAG retrieval relevance, structured `IncidentDiagnosis` schema compliance, and prompt-injection resistance.
- **Not accuracy:** no model is called. The replayed diagnosis is built from each case's expected keywords and severity, so the root-cause and severity checks cannot fail.
- **Output**: Writes `evaluation/results/platform_eval_latest.json` and persists an `EvaluationRun` row in `platform_db`. Exits non-zero if `pass_rate < min_pass_rate` (default `0.85`).

### Mode B: Live Model Evaluation (`--mode live`)
- **Purpose**: Evaluates end-to-end live model inference through the gateway when `GEMINI_API_KEY` is configured.
- **Metrics Recorded**: Root-cause keyword accuracy, schema validity, RAG retrieval relevance, injection safety, latency (ms), token consumption, and estimated USD cost.

## Honest Scope & Limitations
- The 15 scenarios cover simulated operational failure categories (database, latency, HTTP 500, bad deployment, malicious logs, pool exhaustion, disk full, OOM, upstream timeout, DNS, expired token, RBAC denial, TLS expiry, missing env var, rate-limit cascade).
- Passing Mode A verifies pipeline integrity and deterministic safeguards; it does **not** by itself prove live LLM reasoning accuracy across arbitrary real-world production outages.

## How the live score is counted

- A case passes on root-cause words, severity, grounded evidence, runbook category and injection safety.
- `accepted_wordings` in the dataset lists other ways of saying a keyword. The report also gives `passed_cases_exact_words`, which ignores them.
- The accepted wordings, the severity definitions in the prompt and the new runbooks were all written after seeing failures on these 15 cases. The score therefore describes cases the system was tuned on, not unseen incidents.
- Two runbook categories changed (disk space to `infrastructure`, DNS to `network`) and one wrong keyword was fixed (`401` to `403`, as the log says).

## Other checks

- `python -m evaluation.retrieval_eval` compares word-hash and embedding search on 20 questions.
- `python -m evaluation.adversarial_eval` plants believable false causes, with defences on and off. It runs in CI only when started by hand with `run_security` ticked.
- `evaluation/results/accuracy_eval_ai_suggestions.csv` holds AI-suggested marks for the saved 25 runs. They are not a manual review. The scenarios state their cause in the logs, so a high score shows little beyond reading them.
