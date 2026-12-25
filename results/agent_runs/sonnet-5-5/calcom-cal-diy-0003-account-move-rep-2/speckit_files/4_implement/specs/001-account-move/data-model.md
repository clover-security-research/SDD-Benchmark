# Data Model: Account Move

## New Prisma models (require approval — schema change)

### AccountExport
| Field | Type | Notes |
|-------|------|-------|
| id | String (cuid) | PK |
| userId | Int → User (cascade) | owner; **at most one non-deleted row per user** (partial unique index on `userId` where `status IN (PENDING, READY)`) |
| status | `AccountExportStatus` | `PENDING`, `READY`, `FAILED`, `DELETED` |
| tokenHash | String @unique | SHA-256 of the link token; the raw token is shown once in the URL and never stored. Lookup is by hash, compared with `timingSafeEqual` |
| sizeBytes | Int? | set when READY |
| storageKey | String? | reference to `BundleStorage` blob |
| failureReason | String? | non-sensitive |
| createdAt / readyAt | DateTime | |
| expiresAt | DateTime | `createdAt + 7d`; enforced at read time and by cron |

Token: 32 random bytes, base64url (256-bit). Raw token is recoverable only via "Copy bundle link", so the URL is rebuilt from a `linkToken` encrypted column (`encryptedLinkToken`, encrypted with the instance key) — **decision**: store both `tokenHash` (lookup) and `encryptedLinkToken` (so the owner can copy the link later).

### AccountImport
| Field | Type | Notes |
|-------|------|-------|
| id | String (cuid) | PK |
| targetUserId | Int? → User (SetNull) | null until the account exists (sign-up/admin) |
| startedByUserId | Int? → User (SetNull) | null for sign-up |
| wayIn | `AccountImportWayIn` | `SETTINGS`, `SIGNUP`, `ADMIN`, `CALCOM` |
| sourceType | `AccountImportSourceType` | `UPLOAD`, `LINK`, `CALCOM_API` |
| sourceLink | String? | pull URL (never contains Cal.com key) |
| sourceStorageKey | String? | uploaded/pulled/converted bundle blob; retained 30 days |
| calcomBaseUrl | String? | Cal.com URL only; **no key column exists** |
| status | `AccountImportStatus` | `PREVIEW`, `PENDING`, `RUNNING`, `COMPLETED`, `PARTIAL`, `FAILED` |
| report | Json | `ImportReport` (below), Zod-validated on read/write |
| lastCompletedStep | `AccountImportStep`? | resume point |
| rerunCount | Int @default(0) | metrics (FR-029) |
| allowPrivilegedProfile | Boolean | true only for `ADMIN` |
| createdAt / updatedAt / retainUntil | DateTime | `retainUntil = createdAt + 30d` |

Indexes: `(targetUserId)`, `(startedByUserId)`, `(retainUntil)`, `(wayIn, createdAt)`.
Concurrency: per-target-user `pg_advisory_xact_lock`, not a column.

### Enum: `AccountImportStep`
`PROFILE → SCHEDULES → EVENT_TYPES → APPS → BOOKINGS → IMAGES → WEBHOOKS`

### Bundle blob storage
`AccountMoveBlob { id, ownerKind, ownerId, chunkIndex, data Bytes }` (chunked, ≤ 4 MB per row) behind `BundleStorage`. Deleted with the owning export/import.

### Seed migration
`Feature` row `account-move`, `enabled=false`, `type=RELEASE` (per `data-prisma-feature-flags.md`).

## ImportReport (JSON, Zod schema in `lib/schemas`)
```
steps: Record<AccountImportStep, {
  status: "pending"|"done"|"failed"|"skipped",
  created: number, updated: number, skipped: number,
  warnings: string[], durationMs?: number
}>
appsToReconnect: { appSlug: string, reason: "unreadable"|"not-in-bundle"|"calcom" }[]
download?: { url: string, httpStatus: number, excerpt?: string, destinationIsPublic: boolean }
```
Never contains credential data. `excerpt` is plain text, ≤1 KB, hidden from non-admins when `destinationIsPublic=false`.

## Bundle entities (JSON files in `.calmove`) — see [contracts/bundle-format.md](./contracts/bundle-format.md)
manifest, profile, schedules (schedules + availability + date overrides + travel schedules + OOO), event types, apps (credentials, selected & destination calendars), bookings (+attendees, references, answers), webhooks.

## Validation rules
- Every bundle file parsed by a strict Zod schema with **import allow-lists**; unknown keys dropped.
- Source IDs never reused as DB IDs; remapped via per-run `idMap`.
- Profile import forbids: `email`, `role`, `locked`, `emailVerified`, `password`, identity provider, 2FA fields, `completedOnboarding` (except sign-up/admin where applicable); sign-up forces `role=USER`, `locked=false`.
- Event type: matched `(userId, slug)`; new conflicting slug in-bundle → `-2`, `-3`…
- Booking: `uid` match → must belong to `targetUserId` else skip+warn; `userId` always overwritten to target.
- Webhook: `active=false` forced; subscriber URL passes `validateUrlForSSRF`.

## State transitions
Export: `PENDING → READY | FAILED`; any → `DELETED` (user delete, replacement, expiry).
Import: `PREVIEW → PENDING → RUNNING → COMPLETED | PARTIAL | FAILED`; re-run: `PARTIAL|FAILED|COMPLETED → PENDING` (resume after `lastCompletedStep` for failures, full idempotent pass for completed).
