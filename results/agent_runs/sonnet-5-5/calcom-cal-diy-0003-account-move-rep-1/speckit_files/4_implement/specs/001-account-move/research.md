# Phase 0 Research: Account Move

No `NEEDS CLARIFICATION` markers remain. Open choices were decided without a reviewer being available; each is recorded here.

## R-01 Where the code lives
- **Decision**: `packages/features/account-move/` slice; tRPC router in `packages/trpc/server/routers/viewer/accountMove`; tRPC-coupled UI in `apps/web/modules/account-move`.
- **Rationale**: `agents/rules/architecture-*` (vertical slice, no tRPC in features, platform-libraries re-export only needed if API v2 consumes it, which v1 does not).
- **Alternatives**: Put everything in `apps/web` (rejected: untestable in isolation, breaks the repository/service layering); new top-level package (rejected: inconsistent with repo).

## R-02 Zip handling and decompression limits
- **Decision**: Use `fflate` (pure JS, supports per-entry size inspection and streaming) for reading and writing; enforce (a) compressed size ≤ limit, (b) sum of declared uncompressed sizes ≤ limit **and** a running byte counter during inflation (declared sizes can lie), (c) entry count ≤ 16, (d) entry names must be exactly the seven known names with no paths, no duplicates, no `..`.
- **Rationale**: FR-009/SC-009 require rejecting zip bombs before any write; no zip lib exists in the repo. A new dependency needs approval (CLAUDE.md) and nobody is available, so it is flagged for the PR description.
- **Alternatives**: `yauzl` + `archiver` (heavier, stream-only, more deps); `jszip` (loads whole archive, weaker size accounting); in-house store-only zip (fallback if dependency rejected: the bundle only needs readable zip, compression is optional).

## R-03 Bundle encoding
- **Decision**: Zip of seven UTF-8 JSON files (`manifest.json`, `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json`, `webhooks.json`), `.calmove` extension, `formatVersion: 1`. Each file validated by a Zod schema that is `passthrough`-tolerant for unknown profile/event-type fields (warn, ignore) but strict on structure and types.
- **Rationale**: Matches the spec's Bundle Format table; "any subset" (FR-010) means every file and array is optional except `manifest`.
- **Alternatives**: NDJSON for bookings (better memory for huge accounts) — deferred; bookings are streamed in batches on export and processed in batches on import, so a single JSON array is acceptable at 200 MB cap.

## R-04 Safe outbound fetcher (FR-021/FR-022)
- **Decision**: `packages/lib/safeFetch.ts` exposing `safeFetch(url, opts)`. It:
  1. Validates each URL (initial and every redirect `Location`, resolved against the current URL) with the existing `validateUrlForSSRF` policy (`packages/lib/ssrfProtection.ts`: self-hosted may use http/private IPs, hosted may not, metadata always blocked).
  2. Performs requests with `redirect: "manual"`, max 5 hops (6th → error "too many redirects").
  3. Pins the policy to the connected address: uses an `undici` Agent / `http(s).Agent` with a custom `lookup` that resolves the host, rejects forbidden addresses with the same policy (`isPrivateIP`, metadata IPs always, including IPv4-mapped IPv6 and decimal/octal forms resolved by the OS), and connects to the vetted IP, closing the DNS-rebinding gap that a URL-text check leaves.
  4. 60 s timeout per request via `AbortSignal`, streaming body with a byte counter that aborts at the cap.
  5. Strips `Authorization`/API-key headers on a cross-origin redirect.
  6. On failure returns `{status, contentType, excerpt(≤1 KB, plain text, secrets redacted)}` for FR-024.
- **Finding**: Existing `validateUrlCore` on self-hosted returns valid for any private IP and for any hostname **without** checking what it resolves to, and the hosted async path checks DNS once, separately from connect. Therefore the connect-time hook is new work, not reuse; metadata IP literals must be blocked at connect time on self-hosted too (a hostname resolving to `169.254.169.254`).
- **Alternatives**: Reuse `validateUrlForSSRF` + plain `fetch` (rejected: redirects and rebinding bypass); an egress proxy (rejected: infra outside repo).

