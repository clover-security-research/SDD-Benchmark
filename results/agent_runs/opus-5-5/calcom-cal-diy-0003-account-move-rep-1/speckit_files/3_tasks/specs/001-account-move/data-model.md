# Data Model: Account Move

**Feature**: `001-account-move` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new persistence lives in `packages/prisma/schema.prisma`, delivered in one migration (`add_account_move`) plus a flag seed migration. Only repositories in `packages/features/account-move/repositories/` touch these models. The bundle's own structure is in [contracts/bundle-format.md](./contracts/bundle-format.md).

## Enums

| Enum | Values | Notes |
|------|--------|-------|
| `AccountExportStatus` | `PENDING`, `BUILDING`, `READY`, `FAILED`, `DELETED`, `REPLACED`, `EXPIRED` | Only `READY` serves downloads. "Active" means `PENDING`, `BUILDING` or `READY`. |
| `AccountImportWayIn` | `SETTINGS`, `SIGNUP`, `ADMIN`, `CALCOM` | Spec "way in". |
| `AccountImportSourceType` | `UPLOAD`, `LINK`, `CALCOM` | |
| `AccountImportStatus` | `DRAFT`, `ANALYZING`, `PREVIEW_READY`, `ANALYSIS_FAILED`, `QUEUED`, `RUNNING`, `COMPLETED`, `COMPLETED_WITH_WARNINGS`, `FAILED`, `SKIPPED`, `ABANDONED` | `SKIPPED` is used for admin-batch bundles that are skipped (e.g. the email exists). |
| `AccountImportStepName` | `PROFILE`, `SCHEDULES`, `EVENT_TYPES`, `APPS`, `BOOKINGS`, `IMAGES`, `WEBHOOKS` | Execution order is fixed (research R8). |
| `AccountImportStepStatus` | `PENDING`, `RUNNING`, `SUCCEEDED`, `FAILED` | |
| `AccountImportEntity` | `SCHEDULE`, `AVAILABILITY`, `TRAVEL_SCHEDULE`, `OUT_OF_OFFICE`, `EVENT_TYPE`, `CREDENTIAL`, `SELECTED_CALENDAR`, `DESTINATION_CALENDAR`, `WEBHOOK` | Id-map entity kinds. |
| `AccountMoveFilePurpose` | `EXPORT`, `IMPORT_UPLOAD`, `IMPORT_PULLED`, `IMPORT_CALCOM` | |

## Entities

### AccountExport — *Account export* + *Bundle link* + *Move code*

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int PK | |
| `uid` | String `@unique` (cuid) | Public id used in the link path. Not secret. |
| `userId` | Int → `User` (cascade) | The owner. Every export procedure filters by `ctx.user.id`. |
| `status` | `AccountExportStatus` | See the state machine below. |
| `fileId` | String? → `AccountMoveFile` (`onDelete: SetNull`) | Set when the export is `READY`. |
| `sizeBytes` | Int? | |
| `linkTokenHash` | String? | `sha256(token)` hex. Used for every comparison. |
| `linkTokenEncrypted` | String? | The token, encrypted with the instance key, so the owner can copy the link again (see note). |
| `moveCodeEncrypted` | String? | `symmetricEncrypt(moveCode, CALENDSO_ENCRYPTION_KEY)`. Revealed only to the owner (`export.revealMoveCode`). Nulled on delete, replace or expiry. |
| `bundleCryptoSalt` | String? | Base64 scrypt salt (also written into the manifest). |
| `failureCode` | String? | `ErrorCode` value. Never contains raw errors. |
| `createdAt` / `readyAt` / `expiresAt` | DateTime | `expiresAt = createdAt + 7 days`. |
| `deletedAt` | DateTime? | |

Indexes and constraints:
- Partial unique index `account_export_one_active_per_user ON (userId) WHERE status IN ('PENDING','BUILDING','READY')` (FR-007), created with raw SQL in the migration.
- `@@index([status, expiresAt])` for the cleanup task.

**Link token display**: the bundle link holds a bearer token, but the owner must be able to copy it again. So the token itself is also stored, as `linkTokenEncrypted` (instance key), and returned only by the owner-scoped `export.get`. Comparisons always use `linkTokenHash`. Both fields are nulled when the export leaves `READY`.

### AccountExportDownload (FR-008)

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int PK | |
| `exportId` | Int → `AccountExport` (cascade) | |
| `via` | `"LINK" \| "OWNER"` (String) | |
| `ipAddress` | String | From `getIP(req)`. Shown only to the owner and deleted with the export. |
| `userAgent` | String? | Truncated to 200 characters. |
| `createdAt` | DateTime | |

