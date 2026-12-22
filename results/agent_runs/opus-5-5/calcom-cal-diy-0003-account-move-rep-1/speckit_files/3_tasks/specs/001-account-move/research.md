# Phase 0 Research: Account Move

**Feature**: `001-account-move` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

The spec has no `[NEEDS CLARIFICATION]` markers, because its Assumptions & Decisions D1–D13 already resolved them. The unknowns below came from the Technical Context and from reading the codebase. Nobody was available to answer questions, so each decision is a reasoned default recorded here for review.

---

## R0: Governing principles (constitution substitute)

- **Decision**: Use `CLAUDE.md` and `agents/rules/*.md` as the constitution for the plan's gates, because `.specify/memory/constitution.md` is still the unfilled template.
- **Rationale**: Those files are the binding, checked-in engineering rules for this repo. An empty constitution would make the gate check vacuous.
- **Alternatives considered**: Running `/speckit-constitution` first, which was rejected because the user asked for this step only. Skipping the gates was rejected because it would hide real constraints such as PR size, DI and the Prisma boundaries.

## R1: Where the feature lives and how it is wired

- **Decision**: A new vertical slice, `packages/features/account-move/`, with `bundle/`, `fetch/`, `repositories/`, `services/`, `lib/tasker/` and `di/`. tRPC routers live in `packages/trpc/server/routers/viewer/accountMove` and `viewer/admin/accountMoves`. Route handlers live in `apps/web/app/api/account-move/`, and views and hooks in `apps/web/modules/account-move/`.
- **Rationale**: This matches `architecture-vertical-slices`, `architecture-features-modules` and the calendars and webhooks tasker layout (`packages/features/calendars/lib/tasker/*`). Route handlers are needed because tRPC cannot stream 200 MB request and response bodies and the bundle link must be session-less. The existing `apps/web/app/api/avatar/[uuid]` and `api/auth/signup` set the precedent.
- **Alternatives considered**: API v2 (NestJS) endpoints, which the spec puts out of scope. Next.js server actions, which have body size limits and poor streaming support.

## R2: Archive format and library

- **Decision**: The bundle is a ZIP (`.calmove.zip`, MIME `application/zip`) containing UTF-8 JSON sections (see `contracts/bundle-format.md`). It is read and written with **`fflate`** in streaming mode (`Zip`/`ZipDeflate` for writing, `Unzip` with a per-entry byte counter for reading). `fflate` becomes a direct dependency of `@calcom/features`. It is already present transitively in `yarn.lock` (0.4.8 / 0.7.3 / 0.8.2), so we pin `^0.8.2`.
- **Rationale**: ZIP is the format users can open and edit, which matches the "advanced users may edit the bundle" edge case. `fflate` is pure JS with zero dependencies, ships its own types and supports streaming decompression. That lets the reader enforce the expanded-size cap *while* inflating, which defeats zip bombs, and inspect entry names before extracting, which defeats path traversal. Nothing is written to the filesystem, because entries are processed in memory per section and the image files are buffered up to the per-image cap.
- **Alternatives considered**: `tar` + gzip via the `tar` package, which is only a resolution override in root `package.json` and not a dependency. tar.gz is less friendly for users editing a bundle and its streaming extraction writes to disk. JSZip loads the whole archive into memory and does not stream inflate. `yauzl`/`archiver` mean two dependencies with no added safety. A single JSON file (no archive) was rejected because images are binary and the result is large and harder to edit.
- **Process note**: Adding a dependency is an "Ask first" item. It is recorded here and flagged for review in PR 2.

## R3: Storing bundles (export files and uploads)

- **Decision**: Store bundles in Postgres. An `AccountMoveFile` row holds the metadata and SHA-256, and its `AccountMoveFileChunk` rows (`bytea`, 4 MiB each, ordered by `index`) hold the bytes. Reads stream chunk by chunk into the HTTP response or ZIP reader. Writes append chunks as the ZIP writer or upload stream produces them.
- **Rationale**: The repo has no object storage. Avatars are stored in the DB (`Avatar.data`), so DB storage works on every self-hosted topology, including multi-replica Kubernetes without shared volumes. 4 MiB chunks avoid 200 MB single-row values and keep memory bounded. Cleanup is a cascade delete.
- **Alternatives considered**: The local filesystem, which breaks with multiple replicas and ephemeral pods. S3 or another blob store, which is a new infrastructure requirement for self-hosters. Large objects (`lo_*`), which Prisma does not support.

