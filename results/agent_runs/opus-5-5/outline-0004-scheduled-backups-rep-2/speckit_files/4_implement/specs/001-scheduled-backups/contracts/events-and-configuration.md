# Contract: Websocket Events, Audit Events, Notifications and Configuration

## Websocket events (server → client)

The plugin processor `BackupsWebsocketProcessor` emits these events. The client handles them in `app/components/WebsocketProvider.tsx` (`useBackupHandlers`).

| Event | Payload | Rooms |
|---|---|---|
| `backupDestinations.create` / `.update` / `.delete` | `presentBackupDestination(...)` (no secret) or `{ modelId }` for delete | `user-<id>` for the actor and every active admin. Other managers see changes when they next fetch the list (the settings page refetches on focus). The event is never sent to the `team-` room, so viewers and guests cannot receive it. |
| `backupSchedules.create` / `.update` / `.delete` | `presentBackupSchedule(...)` or `{ modelId }` | `user-<id>` for admins and for each user who can `read` the schedule |
| `backupRuns.update` | `presentBackupRun(...)` | Backups: the same rooms as the schedule. Restores: `user-<createdById>` and admins. |
| `backups.collectionBackedUp` | `{ collectionId, lastBackedUpAt }` | `collection-<id>` for each id in `includedCollectionIds` after a complete run, and `team-<teamId>` for public collections, using the same channel rules as `getCollectionEventChannels` |

Viewers and guests never receive the destination, schedule or run events (FR-042). They only receive `backups.collectionBackedUp`.

## Audit events (`events` table, `AUDIT_EVENTS`)

These are added to `shared/utils/EventHelper.ts` and to the `Event` union in `server/types.ts`:

| Name | Source | `changes` / `data` |
|---|---|---|
| `backupDestinations.create` / `.update` / `.delete` | `*WithCtx` | Field names and values except `secretAccessKey`. `data.secretChanged: boolean`. |
| `backupDestinations.check` | `Event.createFromContext` | `data: { ok, failedStep? }` |
| `backupSchedules.create` / `.update` / `.delete` | `*WithCtx` | Changed fields, including `collectionIds` |
| `backupSchedules.run` / `.pause` / `.resume` | `Event.createFromContext` | `data: { runId? }` |
| `backupRestores.create` | `Event.createFromContext` | `data: { runId, mode, targetCollectionId, source: "destination" \| "upload" }` |

Every event carries the actor (`actorId`), the `ip` and the `authType`, all filled by `createFromContext` (FR-045).

## Notifications

| `NotificationEventType` | Trigger | Recipients | Channels |
|---|---|---|---|
| `emails.backup_failed` | Third consecutive failed run, once per failure streak (FR-023) | Active admins, plus the creator if they are active and can still `maintain` | In-app `Notification` (`data.backupScheduleId`) and `BackupFailedEmail` |
| `emails.backup_needs_review` | The creator was suspended, deleted, demoted or lost access (FR-018) | Active admins | In-app and `BackupNeedsReviewEmail` |

Email templates check the recipient's subscription in `beforeSend` and return `false` when the recipient is unsubscribed or missing.

## Environment configuration (`server/env.ts`)

| Variable | Type | Default | Effect |
|---|---|---|---|
| `SCHEDULED_BACKUPS_ENABLED` | boolean | `true` | Operator kill switch (FR-044). When `false`: no API, no scheduler and no UI. |
| `BACKUP_ALLOW_SERVER_CREDENTIALS` | boolean | `false` | Self-hosted only. Admin-managed destinations may leave both keys empty and use the default AWS credential chain (FR-004). Ignored on cloud. |
| `BACKUP_ALLOW_PRIVATE_ENDPOINTS` | boolean | `false` | Self-hosted only. Allows private (RFC 1918, ULA) endpoint addresses. Loopback and link-local stay blocked unless the address is also listed in `ALLOWED_PRIVATE_IP_ADDRESSES` (FR-006). Ignored on cloud. |
| `BACKUP_MAX_ARCHIVE_SIZE` | number (bytes) | `21474836480` (20 GiB) | Maximum archive size, enforced while writing and reading (FR-024, FR-038) |
| `ALLOWED_PRIVATE_IP_ADDRESSES` | existing | — | Explicit per-address exceptions, also honored for backups |

**Operator note**: rotating `SECRET_KEY` invalidates archive signatures (see [archive-format.md](./archive-format.md)).

## Workspace preferences (`teams.update`, `preferences`)

| Key | Type | Default | Who can change it |
|---|---|---|---|
| `scheduledBackups` | boolean | `true` | Admins |
| `backupsManagersCanSetUp` | boolean | `true` | Admins |
