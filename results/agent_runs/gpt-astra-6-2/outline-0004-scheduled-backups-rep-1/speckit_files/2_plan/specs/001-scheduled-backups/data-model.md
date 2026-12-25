# Persistence and lifecycle

Use UUID primary keys, Sequelize timestamps and team-scoped lookups. Enforce same-team relationships with composite keys or an equivalent transactional constraint. Creator and manual actor references are nullable on departure. Tenant deletion drives cleanup. Introduce additive migrations with safe defaults for existing workspaces.

| Entity | Fields and invariants |
| --- | --- |
| Team backup settings | Enabled, managerDelegation (default true), IANA timezone (default UTC). Deployment entitlement bounds all three. Changing timezone recalculates future UTC cursors. |
| BackupDestination | teamId, creatorId, name, provider, endpoint, region, bucket, prefix, forcePathStyle, credentialMode, encrypted credential pair, masked suffixes, opaque credentialVersion, last sanitized check result/time. Rotate version only on an effective credential change. Restrict deletion while referenced. |
| BackupSchedule | teamId, creatorId, destinationId, name, explicit scopeKind (workspace or selected), folder, cadence, localTime, weekday, retentionCount, includeAttachments, paused, nextDueAt, lastRunId, failureStreak. Daily/weekly require valid HH:mm, weekly also weekday. Retention integer 1–365. Snapshot the derived slug on creation. |
| BackupScheduleCollection | Unique (scheduleId,collectionId). Keep selection semantics after collection loss. If the last member disappears, pause and flag empty scope until repaired. Reject an edit removing the last member unless explicitly switching scope as admin. |
| Archive folder claim | Reserve canonical storage namespace, bucket and normalized path segments. Serialize reservations per physical bucket, including across destinations and workspaces. Reject equality and ancestor/descendant overlap. Map aliases to a provisioned canonical storage namespace. Keep old claims while their archive objects survive moves/deletion. |
| BackupRun | teamId, kind (backup/restore), scheduleId if applicable, optional actorId, trigger, scheduledFor, start/end, outcome, stage, heartbeat/lease, diagnostic, archiveId, bytes, verification, restored counts, omissions, targetCollectionId. Unique scheduled occurrence and partial unique active backup per schedule. Index team/schedule and descending start time. |
| BackupArchive | teamId, scheduleId, runId unique, immutable delivery binding, object key and version/ETag, size, timestamp, original schedule name, source collection IDs, verification metadata. Catalog survives history expiry. Keep retired delivery settings protected for authorized access/cleanup. |
| Collection backup status | Monotonic lastSuccessfulBackupAt for each collection actually included, updated after upload. Expose only through authorized collection reads. |
| Failure notification | Unique (streak-triggering run, recipient, channel), delivery state, retry time. Snapshot union of eligible creator and current admins at threshold and recheck eligibility before delivery. |

### Scheduling and retries

Scan nextDueAt with indexed batches using SKIP LOCKED. In one transaction lock schedule, advance cursor and insert the occurrence or recognize its existing claim. Hourly uses elapsed hours, daily/weekly use team-local calendar occurrences. Choose the first occurrence in a repeated hour and first valid time following a gap. After downtime coalesce missed active ticks into the latest due run. For paused schedules record elapsed due occurrences as skipped in bounded batches within the history window. An overlapping active start returns its run. Use the same admission path for Run now.

Pending → running → complete/failed. A paused tick is terminal skipped. On commit schedule a job keyed by runId, and rescan pending/expired leases to recover handoff or worker loss. Fence reclaimed jobs by lease generation and use the same object key on retry. Persist sanitized terminal results once. Only final backup failure increments the schedule streak, the transition 2→3 creates delivery intents, and success resets it. A skip leaves the streak intact.

After success, prune oldest cataloged copies above retention while holding a per-schedule cleanup claim. Delete only the recorded exact key/version belonging to the claimed namespace. Retry cleanup independently of upload status. Never infer ownership from bucket listings. Expire history after 90 days independently of archive retention. Preserve scope, destination and folder snapshots for active runs and serialize delivery edits with run admission.