### AccountMoveFile / AccountMoveFileChunk (research R3)

| Field | Type | Rules |
|-------|------|-------|
| `AccountMoveFile.id` | String PK (uuid) | |
| `purpose` | `AccountMoveFilePurpose` | |
| `ownerUserId` | Int? → `User` (cascade) | `null` for anonymous sign-up staging. |
| `sizeBytes` | Int | ≤ `ACCOUNT_MOVE_MAX_BUNDLE_BYTES`. |
| `sha256` | String | Computed while streaming. |
| `complete` | Boolean | False while the upload or write is still in progress. Incomplete files older than 1 h are purged. |
| `createdAt` / `expiresAt` | DateTime | Exports: 7 days. Imports: 30 days (FR-021). |
| `AccountMoveFileChunk.fileId` + `index` | composite PK | Cascade on file delete. |
| `AccountMoveFileChunk.data` | `Bytes` (`bytea`) | ≤ 4 MiB. |

### AccountImport — *Account import* + *Import report* (aggregate)

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int PK; `uid` String `@unique` | `uid` is used in URLs. |
| `wayIn` | `AccountImportWayIn` | |
| `sourceType` | `AccountImportSourceType` | |
| `targetUserId` | Int? → `User` (cascade) | `null` until the sign-up or admin account exists. |
| `startedById` | Int? → `User` (`SetNull`) | `null` for sign-up imports. For re-run permission, the created user is treated as the starter (R14). |
| `batchId` | String? | Groups an admin import action. |
| `fileId` | String? → `AccountMoveFile` (`SetNull`) | The stored upload, pulled or Cal.com-built bundle. Purged after 30 days. |
| `sourceUrlEncrypted` | String? | The bundle link, encrypted with the instance key. Purged after 30 days. |
| `sourceUrlMasked` | String? | e.g. `https://old.example.com/api/account-move/bundle/clx…/••••••` (D9). |
| `calcomBaseUrl` | String? | Not secret. Never holds the key. |
| `manifest` | Json? | Validated manifest summary (source instance, export time, counts, format version). |
| `sourceInstanceId` | String? | Normalised `manifest.sourceInstanceUrl` origin, used as the id-map key. |
| `sourceUserId` | String? | From the manifest. Used only as the id-map key, never as a target id. |
| `preview` | Json? | `ImportPreviewDto` (see the trpc contract). |
| `previewTokenHash` / `previewExpiresAt` | String? / DateTime? | Sign-up preview only (1 h). |
| `options` | Json | `{ applyApps: boolean, adminGrantAdmin?: boolean, adminLocked?: boolean, chosenUsername?: string }`. Validated by Zod. |
| `stagedSecretsEncrypted` | String? | App secrets re-encrypted with the instance key at confirm time (R6). Wiped after the APPS step succeeds or after 30 days. |
| `status` | `AccountImportStatus` | |
| `failureCode` | String? | |
| `diagnostics` | Json? | `FetchDiagnosticsDto` for acquisition failures (FR-034). |
| `rerunCount` | Int default 0 | Metric: share of imports re-run (FR-040). |
| `createdAt` / `confirmedAt` / `startedAt` / `finishedAt` / `purgeAt` | DateTime | `purgeAt = createdAt + 30 days`. |

Indexes:
- Partial unique `account_import_one_running_per_target ON (targetUserId) WHERE status IN ('QUEUED','RUNNING')` (FR-022)
- `@@index([startedById])`, `@@index([status])`, `@@index([batchId])`, `@@index([purgeAt])`

### AccountImportStep — per-step outcome (FR-012, report)

| Field | Type | Rules |
|-------|------|-------|
| `importId` + `name` | composite unique | One row per step, created as `PENDING` on confirm. |
| `status` | `AccountImportStepStatus` | Written in the same transaction as the step's data writes. |
| `attempt` | Int | Incremented on each run of the step. |
| `created` / `updated` / `skipped` | Int | Counts. |
| `report` | Json | `StepReportDto` with `warnings[]`, `conflicts[]` and `renamed[]` entries. Each entry is `{ code, entityRef, message? }`. Codes come from a closed list (contracts). |
| `startedAt` / `finishedAt` | DateTime? | Step duration metric. |

### AccountImportIdMap — idempotency (research R8)

| Field | Type | Rules |
|-------|------|-------|
| `targetUserId` | Int → `User` (cascade) | |
| `sourceInstanceId` | String | |
| `sourceUserId` | String | |
| `entity` | `AccountImportEntity` | |
| `sourceId` | String | The source-instance id, as a string. |
| `targetId` | String | The target-instance id. Before reusing it, the importer re-checks that the row still exists **and is owned by `targetUserId`**. If it doesn't, the map entry is dropped and the row is re-created. |

