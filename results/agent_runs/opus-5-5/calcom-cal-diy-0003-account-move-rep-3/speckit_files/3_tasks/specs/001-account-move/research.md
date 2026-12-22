# Phase 0 Research: Account Move

**Feature**: `001-account-move` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

No stakeholder was available. Every open point in the Technical Context was resolved here by reading the existing code and picking the option that fits the repository best. Each entry uses the format **Decision / Rationale / Alternatives considered**.

---

## R1. Where the feature code lives

- **Decision**: Add a new vertical slice, `packages/features/account-move/`, with `bundle/` (format, zip read/write, Zod schemas), `repositories/`, `services/`, `lib/` (crypto, safe fetch, Cal.com client), `tasks/` (tasker handlers) and `di/`. tRPC routers go in `packages/trpc/server/routers/viewer/accountMove/`. UI goes in `apps/web/modules/account-move/`, and App Router pages under `apps/web/app/(use-page-wrapper)/settings/...`. Streaming HTTP routes (upload and bundle-link download) go under `apps/web/app/api/account-move/`.
- **Rationale**: This follows `agents/rules/architecture-vertical-slices.md` and `architecture-features-modules.md`. `packages/features` cannot import tRPC, and tRPC hooks belong in `apps/web/modules`. It also matches existing slices such as `packages/features/webhooks` and `packages/features/schedules`.
- **Alternatives considered**: (a) Put the code in `packages/lib`. Rejected: repositories are not allowed in lib, and the code depends on features such as credentials and webhooks. (b) Build it as an App Store app. Rejected: this is core account functionality, not a third-party integration.

## R2. Background execution (export build, import run, cleanup)

- **Decision**: Use the existing **internal Tasker** (`packages/features/tasker`, `Task` table, processed by `apps/web/app/api/tasks/cron`). Add three task types: `accountMoveExport`, `accountMoveImport` and `accountMoveCleanup`, each with its own Zod payload schema. Cleanup tasks are created with `scheduledAt` set to the expiry time (7 or 30 days). Expiry is also enforced lazily on every access, so cleanup timing never affects security.
- **Rationale**: The internal Tasker runs on every self-hosted instance without extra infrastructure. Trigger.dev is optional (`ENABLE_ASYNC_TASKER`), and Cal.diy is mostly self-hosted. `referenceUid` with `@@unique([referenceUid, type])` gives de-duplication for free, keyed on the export or import id. `cancelWithReference` covers spec edge case "export requested while one is still being built" by cancelling the previous build.
- **Alternatives considered**: (a) A Trigger.dev `schemaTask`. Rejected as the only path because it needs a Trigger.dev account; it can be added later behind the Tasker interface. (b) A dedicated cron route for cleanup. Rejected: scheduled tasks plus lazy expiry checks need no new cron configuration.

## R3. Archive format and zip library

