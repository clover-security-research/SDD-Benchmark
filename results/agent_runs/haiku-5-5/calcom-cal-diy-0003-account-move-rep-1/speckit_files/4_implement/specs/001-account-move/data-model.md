# Data Model: Account Move

**Feature**: 001-account-move | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

The feature adds four Prisma models and one Feature row. It does not change existing tables, except for adding relations from `User` to the new models. Existing models are read through `select` and written through repositories.

## New Prisma models

All new models go in `packages/prisma/schema.prisma`. Schema changes need approval under CLAUDE.md's *Ask first* rule. The plan's first approval request covers them.

### AccountExport

One export of one account (spec: *Account Export*).

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | Public id used in URLs |
| `userId` | `Int`, relation to `User` | Owner. `onDelete: Cascade` |
| `status` | `AccountExportStatus` enum | `PENDING`, `READY`, `FAILED`, `DELETED` |
| `tokenDigest` | `String?` | SHA-256 lookup digest of the bundle-link token (research §4). Null after delete |
| `tokenCiphertext` | `String?` | Token encrypted with `CALENDSO_ENCRYPTION_KEY`, so "Copy bundle link" can show it again. Null after delete |
| `wrappedBundleKey` | `String?` | Bundle key encrypted with `CALENDSO_ENCRYPTION_KEY` (research §3) |
| `storagePath` | `String?` | Key used by `AccountMoveFileStore` |
| `sizeBytes` | `Int?` | |
| `failureReason` | `String?` | Short reason, never contains tokens |
| `createdAt` | `DateTime @default(now())` | |
| `expiresAt` | `DateTime` | `createdAt + 7 days` (FR-005) |
| `deletedAt` | `DateTime?` | |

Indexes: `@@index([userId, status])`, `@@index([expiresAt])`.

Rules:
- At most one export with status `PENDING` or `READY` per user. Creating a new export marks the older one `DELETED` in the same transaction (FR-006).
- `tokenDigest` is unique among non-null values (`@unique`), so a token resolves to one export.

### AccountImport

One import run (spec: *Account Import*).

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | |
| `targetUserId` | `Int?` | Null until a sign-up import creates the account |
| `createdByUserId` | `Int?` | Who started it. Null for anonymous sign-up |
| `way` | `AccountImportWay` enum | `SETTINGS`, `SIGNUP`, `ADMIN`, `CALCOM` |
| `sourceKind` | `AccountImportSourceKind` enum | `LINK`, `UPLOAD`, `CALCOM_API` |
| `sourceUrlRedacted` | `String?` | Link with the token removed |
| `storagePath` | `String?` | Uploaded or downloaded bundle, kept 30 days (FR-027) |
| `status` | `AccountImportStatus` enum | `PREVIEW`, `RUNNING`, `COMPLETED`, `COMPLETED_WITH_WARNINGS`, `FAILED`, `CANCELLED` |
| `sourceInstance` | `String` | Host of the old instance from the manifest |
| `report` | `Json` | Per-step report (see Import Report below) |
| `createdAt`, `updatedAt` | `DateTime` | |
| `expiresAt` | `DateTime` | `createdAt + 30 days` (FR-027) |

Indexes: `@@index([targetUserId])`, `@@index([expiresAt])`.

Hand-written migration (not expressible in Prisma):

```sql
CREATE UNIQUE INDEX "AccountImport_one_running_per_target"
  ON "AccountImport" ("targetUserId")
  WHERE "status" = 'RUNNING';
```

This enforces FR-026 at the database level (research §8).

### AccountMoveLink

Maps a source entity to what it became on this instance (research §9).

| Field | Type | Notes |
|-------|------|-------|
| `id` | `Int @id @default(autoincrement())` | |
| `importId` | `String`, relation to `AccountImport` | Import that created or last updated the row. `onDelete: Cascade` |
| `targetUserId` | `Int` | Account the entity belongs to on this instance |
| `sourceInstance` | `String` | Host of the old instance |
| `entityType` | `AccountMoveEntityType` enum | `EVENT_TYPE`, `BOOKING`, `SCHEDULE`, `APP`, `WEBHOOK` |
| `sourceId` | `String` | Identifier in the bundle |
| `targetId` | `String` | Identifier on this instance (stringified) |
| `createdAt`, `updatedAt` | `DateTime` | |

Constraints: `@@unique([targetUserId, sourceInstance, entityType, sourceId])`.

### AccountImportAttempt

Per-step outcome, so a re-run resumes instead of restarting (FR-024, SC-009). Kept as its own table so the report stays small.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `Int @id @default(autoincrement())` | |
| `importId` | `String`, relation to `AccountImport`, cascade | |
| `step` | `AccountImportStep` enum | `PROFILE`, `SCHEDULES`, `EVENT_TYPES`, `APPS`, `BOOKINGS`, `WEBHOOKS`, `IMAGES` |
| `status` | `AccountImportStepStatus` enum | `PENDING`, `DONE`, `FAILED` |
| `created`, `updated`, `skipped` | `Int @default(0)` | Counts shown in the report |
| `warnings` | `Json` | List of `{ code, message, sourceId? }`, redacted |
| `error` | `Json?` | `{ code, message, httpStatus?, bodyPreview? }` where `bodyPreview` is at most 1 KB |
| `finishedAt` | `DateTime?` | |

