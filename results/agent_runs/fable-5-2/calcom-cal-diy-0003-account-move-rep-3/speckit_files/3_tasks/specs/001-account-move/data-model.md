# Data Model: Account Move

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Two kinds of data are defined here: new database tables (in `packages/prisma/schema.prisma`) and the bundle format (Zod schemas in `packages/features/account-move/bundle/schemas/`). Existing models are written to but not altered, except for one new enum value noted at the end.

## 1. New database models

All `userId`-style relations use `onDelete: Cascade` unless stated, so deleting an account removes its exports, imports and stored bundles (FR-011).

### AccountExport

One user's request for a bundle (spec: *Account export*).

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | Public half of the bundle link. |
| `userId` | `Int` | Owner. Indexed. |
| `status` | `AccountExportStatus` | `PENDING`, `BUILDING`, `READY`, `FAILED`, `DELETED`. |
| `includeApps` | `Boolean` | User's choice at creation (FR-007). |
| `secretHash` | `String` | SHA-256 of the link secret, hex. Never selected by list or admin queries. |
| `blobId` | `String? @unique` | → `AccountMoveBlob`. Null until built and after deletion. |
| `sizeBytes` | `Int?` | |
| `counts` | `Json?` | Items per file, plus what was left out (team/managed event types). |
| `failureCode` | `String?` | Reason code, no free text from data. |
| `downloadCount` | `Int @default(0)` | FR-012. |
| `lastDownloadedAt` | `DateTime?` | FR-012. |
| `createdAt` | `DateTime @default(now())` | |
| `expiresAt` | `DateTime` | `createdAt + 7 days`. Checked on every read. |
| `deletedAt` | `DateTime?` | |

Rules

- At most one export per user with `status` in `PENDING`, `BUILDING`, `READY`: creating a new one sets every earlier one to `DELETED`, clears `blobId` and deletes the blob in the same transaction (FR-010).
- A bundle is served only when `status = READY`, `now < expiresAt`, the secret hash matches, the owner exists and `locked = false`, and the feature flag is on (FR-008, FR-011, FR-060).

State transitions: `PENDING → BUILDING → READY | FAILED`; any state `→ DELETED` (user action, replacement, expiry cleanup).

### AccountImport

One application of a bundle (spec: *Account import*). Also represents a draft before confirmation.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | |
| `wayIn` | `AccountImportWayIn` | `SETTINGS`, `SIGNUP`, `ADMIN`, `CALCOM`. Fixed at creation; decides the rules (FR-013). |
| `targetUserId` | `Int?` | Set from the session (`SETTINGS`, `CALCOM`) or when the account is created (`SIGNUP`, `ADMIN`). Never from the bundle. Indexed. |
| `startedByUserId` | `Int?` | Null for `SIGNUP`. `onDelete: SetNull`. |
| `batchId` | `String?` | Groups the bundles of one admin import. Indexed. |
| `sourceKind` | `AccountImportSourceKind` | `UPLOAD`, `LINK`, `CALCOM`. |
| `sourceHost` | `String?` | Host of the link or Cal.com address. The link itself is not stored (FR-043). |
| `sourceTrusted` | `Boolean @default(false)` | True only when every condition of research R10 held at pull time. |
| `status` | `AccountImportStatus` | See transitions below. |
| `currentStep` | `AccountImportStep?` | `PROFILE`, `CORE`, `BOOKINGS`, `IMAGES`, `WEBHOOKS`. |
| `blobId` | `String? @unique` | Retained bundle. Cleared at retention end. |
| `bundleSha256` | `String?` | For "same bundle again" detection in reports. |
| `sourceKey` | `String?` | Provenance key derived from the manifest (research R7). |
| `bundleExportedAt` | `DateTime?` | From the manifest, clamped to the receive time. |
| `preview` | `Json?` | Per-section create/update/rename/skip lists, without secrets. |
| `report` | `Json?` | *Import report*: per step counts, warnings, conflicts, apps to reconnect, failed downloads, timings. |
| `failure` | `Json?` | `{ code, httpStatus?, excerpt? }` per research R6. |
| `draftTokenHash` | `String? @unique` | Anonymous sign-up drafts only. |
| `clientIpHash` | `String?` | Anonymous drafts only, for the concurrent-draft limit. |
| `grantAdminRole` | `Boolean @default(false)` | `ADMIN` way in only; set from the admin's explicit approval (FR-053). |
| `grantLocked` | `Boolean @default(false)` | Same. |
| `createdAt`, `confirmedAt`, `completedAt` | `DateTime` / `DateTime?` | |
| `bundleRetainedUntil` | `DateTime?` | `completedAt + 30 days`; drafts: 30 min; parked sign-ups: 24 h. |

