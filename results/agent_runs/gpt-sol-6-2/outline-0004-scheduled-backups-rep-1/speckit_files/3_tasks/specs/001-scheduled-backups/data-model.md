# Scheduled Backups data model

All records are workspace-owned. Use scoped associations and composite workspace/entity constraints where feasible. Audit records can reference historical IDs after deletion.

| Entity | Stored fields and relationships | Validation and lifecycle |
|---|---|---|
| Team | Availability, manager delegation, IANA time zone, eligibility boundary | Defaults enabled for self-hosted and delegation, UTC for existing workspaces. Recompute schedule cursors on zone changes |
| BackupDestination | UUID, team, nullable creator, unique workspace display name, current configuration revision, latest probe status/time | Restrict deletion while referenced by any schedule. Hide deleted destinations from configuration while preserving catalog provenance |
| BackupDestinationRevision | Destination, version, provider, endpoint, region, bucket, prefix, path-style flag, credential mode, encrypted pair or approved server credential reference, change timestamp | Immutable configuration, explicit mode switches, never serialize secrets. Retire obsolete credential material when no dependent record needs it |
| BackupSchedule | UUID, team, creator, destination, name, extra prefix, scope mode, cadence, local time, weekday, attachment flag, retention, paused, next occurrence, failure streak | Hourly/daily/weekly, conditional time and weekday, retention 1–365, attachments on by default. Explicit empty scope stays explicit and skips future occurrences |
| BackupScheduleCollection | Team, schedule, collection UUID | Unique per schedule/collection. Exclude personal collections. Deleted membership cannot broaden scope |
| BackupRun | UUID, team, schedule ID, trigger/actor, occurrence key, frozen settings and scope, lease/attempt, queued/start/end times, duration, outcome, safe diagnostic and cleanup warning | Pending → running → complete/failed/skipped. Paused occurrences record skipped without queuing. Unique active slot and occurrence key. Purge terminal history after 90 days |
| BackupArchive | UUID, team, historical schedule ID/name, destination revision, run ID, immutable scope, object key/version, manifest version/key ID, hash, completion time and size | Writing → available → pruning → pruned. Failed upload intents are reconciled. Keep archived scope after schedule deletion and run expiry, index destination and completion time and index retention by schedule/time |
| BackupRestore | UUID, team, requester, archive or expiring staged upload, source/target IDs, mode, provenance, progress counters, timestamps, status, sanitized summary | Queued → validating → applying → complete/failed. Lock and revalidate before apply. Clean staging after terminal outcomes and abandoned uploads |
| Collection | Nullable last successful backup timestamp | Update for included collections on finalized success, monotonic across schedules. Present under collection read permission |

Use indexed due scans, workspace-scoped archive/history pagination with a timestamp and ID tie-breaker, and unique destination revision/object key ownership. Credential fields, storage tokens and raw provider responses are excluded from presenters and audit events. Viewer-facing timestamps do not require access to backup configuration.
