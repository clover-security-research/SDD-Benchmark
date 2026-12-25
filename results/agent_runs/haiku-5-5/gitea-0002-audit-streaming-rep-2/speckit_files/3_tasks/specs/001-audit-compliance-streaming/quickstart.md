# Quickstart: validating Audit Log & Compliance Streaming

This guide runs the feature end to end and states the expected result for each scenario. Field and route details are in [contracts/audit-query.md](contracts/audit-query.md) and [contracts/stream-delivery.md](contracts/stream-delivery.md). Schema is in [data-model.md](data-model.md).

## Prerequisites

- Go and Node toolchains as in [docs/build-setup.md](../../docs/build-setup.md). Run `make deps` once.
- A local HTTPS receiver for stream tests. Any TLS endpoint that logs request bodies works; for syslog, a TLS listener that accepts octet-counted frames.
- A throwaway database. SQLite is the default and needs nothing else.

Configuration for the feature (`custom/conf/app.ini`):

```ini
[audit]
RECORD_OUTPUT = database
COMPLIANCE_ENABLED = true
; RETENTION_DAYS is not set, so the default is 365 when the feature is on
```

## 1. Build and list targets

```bash
make help
make build
```

Expected: the build finishes without errors. `make help` lists `test-backend[#TestName]` and `test-integration[#TestName]`.

## 2. Feature off keeps today's behaviour (FR-081)

1. Set `COMPLIANCE_ENABLED = false` (or remove it), start Gitea, perform a privileged action.
2. Open the admin audit page and the organization audit page.

Expected: events are recorded and listed as before. No stream, hold, or chain controls appear. No `prev_hash` or `hash` values are written, and no streams run.

## 3. Organization scope (US2, SC-003)

1. Create organizations A and B, each with a repository. Add a user as admin of A.
2. Perform an action in A's repository and one in B's repository. Perform one site-level action.
3. As the admin of A, open A's audit page.

Expected: A's page shows A's events and events in A's repository, and nothing from B or the site.

4. As the admin of A, request the page with `scope=instance`.

Expected: HTTP 403 and no events in the body.

5. As a regular member of A, open A's audit page.

Expected: 403.

## 4. Redaction (US3, SC-002)

1. As a site admin, change a setting whose payload includes a field named `password`.
2. Create an API token and use it to call an endpoint with `token` in nested JSON parameters.
3. Export the audit log.

Expected: no seeded secret value appears in the export or in the database. Each occurrence shows `***`, and the token's event carries the credential identifier only.

4. Add `pin` to the sensitive-field list. Perform an action with a `pin` field. Confirm the new event is redacted, and that an older event with `pin` is unchanged.

## 5. Streaming to an HTTPS destination (US1)

1. As a site admin, add an HTTPS destination pointing at the local receiver, with a credential header.
2. Try `http://` as the address.

Expected: the save is refused with a reason (FR-011).

3. Save a valid `https://` address and watch the receiver.
4. Perform privileged actions.

Expected: each event reaches the receiver within 60 s, as a JSON array with unique `id` values, in id order (contracts/stream-delivery.md).

5. Stop the receiver. Perform more actions. Restart the receiver after a few minutes.

Expected: the backlog arrives in order with no gaps. The admin page shows the destination as unhealthy while it is down, with the last error, and as healthy again afterwards.

6. Save a destination whose address the outbound policy forbids (for example a loopback address when the policy blocks it).

Expected: the save is refused with a reason (FR-018).

## 6. Organization destination independence (US4)

1. Add an organization destination for A pointing at a second receiver.
2. Perform events in A and in B, and one site event.

Expected: A's receiver gets A's events and the site event, and B's events only reach the site receiver. Stop A's receiver: the site receiver keeps receiving without delay.

## 7. Retention and legal holds (US5, SC-006)

1. Set retention to a short period (for example 1 day in a test database) and create events older than that with a back-dated timestamp.
2. Place a legal hold on organization A.
3. Run the purge task (the `delete_old_audit_events` cron task, or wait for its schedule in a test build).

Expected: A's old events remain, other old events are removed, newer events remain.

4. Place a second hold covering a time range that includes some of A's events, then lift the first hold.

Expected: events covered by the second hold remain after the next purge.

5. As an organization admin, try to place a hold.

Expected: the action is refused (FR-033).

## 8. Tamper-evidence (US6, SC-005)

1. As a site admin, enable tamper-evidence.
2. Generate a few events, then run validation.

Expected: "intact".

3. Edit one stored event's content directly in the database, then run validation.

Expected: validation reports the first affected event by id.

4. Restore the row, delete a middle event directly in the database, and run validation.

Expected: a break at the event after the deleted one.

5. Run a purge on old events, then run validation.

Expected: intact (FR-053), because the purge recorded its range.

6. Run validation on a fresh install where tamper-evidence was never enabled.

Expected: "not enabled" and no hashes in the database (Story 6.4).

## 9. Service accounts (US7, SC-001)

1. Flag a test account as a service account.
2. Make it perform a routine action (a push to a branch) and a privileged action (create a token).
3. View the service-account information on the admin page.

Expected: the token creation is recorded and streamed; the routine push is not recorded, and the excluded count increases by one. The flag change itself is an audit event.

## 10. Automated checks

The test names below are the ones the implementation will create (see tasks.md); they do not exist yet.

Unit tests (run one at a time while iterating):

```bash
go test -run '^TestRedact' ./services/audit/
go test -run '^TestChain' ./services/audit/
go test -run '^TestSyslogFrame' ./services/audit/stream/
make test-backend#TestPrivilegedActionCatalog
```

Integration tests (one database engine, SQLite by default):

```bash
make test-integration#TestAdminAudit
```

Expected: every test passes. Each integration test should finish in under 2 s (AGENTS.md).

E2E test for the admin page (run one file; the file is `tests/e2e/audit.test.ts` once created):

```bash
GITEA_TEST_E2E_FLAGS='tests/e2e/audit.test.ts' make test-e2e
```

Expected: the test passes in under 4 s and uses semantic locators.

Lint what changed:

```bash
make fmt
make lint-go
make lint-templates
make lint-js
```

## 11. Concurrency check (research.md section 4)

Run a load script that performs about 200 privileged actions per second for one minute against PostgreSQL or MySQL, with a stream destination attached.

Expected: the receiver gets every event exactly once after dedupe by `id`, in ascending id order. Any event that arrives late after its id was skipped is reported in the destination's status. A non-zero count means the 30 s wait is too short for that load and must be revisited.

## Troubleshooting

- A destination shows `unknown` health: no batch or health check has run yet. Wait one health interval (5 minutes) or perform an action.
- Events do not reach a new destination: by design, only events recorded after creation are sent (FR-017).
- A purge removed nothing: check that a hold is not active and that the events are older than the retention period.
