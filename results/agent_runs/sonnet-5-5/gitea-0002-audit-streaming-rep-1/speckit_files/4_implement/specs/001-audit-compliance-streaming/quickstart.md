# Quickstart: Validating the Feature

## Prerequisites
`make build` (or `make test-sqlite` tooling); config:
```ini
[audit]
RECORD_OUTPUT = database
COMPLIANCE = true
CHAIN = true
```

## Automated validation
- `go test -run 'Audit|Redact|Syslog|Chain|Hold' ./models/audit/ ./services/audit/... ./modules/audit/... ./modules/egress/...`
- `GITEA_TEST_CONF=... make test-sqlite#TestAudit` style integration: `go test -run 'TestAudit' ./tests/integration/` (see `docs/testing.md` for the exact make target)
- `make fmt lint-go generate-swagger` then confirm no diff.

## Scenario checks (map to spec stories)
1. **Record/redact (US1)**: change a repo's visibility as admin; `GET /api/v1/admin/audit?action=repository.visibility` shows old/new; seed `password`, `Token`, nested secret and `https://u:p@host` values → all `***`.
2. **Scope (US2)**: with orgs A/B, org-A admin calls `/orgs/A/audit?scope=org:B` → only A's events; non-admin → 403; export streams NDJSON.
3. **Streaming (US3)**: run a local TLS receiver (allowed via network policy in test config); create destination, generate events, stop/restart receiver → all events arrive in order; `http://`, `https://127.0.0.1`, and a redirecting URL are rejected.
4. **Retention/hold (US4)**: seed old events, set retention, add hold, run cron `delete_old_audit_events` → held survive; lift, rerun → purged.
5. **Chain (US5)**: `gitea admin audit verify` → valid; edit/delete a row in the DB → first broken seq reported; after retention purge → still valid; compare with `--expected-head`.
6. **Flag off (US6)**: `COMPLIANCE=false` → new endpoints 404, existing audit pages unchanged.

Contracts: [audit-api.md](contracts/audit-api.md), [stream-formats.md](contracts/stream-formats.md). Entities: [data-model.md](data-model.md).
