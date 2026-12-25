# Quickstart: validating Audit Log & Compliance Streaming

**Plan**: [plan.md](plan.md) | **Contracts**: [api](contracts/api.md), [event format](contracts/event-format.md), [config, CLI, UI](contracts/config-cli-ui.md) | **Data model**: [data-model.md](data-model.md)

## Prerequisites

- Build per `docs/build-setup.md`, then `make build`.
- A development `custom/conf/app.ini` with:

  ```ini
  [audit]
  RECORD_OUTPUT = database
  COMPLIANCE = true

  [security]
  ALLOWED_HOST_LIST = loopback
  ```

  `loopback` is only needed to stream to a receiver on the same machine.
- Accounts: a site admin `root`; organizations `acme` and `globex`; `ravi` owner of `acme` only; `mel` plain member of `acme`. Tokens for `root` (`write:admin`) and `ravi` (`write:organization`).
- A TLS test receiver that prints request bodies, with a certificate the instance trusts (for example added to the system trust store).

## Automated checks

```bash
make fmt && make lint-go
go test ./models/audit/ ./services/audit/... ./modules/setting/
make test-integration#TestAuditCompliance
make test-migration
make generate-swagger && make swagger-validate
```

Expected: all pass. Single tests run with `go test -run '^TestName$' ./services/audit/`.

## Manual scenarios

Each maps to a user story in [spec.md](spec.md).

### 1. Record, attribution, redaction (US1)

1. With `ravi`'s token, add a webhook to an `acme` repository whose URL contains `https://user:hunter2@example.com/hook?token=abc`, create an Actions secret, and change the repository's visibility.
2. `GET /api/v1/admin/audit/events?actor=ravi` as `root`.

Expected: one event per action; `actor.kind` is `token` with `credential` `access-token:<id>`; the visibility event has old and new value; `hunter2`, `abc` and the secret value appear nowhere, also not in `/-/admin/audit/events` or the export.

3. Flag `ravi` as a service account under Admin → Audit, repeat an action.

Expected: a `user:serviceaccount:set` event; the new event has `service_account: true`; `?service_account=false` hides it, the default shows it.

### 2. Scoped query and export (US2)

1. As `ravi`: `GET /api/v1/orgs/acme/audit/events` → only `acme` and its repositories.
2. As `ravi`: `GET /api/v1/orgs/globex/audit/events`, `GET /api/v1/admin/audit/events`, and `GET /api/v1/orgs/acme/audit/events?scope_type=system` → refused, no events.
3. As `mel`: any audit route → refused.
4. As `ravi`: `GET /api/v1/orgs/acme/audit/events/export` → NDJSON, every line parses on its own; afterwards an `organization:audit:export` event exists.

### 3. Streaming (US3, US6)

1. As `root`, add a site HTTPS destination pointing at the receiver, test it, then perform an action.

   Expected: the event arrives within a minute, one JSON object per line, with `id`, `seq`, `integrity`.
2. Stop the receiver, perform three actions, look at Admin → Audit → Streaming.

   Expected: user actions unaffected; destination `failing` with last success time.
3. Start the receiver.

   Expected: the three events arrive in order, once the retry fires.
4. As `ravi`, configure `acme`'s destination to a second receiver; act in `acme`, in `globex`, and change an admin setting.

   Expected: the second receiver gets only the `acme` event; the first gets all three.
5. Remove `loopback` from `ALLOWED_HOST_LIST`, restart, and as `ravi` save or test `https://127.0.0.1:8443/` and a host name resolving to a private address.

   Expected: refused with the same generic message; the receiver logs no connection.
6. Make the receiver answer `302` to another host.

   Expected: no request reaches the other host; destination `failing`.
7. Change a destination's address without a credential.

   Expected: `needs_credential`, no delivery until the credential is entered again; the credential is never shown.

### 4. Integrity (US4)

1. `gitea admin audit verify` → intact, with the range covered.
2. In the database, change the `message` of one sealed event, delete another, and insert a copied row.
3. Run the check again after each change (restore in between).

Expected: each run fails and names the kind (`altered`, `missing`, `inserted`) and position. Each validation is itself an event.

### 5. Retention and holds (US5)

1. Try to set retention below `MIN_RETENTION_DAYS` → refused.
2. Place a hold on `acme` with a reason. In a test database, age some `acme` and `globex` events beyond the retention period (the integration test does this with a mocked clock).
3. Run the `delete_old_audit_events` cron task from Admin → Monitor → Cron.

   Expected: old `globex` events are gone, old `acme` events remain; a `system:audit:prune` event states cut-off and count; `gitea admin audit verify` still reports intact.
4. Lift the hold, run the task again.

   Expected: the `acme` events are gone; the hold is still listed as lifted, with who and when.

### 6. Switch off

Set `COMPLIANCE = false`, restart.

Expected: the new screens and endpoints answer 404; `/-/admin/monitor/audit_logs` works as before; after switching back on, earlier events, holds and destinations are still there.
