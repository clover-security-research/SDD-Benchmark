# Contract: Configuration

All options belong to `[audit]` in `app.ini` and need a restart. `custom/conf/app.example.ini` and the configuration cheat sheet in the documentation repository must be updated together.

| Option | Default | Meaning |
|---|---|---|
| `COMPLIANCE` | `false` | Turns compliance mode on. Implies `RECORD_OUTPUT = database`. |
| `MIN_RETENTION_DAYS` | `90` | Lowest retention age that can be set in the product. At least 1. |
| `INTEGRITY_KEY` | generated | Key protecting the log against tampering. Back it up; it cannot be replaced later. All nodes need the same key. |
| `INTEGRITY_KEY_URI` | empty | Reads the key from a file, such as `file:/etc/gitea/audit_key`. Cannot be combined with `INTEGRITY_KEY`. |
| `RECORD_OUTPUT` | `disabled` | Unchanged. Ignored when `COMPLIANCE` is on. |
| `RETENTION_DAYS` | `30` | Unchanged when `COMPLIANCE` is off. Otherwise only the starting value on first activation, if set explicitly. |

Existing options that also apply:

- `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST` govern every audit destination. A SIEM on a private address needs an IP or CIDR entry.
- `[cron.delete_old_audit_events] OLDER_THAN` is ignored when `COMPLIANCE` is on.

Startup stops with an explanation when:

- the integrity key cannot be generated and saved, or is shorter than 32 characters;
- the key differs from the one the log was started with.

The key never appears in the admin configuration page, API responses or logs.
