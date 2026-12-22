# Phase 1 Data Model: Account Move

**Feature**: `001-account-move` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

This document covers two kinds of data:

1. **Persistent entities** (new Prisma models in `packages/prisma/schema.prisma`, plus one migration).
2. **Bundle entities**: the portable, user-editable content of a `.calmove` file. These are defined as Zod schemas in `packages/features/account-move/bundle/schemas/`. The full wire format is in [contracts/bundle-format-v1.md](./contracts/bundle-format-v1.md).

No existing column is changed or dropped. The only existing-model changes are back-relations on `User` (Prisma requires them).

---

## 1. Persistent entities (Prisma)

### 1.1 Enums

```prisma
enum AccountExportStatus {
  PENDING   @map("pending")    // queued or building
  READY     @map("ready")
  FAILED    @map("failed")
}

enum AccountImportWayIn {
  SETTINGS  @map("settings")   // Import into my account
  SIGNUP    @map("signup")     // Sign up by import
  ADMIN     @map("admin")      // Admin import
  CALCOM    @map("calcom")     // Import from Cal.com
}

enum AccountImportStatus {
  STAGED     @map("staged")     // source stored + validated, preview available, not confirmed
  QUEUED     @map("queued")     // confirmed, task created
  RUNNING    @map("running")
  SUCCEEDED  @map("succeeded")  // all steps succeeded (warnings allowed)
  FAILED     @map("failed")     // at least one step failed; re-runnable while source retained
  EXPIRED    @map("expired")    // staging abandoned or source retention elapsed
}

enum AccountImportSourceType {
  UPLOAD      @map("upload")
  BUNDLE_LINK @map("bundle_link")
  CALCOM      @map("calcom")      // converted bundle; stored like an upload
}

enum AccountMoveBlobPurpose {
  EXPORT  @map("export")
  IMPORT_SOURCE  @map("import_source")
}
```

"Deleted" in the spec's export states is a **hard delete** of the `AccountExport` row. The blob and download log cascade with it. The page then shows "no export", and the link returns the generic not-available response (FR-014).

### 1.2 `AccountExport` (spec: *Account export*)

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | Internal id; also the public `exportUid` used in the bundle link path |
| `userId` | `Int @unique` | Owner. **Unique** enforces "at most one active export" (FR-004). FK → `User`, `onDelete: Cascade` |
| `status` | `AccountExportStatus` | |
| `tokenHash` | `String` | `SHA-256(token)` as hex. The token itself is never stored (FR-015) |
| `blobId` | `String? @unique` | FK → `AccountMoveBlob`, `onDelete: SetNull` |
| `sizeBytes` | `Int?` | Set when READY |
| `sectionCounts` | `Json?` | Mirrors `manifest.counts` for display |
| `failureReason` | `String?` | Generic and user-safe; no secrets |
| `createdAt` | `DateTime @default(now())` | |
| `readyAt` | `DateTime?` | |
| `expiresAt` | `DateTime` | `createdAt + 7 days` (FR-014, FR-017) |
| `downloads` | `AccountExportDownload[]` | |

Indexes: `@@index([expiresAt])` for cleanup.

**State transitions**

```text
(none) --create--> PENDING --build ok--> READY --(7d | delete | new export)--> (row deleted)
                     |                      
                     +--build error--> FAILED --(7d | delete | new export)--> (row deleted)
PENDING --(new export)--> (row deleted; build task cancelled via Tasker.cancelWithReference)
```

**Validation rules**
- Only the owner can create, read or delete it (FR-003). Every repository method takes `userId` in its `where`.
- A link lookup succeeds only if `status = READY`, `expiresAt > now`, the hashes are equal (constant-time compare) and the `account-move` flag is on.

### 1.3 `AccountExportDownload` (FR-052)

| Field | Type | Notes |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `exportId` | `String` | FK → `AccountExport`, `onDelete: Cascade` |
| `createdAt` | `DateTime @default(now())` | |
| `ipAddress` | `String?` | Requesting address, as resolved by the existing `getIP` helper |

Index: `@@index([exportId, createdAt])`.

### 1.4 `AccountMoveBlob` + `AccountMoveBlobChunk` (research R4)

| `AccountMoveBlob` field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | |
| `purpose` | `AccountMoveBlobPurpose` | |
| `ownerUserId` | `Int?` | Owner for access checks. Null for staged sign-up uploads until an account exists |
| `sizeBytes` | `Int` | Ciphertext-independent plaintext size |
| `sha256` | `String` | Of the plaintext archive; shown in the report for support |
| `wrappedDataKey` | `String` | Per-blob AES-256 data key, wrapped (AES-256-GCM) under an HKDF of `CALENDSO_ENCRYPTION_KEY` |
| `complete` | `Boolean @default(false)` | Set to true after the last chunk is written. Incomplete blobs are never read |
| `createdAt` | `DateTime @default(now())` | |
| `expiresAt` | `DateTime` | 7 days for exports, 30 days for import sources (FR-017, FR-034), 1 hour for staged sign-up |