- **Decision**: The bundle is a ZIP file with the `.calmove` extension. It is produced and read with **`fflate`**, which is pure JavaScript and supports streaming inflate with per-chunk byte accounting. `fflate@^0.8.2` is already resolved in `yarn.lock` as a transitive dependency; it becomes a direct dependency of `@calcom/features`. Entries are fixed, flat JSON files: `manifest.json`, `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json` and `webhooks.json`. The reader rejects the archive (FR-021, edge cases) if it finds any of the following:
  - an entry name that is not in this allow-list, or a name containing `/`, `\` or `..`
  - more than 16 entries
  - a nested archive
  - an encryption flag
  - any entry larger than 64 MB decompressed
  - more than the configured maximum decompressed in total

  Decompression stops as soon as a limit is exceeded, so a zip bomb never fully inflates.
- **Rationale**: ZIP is a single portable file that users can open and hand-edit (spec Key Entities: "User-editable"). JSON keeps the sections inspectable. Using one fixed file per section means path traversal cannot happen at all.
- **Alternatives considered**: `jszip` (buffers the whole archive in memory, has no streaming size guard); `yauzl`/`yazl` (two packages, callback API); `adm-zip` (synchronous, has had traversal CVEs); tar.gz (less familiar to hand-edit on desktop operating systems). **Dependency note (CLAUDE.md "Ask first")**: nobody could be asked. `fflate` is chosen because it is already in the lockfile, so no new package enters the supply chain. This is recorded in the plan's Complexity Tracking.

## R4. Storing export files and retained uploads

- **Decision**: Store bundle bytes in Postgres in a new `AccountMoveBlob` table, split into 4 MB **chunks** (`AccountMoveBlobChunk`, `Bytes`). Each blob has a random 256-bit data key, encrypted with AES-256-GCM under a key derived from `CALENDSO_ENCRYPTION_KEY` (HKDF, info `"account-move-blob"`). Each chunk is AES-256-GCM encrypted with its own nonce, and the chunk index is bound as AAD. Deleting a blob cascades to its chunks.
- **Rationale**: The repository has no object storage. Images already live in Postgres (`Avatar.data` base64). Many self-hosted and serverless deployments have ephemeral or non-shared filesystems, so a file written by the task worker might not exist on the web node that serves the download. Chunking keeps memory per request bounded and lets downloads stream. Encryption at rest is required by FR-034 for uploads, and the same mechanism is used for exports.
- **Alternatives considered**: (a) The local filesystem. Rejected because it is not shared across nodes. (b) S3-compatible storage. Rejected because no S3 client or configuration exists in the repo, and adding one would be a new dependency and operator burden; it can be added later behind a `BundleStorage` interface. (c) A single `Bytes` row. Rejected because a 200 MB value would be loaded into memory at once.

## R5. Bundle-link token

- **Decision**: The token is 32 random bytes (`crypto.randomBytes`) encoded as base64url (256 bits, which meets FR-015's minimum of 128 bits). The old instance stores only `SHA-256(token)`, compared with `crypto.timingSafeEqual`. The link format is `${WEBAPP_URL}/api/account-move/bundle/${exportUid}/${token}`. Every failure returns the same `404 {"message":"not_available"}` body and timing: wrong token, unknown uid, expired, deleted or replaced, or feature off. Each failed lookup increments a rate limit keyed on the requesting IP (`checkRateLimitAndThrowError`, type `core`, identifier `account-move-bundle:${ip}`). Each successful download is recorded in `AccountExportDownload` (time, IP) for FR-052.
- **Rationale**: The token has high entropy, so a fast hash is enough; HMAC or bcrypt would add nothing. Putting the token in the path keeps the link a single copyable URL.
- **Alternatives considered**: (a) A signed JWT link. Rejected because it cannot be revoked on delete or replace without server state anyway. (b) bcrypt-hashed tokens. Rejected as unnecessary for 256-bit random values and too slow for a rate-limited path.

## R6. Apps passphrase and encryption of app connections inside the bundle

- **Decision**: For each export, generate a passphrase of 26 random Crockford-base32 characters (130 bits, `crypto.randomBytes`). It is displayed in groups as `XXXXX-XXXXX-XXXXX-XXXXX-XXXXX-X`, and a 16-byte random salt is stored in the bundle. With 130 bits of entropy and a memory-hard KDF, offline guessing is infeasible, which meets the "high-entropy" requirement of FR-016. Key derivation is `scrypt(passphrase, salt16, N=2^15, r=8, p=1) → 32 bytes`. Each app's connection details are the decrypted `Credential` key JSON (decrypted with `decryptSecret` from `encryptedKey` when present, otherwise `key`). They are encrypted with AES-256-GCM, and the AAD is the `{exportUid, appIndex, type}` tuple. `apps.json` stores `kdf: {alg, salt, N, r, p}` and per-app `{nonce, ct, tag}`. The passphrase is returned **once** in the response of the mutation that creates the export and is never persisted. Nothing derived from the passphrase is stored on the old instance. On import, a wrong passphrase is detected by GCM tag failure. Attempts are rate-limited per import id and per user (`account-move-passphrase:${userId}`, 5 per 10 min).
- **Rationale**: FR-016 and US3. Scrypt is in `node:crypto` (no dependency) and is memory-hard. The passphrase is shown to the user, so it must be possible to type and copy.
- **Alternatives considered**: (a) Argon2. Rejected because it would need a native dependency. (b) Asking the user to choose a passphrase. Rejected because users pick low-entropy passphrases, while the bundle may be public through its link. (c) Storing the passphrase so the email can show it. Rejected by FR-016.
- **Clarification adopted**: The passphrase exists only in the response of the create-export mutation, and the rest of the build runs in the background. To keep secret material out of storage, the **apps section is built synchronously inside the create-export mutation**. It is small (≤ 10 apps in a typical account). The mutation generates the passphrase, derives the key, encrypts each connection and stores only the resulting **ciphertext** `apps.json` as the first entry of the export's blob. The derived key and passphrase are then discarded. The background task builds the remaining sections and appends them. The task payload carries only `{exportId}`. As a result, no passphrase, derived key or plaintext connection detail is ever persisted on the old instance (FR-016). There is also nothing on the old instance to brute-force against.

## R7. Re-protecting credentials on import

- **Decision**: Imported app connections are created through the existing `buildCredentialCreateData` (`packages/features/credentials/services/CredentialDataService.ts`), which fills `encryptedKey` from the `CREDENTIALS` keyring. A new `CredentialRepository.createForUser` writes them with `userId = target` and `teamId = null`. The import is idempotent by matching `(userId, appId, type, externalIdentity)`. Here `externalIdentity` is an app-independent fingerprint: SHA-256 of the canonical key JSON's stable account fields (`email`/`user`/`id_token.sub`/`url`+`username`), falling back to SHA-256 of the full key. A match is updated, not duplicated (SC-005). `SelectedCalendar` and `DestinationCalendar` are re-created against the new credential ids via `SelectedCalendarRepository` and a destination-calendar repository method. Apps whose `appId` is not in the `App` table with `enabled = true` are skipped and reported (US3 scenario 3).
- **Rationale**: This reuses the instance's own credential encryption (FR-027) and existing repositories.
- **Alternatives considered**: Calling each app's `add` API handler. Rejected because those are OAuth flows that need user interaction.

## R8. Writing bookings without side effects

- **Decision**: Bookings are written **directly through a new `AccountMoveBookingRepository`**: `createMany`/`upsert` of `Booking` + `Attendee` + `BookingReference` inside a transaction, in batches of 200. The import does **not** call `handleNewBooking`, `BookingCreateService`, `sendScheduledEmails…`, `WebhookService`, workflows, the CRM tasker or calendar managers. The importer looks up existing uids first (`findManyByUids → {uid, userId}`) and then partitions:
  - an absent uid is **created** with the same `uid`
  - `userId === target` is **updated**
  - any other owner is a **conflict** and is skipped (FR-025)

  `BookingReference.credentialId` is set only when the reference type maps to an app credential that was re-created for the target in this run. Otherwise `credentialId` is null and `externalCalendarId`/`uid` are kept, so the reference still matches but cannot act on a connection the user does not own (FR-028). `oneTimePassword`, `instantMeetingToken`, `scheduledJobs`, payments, `WebhookScheduledTriggers`, `internalNote`, `report`, `tracking` and `assignmentReason` are never exported or imported.
- **Rationale**: Write-only persistence is the only reliable way to guarantee FR-028 (no email, SMS, webhook, workflow or calendar event). Keeping `uid` makes `/booking/{uid}`, `/reschedule/{uid}` and `/booking/{uid}?cancel=true` resolve (US2 scenario 4; G3).
- **Alternatives considered**: Calling `BookingRepository.create` with notification flags turned off. Rejected because those paths still fan out to workflows and audit hooks.
- **Idempotency key**: `Booking.idempotencyKey` is unique. It is set to `null` on import, because hashes from the old instance could collide with live bookings on the new instance.

## R9. Time window for exported bookings

- **Decision**: Export bookings where `userId = exporter` and (`endTime >= now - 24 months` or `startTime >= now`), in all statuses. The query is paginated by `id` in pages of 500 through a generic repository method, `findManyByUserIdEndingAfterIncludeAttendeesAndReferences({userId, endAfter, cursor, take})`. This uses the existing `@@index([userId, endTime])`.
- **Rationale**: FR-011, G5 (hosts only), and the performance rules (no O(n²) work, bounded memory).
- **Alternatives considered**: Including bookings where the user is a `Host` on a team event but not `userId`. Rejected per spec Assumptions.

## R10. Outbound fetch (bundle link, images, Cal.com) — FR-031

- **Decision**: Add `packages/features/account-move/lib/safeFetch.ts`. It is built on `undici`'s `fetch` with `redirect: "manual"` and reuses `isPrivateIP`/`isBlockedHostname` from `packages/lib/ssrfProtection.ts`. The webhook rule is generalised as `validateUrlForSSRF` plus account-move policies. For **each hop** it:
  1. parses the URL and allows only `http:`/`https:`
  2. resolves the hostname with `dns.lookup({all:true})`
  3. always rejects metadata, loopback, link-local, unspecified and IPv4-mapped forms of these
  4. rejects private, unique-local and CGNAT addresses unless the policy is `allowPrivate` (`IS_SELF_HOSTED` and policy `bundleLinkAuthenticated`, or `sameHostImage` when the host equals the bundle-link host)
  5. **connects to the resolved IP that was validated**, using an undici `Agent` with a custom `connect.lookup` that returns the already-checked address. This prevents DNS rebinding between the check and the connect.

  It allows at most 5 redirects, uses a 60 s `AbortSignal.timeout` for the whole request, and aborts the stream when the byte count exceeds the cap. On failure it returns `{status, contentType, finalUrl, excerpt?}`, where `excerpt` is the first 1 KB as text with tags stripped, and is included only when the final address was public or the viewer is an admin (FR-031). Sign up by import and Cal.com use policy `publicOnly`. Unlike the webhook check, `validateUrlForSSRF` does not fail open on DNS errors in this path: a DNS failure means the fetch fails.
- **Rationale**: The existing `validateUrlForSSRF` resolves DNS but then lets `fetch` re-resolve (TOCTOU), and on self-hosted it allows everything except metadata. FR-031 is stricter, so a dedicated wrapper is needed. It still reuses the shared IP and hostname tables, so the two stay consistent.
- **Alternatives considered**: Changing `validateUrlForSSRF` globally. Rejected because it would change webhook and logo behaviour outside this feature's scope.

## R11. Image re-hosting

- **Decision**: Download the images with `safeFetch` (cap 5 MB). Verify them by **magic bytes** (PNG, JPEG, GIF, WebP) and by decoding them with `sharp` (already a dependency of `packages/lib`), which re-encodes to PNG and strips metadata. They are then stored via the existing `uploadAvatar` (profile photo) and `uploadLogo`-style banner storage, or the existing event-type image path (`Avatar` table, `/api/avatar/{objectKey}.png`). SVG is not accepted from remote sources. On any failure the field is set to `null` and the report records a warning (FR-029).
- **Rationale**: This reuses the existing image storage. Sniffing magic bytes and decoding the image prevents HTML or SVG being stored as "images".
- **Alternatives considered**: Trusting `Content-Type`. Rejected because it is attacker-controlled.

## R12. Feature flag and configuration

- **Decision**: Add `"account-move": boolean` to `AppFlags` (`packages/features/flags/config.ts`), plus a Prisma migration seeding `Feature{slug:"account-move", enabled:false, type:"OPERATIONAL"}` with `ON CONFLICT DO NOTHING` (per `data-prisma-feature-flags.md`). A later release migration (v6.5) will flip the default with `UPDATE … WHERE "updatedBy" IS NULL`, so instances whose admins chose a value keep it. The size cap is `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default `200`), read in `packages/lib/constants.ts` and documented in `.env.example`. Every entry point checks the flag through `FeaturesRepository.checkIfFeatureIsEnabledGlobally("account-move")`. Tasks that are already running do not re-check it (spec edge case "flag turned off mid-import").
- **Rationale**: This is the existing flag infrastructure and admin page (`settings/admin/flags`).

