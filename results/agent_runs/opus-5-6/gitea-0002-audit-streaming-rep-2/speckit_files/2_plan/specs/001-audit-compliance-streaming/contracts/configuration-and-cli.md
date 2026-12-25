# Contract: Configuration and Command Line

## app.ini

```ini
[audit]
;; Record a complete, tamper-evident audit log. Implies RECORD_OUTPUT = database.
;; Privileged actions are refused when their event cannot be recorded.
;COMPLIANCE_MODE = false
;;
;; Key protecting the audit log against changes made in the database, at least 32 bytes.
;; Required by COMPLIANCE_MODE. Create one with "gitea generate secret AUDIT_INTEGRITY_KEY".
;; Keep a copy: events cannot be verified without the key they were recorded with.
;INTEGRITY_KEY =
;; Alternative location, for example file:/etc/gitea/audit_integrity_key
;INTEGRITY_KEY_URI =
;;
;; Shortest retention in days that site administrators can choose in compliance mode.
;MIN_RETENTION_DAYS = 90
```

| Condition | Result |
|-----------|--------|
| `COMPLIANCE_MODE` without a key, with both key settings, or with a short key | Startup fails with instructions |
| `COMPLIANCE_MODE` with `RECORD_OUTPUT = disabled` | Recording is on |
| `MIN_RETENTION_DAYS` below 1 | Startup fails |
| A retention policy is stored | `RETENTION_DAYS` and `[cron.delete_old_audit_events] OLDER_THAN` are ignored, with a startup warning if set |

Outbound connections follow `[security] ALLOWED_HOST_LIST`, `EGRESS_MODE` and `[proxy]`. There is no streaming-specific network or certificate setting.

## Commands

| Command | Result |
|---------|--------|
| `gitea generate secret AUDIT_INTEGRITY_KEY` | Prints a new key |
| `gitea admin audit verify [--checkpoint FILE] [--json]` | Verifies the log and records the run |
| `gitea admin audit checkpoint [--output FILE]` | Writes a checkpoint |

`verify` exit codes: `0` passed, `1` failed or could not run, `2` unverifiable.

No command edits, inserts or deletes events, or manages streams, holds or retention.
