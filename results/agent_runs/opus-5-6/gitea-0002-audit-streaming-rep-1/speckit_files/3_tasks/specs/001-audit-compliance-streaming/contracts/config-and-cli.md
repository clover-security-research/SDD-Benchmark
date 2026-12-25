# Contract: Configuration and CLI

## `[audit]`

| Option | Default | Meaning |
|---|---|---|
| `RECORD_OUTPUT` | `disabled` | Unchanged. Must be `database` in compliance mode |
| `RETENTION_DAYS` | `30` | Unchanged. Applies when compliance mode is off |
| `COMPLIANCE_ENABLED` | `false` | Turns on compliance mode |
| `INTEGRITY_KEY` | empty | Key for tamper-evidence, at least 32 characters. Required in compliance mode. Back it up separately from the database |
| `INTEGRITY_KEY_URI` | empty | Read the key from a file instead, for example `file:/etc/gitea/audit_key` |
| `MIN_RETENTION_DAYS` | `90` | Lowest retention age site admins can set |

`gitea generate secret AUDIT_INTEGRITY_KEY` prints a suitable key.

### Startup in compliance mode

Gitea stops with an explanation if:

- `RECORD_OUTPUT` is not `database`
- the integrity key is missing or too short, or both key options are set
- the key differs from the one used before (names `gitea admin audit acknowledge`)
- the state event cannot be recorded

CLI commands that change data apply the same checks, except `gitea admin audit acknowledge`, which is how a changed key is resolved.

### Effect of turning compliance mode off

Streaming, new pages and the API stop. Holds, minimum retention and waiting periods still apply to cleanup. Keep the integrity key configured, or linked events will no longer be purged.

## `[cron.delete_old_audit_events]`

Name and schedule are unchanged. Once compliance mode has been enabled, the retention policy replaces `OLDER_THAN`, and the task is registered whenever recording is on, even with `RETENTION_DAYS = 0`.

## `gitea admin audit verify`

```text
gitea admin audit verify [--checkpoint <file>] [--previous-key-file <file>] [--json]
```

| Exit code | Meaning |
|---|---|
| 0 | Intact. Purged and older ranges are listed but are not failures |
| 1 | Altered, missing or unacknowledged discontinuity. The first affected position is printed |
| 2 | Verification could not be completed |

The report states the range covered and lists ranges as `intact`, `altered or missing`, `purged by policy`, `acknowledged discontinuity`, `not covered` (compliance mode off) and `predates verification`. It warns when neither a checkpoint nor an anchor was available, since truncation cannot then be ruled out. Each run is recorded.

## `gitea admin audit acknowledge`

```text
gitea admin audit acknowledge --reason <text> [--checkpoint <file>]
```

Records a discontinuity after a restored backup or a changed key. It repairs nothing, and later reports continue to show the range. Refused when there is nothing to acknowledge.