| `AccountMoveBlobChunk` field | Type | Notes |
|---|---|---|
| `blobId` | `String` | FK, `onDelete: Cascade` |
| `index` | `Int` | 0-based |
| `nonce` | `Bytes` | 12 bytes |
| `data` | `Bytes` | ≤ 4 MB ciphertext + 16-byte GCM tag; AAD = `blobId:index` |

`@@id([blobId, index])`, `@@index([expiresAt])` on blob.

### 1.5 `AccountImport` (spec: *Account import*)

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | Used in the report URL |
| `wayIn` | `AccountImportWayIn` | |
| `status` | `AccountImportStatus` | |
| `targetUserId` | `Int?` | Null only while a sign-up or admin import is staged. FK → `User`, `onDelete: Cascade` |
| `startedByUserId` | `Int?` | Null for sign-up (spec). FK → `User`, `onDelete: SetNull` |
| `adminBatchId` | `String?` | Groups the bundles of one Admin import submission |
| `sourceType` | `AccountImportSourceType` | |
| `sourceBlobId` | `String? @unique` | Retained upload or the bundle pulled from a link (30 days) |
| `sourceLinkRedacted` | `String?` | `https://old.example.com/api/account-move/bundle/<uid>/••••`. This is the only form ever displayed (FR-034) |
| `sourceLinkEncrypted` | `String?` | The full link, `symmetricEncrypt`ed with `CALENDSO_ENCRYPTION_KEY`. Set to **null** once `sourceLinkTokenExpiresAt` has passed |
| `sourceLinkTokenExpiresAt` | `DateTime?` | `createdAt + 7 days` (link validity upper bound) |
| `stagingTokenHash` | `String?` | Sign-up staging token, `SHA-256`. Cleared once the import is confirmed |
| `appSecretsEnvelope` | `String?` | Decrypted app connection details, re-encrypted with the `CREDENTIALS` keyring (`encryptSecret`, AAD `{importId}`). Written at confirm time when the passphrase verifies (see §3). **Nulled as soon as the apps step succeeds** and at source expiry |
| `adminOptions` | `Json?` | `{ grantInstanceAdmin: boolean }`. Admin import only, taken from the admin's confirmed choice (FR-042) |
| `preview` | `Json?` | `ImportPreview` (§2.3) |
| `report` | `Json` | `ImportReport` (§2.2); `{}` initially |
| `runLockUserId` | `Int? @unique` | Set to `targetUserId` while RUNNING (FR-033, research R17) |
| `runLockAt` | `DateTime?` | For stale-lock reclaim (> 2 h) |
| `runCount` | `Int @default(0)` | > 1 means a re-run; used for the "share re-run" metric |
| `createdAt` | `DateTime @default(now())` | |
| `startedAt` / `finishedAt` | `DateTime?` | |
| `retainUntil` | `DateTime` | `createdAt + 30 days`. After this the import is not re-runnable and the source is deleted |

Indexes: `@@index([targetUserId, createdAt])`, `@@index([adminBatchId])`, `@@index([status])`, `@@index([retainUntil])`.

**State transitions**

```text
STAGED --confirm--> QUEUED --task start (acquire runLock)--> RUNNING --all steps ok--> SUCCEEDED
  |                                                         |
  +--(1h for SIGNUP / 24h otherwise, not confirmed)--> EXPIRED   +--step fails--> FAILED --re-run--> QUEUED
SUCCEEDED/FAILED --retainUntil passed--> (source deleted; status EXPIRED if FAILED; report kept)
```

**Validation rules**
- Re-run is allowed only when `status ∈ {FAILED, SUCCEEDED}`, `now < retainUntil`, the source still exists, and the caller is `startedByUserId` (only for their own `targetUserId`), the target account holder, or an instance admin (FR-032). FR-032 says "the user who started it (for their own account)". The target account holder of a sign-up import is the person who started it, so that case is allowed.
- Report visibility follows the same rule: starter, target holder or admin (FR-049).
- At most one row per `targetUserId` can be RUNNING (DB unique on `runLockUserId`).

### 1.6 `AccountMoveIdMap` (research R18, R19)

| Field | Type | Notes |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `targetUserId` | `Int` | FK → `User`, `onDelete: Cascade` |
| `kind` | `String` | `"schedule" \| "eventType" \| "credential" \| "booking" \| "webhook"` |
| `sourceId` | `String` | Identifier on the old instance (stringified), or booking uid |
| `targetId` | `String?` | Identifier on this instance; null for skipped or conflicting items |
| `lastImportId` | `String` | FK → `AccountImport`, `onDelete: Cascade` |
| `createdAt` / `updatedAt` | `DateTime` | |

