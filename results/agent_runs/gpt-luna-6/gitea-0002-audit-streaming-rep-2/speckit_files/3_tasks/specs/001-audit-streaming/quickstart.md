# Quickstart: Audit Log and Compliance Streaming

This guide describes how to validate the feature after implementation. Use a disposable Gitea instance and database for failure, retention, and integrity scenarios.

## Prerequisites

- Build prerequisites from [`docs/build-setup.md`](../../docs/build-setup.md).
- A local Gitea checkout with SQLite (or one of the supported SQL test databases).
- A site administrator and an organization owner for scope checks.
- A test HTTPS receiver with a trusted TLS certificate and, for the syslog scenario, a TLS syslog collector.

## Enable audit recording

Set the existing opt-in in the instance's `app.ini` and start Gitea. Existing installs default to disabled.

```ini
[audit]
RECORD_OUTPUT = database
RETENTION_DAYS = 365
```

Apply pending migrations during startup. Confirm the site audit management page and API are available to a site administrator. With `[audit].RECORD_OUTPUT` unset or disabled, confirm the feature remains unavailable.

## Validate event recording, scope, filters, and export

1. Perform one covered privileged change in an organization and one instance-scoped administrative change.
2. Query instance events with `from`, `to`, `actor`, `action`, `target`, `page`, and `limit`. Confirm the event ID, actor (including explicit unknown actor when applicable), target, source IP, timestamp, action, and redacted context.
3. Query as the organization owner. Confirm only that organization's events are returned. Try a different organization and instance scope; confirm the request is denied without event data.
4. Export the same filters from the site's and organization's export endpoints. Confirm the content type is `application/x-ndjson`, each line parses as one JSON event, and ordering is stable across pages.

Example shape (replace the origin, token, and scope with the local instance values):

```sh
curl -H "Authorization: token $GITEA_TOKEN" \
  "http://localhost:3000/api/v1/admin/audit/events?from=2026-12-01T00:00:00Z&to=2027-01-01T00:00:00Z&page=1&limit=50"

curl -H "Authorization: token $GITEA_TOKEN" \
  "http://localhost:3000/api/v1/admin/audit/events/export?page=1&limit=1000" \
  | jq -c .
```

## Validate redaction and outbound delivery

1. Configure a sensitive field name and a test HTTPS destination. Add a test event containing that field at the top level and nested in an object/array.
2. Confirm the stored/query/export/HTTPS forms all show `***`, and the configured credential never appears in API output or logs.
3. Repeat with a TLS syslog destination and parse the received message as RFC 5424; confirm it includes the stable event ID and redacted JSON message.
4. Return a temporary error from the HTTPS receiver, then restore it. Confirm the event remains queryable, delivery status is pending/failed with a visible last error, retry eventually succeeds, and any duplicate has the original event ID.
5. Configure a disallowed destination and a hostname resolving to a disallowed address. Confirm configuration or delivery is blocked before any outbound connection.

## Validate retention, holds, and integrity

On a disposable database, create expired and unexpired events, then create overlapping organization, user, and time-range holds. Run the retention task and confirm only expired events with no active matching hold are purged. Lift a hold and confirm the matching expired events become eligible on the next cleanup run. Confirm purge markers remain in integrity evidence.

Run an on-demand integrity check against the intact history and confirm it reports success. In the disposable database, alter an event or remove an evidence row, run validation again, and confirm the affected range is identified separately from authorized purge markers.

## Run repository validation

Run the focused backend packages and API/router package tests, then the project checks appropriate to files changed:

```sh
go test ./models/audit ./services/audit
go test ./routers/api/v1/admin ./routers/api/v1/org ./routers/web/admin ./routers/web/org/setting
make test-integration
make generate-swagger
make lint-go lint-templates
```

Also run frontend tests/lint only if the implementation adds TypeScript or Vue behavior. Follow [`docs/testing.md`](../../docs/testing.md) for database-specific integration and migration validation. These commands are validation steps for implementation; this plan step does not run tests or generate implementation code.