## R13. Uploads through Next.js

- **Decision**: Uploads are sent as `multipart/form-data` or a raw `application/zip` body to `POST /api/account-move/uploads`, a Route Handler with `runtime = "nodejs"`. The handler streams `req.body` into the chunked, encrypted blob writer and aborts at the cap. tRPC is used for everything else (JSON). A pasted bundle link goes through tRPC; the pull happens in the background task.
- **Rationale**: tRPC is not suitable for 200 MB binary bodies, and Next.js server actions have a body size limit.
- **Alternatives considered**: Pre-signed object-storage upload. Not available (see R4).

## R14. Sign up by import, step by step

- **Decision**: The flow has two calls.
  1. **Stage**: an anonymous `POST /api/account-move/uploads?purpose=signup`, or tRPC `accountMove.public.stageSignupFromLink` (policy `publicOnly`). It is rate-limited like signup (`checkRateLimitAndThrowError` keyed on IP), creates an `AccountImport{wayIn:SIGNUP, status:STAGED, targetUserId:null}` with a 1-hour expiry, and returns `{stagingToken, preview}`. The `stagingToken` is 256-bit, stored hashed, and returned in an `HttpOnly` cookie. The preview reveals only what the bundle itself contains, plus whether the username is free. It does **not** reveal whether the email exists: that check happens at submit and gives the same response as the normal signup (FR-038, US4 scenario 4).
  2. **Submit**: `POST /api/auth/signup` gets an optional `accountMoveStagingToken` field. The signup handlers (`selfHostedHandler`/`calcomSignupHandler`) keep their existing checks (signup open, watchlist, password rules, email-verification flag). They call `AccountMoveSignupService.createAccountFromStagedImport`, which creates the user with `UserCreationService.createUser` using the allow-listed profile, `emailVerified` left unset, and the existing verification email sent if the `email-verification` flag requires it. It then attaches the user as `targetUserId` and queues `accountMoveImport`. The response redirects to `/bookings/upcoming?accountMoveImport={id}`.
