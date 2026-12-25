# Contract: Configuration, command line, web interface

## Configuration (`app.ini`)

```ini
[audit]
;; Existing
;RECORD_OUTPUT = disabled
;RETENTION_DAYS = 30
;; New
;; Compliance mode: query and export API, streaming, legal holds, redaction, tamper evidence.
;; Requires RECORD_OUTPUT = database, which becomes the default when this is true.
;COMPLIANCE = false
;; Shortest retention period that can be configured, in days. Only settable here.
;MIN_RETENTION_DAYS = 90
```

| Setting | Behavior |
|---|---|
| `COMPLIANCE = false` | Everything behaves as before this feature. New screens and endpoints answer 404. Stored events, holds and integrity values are kept. |
| `COMPLIANCE = true` with `RECORD_OUTPUT = disabled` | Startup fails with a message naming both settings. |
| `RETENTION_DAYS` | In compliance mode the default is 365 when the key is not set, and the value can be changed under Admin → Audit. `0` keeps events forever. |
| `MIN_RETENTION_DAYS` | Values below it are refused in the web interface and API, and the cleanup never uses a shorter period. |
| `[security] EGRESS_MODE`, `ALLOWED_HOST_LIST` | Govern every stream connection. |
| `SECRET_KEY` | Protects stream credentials and keys the integrity values. Changing it makes earlier events unverifiable. |
| `[cron.delete_old_audit_events]` | In compliance mode always registered; applies the retention period, the minimum and legal holds. |

## Command line

```text
gitea admin audit verify
```

Validates the whole chain and prints either the range confirmed intact, or the first discrepancy with its kind and position. Exit status 0 when intact, 1 when a discrepancy was found, 2 when the check could not run. The validation is recorded as an event with origin `cli`.

There is no command that creates, edits, imports or removes events.

## Web interface

All screens answer 404 while compliance mode is off. Event values are shown as plain text.

### Admin → Audit (`/-/admin/audit/…`, site admins)

| Screen | Content |
|---|---|
| Events | Filters (time range, actor, action, target, scope, service account, origin), paged table, export button |
| Streaming | Site destinations (add, edit, test, enable/disable, remove) and every organization's destination with health (disable only) |
| Retention & holds | Retention period with the minimum shown; holds list with place and lift; lifted holds remain listed |
| Redaction | Built-in terms (read-only) and site additions |
| Service accounts | Flagged accounts; flag and unflag |
| Integrity | Run validation; last result |
| Health | Failed event writes (count, first, last), pending events, failing destinations |

### Org → Settings → Audit (`/org/{org}/settings/audit/…`, organization owners)

| Screen | Content |
|---|---|
| Events | The organization's events and those of repositories it owned, same filters, export |
| Streaming | The organization's single destination: configure, test, enable/disable, remove; health as status, last success and coarse category |

Retention, holds, redaction, service accounts, integrity and other organizations' or site destinations are not reachable from here.

### Unchanged

`/-/admin/monitor/audit_logs` (with export), and the organization, repository and user `audit_logs` settings pages keep their current content and access rules.
