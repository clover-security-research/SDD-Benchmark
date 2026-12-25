# Data Model: Account Move

**Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

New tables go in `packages/prisma/schema.prisma`. Existing tables are not changed, apart from relation fields on `User`. All queries go through repositories in `packages/features/account-move/repositories/`.

## Overview

```text
User 1──0..1 AccountExport 1──0..1 AccountMoveBlob 1──* AccountMoveBlobChunk
User 1──*    AccountImport 1──0..1 AccountMoveBlob
             AccountImport 1──*    AccountImportStep
User 1──*    AccountMoveOrigin
AccountMoveTrustedSource, AccountMoveMetric (stand-alone)
```

## AccountExport

One row per user. Creating a new export deletes the old row in the same transaction, which removes its file and link (FR-003).

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `userId` | int, **unique**, FK `User`, cascade | At most one per user |
| `status` | `AccountExportStatus` | `QUEUED`, `RUNNING`, `READY`, `FAILED` |
| `tokenHash` | string, unique | SHA-256 of the link token |
| `tokenEncrypted` | string | For **Copy bundle link** |
| `byteSize` | int, nullable | |
| `downloadCount`, `lastDownloadedAt` | int, datetime? | FR-014. Link and settings-page downloads both count |
| `failureCode` | string, nullable | Fixed code, no free text |
| `leaseToken`, `leaseExpiresAt`, `attempts` | | See Leases |
| `createdAt`, `expiresAt` | datetime | `expiresAt = createdAt + 7 days` |

Index: `(status, leaseExpiresAt)`, `(expiresAt)`.

```text
QUEUED → RUNNING → READY → (deleted: user, new export, expiry clean-up)
            └────→ FAILED (after 3 attempts; the user is emailed)
```

## AccountImport

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `wayIn` | `AccountImportWayIn` | `MY_ACCOUNT`, `SIGN_UP`, `ADMIN`, `CALCOM`. Never changes, and decides rules and outbound policy on every run |
| `status` | `AccountImportStatus` | See below |
| `targetUserId` | int?, FK `User`, **cascade** | Set by the server only. Empty until the account exists for `SIGN_UP` and `ADMIN` |
| `startedById` | int?, FK `User`, set null | Empty for `SIGN_UP` |
| `batchId` | uuid? | Groups one admin submission |
| `claimHash` | string? | `SIGN_UP` only (R13). Cleared when the account is created |
| `visitorIpHash` | string? | `SIGN_UP` quota only. Cleared when the account is created |
| `sourceType` | `AccountImportSource` | `UPLOAD`, `LINK`, `CALCOM_API` |
| `sourceOrigin` | string? | Scheme, host and port only. Safe to show |
| `linkEncrypted` | string? | Removed once the bundle is stored |
| `emailConfirmedBySource` | boolean, default false | Set by the downloader only (R13) |
| `bundleSha256`, `sourceKey`, `bundleExportedAt` | | From the validated bundle |
| `subjectName`, `subjectEmail` | string? | Shown in the preview and admin list. Not used for permissions |
| `preview` | json? | Counts, conflicts and warnings |
| `previewDigest` | string? | Hash of bundle, target, conflicts and rule version |
| `decisions` | json | Validated: slug choices and username |
| `roleApprovedById`, `roleApprovedAt` | int?, datetime? | FR-022. `ADMIN` only |
| `accountCreatedAt` | datetime? | Role and lock are applied only when this is set, never on a re-run |
| `passwordEmailSentAt` | datetime? | `ADMIN` only |
| `runNumber` | int, default 0 | Increased by each run |
| `failureCode`, `failureHttpStatus` | string?, int? | Codes from R12 |
| `leaseToken`, `leaseExpiresAt`, `attempts` | | See Leases |
| `reconnectsCheckedAt` | datetime? | R18 |
| `createdAt`, `confirmedAt`, `startedAt`, `finishedAt` | datetime | |
| `retainUntil` | datetime | When the stored bundle and link are removed (R14) |

Indexes: `(targetUserId)`, `(startedById)`, `(batchId)`, `(status, leaseExpiresAt)`, `(retainUntil)`, `(createdAt)`.

**Partial unique index** (raw SQL in the migration, noted in the schema as other partial indexes are): `UNIQUE (targetUserId) WHERE status IN ('QUEUED','RUNNING')`. This enforces FR-043 in the database.

### Status

```text
RECEIVING ─┐ upload
FETCHING  ─┼→ VALIDATING → AWAITING_CONFIRMATION → QUEUED → RUNNING → COMPLETED
READING   ─┘ Cal.com │                              ↑          └────→ FAILED
     └───────────────┴→ REJECTED                    └── run again ─────┘
```

- `REJECTED`: download, reading or validation failed. Nothing was changed. A `LINK` import can be tried again from here.
- `COMPLETED` can contain warnings and skipped items. `FAILED` means that a step did not complete. Both can be run again until `retainUntil`.
- A re-run of a `FAILED` run starts at the first step that did not succeed. A re-run of a `COMPLETED` run starts from the beginning.