- **Rationale**: This reuses the existing signup security path and does not trust `emailVerified` from the bundle (FR-037).
- **Alternatives considered**: A completely separate signup endpoint. Rejected because it would duplicate password, watchlist and verification rules.

## R15. Admin import

- **Decision**: The tRPC procedure is `viewer.admin.accountMove.*` (`authedAdminProcedure`). `stage` takes a list of upload ids and links and returns a per-bundle preview that includes `sourceWasAdmin`, `sourceWasLocked`, `emailTaken` (admins may see this) and `usernameAvailable`. `confirm` takes per-bundle `{grantInstanceAdmin: boolean}`. For each bundle, independently, it:
  1. creates the user via `UserCreationService.createUser` with `role: grantInstanceAdmin ? "ADMIN" : "USER"`, and with `locked` taken from the bundle through the existing lock path (`lockUserAccount` repository method)
  2. sends the existing password-reset email via the same logic as `admin/sendPasswordReset.handler.ts`, extracted into a reusable `sendPasswordResetForUser` service in features
  3. queues an `accountMoveImport`

  If one bundle fails, the error is caught and reported and the other bundles continue (FR-041). Email verification follows the existing admin user-creation rule (`emailVerified` not set, as `users.add` does today).
- **Rationale**: This covers FR-040 to FR-044 and reuses existing primitives.

