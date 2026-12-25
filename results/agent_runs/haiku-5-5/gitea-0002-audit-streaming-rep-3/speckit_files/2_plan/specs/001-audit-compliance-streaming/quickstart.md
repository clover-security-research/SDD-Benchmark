# Quickstart: Validating Audit Log & Compliance Streaming

A run guide for proving the feature works end to end. Endpoints and formats are in [contracts/admin-api.md](contracts/admin-api.md) and [contracts/stream-formats.md](contracts/stream-formats.md); the data is in [data-model.md](data-model.md). Targets come from `make help` (AGENTS.md).

## Prerequisites

- Go and Node toolchains as required by `docs/build-setup.md`; Git LFS for integration tests (`docs/testing.md`)
- A build: `make build`
- For stream checks: a local TLS receiver (any TLS syslog listener, and a small HTTPS receiver that logs request bodies) reachable from the instance. Use a self-signed certificate and add it as trusted for the test instance only.

## Enable the feature

In the instance config (`custom/app.ini`), set:

```ini
[audit]
RECORD_OUTPUT = database
COMPLIANCE = true
```

Leave `COMPLIANCE` unset to confirm the existing behavior is unchanged (FR-044): the compliance routes return 404 and no chain or destination code runs.

## Scenario 1: Completeness and redaction (US1, SC-001, SC-002)

1. Perform one catalog action through the UI, through the API with a token, and through the CLI.
2. Make an API call that sets a `password` or `token` field.
3. Query `GET /api/v1/admin/audit/events?action=repository:visibility` and read the stored event.

Expected: exactly one event per action, with actor, credential, scope, time, IP and origin. The sensitive value appears as `***` and nowhere else in the response.

Failure check (FR-005, FR-006): force the audit insert to fail (for example by making the table unavailable in a test database) and confirm the action returns an error and no success event exists.

## Scenario 2: Scoped query (US3, SC-003)

1. As an organization owner, call `GET /api/v1/orgs/{org}/audit/events` with a time range and action filter.
2. Call the same endpoint with `scope=instance`, and with another organization's ID.
3. As a non-admin member, call the endpoint.

Expected: step 1 returns only that organization's and its repositories' events. Steps 2 and 3 return 403 and no rows.

## Scenario 3: Streaming to HTTPS (US2, SC-004, SC-005)

1. Create a site destination pointing at the HTTPS receiver: `POST /api/v1/admin/audit/destinations`.
2. Trigger five privileged actions and check the receiver gets them within 1 minute, as NDJSON with `id` values.
3. Stop the receiver, trigger more actions, restart it, and confirm all events arrive in order. Duplicates are allowed only if the receiver deduplicates on `id`.

Negative checks: `http://` address and unencrypted syslog are rejected with 422 (SC-006); a host blocked by `[security]` egress policy is rejected on save.

## Scenario 4: Syslog (US2 scenario 2)

Configure a TLS syslog destination. Confirm each message is RFC 5424 with the event ID in structured data, framed per RFC 6587 octet counting (see [stream-formats.md](contracts/stream-formats.md)).

## Scenario 5: Export (US4, SC-010)

Export a filtered range with more events than one page: `GET /api/v1/admin/audit/events/export`. Expected: `application/x-ndjson`, one event per line, and line count equal to the `X-Total-Count` value. For SC-010 use a seeded store of one million events, and watch memory stay bounded during the export.

## Scenario 6: Retention and holds (US5, SC-007)

1. Set retention to 30 days: `PUT /api/v1/admin/audit/retention`.
2. Create events older than 30 days (seed the test database), place a hold on one organization, and run the `delete_old_audit_events` cron task.
3. Confirm only events outside the hold are removed, and that one summary event records the count removed and the retention applied.
4. Lift the hold, run the task again, and confirm the previously held events are removed.

As an organization owner, attempt `PUT /api/v1/admin/audit/retention` and a hold placement; both must return 403.

## Scenario 7: Chain validation (US6, SC-008)

1. Enable the chain: `PUT /api/v1/admin/audit/chain` with `enabled: true`.
2. Run `POST /api/v1/admin/audit/chain/validate`: expect `valid` and the event count.
3. Edit one stored event's message directly in the database, then run validation: expect `broken` at that event ID.
4. Restore it, delete one event from the middle, run validation: expect `gap` at that position.
5. Run a purge and confirm validation is valid from the first retained event.

## Automated checks

Single Go unit test (AGENTS.md form):

```bash
go test -run '^TestName$' ./services/audit/
```

Backend unit tests for the audit packages (`make test-backend`, or the `#` selector):

```bash
make test-backend#TestRedact
```

Integration test for the scenarios above, on the default SQLite engine:

```bash
make test-integration#TestAuditCompliance
```

Repeat with another database through `GITEA_TEST_DATABASE` (see `docs/testing.md`, "Running against other databases"), since the chain lock and purge batching differ by engine.

Migration check: `docs/testing.md#migration-tests`, run against a database created by the previous release.

E2E for the admin UI, one file at a time (AGENTS.md). The file name is planned; the existing e2e files follow `tests/e2e/<name>.test.ts`:

```bash
GITEA_TEST_E2E_FLAGS='tests/e2e/audit-compliance.test.ts' make test-e2e
```

The `TestRedact` and `TestAuditCompliance` names above are also planned and are created by the tasks phase.

Lint and generated code after changes (AGENTS.md): `make fmt`, `make lint-go`, `make generate-swagger` after API changes, `make lint-templates` for templates.

## Expected outcome

All seven scenarios pass with COMPLIANCE on; with COMPLIANCE off, the existing audit tests pass unchanged and the compliance routes return 404.