`@@unique([targetUserId, kind, sourceId])`, `@@index([kind, sourceId])`.

### 1.7 Changes to existing models

- `User`: back-relations only (`accountExport AccountExport?`, `accountImportsTarget`, `accountImportsStarted`, `accountMoveIdMaps`).
- `Feature`: no schema change; a seed row `account-move` is added by migration (research R12).
- **No change** to `Booking`, `EventType`, `Credential`, `Webhook` and so on. Imported rows are ordinary rows.

---

## 2. Application DTOs (stored as JSON, validated with Zod)

### 2.1 `ImportStep`

`"profile" | "schedules" | "eventTypes" | "apps" | "bookings" | "images" | "webhooks"`, executed in exactly this order (FR-022).

### 2.2 `ImportReport` (spec: *Import report*)

```ts
type ImportReport = {
  bundle: { formatVersion: 1; sourceInstance: string; exportedAt: string; sha256: string; sections: Record<Section, "present" | "not_in_bundle" | "invalid"> };
  steps: Record<ImportStep, {
    status: "pending" | "succeeded" | "failed" | "skipped";
    startedAt?: string; finishedAt?: string; durationMs?: number;
    created: number; updated: number; skipped: number;
    warnings: ReportWarning[];       // capped at 500 per step, then a "+N more" counter
    conflicts: ReportConflict[];     // e.g. booking uid owned by another user (no other-user details)
    error?: string;                  // generic, user-safe
  }>;
  apps?: Array<{ appId: string; type: string; outcome: "connected" | "reconnect_required" | "not_available_here" }>;
  ignoredFields?: string[];          // privileged/unknown fields present in bundle and ignored (spec edge case)
  usernameAssigned?: string;         // when a free variant was used
  failedDownloads?: FailedDownload[];
};

type ReportWarning = { code: string; itemRef?: string; message: string };   // itemRef = slug / booking uid / app id, never secrets
type ReportConflict = { kind: "booking"; uid: string; reason: "owned_by_another_user" };
type FailedDownload = {
  purpose: "bundle_link" | "image";
  status?: number; contentType?: string; finalUrl: string /* token redacted */; 
  excerpt?: string;          // ≤1 KB plain text, only when final address public OR stored as adminOnlyExcerpt
  adminOnlyExcerpt?: string; // stripped from the DTO for non-admin viewers (FR-031)
  error?: "timeout" | "too_large" | "too_many_redirects" | "blocked_address" | "not_an_image" | "network";
};
```

**Invariant (FR-050)**: The report DTO is built by `ImportReportBuilder`, whose methods accept only typed, non-secret values. A unit test serialises reports produced from bundles that contain secrets, and asserts that no secret substrings appear. Bundle-link URLs pass through `redactBundleLink()` before they are stored anywhere.

### 2.3 `ImportPreview`

```ts
type ImportPreview = {
  manifest: { formatVersion: 1; sourceInstance: string; exportedAt: string; counts: Record<Section, number> };
  profile: { name?: string; username?: string; usernameAvailable?: boolean; email?: string /* shown to its own owner/admin only */; emailWillBeKept?: boolean };
  sections: Record<"schedules" | "eventTypes" | "apps" | "bookings" | "webhooks", {
    create: number; update: number; skip: number; conflicts: number; invalid?: string;
  }>;
  apps: { requiresPassphrase: boolean; items: Array<{ appId: string; availableHere: boolean }> };
  admin?: { sourceWasAdmin: boolean; sourceWasLocked: boolean; emailTaken: boolean }; // Admin import only
};
```

How the preview classifies items:
- Event types: by slug among the target's own event types.
- Bookings: by `findManyByUids`. The rules are uid absent → create; owned by target → update; otherwise conflict.
- Schedules, apps and webhooks: by `AccountMoveIdMap`, or the webhook `(userId, subscriberUrl)` unique key.

For sign-up and admin imports, the target is new, so every item is a "create" except booking-uid conflicts.

---

## 3. Bundle entities (portable, user-editable)

These are summarised here; the exact JSON is in [contracts/bundle-format-v1.md](./contracts/bundle-format-v1.md). Identifiers are **those of the old instance** and are used only for cross-references inside the bundle and for `AccountMoveIdMap`.

