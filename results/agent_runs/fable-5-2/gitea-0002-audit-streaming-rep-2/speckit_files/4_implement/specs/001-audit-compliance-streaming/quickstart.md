# Quickstart: validating Audit Log & Compliance Streaming

**Feature**: `001-audit-compliance-streaming`

A run guide for proving the feature end to end. Routes and payloads are in [contracts/](contracts/), entities in [data-model.md](data-model.md).

## Prerequisites

- A development build: `make build` (see `docs/development.md`).
- `custom/conf/app.ini` with:

  ```ini
  [audit]
  RECORD_OUTPUT = database
  COMPLIANCE = true

  [security]
  ; only for a local collector; production keeps loopback disallowed
  ALLOWED_HOST_LIST = loopback
  ```

- A site admin (`sofia`), an organization `acme` owned by `ravi`, a second organization `globex`, and a member of `acme` who is not an owner.
- Tokens: `$ADMIN` (`write:admin`), `$ADMIN_RO` (`read:admin`), `$RAVI` (`write:organization`).
- A local HTTPS collector with a certificate the host trusts (for example created with `mkcert`) that appends request bodies to a file, listening on `https://localhost:8443/ingest`.

## Automated checks

```bash
# unit: redaction, canonical form and chain, syslog framing, hold conditions
go test ./services/audit/... ./models/audit/... ./modules/setting/...

# integration: API authorization and scope, streaming to a test collector,
# retention with holds, verification after tampering, completeness catalogue
make test-integration#TestAuditCompliance

# migration
go test ./modelmigration/v29/...

# lint what changed
make fmt && make lint-go && make lint-templates
```

Expected: all pass; each integration test finishes within the limits in `AGENTS.md`.

## Manual scenarios

### 1. Record and redact (US1)

1. As `ravi`, with `$RAVI`, change the visibility of `acme/payments`; create an Actions secret in `acme`; start a migration whose clone address contains `https://user:hunter2@example.com/x.git`.
2. `GET /api/v1/admin/audit/events?actor=ravi` with `$ADMIN`.

Expected: one event per action; the visibility event has `actor_kind: "token"`, an `actor_credential` identifier, old and new visibility in `context`; the secret's value is absent; `hunter2` appears nowhere and the address shows `***`.

### 2. Scoped query (US2)

1. `GET /api/v1/orgs/acme/audit/events` with `$RAVI` → only events with the `acme` owner.
2. `GET /api/v1/orgs/acme/audit/events?scope=instance`, `GET /api/v1/orgs/globex/audit/events`, `GET /api/v1/admin/audit/events` with `$RAVI` → `403` each.
3. `GET /api/v1/admin/audit/events?bogus=1` with `$ADMIN` → `400`.
4. `GET /api/v1/orgs/acme/audit/events/export` with `$RAVI` → NDJSON, one event per line, and a new export event in the log.
5. Set `COMPLIANCE = false`, restart → every route above gives `404`; the existing audit pages still work.

### 3. Instance stream (US3)

1. `PUT /api/v1/admin/audit/stream` with the collector address and a credential → `200`, `has_credential: true`, no credential in the body.
2. `POST /api/v1/admin/audit/stream/test` → `{"ok": true}`; the collector file gains one line.
3. Perform a privileged action → its line arrives within a minute and carries `integrity`.
4. Stop the collector, perform three actions, check `GET /api/v1/admin/audit/stream` → `health.status: "failing"`, `backlog: 3`. Start the collector → the three lines arrive in `seq` order.
5. `PUT` with `http://localhost:8080/` → `422`. `PUT` with `https://10.0.0.1/` (not on the allow list) → `422`, the message names no address.
6. `PUT` with `$ADMIN_RO` → `403`.
7. `DELETE /api/v1/admin/audit/stream` → the removal event is the last line the collector receives.

### 4. Retention and hold (US4)

1. `PUT /api/v1/admin/audit/retention` with `{"retention_days": 30}` → `422` (below the minimum of 90).
2. Age some events in the database of the test instance, place a hold: `POST /api/v1/admin/audit/holds` with `{"org": "acme", "reason": "Case 1"}`.
3. Run the cron task `delete_old_audit_events` from Admin → Monitoring → Cron.

Expected: old events of `acme` remain, other old events are gone, and a purge event states count and time range. After `POST …/holds/{id}/lift` and another run the rest is gone. Each step left its own event.

### 5. Tamper-evidence (US5)

1. `gitea admin audit verify` → success with the range checked, exit status 0.
2. In the database: change the `message` of one event → verification fails with kind `altered` and that event. Restore it; delete one event → `missing`. Restore it; insert a row → `inserted`.
3. After the retention run of scenario 4, verification still succeeds.

### 6. Organization stream (US6)

1. `PUT /api/v1/orgs/acme/audit/stream` with `$RAVI` to a second collector path.
2. Act in `acme` and in `globex`.

Expected: the organization collector receives only `acme` events; the instance collector receives both. A non-owner member gets `403`. `GET /api/v1/admin/audit/streams` lists the destination, and `PATCH /api/v1/admin/audit/streams/acme` with `{"admin_disabled": true}` stops it; `ravi` cannot re-enable it.

### 7. Service accounts (US7)

1. As `sofia`, set the type of account `ci-bot` to `Bot`; act with it.
2. `GET /api/v1/admin/audit/events?actor=ci-bot` → events present with `service_account: true`.
3. `GET /api/v1/admin/audit/events?actor_kind=human` → none of them; the admin page shows the filter notice.

## Done when

Every automated check passes and each manual scenario gives the expected outcome with compliance mode on, and scenario 2 step 5 confirms the off state.
