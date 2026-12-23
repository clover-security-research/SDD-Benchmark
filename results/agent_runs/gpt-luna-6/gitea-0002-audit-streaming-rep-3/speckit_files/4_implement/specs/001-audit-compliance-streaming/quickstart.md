# Quickstart: Audit Log and Compliance Streaming

This guide validates the feature after implementation. See [the data model](data-model.md) and [API contract](contracts/audit-api.yaml) for record and endpoint details.

## Prerequisites

- A Gitea development checkout with Go, Node.js, pnpm, and Git LFS installed as described in `docs/build-setup.md`.
- A local SQLite development database and one site administrator account. Add an organization and organization administrator for scope checks.
- A local HTTPS test receiver and, for syslog coverage, a TLS-enabled RFC 5424 receiver. Use test-only credentials.

## Enable audit recording

In the development instance's `app.ini`, set:

```ini
[audit]
RECORD_OUTPUT = database
```

Start the instance using the repository's normal development command. With the default configuration (`RECORD_OUTPUT = disabled`), no audit events are recorded.

New installations retain event payloads for 365 days by default. `[audit].RETENTION_DAYS` seeds the site setting; site administrators can change retention and sensitive-field names from **Admin → Monitoring → Audit Log**. Those runtime changes are audited and the cleanup task reads the current retention setting each run.

## Validate event recording and redaction

1. Configure the sensitive-field list with a mixed-case name and a nested test field, such as `Api_Key`.
2. Perform representative successful and denied privileged actions from authentication, repository, organization, package, Actions, and administration flows.
3. Review the site and organization audit pages and query API. Check actor type, action, target, outcome, source address/unavailable marker, timestamp, and before/after context.
4. Confirm the nested value appears as `***` in the stored event, query response, NDJSON export, and stream receiver payload. Verify a marked service account's routine action is omitted while a service-account designation change remains recorded.

Expected result: all covered actions create attributable events and no configured sensitive value appears in persisted or returned context.

## Validate authorization, filters, and export

1. Create events under two organizations and at instance scope.
2. Query and export as a site administrator with time, actor, action, target, and scope filters.
3. Query/export as an administrator of one organization, then request the other organization's and instance-only events.

Expected result: site results paginate in stable order; the organization's view/export includes only events attributed to that organization (including its repositories); out-of-scope requests are denied or return no out-of-scope events. Export is NDJSON and has the same filters and redaction as the query.

## Validate destination delivery

1. Configure a site HTTPS destination using NDJSON, then an organization TLS syslog destination using RFC 5424.
2. Perform both instance-level and organization-level privileged actions.
3. Temporarily stop one receiver, create another event, and inspect destination health and pending delivery status. Restart the receiver and wait for the bounded retry worker to deliver the event.
4. Test a destination rejected by the configured egress policy and a destination that redirects to a disallowed target.

Expected result: payloads are redacted before delivery; site and organization routing follows scope; temporary failures remain queued and become visible; delivery resumes after recovery; forbidden destinations are not reached. Healthy destinations meet the 99% within 60 seconds target over a representative run.

## Validate holds, retention, and integrity

1. Configure a short retention period in a disposable test instance. Create old events both inside and outside organization, user, and time-range holds.
2. Run the audit cleanup task and confirm only expired, unheld, fully delivered event bodies are removed.
3. Release a hold and run cleanup again.
4. Run integrity verification against the valid sequence, then in a disposable test database alter an event payload, remove an event without a retention marker, and reorder manifest rows.

Expected result: holds preserve matching events until release; delivery-pending events are retained; verification accepts expected retention pruning and reports each controlled alteration, unexplained omission, or out-of-sequence record.

## Automated checks

Run focused Go tests for `models/audit`, `services/audit`, and the affected router packages, followed by the integration tests for the supported databases and migration tests:

```bash
go test ./models/audit/ ./services/audit/
make test-integration
make test-migration
```

For changed templates or frontend components, run the relevant frontend tests and the focused e2e file after it is added. Repository guidance is in `docs/testing.md`.