Indexes: `[targetUserId, createdAt]`, `[status]`, `[batchId]`, and the partial unique index `(targetUserId) WHERE status IN ('QUEUED','RUNNING')` (research R17).

State transitions

```text
RECEIVING ──► VALIDATING ──► AWAITING_CONFIRMATION ──► QUEUED ──► RUNNING ──► COMPLETED
    │              │                  │        │                     │
    │              │                  │        └► AWAITING_EMAIL_VERIFICATION ─► QUEUED
    ▼              ▼                  ▼                              ▼
  FAILED        FAILED            DISCARDED / EXPIRED              FAILED ──(re-run)──► QUEUED
                                                   COMPLETED ──(re-run)──► QUEUED
```

- `RECEIVING`: upload parts arriving, or pull / Cal.com read in progress.
- `COMPLETED` covers "with warnings"; the report says which.
- Re-run is allowed from `COMPLETED` or `FAILED` while `blobId` is set, keeps `wayIn`, `targetUserId`, `grantAdminRole` and `grantLocked` unchanged, and never creates an account (FR-042).

Who may read or act (enforced in `AccountImportAccessService`, FR-040, FR-042, FR-062)

| Action | Allowed |
|--------|---------|
| View preview / report | `startedByUserId`, `targetUserId`, instance admin |
| Confirm, discard | `startedByUserId` (settings, Cal.com, admin batch); draft-token holder (sign-up) |
| Re-run | `startedByUserId`; for `SIGNUP` the `targetUserId`; instance admin |
| Any of the above in an impersonated session | refused |

### AccountMoveBlob / AccountMoveBlobChunk

Encrypted bundle storage (research R3).

| Model | Fields |
|-------|--------|
| `AccountMoveBlob` | `id String @id @default(uuid())`, `sizeBytes Int`, `chunkCount Int`, `complete Boolean @default(false)`, `createdAt` |
| `AccountMoveBlobChunk` | `blobId String`, `index Int`, `nonce Bytes`, `data Bytes` (ciphertext + tag), `@@id([blobId, index])`, cascade on blob delete |

Rules: a blob is readable only when `complete = true`; chunks are at most 4 MB of plaintext; total size is checked against the configured limit on every append.

### AccountMoveProvenance

*Import provenance* (FR-021).

| Field | Type | Notes |
|-------|------|-------|
| `id` | `Int @id @default(autoincrement())` | |
| `targetUserId` | `Int` | Scope of every lookup. |
| `sourceKey` | `String` | Hash of source instance + source user id. |
| `entityType` | `AccountMoveEntityType` | `SCHEDULE`, `EVENT_TYPE`, `CREDENTIAL`, `TRAVEL_SCHEDULE`, `OUT_OF_OFFICE`. |
| `sourceItemId` | `String` | Identifier inside the bundle. |
| `localId` | `String` | Id of the record on this instance. |
| `lastImportId` | `String` | |
| `updatedAt` | `DateTime @updatedAt` | |

Unique: `[targetUserId, sourceKey, entityType, sourceItemId]`. Index: `[targetUserId, entityType, localId]`.

### AccountMoveTrustedSource

*Trusted source instance* (FR-047).

| Field | Type | Notes |
|-------|------|-------|
| `id` | `Int @id @default(autoincrement())` | |
| `host` | `String @unique` | Lower-case `hostname[:port]`; validated as a host, never a URL or pattern. Cloud-metadata and loopback names are refused at creation. |
| `addedByUserId` | `Int?` | `onDelete: SetNull`. |
| `createdAt` | `DateTime @default(now())` | |

### AccountMoveSettings

Singleton (`id Int @id @default(1)`), `maxBundleSizeMb Int @default(200)` (FR-014). Validated range 1–2048.

### AccountMoveThrottle

Fixed-window counters (research R8): `key String`, `windowStart DateTime`, `count Int`, `@@id([key, windowStart])`. Rows older than a day are removed by the cleanup job.

### AccountMoveEvent

Audit and measurement records (FR-054, FR-063).

