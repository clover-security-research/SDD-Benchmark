# Contract: CLI

This adds a new subcommand group under the existing `gitea admin` command (`cmd/admin.go`, new file `cmd/admin_audit.go`). Events run with `audit.WithCLIDoer`, so CLI use is recorded with `origin = cli` and `actor_kind = cli`.

## `gitea admin audit verify`

```text
gitea admin audit verify [--from-seq N] [--to-seq M] [--checkpoints FILE] [--json]
```

| Flag | Meaning |
|---|---|
| `--from-seq`, `--to-seq` | Range to verify. The default is the whole stored chain. The walk starts at the earliest kept event and uses the purge records to account for removed ranges. |
| `--checkpoints FILE` | NDJSON file of events exported from a SIEM or a previous export. Only `system:audit:checkpoint` and `system:audit:purge` records are used. |
| `--json` | Print the `AuditVerifyResult` JSON ([api.md](api.md)) instead of text |

Exit codes:

| Code | Meaning |
|---|---|
| `0` | Chain verified |
| `1` | Break found. The first break position, type and range are printed. |
| `2` | Usage or configuration error, for example compliance mode off |

The command streams the chain in keyset batches, so memory use stays constant. It records `system:audit:verify` with the range and the result.

Example output on failure:

```text
audit chain: checked 10234 events (seq 1..10234)
FAIL: altered event at seq 512 (id 515); affected range 512..10234
```

## `gitea admin audit purge --dry-run`

```text
gitea admin audit purge --dry-run
```

This prints what the next cleanup run would remove: the count, the time range and the blocking reasons (holds, undelivered destinations, grace). It never deletes anything. Actual purging happens only through the `delete_old_audit_events` cron task (FR-031).
