# Data Model: Account Move

**Feature**: 001-account-move | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This feature has two kinds of data:

1. **Persistent records** stored on an instance. These are new Prisma models in `packages/prisma/schema.prisma`.
2. **The move bundle**, a portable file described by the versioned schema in [contracts/bundle-format-v1.md](./contracts/bundle-format-v1.md).

Existing models (`User`, `Schedule`, `Availability`, `TravelSchedule`, `OutOfOfficeEntry`, `EventType`, `EventTypeTranslation`, `Credential`, `SelectedCalendar`, `DestinationCalendar`, `Booking`, `Attendee`, `BookingReference`, `Webhook`, `Avatar`, `ResetPasswordRequest`, `Feature`) are **read and written but not changed**. The only addition to them is the reverse relation fields on `User`.

---

## 1. New enums

```prisma
enum AccountMoveExportStatus {
  PENDING   // job queued or running
  READY     // bundle stored; link valid until expiresAt
  FAILED
  DELETED   // deleted by user, replaced by a newer export, or expired by cleanup
}

enum AccountMoveImportStatus {
  VALIDATING             // bundle being downloaded / unpacked / validated / previewed
  AWAITING_CONFIRMATION  // preview ready, waiting for user (or admin) to confirm
  REJECTED               // bundle invalid (size, version, structure); see report
  QUEUED                 // confirmed, waiting for a runner
  RUNNING
  COMPLETED              // all steps done (may contain warnings/conflicts/skips)
  FAILED                 // a step failed; re-runnable
  EXPIRED                // 30-day retention passed; stored bundle and sealed secrets deleted
}

enum AccountMoveWayIn {
  SETTINGS  // Import into my account
  SIGNUP    // Sign up by import
  ADMIN     // Admin import
  CALCOM    // Import from Cal.com
}

enum AccountMoveSourceKind {
  UPLOAD
  LINK
  CALCOM
}

enum AccountMoveBlobPurpose {
  EXPORT_BUNDLE   // bundle produced by an export
  IMPORT_BUNDLE   // stored copy used by an import (upload, downloaded link, converted Cal.com)
}

enum AccountMoveMappedEntity {
  SCHEDULE
  CREDENTIAL
  TRAVEL_SCHEDULE
}
```

## 2. New models

### AccountMoveExport

One row per user. Creating a new export replaces the row's UID, token and blob (FR-011).

| Field | Type | Rules |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `uid` | `String @unique` | Fresh UUID on every new export. It appears in the bundle link, so changing it invalidates old links. |
| `userId` | `Int @unique` → `User` (`onDelete: Cascade`) | Owner. At most one active export per user. |
| `status` | `AccountMoveExportStatus` | See state machine below. |
| `tokenHash` | `String` | `sha256(token)` hex. Compared with `timingSafeEqual`. |
| `tokenEncrypted` | `String` | `symmetricEncrypt(token, CALENDSO_ENCRYPTION_KEY)`. Lets only the owner's settings page rebuild **Copy bundle link**. Never logged. |
| `moveCodeSalt` | `String` | base64. scrypt salt. Also written into `apps.json`. |
| `wrappedBundleKey` | `String` | base64 AES-GCM(K) under the KEK derived from the move code. Also written into `apps.json`. |
| `sealedBundleKey` | `String?` | K sealed with the instance key, for the export job only. **Set to null as soon as the job finishes or fails.** |
| `blobId` | `String? @unique` → `AccountMoveBlob` (`onDelete: SetNull`) | |
| `sizeBytes` | `Int?` | |
| `sectionCounts` | `Json?` | `{ eventTypes, schedules, bookings, apps, webhooks, outOfOffice, travelSchedules }` |
| `errorMessage` | `String?` | User-safe message only. |
| `createdAt` | `DateTime @default(now())` | |
| `readyAt` | `DateTime?` | |
| `expiresAt` | `DateTime` | `createdAt + 7 days` (FR-010, FR-012) |

Index: `@@index([expiresAt])`.

**State transitions**

```text
(create) → PENDING ──job ok──→ READY ──(user deletes | new export | expiresAt passed)──→ DELETED
              └──job error──→ FAILED ──(new export)──→ replaced
```

A bundle link works only when `status = READY`, `now < expiresAt`, the flag is on and the token hash matches. Otherwise it returns a uniform 404.

### AccountMoveImport

One row per import attempt and target. Admin import creates one row per bundle.

