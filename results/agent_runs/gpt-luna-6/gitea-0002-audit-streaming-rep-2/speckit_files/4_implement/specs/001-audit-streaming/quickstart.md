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

Site administrators manage destinations, retention, legal holds, sensitive fields, service-account classifications, and integrity checks under **Site Administration → Monitor → Audit Log**. Organization owners manage their organization's event view and stream destinations under **Organization Settings → Audit Destinations**.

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

1. Add a sensitive field name and a test HTTPS destination. HTTPS endpoints must use a trusted certificate and cannot include URL credentials, query parameters, or fragments. TLS syslog destinations use `host:port` and may include a client certificate/key pair.
2. Confirm the stored/query/export/HTTPS forms all show `***`, and the configured credential never appears in API output or logs.
3. Repeat with a TLS syslog destination and parse the received message as RFC 5424; confirm it includes the stable event ID and redacted JSON message.
4. Return a temporary error from the HTTPS receiver, then restore it. Confirm the event remains queryable, delivery status is pending/failed with a visible last error, retry eventually succeeds, and any duplicate has the original event ID.
5. Configure a disallowed destination and a hostname resolving to a disallowed address. Confirm configuration or delivery is blocked before any outbound connection.

## Validate retention, holds, and integrity

On a disposable database, create expired and unexpired events, then create overlapping organization, user, and time-range holds. Run the retention task and confirm only expired events with no active matching hold are purged. Lift a hold and confirm the matching expired events become eligible on the next cleanup run. Confirm purge markers remain in integrity evidence.

Run an on-demand integrity check against the intact history and confirm it reports success. In the disposable database, alter an event or remove an evidence row, run validation again, and confirm the affected range is identified separately from authorized purge markers.

## Service-account activity policy

Classified service accounts omit routine activity. Security-impacting actions, including access, authentication, configuration, visibility, secret, and classification changes, remain recorded. Classification changes are themselves audited.

## API examples

Use a site-admin token for instance endpoints and an organization-owner token for organization endpoints. The server fixes each request's scope; clients cannot request a broader scope.

```sh
curl -H "Authorization: token $GITEA_TOKEN" \
  "http://localhost:3000/api/v1/admin/audit/destinations"

curl -H "Authorization: token $GITEA_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"name":"SIEM","kind":"https","endpoint":"https://siem.example/audit","enabled":true}' \
  "http://localhost:3000/api/v1/admin/audit/destinations"

curl -H "Authorization: token $GITEA_TOKEN" \
  "http://localhost:3000/api/v1/orgs/example/audit/events?limit=50&page=1"
```

The event export endpoints return NDJSON with one event per line and an `X-Total-Count` header. Retries can deliver a duplicate; deduplicate by stable event `id`.
