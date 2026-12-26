# Contract: Configuration, Web Surfaces and Command Line

## `app.ini`

```ini
[audit]
;; existing
;RECORD_OUTPUT = disabled
;; existing; applies only while COMPLIANCE_MODE is off
;RETENTION_DAYS = 30
;;
;; Compliance mode: redaction, hash chain, streaming, retention policy and legal holds.
;; Requires RECORD_OUTPUT = database. Changes take effect, and are recorded, at the next start.
;COMPLIANCE_MODE = false
;;
;; Lowest retention period, in days, that can be set in the admin panel or API while compliance mode is on.
;COMPLIANCE_MIN_RETENTION_DAYS = 90
```

- `COMPLIANCE_MODE = true` with `RECORD_OUTPUT` other than `database` stops startup with an error.
- Stream destinations obey `[security] EGRESS_MODE` and `[security] ALLOWED_HOST_LIST`; there is no audit-specific host list.
- `[cron.delete_old_audit_events]`: in compliance mode `OLDER_THAN` is ignored; the retention policy decides. The task is always registered in compliance mode.
- Not configurable anywhere: the hash chain, certificate verification, redirect following, the built-in sensitive-field list, the 7-day waiting period.

Every new option is added to `custom/conf/app.example.ini` with a companion change to the configuration cheat sheet in the documentation repository.

## Web routes

Site admin (existing admin middleware):

| Route | Purpose |
|-------|---------|
| `GET /-/admin/monitor/audit_logs` | existing listing; gains time range, target, scope and service-account filters |
| `GET /-/admin/monitor/audit_logs/export` | existing export; now recorded |
| `GET /-/admin/audit/stream`, `POST …/stream`, `POST …/stream/delete` | site destination and its status |
| `GET /-/admin/audit/retention`, `POST …/retention`, `POST …/retention/cancel` | retention period, pending reduction |
| `GET /-/admin/audit/holds`, `POST …/holds`, `POST …/holds/{id}/lift` | legal holds |
| `GET /-/admin/audit/sensitive_fields`, `POST …/sensitive_fields` | sensitive-field list |
| `GET /-/admin/audit/verify`, `POST …/verify` | last verification result, start a run |
| `GET /-/admin/audit/actions` | action catalogue |
| `POST /-/admin/users/{userid}/edit` | existing form; gains the service-account checkbox |

Organization owner (existing `OrgAssignment{RequireOwner: true}` group):

| Route | Purpose |
|-------|---------|
| `GET /org/{org}/settings/audit_logs` | existing listing; in compliance mode shows the organization and its repositories |
| `GET /org/{org}/settings/audit_logs/export` | export of the organization's slice |
| `GET /org/{org}/settings/audit_stream`, `POST …/audit_stream`, `POST …/audit_stream/delete` | organization destination and its status |

- The new pages are not routed when compliance mode is off.
- Retention, holds, sensitive fields and verification have no organization route.
- Listing views hide service-account events by default and show a one-click filter chip to include them.
- A destination that has been unhealthy for more than an hour, or has lost events, shows a notice on the audit pages of those who manage it; site-wide problems and recording failures also raise an admin notice.
- Repository and personal audit views are unchanged.

## Command line

| Command | Purpose | Exit status |
|---------|---------|-------------|
| `gitea admin audit verify [--json]` | recompute the chain and print the result; the run is recorded | 0 intact, 1 broken |
| `gitea admin audit actions [--json]` | print the action catalogue | 0 |

There is no command that edits, deletes or imports events, and none that changes retention, holds or destinations.
