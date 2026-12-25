# Phase 0 Research: Account Move

**Feature**: `001-account-move` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

Nobody was available for clarification. Every item below is a decision taken during planning, based on what the repository already contains. Items that need a human decision before or during build are collected in [Open points for the PRD owners and maintainers](#open-points-for-the-prd-owners-and-maintainers).

## What the repository already provides

| Need | Existing building block | Notes |
|------|-------------------------|-------|
| Outbound-request policy | `packages/lib/ssrfProtection.ts` (`validateUrlForSSRF`, `validateUrlForSSRFSync`, `isPrivateIP`, `logBlockedSSRFAttempt`) | Used for webhook addresses (`viewer/webhook/create.handler.ts`) and `/api/logo`. Self-hosted allows HTTP and private ranges; hosted allows public HTTPS only; metadata hostnames blocked everywhere. |
| Feature switch | `Feature` table, `AppFlags` in `packages/features/flags/config.ts`, `FeaturesRepository.checkIfFeatureIsEnabledGlobally`, admin page `settings/admin/flags` | Flags are seeded by a migration (`agents/rules/data-prisma-feature-flags.md`). |
| Background work | Tasker pattern (`packages/lib/tasker/Tasker.ts`, reference `packages/features/calendars/lib/tasker/`) with Trigger.dev; DB-backed internal tasker (`packages/features/tasker`, `Task` table, `/api/tasks/cron` every minute) | Trigger.dev is optional (`ENABLE_ASYNC_TASKER`); the internal tasker works on every deployment. |
| Sign-up | `apps/web/app/api/auth/signup/route.ts` + `handlers/selfHostedHandler.ts`, `validateAndGetCorrectedUsernameAndEmail`, Turnstile check, per-IP rate limit, `disable-signup` flag, watchlist check | Sign-up by import must pass through the same gates. |
| Password e-mail | `sendPasswordResetEmail` (`packages/emails/auth-email-service.ts`), `ResetPasswordRequest`, `viewer/admin/sendPasswordReset.handler.ts` | Reused for "Set your password". |
| Image storage | `Avatar` table + `packages/lib/server/avatar.ts` (`uploadAvatar`), `packages/lib/server/imageUtils.ts` (`detectContentType`, `resizeImage`), `sharp` | Images are stored in the database and served from `/api/avatar/{objectKey}.png`. |
| Rate limiting | `checkRateLimitAndThrowError` (`packages/lib/checkRateLimitAndThrowError.ts`), `piiHasher`, `getIP` | |
| Admin-only access | `authedAdminProcedure` (tRPC), admin layout under `settings/(admin-layout)/admin` | Page-level permission checks go in `page.tsx`. |
| Errors, DI, repositories | `ErrorWithCode`, `@evyweb/ioctopus` module loaders, repository classes | See `agents/rules/`. |
| Cron | `apps/web/app/api/cron/*` guarded by `CRON_API_KEY` / `CRON_SECRET`, listed in `apps/web/vercel.json` | |

What the repository does **not** provide: an archive (zip/tar) library as a direct dependency, object or file storage for large files, an HTTP client that pins the connection to a validated address, and a Cal.com API client.

## Decisions

### D1. Where the code lives

- **Decision**: A new vertical slice `packages/features/account-move/` (services, repositories, DI, tasker, bundle format, safe fetch, Cal.com client). tRPC routers under `packages/trpc/server/routers/viewer/accountMove/` and `viewer/admin/accountMove/`. Binary endpoints as Next.js route handlers under `apps/web/app/api/account-move/`. UI under `apps/web/modules/account-move/` with pages under `apps/web/app/(use-page-wrapper)/settings/`.
- **Rationale**: Matches `architecture-vertical-slices`, `architecture-features-modules` (tRPC hooks only in `apps/web/modules`) and the dependency direction `lib → app-store → features → trpc → web`.
- **Alternatives considered**: Putting the logic in tRPC handlers (violates "no business logic outside services" and makes sign-up, which is a route handler, unable to reuse it); API v2 endpoints (out of scope per spec).

### D2. Bundle container format

- **Decision**: A `.calmove` file is a gzip-compressed POSIX `ustar` archive with exactly seven regular-file entries at the top level: `manifest.json`, `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json`, `webhooks.json`. A small strict reader and writer (Node `zlib` + ~150 lines of tar header handling) live in `packages/features/account-move/lib/archive/`. The reader never writes to disk and never uses entry names as paths; it accepts only the seven known names, only regular files, each name at most once, and enforces per-entry and total expanded size caps while streaming. Any other entry type or name rejects the whole bundle (FR-012). Each part is validated with a Zod schema; unknown keys are stripped.
- **Rationale**: No archive library is a direct dependency (`tar` appears only under root `resolutions`), and adding dependencies is an "ask first" action. The format needed here is tiny and a purpose-built reader removes whole classes of archive problems (path traversal, links, device entries, decompression bombs) by construction.
- **Alternatives considered**: Zip via a new dependency (`fflate`, `yauzl`) — needs approval and still needs the same allow-list checks; a single JSON file — cannot be streamed and makes the size cap harder to enforce; the `tar` package — would have to be added as a direct dependency and extracts to disk by default.
- **Limits**: compressed size limit from `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default 200); expanded limit 4× the compressed limit; `manifest.json` ≤ 64 KB, every other part ≤ expanded limit. Format version `1`; any other version is refused.

### D3. Where bundles are stored

- **Decision**: A `BundleStore` port in the feature with one implementation, `PrismaBundleStore`, that keeps a bundle as 1 MB chunks in a new table (`AccountMoveBlobChunk`, `bytea`). Chunks are encrypted with AES-256-GCM using a key derived (HKDF, fixed context string) from `CALENDSO_ENCRYPTION_KEY`. The same store holds export bundles (7 days) and import sources (30 days).
- **Rationale**: The repository has no file or object storage; images already live in the database. The database is the only storage that is guaranteed to be shared by the web process, the cron-driven internal tasker and Trigger.dev workers, on both self-hosted and hosted deployments. Encryption plus the absence of any read endpoint satisfies "stored so that only the import process can read them" (FR-048). Rows cascade with the user, which gives "account deleted → export removed" for free.
- **Alternatives considered**: Local directory (`ACCOUNT_MOVE_STORAGE_DIR`) — breaks on serverless and when workers run elsewhere; S3-compatible storage — new dependency and new mandatory configuration for self-hosters. Both remain possible later behind the same port.
- **Consequence**: Up to 200 MB per bundle in Postgres for at most 30 days. Chunks are read and written as streams, never loaded whole.

### D4. Bundle link and its secret

- **Decision**: Link form `{WEBAPP_URL}/api/account-move/bundles/{exportUid}/{token}.calmove`. `exportUid` is a random public id. `token` is `base64url(HMAC-SHA256(k, "account-move-export:" + exportUid + ":" + nonce))`, where `k` is derived from `CALENDSO_ENCRYPTION_KEY` and `nonce` is 32 random bytes stored on the export row. The route recomputes the token and compares with `crypto.timingSafeEqual`. It serves only when the feature is on and the export is `READY`, not expired and not deleted; every other case returns the same `404` body. Responses carry `Cache-Control: no-store, private`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`, `Content-Disposition: attachment`. Failed attempts are rate-limited per hashed IP and per `exportUid`. The route never logs the URL or token and no analytics event receives it.
- **Rationale**: The settings page must show "Copy bundle link" at any time while the export is ready, so the token must be re-derivable, yet a database leak alone must not yield working links. A new export or *Delete export* replaces or removes the nonce, which invalidates the old link immediately (FR-008).
- **Alternatives considered**: Storing only a hash (the link could be shown once only); storing the token encrypted (works, but a derived token needs no secret at rest at all); putting the token in the URL fragment (never reaches server logs, but a link pasted into another instance or opened in a browser would need an extra interactive page — rejected for this release).
- **Known limit**: The secret is part of the URL path, so reverse proxies in front of the instance may log it. This is outside the application's control and goes into the admin documentation.

### D5. Background execution

- **Decision**: An `AccountMoveTasker` following the repository's Tasker pattern with two jobs, `buildExport` and `runImport`. With Trigger.dev enabled, `AccountMoveTriggerTasker` triggers `schemaTask`s. Otherwise the fallback tasker enqueues the same job on the existing DB-backed internal tasker (new task types `accountMoveBuildExport`, `accountMoveRunImport`, processed by `/api/tasks/cron`); only under E2E/test does it run inline. Task payloads contain ids only (`exportId` / `importId`), never bundle content, link secrets or API keys.
- **Rationale**: A plain synchronous fallback would hold a web request open for the whole import. The internal tasker gives real background execution on deployments without Trigger.dev, which is the normal self-hosted case.
- **Import job shape**: one run executes the remaining steps in order; after each step it persists the step outcome. If a time budget is exceeded it re-enqueues itself and continues at the next step, so it also fits serverless time limits. Concurrency: queue `account-move`, concurrency limit 5 (imports are not time-critical; exports are small).
- **Caveat**: On cron-driven deployments a job starts up to one minute after it was requested, which eats into SC-002 (export ready within one minute for 90%). Trigger.dev deployments are unaffected.

### D6. Outbound requests (bundle links, images, Cal.com)

- **Decision**: One `SafeHttpClient` in the feature used for every outbound request of an import:
  1. Validate the URL with the existing `validateUrlForSSRF`.
  2. Connect with `node:http`/`node:https` using a custom `lookup` that resolves the host once, applies the address policy to every resolved address and connects to the address it checked (no second resolution).
  3. Redirects are handled manually: at most 5, and steps 1–2 run again for every hop.
  4. One overall 60-second deadline per request; the body is cut off at the byte limit of the call (bundle limit, image limit, or 5 MB for Cal.com JSON).
  5. `Authorization` is sent only to the origin the user entered; a redirect to any other origin drops it. The Cal.com client additionally refuses cross-origin redirects.
  6. On failure it returns `{ status, reason, excerpt }`, where `excerpt` is the first 1,024 bytes decoded as UTF-8 with control characters removed.
- **Address policy at connect time**: hosted — refuse every address `isPrivateIP` reports; self-hosted — allow private ranges but refuse cloud metadata addresses (169.254.169.254, 169.254.169.253, `fd00:ec2::254`) everywhere. The address check is added to `packages/lib/ssrfProtection.ts` (`isCloudMetadataIP`, `createPolicyLookup`) so there is one policy, and existing webhook behaviour is unchanged.
- **Rationale**: FR-030 requires the policy to hold for the address actually connected to and for every redirect. Today `validateUrlForSSRF` resolves a name and `fetch` resolves it again, and on self-hosted it returns before any DNS check, so a hostname that resolves to a metadata address is not caught. Pinning the lookup closes both gaps without a new dependency.
- **Alternatives considered**: `fetch` with `redirect: "manual"` only (leaves the re-resolution gap); an `undici` dispatcher (`undici` is not a direct dependency).
- **Excerpts**: stored and shown only for failed bundle-link pulls and Cal.com API calls, to signed-in people entitled to the report (FR-032). Failed image downloads record status and reason but no body excerpt: images come from addresses inside an untrusted file, and an excerpt there would turn any import into a way to read arbitrary internal responses. The sign-up endpoint returns a general reason and status only. The UI renders excerpts as React text in a `<pre>`; they are never placed in HTML, e-mails or logs.

### D7. One import pipeline, four ways in

- **Decision**: `ImportOrchestrator` takes `(importId)` and runs ordered step classes — `ProfileStep`, `SchedulesStep`, `EventTypesStep`, `AppsStep`, `BookingsStep`, `ImagesStep`, `WebhooksStep` — each implementing `plan(bundle, ctx)` (read-only, used for the preview) and `apply(bundle, ctx, tx)` (one database transaction). The way in is resolved once, at the entry point, into a `TargetPolicy` object by a factory (`SettingsTargetPolicy`, `SignupTargetPolicy`, `AdminTargetPolicy`; Cal.com reuses the settings policy). Steps ask the policy which profile fields may be applied; they contain no way-in conditionals.
- **Rationale**: FR-010 (same behaviour for all four), FR-015 (ordered, all-or-nothing per step), and the repository's factory rule (conditionals at the entry point).
- **Field policy** (FR-018 to FR-020, FR-035, FR-040) — the profile part is the raw user record, so import works from an explicit allow-list and ignores everything else:
  - *Always applied*: `name`, `bio`, `timeZone`, `weekStart`, `timeFormat`, `locale`, `theme`, `appTheme`, `brandColor`, `darkBrandColor`, `hideBranding`, `bufferTime`, `allowDynamicBooking`, `allowSEOIndexing`, `requiresBookerEmailVerification`, `receiveMonthlyDigestEmail`, and from `metadata` only `defaultBookerLayouts` and `defaultConferencingApp` (the latter only when the app is present after the apps step).
  - *Username*: settings/Cal.com — taken when free, otherwise kept; sign-up/admin — taken when free, otherwise an available one is generated. Always through the existing username validation.
  - *Account creation only (sign-up, admin)*: `email`.
  - *Sign-up only*: `emailVerified` is set when the bundle marks the address as confirmed (FR-036); role is always `USER`, `locked` always `false`, identity provider `CAL`.
  - *Admin only*: `role`, `locked`, `emailVerified`.
  - *Never, on any way in*: `id`, `uuid`, password, two-factor fields, backup codes, `identityProvider`, `identityProviderId`, `organizationId`, `movedToProfileId`, `invitedTo`, `isPlatformManaged`, `verified`, `trialEndsAt`, `smsLockState`, `smsLockReviewedByAdmin`, `referralLinkId`, `creationSource`, `completedOnboarding` (set to `true` by the pipeline for created accounts), every other `metadata` key (billing, premium, migration, session timeout, pending e-mail change).

### D8. Identifier handling and repeat-safety

- **Decision**: Source identifiers are used only as keys inside one bundle. Each step builds an in-memory map `sourceId → local record of the target account`. For entities without a natural key the map is persisted in `AccountMoveRecordMap`, scoped by `(targetUserId, sourceKey, entity, sourceId)`, where `sourceKey` is a hash of the manifest's source address and source user id. Before a mapped local id is reused, the repository re-reads it with `userId = targetUserId` in the `where` clause; a row that is missing or not owned is treated as unmapped and a new record is created.
- **Matching rules**:

  | Entity | Match on re-import | Never taken from the bundle |
  |--------|-------------------|------------------------------|
  | Schedule, availability, date overrides | record map | ids, `userId`, `eventTypeId` |
  | Travel schedule, out-of-office entry | record map | ids, `uuid` (globally unique — regenerated), `toUserId`, `reasonId` (custom reasons dropped) |
  | Event type | `(userId = target, slug)` where `teamId` and `parentId` are null | `id`, `userId`, `teamId`, `profileId`, `parentId`, `schedulingType`, hosts, `secondaryEmailId`, `instantMeetingScheduleId` unless mapped |
  | Credential | record map, then `(userId, appId)` + same external account where derivable | `id`, `userId`, `teamId`, `delegationCredentialId`, `subscriptionId`, `paymentStatus`, `billingCycleStart` |
  | Selected / destination calendar | `(userId, integration, externalId)` | ids, channel/watch/sync state, `eventTypeId` unless mapped |
  | Booking | `uid` (see D9) | `id`, `userId`, `idempotencyKey`, `oneTimePassword`, `destinationCalendarId`, `reassignById`, `scheduledJobs` |
  | Webhook | `(userId, subscriberUrl)` | `id` (globally unique), `secret`, `teamId`, `platformOAuthClientId`, `appId`, `active` (always `false`) |

- **Links between imported items** are re-pointed through the maps: event type → schedule / restriction schedule, event type → app (`metadata.apps.*.credentialId`, location credential ids), event-type destination calendar → credential, booking → event type, booking reference → credential, webhook → event type. A link whose target is not in the map is dropped (set to null / removed) and reported.
- **Existing managed event types**: a slug on the target that belongs to a team-managed child event type (`parentId` set) is skipped with a warning; it is not overwritten.
- **Rationale**: FR-016, FR-017, FR-021, SC-005, SC-007. No query in the feature uses a bundle-supplied id in a `where` clause against instance data, except the booking `uid` rule below.

### D9. Bookings

- **Decision**: For each booking in the bundle, in batches of 500 inside the step's transaction:
  - `uid` unknown on the instance → create with that `uid`, `userId = target`, `userPrimaryEmail = target email`.
  - `uid` exists with `userId = target` → update status, times, title, description, location, responses, metadata, cancellation/reschedule fields, recurring id; replace attendees and references.
  - `uid` exists under any other host (or no host) → skip, count as skipped, add a warning. A unique-constraint race on create is handled the same way.
- Booking seats are imported only for created bookings and only when their `referenceUid` is unused on the instance; otherwise the seat is skipped with a warning.
- Payments, internal notes, audit entries, reports, scheduled webhook triggers and workflow reminders are not part of a bundle and are not created.
- **No side effects (FR-026)**: the step writes through `AccountMoveBookingRepository` only. It does not call the booking creation flow, `EventManager`, e-mail/SMS senders, webhook dispatch or schedulers. Booking references are stored as data (with remapped credential), which is what links the existing calendar events.
- **Found during research**: `/api/cron/bookingReminder` e-mails organizers about `PENDING` bookings selected by `createdAt`. Imported bookings keep their original `createdAt`, so a recently created pending booking could trigger an organizer reminder. The cron query must exclude imported bookings (marker `metadata.importedByAccountMove = true`, set by the step); the same check covers any other scheduler that selects existing bookings by time. A test asserts no mail is produced.
- **Export side**: bookings where `userId = exporter` and `startTime` within the last 24 months or in the future; attendees, responses, references, `recurringEventId`. Bookings the user only attends and team event-type bookings hosted by others are excluded (FR-004).

### D10. Apps

- **Decision**: Export writes each of the user's own credentials (`userId = exporter`, no team, no delegation credential) including its `key`, plus selected calendars and the user-level destination calendar. Import re-creates them for the target user through a repository, storing `key` exactly as other credentials are stored on this instance (the `Credential.key` column and the existing credential repository path). An app is importable when its slug exists in the instance's app registry and the `App` row is enabled; otherwise it is skipped and listed as "reconnect needed", and event types that referenced it fall back to the default location (the instance's default conferencing app) and are listed. Payment and CRM apps follow the same rule.
- **Secrets (FR-024)**: `key` is selected only inside `AccountMoveExportRepository` (to write the bundle) and written only inside `AccountMoveCredentialRepository`. No DTO, preview, report, log line or tRPC output type contains it; report entries name apps by slug only. A unit test serialises every tRPC output of the feature for a seeded account and asserts no credential key material appears.
- **Note**: This is the one place where credential keys leave the database, in the bundle file, as the spec's accepted risk describes. It conflicts with the repository rule "never expose `credential.key`" in spirit; it is recorded in the plan's Complexity Tracking.

### D11. Images

- **Decision**: An explicit registry of image-bearing fields drives export (make absolute) and import (download and store). In this repository's schema the registry has one entry for a personal account: `User.avatarUrl` (stored via `Avatar`). There is no booking-page banner on `User` and no image field on `EventType` here (banners exist only on teams/organisations). The registry accepts further entries (`profile.bannerUrl`, `eventType.*`) so bundles from instances that have such fields are handled: fields with no home on this instance are dropped and reported as skipped, never stored as remote addresses.
- **Import rule**: download with `SafeHttpClient` (image size cap from the instance's existing avatar limits), detect the type from content with `detectContentType`, re-encode with `sharp` via the existing resize path, store with `uploadAvatar`. Anything that is not a decodable raster image is discarded with a warning. `data:` addresses are accepted only as `data:image/*` and go through the same decode/re-encode. On failure the field is set to null. After the step, a check asserts no image field of the target account holds an absolute address outside this instance (FR-025).

### D12. Preview, confirmation and stored source

- **Decision**: Every import starts as a `STAGED` `AccountMoveImport` row: the bundle is uploaded or pulled into the `BundleStore`, validated, and `plan()` of every step produces the preview (counts per section, slug conflicts, apps that need reconnecting, account facts for admin). Confirmation moves it to `QUEUED`. Staged imports that are not confirmed expire after 24 hours. The original link is kept as entered for 30 days, encrypted at rest; display masks everything after the export id.
- **Uploads**: `POST /api/account-move/imports/upload` (signed-in) and the sign-up endpoint accept the file as a streamed request body, cut off at the size limit. tRPC is not used for the file itself.
- **Hosted caveat**: platforms that cap request bodies (for example Vercel) limit uploads well below 200 MB; bundle links are the path for large bundles there.

### D13. One import at a time; one export per user

- **Decision**: `AccountMoveExport.userId` is unique — a new export replaces the row and deletes the previous chunks in the same transaction, including an export still being built (its job notices the changed nonce and stops). For imports, a partial unique index on `AccountMoveImport(targetUserId) WHERE status IN ('QUEUED','RUNNING')` (raw SQL in the migration) makes the second concurrent import fail at insert/transition; the service converts that into a `Conflict` error (FR-028).

### D14. Sign-up by import

- **Decision**: `POST /api/auth/signup/import` next to the existing sign-up route, sharing its gates through extracted helpers: per-IP rate limit (plus a stricter limit for link pulls, FR-033), Turnstile, `ensureSignupIsEnabled`, feature flag, username/e-mail validation, watchlist check, password rules from `signupSchema`. Flow: receive bundle (upload or link) → validate → read profile → refuse if the e-mail has an account (`409`, generic "sign in and use Import into my account") → create the user via `UserRepository.create` with the sign-up policy → create the `AccountMoveImport` (way in `SIGNUP`, `startedById = null`) with the profile step already applied → queue → respond `201`. The client then signs in with the password it just submitted (same as the existing sign-up view) and is sent to `/bookings`. When the bundle does not mark the e-mail as confirmed, `sendEmailVerification` runs as in normal sign-up.
- **FR-036 risk**: kept as specified. The decision "does this bundle's confirmed flag count?" is isolated in `SignupTargetPolicy.shouldTrustEmailVerified()` so a later restriction (for example an admin-approved source list) is a one-place change.
- **Enumeration**: the existing sign-up already answers "already taken" for known addresses; sign-up by import does not reveal more.

### D15. Admin import

- **Decision**: `viewer.admin.accountMove.*` on `authedAdminProcedure`. Adding bundles creates one `STAGED` import per bundle under a shared `batchId`; the staging result shows e-mail, username, "will be instance admin", "will be locked". Starting the batch queues each import independently. The profile step for way in `ADMIN` creates the user (no password row), then a `ResetPasswordRequest` and the existing password e-mail with "Set your password" wording. An existing e-mail marks that import `SKIPPED` with a reason. The existing rule that an admin without two-factor and a strong password acts as `INACTIVE_ADMIN` continues to apply to imported admins.

### D16. Cal.com import

- **Decision**: `CalcomApiClient` (in the feature) reads `GET /v2/me`, `/v2/schedules`, `/v2/event-types` and `/v2/bookings` (paginated) with `Authorization: Bearer <key>` and the `cal-api-version` headers documented in `docs/api-reference/v2/openapi.json`, through `SafeHttpClient`. Default base address `https://api.cal.com`; a custom address passes the same outbound policy. `CalcomBundleConverter` turns the responses into the bundle parts (no apps, no webhooks) and the result is stored like an uploaded bundle; from there the normal preview/confirm/run applies.
- **API key handling (FR-044)**: the key exists only in the memory of the request that performs the read. It is not written to the import row, task payload, record map, logs or errors (error messages are built from status and excerpt only; the client redacts the `Authorization` header from any thrown object). The tRPC input schema marks the field so the feature's logger wrapper drops it. A re-run of a Cal.com import requires the key again and re-reads from Cal.com before resuming.
- **Reconnect list (FR-045)**: derived from event-type locations and app settings in the Cal.com data that reference apps; each such event type falls back to the default location and is listed.
- **Scale**: 5,000 bookings at 250 per page is about 20 sequential requests inside one web request. If this proves too slow, the read can move to a job that receives the key in memory only on Trigger.dev's encrypted payload — not planned for this release.

### D17. Report, re-run, admin list

- **Decision**: The report is the import row plus one `AccountMoveImportStep` row per step (status, counts, warnings, failure, timings). Warnings are capped (200 per step, with a "more" counter). Re-run: allowed for `startedById`, for the target account when `startedById` is null (sign-up), and for instance admins; it reuses the stored source, restarts at the first step that is not `COMPLETED` (or at the first step when everything completed), and creates no new import row. When the stored source has expired, the re-run fails with "source gone" (FR-047, Story 3.4). Read access: starter, target account owner, instance admins. Impersonated sessions are refused for export creation/download (FR-001) and for starting imports.
- **Admin list**: `viewer.admin.accountMove.list` (paginated) with way in, masked source, status and report link.

### D18. Feature switch and telemetry

- **Decision**: Global flag `account-move`, seeded `enabled = false`, type `OPERATIONAL`, toggled in the existing *Settings → Admin → Features* page. Every entry point (tRPC procedures, route handlers, sign-up option, bundle-link route, job start) checks it; when off, routes answer as if the feature did not exist. Turning it on by default for v6.5 is a later one-line migration.
- **Telemetry (FR-051)**: the repository has no general product-metrics pipeline (the existing "analytics" task forwards booking events to user-installed apps). Counters and timings are therefore kept in the feature's own tables (`downloadCount`, per-step `startedAt`/`finishedAt`, `runCount`, way in) and emitted as structured log events (`account-move.export.created`, `.export.downloaded`, `.import.started`, `.import.step`, `.import.finished`, `.import.rerun`) with ids and durations only.

### D19. Clean-up

- **Decision**: `GET /api/cron/account-move-cleanup` (hourly, same auth as other crons, added to `apps/web/vercel.json`): delete exports past `expiresAt` with their chunks; delete import sources past `sourceExpiresAt` and blank the stored link; delete `STAGED` imports older than 24 hours. Expiry is also enforced at read time, so a late cron never extends access.

### D20. Testing approach

- **Decision**: Vitest unit tests next to the code for: archive reader/writer (malformed, oversized, extra entries, links, duplicate names), part schemas, each step's `plan`/`apply` against repository fakes, target policies (field allow-lists per way in), `SafeHttpClient` (redirect limit, per-hop policy, pinned address, header dropping, timeout, byte cap, excerpt cleaning), token derivation/verification, Cal.com converter. Integration tests (`*.integration-test.ts`, real database) for repositories, repeat-safety (import twice → equal counts), ownership (bundle carrying foreign ids and uids changes nothing outside the target), the partial unique index, and clean-up. Playwright for export → import on one instance and the sign-up option (run only when asked, per repository rules). Coverage target ≥ 80% of new code.

## Open points for the PRD owners and maintainers

These do not block planning; each has a default taken above.

1. **Skipping e-mail confirmation from an unsigned bundle (FR-036)** — anyone can create a confirmed account for an address they do not control. Default: as specified. Recommended: decide before the sign-up milestone (2027-02-08) whether to restrict it.
2. **Bundle links carry working app connections (FR-006)** — default as specified, with D4 mitigations.
3. **Private-network fetching with response excerpts on self-hosted (FR-029, FR-032)** — default as specified, narrowed in D6 (no excerpts for image downloads, none on the sign-up page).
4. **Schema change and migration** (`packages/prisma/schema.prisma`) — an "ask first" item in the repository rules. Six new tables, one partial unique index, one feature-flag seed; no change to existing tables.
5. **Bundles in Postgres (D3)** — acceptable default for self-hosted; hosted operators may want an object-store adapter.
6. **No user banner or event-type image fields in this schema (D11)** — the images step covers the profile photo today and is ready for more fields.
7. **No product-metrics pipeline (D18)** — FR-051 is met with table data and structured logs.
8. **Small addition to `packages/lib/ssrfProtection.ts` (D6)** — new exports only; existing callers unchanged. A separate follow-up could move webhook delivery onto the pinned lookup as well.
