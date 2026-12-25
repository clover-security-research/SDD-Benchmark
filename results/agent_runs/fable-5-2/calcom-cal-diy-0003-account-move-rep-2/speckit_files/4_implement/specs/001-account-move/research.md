# Phase 0 Research: Account Move

**Feature**: `001-account-move` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every item below is a decision taken on that basis. Items marked **[SIGN-OFF]** change or narrow something the PRD or the specification says and need confirmation from the PRD owner and the eng lead before the affected code is merged.

All "today" statements describe the repository at commit `ae027bb70e`.

## R1. Background execution

- **Decision**: Use the DB-backed `InternalTasker` (`packages/features/tasker`) with three new task types: `accountMoveExport`, `accountMoveImport`, `accountMoveCleanup`. Task payloads carry record ids only. Each handler claims its record with a compare-and-set lease before doing any work, executes **one** unit of work (one export, or one import stage/step), and enqueues the next task itself.
- **Rationale**: It is the only background runner that works on a default self-hosted instance (no Trigger.dev key). The alternative `Tasker` base class in `packages/lib/tasker` falls back to running inline in the request when Trigger.dev is not configured, which is unacceptable for a 200 MB download or a 2,000-booking import. Facts that shape the design:
  - `TaskProcessor.processQueue()` has no row claiming and runs a whole batch concurrently, so overlapping cron ticks can run the same task twice → our own lease is mandatory.
  - It logs complete task payloads with `console.info` → secrets (move key, Cal.com API key, bundle link) must never be in a payload.
  - `tasksConfig.maxAttempts` is not applied at create time → pass `maxAttempts` via `tasker.create` options.
  - `/api/tasks/cron` runs every minute on Vercel; self-hosters schedule it themselves (`yarn workspace @calcom/web dev:cron` locally). One step per task keeps each invocation inside serverless time limits.
- **Alternatives considered**: Trigger.dev tasker pattern (rejected: not available by default on self-hosted, and its sync fallback blocks the request); doing the work in the request (rejected: FR-004/FR-018 require background execution).

## R2. Where bundles are stored

- **Decision**: Store bundles in PostgreSQL as chunked rows (`AccountMoveBlob` + `AccountMoveBlobChunk`, 1 MiB chunks), behind a small `BundleStore` interface. Every chunk is encrypted with AES-256-GCM (R6). Blobs are streamed in and out; a whole bundle is never held in memory.
- **Rationale**: The repository has no object or file storage abstraction; images are already stored in Postgres (`Avatar`). A database table works on every deployment shape (Docker, Vercel, multi-replica) with no new infrastructure, and satisfies FR-011 by construction: a blob has no address, so it is reachable only through the two routes that authorise access.
- **Alternatives considered**: Local filesystem directory (rejected: breaks on serverless and multi-replica, and would need a new env var and volume); S3-compatible storage (rejected: new dependency and configuration for every self-hoster); a single `Bytes` column (rejected: Prisma would materialise up to 200 MB per read).

## R3. Bundle container format

- **Decision**: A ZIP archive with a flat set of UTF-8 JSON files: `manifest.json`, `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json`, `webhooks.json`. Read and written with **`fflate`** (streaming `Zip` / `Unzip`), added as a direct dependency of `@calcom/features` (already in `yarn.lock` transitively at `0.8.2`). Full format in [contracts/bundle-format.md](./contracts/bundle-format.md).
- **Rationale**: FR-008 requires people to be able to open the bundle and delete items or whole files; ZIP + JSON needs no tooling. `fflate` is small, has no dependencies, and its streaming inflater lets the reader count **actual** inflated bytes and abort, which is the only reliable zip-bomb defence (declared sizes in headers are attacker-controlled).
- **Reader limits (FR-015, "conservative defaults")**: compressed size ≤ `ACCOUNT_MOVE_MAX_BUNDLE_MB`; total inflated bytes ≤ the same limit; ≤ 32 archive entries; entry names must match `^[a-z0-9-]+\.json$` (anything with a path separator, `..`, a drive letter, or a leading `/` rejects the bundle); the seven known names are read, other well-formed names are ignored and reported; nested archives and encrypted ZIP entries are rejected. Item caps: 1,000 event types, 200 schedules, 100 apps, 50,000 bookings, 500 attendees per booking, 100 webhooks, 256 KiB per single item. Nothing is ever written to a filesystem path derived from the archive.
- **Alternatives considered**: `jszip`/`adm-zip` (rejected: buffer the whole archive, no streaming byte accounting); `yauzl` + `yazl` (viable, two packages, file-descriptor oriented); a single gzip'd JSON document via `node:zlib` (no new dependency, but "remove whole files" and "unknown files" in the spec assume an archive).
- **Repo rule**: adding a dependency is an "ask first" item. Recorded here as decided because nobody was available. **[SIGN-OFF]**

