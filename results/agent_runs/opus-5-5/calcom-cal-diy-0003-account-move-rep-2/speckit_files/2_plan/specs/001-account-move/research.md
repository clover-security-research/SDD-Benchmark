# Research: Account Move

**Feature**: 001-account-move | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions. Each unknown from the Technical Context was resolved by reading the codebase. The decisions below were then made and recorded here. Paths are repository-relative.

---

## R1. Bundle archive format and library

- **Decision**: The move bundle is a ZIP archive. It contains one JSON file per section: `manifest.json`, `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json` and `webhooks.json`. Bundles are written and read with **`fflate`**, added as a direct dependency of `packages/features`.
  - Reading uses fflate's streaming `Unzip`, so the packed size, unpacked size and entry count can be counted while decompressing.
  - Unknown entries are ignored.
  - Only the seven known file names are decompressed. Any other entry is skipped without being inflated.
- **Rationale**:
  - No app or package `package.json` in the repo depends on a zip or archive library directly. `fflate` is already in `yarn.lock` as a transitive dependency (0.4.8, 0.7.3, 0.8.2).
  - It is pure JS with no native code or dependencies, MIT licensed, and supports streaming in both directions.
  - ZIP opens on every OS, so the PRD's "edit by hand" case works.
  - JSON matches how the repo already stores structured data such as `EventType.locations` and `bookingFields`.
- **Approval**: CLAUDE.md says "ask first" before adding a dependency. Nobody could be asked, so this plan records the decision. The PR that introduces the dependency must call it out (see Delivery slices in plan.md).
- **Alternatives considered**:
  - `jszip`: larger, and buffers the whole archive in memory.
  - `yauzl`/`yazl`: two packages, Node-only callback API.
  - `tar.gz`: harder for users to edit by hand, and the existing `tar` resolution exists only for transitive dependencies.
  - Plain single JSON file: no place for future binary assets, and a 200 MB JSON document must be parsed all at once.

## R2. Where bundle files are stored (exports, uploads, downloaded copies)

- **Decision**: Add a new table `AccountMoveBlob` with child rows `AccountMoveBlobChunk (blobId, index, data Bytes)`. Each chunk is at most 4 MiB.
  - It sits behind a `MoveBundleStorage` interface, implemented by `PrismaMoveBundleStorage`, so object storage can be added later without changing any service.
  - Downloads stream chunk by chunk.
  - Uploads write one chunk per uploaded part.
- **Rationale**:
  - The repo has no S3, `@vercel/blob` or filesystem storage abstraction. The only existing binary storage is base64 text in `Avatar.data`.
  - A single 200 MB row (267 MB as base64) would be slow and memory-heavy.
  - Chunked `bytea` works on every deployment (self-hosted Docker, Vercel), needs no new infrastructure, and is deleted with ordinary SQL when retention runs out.
- **Alternatives considered**:
  - Local filesystem: does not work on serverless or multi-instance deployments.
  - S3: adds required infrastructure that self-hosters do not have today.
  - Base64 in one text column: memory blow-up, as noted above.

## R3. Uploading bundles up to 200 MB

- **Decision**: Uploads are chunked through App Router route handlers.
  1. `POST /api/account-move/uploads` creates an upload session and returns an `uploadId` and an upload token.
  2. `PUT /api/account-move/uploads/{uploadId}/parts/{index}` sends raw bytes. Each part is at most 4 MiB.
  3. `POST /api/account-move/uploads/{uploadId}/complete` finalises the upload.
  - The client slices the `File` into parts in the browser.
  - The total size is enforced on every part and again at completion.
- **Rationale**:
  - The only existing upload path is a base64 data URI sent through tRPC (avatars), which is unsuitable for hundreds of MB.
  - Vercel limits request bodies to about 4.5 MB. 4 MiB parts work on every host.
  - Sign-up by import needs anonymous uploads. Those sessions are bound to a random upload token that is stored only as a hash, rate limited per IP, and expire after 1 hour.
