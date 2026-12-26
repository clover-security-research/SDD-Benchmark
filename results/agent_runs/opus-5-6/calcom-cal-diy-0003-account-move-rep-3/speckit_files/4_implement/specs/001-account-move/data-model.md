# Data Model: Account Move

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new tables go into `packages/prisma/schema.prisma` in one additive migration. No existing column changes. `Prisma` types stay inside repositories; services exchange DTOs from `packages/lib/dto/`.

## New tables

### AccountExport

One row per user, so "at most one active export" (FR-011) holds by constraint. Creating another deletes the old row in the same transaction.

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | Public part of the link |
| `userId` | int, **unique**, FK User, cascade | |
| `status` | `PENDING \| BUILDING \| READY \| FAILED` | |
| `secretHash` | string | SHA-256 of the link secret |
| `secretEncrypted` | string | For **Copy bundle link** |
| `connectionSalt` | string | HKDF salt, also written to the manifest |
| `connectionKeyEncrypted` | string? | Cleared when the build ends |
| `leaseToken`, `leaseUntil`, `attempts` | uuid?, datetime?, int | See [Lease](#lease) |
| `errorCode` | string? | Stable code, no free text |
| `createdAt`, `readyAt`, `expiresAt` | datetime | `expiresAt = createdAt + 7 days` |

Downloadable only if `READY`, not expired, the user is not locked, and the feature is on. All four are checked on each request, because accounts are locked from several code paths. The clean-up job then deletes the file.

### AccountMoveFile and AccountMoveFileChunk

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `exportId` | uuid?, unique, FK, cascade | Set for export files |
| `importId` | uuid?, unique, FK, cascade | Set once used by an import |
| `ownerUserId` | int?, FK User, cascade | Uploader; null if anonymous |
| `stagingTokenHash` | string? | Proves ownership of an anonymous upload |
| `requesterHash` | string? | Hashed IP, for quotas |
| `expectedBytes`, `sizeBytes` | bigint, bigint | |
| `sha256` | string? | Set on completion |
| `status` | `RECEIVING \| COMPLETE` | |
| `createdAt`, `expiresAt` | datetime | 24 hours until linked to a confirmed import |

Chunk: `fileId` (FK, cascade), `index`, `data Bytes` (at most 4 MB), PK `(fileId, index)`.

### AccountImport

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `batchId` | uuid?, indexed | Groups an admin import |
| `wayIn` | `SETTINGS \| SIGNUP \| ADMIN \| CALCOM` | Fixed at creation; determines target rule and network policy |
| `startedById` | int?, FK User, set null | |
| `targetUserId` | int?, FK User, cascade | Null until the account exists (`SIGNUP`, `ADMIN`); never changes once set |
| `draftTokenHash` | string? | Anonymous sign-up only; cleared at confirmation |
| `requesterHash` | string? | For quotas |
| `status` | see below | |
| `sourceKind` | `UPLOAD \| LINK \| CALCOM` | |
| `sourceDisplay` | string? | File name, or origin and path without the query |
| `sourceLinkEncrypted` | string? | Removed after 30 days or on request |
| `confirmedSha256` | string? | Content the user approved |
| `connectionKeyEncrypted` | string? | Cleared when a run ends |
| `preview` | json? | Contents summary, conflicts, warnings |
| `choices` | json? | `{ username?, keepBothSlugs[] }` |
| `steps` | json | Report, see below |
| `claimsAdmin`, `claimsLocked` | boolean | For admin review only |
| `grantAdmin`, `adminApprovedById`, `adminApprovedAt` | boolean, int? (FK, set null), datetime? | FR-036 |
| `accountCreatedAt` | datetime? | Role and lock are never applied after this is set |
| `leaseToken`, `leaseUntil`, `attempts` | | |
| `errorCode`, `httpStatus` | string?, int? | Download diagnosis (FR-016) |
| `createdAt`, `confirmedAt`, `finishedAt`, `expiresAt` | datetime | `expiresAt = createdAt + 30 days` |

Indexes: `targetUserId`, `startedById`, `(status, leaseUntil)`, `expiresAt`, and a partial unique index on `targetUserId` where the status is `QUEUED` or `RUNNING`.

```text
PREPARING ──▶ AWAITING_CONFIRMATION ──▶ QUEUED ──▶ RUNNING ──▶ COMPLETED
    │                  ▲                   ▲          │
    ▼                  │ content changed   │          ▼
  FAILED ◀─────────────┼───────────────────┼─────── FAILED
    │                  │                   │
    └── re-run ────────┴─ same content ────┘   (COMPLETED can also be re-run)
```

- `PREPARING`: download (for links), full validation, preview.
- A run with skipped items or apps to reconnect still ends as `COMPLETED`; the report holds the warnings. `FAILED` means that a step did not commit.
- An import with an expired lease returns to `QUEUED`, at most 3 times, then `FAILED`.

### AccountMoveItem (ledger)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `targetUserId` | int, FK User, cascade | |
| `sourceAccountId` | string | Old `User.uuid`, or `calcom:{host}:{id}` |
| `kind` | `SCHEDULE \| TRAVEL_SCHEDULE \| OOO \| EVENT_TYPE \| CREDENTIAL \| BOOKING \| WEBHOOK` | |
| `sourceId` | string | Old ID; the booking `uid` for bookings |
| `targetId` | string? | Null if skipped |
| `fingerprint` | string? | Bookings only |
| `updatedAt` | datetime | |

Unique `(targetUserId, sourceAccountId, kind, sourceId)`; index `(kind, sourceId)` for "booking not found" views. Not removed with the import. If the target row was deleted meanwhile, the item is created again.

### AccountMoveEvent

`id`, `type`, `wayIn?`, `step?`, `durationMs?`, `count?`, `userId?` (FK, set null), `importId?` and `exportId?` (plain values), `actorUserId?` (plain value), `createdAt`.

Types: `EXPORT_CREATED`, `EXPORT_DOWNLOADED`, `IMPORT_STARTED`, `STEP_FINISHED`, `IMPORT_FINISHED`, `IMPORT_RERUN`, `ADMIN_GRANTED`, `APP_RECONNECTED`, `BOOKING_NOT_FOUND`. `step` holds a step name, the app slug for `APP_RECONNECTED`, or the error code of the previous run for `IMPORT_RERUN` (needed for SC-010). There is deliberately no free-text column (FR-045).

## Lease

A worker claims a job with a conditional update (`leaseUntil` null or in the past), sets a new `leaseToken` for 2 minutes and renews it during long work. Every step transaction begins by locking the row and comparing the token; a mismatch aborts it. Renewal uses a separate connection, not the step transaction.

## Import steps

The order satisfies references. "Tx" steps commit data, ledger and result together.

| # | Step | Kind | Work |
|---|---|---|---|
| 1 | `ACCOUNT` | tx | `ADMIN` only: create the account, apply approved role and lock. `SIGNUP` accounts are created by the sign-up request itself |
| 2 | `PROFILE` | tx | Portable settings; username rule |
| 3 | `SCHEDULES` | tx | Schedules with availability, travel schedules, out-of-office, default schedule. For an account created by this import, its automatic default schedule is reused for the bundle's default |
| 4 | `APPS` | tx | Credentials, selected and destination calendars, default conferencing app |
| 5 | `EVENT_TYPES` | tx | Event types with children tables; remap schedule, calendar and credential IDs in `locations` and `metadata.apps` |
| 6 | `BOOKINGS` | tx | Bookings, attendees, seats, references, reminder markers |
| 7 | `WEBHOOKS` | tx | Disabled, without secret |
| 8 | `IMAGES` | idempotent | Fetch, verify, store |
| 9 | `CONNECTION_CHECK` | idempotent | Test connections, set `invalid`, list apps to reconnect |

`ACCOUNT` also sends the password email after commit, unless the account is locked. Each step stores `{ step, status, created, updated, skipped, warnings[], durationMs }`. A warning is `{ code, item?, params? }`, translated in the UI. It never contains response bodies, attendee data or the owner of a conflicting booking.

## Portable profile settings

Source: `packages/features/account-move/lib/profile-settings.ts`. "Review" values go into the bundle but only the admin review reads them.

| Class | `User` columns |
|---|---|
| Portable | `username`, `name`, `bio`, `avatarUrl`, `timeZone`, `weekStart`, `timeFormat`, `locale`, `theme`, `appTheme`, `brandColor`, `darkBrandColor`, `hideBranding`, `bufferTime`, `defaultScheduleId` (remapped), `allowDynamicBooking`, `allowSEOIndexing`, `receiveMonthlyDigestEmail`, `requiresBookerEmailVerification` |
| Carried separately | `email` (used only to create an account), `uuid` and `id` (manifest) |
| Review | `role` as `claimsAdmin`, `locked` as `claimsLocked` |
| Excluded | `emailVerified`, `twoFactorSecret`, `twoFactorEnabled`, `backupCodes`, `identityProvider`, `identityProviderId`, `createdDate`, `trialEndsAt`, `lastActiveAt`, `completedOnboarding`, `invitedTo`, `verified`, `organizationId`, `movedToProfileId`, `isPlatformManaged`, `smsLockState`, `smsLockReviewedByAdmin`, `referralLinkId`, `creationSource`, `autoOptInFeatures` |

`User.metadata`: portable keys are `sessionTimeout`, `defaultBookerLayouts` and `defaultConferencingApp` (only if the app is restored). All others are excluded: `proPaidForByTeamId`, `stripeCustomerId`, `isPremium`, `vitalSettings`, `emailChangeWaitingForVerification`, `migratedToOrgFrom`. Import merges into existing metadata.

For users whose username belongs to an organisation profile, the username is not changed.

## Rules per section

**Event types**: exported if `userId` is the user, and `teamId` and `parentId` are null.
- Values are checked with the schemas used by the event-type editor, including typed app data.
- Not carried: team, host, managed-event and round-robin fields, `profileId`, private links. `profileId` is set as in the normal create handler.
- `secondaryEmailId` and `customReplyToEmail` are kept only if the address is a verified address of the target account; otherwise they are cleared with a warning.
- A slug repeated inside one bundle: the first is imported, others are skipped.

**Bookings**: exported if `userId` is the user and `startTime` is within the past 24 months or later.
- `eventTypeId` is included only for personal event types; otherwise the entry is marked `eventTypeOmitted`.
- Rules for identifiers that can reach other accounts: [research.md R-13](./research.md#r-13-booking-links-that-reach-other-accounts).
- Decision for each `uid`:

| Existing booking with this `uid` | Action |
|---|---|
| None | Create, with `userId = target` |
| Other host, or none | Skip, `BOOKING_ID_IN_USE` |
| Target; ledger fingerprint matches | Update |
| Target; ledger fingerprint differs | Skip, `BOOKING_CHANGED_HERE` |
| Target; no ledger row | Update if `updatedAt` is not later than the export time, otherwise skip |

- A seat whose `referenceUid` belongs to a different booking is skipped with its attendee.
- On update, attendees are matched by seat identifier, then email, so row IDs stay stable.

**Apps**: exported if `userId` is the user, `teamId` and `delegationCredentialId` are null. On import the app must exist in `appStoreMetadata` and have `App.enabled`; otherwise it is skipped with `APP_NOT_AVAILABLE`. Calendar sync tokens and watch channels are not carried.

**Webhooks**: user-level and personal event-type webhooks, without `secret`. Team, OAuth-client, platform and app-created webhooks (`appId` set) are excluded. A URL failing `validateUrlForSSRFSync` is skipped. An existing webhook with the same URL that did not come from an import is left alone and reported.

**Out of office**: `toUserId` is not carried; a redirect is reported because the colleague may not exist here. The reason is kept only for the built-in reasons.

## Limits

| Limit | Default |
|---|---|
| Compressed size | `ACCOUNT_MOVE_MAX_BUNDLE_MB`, 200 |
| Unpacked size | 10 times the compressed limit, counted while unpacking |
| One line | 5 MB |
| Entries | 100,000 bookings, 1,000 event types, 1,000 schedules, 5,000 travel or out-of-office entries, 500 apps, 500 webhooks |
| Attendees per booking | 1,000 (`MAX_SEATS_PER_TIME_SLOT`) |

The first violation rejects the file before anything is applied.

## Retention

| Data | Removed |
|---|---|
| Export row and file | Replaced, deleted, 7 days, or account locked or deleted |
| Upload never confirmed | 24 hours |
| Downloaded or converted copy | When the run ends |
| Uploaded bundle, encrypted link, import row | 30 days, on request, or when the target account is deleted |
| Connection key | When the run ends |
| Ledger | With the account |
| Events | Kept; they contain no personal content |
