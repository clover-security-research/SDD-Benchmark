# Data Model: Account Move

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This describes the new persistence and the existing Cal.diy records the feature reads and writes. Nothing here is applied yet: it needs the schema-change approval listed in plan.md (Open Approvals).

## Existing records touched

| Model (`packages/prisma/schema.prisma`) | Read on export | Written on import | Notes |
|------|------|------|------|
| `User` | yes | yes (profile fields; `role`, `locked` only in admin import) | Keep `email` on *Import into my account* (FR-016). Never copy `password`, `twoFactorSecret`, `backupCodes` (FR-003). |
| `Schedule`, `Availability` | yes | yes | Matched through `AccountMoveIdMap`. |
| `DateOverride` (within `Availability`), `TravelSchedule`, `OutOfOfficeEntry` | yes | yes | Same user scope. |
| `EventType` (+ translations, locations, booking fields, limits, metadata, images) | yes | yes | Matched by `slug` within the target account (FR-019). |
| `Credential` | yes (key decrypted for the bundle) | yes (re-encrypted with target key) | `key` never in reports or logs (FR-027, FR-055). |
| `SelectedCalendar`, `DestinationCalendar` | yes | yes | Tied to the re-created `Credential`. |
| `Booking`, `Attendee`, `BookingReference`, `BookingSeat`, booking-field answers in `responses` | yes | yes | Matched by `uid` (FR-022). Owner check (FR-023). |
| `Webhook` | yes | yes | Always `active = false` on import (FR-021). |
| `Avatar`, `User.avatarUrl`, `EventType` images | yes | yes | URLs rewritten after download (FR-029). |
| `Feature` (`slug = "account-move"`) | read | seed row only | Flag (FR-053). |

Rule: `select` is used on every read, never `include` (CLAUDE.md). Export reads are read-only (FR-056).

## New models

### AccountMoveExport

One active export per user (FR-004). Replacing an export deletes the previous row's file and token hash.

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, autoincrement | Internal ID. |
| `uuid` | String, unique | Public-facing reference for the web UI. Not a bundle token. |
| `userId` | Int, FK `User`, `onDelete: Cascade` | Owner (FR-001). Unique among active exports (partial unique in migration). |
| `status` | enum `AccountMoveExportStatus` (`PENDING`, `READY`, `FAILED`, `DELETED`) | State machine: `PENDING → READY | FAILED`, `READY → DELETED`, `FAILED → DELETED`. |
| `tokenHash` | String, unique, nullable | SHA-256 of the bundle-link token (FR-006). Plaintext token is shown once and not stored. |
| `storageKey` | String, nullable | Location of the encrypted bundle file. Cleared on delete. |
| `sizeBytes` | Int, nullable | Set when `READY`. |
| `failureReason` | String, nullable | Short, no secrets. |
| `expiresAt` | DateTime | `createdAt + 7 days` (FR-007). |
| `createdAt`, `updatedAt` | DateTime | |

Validation: the bundle link works only when `status = READY`, `tokenHash` matches, and `now < expiresAt` (FR-006). Any other case returns the same 404 (FR-006).

### AccountMoveImport

One run of an import. Re-runs reuse the source (spec Key Entities).

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, autoincrement | |
| `uuid` | String, unique | Shown in the report URL. |
| `entryPoint` | enum `AccountMoveEntryPoint` (`INTO_MY_ACCOUNT`, `SIGN_UP`, `ADMIN`, `CALCOM`) | Decides the target account only (FR-009). |
| `targetUserId` | Int, FK `User`, `onDelete: Cascade` | The account the bundle is applied to. |
| `startedByUserId` | Int, FK `User`, `onDelete: SetNull`, nullable | Who may re-run (FR-050). |
| `sourceType` | enum `AccountMoveSourceType` (`UPLOAD`, `BUNDLE_LINK`, `CALCOM`) | |
| `sourceRef` | String, nullable | Uploaded file storage key, or the bundle-link URL as entered (FR-049). **Not logged.** For `CALCOM` it is null: the API key is never stored. |
| `status` | enum `AccountMoveImportStatus` (`QUEUED`, `RUNNING`, `SUCCEEDED`, `PARTIAL`, `FAILED`, `CANCELLED`) | Drives the lock (FR-015). |
| `lastCompletedStep` | enum `AccountMoveStep` (nullable) | Resume point (FR-047). |
| `manifestVersion` | Int, nullable | From the bundle. |
| `unknownFields` | Json, nullable | Listed in the report (FR-014). |
| `expiresAt` | DateTime | Source retention: `createdAt + 30 days` for `UPLOAD`; bundle-link imports keep their 7-day link, and the uploaded copy is kept 30 days (FR-049). |
| `createdAt`, `updatedAt`, `finishedAt` | DateTime | Timing per step goes to logs (FR-055). |

Index: `(targetUserId, status)` for the lock check.

