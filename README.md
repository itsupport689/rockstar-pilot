# Rockstar pilot (synthetic only)

This is a disposable rule-checking sandbox. It does not contact n8n, HighLevel, Supabase, WhatsApp, tenants, or any external service. No deployment, real application, approval settings or account integrations are included. SQL models money as integer cents and compares receipts of each type at the stated signing time. All fixture dates and identifiers are invented.

- File A: the 2030-01-10 signing was fully funded, with a separate outstanding commission of $350. The historical review returns NO_DEFECT and no proposed change.
- File B: first rent was $1 short on 2030-01-10; the $1 receipt on 2030-01-11 came later. The historical review returns a proposed R2 correction referencing the original deal, signing time, shortfall and later receipt. It does not write a correction or alter imported history.
- Benzi: only the two literal in-scope messages have routing decisions. UNDECIDED yields ASK_BEN rather than a customer-facing action, including for an already-tagged conversation.

GitHub Actions runs direct INSERTs against a disposable postgres:16 service, then the eight Benzi cases. To reproduce in an existing empty disposable PostgreSQL 16 database, set the standard libpq environment for that test database, then:

```sh
set -eo pipefail
psql -X -v ON_ERROR_STOP=1 -f sql/001_pilot.sql
python3 -I golden_tests/render_db_tests.py | psql -X -v ON_ERROR_STOP=1
python3 -IB golden_tests/check_benzi.py .
```

The path guard rejects additions, edits, deletions and renames into or out of protected paths. Bootstrap must be red: the trusted guard does not yet exist on the base. Later pull_request_target runs only the base guard, with read-only repository permission, and never checks out or executes candidate code. The regular PR runs the tests. An absent or skipped check is not a pass. CODEOWNERS and workflow files alone do not enforce branch protection; no repository settings are being changed.

The separate pilot/planted-benzi branch is based on the foundation and changes only pilot/benzi.py. No PR is intended for that branch.