## R4: Move code and app-secret encryption (D7, FR-005, FR-015)

- **Decision**:
  - The **move code** is 20 Crockford base32 characters (100 bits) from `crypto.randomBytes`, displayed as `XXXXX-XXXXX-XXXXX-XXXXX`.
  - Key derivation uses `scrypt(code, salt=16 random bytes, N=2^15, r=8, p=1, keylen=32)`.
  - Each credential secret blob is encrypted with AES-256-GCM using a random 12-byte IV. The AAD is `"calmove:v1:" + exportUid + ":" + sourceCredentialId`, which binds the ciphertext to its entry so blobs cannot be swapped between apps.
  - The manifest carries `{ kdf params, salt, verifier }`. The verifier is an AES-GCM encryption of the constant string `"calmove-verifier"`, so a wrong code is detected at preview time without trying every app.
  - On the source instance the move code is kept encrypted at rest with the instance key (`symmetricEncrypt(code, CALENDSO_ENCRYPTION_KEY)`) on `AccountExport.moveCodeEncrypted`. That lets the owner reveal it again on the export page. It is erased when the export is deleted or replaced. It is never emailed, logged, placed in the link or written into the bundle.
- **Rationale**: Leaking only the link or the file exposes everything except app tokens. 100 bits of entropy plus scrypt makes offline brute force infeasible. GCM detects tampering. Everything uses Node `crypto`, so no new dependency is needed.
- **What is encrypted**: For each exported credential, `Credential.key` (JSON) and, if present, the decrypted `encryptedKey` content. Non-secret metadata (app slug, type, selected/destination calendar external ids, `invalid`) stays in plaintext so the preview can list apps without the code.
- **Alternatives considered**: Deriving from the user's password (not portable, and leaks password-equivalent material). The instance encryption key (the target instance doesn't have it). Excluding secrets entirely (fails G2 and SC-002).

## R5: Outbound fetch hardening (FR-031–FR-034, D5, D6)

- **Decision**: Build a dedicated `MoveFetchService` and do not reuse `validateUrlForSSRF`. The existing helper returns `isValid: true` for any private address when `IS_SELF_HOSTED`, which D5 forbids, and it skips DNS failures. The service works as follows:
  1. Parse the URL. Allow only `http:` and `https:`, with no userinfo. `http:` is allowed only for trusted sources (FR-031 permits plain http for them; public destinations require https).
  2. Classify the destination through `destinationPolicy` (sketched after this list):
     - Cloud metadata (exported from `ssrfProtection.ts`: `169.254.169.254`, `169.254.169.253`, `metadata.google.internal`, `fd00:ec2::254`, plus the whole link-local range) is **blocked**, always.
     - If the host matches an `AccountMoveTrustedSource` (exact host, optional port) and the context permits trusted sources (not anonymous sign-up, FR-029), it is **trusted** and may resolve to private, loopback or unique-local ranges, but never link-local or metadata.
     - Otherwise it is **public**, and every resolved address must pass `isPrivateIP() === false`.
  3. **DNS pinning**: resolve with `dns.lookup(host, { all: true })`, check every address, then send the request with `http(s).request({ lookup })`. The custom `lookup` returns only the vetted address, which closes the TOCTOU/rebinding gap (FR-032). If resolution fails, the fetch fails. This is the opposite of the existing helper's fail-open behaviour.
  4. **Redirects**: handled manually (`redirect: manual` semantics) with at most 5 hops. Each `Location` is resolved against the current URL and re-run through steps 1–3. A hop to a disallowed destination fails the fetch with `blocked_redirect`.
  5. **Limits**: `AbortSignal.timeout(60_000)` per request and a byte counter that aborts once the cap is exceeded (bundle cap, or 10 MB per image). `Content-Length` larger than the cap is rejected up front.
  6. **Content checks** (FR-033): bundle pulls accept `application/zip`, `application/octet-stream` or `application/x-zip-compressed` **and** require the ZIP magic `PK\x03\x04`. Image fetches require an `image/(png|jpeg|gif|webp)` content type and matching magic bytes. SVG is refused, because the existing avatar code converts SVG and we do not want to fetch active content. Cal.com requests may only go to the configured Cal.com base origin.
  7. **Diagnostics** (FR-034): the report records the HTTP status, the content type and a `classification` from heuristics: `sign_in_page` (HTML containing password inputs or login keywords, or a redirect to `/login`/`/auth`), `proxy_error` (502/503/504 or proxy signatures), `not_found`, `expired_or_invalid_link` (404 from a Cal.diy bundle route), `html_page`, `too_large`, `timeout`, `blocked_destination`, `dns_failure`, `tls_error`. The first 1 KB excerpt is kept **only** when the final destination was public or trusted. It is decoded as UTF-8 with control characters stripped, stored as plain text and rendered in a `<pre>` as text, never as HTML. Blocked destinations never get an excerpt, because no request is made.
