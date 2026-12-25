# Phase 1 Data Model: Account Move

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are new, in `packages/prisma/schema.prisma`. No existing column changes. `User` gains back-relations only. IDs are UUIDs unless stated. "Sealed" means encrypted with `atRestCrypto` (R5), with the row ID authenticated.

## AccountExport

One user's current export.

| Field | Type | Rules |
|-------|------|-------|
| `id` | uuid | |
| `userId` | Int, **unique** | FK `User`, cascade. The unique key enforces one active export (FR-012) |
| `status` | `QUEUED`, `BUILDING`, `READY`, `FAILED` | |
| `tokenHash` | String, unique | SHA-256 of the link token |
| `sealedToken` | String | Shown only to the owner |
| `sealedBundleKey` | String? | Cleared when the build ends |
| `salt` | String | Public, also in the manifest |
| `summary` | Json? | Counts and what was left out |
| `createdAt`, `readyAt`, `expiresAt` | DateTime | `expiresAt` = `readyAt` + 7 days |
| lease fields | | See [Leases](#leases) |

Replacing an export deletes the old row and creates a new one in a transaction, so the old link stops at once. A download requires: flag on, status `READY`, not expired, owner not locked. Every failed condition gives the same 404.

```text
QUEUED → BUILDING → READY → (row deleted on delete, replace or expiry)
             └────→ FAILED → (row deleted on replace, or after 24 h)
```

## AccountMoveFile and AccountMoveFileChunk

| Field | Type | Rules |
|-------|------|-------|
| `File.id` | uuid | |
| `File.exportId` / `File.importId` | uuid?, unique | FK, cascade. A check constraint requires exactly one |
| `File.sizeBytes`, `File.sha256` | BigInt, String? | Set when complete, never changed afterwards |
| `File.completedAt`, `File.deleteAfter` | DateTime? | |
| `Chunk.(fileId, index)` | primary key | FK, cascade |
| `Chunk.data` | Bytes | Exactly 4 MiB, except the last |

The running total is checked in the transaction that stores each chunk. Only server-side code reads chunks.

## AccountImport

One run of a bundle against one account, including re-runs of it.

| Field | Type | Rules |
|-------|------|-------|
| `id` | uuid | |
| `wayIn` | `SETTINGS`, `SIGNUP`, `ADMIN`, `CALCOM` | |
| `status` | see below | |
| `targetUserId` | Int? | FK `User`, cascade. Null until sign-up or admin import creates the account |
| `startedByUserId` | Int? | FK `User`, set null. Null for sign-up drafts |
| `batchId` | uuid? | FK `AccountImportBatch`, cascade |
| `claimHash` | String? | Hash of the anonymous draft cookie; cleared when the account is created |
| `sourceKind` | `UPLOAD`, `LINK`, `CALCOM` | |
| `sourceHost` | String? | Host name only |
| `sealedSourceUrl` | String? | Cleared after the fetch, 1 hour at most |
| `sealedApiKey` | String? | Cleared after reading, 1 hour at most |
| `sealedMoveCode` | String? | Cleared after the apps step, 24 hours at most |
| `sealedRotatedSecrets` | String? | Cleared in the apps step's transaction |
| `secretsExpireAt` | DateTime? | The worker and the sweeper both honour it |
| `sourceAccountKey` | String? | From the manifest; only ever used together with `targetUserId` |
| `bundleEmail`, `bundleUsername` | String? | Claims, used for account creation only; cleared after it or on expiry |
| `preview`, `previewHash` | Json?, String? | Confirmation must send the same hash |
| `choices` | Json | `keepBothSlugs`; for admin rows `updateExisting` and `username` |
| `grantAdminRole` | Boolean, default false | Set only by an admin's row choice; cleared when used or when the first run starts |
| `passwordInvitePending` | Boolean, default false | Locked admin-imported accounts |
| `report` | Json? | See [Report](#report) |
| `credentialIdWatermark` | Int? | For the reconnection metric |
| `createdAt`, `confirmedAt`, `startedAt`, `finishedAt` | DateTime | |
| `retainUntil` | DateTime | 24 h before confirmation, 30 days after |
| lease fields | | |

**Partial unique index** (raw SQL in the migration, with a `@@partial_index` comment as elsewhere in the schema): `targetUserId WHERE status IN ('QUEUED','RUNNING')`. This enforces FR-057 even for simultaneous requests.

```text
DRAFT → FETCHING → READY → QUEUED → RUNNING → COMPLETED
  │        │         │                 │    → COMPLETED_WITH_WARNINGS
  │        │         │                 └────→ FAILED
  └────────┴─────────┴→ REJECTED (invalid bundle or fetch failure)
                     └→ row deleted (abandoned for 24 h)

COMPLETED | COMPLETED_WITH_WARNINGS | FAILED → QUEUED   (re-run, stored file present)
```

`REJECTED` keeps the failure category for the report and is deleted after 24 hours. After `retainUntil` the file is deleted; the row and report stay, with `canRerun` false.

## AccountImportStep

| Field | Type | Rules |
|-------|------|-------|
| `(importId, runNumber, step)` | primary key | FK `AccountImport`, cascade |
| `step` | `PROFILE`, `SCHEDULES`, `APPS`, `EVENT_TYPES`, `BOOKINGS`, `IMAGES`, `WEBHOOKS` | Runs in this order: later steps refer to earlier ones |
| `status` | `PENDING`, `DONE`, `FAILED`, `SKIPPED` | Written in the same transaction as the step's data |
| `result` | Json | Counts and issue codes |
| `startedAt`, `finishedAt` | DateTime? | Step duration metric |

An automatic resume continues at the first step that is not `DONE`. A user's re-run increases `runNumber` and runs every step again; origin records make this idempotent.

## AccountImportBatch

`id`, `startedByUserId` (FK, set null), `createdAt`, `confirmedAt`. Up to 50 rows by default, configurable upwards. Batch status is calculated from its imports.

## AccountImportOrigin

Links an item on the target account to its source item.

| Field | Type | Rules |
|-------|------|-------|
| `id` | BigInt | |
| `targetUserId` | Int | FK `User`, cascade |
| `sourceAccountKey` | String | |
| `kind` | `SCHEDULE`, `EVENT_TYPE`, `BOOKING`, `SERIES`, `CREDENTIAL`, `WEBHOOK`, `TRAVEL_SCHEDULE`, `OUT_OF_OFFICE` | |
| `sourceRef` | String | Reference inside the bundle |
| `targetId` | String | ID of the created item, or the new series ID |
| `fingerprint` | String? | Bookings: state right after import |
| `lastImportedAt` | DateTime | |

Unique: `(targetUserId, sourceAccountKey, kind, sourceRef)`. Index: `(targetUserId, kind, targetId)`.

`sourceAccountKey` and `sourceRef` come from the bundle and can be forged. That is safe because every lookup includes `targetUserId`, and the item found must **still** be owned by the target before it is updated.

## AccountMoveAuditLog

`id`, `at`, `action`, `actorUserId` (Int?, no FK), `subjectUserId` (Int?, no FK), `exportId?`, `importId?`, `wayIn?`. Append-only.

Actions: `EXPORT_CREATED`, `EXPORT_DOWNLOADED`, `EXPORT_DELETED`, `IMPORT_STARTED`, `IMPORT_RERUN`, `ACCOUNT_CREATED`, `ADMIN_ROLE_GRANTED`, `SOURCE_DELETED`. No email, IP address, token or URL.

## AccountMoveMetric

`id`, `at`, `name`, `wayIn?`, `step?`, `durationMs?`, `appSlug?`, `outcome?`. No user, import or host.

## AccountMoveRateBucket

`(key, windowStart)` primary key, `count`. `key` is an action plus a hashed subject. Incremented with `INSERT … ON CONFLICT DO UPDATE … RETURNING`. Rows older than 24 hours are deleted.

## Leases

`AccountExport` and `AccountImport` both have `leaseToken`, `leaseExpiresAt` and `attempts`. A job that loses its lease three times becomes `FAILED` with code `interrupted`.

## Report

The report and the preview share one shape and hold codes and numbers, never free text from a bundle or server:

```ts
type AccountMoveIssue = {
  code: IssueCode;            // closed set, translated in the UI
  severity: "info" | "warning" | "error";
  item?: { kind: OriginKind; label?: string }; // label: event type title, schedule name, app name, webhook host
  params?: { count?: number; httpStatus?: number; appSlug?: string; field?: string; date?: string };
};
type StepResult = { created: number; updated: number; skipped: number; issues: AccountMoveIssue[] };
```

Bookings are identified by date and event title only when owned by the target. A `uid` collision gives `booking_not_imported` with a count and nothing else (FR-030, FR-054).

## Retention

| Data | Deleted |
|------|---------|
| Export file and link | Link immediately on delete, replace, expiry or lock; file in the same transaction where possible, otherwise by the sweeper within minutes |
| Abandoned draft or preview | 24 hours |
| Import file | 30 days after confirmation, or when the user deletes it |
| API key, source link | When used, 1 hour at most |
| Move code | After the apps step, 24 hours at most |
| Everything for a deleted user | By cascade |

The sweeper runs from the cron route. Expiry is also checked whenever data is read, so a missing cron delays deletion but never extends access.

## Existing tables written by an import

| Step | Tables |
|------|--------|
| Profile | `User` (classified fields only), `TravelSchedule`, `OutOfOfficeEntry`, `UserHolidaySettings` |
| Schedules | `Schedule`, `Availability`, `User.defaultScheduleId` |
| Apps | `Credential`, `SelectedCalendar`, `DestinationCalendar` |
| Event types | `EventType`, `CalVideoSettings`, `EventTypeCustomInput`, `EventTypeTranslation`, `HashedLink`, event-type calendars |
| Bookings | `Booking`, `Attendee`, `BookingSeat`, `BookingReference`, `Tracking`, `ReminderMail` |
| Images | `Avatar`, `User.avatarUrl` |
| Webhooks | `Webhook` |