- **Alternatives considered**:
  - Single multipart POST: breaks on Vercel's body limit.
  - tRPC base64: payload grows by a third and the whole body is held in memory.
  - Presigned S3 upload: there is no S3 (see R2).

## R4. Background execution of export and import

- **Decision**: Follow the repo's Trigger.dev Tasker pattern (`agents/rules/patterns-trigger-dev.md`, reference implementation `packages/features/calendars/lib/tasker/`). The new code lives in `packages/features/account-move/lib/tasker/`:
  - `AccountMoveTasker`, `AccountMoveTriggerTasker`, `AccountMoveSyncTasker` and `AccountMoveTaskService`.
  - Three tasks: `account-move.run-export`, `account-move.intake-import` (download/validate/preview) and `account-move.run-import`.
  - All three are configured with `schemaTask`, a dedicated queue, retries and an `outOfMemory` machine upgrade.
  - The directory is registered in `packages/features/trigger.config.ts`.

  Payloads carry only IDs (`exportId` / `importId`) and never secrets.

  When Trigger.dev is not configured (the usual self-hosted case, `ENABLE_ASYNC_TASKER` false), the sync tasker starts the job without awaiting it, the same way the existing fallback runs inline.

  Every import step writes its result to the import report when it finishes. That makes a job cut off by a server restart or function timeout resumable with **Re-run** (FR-017, FR-028). A heartbeat (`heartbeatAt`) lets a run whose heartbeat is stale (over 10 minutes) be taken over.
- **Rationale**:
  - The internal DB `Tasker` (`packages/features/tasker`) runs batches inside a once-a-minute cron request, which suits short jobs only.
  - Trigger.dev offers machine sizing and OOM retry, which a 200 MB bundle needs.
  - Repo rules prescribe this pattern for new async work.
- **Alternatives considered**:
  - Internal DB Tasker: cron-bound, short-running.
  - A new worker process: new infrastructure for self-hosters.

## R5. Move code: protecting app secrets in the bundle

- **Decision**: Use envelope encryption with Node's built-in `crypto`. No new dependency is needed.
  1. When an export is created (synchronously, in the request), generate:
     - a **move code** with 100 bits of entropy, shown as 20 Crockford-base32 characters in 5 groups (`XXXX-XXXX-XXXX-XXXX-XXXX`);
     - a random 32-byte **bundle key** `K`;
     - a random 16-byte salt.
  2. Derive `KEK = scrypt(moveCode, salt, N=2^15, r=8, p=1, 32 bytes)`.
  3. Wrap `K` with AES-256-GCM under `KEK`, using AAD = export UID.
  4. Store the wrapped `K` and the salt on the export row. Also store `K` sealed with the instance key (`symmetricEncrypt(..., CALENDSO_ENCRYPTION_KEY)`) so the background job can use it.
  5. The export job encrypts every app's `key` with AES-256-GCM under `K` (AAD = export UID + app index), writes the wrapped `K` and salt into `apps.json`, then **clears the sealed `K`** from the row.
  6. The move code is returned once in the `createExport` response. It is never stored, emailed or put in the link.
  7. At import confirmation, the user's move code unwraps `K` in the request and decrypts the app secrets. The secrets are then re-sealed with this instance's key into `AccountMoveImport.sealedAppSecrets` for the background job and for re-runs.
  8. A wrong or missing code sets `moveCodeState = INVALID | NOT_PROVIDED`, and apps are reported as "reconnect needed" (US2-AS10).
- **Rationale**:
  - The repo has no password-based KDF helper. `crypto.scrypt` is built in and memory-hard, and 32 MB at these parameters fits serverless limits.
  - 100 bits of random entropy makes offline guessing impractical even with a moderate KDF.
  - Neither the job payload nor any log ever sees the move code.
