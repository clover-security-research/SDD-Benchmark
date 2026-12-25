# Quickstart: Validating Audit Compliance Streaming

## Prerequisites
`make build` (or `make backend`); an `app.ini` with:
```ini
[audit]
RECORD_OUTPUT = database
COMPLIANCE = true
```
Two throwaway local TLS receivers for HTTPS and syslog (test receivers must be allowed via `[audit] STREAM_ALLOWED_HOST_LIST` in a dev instance).

## Scenarios
1. **Completeness/redaction** (US1): perform repo visibility change, token creation, impersonation; query `GET /api/v1/admin/audit/events`; confirm actor, action, IP, old/new values, no secret values (`***`). See [contracts/audit-api.md](contracts/audit-api.md).
2. **Scope** (US2): as org A admin call org A, org B, and `scope=instance` endpoints; only A succeeds. Export with `/events/export` and confirm one JSON object per line.
3. **Streaming** (US3): create a site and an org destination; trigger events; check each receiver per [contracts/stream-formats.md](contracts/stream-formats.md); stop a receiver, restart Gitea, restore it, confirm no loss; try `http://` and `https://127.0.0.1` URLs → 422.
4. **Retention/hold** (US4): set retention below 90 → rejected; place a hold, run the `delete_old_audit_events` cron from Admin → Monitor, confirm held events remain and a purge event is recorded.
5. **Integrity** (US5): `gitea admin audit verify` → valid; alter a row directly in the DB, re-run → reports first broken seq; run after a purge → still valid.
6. **Flag off** (US6): set `COMPLIANCE = false`; new endpoints return 404 and existing audit pages behave as before.

## Automated checks
```bash
go test -run 'Audit|Redact|Chain|Stream' ./models/audit/ ./services/audit/... ./modules/audit/...
make test-sqlite#TestAdminAudit   # integration (see docs/testing.md)
make fmt && make lint-go && make lint-templates
```