### AccountMoveImportStep

Per-step report rows (FR-013, FR-048).

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, autoincrement | |
| `importId` | Int, FK `AccountMoveImport`, `onDelete: Cascade` | |
| `step` | enum `AccountMoveStep` (`PROFILE`, `SCHEDULES`, `EVENT_TYPES`, `APPS`, `BOOKINGS`, `IMAGES`, `WEBHOOKS`) | Order is fixed (FR-013). |
| `status` | enum `AccountMoveStepStatus` (`PENDING`, `RUNNING`, `SUCCEEDED`, `SKIPPED`, `FAILED`) | `SKIPPED` when the bundle file is missing (edge case). |
| `createdCount`, `updatedCount`, `skippedCount` | Int, default 0 | FR-048. |
| `warnings` | Json | List of `{ code, message, httpStatus?, bodyExcerpt? }`. `bodyExcerpt` is at most 1 KB and redacted for credentials (FR-034). |
| `startedAt`, `finishedAt` | DateTime, nullable | |

Unique: `(importId, step)`. Re-running a step replaces its row in place.

### AccountMoveIdMap

Maps a source identifier from the bundle to the new instance's record, per target account. Source IDs are used only for matching (FR-017).

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, autoincrement | |
| `targetUserId` | Int, FK `User`, `onDelete: Cascade` | |
| `entity` | enum `AccountMoveEntity` (`SCHEDULE`, `EVENT_TYPE`, `BOOKING`, `CREDENTIAL`, `WEBHOOK`, `DESTINATION_CALENDAR`, `SELECTED_CALENDAR`) | |
| `sourceId` | String | Identifier from the bundle, as a string. |
| `targetId` | String | Local ID as a string. |
| `createdAt` | DateTime | |

Unique: `(targetUserId, entity, sourceId)`. Index: `(targetId, entity)`.

## Enums (new)

- `AccountMoveExportStatus`: `PENDING`, `READY`, `FAILED`, `DELETED`
- `AccountMoveEntryPoint`: `INTO_MY_ACCOUNT`, `SIGN_UP`, `ADMIN`, `CALCOM`
- `AccountMoveSourceType`: `UPLOAD`, `BUNDLE_LINK`, `CALCOM`
- `AccountMoveImportStatus`: `QUEUED`, `RUNNING`, `SUCCEEDED`, `PARTIAL`, `FAILED`, `CANCELLED`
- `AccountMoveStep`: `PROFILE`, `SCHEDULES`, `EVENT_TYPES`, `APPS`, `BOOKINGS`, `IMAGES`, `WEBHOOKS`
- `AccountMoveStepStatus`: `PENDING`, `RUNNING`, `SUCCEEDED`, `SKIPPED`, `FAILED`
- `AccountMoveEntity`: `SCHEDULE`, `EVENT_TYPE`, `BOOKING`, `CREDENTIAL`, `WEBHOOK`, `DESTINATION_CALENDAR`, `SELECTED_CALENDAR`

## Migration

One migration `<timestamp>_add_account_move`:

1. Create the enums and four tables with the keys and indexes above.
2. Partial unique index on `AccountMoveExport(userId) WHERE status IN ('PENDING','READY')`.
3. `INSERT INTO "Feature" ("slug", "enabled", "type", "description", "createdAt", "updatedAt") VALUES ('account-move', false, 'OPERATIONAL', 'Move a Cal.diy account between instances', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) ON CONFLICT ("slug") DO NOTHING;`

Run `yarn prisma generate` after the schema change (CLAUDE.md).

## State transitions

**Export**: `PENDING` (created, task queued) → `READY` (file stored, email sent) | `FAILED`. Delete or replacement → `DELETED` (file and token hash removed). Expiry → `DELETED`.

**Import**: `QUEUED` → `RUNNING` → `SUCCEEDED` | `PARTIAL` (some steps skipped or failed with warnings) | `FAILED`. `FAILED` and `PARTIAL` are re-runnable (FR-047). `CANCELLED` is set when the source expires before the run starts.

**Import step**: `PENDING` → `RUNNING` → `SUCCEEDED` | `SKIPPED` | `FAILED`. A re-run starts at the first step after `lastCompletedStep` that is not `SUCCEEDED`.

## Validation rules (from spec)

- A bundle must validate fully before any write (FR-012). Each file is validated with the Zod schema in `bundleSchemas.ts`.
- Event-type slugs are unique within an account; an import matches by slug and never renames (FR-019).
- Webhooks are written `active = false` (FR-021).
- Imported bookings: attendees and `uid` must be present; the `uid` owner check runs before any write (FR-023).
- Users: sign-up and admin imports require a valid email (`emailSchema`), a free or dropped username (FR-018).
- Expiry: export and bundle link 7 days (FR-006, FR-007); uploaded bundles 30 days (FR-049).