## R16. Cal.com converter

- **Decision**: A `CalcomApiClient` runs through `safeFetch` with policy `publicOnly`, `https` only, and a base URL that defaults to `https://api.cal.com/v2`. It sends the headers `Authorization: Bearer <key>` and `cal-api-version` (`2024-06-14` for event-types/schedules, `2024-08-13` for bookings). It reads `/me`, `/schedules`, `/event-types` and `/bookings?take=100&skip=…` (status upcoming, recurring, past, cancelled, unconfirmed). `CalcomBundleConverter` maps the responses to the bundle Zod types and writes a normal bundle blob. Apps are listed by name from event-type locations and `/me` default conferencing as `reconnectRequired` (FR-048). The key is held in memory during a **synchronous** conversion step: the tRPC mutation `viewer.accountMove.calcom.convert` runs the conversion inline with a 120 s ceiling, so it is **never put in a task payload, DB row or log**. Logging uses `safeStringify` with a redaction list (`authorization`, `apiKey`, `token`, `passphrase`). Errors surface the HTTP status (US6 scenario 3).
- **Rationale**: FR-047 forbids storing the key, and task payloads are persisted, so the conversion cannot be done in the Tasker. The typical size (≤ 5,000 bookings, 50 pages) fits well within 120 s.
- **Alternatives considered**: Encrypting the key into a task payload. Rejected because FR-047 says "MUST NOT be stored".
- **Note**: Exact Cal.com v2 response shapes must be pinned with recorded fixtures in unit tests. Schema drift shows as per-section validation warnings and never as partial writes.