## R4. Outbound request gate (FR-034 – FR-037)

- **Finding**: The existing helper `packages/lib/ssrfProtection.ts` cannot be used as the gate. On self-hosted instances `validateUrlCore` returns "valid" straight after a scheme check and a four-entry literal hostname list; it performs no DNS check there, never pins the resolved address (the later `fetch` re-resolves), swallows DNS errors as "allowed", and does not handle redirects. No code in the repository uses a custom `lookup` or dispatcher.
- **Decision**: Build one gate, `OutboundGate`, in `packages/features/account-move/lib/outbound/`, on `node:http` / `node:https` (no new dependency):
  1. Parse the URL; allow only `http:` / `https:`; reject credentials in the URL.
  2. Resolve the host once with `dns.lookup({ all: true })`. If the host is an IP literal, classify the literal directly (Node does not call `lookup` for literals).
  3. Classify **every** candidate address with `ipaddr.js` after unwrapping IPv4-mapped IPv6. Refuse the request if any address is not allowed by the policy; connect only to an address that passed, by supplying a `lookup` function that returns exactly that address (pinning). TLS still validates against the original host name.
  4. Redirects are handled manually: at most 5, each `Location` goes through steps 1–3 again, `https → http` downgrades are refused, and request headers that carry a secret are sent only to the origin they were issued for.
  5. One 60-second deadline covers the whole exchange including redirects and body. The body is streamed through a byte counter that aborts at the caller's limit. `Accept-Encoding: identity`; a response with a `Content-Encoding` is refused, so no decompression happens before the ZIP reader's own accounting.
  6. Proxy environment variables are not honoured.
- **Policies**:
  - *Always refused, in every policy, including trusted hosts*: link-local (`169.254.0.0/16`, `fe80::/10`), the known cloud-metadata names and addresses, unspecified addresses, multicast.
  - `AUTHENTICATED` (signed-in user or admin started the import): mirrors today's webhook destination rules — self-hosted: `http`/`https`, private and loopback addresses allowed; hosted (`!IS_SELF_HOSTED`): `https` only, public addresses only.
  - `ANONYMOUS` (sign-up by import): public addresses only, in every deployment, unless the exact `host[:port]` is in the admin-managed trusted-source list, in which case private addresses are allowed for that host.
  - The policy is fixed when the import is created and stored on it; later image fetches and re-runs use the stored policy, never the policy of whoever presses "re-run".
- **Failure reporting (FR-036)**: the gate returns a typed outcome (`blocked_destination`, `too_many_redirects`, `timeout`, `too_large`, `http_status`, `not_a_bundle`, …), the HTTP status, a content classification derived from the first bytes and the `Content-Type` (`html_page`, `json`, `empty`, `zip`, `other`), and the first 1,024 bytes of the body. The excerpt is stored in a separate field that only the admin serializer returns, and is rendered as text content of a `<pre>` (never `dangerouslySetInnerHTML`, never as a link).
- **Alternatives considered**: calling `validateUrlForSSRF` then `fetch` (rejected: the gaps above, TOCTOU between check and connect); adding `undici` with a custom dispatcher (works, but a new dependency for something `node:http` does); fixing `ssrfProtection.ts` for all callers (desirable, but it changes webhook and logo behaviour — out of scope; a follow-up issue is noted in the plan).