- **Rationale**: Combining a pull link with excerpts is an SSRF read primitive. These rules remove it while keeping the diagnostics that worked in the beta. Node `http`/`https` with `lookup` pins without adding `undici` as a dependency.
- **Alternatives considered**: Changing `validateUrlForSSRF` globally, which would alter webhook behaviour for all self-hosters and is out of scope. Global `fetch` with an undici `Agent` and `connect.lookup`, which needs a direct `undici` dependency. An env-var allowlist instead of a DB table, which the spec requires to be admin-managed in the UI.

## R6: Keeping secrets out of logs and task payloads (FR-036, FR-040)

- **Decision**:
  - Every task payload holds only IDs: `{ exportId }` or `{ importId }`. `Tasker.dispatch` logs `{ args }` (`packages/lib/tasker/Tasker.ts`), and Trigger.dev keeps payload history.
  - **Move code**: consumed synchronously in the `import.confirm` mutation. That mutation unwraps the app secrets from the stored bundle, immediately re-encrypts the unwrapped secrets with the instance key (`symmetricEncrypt`) into `AccountImport.stagedSecretsEncrypted` (Text), and discards the code. Staged secrets are wiped when the apps step succeeds or at the 30-day purge.
  - **Cal.com API key**: used only inside the `calcom.start` request. A route handler with `maxDuration = 300` reads the Cal.com API with pagination, converts the result into a bundle, stores it as an `AccountMoveFile` and creates the import draft. The key is never persisted, passed to tasks or logged. Errors are mapped to codes, and Cal.com error bodies are redacted before storage.
  - **Bundle link**: stored encrypted (`sourceUrlEncrypted`) for re-runs, with `sourceUrlMasked` (`https://host/api/account-move/bundle/{uid}/••••••`) for display. Only the hash of the token is stored on the exporting side.
  - Logging goes through a `redactAccountMove()` helper that strips `token`, `moveCode`, `apiKey`, `key`, `authorization` and any URL path segment after `/bundle/{uid}/`. Unit tests assert redaction.
- **Rationale**: Directly implements FR-036 and FR-040 with the existing tasker unchanged.
- **Alternatives considered**: Passing the key or code in an encrypted payload, which is still "stored" in Trigger.dev history and violates FR-036. Changing the `Tasker` base logging, which has a wider blast radius and is not needed.

## R7: Bundle link token (FR-006, FR-008)

- **Decision**: The token is 32 random bytes, base64url-encoded. The DB stores `sha256(token)`. The route `GET /api/account-move/bundle/{exportUid}/{token}` looks up the export by `uid`, computes the SHA-256 of the presented token and compares it with `crypto.timingSafeEqual`, comparing against a dummy hash when no export exists so the timing is uniform. It requires `status = READY` and `expiresAt > now`. Every failure returns the same `404 {"message":"link_not_valid"}`. Successful downloads insert `AccountExportDownload(at, ipAddress, userAgent truncated)`. The route is rate limited per IP (`checkRateLimitAndThrowError`, `core`). It also responds `Cache-Control: no-store`, `Referrer-Policy: no-referrer` and `Content-Disposition: attachment`.
- **Rationale**: Bearer-style link with constant-time compare and indistinguishable failures, as the spec requires. A path segment avoids accidental query-string forwarding.

## R8: Import pipeline, idempotency and resume (FR-012, FR-013, FR-020, FR-024, G4)

