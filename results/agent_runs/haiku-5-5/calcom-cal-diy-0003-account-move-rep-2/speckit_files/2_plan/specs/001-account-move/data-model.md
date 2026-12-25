# Data Model: Account Move

**Feature**: `001-account-move` | **Research**: [research.md](./research.md)

Schema changes need approval (CLAUDE.md, "Ask first"). This document is the proposal. No change is made to `packages/prisma/schema.prisma` in this step.

## Existing entities reused (no schema change)

| Entity | Use | Notes |
|---|---|---|
| `User` | Target and source account | Email, username, timeZone, locale and booking-page fields are copied per FR-028, FR-031. `password`, `twoFactorSecret` and backup codes are never exported (FR-003). |
| `EventType`, `Host`, `Schedule`, `Availability`, `DateOverride`-style rows, `TravelSchedule`, `OutOfOfficeEntry` | Carried in the bundle | Keep source IDs in the bundle (FR-011). Target IDs are looked up through `AccountMoveIdMap`. |
| `Booking`, `Attendee`, `BookingReference`, `BookingSeat` | Carried in the bundle | `Booking.uid` is kept (D9). `Booking.uid` is globally unique, so ownership is checked before write. |
| `Credential`, `SelectedCalendar`, `DestinationCalendar` | Connected apps | `key` is set through `encryptedKey` (D7). Never selected into a response. |
| `Webhook` | Subscriptions | Created with `active: false` (FR-023). |
| `Avatar` | Images | Profile photo and event-type images (D13). |
| `Feature` | Flag `account-move` | Seeded by migration (D21). |

## New entities

### AccountExport

One export of one user's account.

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid()) @db.Uuid` | Used as `{exportId}` in the bundle link. |
| `userId` | `Int`, FK `User` (cascade delete) | Owner. |
| `status` | `AccountExportStatus` enum: `PENDING`, `READY`, `FAILED`, `DELETED` | State machine below. |
| `tokenEncrypted` | `String` | Token encrypted with `CALENDSO_ENCRYPTION_KEY` (D3). Never selected into responses except by the link check and the build step. |
| `storagePath` | `String?` | Relative to `ACCOUNT_MOVE_STORAGE_DIR` (D14). |
| `sizeBytes` | `Int?` | |
| `sha256` | `String?` | Lets the importer confirm the file is intact. |
| `errorCode` | `String?` | Short code only. No stack traces, no secrets (D22). |
| `createdAt` | `DateTime @default(now())` | |
| `readyAt` | `DateTime?` | |
| `expiresAt` | `DateTime` | `createdAt + 7 days` (FR-008). |

**Constraints**
- Partial unique index, in migration SQL only: `CREATE UNIQUE INDEX ... ON "AccountExport" ("userId") WHERE status IN ('PENDING','READY');` (D5).
- Index on `expiresAt` for the cleanup job.

**State transitions**

```
(create) -> PENDING --build ok--> READY --expiresAt / user delete / replaced--> DELETED
                    \--build fail--> FAILED --replaced / user delete--> DELETED
```

- Replacing an export sets the old row to `DELETED` in the same transaction (FR-007).
- Deleting removes the file first, then sets `DELETED`. Only `READY` and `FAILED` rows are deleted this way.

### AccountImport

One run of the import engine.

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid()) @db.Uuid` | |
| `targetUserId` | `Int`, FK `User` (cascade delete) | Account the bundle is applied to. For sign-up, the newly created user. |
| `startedByUserId` | `Int?`, FK `User` (set null) | Who started it. Null for system-created runs. |
| `way` | `AccountImportWay` enum: `SETTINGS`, `SIGNUP`, `ADMIN`, `CALCOM` | FR-014. |
| `sourceKind` | `AccountImportSourceKind` enum: `BUNDLE_LINK`, `UPLOAD`, `CALCOM` | |
| `sourceLink` | `String?` | The pasted link as entered (FR-049). Null for uploads. |
| `sourceInstance` | `String?` | From the manifest. Used in `sourceAccountKey`. |
| `sourceUserId` | `Int?` | From the manifest. |
| `uploadStoragePath` | `String?` | For uploads, kept 30 days (FR-049). |
| `status` | `AccountImportStatus` enum: `PENDING`, `RUNNING`, `COMPLETED`, `FAILED` | |
| `report` | `Json` | Per-step counts, warnings, failed-download records (HTTP status and first 1 KB of body, FR-024). Written through a redaction filter (D22). |
| `expiresAt` | `DateTime?` | 30 days for uploads and pasted links. |
| `createdAt`, `updatedAt` | `DateTime` | |

**Constraints**
- Lock for FR-026: `UPDATE "AccountImport" SET status='RUNNING' WHERE id=? AND NOT EXISTS (running import for targetUserId)`, executed in a transaction, or a row lock on the target `User`.
- Index on `(targetUserId, status)`.

### AccountMoveIdMap

Maps a source record to the target record it became. Makes imports idempotent (FR-017, FR-025).

| Field | Type | Notes |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `sourceAccountKey` | `String` | `{sourceHost}#{sourceUserId}` (D8). |
| `entityType` | `AccountMoveEntityType` enum: `EVENT_TYPE`, `SCHEDULE`, `BOOKING`, `CREDENTIAL`, `WEBHOOK`, `DESTINATION_CALENDAR` | |
| `sourceId` | `String` | |
| `targetId` | `String` | |
| `targetUserId` | `Int`, FK `User` (cascade) | |
| `createdAt` | `DateTime @default(now())` | |

**Constraints**
- `@@unique([sourceAccountKey, entityType, sourceId])`
- `@@index([targetUserId])`

## Bundle payload (not a table)

Defined in [contracts/bundle-format.md](./contracts/bundle-format.md). Stored as the file in `ACCOUNT_MOVE_STORAGE_DIR`. Not persisted row by row.

## Validation rules (from the spec)

| Rule | Source | Where enforced |
|---|---|---|
| Export holds only the exporter's own data | FR-001, FR-002, SC-006 | `AccountExportBuilder` queries scoped by `userId`, plus the automated test on every test account |
| No password, 2FA secret or backup codes | FR-003 | Field allowlist in the profile mapper; test asserts these keys are absent |
| Profile settings copied as stored | FR-004 | Profile section copies the stored settings object, so new settings move without code changes |
| Unknown format version refused | FR-013 | `BundleReader` checks `formatVersion` in the manifest |
| Event-type slug clash renamed `-2` | FR-017, spec edge case | `EventTypeSlugResolver` |
| Booking owned by another account is skipped | FR-018, spec edge case | `BookingWriter` ownership check |
| Webhooks created disabled | FR-023 | `WebhookWriter` writes `active: false` |
| Credentials never in preview, report or logs | FR-020, SC-010 | Redaction filter at the report and logger boundary |
| Email is kept on "import into my account" | FR-028 | Profile step omits `email` on `SETTINGS` way |
| Admin and locked status change only on `ADMIN` | FR-029, FR-033, FR-037 | Profile step, gated on `way` |
| Sign-up with an existing email changes nothing | FR-034 | Check before insert, returns a sign-in prompt |
| Username taken on sign-up asks for another | FR-035 | Check before insert, returns a username-taken response |

## State: import lifecycle

```
PENDING --lock acquired--> RUNNING --all steps ok--> COMPLETED
                                  \--step fatal----> FAILED --re-run from report--> RUNNING
```

- Non-fatal step problems (an image, a single booking with a missing event type) add warnings and keep the run `RUNNING`, then `COMPLETED`.
- A re-run reads the existing report and the id map, so completed steps are skipped for records already mapped (FR-025, US2 AC6).
