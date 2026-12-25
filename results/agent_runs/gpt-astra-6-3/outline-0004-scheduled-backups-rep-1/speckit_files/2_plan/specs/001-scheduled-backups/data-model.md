# Persistence and invariants

Use Sequelize CLI migrations, UUID primary keys, timestamps and teamId on all tenant records. Enforce same-team references with composite unique keys and foreign keys. Use transactions for related writes. Creator IDs are nullable on departure. Keep attribution snapshots limited to audit identifiers.

| Record | Fields and constraints |
| --- | --- |
| Team preferences | enabled and delegation booleans default true, backupTimeZone validated IANA name default UTC. Operator and commercial eligibility remain external. |
| BackupSigningKey | teamId, keyId, encrypted random key, retiredAt. One active key per team, retain retired keys for old copies. |
| BackupDestination | creatorId, name, provider, endpoint, region, bucket, normalized prefix, pathStyle, credentialMode, encrypted pair or approved binding, credentialVersion, configVersion, checkedAt, checkedVersion, safe step results. Increment credentialVersion only on replacement. |
| BackupSchedule | creatorId, destinationId restricted on delete, name, scope selected or workspace, immutable slug, optional folder, frequency, localTime, weekday, retention, includeAttachments, paused, nextRunAt, lastSlot, failureCount, configVersion, deletedAt. Index live nextRunAt including paused rows. |
| BackupScheduleCollection | unique scheduleId and collectionId for selected mode. Retain deleted IDs as tombstones without cascading scope changes. Index collectionId. |
| BackupFolder | unique canonical storage namespace, bucket and resolved folder, owning scheduleId. Resolve provider aliases and reject overlapping prefixes under a namespace lock. Preserve reservations while copies remain. |
| BackupRun | kind backup or restore, scheduleId optional, actorId or automatic, request IP when present, slot, configuration snapshot without credentials, status, startedAt, finishedAt, object path, bytes, verification, safe error, completed and total page/file counts, omissions, cleanup warnings, lease and attempt token. Index team and start, unique automatic schedule and local slot, partial unique active backup per schedule. |
| BackupArchive | immutable run UUID, team, schedule ID and name, destination locator snapshot, folder, key, version/ETag, bytes, createdAt, manifest digest, scope IDs, deletion state. Unique object locator. Index schedule, folder and time. Independent of run expiry and schedule deletion. |
| BackupCoverage | unique team and collection, lastSuccessAt updated monotonically on confirmed storage. Determine current coverage from live schedules including dynamic whole scope. |
| BackupRecovery | actor, private staged object handle and digest, source archive or upload, expiry, selected collection and page IDs, mode, target, consumption run ID. Bind preview to actor and team. Persist per-run source-to-result mappings and completed items for retry. |

## Lifecycle

- Lock schedule before claiming. Insert queued run and advance automatic slot atomically. Paused slots finish skipped. An overlap advances the automatic cursor without a second job. Manual claims leave the cursor alone. Local slot keys include calendar date and intended hour/minute without offset.
- Enqueue by run UUID after commit. Reconcile unqueued and expired leases each minute. Fence stale attempts under lock at each commit and reconcile an existing upload against run evidence before retry. Reject storage redirection or deletion while dependent work is active.
- Queued → running → complete or failed. Restore progresses through verification before applying. Persist progress with each committed batch. Never retry committed mutations. Expire abandoned previews and staged bytes on terminal outcomes or timeout. Purge terminal history and recovery mappings after 90 days using daily cron.
- Finalize backup exactly once under lock. Failure increments streak, transition to three records a unique alert event. Skips leave streak unchanged. Success resets it and commits archive and coverage before cleanup. Serialize cleanup by schedule, oldest first within the current folder. Mark confirmed removals, retain uncertain rows and retry on next success. Keep archive inventory and signing keys beyond history expiry.