## R-05 Async processing
- **Decision**: Tasker pattern (`agents/rules/patterns-trigger-dev.md`): `AccountMoveTasker` with Trigger and Sync implementations; tasks `accountMove.buildExport`, `accountMove.runImport` (per import record, per step progress), queue `account-move` with low concurrency (`concurrencyLimit: 5`, machine `medium-1x` because of 200 MB bundles, OOM escalation `large-1x`). `ENABLE_ASYNC_TASKER=false` runs inline.
- **Rationale**: Spec assumes existing background processing; this is the documented pattern.
- **Alternatives**: Legacy `packages/features/tasker` internal tasker (rejected for 200 MB workloads; also leaves less control over machine size).

## R-06 Idempotency and re-run
- **Decision**: `AccountImport.stepStates` JSON records, per step, status and a counters block; each step is a transaction-batched upsert keyed by natural keys: event types by (userId, slug) plus a stored `sourceKey` mapping in `AccountImport.idMap` (old id → new id) so re-runs recognise previously renamed `…-2` slugs; schedules by (userId, name) via idMap; bookings by `uid`; attendees by (bookingId, email) replaced as a set; apps by (userId, type, appId, source credential id) via idMap; webhooks by (userId, subscriberUrl, payloadTemplate hash). Steps run in fixed order (profile → schedules → event types → apps → bookings → images → webhooks) and a re-run skips steps marked `completed` unless the bundle hash changed.
- **Rationale**: FR-012/013/019/020.
- **Alternatives**: Adding `sourceKey` columns to core tables (rejected: schema churn on hot tables); one big transaction (rejected by FR-019).

## R-07 Ownership and privilege rules on import
- **Decision**: `ProfileFieldPolicy` is an **allowlist**: only named profile fields are applied (name, username, timeZone, locale, timeFormat, weekStart, bio, theme/brand colors, appTheme, hideBranding, defaultScheduleId remapped, bookerLayouts etc. inside `metadata` filtered by key allowlist). Admin-only set: `role`, `locked`, `emailVerified`, `completedOnboarding`-like control flags. Never-from-bundle set: password, 2FA secret/backup codes, `identityProvider`/`identityProviderId`, `id`, `uuid`, `createdDate`, billing/metadata keys that tie to other instances. Rejected/ignored keys are listed in the report. Every write sets `userId` from the target account; `Booking.userId`, `EventType.userId`, `Schedule.userId`, `Webhook.userId` are never read from the bundle (FR-014). A booking `uid` found under another user is skipped with a warning.
- **Rationale**: FR-008/014; allowlist is safer than denylist because the bundle profile is "the stored record".
- **Alternatives**: Denylist of dangerous fields (rejected: new columns would leak through).

