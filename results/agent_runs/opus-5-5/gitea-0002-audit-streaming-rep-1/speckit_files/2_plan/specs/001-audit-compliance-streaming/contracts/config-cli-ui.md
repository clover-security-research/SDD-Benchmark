# Contract: Configuration, CLI and Web UI

## app.ini

```ini
[audit]
RECORD_OUTPUT = database     ; existing; required by COMPLIANCE
RETENTION_DAYS = 30          ; existing; ignored with a warning when COMPLIANCE = true
COMPLIANCE = false           ; new
STREAM_MAX_BACKLOG = 1000000 ; new; per destination, in events
```

- `COMPLIANCE = true` with `RECORD_OUTPUT` other than `database` makes startup fail (`log.Fatal`) with a message naming both keys.
- Outbound connections from destinations obey `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`. No new host-list key is added.
- `custom/conf/app.example.ini` documents the new keys.

## Cron tasks (`services/cron`)

| Name | Default schedule | Runs when |
|---|---|---|
| `delete_old_audit_events` (existing) | `@midnight` | Compliance mode: database retention, holds and delivery guard (R9). Otherwise unchanged. |
| `audit_apply_pending_changes` | `@every 1h` | Compliance mode |
| `audit_chain_checkpoint` | `@every 1h` | Compliance mode |
| `audit_verify_chain` | `@midnight` | Compliance mode. Can also be run manually from Admin → Monitor → Cron. |

## CLI

`gitea admin audit verify [--from-seq N]`

This verifies the chain synchronously. It prints `ok head=<seq>`, or `<altered|gap|broken_link> at seq=<seq>`. The exit code is 0 for ok, 1 for a broken chain, and 2 for a usage or database error. The run is recorded as `audit:chain:verify` with origin `cli`.

No CLI command edits, deletes or purges individual events.

## Web UI

The admin pages extend the existing page at `/-/admin/monitor/audit_logs`, using tabs in `templates/admin/audit/`:

- **Events**: the existing listing plus filters for time range, target, repo and service accounts, and Export. Only compliance mode records the query.
- **Streaming**: site destinations (add, edit, enable, disable, delete) with health columns: status, failing since, backlog and error category. It also has the org-streaming toggle.
- **Retention & holds**: the retention form with the pending change banner (effective date, requester, Cancel), the hold list, placing a hold and requesting a lift.
- **Sensitive fields**: the built-in list (read-only) and custom entries (add only).
- **Integrity**: the chain head, the last verification result, and a "Run verification" button that runs the cron task.

The org pages extend the existing `/org/{org}/settings/audit_logs`:

- **Events**: org-scoped, including the org's repositories, with export.
- **Streaming**: org destinations. When the site disables org streaming, a notice is shown and the add/edit controls are disabled.

All new strings go only in `options/locale/locale_en-US.json`. Event values are rendered with standard template escaping, and the UI never shows destination secrets.