## R17. Concurrency: one running import per account; one export per user

- **Decision**:
  - `AccountExport.userId` is `@unique`. Creating a new export deletes the previous row (cascading to the blob and download log) and cancels its build task in the same transaction (FR-004).
  - `AccountImport.runLockUserId Int? @unique` is set to `targetUserId` when a run starts and cleared on finish. A second start for the same target fails on the unique constraint (P2002) and is mapped to `ErrorWithCode(Conflict)` (FR-033).
  - A stale lock older than 2 h is reclaimed by the cleanup task.
- **Rationale**: This uses a database-level guarantee without needing partial-index support in Prisma.

## R18. Import step atomicity and resume

- **Decision**: The steps are `profile`, `schedules`, `eventTypes`, `apps`, `bookings`, `images`, `webhooks`; the three middle steps run sequentially in that order. Each step runs in one `prisma.$transaction` (bookings run in batches; each batch is a transaction, and the step is marked complete only after the last batch). Because every write is an upsert keyed on natural keys, a partially applied bookings step is safe to repeat. The keys are: schedule name within the user plus the bundle's `sourceId` stored in `AccountMoveIdMap`; event type slug; the app fingerprint from R7; booking uid; and webhook `(userId, subscriberUrl)`, which uses the existing `@@unique`. `AccountImport.report.steps[step].status ∈ {pending, succeeded, failed, skipped}`. A re-run starts at the first step that has not succeeded, and source-to-target id mapping uses `AccountMoveIdMap`.
- **Rationale**: FR-022, FR-032, SC-005.
- **Schedules have no natural unique key**, so `AccountMoveIdMap(importTargetUserId, kind, sourceId) → targetId` makes re-runs and newer bundles update rather than duplicate.

## R19. Observability (FR-051)

- **Decision**: Use the `logger.getSubLogger({prefix:["account-move", step]})` timing logs, and `sendAnalyticsEvent` tasks (existing task type) for the following counters: `account_move_export_created`, `account_move_export_downloaded`, `account_move_import_started{wayIn}`, `account_move_import_finished{wayIn,durationMs}`, `account_move_import_rerun` and `account_move_app_reconnect`. The app-reconnect counter is emitted from the credential-create path when the user already has an imported credential for the same app within 14 days, using `AccountMoveIdMap.createdAt`. "Booking not found" views emit `account_move_booking_not_found` from the not-found branch of the booking, reschedule and cancel pages. A booking counts as moved only if its uid appears in `AccountMoveIdMap` with `kind = "booking"`. That table records every booking uid in an imported bundle, whether created, updated or skipped, so the lookup is one indexed read and fires only on a not-found path.
- **Rationale**: Reuses existing logging and analytics plumbing.

## R20. Delivery slicing (CLAUDE.md PR-size rule)

- **Decision**: Implementation ships as **14 stacked draft PRs**, each under 500 lines and 10 code files. The ordered list is in [plan.md](./plan.md) under "Delivery Plan". Every PR is behind the `account-move` flag, so partial merges are inert.
- **Rationale**: The spec is too large for one PR. Ordering by dependency follows `CLAUDE.md` "How to Split Large Changes" (schema → core libraries → backend → UI → additional ways in).
- **Alternatives considered**: One PR per user story. Rejected because US1 and US2 alone each exceed the size limit.
