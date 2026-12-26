# Contract: Configuration, Events and Notifications

**Feature**: `001-scheduled-backups` | See [../research.md](../research.md) R3, R5, R12, R17, R18.

## Instance configuration (`server/env.ts`)

| Variable | Type | Default | Effect |
|----------|------|---------|--------|
| `BACKUPS_ENABLED` | boolean | `true` | Instance switch (FR-001). When false no run starts and every backup request is refused. Public (sent to the client). |
| `BACKUPS_MAX_ARCHIVE_SIZE` | number (bytes) | `21474836480` (20 GB) | Cap for one archive (FR-032) and for downloading an archive to restore. |
| `BACKUPS_ALLOW_SERVER_CREDENTIALS` | boolean | `false` | Enables the server-credentials mode (FR-012). Has no effect on the cloud service. Public as a boolean. |
| `BACKUPS_SERVER_CREDENTIALS_BUCKETS` | comma list | — | Buckets the server-credentials mode may use. Required when the switch above is on. |
| `ALLOWED_PRIVATE_IP_ADDRESSES` | comma list (existing) | — | Private addresses and ranges destinations may use (FR-008). Cloud-metadata addresses are refused even if listed. |

Workers need temp space up to `BACKUPS_MAX_ARCHIVE_SIZE`. Scheduled runs need the hourly cron tick (the `cron` service, or an hourly call to the cron endpoint).

## Workspace settings (team preferences, via `teams.update`)

| Preference | Default | Who |
|------------|---------|-----|
| `backupsEnabled` | `false` | admin |
| `collectionManagersCanBackup` | `true` | admin |
| `backupTimezone` | enabling admin's zone, else `UTC` | admin |

## Plan gating (cloud only)

| Capability | Requirement |
|------------|-------------|
| Scheduled backups | `PlanFeature.ScheduledBackups` (Business, Enterprise) or the beta rollout flag |
| Hourly frequency | `PlanFeature.HourlyBackups` (Enterprise) |

Self-hosted instances are not plan-gated.

## Audit events

Recorded with actor, IP address and names of changed fields. No event contains a secret value.

| Event | When |
|-------|------|
| `backupDestinations.create` / `.update` / `.delete` | Destination changes |
| `backupDestinations.check` | A connection check ran (data: outcome per step, no bodies) |
| `backupSchedules.create` / `.update` / `.delete` | Schedule changes (collection additions and removals are listed by id) |
| `backupSchedules.pause` / `.resume` | |
| `backupSchedules.run` | Manual run |
| `backupRestores.create` | Restore requested (data: mode, target collection, source kind, verification once known) |
| `teams.update` (existing) | Workspace backup settings changed |

All are added to `EventHelper.AUDIT_EVENTS`.

## Websocket events

| Event | Sent to | Payload |
|-------|---------|---------|
| `backupRuns.update` | The person who started the run | `BackupRunResponse` |
| `collections.update` (existing) | People who can read the collection | Presented collection including `lastBackupAt` |

## Notifications

| Type | Trigger | Recipients | Channels |
|------|---------|------------|----------|
| `backups.failed` | A schedule's third consecutive failed run; again only after a success followed by three more failures | Active workspace admins, and the schedule's creator if still active and able to read the schedule | In-app and email (`BackupFailedEmail`) |
| `backups.access_lost` | The creator of a schedule, or of a destination a schedule uses, is suspended, removed or stops managing one of the schedule's collections | Active workspace admins | In-app and email (`BackupAccessLostEmail`) |

Emails contain the schedule or destination name, the sanitised storage error where relevant and a link to Settings → Backups. Each template re-checks the recipient's subscription in `beforeSend`.

## Metrics

| Metric | Kind | Tags |
|--------|------|------|
| `backups.run` | counter | `outcome` (`complete`, `failed`, `skipped`), `trigger` |
| `backups.run.duration` | timing | — |
| `backups.archive.size` | gauge | — |
| `backups.restore` | counter | `outcome`, `mode`, `verification` |
| `backups.restore.duration` | timing | `mode` |
| `backups.check_failed` | counter | `provider`, `step` |
