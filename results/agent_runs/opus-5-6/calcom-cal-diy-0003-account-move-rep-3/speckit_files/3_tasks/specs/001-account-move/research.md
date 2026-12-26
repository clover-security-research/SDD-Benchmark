# Research: Account Move

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading this checkout. The PRD is not in the repository, so where the spec's checklist refers to it for file paths or a data model, the choices below replace it. Nobody was available for questions; every open point was decided here.

## R-1 Bundle container

- **Decision**: A `.calmove` file is gzip-compressed NDJSON (UTF-8, one JSON object per line). The first line is the manifest; every other line is `{ "section", "data" }`. Only `node:zlib` is used. Format: [bundle-format.md](./contracts/bundle-format.md).
- **Rationale**: It streams in constant memory in both directions, so 200 MB is not a memory problem. There is one decompressed-byte counter to enforce and there are no archive paths to sanitise. It needs no new dependency (adding one is "ask first"). A holder can still inspect, edit or remove sections, which the spec expects.
- **Alternatives considered**: ZIP with one JSON file per section (the PRD apparently names a `profile.json`): needs a ZIP reader for hostile input, and none is a direct dependency. A single JSON document: must be fully parsed in memory. `tar.gz`: a dependency with no benefit for one record stream.

## R-2 File storage

- **Decision**: Store bundles in PostgreSQL: `AccountMoveFile` plus `AccountMoveFileChunk` rows of at most 4 MB (`Bytes`). Browser uploads arrive as the same 4 MB chunks.
- **Rationale**: The repository has no object storage; avatars are already stored in PostgreSQL. A local disk does not work with several replicas or on serverless hosting. Foreign keys with `onDelete: Cascade` remove files when an account is deleted, whichever of the several delete paths is used (`deleteMe`, `deleteMeWithoutPassword`, admin delete). Small chunks also pass common proxy and platform body limits.
- **Alternatives considered**: S3 (new dependency and mandatory configuration for self-hosters); local disk; one `Bytes` column per bundle (a 200 MB value would be loaded whole).

## R-3 Background execution

- **Decision**: Follow the repository's Tasker pattern (`packages/features/calendars/lib/tasker`). Trigger.dev runs the job when configured; otherwise the sync tasker runs it in the web process. Work is started only from App Router route handlers, wrapped in `after()` from `next/server`, so the response is immediate. A database lease on each export or import makes execution exclusive, and a cron route resumes jobs whose lease expired.
- **Rationale**:
  - The internal `Task` queue polls once a minute, which alone uses up SC-002's one-minute budget. It also does not claim tasks, so a job running past the next poll is started twice, and it prints full payloads to the log.
  - The sync tasker executes inline. Without `after()` the user would wait for the whole import.
  - tRPC is served from `pages/api/trpc`, where `after()` is not available. That is why operations that start work are route handlers and everything else is tRPC.
  - Task payloads contain only `{ exportId }` or `{ importId }`, because `Tasker.dispatch` logs its arguments.
- **Consequences**: Self-hosted installations without cron still work. Expiry is checked on every read, and creating an export or import also sweeps stale rows. Only automatic resumption after a crash needs cron; without it the user presses **Re-run**.
- **Alternatives considered**: `InternalTasker` only; fire-and-forget promises from tRPC handlers.

## R-4 Move code and connection encryption

- **Decision**: The move code is 130 random bits, shown as grouped Crockford base32. An AES-256-GCM key is derived with HKDF-SHA256 from the code and a per-bundle salt. Each connection is encrypted separately, with its bundle ID, source ID and app slug as associated data. The derived key (never the code) is stored encrypted with `symmetricEncrypt` and `CALENDSO_ENCRYPTION_KEY` only while a job needs it, and is cleared when the job ends in any way.
- **Rationale**: The secret is system-generated with high entropy, so a slow password hash adds nothing. `symmetricEncrypt` is unauthenticated AES-CBC, which is not suitable inside a file its holder can edit. GCM also tells a wrong code apart from a damaged entry. Clearing the key implements D-12.
- **Alternatives considered**: User-chosen passphrase (guessable, FR-008); encrypting the entire bundle (contradicts the spec, which leaves the rest readable).

## R-5 Bundle link

