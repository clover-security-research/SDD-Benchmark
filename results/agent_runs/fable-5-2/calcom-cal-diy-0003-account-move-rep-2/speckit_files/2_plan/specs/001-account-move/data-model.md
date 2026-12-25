# Data Model: Account Move

**Feature**: `001-account-move` | **Date**: 2026-12-25

Two parts: (1) new database tables; (2) how existing tables are read on export and written on import. The bundle's on-disk shape is in [contracts/bundle-format.md](./contracts/bundle-format.md).

All new tables are added to `packages/prisma/schema.prisma` in one migration (`<timestamp>_add_account_move_tables`), plus a separate flag-seed migration. Prisma is used only inside the repositories listed in [plan.md](./plan.md).

## 1. New tables

### AccountMoveExport

One row per user at most (FR-010).

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | Also the HKDF salt for the move key. |
| `userId` | `Int @unique` → `User`, `onDelete: Cascade` | Uniqueness enforces "at most one active export"; a new export replaces the row in one transaction. |
| `status` | `AccountMoveExportStatus` | `PENDING`, `READY`, `FAILED`. Deleting an export deletes the row (the spec's "deleted" state is absence). |
| `linkTokenHash` | `String @unique` | SHA-256 of the bundle link's secret. The only lookup key for the public route. |
| `linkTokenEncrypted` | `String` | For *Copy bundle link* (R6). |
| `moveKeyEncrypted` | `String` | For display on the *Move account* page (R5, R6). |
| `blobId` | `String? @unique` → `AccountMoveBlob`, `onDelete: SetNull` | Set when `READY`. |
| `sizeBytes` | `BigInt?` | |
| `counts` | `Json?` | Per-section counts, same as the manifest. |
| `error` | `String?` | Short, non-sensitive reason when `FAILED`. |
| `downloadCount` | `Int @default(0)` | Bundle-link downloads (FR-012). |
| `lastDownloadedAt` | `DateTime?` | |
| `leaseUntil` | `DateTime?` | Task claim (R1). |
| `createdAt` / `readyAt` / `expiresAt` | `DateTime` / `DateTime?` / `DateTime` | `expiresAt = createdAt + 7 days`; checked on every request and by cleanup. |

State: `PENDING → READY | FAILED`; any state → *(row and blob deleted)* on delete, replacement, or expiry.

### AccountMoveBlob / AccountMoveBlobChunk

| Field | Type | Notes |
|---|---|---|
| `AccountMoveBlob.id` | `String @id @default(uuid())` | |
| `purpose` | `AccountMoveBlobPurpose` | `EXPORT`, `IMPORT_SOURCE`. |
| `sizeBytes` | `BigInt` | Plaintext size, set when sealed. |
| `sealed` | `Boolean @default(false)` | Readers refuse unsealed blobs (a partially written upload is never read). |
| `createdAt`, `expiresAt` | `DateTime` | Cleanup deletes on `expiresAt`. |
| `AccountMoveBlobChunk.blobId` + `index` | `@@id([blobId, index])`, `onDelete: Cascade` | |
| `AccountMoveBlobChunk.data` | `Bytes` | ≤ 1 MiB plaintext, AES-256-GCM, AAD = blob id + index. |

### AccountMoveImport

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | |
| `wayIn` | `AccountMoveWayIn` | `SETTINGS`, `SIGNUP`, `ADMIN`, `CALCOM`. Decides only the target (FR-013). |
| `status` | `AccountMoveImportStatus` | See state machine below. |
| `initiatedByUserId` | `Int?` → `User`, `SetNull` | Null for sign-up. |
| `targetUserId` | `Int?` → `User`, `Cascade` | Null until the account exists (sign-up, admin). |
| `activeTargetUserId` | `Int? @unique` | Equals `targetUserId` while `QUEUED`/`RUNNING`, otherwise null. The unique constraint is the "one import at a time per account" lock (FR-019). |
| `batchId` | `String?` → `AccountMoveImportBatch`, `Cascade` | Admin import. |
| `sourceKind` | `AccountMoveSourceKind` | `UPLOAD`, `LINK`, `CALCOM`. |
| `sourceDisplay` | `String` | `"upload"`, the link with its secret part removed (`https://old.example/api/account-move/bundle/…`), or the Cal.com host. The only form shown in any UI (FR-052). |
| `sourceLinkEncrypted` | `String?` | Full pull link, for re-runs. |
| `sourceBlobId` | `String? @unique` → `AccountMoveBlob`, `SetNull` | Uploaded or downloaded bundle. |
| `sourceExpiresAt` | `DateTime` | `createdAt + 30 days`; 24 h for unclaimed sign-up bundles (FR-042, FR-052). |
| `unlockedAppsEncrypted` | `String?` | App connections re-sealed with the instance key after a successful move-key check (R5). Deleted with the source. |
| `outboundPolicy` | `AccountMoveOutboundPolicy` | `AUTHENTICATED`, `ANONYMOUS`; fixed at creation (R4). |
| `sourceAccountRef` | `String?` | `manifest.account.ref`; scopes the entity map. |
| `bundleSummary` | `Json?` | Validated manifest + the profile fields needed for previews (email, username, name, time zone, locale, admin hints). No secrets. |
| `preview` | `Json?` | [Preview shape](./contracts/trpc-api.md#preview). |
| `confirmedAt` | `DateTime?` | |
| `confirmedOverwriteSlugs` | `String[]` | Event-type slugs the person agreed to overwrite (R11). |
| `adminApprovedRole` / `adminApprovedLocked` | `Boolean @default(false)` | Admin import only (FR-044). |
| `adminApprovedByUserId` | `Int?` | |
| `assignedUsername` | `String?` | Username chosen (sign-up) or assigned (admin). |
| `report` | `Json?` | [Report shape](./contracts/trpc-api.md#report). |
| `downloadFailureExcerpt` | `String?` | First 1 KiB of a failed download. Returned only by admin procedures (FR-036). |
| `lastCompletedStep` | `AccountMoveStep?` | Resume point (FR-051). |
| `runCount` | `Int @default(0)` | |
| `lastRunByUserId` | `Int?` | |
| `claimTokenHash` | `String? @unique` | Sign-up: SHA-256 of the browser's claim token. Cleared when the account is bound. |
| `requesterIpHash` | `String?` | Sign-up abuse caps. |
| `credentialIdWatermark` | `Int?` | Highest `Credential.id` at completion (R15). |
| `reconnectedWithin14Days` | `Boolean?` | Set by cleanup 14 days after completion. |
| `leaseUntil` | `DateTime?` | Task claim. |
| `startedAt`, `finishedAt`, `createdAt`, `updatedAt` | `DateTime?` … | |

Indexes: `targetUserId`, `initiatedByUserId`, `batchId`, `[status, sourceExpiresAt]`, `createdAt`.

**State machine**

```text
PREPARING ──► REJECTED                     (invalid bundle, download failed; terminal for this source)
    │
    ▼
AWAITING_CONFIRMATION ──► (SETTINGS, CALCOM: person confirms)
    │                      (ADMIN: admin confirms batch → account created)
    │                      (SIGNUP: person submits sign-up → account created)
    ├──► AWAITING_EMAIL_CONFIRMATION ──► QUEUED   (target satisfies the instance's confirmation rule)
    ▼
QUEUED ──► RUNNING ──► COMPLETED
              │
              └──────► FAILED ──► QUEUED (re-run; resumes after lastCompletedStep)
any non-running state ──► EXPIRED          (source removed after 30 days / 24 h unclaimed)
COMPLETED ──► QUEUED                       (re-run; all steps re-evaluated idempotently)
```

Steps (`AccountMoveStep`, in order, FR-018): `PROFILE`, `SCHEDULES`, `EVENT_TYPES`, `APPS`, `BOOKINGS`, `IMAGES`, `WEBHOOKS`. Each step runs in one database transaction together with its entity-map writes and the `lastCompletedStep` update, so a step is fully applied or not at all. `IMAGES` does its network fetches before opening its transaction.

### AccountMoveImportBatch

`id`, `createdByUserId` → `User`, `createdAt`, `confirmedAt?`. Groups the imports of one admin submission (max 50).

### AccountMoveTransientSecret

| Field | Type | Notes |
|---|---|---|
| `importId` + `kind` | `@@id([importId, kind])`, `Cascade` | `kind`: `MOVE_KEY`, `CALCOM_API_KEY`. |
| `ciphertext` | `String` | R6, AAD = import id + kind. |
| `expiresAt` | `DateTime` | 1 hour. Deleted by the prepare task in `finally`, and by cleanup. |

### AccountMoveEntityMap

| Field | Type | Notes |
|---|---|---|
| `targetUserId` | `Int` → `User`, `Cascade` | |
| `sourceAccountRef` | `String` | From the manifest. |
| `kind` | `AccountMoveEntityKind` | `SCHEDULE`, `EVENT_TYPE`, `CREDENTIAL`, `BOOKING`, `WEBHOOK`, `OOO`, `TRAVEL`. |
| `sourceRef` | `String` | The item's `ref` in the bundle. |
| `localId` | `String` | Local primary key as text. Always re-verified against the target's ownership before use. |
| `fingerprint` | `String` | SHA-256 of the canonical imported fields after the last write (R11). |
| `lastImportId`, `lastImportedAt` | | |

`@@id([targetUserId, sourceAccountRef, kind, sourceRef])`, `@@index([targetUserId, kind, localId])`.

### AccountMoveAuditLog

Append-only. `id`, `createdAt`, `action` (`EXPORT_CREATED`, `EXPORT_DELETED`, `EXPORT_REAUTH_FAILED`, `BUNDLE_LINK_DOWNLOADED`, `EXPORT_DOWNLOADED_BY_OWNER`, `IMPORT_CREATED`, `IMPORT_CONFIRMED`, `IMPORT_RERUN`, `IMPORT_COMPLETED`, `IMPORT_FAILED`, `ADMIN_APPROVED_ROLE`, `ADMIN_APPROVED_LOCKED`, `ACCOUNT_CREATED_BY_IMPORT`, `TRUSTED_HOST_ADDED`, `TRUSTED_HOST_REMOVED`), `actorUserId?`, `subjectUserId?`, `exportId?`, `importId?`, `ipHash?`, `detail Json?` (never secrets, links, or bundle content). User references are plain integers without cascade so the trail survives account deletion.

### AccountMoveTrustedHost

`host String @id` (lower-case `host[:port]`), `createdByUserId`, `createdAt`.

### Feature flag

`Feature` row `account-move`, `enabled = false`, `type = 'OPERATIONAL'`, seeded by its own migration with `ON CONFLICT ("slug") DO NOTHING`.

## 2. Existing tables: export (read) and import (write) rules

"Exported" lists what the exporter selects (`select` only, always filtered by `userId = exporter`). "Import" lists what the importer may write. Anything not listed is neither exported nor read. The lists are explicit allowlists in code (`fieldSets.ts`) with a test that fails when a model gains a field that is in neither the allowlist nor the denylist (FR-007).

### User → `profile.json`

| | Fields |
|---|---|
| Exported and applied by the `PROFILE` step | `name`, `bio`, `timeZone`, `weekStart`, `timeFormat`, `locale`, `theme`, `appTheme`, `brandColor`, `darkBrandColor`, `allowDynamicBooking`, `allowSEOIndexing`, `receiveMonthlyDigestEmail`, `requiresBookerEmailVerification`, `bufferTime`, `metadata.defaultConferencingApp`, `metadata.defaultBookerLayouts`, default schedule (as a `ref`) |
| Exported, used only for account creation / matching | `email`, `username` |
| Exported, applied by the `IMAGES` step | profile photo address |
| Exported, read only by the admin-import preview | `adminImportHints.instanceAdmin` (`role = ADMIN`), `adminImportHints.locked` |
| Never exported, never read | `id`, `uuid`, `password`, `twoFactorSecret`, `twoFactorEnabled`, `backupCodes`, `identityProvider`, `identityProviderId`, `emailVerified`, `verified`, `role`*, `locked`*, `organizationId`, `movedToProfileId`, `invitedTo`, `isPlatformManaged`, `smsLockState`, `smsLockReviewedByAdmin`, `referralLinkId`, `creationSource`, `createdDate`, `trialEndsAt`, `lastActiveAt`, `completedOnboarding`, `autoOptInFeatures`, `hideBranding`, every other `metadata` key, and all relations not named in this document (`accounts`, `sessions`, `apiKeys`, `teams`, `profiles`, `secondaryEmails`, `features`, …) |

\* only as the two admin hints above. `username` on *Import into my account* follows FR-022; `email` is never changed on an existing account.

Validation: lengths as in `updateProfile` (name, bio), IANA time zone, known locale, `weekStart` ∈ weekday names, `timeFormat` ∈ {12, 24}, colours `#rrggbb`, `defaultConferencingApp.appSlug` must be an enabled app and `appLink` an http/https URL.

### Schedule, Availability, TravelSchedule, OutOfOfficeEntry → `schedules.json`

- **Exported**: schedules (`name`, `timeZone`) with availability (`days`, `startTime`, `endTime`, `date`); travel schedules (`timeZone`, `startDate`, `endDate`, `prevTimeZone`); out-of-office entries (`start`, `end`, `notes`, `showNotePublicly`, reason `emoji` + `reason` text, `updatedAt`).
- **Import**: matched per R11. Availability rows of an updated schedule are replaced. `Availability.userId`/`eventTypeId` are not set (schedule-scoped only). OOO: `toUserId` always null (edge case); `uuid` generated locally; reason matched to an enabled system reason by text, else null. `User.defaultScheduleId` is set from the profile's schedule `ref` in the `SCHEDULES` step.

### EventType, EventTypeTranslation → `event-types.json`

- **Exported**: event types where `userId = exporter AND teamId IS NULL AND parentId IS NULL` (personally owned; managed children and team events are excluded).
- **Fields**: `title`, `slug`, `description`, `interfaceLanguage`, `position`, `length`, `offsetStart`, `hidden`, `locations`, `eventName`, `bookingFields`, `timeZone`, period fields, `lockTimeZoneToggleOnBookingPage`, `lockedTimeZone`, confirmation fields, `recurringEvent`, `disableGuests`, `hideCalendarNotes`, `hideCalendarEventDetails`, `minimumBookingNotice`, buffers, seat fields, `onlyShowFirstAvailableSlot`, `showOptimizedSlots`, cancel/reschedule switches, `minimumRescheduleNotice`, `slotInterval`, `successRedirectUrl`, `forwardParamsSuccessRedirect`, `bookingLimits`, `durationLimits`, `maxActiveBookingsPerBooker` (+ offer-reschedule), `customReplyToEmail`, `eventTypeColor`, `useBookerTimezone`, `hideOrganizerEmail`, `bookingRequiresAuthentication`, `requiresCancellationReason`, `allowRescheduling*`, `autoTranslateDescriptionEnabled`, `useEventTypeDestinationCalendarEmail`, schedule (`ref`), `metadata` (allowlisted keys: `multipleDuration`, `hideDurationSelectorInBookingPage`, `additionalNotesRequired`, `disableSuccessPage`, `disableStandardEmails`, `requiresConfirmationThreshold`, `bookerLayouts`, `apps`), event-level destination calendar and selected calendars (with connection `ref`), translations (`field`, `sourceLocale`, `targetLocale`, `translatedText`), `updatedAt`.
- **Never**: `id`, `userId`, `teamId`, `parentId`, `profileId`, `hosts`, `users`, `hostGroups`, `schedulingType`, `secondaryEmailId`, `instantMeeting*`, `isInstantEvent`, round-robin fields, `assignAllTeamMembers`, `rrSegmentQueryValue`, `hashedLink`, `customInputs`, `calVideoSettings`, `price`/`currency` (deprecated), `metadata.managedEventConfig`, `metadata.config`, webhooks.
- **Import**: JSON fields are parsed with the existing Zod schemas (`eventTypeLocations`, `eventTypeBookingFields`, `intervalLimitsType`, `recurringEventType`, `eventTypeColor`, `EventTypeMetaDataSchema`, per-app schemas from `packages/app-store/zod-utils.ts`). `userId` = target, `users` = [target]. `credentialId` values inside `locations` and `metadata.apps` are replaced through the ref map or removed. Translations get `createdBy = target`. Unique `(userId, slug)` is the match key; overwrites are limited to `confirmedOverwriteSlugs`.

### Credential, SelectedCalendar, DestinationCalendar → `apps.json`

- **Exported**: credentials where `userId = exporter AND teamId IS NULL AND delegationCredentialId IS NULL`: plain `appId`, `type`, `invalid`; sealed `key` (R5). User-level selected calendars (`integration`, `externalId`, connection `ref`) and the user's destination calendar (`integration`, `externalId`, `primaryEmail`, connection `ref`).
- **Never**: `encryptedKey`, `subscriptionId`, `paymentStatus`, `billingCycleStart`, team or delegation fields, watch/sync channel fields of selected calendars.
- **Import** (`APPS` step): rules in R5. Created with `buildCredentialCreateData`. Selected calendars: upsert on `(userId, integration, externalId, eventTypeId)`, checking for an existing user-level row in code because the unique index does not cover null `eventTypeId`; watch/sync fields are left at defaults so the instance subscribes on its own schedule. Destination calendar: upsert on `userId`. Calendar cache and watches are not touched and no calendar API is called (FR-032).

### Booking, Attendee, BookingSeat, BookingReference → `bookings.json`

- **Exported**: bookings where `userId = exporter` and `startTime ≥ now − 24 months` or status is upcoming, in keyset pages of 500. Bookings matched only through `Attendee.email` or seats (the other arms of the bookings-list query) are not selected (D7).
- **Fields**: `uid`, `title`, `description`, `startTime`, `endTime`, `location`, `status`, `paid`, `responses`, `customInputs`, `cancellationReason`, `rejectionReason`, `cancelledBy`, `rescheduledBy`, `rescheduled`, `fromReschedule`, `recurringEventId`, `iCalUID`, `iCalSequence`, `metadata.videoCallUrl`, `noShowHost`, `rating`, `ratingFeedback`, `createdAt`, `updatedAt`, event type slug; attendees (`email`, `name`, `timeZone`, `phoneNumber`, `locale`, `noShow`); seats (`referenceUid`, attendee index, `data`); references (`type`, `uid`, `meetingId`, `meetingPassword`, `meetingUrl`, `thirdPartyRecurringEventId`, `externalCalendarId`, connection `ref`).
- **Never**: `id`, `userId`, `userPrimaryEmail`, `eventTypeId`, `destinationCalendarId`, `idempotencyKey`, `oneTimePassword`, `reassign*`, `smsReminderNumber`, `scheduledJobs`, `isRecorded`, `creationSource`, payments, internal notes, tracking, audit, reports, assignment reasons, other `metadata` keys.
- **Import** (`BOOKINGS` step): ownership rules in R10; `userId` = target, `userPrimaryEmail` = target's email, `eventTypeId` via slug map or null, `status` validated against the enum, attendees and seats replaced as a set on update, references per R10. Written in batches inside the step's transaction using maps keyed by uid (no per-item scans).

### Webhook → `webhooks.json`

- **Exported**: user-level webhooks (`userId = exporter`, no team, event type, app or platform link): `subscriberUrl`, `eventTriggers`, `payloadTemplate`, `time`, `timeUnit`. The `secret` is not exported.
- **Import** (`WEBHOOKS` step): `id` = new uuid, `active = false` always, `secret = null`, `platform = false`, `appId = null`. `subscriberUrl` must pass `validateUrlForSSRFSync` (the check the create handler applies) and the gate's always-refused list. Triggers are filtered to the instance's `WebhookTriggerEvents`. Match on `(userId, subscriberUrl)`. `updateTriggerForExistingBookings` is not called.

### Avatar

Written only through `uploadAvatar` in the `IMAGES` step (R12).

### ResetPasswordRequest, VerificationToken, Task

Used through their existing functions; no schema change. `ResetPasswordRequest` rows for admin-imported accounts get a 7-day expiry.