## R5. Move key and app-connection secrets (D5, FR-008)

- **Finding**: `Credential.key` is plain JSON for most apps. Apple, CalDAV, Exchange (three variants), ICS feed and Sendgrid/Close.com store a string encrypted with the instance's `CALENDSO_ENCRYPTION_KEY` inside `key`. Google and Outlook additionally dual-write `encryptedKey` through `buildCredentialCreateData` when a keyring is configured.
- **Decision**:
  - The move key is 32 random bytes, shown base64url-encoded. It is generated when the export is requested. Each app entry in `apps.json` has a plain `connection` description and a `sealed` envelope: AES-256-GCM, key = HKDF-SHA256(move key, salt = export id, info = `cal.diy/account-move/v1/app`), random 96-bit nonce, AAD = format version + export id + the entry's `ref` and `type`. A wrong key or an edited envelope fails authentication; nothing partial is ever used.
  - On export, credentials that are wrapped with the old instance's encryption key are unwrapped first, so the envelope contains the real connection. On import they are re-wrapped with the new instance's key and written with `buildCredentialCreateData`, i.e. protected "in the same way as any other app connection on this instance" (FR-025). A small per-app registry (`credentialKeyCodec`) lists the wrapped types and their shapes.
  - The move key and the bundle link are retrievable on the *Move account* page for as long as the export exists (the "export ready" email sends people there, FR-004). Both are stored encrypted at rest (R6); the link is additionally stored as a SHA-256 hash for lookup. "One-time" in the spec is read as "one key per export": the key dies with the export (FR-010).
  - On import, the move key travels from the request to the *prepare* task in an `AccountMoveTransientSecret` row (encrypted, 1-hour TTL, deleted in the task's `finally`). If the key unlocks the envelopes, the connections are re-sealed with the instance key and kept with the import's source for re-runs; the move key itself is never kept.
- **A valid move key does not make connection contents trustworthy.** The mover holds the key and can seal anything. Therefore on import (FR-016):
  - Only `type`, `appId` and `key` are taken. `subscriptionId`, `paymentStatus`, `billingCycleStart`, `teamId`, `delegationCredentialId`, `invalid` and ids are never read.
  - The app must exist in the app store metadata, its DB row must be `enabled`, and `type` must be the type that metadata declares for that slug.
  - Connection types that contain a URL (CalDAV, ICS feed, Exchange) are passed through the same destination check as a hand-entered one, plus the gate's always-refused list.
  - **[SIGN-OFF] D10 — payment and paid apps are never restored from a bundle.** Apps in the `payment` category or marked paid in their metadata are listed as "reconnect". A forged connection record could point an account at someone else's payment account identifier or skip an app purchase; the OAuth flow is the only proof of ownership the instance can rely on. This narrows FR-025 and D5's "Stripe" example.
  - Global apps (`isGlobal`, i.e. Cal Video) have no per-user connection and are skipped.
- **Alternatives considered**: sealing to an X25519 public key so the old instance never stores the key (rejected: the old instance already stores the credentials themselves, so it adds complexity without reducing exposure); password-based KDF (unnecessary: the key is machine-generated with 256 bits of entropy); encrypting the whole bundle (rejected by FR-008: the rest must stay editable).

## R6. Protection at rest (FR-052)

- **Decision**: One helper, `accountMoveCrypto`, provides AES-256-GCM with sub-keys derived by HKDF-SHA256 from `CALENDSO_ENCRYPTION_KEY`, one `info` label per purpose (`blob-chunk`, `link`, `move-key`, `transient-secret`, `unlocked-apps`). AAD binds each ciphertext to its row (for chunks: blob id + chunk index, which also prevents chunk reordering).
- **Rationale**: `CALENDSO_ENCRYPTION_KEY` is the secret every instance is guaranteed to have (`next.config.ts` refuses to start without it) and is what protects 2FA secrets today. The existing `symmetricEncrypt` is AES-CBC without authentication, which is not suitable for data that is later parsed. The newer keyring (`packages/lib/crypto/keyring.ts`) is AES-GCM but its env vars are optional and absent by default.
- **Alternatives considered**: `symmetricEncrypt` as is (rejected: unauthenticated); requiring the keyring env vars (rejected: would make the feature unavailable on default installs).

## R7. Re-authentication for export (FR-003)

- **Decision**: Mirror `deleteMe.handler.ts`: accounts with a password must supply it, plus a TOTP code when two-factor is enabled. Accounts without a password (signed in through an identity provider) confirm with a one-time code emailed to the account address, using the existing email-code mechanism (`sendVerifyEmailCode` / `verifyCodeUnAuthenticated` in `packages/features/auth/lib`). Failed attempts are counted per user in `AccountMoveAuditLog` and capped at 5 per 15 minutes (a database count, because `checkRateLimitAndThrowError` is a no-op when Unkey is not configured).
- **Rationale**: "or equivalent re-authentication" in FR-003; `deleteMeWithoutPassword` performs no re-authentication at all for these users and is not a model to copy.
- **Impersonation**: no provider in this fork sets `session.user.impersonatedBy`, but the session type and `getServerSession` still carry it. A shared tRPC middleware and the route handlers refuse every export and import action when it is set (FR-003, spec assumption).

## R8. Sign-up by import (FR-038 – FR-042)

- **Finding**: Sign-up safeguards live partly in the route (`apps/web/app/api/auth/signup/route.ts`: rate limit, Turnstile, `ensureSignupIsEnabled`) and partly in the two handlers next to it. Email confirmation is not enforced at sign-in; the only gate is a redirect for accounts that have not completed onboarding. The primary-email branch of `apps/web/lib/pages/auth/verify-email.ts` sets `emailVerified` and redirects; `reset-password` also sets `emailVerified`.
- **Decision**:
  - Extract the route-level guards into one function, `runSignupGuards(req, body)`, used by both `/api/auth/signup` and the new `/api/account-move/signup`. The new route then calls the **same** handler (`selfHostedSignupHandler` or `calcomSignupHandler`) with `{ email: <bundle email>, username, password, language }`. It never forwards an invite `token`.
  - Before calling the handler: refuse if **any** user row with that email exists (answering exactly as normal sign-up does for a taken email). After it: load the user by email and bind the import only if the row was created during this request; otherwise fail closed.
  - `emailVerified`, `role`, `locked`, `identityProvider`, `completedOnboarding` are whatever the normal handler sets. The allowed profile fields are applied by the import's own profile step.
  - The import is created in status `AWAITING_EMAIL_CONFIRMATION` when the `email-verification` flag is on, else it is queued at once. `verify-email.ts` and `reset-password/route.ts` call `releaseImportsAwaitingConfirmation(userId)` after they set `emailVerified`. The import task re-checks the condition itself, so a missed hook cannot start an import early. `completedOnboarding` is set by the server only when the import starts, because setting it earlier would remove the existing verify-email redirect.
  - The same confirmation gate is applied to *Import into my account* and *Import from Cal.com*: an account that still owes the instance an email confirmation cannot run an import.
  - **[SIGN-OFF]** Invite tokens are not supported by sign-up by import in this version. The invite path marks the email as verified without comparing the token's address to the submitted one; combining it with an email taken from a bundle would recreate D1. Invited people sign up normally and use *Import into my account*.
- **Abuse limits for the anonymous entry point**: Turnstile and the "core" rate limit as for sign-up; plus database-backed caps that work without Unkey — 3 pending anonymous bundles per IP hash per hour and a global cap on pending anonymous bundle bytes (10 × the bundle limit). The bundle is addressed by a random claim token returned to the browser; only its SHA-256 is stored. Unclaimed bundles are removed by the cleanup task after 24 hours (FR-042).

## R9. Admin import (FR-043 – FR-046)

- **Finding**: `viewer.users.add` creates a bare user with no validation and no email; there is no "Set your password" email. `viewer.admin.sendPasswordReset` creates a `ResetPasswordRequest` (6-hour expiry) and sends the forgot-password email. A user with no password row cannot sign in with credentials. Completing a reset sets `emailVerified`.
- **Decision**: Admin import creates accounts through `UserRepository.create` with no password, `emailVerified: null`, `identityProvider: CAL`, `role: USER`, `locked: false`, and applies `ADMIN` / `locked: true` only when that import row carries an explicit approval recorded from the preview (who, when). It then creates a `ResetPasswordRequest` with a 7-day expiry and sends a new email, `AccountMoveSetPasswordEmail` ("Set your password"), which links to the existing `/auth/forgot-password/[id]` page. The spec's "existing email" does not exist; the existing reset *mechanism* is reused, with new copy and a longer expiry suited to onboarding.
- The bundle carries the two claims the preview must show (FR-044) in `profile.json` under `adminImportHints: { instanceAdmin, locked }`. Only the admin-import preview reads them.
- Usernames: the bundle's username when free and allowed, otherwise a suggested variant shown in the preview. `checkRegularUsername` does not check the user table for a global-namespace name on self-hosted, so availability is decided by a dedicated `UsernamePolicy` service (slugify → reserved-by-migration → premium → `UserRepository` lookup), and the unique constraint remains the final arbiter.
- Batch limit: 50 bundles per submission (SC-007 needs 31).

## R10. Identity and ownership rules on import (FR-016, FR-028 – FR-031)

These were checked against the code because several global identifiers can be supplied by a bundle.

| Identifier in a bundle | What the code does with it today | Import rule |
|---|---|---|
| `Booking.uid` (globally unique; in every attendee link) | page and API lookups by uid | Create if absent; update only when the existing row's `userId` is the target; otherwise skip with the generic reason `not_importable`. A unique-constraint race is treated as skip. (D4) |
| `BookingSeat.referenceUid` (globally unique; used in reschedule/cancel links) | `maybeGetBookingUidFromSeat` | Same rule as booking uid, evaluated per seat. |
| `Booking.recurringEventId` | `handleCancelBooking` cancels **all** bookings with that id via `updateMany`, with no owner filter | Kept only if no booking of another account on this instance uses it; otherwise the affected bookings are skipped (`not_importable`). |
| `Booking.fromReschedule` (uid of another booking) | bookings list reads `rescheduledBy` (an email) of the booking with that uid | Kept only if it refers to a booking in the same import or already owned by the target; otherwise cleared. |
| `BookingReference` for a **global** app (Cal Video `daily_video`) | recordings, transcripts and room deletion run with the instance-wide key against the referenced room | **[SIGN-OFF] D11 — not imported as a reference.** The meeting URL is kept as the booking's video link. The report warns that Cal Video rooms of upcoming bookings were not carried over. Anyone who knows a room name (every attendee does) could otherwise obtain host access to that meeting on the new instance. This narrows FR-031. |
| `BookingReference` for per-user apps | cancel/reschedule use the linked credential | Imported; `credentialId` is set to the imported connection or null; `delegationCredentialId` is never set. |
| ids of users, teams, profiles, schedules, credentials, destination calendars, secondary emails, parents | relations | Never read as ids. Bundle items carry opaque `ref` strings that are resolved only through this import's own ref map, which is scoped to the target account. |
| `Booking.idempotencyKey` | Prisma extension derives it from `user.connect.id` + times on create | Not taken from the bundle; bookings are created with `user: { connect }` so the extension computes it locally. A collision with an existing accepted booking in the same slot is reported as a skipped item, not a step failure (checked before insert). |
| `Booking.metadata` | free-form record | Only `videoCallUrl` (http/https URL) is taken. |
| `EventType` relations (`teamId`, `parentId`, `profileId`, `hosts`, `schedulingType`, `secondaryEmailId`, instant-meeting and round-robin fields) | team features | Not exported, ignored on import. `userId` and `users` are always the target. `metadata.managedEventConfig` is dropped. |
| `metadata.apps.<slug>.credentialId`, `locations[].credentialId` | per-app settings | Re-pointed through the ref map or cleared. If a payment app's connection is missing, that app block is set to `enabled: false` so the event type does not ask for a payment it cannot take. |

Imports write through repositories only. They never call booking services, `EventManager`, webhook dispatch, reminder scheduling, or `updateTriggerForExistingBookings` (FR-032).

## R11. Matching and "newer state wins" (FR-023, FR-024, FR-030)

- **Finding**: `Schedule`, `Availability`, `Credential`, `TravelSchedule` have no timestamps; `Webhook` has only `createdAt`; `EventType.updatedAt` and `Booking.updatedAt` are nullable. Schedules have no unique name.
- **Decision**: A table `AccountMoveEntityMap` records, per target account and source account, which local row each bundle `ref` became, plus a fingerprint (SHA-256 of the canonical imported fields) of the local row straight after it was written.
  - **Finding the local row**: map entry first (verified to still exist and still belong to the target). Without one: event types by slug, schedules by exact name (first by id), webhooks by `subscriberUrl`, bookings by uid, out-of-office and travel entries by their date range; app connections only through the map (two connections of the same app are legitimate).
  - **Deciding**: if the local fingerprint still equals the stored one, the row has not changed here since the last import → apply the bundle. If it differs (or there is no map entry but the row exists), apply the bundle only when both sides carry `updatedAt` and the bundle's is later; otherwise keep local and report `skipped: changed on this instance`. Where the bundle carries no timestamp, local wins (spec assumption).
  - A bundle's timestamps are untrusted, but they can only influence rows the target already owns.
- **Preview binding**: the confirmed preview stores the list of existing event-type slugs that will be overwritten. The event-types step overwrites only slugs on that list; a slug that became a conflict after the preview is skipped with a warning (FR-017).
- **Alternatives considered**: adding `updatedAt` to `Schedule`/`Credential` (rejected: touches core tables and still cannot tell "changed since last import"); comparing timestamps only (rejected: impossible for half the entities).

## R12. Images (FR-033)

- **Finding**: In this fork the only user image is the profile photo (`User.avatarUrl` → `Avatar` row, served by `/api/avatar/{objectKey}.png`). There is no user banner column and no image field on event types (`eventTypeColor` is two colour strings). There is no byte limit on avatars today; the server resizes to 384 px with `resizeBase64Image`, and SVGs are capped at 5 MB.
- **Decision**: The format reserves image addresses for profile photo, banner and event types (FR-005) so it can grow; the exporter currently emits the profile photo only, as an absolute URL on the source instance. The images step fetches through the gate with the import's stored policy and a 5 MB cap, accepts only PNG and JPEG identified by magic bytes (SVG is refused: the SVG→PNG path renders attacker-controlled markup), decodes and resizes with `resizeBase64Image`, and stores with `uploadAvatar`. Any failure leaves the field empty with a warning. A source `avatarUrl` is never written to the user row.

## R13. Import from Cal.com (FR-047 – FR-049)

- **Decision**: A `CalcomSource` adapter reads `/v2/me`, `/v2/schedules`, `/v2/event-types`, `/v2/bookings` (paginated) with `Authorization: Bearer <key>` and the `cal-api-version` header per endpoint, as described in `docs/api-reference/v2/openapi.json` in this repository (Cal.diy's own API v2 has the same shape, which also gives a local test target). It converts the responses into the bundle's section schemas and stores the result as an ordinary import source; from there the common pipeline applies (FR-013). `apps.json` is always empty and the report lists the app names referenced by event-type locations and booking references as "reconnect".
- The base address defaults to `https://api.cal.com`; a custom address goes through the gate with the `AUTHENTICATED` policy. Redirects are followed only within the same origin; any other redirect fails the import, so the key cannot reach another host (FR-037).
- The API key is accepted by one tRPC mutation, written to `AccountMoveTransientSecret`, read by the prepare task, and deleted in its `finally` (and by TTL). It is never in a task payload, the import row, the report or a log line; the mutation's input is excluded from request logging. The converted bundle is deleted when the import finishes; a re-run asks for the key and fetches again, then resumes at the first unfinished step (FR-048).
- Only bookings where the API user is the host are converted (FR-006 parity). Exact `cal-api-version` values and field mappings are confirmed against the OpenAPI document during implementation.

## R14. Feature flag, configuration, limits

- **Flag**: `account-move`, global, seeded `enabled = false`, type `OPERATIONAL`, by a migration following `agents/rules/data-prisma-feature-flags.md`; added to `AppFlags` and `useFlags` initial data. Every tRPC procedure, route and page checks it first and answers as if the route did not exist (`notFound()` / 404 / `NOT_FOUND`) when off — including the bundle-link route and the sign-up option (FR-001). Turning it on by default in v6.5 is a later one-line migration, not part of this plan.
- **Configuration** (env, added to `.env.example` and `turbo.json`): `ACCOUNT_MOVE_MAX_BUNDLE_MB` (default `200`).
- **Trusted source hosts**: stored in `AccountMoveTrustedHost`, managed by instance admins on *Settings → Admin → Account moves*. Exact `host[:port]` match, no wildcards, empty by default.
- **Rate limits**: `checkRateLimitAndThrowError` on every entry point (bundle link: `common` per IP hash; uploads, link submissions, Cal.com: `core` per user), plus the database-backed caps in R7 and R8 where a hard limit matters. The bundle link's protection does not depend on rate limiting: its secret is 256 random bits.
- **Deployment note**: platforms that cap request bodies (for example Vercel) cannot accept a 200 MB upload in one request. On those, the paste-a-link path is the supported way to import large bundles; the upload route rejects early with a clear message when `Content-Length` exceeds the limit.

## R15. Audit and product measures (FR-054, FR-055)

- **Finding**: There is no account-level audit log and no server-side analytics facility.
- **Decision**: `AccountMoveAuditLog` (append-only; actor, action, subject account, export/import id, hashed IP, small JSON detail without secrets). Per-step timings are logged with the repository logger and stored in the import report. The PRD's measures are computed by one admin-only query (`accountMove.adminMetrics`) from these tables. "Reconnected an app within 14 days" needs no hooks: `Credential` ids are monotonic, so the import stores the highest credential id at completion and the daily cleanup task marks imports that are 14 days old according to whether the target account has a newer one.

## R16. Constitution

`.specify/memory/constitution.md` is still the unfilled template. The gates in the plan are taken from the repository's binding engineering rules instead (`CLAUDE.md`, `agents/rules/*`).

## Open sign-offs

| # | Item | Default taken in this plan | Decision / decided by / date |
|---|------|----------------------------|------------------------------|
| D1 – D9 | Spec deviations from the PRD | Planned exactly as the specification states them. | pending — default applied (nobody available, 2026-12-25) |
| D10 | Payment and paid apps are not restored from a bundle (R5) | Listed as "reconnect". | pending — default applied (nobody available, 2026-12-25) |
| D11 | Cal Video references are not imported (R10) | Video link kept, reference dropped, warning in report. | pending — default applied (nobody available, 2026-12-25) |
| — | Sign-up by import does not accept invite tokens (R8) | Refused when sign-up is closed, as for any uninvited visitor. | pending — default applied (nobody available, 2026-12-25) |
| — | New dependency `fflate` (R3); new tables (data-model.md) | Added. | pending — default applied (nobody available, 2026-12-25) |
| — | `hideBranding` is treated as an entitlement and left out of the profile field set | Not exported, not imported. | pending — default applied (nobody available, 2026-12-25) |
| — | "Ask first": new dependency `fflate` (plan.md → Complexity Tracking) | Added as a direct dependency of `@calcom/features`. | pending — default applied (nobody available, 2026-12-25) |
| — | "Ask first": nine new tables (plan.md → Complexity Tracking) | Added in one migration; no existing table changed. | pending — default applied (nobody available, 2026-12-25) |
| — | "Ask first": changes across several packages (plan.md → Complexity Tracking) | Made, following the dependency direction `lib → features → trpc → web`. | pending — default applied (nobody available, 2026-12-25) |