- **Decision**: `GET /api/account-move/bundles/{exportId}?key={secret}`, with a 256-bit secret. The database holds a SHA-256 hash for constant-time comparison and an encrypted copy, so **Copy bundle link** keeps working. The route sends `Cache-Control: private, no-store` and `Referrer-Policy: no-referrer`. All failures return an identical 404.
- **Rationale**: The secret is in the query string because the existing `sanitizeUrlForLog` keeps the path and removes the query. The stored display form of a source link is likewise origin and path only.
- **Log leaks found**: `defaultResponderForAppDir` puts the full `req.url` into a performance measure and into some error bodies, so this route **must not** use it. Sentry's HTTP integration records request URLs, so `apps/web/sentry.server.config.ts` needs scrubbing of `key` for this path in both error and transaction events. The access log of a reverse proxy is outside the application's control; the self-hosting notes must mention it.

## R-6 Outbound requests

- **Decision**: Add `packages/lib/safeFetch.ts`, built on `node:http`/`node:https`. Its custom `lookup` validates every resolved address and connects to exactly that address. Literal IPs are checked before connecting. Redirects are followed manually, at most 5, each re-validated. It enforces a 60-second total deadline and a streaming byte limit. Two policies:

  | Policy | Used for | Private addresses and `http` |
  |---|---|---|
  | `authenticated` | settings, admin, Cal.com | only when `IS_SELF_HOSTED`, as for webhooks |
  | `anonymous` | sign-up by import, including its images and later re-runs | refused, except hosts in `ACCOUNT_MOVE_ALLOWED_SOURCE_HOSTS` |

  Both always refuse link-local ranges and known metadata addresses (IPv4, IPv6, and IPv4-mapped forms), also after DNS resolution.
- **Rationale**: `validateUrlForSSRF` is insufficient here. On self-hosted instances it returns before any DNS check, so a host name pointing at a metadata address passes. It resolves separately from the later connection, permits requests when DNS fails, and knows nothing about redirects. `ssrfProtection.ts` keeps its behaviour for current callers and exports its range helpers.
- **Allow-list**: an environment variable, because it is a deployment-level network decision. It never permits metadata addresses.
- **Cal.com key**: `safeFetch` drops credentials and fails on any redirect that changes origin when a request carries an `Authorization` header.
- **Alternatives considered**: `undici` with a custom dispatcher (not a direct dependency); validating and then calling `fetch` (DNS rebinding).

## R-7 Portable profile settings