| Section (file) | Entity | Key fields | Source (export query) | Import target |
|---|---|---|---|---|
| `manifest.json` | Manifest | `formatVersion: 1`, `sourceInstance`, `exportedAt`, `sourceUserId`, `counts` | n/a | Validated first |
| `profile.json` | PortableProfile | **Allow-list** (FR-008): `name, email, username, bio, timeZone, weekStart, timeFormat, locale, theme, appTheme, brandColor, darkBrandColor, hideBranding, allowDynamicBooking, allowSEOIndexing, receiveMonthlyDigestEmail, requiresBookerEmailVerification, defaultScheduleSourceId, avatarUrl, bannerUrl, bookingPage (metadata allow-listed subset)` plus informational `sourceRole`/`sourceLocked` (Admin import only, never applied directly) | `User` via explicit `select` | `User` update/create through `UserRepository` |
| `schedules.json` | Schedule | `sourceId, name, timeZone, availability[] {days, startTime, endTime, date?}`, `travelSchedules[]`, `outOfOffice[] {uuid?, start, end, notes, showNotePublicly, reasonId?}` | `Schedule`+`Availability`, `TravelSchedule`, `OutOfOfficeEntry` (user's own; `toUserId` dropped) | Upsert by IdMap; OOO by `(userId,start,end)` |
| `event-types.json` | EventType | `sourceId, slug, title, description, length, hidden, locations[], bookingFields, metadata (apps settings), limits (periodType…, bookingLimits, durationLimits), scheduleSourceId?, requiresConfirmation, seats*, recurringEvent, eventName, successRedirectUrl, imageUrls, translations[]` | `EventType where userId = me AND teamId IS NULL AND parentId IS NULL` | Upsert by `(userId, slug)` |
| `apps.json` | InstalledApp | `kdf {alg:"scrypt", salt, N, r, p}`, items `{sourceId, appId, type, selectedCalendars[{integration, externalId}], destinationCalendar?, secret {nonce, ct, tag}}` | `Credential where userId = me AND teamId IS NULL AND delegationCredentialId IS NULL` (FR-012) | `Credential` (+ `SelectedCalendar`, `DestinationCalendar`) |
| `bookings.json` | Booking | `uid, title, description, startTime, endTime, status, eventTypeSourceId?, eventTypeSlug?, location, responses, customInputs, metadata (allow-listed), recurringEventId, fromReschedule, rescheduled, cancellationReason, rejectionReason, iCalUID, iCalSequence, noShowHost, attendees[] {email,name,timeZone,phoneNumber,locale,noShow}, references[] {type, uid, meetingId, meetingUrl, meetingPassword, externalCalendarId, appSourceId?}` | `Booking where userId = me` within window (R9) | Create or update by `uid`, never cross-owner (FR-025) |
| `webhooks.json` | Webhook | `subscriberUrl, eventTriggers[], payloadTemplate, time, timeUnit` (no `secret`, FR-013) | `Webhook where userId = me AND teamId IS NULL AND eventTypeId IS NULL` (plus event-type-scoped webhooks of exported event types, referenced by `eventTypeSourceId`) | Upsert by `(userId, subscriberUrl)`, `active = false` (FR-030) |

**Validation rules (enforced by Zod, per section; an invalid section is rejected as a whole and the report warns, per the spec edge case)**
- Strings are length-capped, emails go through `emailSchema`, time zones are checked with `isSupportedTimeZone`, and dates must be ISO-8601. Booking `uid` must match `^[A-Za-z0-9_-]{1,64}$`.
- Unknown keys are **stripped**, not rejected (hand-edited bundles). Known privileged keys found anywhere are listed in `report.ignoredFields`. Examples: `role`, `locked`, `emailVerified`, `identityProvider`, `password`, `twoFactor*`, `teamId`, `organizationId`, `ownerId`, `userId`, `parentId`, `profileId`.
- Cross-references that cannot be resolved produce warnings, not errors. Examples: a booking's `eventTypeSlug` is missing (FR-026), or `defaultScheduleSourceId` is missing.
- Counts in the manifest are informational. Actual items win, and missing sections are reported as `not_in_bundle`.

### Apps secrets inside the bundle and on the new instance

```text
Old instance (create-export mutation, synchronous):
  passphrase (shown once) --scrypt(salt)--> K --AES-GCM(AAD={exportUid, index, type})--> apps.json.items[i].secret
  (passphrase, K and plaintext discarded; only ciphertext written to the blob)

New instance (confirm mutation, synchronous):
  passphrase entered --scrypt(salt)--> K --decrypt--> plaintext keys --encryptSecret(CREDENTIALS, AAD={importId})--> AccountImport.appSecretsEnvelope
  apps step (background): decryptSecret(envelope) --> buildCredentialCreateData() --> Credential(userId = target)
  on apps step success: appSecretsEnvelope = null
```

If the passphrase is wrong or missing, `appSecretsEnvelope` stays null, and the apps step lists every app as `reconnect_required` (US3 scenario 2). On a re-run where the envelope is gone and the apps step has not succeeded, the re-run dialog asks for the passphrase again (optional).