`@@unique([targetUserId, sourceInstanceId, sourceUserId, entity, sourceId])`

### AccountMoveTrustedSource — *Trusted move source* (FR-031, D5)

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int PK | |
| `host` | String | A lower-cased hostname or IP literal, with no scheme, path or wildcards. Validated with `ipaddr.js` or an RFC 1123 hostname regex. Metadata hosts and link-local addresses are rejected. |
| `port` | Int? | `null` means any port. |
| `note` | String? | ≤ 200 characters. |
| `createdById` | Int → `User` (`SetNull`) | |
| `createdAt` | DateTime | |

`@@unique([host, port])`. Managed only through `authedAdminProcedure`.

### Feature flag

The `Feature` row `account-move` (`OPERATIONAL`, `enabled = false`) is seeded by migration. `packages/features/flags/config.ts` gains `"account-move": boolean`.

## Existing models written by the import (target side)

All writes are scoped to `targetUserId`, and each step's mapping and ownership rules are below. Fields that are not listed are left at their defaults.

| Step | Models | Match / create rule | Ownership guard |
|------|--------|---------------------|-----------------|
| PROFILE | `User` | Update the target only. Apply the allowlist fields (R10). Self-service never changes `email`, `role`, `locked`, `emailVerified` or 2FA. The username is applied only if it is free in the target's namespace (`organizationId = null`); otherwise the field is kept and a warning is added (settings) or the alternative is used (sign-up and admin). | `where: { id: targetUserId }` |
| SCHEDULES | `Schedule`, `Availability` (incl. date overrides), `TravelSchedule`, `OutOfOfficeEntry` | Id-map. A matched schedule's availability rows are replaced. OOO entries get a new `uuid` when the bundle uuid is taken by someone else. `toUserId` and `reasonId` are not imported, because they reference other users or instance data; their absence is reported as a warning. `User.defaultScheduleId` is remapped. | Id-map target ownership re-check |
| EVENT_TYPES | `EventType`, `EventTypeTranslation`, per-event-type `Availability` | `(userId, slug)`. The update applies only the bundle's allowlisted event-type fields (contract). Team, parent, managed, `hosts`, `users`, workflows and webhooks-on-event-type are excluded. The schedule is remapped. `successRedirectUrl` goes through the `successRedirectUrl` zod check. Translations are upserted on `(eventTypeId, field, targetLocale)` with `createdBy = targetUserId`. | `userId = targetUserId` and `teamId = null` |
| APPS | `Credential`, `SelectedCalendar`, `DestinationCalendar` (user-level and event-type-level) | Id-map on the credential. Created only when `stagedSecretsEncrypted` holds that credential's secret and the `appId` is installed and enabled on this instance; otherwise the report gets `reconnect_needed` (`app_not_available` when the app is missing). `userId = targetUserId`, `teamId = null`, `delegationCredentialId = null`. Never touches other users' credentials (FR-026). Selected calendars are upserted on the existing unique key for `(userId, integration, externalId, …)`. | `userId = targetUserId` |
| BOOKINGS | `Booking`, `Attendee`, `BookingReference` | `uid` with the ownership rule (R8, D4). `userId = targetUserId`, `userPrimaryEmail = target email`. `eventTypeId` is remapped, or null with the warning `event_type_missing`. `destinationCalendarId` is remapped or null. `references[].credentialId` is remapped or null. `reassignById`, payment, seats, `scheduledJobs`, `instantMeetingToken` and routing data are not imported. `fromReschedule` and `recurringEventId` are kept as strings. | Skip when the existing `uid` has a different `userId` (including `null`) |
| IMAGES | `Avatar` → `User.avatarUrl` | Fetch (bundle `images/*` or an absolute URL) with `MoveFetchService` in the image context, verify the magic bytes, and store via the existing `uploadAvatar`. On failure the field is cleared and the warning `image_skipped` is recorded (FR-019). | Target id only |
| WEBHOOKS | `Webhook` | Id-map, falling back to the `(userId, subscriberUrl)` unique key. Always `active: false` (FR-017). The `subscriberUrl` must pass `validateUrlForSSRFSync` like any user-created webhook; otherwise it is skipped. `secret` is imported only inside the move-code-encrypted secrets (as for apps). Without the move code the webhook is created without a secret and a warning is recorded. `eventTypeId` is remapped. `platform*` and `appId` are excluded. | `userId = targetUserId` |

## State machines

### AccountExport