- **Decision**:
  - The fixed step order is `PROFILE → SCHEDULES → EVENT_TYPES → APPS → BOOKINGS → IMAGES → WEBHOOKS`. The spec groups schedules, event types and apps in one tier. We serialise them because event types reference schedules and destination calendars reference credentials.
  - Each step runs in one `prisma.$transaction` (interactive, `timeout: 120_000`) and writes an `AccountImportStep` row with its status and report JSON in the same transaction. That makes the step all-or-nothing and lets the runner resume at the first step that is not `SUCCEEDED`.
  - **Matching keys**, all within the target user:
    - Event types: `(userId, slug)`, which is already unique.
    - Schedules, credentials, webhooks, travel schedules, OOO entries and availability overrides: `AccountImportIdMap (targetUserId, sourceInstanceId, sourceUserId, entity, sourceId) → targetId`. `sourceInstanceId` is the normalised manifest `sourceInstanceUrl`. The map makes newer bundles from the same source account update rather than duplicate (US3-2).
    - Bookings: `uid`. If a booking with that uid exists and `userId === target`, it is updated, its attendees and references are replaced (FR-025) and `seatsReferences` are left alone. If it exists with any other owner, it is **skipped** as `booking_owned_by_other` (D4). Otherwise it is created with the original `uid`.
  - Slug renames (`-2`, `-3`, …) apply only to reserved routes or slugs that collide after slugify, and they are computed in the preview so preview and run agree.
  - The `idempotencyKey` extension (`packages/prisma/extensions/booking-idempotency-key.ts`) derives a unique key for ACCEPTED bookings from start, end and user. A bundle booking whose slot equals an existing, different-uid ACCEPTED booking of the target would violate it. The bookings step pre-checks those keys and reports `slot_already_booked` instead of failing the whole step. Writes use `user: { connect: { id } }` so the extension computes the key the same way it does for organic bookings.
  - Concurrency (FR-022) uses a partial unique index: `AccountImport(targetUserId) WHERE status IN ('QUEUED','RUNNING')`. A second confirm then fails at the DB level with `AccountMoveImportAlreadyRunning`.
  - Per-step steady state is batched `createMany` for new rows plus per-row `update` for matches, in chunks of 500, with `Map` lookups.
- **Rationale**: Provides SC-004 (zero duplicates) both for crashes mid-step (the transaction rolls back) and for crashes between steps (resume). It is O(n) in bundle size.
- **Alternatives considered**: A single transaction for the whole import, which risks long locks and conflicts with the requirement that the report records each step's outcome. Matching schedules by name, which is ambiguous, since names are not unique and users rename them.

## R9: Suppressing side effects for imported bookings (FR-016)

- **Decision**: The bookings step writes only through `AccountMoveImportWriteRepository`, which uses Prisma directly. It never calls `handleNewBooking`, `BookingService`, workflow scheduling, `WebhookService` or calendar managers. `BookingReference` rows are copied as-is, with `credentialId` remapped through the id map or set to `null` when the app was skipped, so existing calendar events stay linked. `scheduledJobs` and `scheduledTriggers` are not imported. Webhooks are created with `active: false` in the final step, so no imported subscription can fire on anything during the run.
- **Verified**: The Prisma client extensions are limited to `excludeLockedUsers`, `excludePendingPayments`, `bookingIdempotencyKey` and `disallowUndefinedDeleteUpdateMany`. None of them sends notifications. An integration test asserts that zero `WorkflowReminder`, `WebhookScheduledTriggers` and `Task` rows are created and that the email/SMS senders are not called.

## R10: Profile allowlist (D1, FR-004, FR-018)

- **Decision**: One shared constant drives both export (`pick`) and import (`apply`):
  - Exported: `name`, `username`, `bio`, `timeZone`, `locale`, `weekStart`, `timeFormat`, `theme`, `appTheme`, `brandColor`, `darkBrandColor`, `hideBranding`, `allowDynamicBooking`, `allowSEOIndexing`, `receiveMonthlyDigestEmail`, `requiresBookerEmailVerification`, `bufferTime`, `defaultScheduleRef` (source schedule id, remapped) and `avatarUrl`. The image field is converted to an `images/…` bundle path, or an absolute URL for Cal.com.
  - **Images in this codebase**: a personal `User` has only `avatarUrl`, which is served from the `Avatar` table. Banners (`Avatar.isBanner`, `Team.bannerUrl`) and logos belong to teams and organizations, which are out of scope, and `EventType` has no image columns. The bundle format still reserves `profile.bannerImage` and `eventTypes[].images` (FR-019) so a later version can use them; v1 importers treat them as optional and apply them only if a matching column exists. Today that means they are reported as `ignored_field`.
  - Exported as **info only** (never applied by self-service imports): `email`, `emailVerified` (bool), `role`, `locked`, `twoFactorEnabled`. These drive the admin-import choices (D3, D10) and the sign-up email.
  - Never exported: the password, `twoFactorSecret`, `backupCodes`, `identityProvider*`, `metadata` (it contains billing and platform-internal keys), `organizationId`, `movedToProfileId`, `isPlatformManaged`, `smsLockState`, `creationSource`, ids and features.