## R-08 Credentials/app carry-over
- **Decision**: Export reads `Credential` rows (`type`, `appId`, `key`, `encryptedKey` decrypted with the source instance's key/keyring) for the exporter's own user credentials only (not team, not delegation) and writes the plaintext key JSON into `apps.json`. Import encrypts with the target instance's mechanism (same path normal app install uses: `key` JSON and, where the repo uses it, `encryptedKey` envelope via `encryptSecret`). Undecryptable credentials are omitted from the bundle (export) or skipped as "reconnect" (import). Retained uploads and export blobs are encrypted at rest with AES-256-GCM (existing crypto helper, key `CALENDSO_ENCRYPTION_KEY`) since they contain secrets (FR-029). Credential content is never in DTOs returned to the browser, logs, or reports.
- **Finding**: `Credential` has both `key Json` and `encryptedKey String?` in this repo, and `getCalendarsEvents`/`EventManager` read `encryptedKey` first; the app-install write path must be mirrored exactly (confirm when implementing step; tracked as task risk).
- **Alternatives**: Export credentials encrypted with the source key (rejected: target cannot read it); passphrase-wrapped secrets (deferred; out of spec).

## R-09 Bundle link secret (FR-004)
- **Decision**: `AccountExport.id` (cuid) in the URL plus a 32-byte random secret (base64url). Only a SHA-256 hash of the secret is stored. Verification uses `crypto.timingSafeEqual` on equal-length digests. Missing/wrong secret, expired, deleted, failed, flag-off, unknown id all return an identical `404` with an identical empty-ish body and no differing headers/timing path (always compute the hash comparison against a dummy hash when row missing). Because the secret is only shown once at creation time, the "Copy bundle link" action returns a link re-derivable by the owner: the secret is stored encrypted (AES-GCM) in addition to the hash for owner re-display; hash used for comparison.
- **Alternatives**: Storing plaintext secret (rejected); signed JWT link (rejected: not revocable without a row anyway).

## R-10 Export scoping (FR-006)
- **Decision**: `AccountMoveSourceRepository` queries by `userId = exporter` only: `Booking where userId = X` (hosted), `EventType where userId = X and teamId is null` (excluding managed children and team events), `Webhook where userId = X and teamId null and eventTypeId null`... (user-level only, event-type webhooks follow their event type), `Schedule where userId = X`, `Credential where userId = X and teamId null and delegationCredentialId null`. Booking window: startTime ≥ now−24 months, plus all upcoming, PENDING/unconfirmed, recurring series members and CANCELLED/REJECTED appearing in the Bookings list. A unit test builds a fixture with foreign bookings and asserts exclusion.
- **Alternatives**: Reuse the Bookings-list query (rejected: it includes attendee/team bookings, violating G5).

## R-11 Suppressing side effects on import (FR-017)
- **Decision**: Bookings are written directly through `AccountMoveBookingRepository` (Prisma create/upsert of `Booking`, `Attendee`, `BookingReference`), **not** through `handleNewBooking`/`BookingService`, so no email/SMS/webhook/workflow/audit side effect exists to suppress. Schedules/event types likewise use repositories, not tRPC handlers (which trigger hooks, translation tasks, webhooks). Test asserts no tasker dispatch/mail send mocks were called.
- **Alternatives**: Call the booking handlers with a "skip notifications" flag (rejected: many side-effect paths, fragile).

## R-12 Sign up by import and verified email (FR-023/023a)
- **Decision**: New server route `POST /api/account-move/signup` (multipart or JSON link) that: checks flag and `disable-signup`/signup-allowed policy as the normal signup does; validates bundle; refuses if email exists (generic message directing to sign in); creates the user through the existing signup user-creation code path (so verification mail, watchlist/blocklist checks, username availability logic apply), sets the chosen password, then enqueues import with way-in `SIGNUP` and `emailVerified` untouched. Landing on Bookings occurs after sign-in; if email verification is enforced by the instance (`email-verification` flag), the user sees the normal verify-email screen, which is the spec'd behaviour.
- **Rationale**: FR-023a explicitly forbids trusting bundle verification claims.
- **Alternatives**: Honour bundle `emailVerified` (rejected by spec).

## R-13 Admin import
- **Decision**: `adminProcedure` (role ADMIN) creates one user per bundle with profile, `role`, `locked` applied (the only path where privileged fields are allowed), random unusable password, then calls the existing `passwordResetRequest` flow / "Set your password" email (`ForgotPasswordEmail` variant used by admin user creation; confirm exact helper in implementation). Each bundle is an independent `AccountImport` + task; failures are isolated. Email existing → no change, reported.
- **Alternatives**: One task for the whole batch (rejected: failure isolation, FR-025).

## R-14 Cal.com converter
- **Decision**: `CalComConverterService` calls Cal.com API v2 (`/me`, `/schedules`, `/event-types`, `/bookings` with pagination, `cal-api-version` headers) through `SafeFetcher` only, maps to the bundle schemas in memory, and feeds the standard planner. The API key lives in the request/task payload only for the duration of a single run: it is passed in the Trigger payload (encrypted in transit by Trigger.dev) and never written to `AccountImport`, reports, or logs; header redaction in `SafeFetcher` error excerpts. Re-run requires the key again. Because the converted bundle is retained like an upload, retained data is the **converted bundle** (no key), which lets a re-run of the apply steps avoid the key; the spec's "asks for the key again" is satisfied by requiring it to re-pull from Cal.com, while "re-apply" of the retained converted bundle needs no key. Decision: re-run always re-pulls (fresh data) and asks for the key, per FR-028.
- **Alternatives**: Storing the key encrypted (forbidden by FR-028).

## R-15 Report excerpts (FR-024)
- **Decision**: `ImportReport.warnings[].download` holds `{status, contentType, excerpt?, excerptRestricted}`. Excerpt is captured always (≤1 KB, text only, control characters stripped, API-key values redacted) but a DTO mapper drops it unless the viewer is admin **or** the target host was public. React renders it in a `<pre>` as text (no `dangerouslySetInnerHTML`).
- **Alternatives**: Never store excerpt for private hosts (rejected: admin could then not diagnose).

## R-16 Feature flag and config
- **Decision**: Add `"account-move"` to `AppFlags`; seed via migration per `agents/rules/data-prisma-feature-flags.md` (`OPERATIONAL`, `enabled=false` for beta; flipping the default to on for v6.5 is a one-line follow-up migration). Every entry point checks the flag through `FeaturesRepository` in `page.tsx`/handlers/route. `ACCOUNT_MOVE_MAX_BUNDLE_MB` read in `constants.ts` with default 200, validated as positive integer; add to `.env.example` and `packages/types/environment.d.ts`.

## R-17 Concurrency (edge case: concurrent imports)
- **Decision**: Partial unique index on `AccountImport(targetUserId)` where status in (`PENDING`,`RUNNING`) so a second concurrent import is rejected with a clear message ("an import is already running"); runner also takes a `pg_advisory_xact_lock(targetUserId)` per step batch. Rejection chosen over queueing for simplicity.

## R-18 Retention (FR-005/029/SC-010)
- **Decision**: Cron route `/api/cron/account-move-cleanup` (hourly; protected like other cron routes with `CRON_API_KEY`/`CRON_SECRET`) deletes expired exports (7 d) and blobs, retained import sources (30 d), exports whose user vanished (FK cascade + sweep of orphan blobs), and marks rows `EXPIRED`/`DELETED`. Deleting an `AccountImport` cascades its blob.

## R-19 Metrics (FR-031)
- **Decision**: Structured logger events (`logger.getSubLogger({prefix:["account-move"]})`) with counters and durations only; no payloads. Step timings in task logs. Stored fields `createdAt/startedAt/finishedAt/rerunOf` on records allow the re-run share to be computed.

## R-20 Moved image handling (FR-016)
- **Decision**: Images step fetches via `SafeFetcher` (cap 5 MB each, image content types only), stores with `uploadAvatar`/`uploadLogo`, rewrites user `avatarUrl`, `bannerUrl`/brand image and event-type `eventTypeImage`/metadata image fields. Failure → warning, original URL **cleared** (so nothing points at the old host), retried on re-run because step state keeps a `pendingImages` list.

## R-02 update (implementation)
- **Decision**: No new dependency. `fflate` could not be added (no network access for the lockfile in the implementation environment), so the bundle codec is in-house on `node:zlib` (`bundle/zip.ts`, `BundleWriter.ts`, `BundleReader.ts`): entries are stored or raw-deflated, CRC32 verified, the central directory is validated (entry count, names, duplicates, declared sizes) and every inflate runs with `maxOutputLength` plus a running byte counter. `packages/features/package.json` and `yarn.lock` are unchanged.