| Field | Type | Rules |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `uid` | `String @unique @default(uuid())` | Used in URLs and the report page. |
| `wayIn` | `AccountMoveWayIn` | |
| `status` | `AccountMoveImportStatus` | |
| `targetUserId` | `Int?` → `User` (`onDelete: Cascade`, relation `"AccountMoveImportTarget"`) | Null until the account exists (sign-up and admin before confirmation). |
| `startedByUserId` | `Int?` → `User` (`onDelete: SetNull`, relation `"AccountMoveImportStartedBy"`) | Null for sign-up (FR spec: "none for sign-up"). |
| `batchId` | `String?` | Groups the bundles of one admin import. |
| `sourceKind` | `AccountMoveSourceKind` | |
| `sourceUrlEncrypted` | `String?` | Link as entered, sealed with the instance key. Used for re-download when the stored copy has expired. |
| `sourceUrlRedacted` | `String?` | `redactUrl(sourceUrl)`. Token and userinfo are removed. This is the **only** form ever displayed (FR-029, US4-AS6). |
| `calcomApiBaseUrl` | `String?` | Cal.com way in only. The API key is **never** stored (FR-032). |
| `blobId` | `String? @unique` → `AccountMoveBlob` (`onDelete: SetNull`) | Stored bundle copy, kept 30 days. |
| `sourceKey` | `String?` | `sha256(manifest.sourceInstanceUrl + ":" + manifest.oldUserId)`. Key into `AccountMoveItemMapping`. |
| `manifest` | `Json?` | The validated manifest (no secrets). |
| `preview` | `Json?` | `ImportPreview` (see §4). |
| `report` | `Json?` | `ImportReport` (see §4). Updated after every step. |
| `options` | `Json?` | Per way in: `{ grantAdmin?: boolean }` for admin; `{ username?: string }` for sign-up. Validated by Zod. |
| `moveCodeState` | `String @default("NOT_PROVIDED")` | `NOT_PROVIDED \| VALID \| INVALID`. |
| `sealedAppSecrets` | `String?` | App keys decrypted with the move code at confirmation, then re-sealed with the instance key. Deleted at expiry. Never returned by any API. |
| `signupClaimTokenHash` | `String?` | Sign-up only. Binds an anonymous intake to the browser that created it. |
| `runLockUserId` | `Int? @unique` | Set to `targetUserId` while RUNNING (one import per account, FR-028). |
| `heartbeatAt` | `DateTime?` | Updated by the runner at least every minute. If it is older than 10 minutes the lock is stale. |
| `attempts` | `Int @default(0)` | |
| `createdAt` / `updatedAt` | `DateTime` | |
| `confirmedAt` / `startedAt` / `finishedAt` | `DateTime?` | |
| `expiresAt` | `DateTime` | `createdAt + 30 days` (FR-029) |

Indexes: `@@index([targetUserId])`, `@@index([status])`, `@@index([batchId])`, `@@index([expiresAt])`.

**State transitions**

```text
(create from upload/link/Cal.com) → VALIDATING
VALIDATING ──valid──→ AWAITING_CONFIRMATION
VALIDATING ──invalid / too large / download failed──→ REJECTED   (report holds reason, HTTP status, ≤1 KB excerpt)
AWAITING_CONFIRMATION ──confirm (+ account created for SIGNUP/ADMIN)──→ QUEUED
QUEUED ──runner acquires runLockUserId──→ RUNNING
RUNNING ──all steps done──→ COMPLETED
RUNNING ──step throws / stale heartbeat──→ FAILED
COMPLETED | FAILED ──Re-run──→ QUEUED       (requires blob present; if blob expired and sourceKind=LINK → VALIDATING with re-download; else user must provide a new link)
any non-RUNNING ──expiresAt passed──→ EXPIRED (blob + sealedAppSecrets deleted)
```

**Validation rules**

- An import with `wayIn ∈ {SETTINGS, CALCOM}` always has `targetUserId = startedByUserId = session user` (FR-033).
- Confirmation is refused when `status ≠ AWAITING_CONFIRMATION`. For `SETTINGS`/`CALCOM` it is refused when `targetUserId ≠ session user`. For `SIGNUP` it is refused when the claim token hash does not match.
- Re-run is allowed for the target user or any instance admin (FR-034).

### AccountMoveBlob and AccountMoveBlobChunk

Stores bundle bytes privately in chunks (research R2).