- **Alternatives considered**:
  - Deriving the key from the bundle link token: the link is a bearer secret, so the spec forbids this.
  - Asking the user for a password: low entropy and harder to recover.
  - Keyring `encryptSecret` (`packages/lib/crypto/keyring.ts`): instance-bound and not portable. It is used for the at-rest sealing on the target instance when configured (see R6).

## R6. Credentials: export normalisation and import re-encryption

- **Decision**:
  - **Export** reads `Credential.key` and, when present, decrypts `encryptedKey` through the existing `CredentialDataService` decryption path. It then decrypts app-specific inner wrappers through a small **key codec registry**.
    - Apps that store `symmetricEncrypt(JSON)` inside `key` today: `applecalendar`, `caldavcalendar`, `exchange2013calendar`, `exchange2016calendar`, `exchangecalendar`, `ics-feedcalendar` and `sendgrid`.
    - The bundle therefore always carries the plaintext app key, encrypted under `K`.
  - **Import** re-applies the same codec with this instance's `CALENDSO_ENCRYPTION_KEY`. It then writes through `buildCredentialCreateData` (`packages/features/credentials/services/CredentialDataService.ts`), which adds the keyring envelope when configured.
  - Only user-owned credentials (`userId` = exporter, `teamId` null, no `delegationCredentialId`) are exported.
  - On import an app is skipped as "not available on this instance" when its `App` row is missing or `enabled = false`.
- **Rationale**: Inner wrappers encrypted with the old instance's key would be useless on the new one, which would undermine G2 (no reconnect).
- **Alternatives considered**:
  - Exporting raw `key`: breaks the wrapped apps.
  - Exporting only OAuth apps: fails SC-002.

## R7. Outbound fetcher (bundle links, images, Cal.com)

- **Decision**: Add one `SafeFetcher` in `packages/features/account-move/lib/outbound/SafeFetcher.ts`. It is built on `node:http`/`node:https` `request` with a custom `lookup` hook:
  - Every resolved address is checked **at connect time**, which defeats DNS rebinding.
  - The rules reuse `isPrivateIP` and the cloud-metadata list from `packages/lib/ssrfProtection.ts`, split by `IS_SELF_HOSTED`:
    - Self-hosted: http/https allowed, private addresses allowed, metadata addresses (169.254.169.254/253, `fd00:ec2::254`, `metadata.google.*`) always refused.
    - Hosted: https only, public addresses only.
  - Redirects are handled manually, at most 5, and each `Location` is re-validated.
  - Each request has a 60 s total timeout.
  - The response body has a byte cap (bundle max, or the image cap).
  - On a non-2xx response it returns `{ status, excerpt }`. The excerpt is the first 1 KB, decoded as UTF-8 with control characters stripped, rendered as plain text.
  - URLs are redacted by `redactUrl()` before logging or reporting. It removes the `token` query parameter and any userinfo.
- **Rationale**:
  - The existing `validateUrlForSSRF` skips DNS checks on self-hosted and does not follow redirects. Webhook delivery uses `redirect: "manual"` without re-checking. FR-026 requires re-checking every hop and every resolved address.
  - Node's built-in modules avoid adding `undici` as a direct dependency.
- **Alternatives considered**:
  - Global `fetch` with a pre-check: open to time-of-check/time-of-use DNS rebinding and cannot inspect the connected IP.
  - An `undici` Agent with `connect.lookup`: equivalent, but adds a direct dependency.

## R8. Bundle link (download without session)

