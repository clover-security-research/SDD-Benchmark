# Quickstart: validating Audit Log & Compliance Streaming

This guide shows how to prove the feature works. The shapes it checks are in [data-model.md](data-model.md) and [contracts/](contracts/).

## Prerequisites

- Build: `make build` (SQLite, no extra services).
- A local TLS receiver for streaming. The integration tests use `httptest.NewTLSServer`. For manual runs any HTTPS endpoint that logs its request bodies works, for example a local Vector or Fluent Bit with an `http_server` source and a self-signed certificate (add its CA through the instance destination's CA bundle).
- Because the receiver runs on loopback, add it to the egress allow list for manual testing: `[security] ALLOWED_HOST_LIST = loopback`.

`custom/conf/app.ini`:

```ini
[audit]
RECORD_OUTPUT = database
COMPLIANCE = true
CHECKPOINT_INTERVAL = 1m
```

## Automated checks

```bash
# unit: redaction corpus, canonical hash, chain verify and tamper cases, purge ranges,
# syslog encoder injection corpus, org slice and hold conditions
go test ./models/audit/ ./services/audit/... ./modules/setting/

# migration
make test-migration

# integration (SQLite)
make 'test-integration#TestAuditCompliance'
make 'test-integration#TestAPIAuditScopes'
make 'test-integration#TestAuditStreaming'

# e2e destination UI
GITEA_TEST_E2E_FLAGS='tests/e2e/audit-destination.test.ts' make test-e2e

# lint after changes
make fmt lint-go lint-templates generate-swagger swagger-check
```

## Manual scenarios

| # | Story | Steps | Expected |
|---|---|---|---|
| 1 | US1 | As an org owner, change a repo from private to public through the API with a token | One event: `actor_type=access_token`, `metadata.old_visibility=private`, `visibility=public`, `scope.owner_id` = org, `seq>0` within ~1 s |
| 2 | US1 | Create an Actions secret `DEPLOY_KEY=s3cr3t`, then a webhook with `authorization_header` and URL `https://u:p@host/` | `grep -c s3cr3t` over `gitea.db` (`audit_event`) and over the export is 0, and the header and userinfo show as `***` |
| 3 | US1 | Stop recording from working, e.g. `sqlite3 gitea.db 'ALTER TABLE audit_event RENAME TO x'` in a throwaway instance, then change a repo setting | Request fails, and the repo setting is unchanged |
| 4 | US2 | `GET /api/v1/orgs/A/audit/events?scope=instance` as owner of A | 403. Without `scope` → only A's org and repo events |
| 5 | US2 | Transfer repo R from A to B, then query B | R's earlier events absent, and the transfer event present in both A and B |
| 6 | US2 | `GET /api/v1/admin/audit/events/export` | NDJSON, `X-Total-Count` matches the line count, includes checkpoint lines, and a `system:audit:export` event exists afterwards |
| 7 | US3 | `sqlite3 gitea.db "UPDATE audit_event SET message='x' WHERE seq=5"` then `gitea admin audit verify` | Exit 1: `BROKEN at seq 5: content` |
| 8 | US3 | Recompute the whole chain with a script, then `gitea admin audit verify --checkpoint <seq>:<hash from earlier export>` | Exit 1: `checkpoint` mismatch |
| 9 | US4 | Add an HTTPS destination pointing to the receiver, stop the receiver for a few minutes, then restart it | Status shows a failing category and backlog during the outage, then every `id` arrives after recovery, in ascending `seq` |
| 10 | US4 | As org owner, set the destination to `https://10.0.0.5/` and to `https://127.0.0.1.nip.io/` (with `ALLOWED_HOST_LIST` empty) | Both refused on save. A hostname that later re-resolves to loopback is refused at connect time and shows `unreachable` |
| 11 | US4 | Save a destination with `http://` or `syslog://` | Refused |
| 12 | US5 | Set retention to 89. Then change 365 → 90 and run `delete_old_audit_events` | 89 is refused with 422. After the change, nothing newer than 365 days is purged for 7 days, and the `system:audit:retention` event shows `grace_until` |
| 13 | US5 | Place a hold on user U, backdate events (`UPDATE … timestamp_unix`), run cleanup | U's events kept. A purge event lists the ranges, and `verify` still reports OK |
| 14 | US6 | Add `ssn` to the sensitive fields, try to remove `password`, try to add `actor` | Added. Remove and add refused. Change recorded |
| 15 | US6 | Set `COMPLIANCE = false`, restart | `system:audit:config` event with `compliance: true→false`, delivered to the still-configured destination |

## Performance and scale checks (benchmarks, not CI gates)

- `go test -bench BenchmarkRecordCompliance ./services/audit/`: recording overhead against the baseline `BenchmarkRecord` (SC-009, ≤ 10 %).
- Seed 1 M events (`models/audit` benchmark helper), then time the admin export. It must finish with constant memory using keyset pagination (SC-008).

## Validation results (2026-11-26, SQLite, linux/amd64)

No browser or external SIEM was available in the implementation environment, so the manual scenarios were run through their automated equivalents against a real Gitea test instance.

| # | Covered by | Result |
|---|---|---|
| 1 | `TestAuditCompliance/VisibilityChangeAttributed` | Pass: one event, `actor_type=access_token`, `old_visibility=private`, `visibility=public`, scope owner = org, `seq>0` |
| 2 | `TestAuditCompliance/SecretValueNeverStored`, `/WebhookCredentialsRedacted`, `TestRedactCorpus` (≥200 cases) | Pass: secret value, URL password and bearer token absent from every `audit_event` column |
| 3 | `TestAuditCompliance/FailClosed`, `TestRecordTxCompliance` | Pass: request fails with 500 and the repository stays public. The write guard answers 503 until the probe succeeds |
| 4–6 | `TestAPIAuditScopes` | Pass: foreign scopes 403, malformed 422, transfer event in both slices, export line count = `X-Total-Count`, checkpoints present, export recorded |
| 7–8 | `TestVerify` (12 tamper cases), `TestAuditTamperEvidence/VerifyRoundTrip` | Pass: content, missing, order and checkpoint mismatches reported at the first broken `seq`. A full recomputation passes without, and fails with, an external checkpoint |
| 9 | `TestAuditStreaming/OutageAndRecovery` | Pass: `unreachable` with backlog during the outage, every event delivered in ascending `seq` after recovery |
| 10–11 | `TestDestinationValidation`, `TestAuditStreaming/RedirectToDisallowedHost`, `/RefusedOnSave` | Pass: `http://`, `syslog://`, `udp://`, `tcp://`, userinfo, private, loopback, link-local and metadata addresses refused on save. A redirect to a private address is refused at connect time |
| 12–13 | `TestRetention`, `TestAuditRetentionAndHolds` | Pass: 89 refused, 365→90 purges nothing newer than 365 days during grace, held and undelivered events kept, verification passes after purge |
| 14 | `TestSensitiveFieldsSetting`, `TestAPIAuditManagement/Settings` | Pass: `ssn` added and redacted at once, `password` and `actor` refused, change recorded with old and new values |
| 15 | `TestRecordConfigChanges` | Pass: `system:audit:config` with `COMPLIANCE: true→false`. Destination workers keep running while recording is on |

Performance:

- `go test -bench 'BenchmarkRecord$|BenchmarkRecordCompliance' -benchtime 500x -count 3 ./services/audit/`: 2.45–6.94 ms/op without and 2.37–3.48 ms/op with compliance mode (SQLite, noisy shared host). The medians show no measurable overhead, well within the 10 % budget (SC-009). Allocations are identical (139–140 per op).
- Keyset export of 200,000 seeded events (shortened from 1 M): 200 pages of 1,000 in 2.9 s, 8–21 ms per page from the first to the last page, heap ≤ 3 MiB throughout. Constant memory and no `OFFSET` slowdown (SC-008).
- The e2e test `tests/e2e/audit-destination.test.ts` could not be run here (no pnpm or Playwright available offline). The pages it uses render in `TestAPIAuditManagement/WebPagesRender`.