- **Decision**: One registry classifies every scalar column of `User` as `portable`, `review-only` or `excluded`, and every key of `userMetadata` as `portable` or `excluded`. A unit test compares it with `Prisma.UserScalarFieldEnum` and the Zod shape and fails on anything unclassified. The import schema is built from the same registry. Classification: [data-model.md](./data-model.md#portable-profile-settings).
- **Rationale**: Implements FR-007 and FR-020 from a single list, so export and import cannot disagree.

## R-8 Reusing ordinary sign-up

- **Decision**: Extract the checks and handler selection of `apps/web/app/api/auth/signup/route.ts` into a shared function used by both routes. The new route, `/api/auth/signup/import`, passes email and username from the staged bundle and the password from the form, and never accepts a team-invite `token`. It is added to the matcher in `apps/web/proxy.ts`, because the edge "sign-up disabled" check only matches the exact existing path. Usernames that need payment are refused, and the person chooses another.
- **Rationale**: Bot check, watchlist lock, account review, reserved names, password policy and the email-exists answer then stay identical by construction (FR-033). The token path can update an existing invited account, which FR-033 forbids here.

## R-9 Email confirmation versus onboarding state

- **Finding**: `checkOnboardingRedirect` and `useRedirectToOnboardingIfNeeded` only consider email confirmation while `completedOnboarding` is false. An import that sets `completedOnboarding` would therefore let an unconfirmed person skip the confirmation page, violating FR-034.
- **Decision**: For sign-up by import, set `completedOnboarding` only when the `email-verification` flag is off or `emailVerified` is set. Otherwise the `verify-email` handler sets it after a successful confirmation and sends the person to the import progress page, which continues to `/bookings/upcoming` once finished. `completedOnboarding` is not portable.

## R-10 Accounts created by an admin import

- **Decision**: Use `UserCreationService`, extended with an additional `locked` input that is OR-ed with the watchlist result, and without a password. Send the email through the existing `passwordResetRequest`. Role is a separate, audited step (R-16).
- **Rationale**: Credentials sign-in refuses accounts without a password, and SSO linking refuses unconfirmed `CAL` accounts. The reset-password route sets `emailVerified`, so following the link proves control of the address (FR-037).
- **Notes**: The email's current text says "reset password"; the spec calls it "Set your password". It is reused unchanged. Its link lasts 6 hours; afterwards the person uses "Forgot password", which the admin report explains.

## R-11 Recognising items on repeat imports

- **Decision**: Keep a ledger, `AccountMoveItem`, per target account, keyed by source account, item kind and source ID. The source account is identified by the old `User.uuid`, not the instance address. Lookup order: ledger, then natural key (event-type slug, booking uid, webhook URL, calendar IDs), then create. The ledger is kept for the life of the account; it holds only IDs and hashes.
- **Rationale**: Schedules, travel schedules and out-of-office entries have no natural key. The instance address can change between two exports (for example after DNS is switched), which would duplicate everything. The ledger also remembers "keep both" (`-2`) choices and survives a renamed slug. Imports expire after 30 days; idempotency must not.
- **Trust**: A ledger row never authorises a write. Every update also filters on `userId = target`.

## R-12 Bookings changed on the new instance

- **Decision**: After writing a booking, store a fingerprint of its host-visible state (status, times, location, reasons, no-show, attendees, seats). A repeat import locks the row, recomputes the fingerprint and skips the booking if it differs. A booking the target already hosts but that has no ledger row is updated only if its `updatedAt` is not later than the bundle's export time.
- **Rationale**: `Booking.updatedAt` alone is not enough: attendee and seat changes do not touch it. References are left out because reconnecting an app changes them.

## R-13 Booking links that reach other accounts

Accepting booking fields as they are would let an edited bundle affect other people's data. Confirmed in the code:

| Field | What happens today | Import rule |
|---|---|---|
| `recurringEventId` | `handleCancelBooking` and `confirm.handler` update **all** bookings with the same value, without filtering by host | Keep only if no booking of another host uses it; otherwise replace with a new ID, consistently within the bundle, and warn |
| `fromReschedule` | The other booking's page resolves "rescheduled to" and "rescheduled by" through it | Keep only if it names a booking in the same bundle or already hosted by the target |
| `references[].credentialId`, `destinationCalendar.credentialId` | Looked up by ID without an owner check | Map through the ledger to an imported connection, or null |
| Cal Video references | Use the instance-wide Daily key; `/video/{uid}` can mint an owner token for the named room, and cancelling deletes it | Drop `meetingPassword`; drop the reference if another host's booking uses the same room; warn |
| `idempotencyKey`, `oneTimePassword` | Globally unique; the latter authorises confirming a booking | Never exported, ignored on import, newly generated where needed |
| `userPrimaryEmail` | Receives organiser email | Always the target account's email |

`uid` and seat `referenceUid` are preserved (FR-025), subject to D-6.

## R-14 Avoiding messages after import

- **Decision**: Write through dedicated repository methods, not booking services, so no email, webhook, SMS or calendar code runs. For pending bookings also insert `ReminderMail` rows for the intervals that have already elapsed.
- **Rationale**: The `bookingReminder` cron emails organisers about pending bookings older than 3, 24 and 48 hours based on `createdAt`. Imported pending bookings would trigger these at once. Scheduled webhook triggers are created only by booking services and by enabling a webhook, so imported (disabled) webhooks stay silent until the user enables them.

## R-15 App connections

- **Decision**: A registry assigns every app in `appStoreMetadata` one of three policies, enforced by a unit test:
  - `no-secret`: installation marker or per-user settings only; restored without a test.
  - `probe`: has a read-only check; restored, then tested. Calendars use `listCalendars()`; others get a small read-only call.
  - `reconnect`: tied to callbacks or keys registered with the old instance (for example BTCPay Server, HitPay, Alby, PayPal, Zapier, Make), or has no safe check. The app is listed in the bundle without its secret and in the report as needing reconnection.
- **Key encoding**: Most credentials hold plain JSON in `Credential.key`, but Apple, CalDAV, the three Exchange apps and ICS feeds store a `CALENDSO_ENCRYPTION_KEY` ciphertext string, and SendGrid and Close store `{ encrypted }`. Export decrypts these; import re-encrypts with the local key. The registry records the encoding.
- **Existing connections**: Match by ledger, otherwise by app plus overlapping calendar IDs or, for apps with a single connection, by app. If the existing connection passes its test, keep it, because the bundle's token may be older. If it is invalid, replace its key.
- **Server addresses inside connections** (CalDAV, Exchange, ICS, Nextcloud and similar) are checked against the import's network policy before the test. The app's own HTTP client makes the call, so protection equals that of adding the app by hand.
- **Failed test**: set `Credential.invalid`, which already drives the reconnect banner.
- **Excluded**: team credentials, delegation credentials and paid-app billing fields.

## R-16 Admin role and lock state

- **Decision**: `claimsAdmin` and `claimsLocked` are read only by the admin review. Admin access requires the bundle in `grantAdminImportIds` of the confirmation request. The approver's ID and time are stored on the import and in an event. Role and lock are applied in the transaction that creates the account; a re-run does not contain that step.

## R-17 Preview and confirmation

- **Decision**: Fetch or upload first, validate the entire file, compute the preview, and apply exactly those stored bytes after confirmation. Confirmation includes the content hash. A re-run of a link import downloads again and returns to the preview if the hash differs. The downloaded copy is deleted when a run ends; an upload is kept for up to 30 days.
- **Rationale**: Satisfies FR-019 without a time-of-check gap, and makes the expired-link case of Story 3 occur exactly when a new download is needed.

## R-18 Transactions and concurrency

- **Decision**: One transaction per step. The step's data, ledger rows and result commit together, and the transaction first verifies the lease token. Network calls (images, tests) happen outside transactions. The bookings step uses batches of 500 inside one transaction with an explicit 5-minute limit. A partial unique index allows one queued or running import per target; a second confirmation is refused with 409.
- **Rationale**: FR-040 forbids partial steps. The lease check stops a worker that was presumed dead from writing. Bookings use `createMany` with `skipDuplicates` followed by a re-read, so a concurrent identifier collision becomes a "skipped" entry.

## R-19 Rate limiting

- **Decision**: Call `checkRateLimitAndThrowError` as elsewhere, and add database-backed quotas: per user, per hashed IP for anonymous requests, and an instance-wide ceiling for anonymous staged data.
- **Rationale**: The existing limiter allows everything when `UNKEY_ROOT_KEY` is unset, which is the usual self-hosted case, so it cannot satisfy FR-017 alone. The instance-wide ceiling matters because client IP headers can be forged.
- **Defaults**: signed in: 10 starts per hour, 1 active upload; anonymous: 5 per hour per IP, 2 GB staged in total. Admin batches count as one start and may contain up to 100 bundles.

## R-20 Images

- **Decision**: Export images stored on this instance as `data:` URLs; other images as absolute `https`/`http` addresses. On import, verify by decoding with `sharp` (pixel limit, formats PNG, JPEG, WebP, GIF), re-encode, and store through the existing avatar functions. SVG is refused. Limit: 5 MB per image.
- **Rationale**: In the main scenario both instances use the same domain, so an address like `https://cal.example.com/api/avatar/…` would reach the *new* instance, which answers with its default picture. Embedding also works after the old instance is gone.
- **Gap in the product**: `User` has no booking-page banner and `EventType` has no image in this repository; `bannerUrl` exists only on `Team`. The bundle format reserves both fields. Export has nothing to write, and import reports such entries as not supported. Adding these product features is out of scope, so FR-031 is fully testable only for the profile photo.

## R-21 Cal.com conversion

- **Decision**: One route handler receives the key, calls API v2 (`/v2/me`, `/v2/schedules`, `/v2/event-types`, `/v2/bookings` with `take=250`) with the date-specific `cal-api-version` header of each resource, and streams a normal bundle into storage. The key exists only in that request's memory. The rest uses the ordinary import path.
- **Rationale**: A background job would need to store the key, which FR-039 forbids.
- **Limits**: Bookings are kept only if the account is listed in `hosts`. The API exposes no connections or usable calendar references, so apps are inferred from locations and event types, and the report states that later changes will not reach old calendar events. If the request ends early, the partial file is discarded and the person starts again.

## R-22 Measurement

- **Decision**: An `AccountMoveEvent` table with event type, way in, step, duration and IDs. Reconnections are found by the cron route: for imports finished within 14 days, it looks for a newer credential of an app listed in the import, or a listed credential that is no longer invalid. For "booking not found", the booking, reschedule and cancel entry points look the identifier up in the ledger, including skipped bookings, and record the moved user's ID but not the identifier.
- **Limit**: An identifier that was never in a bundle (older than 24 months, or booked after the export) cannot be attributed to a person. Such views are counted without a user.

## R-23 Feature switch

- **Decision**: Global flag `account-move`, seeded disabled. A migration in v6.5 enables it only where `updatedBy` is null, so an admin's explicit choice survives. Every page, route, tRPC procedure and job checks it; a running import stops at the next step boundary and can be re-run.
- **Note**: The legacy flag repository caches for 5 minutes per process. The bundle download and job runner use `PrismaFeatureRepository` directly so that switching off takes effect immediately.

## R-24 Cross-site request protection

- **Decision**: State-changing route handlers accept only JSON or `application/octet-stream` bodies and require an `Origin` equal to the web app's origin.
- **Rationale**: Session cookies are `SameSite=None` on HTTPS to support embeds, so cookies alone do not stop cross-site requests.