- **Decision**: The link has the form `GET {WEBAPP_URL}/api/account-move/bundle/{exportUid}?token={token}`.
  - The token is 32 random bytes, base64url encoded.
  - The row stores `tokenHash = sha256(token)`, plus `tokenEncrypted` (instance key) so the owner's settings page can show **Copy bundle link** again.
  - Verification uses `crypto.timingSafeEqual` on the hashes.
  - Wrong, missing or expired token, unknown UID, a deleted export and the flag being off all return the same `404 {"message":"Not found"}`.
  - Responses set `Cache-Control: no-store, private`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex` and `Content-Disposition: attachment`.
  - Rate limits use `checkRateLimitAndThrowError({ rateLimitingType: "core", identifier: "accountMove:bundle:" + piiHasher.hash(ip) })`.
  - Creating a new export generates a new UID and token and deletes the previous blob, which invalidates the old link (FR-011).
- **Rationale**: Hashing at rest plus constant-time compare meets FR-010. A uniform 404 avoids revealing whether an export exists (US1-AS3). The query-parameter form is what `redactUrl` targets.
- **Known limitation**: `rateLimiter()` is a no-op when `UNKEY_ROOT_KEY` is unset, which is typical on self-hosted. The 256-bit token makes brute force infeasible regardless. Documented in the quickstart.

## R9. One shared import pipeline, four ways in

- **Decision**: Use the factory pattern (`agents/rules/patterns-factory-pattern.md`).
  - `ImportTargetResolverFactory` returns one of `SettingsTargetResolver`, `SignupTargetResolver`, `AdminTargetResolver` or `CalcomTargetResolver`. Each decides or creates the **target account** and its way-in-specific options.
  - `AccountImportService` then runs the same ordered steps for every way in: profile → schedules → event types → apps → bookings → images → webhooks.
  - Steps are separate classes implementing `ImportStep`, each returning `{created, updated, skipped, warnings, conflicts}`.
  - The report keeps the per-step status. A re-run skips steps already marked `done` only when the bundle copy is unchanged; otherwise it repeats them, which is safe because every step is idempotent.
- **Rationale**: FR-014 requires a single pipeline, and repo rules push conditionals to entry points.

## R10. Idempotency keys per entity (no duplicates on re-run or newer export)

| Entity | Match key on target | On match | Notes |
|---|---|---|---|
| Event type | `(userId = target, slug)`, `teamId IS NULL`, `parentId IS NULL` (existing `@@unique([userId, slug])`) | update in place | team/host/owner/user refs dropped |
| Booking | `uid` (globally unique) | update only if `booking.userId = target`; otherwise conflict and untouched | never reassigned |
| Out-of-office entry | `uuid` (globally unique) | same owner rule as bookings | `toUserId` dropped |
| Webhook | `(userId = target, subscriberUrl)` (existing unique) | update triggers/template, keep `active` as is | created with `active = false` |
| Selected calendar | existing unique `(userId, integration, externalId, eventTypeId)` | upsert | |
| Destination calendar | `userId` unique / `eventTypeId` unique | upsert | |
| Event type translation | `(eventTypeId, field, targetLocale)` unique | upsert | `createdBy = target` |
| Schedule, Credential, Travel schedule | **new** `AccountMoveItemMapping (targetUserId, sourceKey, entity, oldId) → newId` | update mapped row if it still exists and is owned by target, else create | `sourceKey = sha256(sourceInstanceUrl + ":" + oldUserId)` |

- **Rationale**: Schedules, credentials and travel schedules have no natural key. A mapping table makes re-runs and newer exports from the same source converge (SC-004) without guessing by name.

## R11. Profile allowlist (FR-006, FR-018)

- **Decision**: Profile fields are split into three groups.
  - **Exported and imported**: `name`, `username`, `timeZone`, `locale`, `weekStart`, `timeFormat`, `theme`, `appTheme`, `brandColor`, `darkBrandColor`, `bio`, `bufferTime`, `allowDynamicBooking`, `allowSEOIndexing`, `receiveMonthlyDigestEmail`, `requiresBookerEmailVerification`, `defaultScheduleOldId` (remapped), `avatarUrl` (image address), `bannerUrl` (always null for Cal.diy users), `metadata.defaultConferencingApp.appSlug` (only this one key).
  - **Identity and oversight fields**: `email`, `oldUserId`, plus the advisory flags `wasInstanceAdmin` and `wasLocked`. These are read only by admin import (FR-030) and shown in previews.
  - **Never exported or imported**: `password`, `twoFactor*`, `backupCodes`, `identityProvider*`, `role`, `locked` (except admin import), `emailVerified`, `verified`, `organizationId`, `movedToProfileId`, `isPlatformManaged`, `smsLock*`, the rest of `metadata` (billing), `hideBranding` (entitlement), `creationSource`, `trialEndsAt`, `completedOnboarding`, `uuid`.
- **Username rule**:
  - *Import into my account*: the username changes only if the bundle username is free on this instance. Otherwise it is kept and a warning is added.
  - *Sign-up*: the person picks a username; it is prefilled when available.
  - *Admin import*: if the bundle username is taken, the account gets an available suggestion (`username-2`, …) and a warning is added.
- **Enforcement**: The allowlist is a Zod `.strict()` schema on export and a `.strip()` schema on import. A unit test fails if any `User` scalar field is not classified, which forces deliberate review when the schema changes.

## R12. Event types and bookings: field allowlists and reference remapping

- **Event types**:
  - Copied: all scalar booking settings (title, slug, description, length, hidden, position, locations, bookingFields, limits, buffers, period settings, confirmation settings, seats, recurringEvent, price/currency, slotInterval, successRedirectUrl, lockedTimeZone, interfaceLanguage, eventName, eventTypeColor, metadata).
  - Forced or dropped: `userId`, `owner`, `users`, `teamId`, `parentId`, `hosts`, `hostGroups`, `profileId`, `secondaryEmailId`, `customReplyToEmail`, `hashedLink`, `rrSegmentQueryValue`, `schedulingType`. Ownership is forced to `userId = target` and `schedulingType = null`.
  - `scheduleId`/`restrictionScheduleId` are remapped through the schedule mapping.
  - `metadata.apps.*.credentialId` is remapped through the credential mapping or removed.
- **Bookings**:
  - Copied: `uid`, `title`, `description`, `startTime`, `endTime`, `location`, `status`, `responses`, `customInputs`, `metadata`, `recurringEventId`, `fromReschedule`, `rescheduled`, `iCalUID`, `iCalSequence`, `cancellationReason`, `rejectionReason`, `paid`, `noShowHost`, `attendees[]`, `references[]`.
  - `eventTypeId` resolves only through this import's slug map (FR-021).
  - Each reference's `credentialId` is remapped to a credential created in this import for the target, or set to null. `delegationCredentialId` is set to null.
  - Attendees are replaced on update.
  - Writes go straight to the repository and never through `handleNewBooking`, so no emails, SMS, webhooks or calendar events are created (FR-023).
- **Export window**: the user organizes the booking (`booking.userId = exporter`) and `startTime ≥ now − 24 months` (FR-005, FR-008). Attendee-only and team bookings are excluded by that predicate.

## R13. Event-type images and "nothing points at the old instance"

- **Decision**: The schema has no event-type image column and no user banner column.
  - The images step rehosts the profile avatar through `uploadAvatar` (`packages/lib/server/avatar.ts`).
  - It also rewrites URLs in event-type `description` that point at the source instance origin's `/api/avatar/*`: they are downloaded and stored as avatar-table objects, and the description is rewritten.
  - A download must return `image/*`, pass a magic-byte sniff and be at most 5 MB.
  - Failures become warnings.
- **Rationale**: Covers every image that Cal.diy actually stores.

## R14. Sign-up by import

- **Decision**: A new route `POST /api/auth/signup/import` follows the sign-up route's order:
  1. IP rate limit (`api:signup-import:{hash(ip)}`).
  2. Turnstile.
  3. `ensureSignupIsEnabled` (the `disable-signup` flag and `NEXT_PUBLIC_DISABLE_SIGNUP`).
  4. The `account-move` flag.

  It then creates the user from the bundle profile allowlist with `hashPassword` and `emailVerified = null`. It calls `sendEmailVerification` exactly as `selfHostedHandler` does, which applies the instance's normal verification policy, and enqueues the import.
  - Anonymous intake is bound to the browser by a `signupClaimToken`. It is returned when the intake is created and only its hash is stored.
  - An existing email produces 409 `account_exists_sign_in_and_import` and nothing changes.
  - When `IS_PREMIUM_USERNAME_ENABLED`, premium usernames are refused, because this path has no paid-username flow.
- **Rationale**: The bundle's `emailVerified` is user-controlled, so the spec decision is to not trust it. Reusing the existing checks keeps behaviour the same as regular sign-up.

## R15. Admin import

- **Decision**: New `authedAdminProcedure` endpoints under `viewer.accountMove.admin*` (see the contracts).
  - Each bundle becomes its own `AccountMoveImport` with way in `ADMIN`. A shared `batchId` groups the bundles from one session.
  - The preview shows the `wasInstanceAdmin` and `wasLocked` advisory flags. `grantAdmin` defaults to false and is set per bundle by the admin.
  - The account is created with `locked` copied from the bundle and `role = ADMIN` only if `grantAdmin` was ticked.
  - A **"Set your password"** email is sent through a new `AccountMoveSetPasswordEmail` template. It uses a `ResetPasswordRequest` created with a 7-day expiry, because `PASSWORD_RESET_EXPIRY_HOURS` (6 h) is too short for onboarding.
  - Pages are under `settings/(admin-layout)/admin/...`. Each `page.tsx` also checks `role === ADMIN` itself, as CLAUDE.md requires.
- **Rationale**: Today's `viewer.users.add` sends no email (gap found in research), and the spec requires one.

## R16. Cal.com import

- **Decision**: An App Router route `POST /api/account-move/calcom` with `maxDuration = 300` takes `{ apiKey, apiBaseUrl? }`. It must not be tRPC, because the tRPC perf/error middleware may log inputs.
  - The API key is held in memory only and passed to `CalcomApiClient`, which uses `SafeFetcher` with `Authorization: Bearer`.
  - The client reads:
    - `GET /v2/me`
    - `GET /v2/schedules` (`cal-api-version: 2024-06-11`)
    - `GET /v2/event-types` (`cal-api-version: 2024-06-14`)
    - `GET /v2/bookings?take=100&skip=…&afterStart=…` (`cal-api-version: 2024-08-13`), keeping only bookings whose organizer/host is the `me` user.
  - `CalcomBundleConverter` maps the results into the same v1 bundle sections. The bundle has no `apps.json`; instead `manifest.appsToReconnect` lists the integrations seen in event-type locations and booking references. The bundle is validated with the same Zod schemas and stored as the import's blob.
  - From there the normal preview and confirm flow continues.
  - Re-run reuses the stored converted bundle (US5-AS4).
  - Errors return `{ status, excerpt }` with the key redacted.
  - Logging uses `redactUrl` and never logs headers.
- **Rationale**: FR-032 says the key must never reach storage, job payloads or logs, so the conversion has to happen in the request.
- **Risk**: very large Cal.com accounts may exceed the request time. The converter stops at 24 months and reports truncation instead of failing silently.

## R17. Feature flag and configuration

- **Decision**:
  - Add `"account-move": boolean` to `AppFlags` (`packages/features/flags/config.ts`).
  - Add a seed migration `…_seed_account_move_feature` (`enabled = false`, `type = 'OPERATIONAL'`). GA ships a follow-up migration that sets it to `true`.
  - Every entry point checks `FeaturesRepository.checkIfFeatureIsEnabledGlobally("account-move")`:
    - pages call `notFound()`;
    - tRPC handlers throw `ErrorWithCode.Factory.NotFound`;
    - routes return 404, including bundle links (edge case "flag turned off").
  - Add env var `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default 200) to `.env.example` and to `turbo.json` `globalEnv`. It is used for the packed size, the unpacked size and the fetch cap.
- **Rationale**: This reuses the existing mechanism (FR-001, FR-002).

## R18. Retention and cleanup

- **Decision**: Add a new cron `apps/web/app/api/cron/account-move-cleanup/route.ts` (auth: `CRON_API_KEY` / `Bearer CRON_SECRET`, as in the other cron routes) and register it in `apps/web/vercel.json` to run hourly. It:
  - deletes exports past `expiresAt` (7 days), together with their blobs;
  - deletes import bundle blobs and `sealedAppSecrets` past 30 days, and marks those imports `EXPIRED`;
  - deletes unfinished upload sessions older than 1 hour;
  - releases stale run locks.
- **Rationale**: FR-012 and FR-029. It follows the existing cron conventions.

## R19. Notifications

- **Decision**: Add a new email `AccountMoveExportReadyEmail` (template class plus React template, sent through `BaseEmail`). It links to `/settings/my-account/move-account` only, with no token and no move code.
  - An import-finished email (`AccountMoveImportFinishedEmail`) links to the report page.
  - Admin "Set your password" is covered in R15.
- **Rationale**: FR-009. There is no existing "job finished" email to reuse.

## R20. Logging and metrics (FR-035)

- **Decision**: Use `logger.getSubLogger({ prefix: ["account-move"] })`.
  - Each step logs `{importUid, step, durationMs, created, updated, skipped, warnings}`.
  - The export logs `{exportUid, durationMs, sizeBytes, counts}`.
  - Metric events are named log lines: `account-move.export.completed`, `account-move.import.completed`, `account-move.import.failed` and `account-move.apps.reconnect_needed`, with counts.
  - A unit test asserts that the logger never receives a token, move code, API key or credential key. It does this by spying on the logger during a full import run with known sentinel secrets.
- **Rationale**: No new metrics infrastructure exists in the repo, so structured logs are the existing way to measure.

## R21. Concurrency: one import per target account

- **Decision**: `AccountMoveImport.runLockUserId Int? @unique` acts as the lock. To start a run, an atomic `updateMany … where status in (QUEUED) and runLockUserId is null` sets it to the target user ID. A unique violation means another run is in progress, which is refused with "An import for this account is already running".
  - The lock is released when the run finishes or fails.
  - A stale heartbeat (over 10 minutes) lets cleanup or a re-run take the lock over.
- **Rationale**: Postgres allows many NULLs in a unique column. This gives a database-enforced lock without a partial index, which Prisma schema cannot express.

## R22. UI placement

- **Decision**: New pages are added under the existing layout groups, and the nav items go in `getTabs()` in `SettingsLayoutAppDirClient.tsx`. The nav items are hidden when the flag is off; the flag map is available through `useFlagMap()`. Views live in `apps/web/modules/account-move/` and use tRPC hooks there, per `architecture-features-modules.md`.

| Page | Route |
|---|---|
| Move account (export) | `settings/(settings-layout)/my-account/move-account/page.tsx` |
| Import | `settings/(settings-layout)/my-account/import/page.tsx` |
| Import report | `settings/(settings-layout)/my-account/import/[importUid]/page.tsx` |
| Admin Import accounts | `settings/(admin-layout)/admin/users/import/page.tsx` |
| Admin Account moves | `settings/(admin-layout)/admin/account-moves/page.tsx` |
| Sign-up entry | link on `signup-view.tsx`, new page `(use-page-wrapper)/signup/import/page.tsx` |

- **Rationale**: Matches the existing structure that research found.

## Resolved clarifications summary

All Technical Context items are resolved. Nothing is marked NEEDS CLARIFICATION. One decision still needs human confirmation at implementation time: adding the **`fflate`** dependency (R1).