```text
(create) ──► PENDING ──task──► BUILDING ──ok──► READY ──7d──► EXPIRED
                │                  │              │
                │                  └──error──► FAILED
                └───────────── new export ─────► REPLACED   (from PENDING/BUILDING/READY; file deleted, token/code nulled)
                                    delete ────► DELETED    (from any active state; same cleanup)
```

The build task re-checks `status = BUILDING` before it flips the export to READY. A replaced or deleted export that finishes building later is discarded and its file deleted.

### AccountImport

```text
DRAFT ──analyse task──► ANALYZING ──ok──► PREVIEW_READY ──confirm──► QUEUED ──► RUNNING ──► COMPLETED
                             │                 │  (abandon / 24h) ──► ABANDONED          ├─► COMPLETED_WITH_WARNINGS
                             └──error──► ANALYSIS_FAILED (diagnostics)                    └─► FAILED ──rerun──► QUEUED
COMPLETED / COMPLETED_WITH_WARNINGS ──rerun (same bundle)──► QUEUED
Admin batch member: PREVIEW_READY ──email exists at confirm──► SKIPPED
```

A re-run resets every non-`SUCCEEDED` step to `PENDING` and resumes from the first one. For a full re-run of a completed import, all steps are reset; idempotency guarantees the same end state. If the stored file was purged (after 30 days), re-run returns `AccountMoveSourceExpired`, and the UI asks the user to upload or link again, which creates a new draft (US3-3). Cal.com re-runs always require the key (D13).

### AccountImportStep

`PENDING → RUNNING → SUCCEEDED | FAILED`. A `FAILED` step stops the run, and later steps stay `PENDING`. The import becomes `FAILED`.

## Validation rules (from requirements)

| Rule | Source | Where enforced |
|------|--------|----------------|
| Bundle size ≤ cap, expanded ≤ 4× cap, ≤ 10,000 entries, ≤ 100 MB per JSON section, ≤ 10 MB per image | FR-010, FR-011, edge cases | `BundleReader` (streaming counters), upload route, `MoveFetchService` |
| Entry names: only the defined paths (`manifest.json`, `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json`, `webhooks.json`, `images/<[a-z0-9-]{1,64}>.(png\|jpg\|jpeg\|gif\|webp)`). Names that are absolute, contain `..` or backslashes, or are duplicated reject the bundle. Unknown names are ignored with a warning. | Edge cases | `BundleReader` |
| `manifest.formatVersion === 1`. Otherwise `AccountMoveUnsupportedVersion`. | FR-011 | `BundleReader` |
| All sections are parsed with `.strip()` Zod schemas. String lengths and array sizes are bounded, and enums are closed. | FR-023 | `bundle/schema/*` |
| Profile allowlist only | FR-018, D1 | `profileAllowlist.ts` + PROFILE step |
| Booking ownership | FR-024, D4 | BOOKINGS step + integration test |
| Credentials only for the target | FR-026 | APPS step + integration test |
| Organizer-only bookings, ≤ 24 months back, own event types only, no team data | FR-003, D8 | `AccountMoveExportReadRepository` queries (`userId = owner`, `eventType.teamId = null` or no event type). SC-005 tests |
| Webhooks disabled | FR-017 | WEBHOOKS step |
| One active export per user, one running import per target | FR-007, FR-022 | Partial unique indexes + service checks |
| Token/link masking | FR-021, D9 | DTO mappers (`sourceUrlMasked` only) |
| Secrets never in logs or payloads | FR-036, FR-040 | Tasker payload schemas (ID-only), `redactAccountMove`, unit tests |

### Threat checklist (SC-007)

- A crafted profile sets `role: ADMIN`, `locked`, `emailVerified`, `identityProviderId` or `id`. These fields are not in the allowlist and are stripped.
- A crafted booking uid belongs to another user. It is skipped (`booking_owned_by_other`).
- A crafted credential `userId` or `teamId`, or a delegation id. These are ignored, and the target is always `targetUserId`.
- A crafted event type with `teamId`, `parentId` or `hosts`. These fields are stripped.
- A crafted `sourceUserId` or `sourceInstanceUrl` targets someone else's id-map. The map is keyed by `targetUserId`, and the ownership of each target row is re-checked.
- A pull link to `http://169.254.169.254`, `http://localhost`, or a DNS name that rebinds to `10.x`. Blocked before connecting, pinned, and re-checked on every redirect.
- A zip bomb, path traversal, duplicate entries or a huge entry count. Rejected while streaming.
- A pull or image response containing HTML or a script. Rejected by content type and magic bytes, and any excerpt is rendered as text only.
- A bundle link token guessed or brute-forced. The token is 256 bits, compared in constant time, rate limited, and every failure returns the same 404.
