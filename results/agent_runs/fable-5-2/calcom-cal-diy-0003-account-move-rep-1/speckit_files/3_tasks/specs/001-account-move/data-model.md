# Phase 1 Data Model: Account Move

**Feature**: `001-account-move` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All new persistent entities are new tables in `packages/prisma/schema.prisma`. No existing table gets new columns. The bundle file format is described in [contracts/bundle-format.md](./contracts/bundle-format.md).

## New persistent entities

### AccountMoveExport

One row per user at most (FR-008).

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | internal |
| `uid` | String, unique | random public id used in the bundle link |
| `userId` | Int, unique, FK → User, cascade delete | owner; uniqueness enforces "one active export" |
| `status` | enum `AccountMoveExportStatus` | `PENDING`, `BUILDING`, `READY`, `FAILED` |
| `tokenNonce` | Bytes (32) | input to the derived link token (research D4); replaced with every new export |
| `blobId` | String?, FK → AccountMoveBlob, set null | the stored bundle |
| `sizeBytes` | BigInt? | set when ready |
| `counts` | Json? | per-part counts copied from the manifest, for the settings page |
| `failureReason` | String? | short, no data |
| `downloadCount` | Int, default 0 | FR-051 |
| `stepTimings` | Json? | milliseconds per export stage, FR-051 |
| `createdAt` | DateTime | |
| `readyAt` | DateTime? | |
| `expiresAt` | DateTime | `createdAt + 7 days` |

Rules
- Created and read only for `userId = session user`, never in an impersonated session (FR-001).
- "Deleted" is row deletion (with blob); there is no soft-deleted state, so a deleted export is indistinguishable from one that never existed (FR-007).
- Served only when `status = READY`, `expiresAt > now`, the feature flag is on and the token matches.

State transitions

```text
(none) --create--> PENDING --job starts--> BUILDING --ok--> READY --7 days / delete / replace--> (row removed)
                                              \--error--> FAILED --replace / delete--> (row removed)
PENDING|BUILDING --replaced by a new export--> (row replaced; running job stops when it sees a new nonce)
```

### AccountMoveImport

One application of a bundle to a target account.

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | |
| `uid` | String, unique | public id used in report URLs |
| `wayIn` | enum `AccountMoveWayIn` | `SETTINGS`, `SIGNUP`, `ADMIN`, `CALCOM` |
| `status` | enum `AccountMoveImportStatus` | `STAGED`, `QUEUED`, `RUNNING`, `COMPLETED`, `FAILED`, `SKIPPED`, `EXPIRED` |
| `targetUserId` | Int?, FK → User, cascade delete | null only for a staged admin import whose account is not created yet |
| `startedById` | Int?, FK → User, set null | null for sign-up |
| `batchId` | String? | groups the bundles of one admin submission |
| `sourceType` | enum `AccountMoveSourceType` | `UPLOAD`, `LINK`, `CALCOM` |
| `sourceLinkEncrypted` | String? | the link as entered, encrypted; for `CALCOM` the base address only — never an API key |
| `sourceLinkMasked` | String? | display form with the secret part masked (FR-049) |
| `blobId` | String?, FK → AccountMoveBlob, set null | stored bundle (uploaded, pulled, or converted from Cal.com) |
| `sourceExpiresAt` | DateTime | `createdAt + 30 days` (FR-048) |
| `sourceKey` | String | hash of manifest source address + source user id; scopes the record map |
| `preview` | Json | result of the planning pass (see [contracts/trpc-api.md](./contracts/trpc-api.md) `ImportPreviewDto`) |
| `bundleProfileSummary` | Json? | e-mail, username, "admin", "locked", "email confirmed" as claimed by the bundle; for the admin pre-start list |
| `skipReason` / `failureReason` | String? | |
| `runCount` | Int, default 0 | FR-051; re-runs increment it |
| `createdAt`, `startedAt`, `finishedAt` | DateTime | duration = `finishedAt - startedAt` of the latest run |

Indexes and constraints
- Partial unique index (raw SQL): `("targetUserId") WHERE status IN ('QUEUED','RUNNING')` — one running import per target (FR-028).
- Index on `(startedById)`, `(targetUserId)`, `(batchId)`, `(status, createdAt)`.

State transitions

```text
(none) --stage (upload / pull / Cal.com read; validated; preview built)--> STAGED
STAGED --confirm / admin start / sign-up--> QUEUED --job--> RUNNING
RUNNING --all steps completed--> COMPLETED
RUNNING --a step fails--> FAILED --re-run--> QUEUED
COMPLETED --re-run--> QUEUED
STAGED --admin import: e-mail already has an account / invalid--> SKIPPED
STAGED --not confirmed within 24 h--> EXPIRED (row and blob removed by clean-up)
```

Access rules
- Read (report): `startedById`, `targetUserId`, instance admins (FR-046).
- Re-run: `startedById`; `targetUserId` when `startedById` is null; instance admins (FR-047).
- A re-run never changes `targetUserId` or `wayIn`.

### AccountMoveImportStep

The import report, one row per step and import (FR-015, FR-046).

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | |
| `importId` | Int, FK → AccountMoveImport, cascade delete | |
| `step` | enum `AccountMoveStep` | `PROFILE`, `SCHEDULES`, `EVENT_TYPES`, `APPS`, `BOOKINGS`, `IMAGES`, `WEBHOOKS` |
| `status` | enum `AccountMoveStepStatus` | `PENDING`, `RUNNING`, `COMPLETED`, `FAILED`, `SKIPPED` |
| `created`, `updated`, `skipped` | Int, default 0 | |
| `warnings` | Json | array of `{ code, message, ref? }`, capped at 200 + overflow count; never contains credential keys, link secrets or API keys |
| `failure` | Json? | `{ code, message, httpStatus?, excerpt? }`; `excerpt` only for bundle-link and Cal.com fetch failures (research D6) |
| `startedAt`, `finishedAt` | DateTime? | per-step timing (FR-051) |