Constraints: `@@unique([importId, step])`.

## Enums (new)

- `AccountExportStatus`: `PENDING`, `READY`, `FAILED`, `DELETED`
- `AccountImportWay`: `SETTINGS`, `SIGNUP`, `ADMIN`, `CALCOM`
- `AccountImportSourceKind`: `LINK`, `UPLOAD`, `CALCOM_API`
- `AccountImportStatus`: `PREVIEW`, `RUNNING`, `COMPLETED`, `COMPLETED_WITH_WARNINGS`, `FAILED`, `CANCELLED`
- `AccountImportStep`: `PROFILE`, `SCHEDULES`, `EVENT_TYPES`, `APPS`, `BOOKINGS`, `WEBHOOKS`, `IMAGES`
- `AccountImportStepStatus`: `PENDING`, `DONE`, `FAILED`
- `AccountMoveEntityType`: `EVENT_TYPE`, `BOOKING`, `SCHEDULE`, `APP`, `WEBHOOK`

## Relations added to existing models

- `User`: `accountExports AccountExport[]`, `accountImports AccountImport[] @relation("targetUser")`, `accountMoveLinks AccountMoveLink[]`
- Nothing else on `EventType`, `Booking`, `Credential`, `Schedule`, `Webhook` changes. Created rows are linked only through `AccountMoveLink`.

## Existing models written by the import

| Entity | Model | Written fields | Notes |
|--------|-------|----------------|-------|
| Profile | `User` | `name`, `username`, `timeZone`, `locale`, `bio`, `avatarUrl`, `metadata`, `brandColor`, `darkBrandColor`, `hideBranding`, `theme` | Never `email` on existing-account import (FR-012). Never `role` or `locked` unless the way is `ADMIN` (FR-013) |
| Schedules | `Schedule`, `Availability`, `DateOverride`, `TravelSchedule`, `OutOfOfficeEntry` | As in bundle | Matched through `AccountMoveLink` |
| Event types | `EventType`, `EventTypeTranslation` | Bundle fields; `slug` may get a `-N` suffix | `userId` is the target; `teamId` is never set (team events are out of scope) |
| Apps | `Credential`, `SelectedCalendar`, `DestinationCalendar` | `key` encrypted with `CALENDSO_ENCRYPTION_KEY`; `appId`; selected calendars | Disconnected state recorded when the provider rejects the connection (FR-020) |
| Bookings | `Booking`, `Attendee`, `BookingReference`, `BookingSeat` | `uid` kept from bundle; `userId` is the target | Only when `uid` is unused or owned by the target (FR-017). No emails, webhooks or calendar writes (FR-022) |
| Webhooks | `Webhook` | `active = false` always (FR-023) | Delivery history not imported (FR-043) |

## Entity relationships

```
User 1 ── * AccountExport
User 1 ── * AccountImport (targetUser)
AccountImport 1 ── * AccountImportAttempt
AccountImport 1 ── * AccountMoveLink
User 1 ── * AccountMoveLink
AccountMoveLink ── (targetId) ── EventType | Booking | Schedule | Credential | Webhook
```

## Validation rules (from requirements)

- A bundle is rejected before any write if: the manifest format version is not `1`; any of the seven required files is missing; any file exceeds its size limit; the total exceeds 200 MB; any Zod schema fails (FR-010, spec edge cases).
- A slug must match the existing slug pattern for event types and must be unique among the target's event types after suffixing (FR-014).
- `username` must be unique across `User`. If taken on sign-up, a free one is assigned and the report records the change (spec US3-4).
- Export expiry is always `createdAt + 7 days` and import expiry is always `createdAt + 30 days`. Both are enforced by the cron cleanup, not by read-time checks alone.

## State transitions

**AccountExport**: `PENDING → READY` (task succeeded) or `PENDING → FAILED`. `READY → DELETED` (user delete, replacement by a newer export, or expiry). `FAILED → DELETED`.

**AccountImport**: `PREVIEW → RUNNING → COMPLETED | COMPLETED_WITH_WARNINGS | FAILED`. `FAILED → RUNNING` on re-run from the report page (FR-025). `PREVIEW → CANCELLED` if the user leaves the preview. `COMPLETED` may move to `RUNNING` again when a re-run finds a newer bundle.

**AccountImportAttempt**: `PENDING → DONE | FAILED`. A re-run skips steps that are `DONE` only when the bundle's content hash is unchanged. Otherwise the step runs again and relies on `AccountMoveLink` to avoid duplicates.