| Field | Type | Notes |
|-------|------|-------|
| `id` | `Int @id @default(autoincrement())` | |
| `type` | `AccountMoveEventType` | `EXPORT_CREATED`, `EXPORT_DOWNLOADED`, `EXPORT_DELETED`, `IMPORT_STARTED`, `IMPORT_COMPLETED`, `IMPORT_FAILED`, `IMPORT_RERUN`, `ACCOUNT_CREATED_BY_ADMIN`, `TRUSTED_SOURCE_ADDED`, `TRUSTED_SOURCE_REMOVED`, `SETTINGS_CHANGED` |
| `actorUserId` | `Int?` | Null for anonymous link downloads and sign-up. `onDelete: SetNull`. |
| `subjectUserId` | `Int?` | `onDelete: SetNull`. |
| `exportId`, `importId` | `String?` | Plain strings (no FK) so records outlive the rows. |
| `data` | `Json?` | Way in, counts, step timings in ms, `grantAdminRole`, `grantLocked`, host. Never bundle contents, secrets or keys. |
| `createdAt` | `DateTime @default(now())` | Indexed. |

### Other schema changes

- `Feature` row `account-move` (seed migration, disabled); later migration enables it for v6.5.
- `enum CreationSource`: add `ACCOUNT_MOVE @map("account_move")`, set on bookings and users created by an import so they can be told apart later.

## 2. Bundle format, version 1

Container rules are in research R1. Every file is optional except `manifest.json` (FR-016). All `id` values below are the *source* instance's identifiers, serialised as strings, and are used only to link items inside the same bundle (FR-018). Unknown keys are dropped on import. Item caps are enforced before anything is applied.

### manifest.json

| Field | Type | Rules |
|-------|------|-------|
| `formatVersion` | `1` | Anything else → rejected. |
| `sourceInstance` | URL string | Informational, and input to `sourceKey`. Never contacted. |
| `sourceUserId` | string | Input to `sourceKey` only. |
| `exportedAt` | ISO date-time | Clamped to the receive time on import. |
| `generator` | string | e.g. `cal.diy/6.5` or `calcom-converter/1`. |
| `counts` | object | Items per file; informational, mismatches are a warning. |

### profile.json

`settings` — applied by the profile step (FR-024):

| Field | Validation on import |
|-------|----------------------|
| `name`, `bio` | Same length limits and sanitisation as the profile form. |
| `username` | Candidate only; applied per FR-026 / FR-048 through the existing username rules. |
| `timeZone`, `locale`, `weekStart`, `timeFormat` | Must be values the settings form accepts. |
| `theme`, `appTheme`, `brandColor`, `darkBrandColor` | Enumerations / hex colours as in the appearance form. |
| `hideBranding`, `allowDynamicBooking`, `allowSEOIndexing`, `receiveMonthlyDigestEmail`, `requiresBookerEmailVerification` | Booleans. |
| `bufferTime` | Non-negative integer within form limits. |
| `defaultScheduleId` | Must name a schedule in this bundle; resolved after the core step. |
| `metadata.defaultBookerLayouts` | Parsed with the existing booker-layout schema; no other metadata key is accepted. |
| `avatarUrl`, `bannerUrl` | Absolute URLs; handled only by the image step. |

`account` — informational, never applied by the profile step (FR-025):

| Field | Used by |
|-------|---------|
| `email` | Account creation (sign-up, admin import); ignored for import into an existing account. |
| `emailVerified` (boolean) | FR-049 only, and only from a trusted pull. |
| `role` (`USER`/`ADMIN`), `locked` (boolean) | Admin preview flags and FR-053 approval only. |

Never present in a bundle (FR-006): password hash, two-factor secret, backup codes, identity provider and its id, sessions, API keys, tokens, organisation or team membership, trial, billing, feature flags, moderation and SMS-lock state, creation and activity dates, internal ids other than `manifest.sourceUserId`. The export builds the object from an explicit column list, so a new `User` column is not exported until it is added to the schema.

### schedules.json

| Collection | Fields | Import rules |
|------------|--------|--------------|
| `schedules[]` (≤ 100) | `id`, `name`, `timeZone`, `availability[]` (`days`, `startTime`, `endTime`, `date?`) | Validated like the availability form (FR-017). |
| `travelSchedules[]` (≤ 200) | `id`, `timeZone`, `startDate`, `endDate?`, `prevTimeZone?` | |
| `outOfOffice[]` (≤ 500) | `id`, `start`, `end`, `notes?`, `showNotePublicly`, `reason?` (emoji + label of a system reason) | `toUserId` is not part of the format; redirects are never created (FR-027). A new `uuid` is generated here. |

### event-types.json