| Field | Type | Rules |
|---|---|---|
| `id` | `String @id @default(uuid())` | Also the `uploadId` of an upload session. |
| `purpose` | `AccountMoveBlobPurpose` | |
| `ownerUserId` | `Int?` → `User` (`onDelete: Cascade`) | Null for anonymous sign-up uploads. |
| `uploadTokenHash` | `String?` | Upload sessions only. `sha256(uploadToken)`. Authorises part uploads. |
| `declaredSizeBytes` | `Int?` | Taken from the upload session request. Must be ≤ max. |
| `sizeBytes` | `Int @default(0)` | Running total. Never exceeds max. |
| `partCount` | `Int @default(0)` | |
| `sha256` | `String?` | Computed at completion. Shown in the manifest and preview for support. |
| `completedAt` | `DateTime?` | Null means the upload is still in progress. |
| `createdAt` | `DateTime @default(now())` | |
| `expiresAt` | `DateTime` | 1 h for unfinished uploads, 7 days for export bundles, 30 days for import copies. |

`AccountMoveBlobChunk`: `blobId String` → `AccountMoveBlob` (`onDelete: Cascade`), `index Int`, `data Bytes`, `size Int`, with `@@id([blobId, index])`. Each chunk is at most 4 MiB (4,194,304 bytes).

### AccountMoveItemMapping

Gives stable identity for entities that have no natural key on the target (research R10).

| Field | Type | Rules |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `targetUserId` | `Int` → `User` (`onDelete: Cascade`) | |
| `sourceKey` | `String` | See `AccountMoveImport.sourceKey`. |
| `entity` | `AccountMoveMappedEntity` | |
| `oldId` | `String` | ID on the old instance, as a string. |
| `newId` | `Int` | ID on this instance. |
| `createdAt` / `updatedAt` | `DateTime` | |

Unique: `@@unique([targetUserId, sourceKey, entity, oldId])`.

Resolution rule: when a mapping exists **and** the row `newId` still exists **and** belongs to `targetUserId`, update that row. Otherwise create a new row and upsert the mapping. A mapping can never point at another user's row, because ownership is checked on every lookup.

### Reverse relations on `User` (additive only)

`accountMoveExport AccountMoveExport?`, `accountMoveImportsTargeted AccountMoveImport[] @relation("AccountMoveImportTarget")`, `accountMoveImportsStarted AccountMoveImport[] @relation("AccountMoveImportStartedBy")`, `accountMoveBlobs AccountMoveBlob[]`, `accountMoveItemMappings AccountMoveItemMapping[]`.

### Migrations

1. `YYYYMMDDHHMMSS_add_account_move_tables` adds the enums and models above.
2. `YYYYMMDDHHMMSS_seed_account_move_feature` contains `INSERT INTO "Feature" (slug, enabled, type, description, …) VALUES ('account-move', false, 'OPERATIONAL', 'Account Move: export/import accounts between instances', …) ON CONFLICT ("slug") DO NOTHING;`
3. At GA, a separate follow-up migration sets `enabled = true` (FR-001). It is not part of this plan's beta delivery.

## 3. Mapping bundle sections to existing models

The full field lists are in [contracts/bundle-format-v1.md](./contracts/bundle-format-v1.md).

| Bundle section | Export source (owner predicate) | Import target (match key) |
|---|---|---|
| profile | `User` where `id = exporter`, allowlisted fields only (R11) | `User` where `id = target`, allowlisted fields only |
| schedules | `Schedule` + `Availability` where `userId = exporter`; `TravelSchedule` where `userId = exporter`; `OutOfOfficeEntry` where `userId = exporter` | `Schedule`/`TravelSchedule` via `AccountMoveItemMapping`; `OutOfOfficeEntry` by `uuid` (owner rule) |
| event types | `EventType` where `userId = exporter AND teamId IS NULL AND parentId IS NULL` (+ `EventTypeTranslation`, event-type `SelectedCalendar`, `DestinationCalendar`) | `EventType` by `(userId = target, slug)` |
| apps | `Credential` where `userId = exporter AND teamId IS NULL AND delegationCredentialId IS NULL`; user `SelectedCalendar`, user `DestinationCalendar` | `Credential` via mapping; `SelectedCalendar` / `DestinationCalendar` by their unique keys |
| bookings | `Booking` where `userId = exporter AND startTime ≥ now − 24 months` (+ `Attendee`, `BookingReference`) | `Booking` by `uid` (owner rule, FR-020) |
| webhooks | `Webhook` where `userId = exporter AND teamId IS NULL AND eventTypeId IS NULL AND platformOAuthClientId IS NULL`, plus webhooks on exported event types | `Webhook` by `(userId = target, subscriberUrl)`, `active = false` on create |