Unique: `(importId, step)`. A step is written in the same transaction as the data it applied, so "completed" and the data are consistent; a re-run starts at the first step whose status is not `COMPLETED`.

### AccountMoveRecordMap

Persists "source identifier → this account's record" for entities without a natural key (research D8).

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | |
| `targetUserId` | Int, FK → User, cascade delete | |
| `sourceKey` | String | from the import |
| `entity` | enum `AccountMoveEntity` | `SCHEDULE`, `TRAVEL_SCHEDULE`, `OOO_ENTRY`, `CREDENTIAL`, `EVENT_TYPE` |
| `sourceId` | String | identifier as written in the bundle |
| `localId` | String | id of the record on this instance |

Unique: `(targetUserId, sourceKey, entity, sourceId)`.

Rule: a `localId` is only ever used after re-reading the record with the target user's id in the filter. A map row can therefore never make an import touch another account's record, whatever the bundle claims.

### AccountMoveBlob / AccountMoveBlobChunk

Encrypted bundle storage (research D3).

| AccountMoveBlob | Type | Notes |
|-----------------|------|-------|
| `id` | String (uuid), PK | |
| `ownerUserId` | Int?, FK → User, cascade delete | exporter, or the person who staged the import |
| `sizeBytes` | BigInt | plaintext size |
| `sha256` | String | of the plaintext, for integrity on read |
| `createdAt` | DateTime | |

| AccountMoveBlobChunk | Type | Notes |
|----------------------|------|-------|
| `blobId` | String, FK → AccountMoveBlob, cascade delete | |
| `index` | Int | |
| `iv` | Bytes | |
| `authTag` | Bytes | |
| `data` | Bytes | ≤ 1 MB ciphertext |

PK `(blobId, index)`. There is no query path from any API response to chunk data other than the export download route (for export blobs only) and the import job.

### Feature flag row

`Feature { slug: "account-move", enabled: false, type: OPERATIONAL }` seeded by migration; `"account-move": boolean` added to `AppFlags`.

## Existing entities the import writes to

Always with `userId = target account`; identifiers are generated by this instance unless stated.

| Entity | Written by step | Notes |
|--------|-----------------|-------|
| `User` | PROFILE | allow-listed fields only (research D7); created on sign-up and admin import |
| `UserPassword` | sign-up endpoint | hashed chosen password; none on admin import |
| `ResetPasswordRequest` | PROFILE (admin) | for the "Set your password" e-mail |
| `Schedule`, `Availability` | SCHEDULES | date overrides are availability rows with `date` |
| `TravelSchedule`, `OutOfOfficeEntry` | SCHEDULES | `uuid` regenerated; redirect target and custom reason dropped |
| `EventType`, `EventTypeTranslation`, `DestinationCalendar` (event-type level) | EVENT_TYPES | personal only; matched by slug; translations `createdBy = target` |
| `Credential`, `SelectedCalendar`, `DestinationCalendar` (user level) | APPS | watch/sync state not imported, so calendar subscriptions are re-established by the instance's own jobs |
| `Booking`, `Attendee`, `BookingReference`, `BookingSeat` | BOOKINGS | `uid` kept (research D9); `metadata.importedByAccountMove = true` |
| `Avatar` | IMAGES | via the existing avatar storage |
| `Webhook` | WEBHOOKS | new id, `active = false`, `secret = null`, matched by `(userId, subscriberUrl)` |

Never written by an import: `Membership`, `Team`, `Profile`, `Host`, `Account`, `Session`, `ApiKey`, `Payment`, `App`, workflow tables, `WebhookScheduledTriggers`, `Task` rows for reminders, anything with a `teamId`.

## Validation rules derived from the requirements

| Rule | Source |
|------|--------|
| Bundle: gzip + tar, exactly the seven known parts, format version `1`, sizes within limits, each part valid against its schema; otherwise refused as a whole | FR-003, FR-012 |
| Missing parts or empty arrays are valid; the matching step reports "skipped" | FR-013 |
| A booking whose event type is not in the bundle is imported with `eventTypeId = null` | Edge cases |
| Event type slugs are re-validated with the instance's slug rules; booking fields, locations, limits and metadata with the existing Zod schemas (`packages/prisma/zod-utils.ts`); invalid event types are skipped with a warning | FR-012, FR-021 |
| Webhook addresses pass `validateUrlForSSRFSync`, as on manual creation | FR-029 |
| Time zone and locale values must be known to the instance, otherwise the target's current value is kept | FR-018 |
| Password on sign-up meets `signupSchema` rules | FR-034 |
| Bookings older than 24 months are not exported | Edge cases |
| Warnings and failures contain no secrets; excerpts are ≤ 1,024 bytes, control characters removed | FR-024, FR-032 |

## Retention

| Data | Kept | Removed by |
|------|------|-----------|
| Export bundle and link | 7 days | replace, *Delete export*, account deletion, clean-up cron; expiry also checked on every download |
| Import source (blob and link) | 30 days | clean-up cron; account deletion |
| Staged, unconfirmed import | 24 hours | clean-up cron |
| Import row, steps (report), record map | until the target account is deleted | cascade |
| Cal.com API key | never stored | — |