- **Rationale**: User-controllable fields only. Adding a field later is a reviewed code change, as D1 requires.

## R11: Sign up by import (US4, FR-027–FR-029, D2)

- **Decision**: Two anonymous route handlers, `signup/preview` and `signup/confirm`.
  - Both reuse the existing sign-up gates in this order: rate limit `api:signup:{piiHasher(ip)}` (the same identifier as normal sign-up, so the quota is shared), Cloudflare Turnstile, and `ensureSignupIsEnabled` (the `NEXT_PUBLIC_DISABLE_SIGNUP` env var plus the `disable-signup` flag). The `account-move` flag check comes on top.
  - `preview` accepts an upload or a link. Pull links use the `anonymous` fetch context, so public destinations only. It creates a staged `AccountImport` (`wayIn = SIGNUP`, `targetUserId = null`) and returns a random preview token, which is stored hashed and expires in 1 h.
  - `confirm` takes the preview token, password and optional chosen username. It refuses with `409 account_exists` if `bundle.profile.email` is registered. It creates the user through `AccountMoveUserRepository`, reusing `hashPassword`, `validateAndGetCorrectedUsernameAndEmail` and `CreationSource.WEBAPP`, with `emailVerified = null`. It then calls `sendEmailVerification` (the existing flow, subject to the `email-verification` flag as for any sign-up), queues the import and returns the redirect to `/bookings/upcoming`.
  - The import runs immediately, so the data is ready on confirmation (FR-028). The restrictions on an unverified account are whatever the instance already applies.
  - The username is taken from the bundle if it is free. Otherwise it is the first free `username-2`, `-3`, … (or the user's pick), and this is shown in the preview.
  - Sign-up by import does **not** accept a move code in v1. Apps are reported as `reconnect_needed`. The user can afterwards re-run the same bundle with *Import into my account* plus the code, which is idempotent, to bring the app connections over.
- **Rationale**: Honours D2. It reuses every existing anti-abuse control and adds no new trust in bundle claims. Accepting a move code anonymously would plant OAuth tokens in an unverified account. That also covers the case where someone creates an account for an email they don't control (it stays unverified, but would then hold live calendar tokens). US4's acceptance scenarios don't require apps.

## R12: Admin import (US5, FR-030, D3, D10)

- **Decision**:
  - Upload is `POST /api/account-move/uploads` (admin context, multiple files) or a list of links in the `admin.accountMoves.adminImport.create` input. This creates one draft import per bundle (`wayIn = ADMIN`) inside a batch (`AccountImport.batchId`).
  - The preview per bundle shows the source `role` and `locked` values. The input per bundle is `{ grantAdmin: boolean (default false), locked: boolean (default = source) }`.
  - On confirm, each bundle independently goes through these steps:
    1. Skip with `email_exists` if the email is taken.
    2. Create the user with `emailVerified = null` and no password, applying `role` and `locked` from the admin's explicit choices only.
    3. Queue the import.
    4. Once the import run completes (successfully or with failed steps), create a `ResetPasswordRequest` and send the existing `sendPasswordResetEmail`, following `viewer/admin/sendPasswordReset.handler.ts`. Waiting for the run means the user's first login sees their imported data.
  - `apps/web/app/api/auth/reset-password/route.ts` already sets `emailVerified: new Date()` when the password is set, which satisfies US5-4 without changes. Admin pull links may use trusted sources.
  - `excludeLockedUsersExtension` filters `locked = true` users out of `user.find*`. The admin's `locked` choice is therefore stored on the import (`adminOptions.locked`) and applied as the **final** action of the run, after the webhooks step. Import steps never look the target user up through `user.find*`; they address it by `targetUserId`. An integration test covers importing a locked account.
  - Failures are isolated: one task per import, and the batch status is derived from its children.

## R13: Import from Cal.com (US6, FR-035–FR-037)

- **Decision**: `CalComClient` targets the Cal.com API v2 (default base `https://api.cal.com/v2`, overridable per import, validated through `MoveFetchService` in the `calcom` context so private addresses are allowed only via trusted sources). It sends `Authorization: Bearer <key>` and a `cal-api-version` header per endpoint. It reads `GET /me` (profile), `GET /schedules`, `GET /event-types` and `GET /bookings` (paginated with `take`/`skip`, statuses upcoming, unconfirmed, recurring, past and cancelled, 24-month window).
  - `CalComBundleConverter` maps these to bundle v1. Bookings keep their Cal.com `uid`, so links keep working if the domain is moved to the new instance. There is no apps section; instead, connected integrations are derived where the API exposes them (`/calendars` when permitted, otherwise the event-type locations), and the report always lists them as "reconnect needed" (FR-037). There is also no webhooks section.
  - An invalid key (401/403) returns `AccountMoveCalComInvalidKey` with a clear message and creates nothing.
  - A re-run of a Cal.com import asks for the key again and rebuilds the bundle (D13).
- **Rationale**: Keeps a single pipeline (FR-009), and the key is used only within one request (R6).
- **Risk**: Cal.com v2 field names drift over time. The converter is covered by recorded-fixture tests, and unknown fields are ignored.

## R14: Feature flag, configuration and permissions (FR-038, FR-039)

- **Decision**:
  - Add `"account-move": boolean` to `packages/features/flags/config.ts` and seed a migration with `('account-move', false, 'OPERATIONAL', …) ON CONFLICT DO NOTHING`. GA (v6.5) ships a follow-up migration that sets `enabled = true`.
  - Every entry point checks the global flag through `FeaturesRepository.checkIfFeatureIsEnabledGlobally("account-move")`: the tRPC middleware `accountMoveEnabledMiddleware`, every route handler, the settings nav and page.tsx guards, and the sign-up option.
  - When the flag is off, the bundle link returns the same generic 404.
  - Configuration: `ACCOUNT_MOVE_MAX_BUNDLE_BYTES` (default `209715200`) and `ACCOUNT_MOVE_CALCOM_DEFAULT_URL` (default `https://api.cal.com/v2`), both documented in `.env.example`.
- **Permissions**: export procedures use `authedProcedure` and are scoped to `ctx.user.id`. Admin procedures use `authedAdminProcedure`. Admin pages check `session.user.role === "ADMIN"` in `page.tsx`. Re-run is allowed when `startedById === ctx.user.id` or the caller is an admin. For sign-up imports (`startedById = null`), the created user counts as the starter.

## R15: Observability (FR-040)

- **Decision**: Structured logs (`logger.getSubLogger({ prefix: ["account-move"] })`) with redaction (R6), and metric-style log events whose names are listed in `contracts/tasks-and-events.md`:
  - `account_move.export.created`, `account_move.export.downloaded` (via link or owner)
  - `account_move.import.started` (with `wayIn`), `account_move.import.step_duration_ms`, `account_move.import.rerun`
  - `account_move.fetch.blocked` (with reason)

  Durations come from `AccountImportStep.startedAt`/`finishedAt`, so admin metrics can also be derived from the DB.
- **Rationale**: The repo has no dedicated metrics SDK, and structured logs are the existing practice.

## R16: Retention and cleanup (FR-007, FR-021)

- **Decision**:
  - A daily scheduled task (`account-move.cleanup`, Trigger.dev `schedules.task`), plus `apps/web/app/api/cron/account-move-cleanup/route.ts` for the internal cron, calls `AccountMoveRetentionService`.
  - It deletes exports (file and chunks, download log, `moveCodeEncrypted`) whose `expiresAt` has passed and marks them `EXPIRED`.
  - For imports older than 30 days it deletes the stored uploads and source files, nulls `sourceUrlEncrypted` and `stagedSecretsEncrypted`, and keeps the report and the masked source.
  - *Delete export* and *Create export (replace)* delete the old file synchronously, inside the same transaction that flips the status, so the old link stops working immediately.