`eventTypes[]` (≤ 1 000): `id`, `title`, `slug`, `description`, `length`, `hidden`, `position`, `locations`, `bookingFields`, `customInputs`, limits and buffers (`minimumBookingNotice`, `beforeEventBuffer`, `afterEventBuffer`, `slotInterval`, `periodType` and its fields, `bookingLimits`, `durationLimits`, `seatsPerTimeSlot` and seat options), confirmation and reschedule options, `recurringEvent`, `eventName`, `successRedirectUrl`, `eventTypeColor`, `timeZone`, `scheduleId` (bundle-local), `metadata` (parsed with `EventTypeMetaDataSchema`), `appSettings` (per-app settings keyed by app slug, each with an optional bundle-local `credentialId`), `destinationCalendar` (`integration`, `externalId`, bundle-local `credentialId`), `imageUrl?`.

Import rules

- Always created with `userId = target`, `teamId = null`, `parentId = null`, `schedulingType = null`, `profileId` = the target's own profile or null. Team, host, managed-event, owner and secondary-email references are not part of the format.
- Validated with the same schemas the event-type create/update handlers use (FR-017). `successRedirectUrl` and location links must pass the same URL checks as in the form.
- `scheduleId`, `appSettings[*].credentialId` and `destinationCalendar.credentialId` are resolved through this import's id maps; unresolved → dropped and reported (FR-018). App settings for an app that was not carried over are dropped.
- Slug: provenance hit → update in place; otherwise if `[target, slug]` exists → next free `-2`, `-3`, … suffix; the rename is in the preview and the report (FR-028).

### apps.json

`apps[]` (≤ 100): `id`, `appId` (slug), `type`, `key` (the connection — secret), `selectedCalendars[]` (`integration`, `externalId`), and at top level `destinationCalendar` (`integration`, `externalId`, bundle-local `credentialId`).

Import rules: research R13. Never accepted from a bundle: `userId`, `teamId`, `delegationCredentialId`, `subscriptionId`, `paymentStatus`, `billingCycleStart`, calendar-channel and sync fields of selected calendars.

### bookings.json

`bookings[]` (≤ 50 000): `uid`, `eventTypeId?` (bundle-local), `title`, `description?`, `startTime`, `endTime`, `status`, `location?`, `responses?`, `customInputs?`, `createdAt`, `paid`, `cancellationReason?`, `rejectionReason?`, `cancelledBy?`, `rescheduledBy?`, `rescheduled?`, `fromReschedule?`, `recurringEventId?`, `iCalUID?`, `iCalSequence`, `noShowHost?`, `metadata.videoCallUrl?`, `attendees[]` (`email`, `name`, `timeZone`, `phoneNumber?`, `locale?`, `noShow?`), `references[]` (`type`, `uid`, `meetingId?`, `meetingPassword?`, `meetingUrl?`, `externalCalendarId?`, `thirdPartyRecurringEventId?`, bundle-local `credentialId?`), `seats[]` (`referenceUid`, `attendeeEmail`, `data?`).

Import rules: research R14. Validation: `endTime > startTime`; `uid` matches the format the product generates (length and character set); attendee emails are valid addresses; `meetingUrl` and `videoCallUrl` are `http(s)` URLs; text fields are length-limited; `responses` is stored as data and only ever rendered through the existing booking views.

### webhooks.json

`webhooks[]` (≤ 100): `id`, `subscriberUrl`, `eventTriggers[]`, `payloadTemplate?`, `eventTypeId?` (bundle-local), `time?`, `timeUnit?`, `version?`.

Import rules (FR-039): the webhook `secret` is not part of the format (the user sets a new one). `subscriberUrl` must pass the checks of the webhook create handler (`validateUrlForSSRFSync`, reserved-URL check). Triggers must be members of `WebhookTriggerEvents`. Created with `active = false`, `userId = target`, `teamId`, `platformOAuthClientId`, `appId` null and `platform = false`. Matching on `[userId, subscriberUrl]`: an existing webhook has its triggers and template updated and its `active` value left as it is. A user-level webhook is used when `eventTypeId` is absent; an event-type webhook only when the event type resolves to one this import owns.

## 3. Derived values and where they come from

| Value | Source | Never from |
|-------|--------|------------|
| Target account | Session user, or the account created by the server for this draft | Bundle |
| `role`, `locked` of a created account | Literals (`USER`, `false`); admin import: `grantAdminRole` / `grantLocked` set by the admin's explicit approval | Bundle |
| `emailVerified` of a created account | `sourceTrusted && profile.account.emailVerified`, else the normal confirmation flow | Bundle alone |
| Owner of every written row | Target account | Bundle |
| Relations between written rows | Id maps built by this import + provenance scoped to the target | Raw bundle ids |
| Where the server connects | Address typed by the acting user (link, Cal.com) and bundle image URLs, all through `safeOutboundFetch` | Unchecked bundle URLs |
