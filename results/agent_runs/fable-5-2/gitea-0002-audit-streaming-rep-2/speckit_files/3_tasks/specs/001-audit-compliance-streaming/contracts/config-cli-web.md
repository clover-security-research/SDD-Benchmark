# Contract: Configuration, command line and pages

**Feature**: `001-audit-compliance-streaming`

## Deployment configuration (`app.ini`)

```ini
[audit]
;; Existing
RECORD_OUTPUT = database
RETENTION_DAYS = 365

;; New
;; Compliance mode: query and export API, streaming, administrable retention,
;; legal holds, redaction and integrity chain. Requires RECORD_OUTPUT = database.
COMPLIANCE = false
;; Lowest retention age, in days, that site admins can set while compliance mode is on.
RETENTION_MIN_DAYS = 90
;; Link each event to the previous one so that changes made outside Gitea can be detected.
INTEGRITY_CHAIN = true
```

| Key | Default | Behaviour |
|-----|---------|-----------|
| `COMPLIANCE` | `false` | Off: nothing in this feature is reachable and existing behaviour is unchanged. On with `RECORD_OUTPUT = disabled`: the instance refuses to start |
| `RETENTION_DAYS` | `30`; `365` when `COMPLIANCE = true` and the key is absent | In compliance mode, the initial retention age until a site admin sets one. `0` keeps events forever |
| `RETENTION_MIN_DAYS` | `90` | Not changeable from the application (FR-029) |
| `INTEGRITY_CHAIN` | `true` | Only read in compliance mode; not changeable from the application (FR-035) |

Outbound connections of streaming follow the existing `[security] ALLOWED_HOST_LIST` and `EGRESS_MODE` and the `[proxy]` settings. No audit-specific network setting exists.

In compliance mode the cron task `delete_old_audit_events` is always registered and uses the administrable retention age and the legal holds; its own `OLDER_THAN` is ignored.

All three keys are documented in `custom/conf/app.example.ini`.

## Command line

```text
gitea admin audit verify
```

Prints the verdict in the terms of `POST /admin/audit/verify` ([rest-api.md](rest-api.md)): range checked, events predating coverage, unverified ranges, and on failure the kind and the first affected event. Exit status `0` on success, `1` on a failed verification, `2` when compliance mode or the chain is off. The run is recorded as an event with CLI origin (FR-018, FR-036).

## Pages

Shown only in compliance mode; all require the same role as their API counterpart and answer `404` otherwise.

| Page | Path | Content |
|------|------|---------|
| Admin → Audit → Events | `/-/admin/monitor/audit_logs` (existing) | Adds time range, target, actor kind and scope filters, a "human activity only" toggle with a visible notice when active (FR-044), and the export in the new format |
| Admin → Audit → Streaming | `/-/admin/audit/stream` | Instance destination form with on-page help, test button, health; list of organization destinations with disable/enable (FR-028) |
| Admin → Audit → Retention | `/-/admin/audit/retention` | Retention age with the minimum shown; holds: list, place, lift |
| Admin → Audit → Redaction | `/-/admin/audit/sensitive_fields` | Built-in terms (read-only) and additions |
| Admin → Audit → Integrity | `/-/admin/audit/integrity` | Run verification, last verdict, recording and delivery figures (FR-047) |
| Org → Settings → Audit log | `/org/{org}/settings/audit_logs` (existing) | Covers the organization and its repositories; same new filters and an export |
| Org → Settings → Audit stream | `/org/{org}/settings/audit_stream` | Organization destination form, test button, health in the reduced category set |

The repository and user audit pages are unchanged.

Form rules shared with the API: the credential field is write-only and rendered empty; a policy refusal shows one fixed message; mutating requests are `POST` with the usual CSRF protection.

## Metrics

Exposed on the existing metrics endpoint when it is enabled (FR-047):

| Metric | Labels |
|--------|--------|
| `gitea_audit_events_recorded_total` | |
| `gitea_audit_record_failures_total` | |
| `gitea_audit_stream_deliveries_total` | `destination` (`instance` or organization name), `result` (`success`, `failure`) |
| `gitea_audit_stream_backlog` | `destination` |
| `gitea_audit_requests_total` | `kind` (`query`, `export`) |
| `gitea_audit_held_events` | |
