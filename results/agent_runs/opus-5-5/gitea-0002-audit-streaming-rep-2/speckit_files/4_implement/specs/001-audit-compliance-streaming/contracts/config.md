# Contract: Configuration (`app.ini`)

These options are added to `modules/setting/audit.go` and documented in `custom/conf/app.example.ini`, in the `[audit]` section. There will be a companion PR to the docs cheat sheet, as `docs/development.md` requires.

```ini
[audit]
;; Existing
;RECORD_OUTPUT = disabled
;RETENTION_DAYS = 30
;;
;; Compliance mode: tamper-evident chain, scoped audit API, streaming, legal holds,
;; retention managed from Admin → Audit. Requires RECORD_OUTPUT = database.
;COMPLIANCE = false
;;
;; Lowest retention site admins can set in compliance mode, 0 is not allowed here.
;COMPLIANCE_MIN_RETENTION_DAYS = 90
;;
;; Days before a lower retention, a lifted hold or a removed destination takes effect for purging.
;COMPLIANCE_GRACE_DAYS = 7
;;
;; Non-public hosts organization stream destinations may reach, in the same format as
;; [security] ALLOWED_HOST_LIST. Instance destinations follow [security] EGRESS_MODE and ALLOWED_HOST_LIST.
;ORG_STREAM_ALLOWED_HOST_LIST =
;;
;; SD-ID used in RFC 5424 structured data of syslog destinations.
;SYSLOG_SD_ID = gitea@32473
```

Validation happens at startup, through `loadAuditFrom`:

| Condition | Result |
|---|---|
| `COMPLIANCE = true` and `RECORD_OUTPUT != database` | `log.Fatal` |
| `COMPLIANCE_MIN_RETENTION_DAYS < 1` | Clamped to 1, with a startup warning |
| `COMPLIANCE_GRACE_DAYS < 1` | Clamped to 1, with a startup warning. The spec fixes 7, and lowering it is an operator decision visible in the config file. |
| `ORG_STREAM_ALLOWED_HOST_LIST` | Checked with `checkHostList` like the other host lists |

When compliance mode is on, `RETENTION_DAYS` is ignored. Retention comes from the database policy instead, with a default of 365 days.

These dynamic settings live in `system_setting` and are managed only through Admin → Audit or the API:

- `audit.retention` (JSON)
- `audit.sensitive_fields` (JSON array)

Cron tasks:

| Task | Schedule | Notes |
|---|---|---|
| `delete_old_audit_events` (existing) | `@every 24h` | In compliance mode it's registered even when `RETENTION_DAYS = 0` and uses the compliance purge rules |
| `audit_stream_health` (new) | `@every 10m` | Runs only in compliance mode |
