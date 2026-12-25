# Quickstart: Validating Audit Log & Compliance Streaming

## Prerequisites
- Built Gitea (`make build` or tests via `make test-sqlite`), see `make help`.
- `app.ini`:
```ini
[audit]
COMPLIANCE = true
[security]
ALLOWED_HOST_LIST = 127.0.0.1
```
(the loopback allowance is only for the local test receiver in step 5).

## Unit and integration tests
```bash
go test -run 'Redact|Sanitize|Chain|Retention|Hold|Stream|Destination' ./services/audit/... ./models/audit/ ./modules/egress/
GITEA_TEST_CONF=tests/sqlite.ini.tmpl go test -run 'TestAuditCompliance' ./tests/integration/
GITEA_TEST_E2E_FLAGS='admin-audit' make test-e2e
```
Expected: pass. The integration suite covers the scenarios below.

## Manual scenarios
1. **Recording (US1)**: as `user2` with an API token change a repo's visibility; `GET /api/v1/admin/audit/events?action=repo.visibility.change` shows actor, token credential, IP, old/new. Mark a service account via `PATCH /api/v1/admin/users/{u}`, act as it: event has `service_account: true`. Hit an admin route as a normal user: a `denied` event appears.
2. **Redaction (US2)**: create an Actions secret and a webhook with a secret; query and export; no secret value anywhere, only `***`. Put `ghp_…`-like text in a repo description: redacted by pattern.
3. **Scope (US3)**: with an org owner token, `GET /api/v1/orgs/org3/audit/events` returns only org3; `…/admin/audit/events` returns 403; `scope=instance` on the org endpoint returns 403. Export 100k seeded events and watch constant memory.
4. **Integrity (US4)**: `POST /api/v1/admin/audit/validate` → valid. Edit a row's `message` in the DB, re-run → `first_broken_seq` is that row. Run retention with a hold and validate again → still valid.
5. **Streaming (US5)**: start a local TLS receiver (the integration test uses `httptest.NewTLSServer`); create an instance destination, trigger events, see them arrive in order; stop the receiver, trigger more, status becomes `unhealthy`; restart, backlog arrives, no loss. Saving `http://…`, `https://169.254.169.254/` or a redirecting URL is rejected.
6. **Retention/hold (US6)**: set retention to 90 days with `confirm`, 30 is rejected, place a hold on an org, backdate events, run the cron task `delete_old_audit_events`; held events remain, others go; lift the hold and re-run.
7. **UI (US7)**: open `/-/admin/audit` as admin and `/org/org3/settings/audit` as org owner; flip `COMPLIANCE = false`, restart: both 404 and the API returns 404.

## Pre-merge checks
`make fmt`, `make lint-go`, `make lint-templates`, `make generate-swagger`, `make test-sqlite` for touched packages.
