# Data Model: Account Move

Existing tables (User, Schedule, Availability, EventType, Credential, SelectedCalendar, DestinationCalendar, Booking, Attendee, BookingReference, Webhook, Avatar, Feature) are **not altered**. Three additive models and three enums are introduced. Field names follow the Prisma schema conventions.

## New enums

- `AccountExportStatus`: `PENDING`, `READY`, `FAILED`, `DELETED`, `EXPIRED`
- `AccountImportStatus`: `PENDING`, `RUNNING`, `COMPLETED`, `COMPLETED_WITH_WARNINGS`, `FAILED`, `EXPIRED`
- `AccountImportWay`: `SETTINGS`, `SIGNUP`, `ADMIN`, `CALCOM`

## AccountExport (old instance)

| Field | Type | Notes |
|---|---|---|
| id | String (cuid) | public part of the bundle link |
| userId | Int → User (cascade) | owner; **unique** among rows with status `PENDING`/`READY` (FR-005: one active export) |
| status | AccountExportStatus | |
| secretHash | String | SHA-256 of link secret; compared in constant time |
| secretEnc | String | AES-GCM envelope of the secret so the owner can re-copy the link; never returned except to the owner |
| blobId | String? → AccountMoveBlob | null until built; set null on delete |
| sizeBytes | Int? | |
| counts | Json? | per-file counts (no content) |
| failureReason | String? | short, no secrets |
| downloadCount | Int (default 0) | metrics only |
| createdAt, readyAt?, expiresAt | DateTime | `expiresAt = createdAt + 7 days` |

Indexes: `(userId, status)`, `(expiresAt)`. Validation: the link route returns "not found" unless `status = READY` and `expiresAt > now` and the secret matches and the flag is on.

State transitions: `PENDING → READY | FAILED`; `READY → DELETED` (owner/replace) `| EXPIRED` (sweep); creating a new export moves any previous active row to `DELETED` and removes its blob in one transaction.

## AccountImport (new instance)

| Field | Type | Notes |
|---|---|---|
| id | String (cuid) | |
| way | AccountImportWay | |
| startedByUserId | Int? → User (set null) | initiator (admin for ADMIN; null for sign-up before account exists is avoided by creating the user first) |
| targetUserId | Int? → User (cascade) | set once the account exists; always the only owner used for writes |
| status | AccountImportStatus | |
| sourceKind | enum-like String | `UPLOAD`, `LINK`, `CALCOM` |
| sourceLink | String? | pull link **as entered** (FR-029); for `CALCOM`, the base URL only, never the key |
| sourceBlobId | String? → AccountMoveBlob | retained bundle (encrypted at rest); null for LINK until pulled; for CALCOM holds the converted bundle |
| sourceSha256 | String? | detects "newer bundle" on re-run |
| confirmedAt | DateTime? | nothing is written before this is set |
| preview | Json? | PreviewDto (no credentials) |
| stepStates | Json | `{ profile: {status, created, updated, skipped, startedAt, finishedAt}, schedules, eventTypes, apps, bookings, images, webhooks }` |
| idMap | Json | old id → new id per entity kind (event types, schedules, credentials), used for FR-012/020 |
| report | Json | ReportDto: counts, warnings, skipped, `appsToReconnect`, `failedDownloads[]` (status, contentType, excerpt, excerptRestricted), ignored/forbidden profile fields, renamed username |
| rerunOfId | String? → AccountImport | metrics only |
| createdAt, startedAt?, finishedAt?, retainUntil | DateTime | `retainUntil = createdAt + 30 days` |

Indexes: `(targetUserId)`, `(startedByUserId)`, `(retainUntil)`, `(createdAt)`. Partial unique index (raw SQL in migration) on `(targetUserId)` WHERE `status IN ('PENDING','RUNNING')` enforces one running import per account (R-17). Never contains an API key, password, or credential content.

State transitions: `PENDING → RUNNING → COMPLETED | COMPLETED_WITH_WARNINGS | FAILED`; `FAILED/COMPLETED* → RUNNING` on re-run (same row; step states reset only for steps not `completed`, or all when the bundle hash differs); any → `EXPIRED` when retention sweep clears the source.

## AccountMoveBlob

| Field | Type | Notes |
|---|---|---|
| id | String (cuid) | |
| data | Bytes | AES-256-GCM encrypted bundle (FR-029) |
| sizeBytes | Int | |
| createdAt | DateTime | |

Kept separate so list queries never select `data`. Orphan blobs (no referencing export/import) are removed by the sweep.

## Bundle-level entities (not tables; see contracts/bundle-format.md)

- **Move bundle**: seven JSON files, all IDs are old-instance IDs.
- **Preview**: per entity kind `{create, update, skip}` counts, conflicts (`eventType slug → renamed slug`, `booking uid owned by other user`), apps list (slug, status carry/reconnect, no secrets), warnings.
- **Report**: preview shape plus actual outcomes per step.

## Validation rules (from requirements)

- Bundle: size ≤ limit before and after unpack; ≤ 16 entries; names exactly in the known set; `formatVersion === 1`.
- Profile: allowlisted fields only; privileged fields applied only when `way = ADMIN` (FR-008); email kept for `SETTINGS`/`CALCOM`.
- Ownership: all created rows take `userId = targetUserId`; booking `uid` collision with another owner → skip + warn (FR-014).
- Webhooks: `active = false` on create (FR-018); `subscriberUrl` validated with `ssrfSafeUrlSchema`.
- Event types: slug unique per user; first-time collision → `slug-2`, `-3`... recorded in `idMap`.
- Images: only `image/*` content types, ≤ 5 MB each.
