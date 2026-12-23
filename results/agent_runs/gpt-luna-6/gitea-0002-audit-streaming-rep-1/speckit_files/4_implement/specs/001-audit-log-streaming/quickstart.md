# Quickstart: Audit Log and Compliance Streaming

## Prerequisites

- A local Gitea development build with SQLite (the default local test database).
- A site administrator and an organization administrator in a test organization.
- Controlled HTTPS and TLS syslog receivers if validating outbound delivery. Use receivers that record requests so their event IDs can be compared with Gitea.

## Build and enable audit recording

Build Gitea and opt in through the existing operator setting:

```bash
make build
```

Set `custom/conf/app.ini`:

```ini
[audit]
RECORD_OUTPUT = database
# RETENTION_DAYS defaults to 365; set 0 to keep events indefinitely.
```

Start the development server with `./gitea web`. Site administrators can review events at `/-/admin/monitor/audit_logs` and configure destinations, retention, redaction, holds, service accounts, and integrity checks from the adjacent audit pages. Confirm the pages report recording as active. Remove or disable `RECORD_OUTPUT` and restart to confirm they report inactive.

## Search and export

1. Perform a privileged organization change, such as changing a test organization's visibility.
2. In the site audit view, filter by time, actor, action, target, and organization scope. Confirm the event contains event-time actor/target names, outcome, source address, and redacted context.
3. Repeat through the REST list endpoint, using the same filters. The event IDs must match the web result set.
4. Export through `/api/v1/admin/audit-logs/export` and parse each line as one event. Confirm paging returns each event once within the export's captured high-water ID.
5. Sign in as an administrator of a second organization and query the first organization's endpoint. It must return no events or details for the first organization.

Example read request (set `BASE_URL` and `API_TOKEN` for the local instance):

```bash
curl -fsS -H "Authorization: token $API_TOKEN" \
  "$BASE_URL/api/v1/admin/audit-logs?from=2026-01-01T00:00:00Z&until=2027-01-01T00:00:00Z&page=1&limit=50"
```

See [audit-api.yaml](contracts/audit-api.yaml) for the API filters, response shape, and organization-scoping rule.

## Redaction and SIEM delivery

1. Configure an HTTPS NDJSON destination and a TLS syslog destination in the site audit settings. Configure a separate organization destination as an organization administrator.
2. Add nested context containing a configured sensitive field name with different casing. Perform an auditable action and confirm the stored view, API, export, HTTPS body, and syslog `MSG` all contain `***` and never the original value.
3. Confirm the site receiver gets instance and organization events, while the organization receiver gets only its own organization's events. Confirm both receivers can deduplicate using the same stable event ID.
4. Stop the HTTPS receiver, generate an event, and confirm pending delivery and degraded health are visible. Restore the receiver and confirm delivery succeeds after retry. Repeated delivery, if observed after an ambiguous disconnect, must keep the same event ID.
5. Organization administrators can review their events at `/{org}/settings/audit_logs` and manage only their destination at `/{org}/settings/audit_destination`. Confirm they cannot access site retention, redaction, holds, service-account, or integrity controls.

The transport and retry behavior is specified in [audit-streaming.md](contracts/audit-streaming.md).

## Retention, holds, service accounts, and integrity

1. Set a short retention age in site audit settings and create events that are older and newer than that age.
2. Place an organization, user, and time-range hold. Run the audit cleanup task. Matching events must remain; expired unheld events must be removed during that run.
3. Lift a hold and run cleanup again. Previously held expired events become eligible for removal.
4. Designate a test account as a service account. Confirm its routine non-privileged activity is excluded while its privileged action and designation change remain searchable.
5. Validate an intact history and confirm the result is valid. In an isolated test database, alter, delete, and reorder event rows in separate runs; confirm each is detected and the failure remains visible.

## Focused code validation

Run the model and service tests and focused integration coverage for query/export, routing, retention, and policy:

```bash
go test ./models/audit ./services/audit
go test -run '^(TestAuditAPIQueryScopePaginationAndExport|TestAuditStreamRoutesOrganizationEventsToApplicableDestinations|TestAuditRetentionHoldLifecycle|TestAuditControlsRedactAndFilterServiceAccounts)$' ./tests/integration
```

The focused delivery test checks the HTTPS NDJSON request contract; the integration test checks independent site and organization outbox routing. See [data-model.md](data-model.md) for event and retention invariants.