## AccountImportStep

One row per step and run. It is written in the same transaction as the step's data (FR-042).

| Field | Type | Notes |
|---|---|---|
| `importId`, `runNumber`, `key` | **unique** together, FK cascade | Keys: `profile`, `schedules`, `apps`, `eventTypes`, `bookings:0001…`, `webhooks`, `checks` |
| `status` | `SUCCEEDED`, `FAILED` | |
| `created`, `updated`, `skipped` | int | |
| `items` | json | Skipped items, warnings and app states as `{ code, params }`. Limited to 500 entries plus a count |
| `startedAt`, `finishedAt` | datetime | Step timings (FR-054) |

Each group of 100 bookings is its own step, so a large account does not need one long transaction. The report adds them up as "Bookings".

`items` holds message codes and names of the user's own items. It never holds URLs with secrets, tokens, provider errors or details of other accounts.

## AccountMoveBlob and AccountMoveBlobChunk

| AccountMoveBlob | Type | Notes |
|---|---|---|
| `id` | uuid, PK | Part of the authenticated data |
| `exportId` / `importId` | uuid?, unique, FK cascade | Exactly one is set (check constraint) |
| `byteSize`, `chunkCount`, `sha256` | | Set when complete. An incomplete blob is never read |
| `createdAt` | datetime | |

| AccountMoveBlobChunk | Type | Notes |
|---|---|---|
| `blobId`, `index` | PK, FK cascade | |
| `nonce`, `tag`, `data` | bytes | 256 KiB of plaintext, the last one less (R2, K11) |

## AccountMoveOrigin

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `userId` | int, FK `User`, cascade | Always part of the lookup |
| `sourceKey` | string | R11 |
| `kind` | `AccountMoveItemKind` | `SCHEDULE`, `DATE_OVERRIDE`, `TRAVEL_SCHEDULE`, `OUT_OF_OFFICE`, `EVENT_TYPE`, `CREDENTIAL`, `SELECTED_CALENDAR`, `DESTINATION_CALENDAR`, `BOOKING`, `WEBHOOK` |
| `sourceItemId` | string | Id within the bundle. The uid for bookings |
| `localId` | string? | Empty if the item was skipped |
| `fingerprint` | string? | Bookings only |
| `updatedAt` | datetime | |

Unique: `(userId, sourceKey, kind, sourceItemId)`. Index: `(kind, sourceItemId)`, used only for the "not found" metric.

`localId` is not a foreign key. Each use loads the item with `id = localId AND userId = target`, and a miss means "create".

## AccountMoveTrustedSource

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `origin` | string, unique | Normalised scheme, host and port. No path, no wildcard |
| `createdById` | int?, FK `User`, set null | |
| `createdAt` | datetime | |

`http` origins are accepted because old instances may only have private addresses. The page warns that anyone who can alter that network traffic could forge a confirmation.

## AccountMoveMetric

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `event` | string | `export_created`, `export_downloaded`, `import_finished`, `import_rerun`, `step_duration`, `app_reconnected`, `booking_not_found` |
| `wayIn`, `label`, `value` | string?, string?, int? | `label` is a step key or app slug |
| `createdAt` | datetime, indexed | |

No user, email, address or booking identifier is stored.

## Leases

```text
claim:    UPDATE … SET leaseToken = new, leaseExpiresAt = now + 60 s, status = RUNNING, attempts + 1
          WHERE id = ? AND status IN (work states) AND (leaseExpiresAt IS NULL OR leaseExpiresAt < now)
extend:   every 15 s, WHERE leaseToken = mine
commit:   first statement in each step's transaction, WHERE leaseToken = mine; 0 rows → roll back and stop
```

`attempts` returns to 0 when a step succeeds. After 3 attempts without progress the status becomes `FAILED`.

## Use of existing tables

| Table | On import |
|---|---|
| `User` | Movable fields only. Always loaded with an explicit `locked` condition, because locked users are hidden by default |
| `avatars` | Through `uploadAvatar`, after re-encoding to PNG |
| `Schedule`, `Availability`, `TravelSchedule`, `OutOfOfficeEntry`, `UserHolidaySettings` | Created or updated. `toUserId` stays empty. Built-in reasons are matched by text, custom ones are created for the user |
| `Credential`, `SelectedCalendar`, `DestinationCalendar` | Created or updated, without channels, sync tokens or billing fields |
| `EventType` with `EventTypeCustomInput`, `EventTypeTranslation`, `CalVideoSettings`, `HashedLink` | Created or updated. The target user becomes `userId` and `users` |
| `Booking`, `Attendee`, `BookingSeat`, `BookingReference` | Created or updated. `userId` is the target |
| `Webhook` | Created with `active: false` and no `secret`. `active` is not changed on update |
| `ReminderMail` | One row per imported pending booking (R15) |

A new account gets a default schedule from `UserRepository.create`. The schedule step reuses it for the bundle's default schedule, so no unwanted extra one remains.
