# Quickstart: Validating Audit Log & Compliance Streaming

A run guide for proving the feature works end to end. Formats and endpoints are in [contracts/](contracts/), entities in [data-model.md](data-model.md).

## Prerequisites

- Build tools from `docs/build-setup.md`; `make build` succeeds.
- A development instance on SQLite with two organizations (`org-a`, `org-b`), a site admin (`sofia`), an owner of `org-a` (`ravi`), a plain member of `org-a` (`mia`) and an access token for each.
- A TLS test receiver you control (any HTTPS endpoint that logs request bodies, and a TLS syslog listener) on a host the instance is allowed to call.

## Setup

```ini
; custom/conf/app.ini
[audit]
RECORD_OUTPUT = database
COMPLIANCE_MODE = true

[security]
; allow the test receiver if it is on a private or loopback address
ALLOWED_HOST_LIST = <receiver address or CIDR>
```

Restart Gitea. Expected: a `system:audit:compliance:enable` event exists, and the admin panel shows the audit pages listed in [contracts/configuration-and-surfaces.md](contracts/configuration-and-surfaces.md).

Check the guard: set `RECORD_OUTPUT = disabled` with `COMPLIANCE_MODE = true` → startup stops with a configuration error.

## Automated checks

```bash
# unit tests: redaction, chain, verification, formats, delivery, policy
go test ./models/audit/ ./services/audit/... ./modules/setting/

# integration tests: access matrix, API, export, retention and holds
make test-integration#TestAuditCompliance
make test-integration#TestAdminAuditLogExport

# schema
make test-migration

# after Go, API and template changes
make fmt && make lint-go && make generate-swagger && make swagger-check && make lint-templates
```

All pass; integration tests stay under two seconds each.

## Scenario 1 — Scoped query and export (US1)

1. As `ravi`, add a webhook to an `org-a` repository and change an `org-a` setting; as `sofia`, do the same in `org-b` and change an instance setting.
2. `GET /api/v1/admin/audit-log` with `sofia`'s token → events from all three places, newest first.
3. `GET /api/v1/orgs/org-a/audit-log` with `ravi`'s token → only `org-a` and its repositories.
4. With `ravi`'s token: `GET /api/v1/orgs/org-b/audit-log`, `GET /api/v1/admin/audit-log`, and `GET /api/v1/orgs/org-a/audit-log?scope_type=system` → refused each time, no event data.
5. With `mia`'s token or no token: any of the above → refused.
6. `GET /api/v1/orgs/org-a/audit-log/export?since=…&actor=ravi` → NDJSON, one event per line, including old and new values of the changed setting; an `organization:audit:export` event appears afterwards.

## Scenario 2 — Completeness and redaction (US2)

1. As site admin, flag an account as a service account; perform a privileged action with it. Expected: `user:serviceaccount:update` is recorded; the action's event exists with `"service_account": true`; the web listing hides it until the service-account filter is switched on.
2. Create an Actions secret; change a password. Expected: events show the field as `set` / `changed`, never the value.
3. Create a webhook whose URL is `https://user:hunter2@host/path` and paste a real access token of the instance into a description field. Expected: the URL appears as `https://user:***@host/path`, the token as `***`.
4. In the sensitive-field page add `ssn`; try to remove `password`. Expected: `ssn` applies to later events, `password` is still listed as built-in, the change is recorded.
5. Search the export for every secret used above → zero matches.

## Scenario 3 — Site streaming (US3)

1. Configure the HTTPS receiver as the site destination with a credential. Perform actions. Expected: batches arrive within a minute as NDJSON with `Authorization: Bearer …`, in `integrity.seq` order.
2. Reload the destination page and call `GET /api/v1/admin/audit-log/stream`. Expected: `has_credential: true`, no credential anywhere, and none in the `system:audit:stream:add` event.
3. Stop the receiver, perform actions, open the page. Expected: `unhealthy`, a failure category, last success time and a growing backlog.
4. Start the receiver. Expected: the backlog arrives in order; status returns to `healthy`.
5. Try `http://…` and `syslog://…` addresses → rejected.
6. Switch to the TLS syslog listener. Expected: one RFC 5424 message per event. Create a repository whose description contains a line break → still exactly one message / one line.

## Scenario 4 — Organization streaming and outbound safety (US4)

1. As `ravi`, configure an `org-a` destination. Act in `org-a`, `org-b` and at instance level. Expected: the `org-a` destination receives only `org-a` events; the site destination receives all.
2. With the default network policy, as `ravi` try `https://127.0.0.1/`, `https://10.0.0.5/`, `https://169.254.169.254/` and a name resolving to one of them. Expected: each is rejected as not allowed and the receiver/host sees no connection.
3. Point an allowed name at a receiver that answers `302` to an internal address. Expected: delivery fails with `redirected`; no request reaches the internal address.
4. Make the receiver answer `500` with a body. Expected: status shows `rejected_by_destination` only.
5. As `mia`, open or call the `org-a` destination → refused.

## Scenario 5 — Retention and legal hold (US5)

1. `PATCH /api/v1/admin/audit-log/retention` with `{"days": 30}` → rejected (below the minimum).
2. Set `{"days": 180}` → `pending` with an effective date seven days out, `system:audit:retention:pending` recorded; cancel it → `system:audit:retention:cancel` recorded.
3. Place a hold on `org-a` with a reason; a hold with no criteria → rejected.
4. In a test database, age some `org-a` and `org-b` events past the retention period and run the `delete_old_audit_events` cron task from the admin panel. Expected: aged `org-b` events are gone, aged `org-a` events remain, one `system:audit:cleanup` event states the range and count.
5. Lift the hold with a reason and run the task again → the aged `org-a` events are removed; the hold is still listed as lifted.
6. As `ravi`, call any retention or hold endpoint → refused.

## Scenario 6 — Verification (US6)

1. `gitea admin audit verify` → `intact`, with the covered range and the recorded cleanups from scenario 5; exit status 0.
2. Directly in the database: change one event's `message`; run again → `broken`, `altered` at that event; restore it.
3. Delete one event row → `missing` at that position. Insert a copy of an event with a new id → `inserted_or_reordered` or `unsealed` at that position.
4. Compare `integrity.seq` / `integrity.hash` of events held by the receiver with the export → identical.
5. Confirm there is no route, API endpoint or command that edits or deletes a single event.
6. Each run left a `system:audit:verify` event.

## Scenario 7 — Switch off

Set `COMPLIANCE_MODE = false` and restart. Expected: a `system:audit:compliance:disable` event, the new pages and endpoints answer 404, the existing audit views and export behave as before. Turn it on again and run verification → the off period is reported as a coverage gap.