## 4. Value objects (Zod-typed JSON, in `packages/features/account-move/types/`)

### ImportPreview

```ts
type PreviewCounts = { create: number; update: number; skip: number };
type ImportPreview = {
  bundle: { formatVersion: 1; sourceInstanceUrl: string; exportedAt: string; sizeBytes: number; sha256: string };
  profile: { name?: string; email: string; username?: string; usernameAvailable: boolean; wasInstanceAdmin?: boolean; wasLocked?: boolean };
  counts: { eventTypes: PreviewCounts; schedules: PreviewCounts; bookings: PreviewCounts; apps: PreviewCounts; webhooks: PreviewCounts; outOfOffice: PreviewCounts; travelSchedules: PreviewCounts };
  eventTypesToUpdate: string[];                                     // slugs labelled "will be updated" (US2-AS5)
  conflicts: Array<{ kind: "booking" | "outOfOffice"; ref: string; reason: string }>; // ref = uid
  notImportable: Array<{ section: string; ref: string; reason: string }>;            // invalid items, apps not available
  appsNeedingMoveCode: number;
  emailAlreadyExists?: boolean;                                     // SIGNUP / ADMIN
};
```

### ImportReport

```ts
type StepName = "profile" | "schedules" | "eventTypes" | "apps" | "bookings" | "images" | "webhooks";
type StepReport = {
  step: StepName;
  status: "pending" | "running" | "done" | "failed";
  startedAt?: string; finishedAt?: string; durationMs?: number;
  created: number; updated: number; skipped: number;
  warnings: Array<{ code: string; message: string; ref?: string }>;
  conflicts: Array<{ kind: string; ref: string; reason: string }>;
  error?: { code: string; message: string };
};
type ImportReport = {
  steps: StepReport[];                                   // always in FR-017 order
  appsToReconnect: Array<{ appSlug: string; reason: "move_code_missing" | "move_code_invalid" | "not_available" | "calcom_source" }>;
  download?: { status?: number; excerpt?: string; url: string /* redacted */ }; // FR-027, excerpt ≤ 1024 bytes
  rejectedReason?: { code: string; message: string };    // for REJECTED
};
```

Report and preview never contain credential keys, tokens, move codes, API keys or unredacted URLs. A unit test enforces this by serialising them with sentinel secrets present.

## 5. Validation rules from the requirements

| Rule | Source | Enforced in |
|---|---|---|
| Packed size ≤ `ACCOUNT_MOVE_MAX_BUNDLE_MB`; unpacked total ≤ same; ≤ 1,000 entries | FR-002, FR-016, edge case | `BundleReader`, upload part handler, `SafeFetcher` byte cap |
| `manifest.formatVersion === 1`, else REJECTED | FR-016 | `BundleReader` |
| Each item validated by Zod individually; invalid items skipped and listed, not the whole bundle | edge case "malformed" | section parsers use `safeParse` per item |
| Any subset of sections or items is valid | Key Entities | all section schemas optional; arrays may be empty |
| Profile privilege, identity and verification fields ignored | FR-006, FR-018, SC-006 | profile import schema `.strip()` + allowlist test |
| Event type ownership forced to target; team, host and owner refs dropped | FR-019 | `EventTypesStep` |
| Booking with existing `uid` owned by another user: untouched, conflict | FR-020, SC-006 | `BookingsStep` |
| Booking `eventTypeId` resolved only from this import's slug map | FR-021 | `BookingsStep` |
| Reference `credentialId` only to target's credentials | FR-023 | `BookingsStep` |
| Webhook `active = false` on create; URL must pass `validateUrlForSSRFSync` | FR-025 | `WebhooksStep` |
| Images: `image/*`, magic bytes, ≤ 5 MB | FR-024 | `ImagesStep` via `SafeFetcher` |
| Admin: email must not exist; `role = ADMIN` only if `options.grantAdmin`; `locked` from bundle | FR-030 | `AdminTargetResolver` |
| Sign-up: email must not exist; `emailVerified = null`; normal verification | FR-031 | `SignupTargetResolver` + signup import route |
