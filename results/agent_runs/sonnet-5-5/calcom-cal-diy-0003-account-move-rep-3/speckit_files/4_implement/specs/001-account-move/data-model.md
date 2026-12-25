# Data Model: Account Move

New Prisma models (migration `add_account_move`). No existing table is altered.

## Enums
- `AccountMoveExportStatus`: `PENDING | READY | FAILED | DELETED`
- `AccountMoveImportStatus`: `PENDING | RUNNING | COMPLETED | FAILED`
- `AccountMoveWayIn`: `SETTINGS | SIGNUP | ADMIN | CALCOM`
- `AccountMoveSourceKind`: `UPLOAD | LINK | CALCOM`

## AccountMoveExport
| Field | Type | Notes |
|-------|------|-------|
| id | String (cuid) | Public part of the link |
| userId | Int → User (cascade) | Owner. Partial unique index: one non-`DELETED` row per user (replace = mark old `DELETED`, drop blob) |
| tokenHash | String | SHA-256 of the secret token; raw token never stored |
| status | AccountMoveExportStatus | |
| blobId | String? → AccountMoveBlob (set null) | |
| sizeBytes | Int? | |
| counts | Json? | Manifest counts only |
| failureReason | String? | Generic, no secrets |
| createdAt, expiresAt | DateTime | `expiresAt = createdAt + 7 days` |

State transitions: `PENDING → READY | FAILED`; any → `DELETED` (user delete, replacement, expiry, account removal). `FAILED` allows a new export.

## AccountMoveImport
| Field | Type | Notes |
|-------|------|-------|
| id | String (cuid) | |
| wayIn | AccountMoveWayIn | |
| startedByUserId | Int? → User (set null) | |
| targetUserId | Int? → User (set null) | Null until sign-up/admin account is created |
| sourceKind | AccountMoveSourceKind | |
| sourceUrlEncrypted | String? | Keyring/CALENDSO-encrypted link incl. token; revealed only to starter. Null for upload/Cal.com |
| sourceDisplay | String? | Redacted host + path, safe for admin lists |
| blobId | String? → AccountMoveBlob (set null) | Stored upload / fetched bundle, kept 30 days |
| status | AccountMoveImportStatus | |
| currentStep | String? | |
| report | Json | Validated by `ImportReportSchema` (below) |
| adminDetail | Json? | Download-failure snippets for private destinations, admin-only (FR-021) |
| createdAt, updatedAt, purgeAt | DateTime | `purgeAt = createdAt + 30 days` |

Indexes: `(startedByUserId)`, `(targetUserId)`, `(status)`, `(purgeAt)`.

## AccountMoveBlob
| Field | Type | Notes |
|-------|------|-------|
| id | String (cuid) | |
| data | Bytes | The `.calmove` zip |
| sizeBytes | Int | |
| createdAt | DateTime | |

## Feature flag
Migration inserts `account-move` into `Feature` (`enabled=false`, type `OPERATIONAL`); `AppFlags` gains `"account-move": boolean`.

## Non-persisted (Zod) models — `packages/lib/dto/accountMove.ts`
- **Manifest**: `formatVersion: 1`, `sourceInstanceUrl`, `exportedAt`, `counts{eventTypes,schedules,bookings,apps,webhooks}`.
- **Bundle parts**: `profile` (open object), `schedules[]` (availability, dateOverrides, travelSchedules, outOfOffice entries), `eventTypes[]` (incl. translations and image URLs), `apps[]` (app slug, key JSON, selectedCalendars, destinationCalendar), `bookings[]` (uid, status, times, attendees, answers, references, eventTypeSlug), `webhooks[]`. All schemas are strict about structure on known fields and strip unknown fields, with unknown-field warnings. Detailed in [contracts/bundle-format.md](./contracts/bundle-format.md).
- **ImportPreview**: per-entity `{ create, update, skip }` counts and `conflicts[]` (e.g. `{ kind: "slug-renamed", from, to }`); contains no credentials.
- **ImportReport**: `steps[]` each `{ name, status, created, updated, skipped, warnings[] }`, plus `appsToReconnect[]`, `failedDownloads[] { url(redacted), status, snippet? }`.

## Validation rules (from spec)
- Event type: matched by `(target user, slug)`; on clash with a non-updatable row rename to `<slug>-2`, `-3`, …
- Booking: `uid` kept; skip when `uid` owned by another user (FR-017); event type linked by slug, else null + warning.
- Webhook: always created `active=false`; subscriber URL must pass `validateUrlForSSRFSync`.
- Credential: `key` never leaves the codec/repository; not selectable by list/preview/report queries.
