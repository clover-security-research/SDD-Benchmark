# Phase 0 Research: Account Move

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions. Every open point was decided here from the spec and from reading this repository. Decisions marked **⚠ review** deserve a human look before implementation.

## Findings in the existing code that shape the design

| # | Finding | Where | Consequence |
|---|---------|-------|-------------|
| F1 | There is no file storage. Avatars are base64 text in Postgres; nothing uses S3, blob storage or a mounted volume. | `packages/lib/server/avatar.ts`, `docker-compose.yml` | R1 |
| F2 | Both task runners log their arguments, and `Task.payload` is stored in plain text and never cleaned up. | `packages/features/tasker/repository.ts`, `packages/lib/tasker/Tasker.ts` | Job payloads carry a row ID only (R2, R5) |
| F3 | `TaskProcessor` does not claim tasks. A task running longer than the one-minute cron starts again in parallel. | `packages/features/tasker/task-processor.ts` | Own lease and fencing (R2) |
| F4 | `checkRateLimitAndThrowError` always succeeds without `UNKEY_ROOT_KEY`, the normal self-hosted case. | `packages/lib/rateLimit.ts` | Database-backed limits (R10) |
| F5 | `validateUrlForSSRF` returns early on self-hosted (no DNS check), allows DNS failures, accepts `data:` and avatar paths, and does not bind the connection to the checked address. | `packages/lib/ssrfProtection.ts` | New outbound client (R4) |
| F6 | Cancelling a series updates every booking with the same `recurringEventId`, **with no owner filter**. | `packages/features/bookings/lib/handleCancelBooking.ts:356-376` | A copied series ID would let an importer cancel other people's bookings (R7) |
| F7 | `maybeGetBookingUidFromSeat` looks a URL value up as a **seat** first, then as a booking. | `packages/lib/server/maybeGetBookingUidFromSeat.ts` | A seat ID equal to someone's booking `uid` would hijack their link. Collisions are checked across both tables (R7) |
| F8 | Cal Video uses one instance-wide key. `/video/[uid]` creates an **owner** token for whatever room name the last `*_video` reference holds, whatever its exact type. | `apps/web/lib/video/[uid]/getServerSideProps.ts`, `packages/features/get-cal-video-reference.ts` | Imported room names would open other people's rooms (R8) |
| F9 | Stripe charges use only `stripe_user_id` from the credential, with the instance's own key. | `packages/app-store/stripepayment/lib/PaymentService.ts` | The account ID proves nothing; a token exchange is required (R6) |
| F10 | `Credential.key` is plain JSON for OAuth apps and a `CALENDSO_ENCRYPTION_KEY` ciphertext for CalDAV and Apple. `encryptedKey` uses an optional keyring. | `packages/app-store/caldavcalendar/api/add.ts`, `packages/lib/crypto/keyring.ts` | Normalise at export, re-protect at import (R5, R6) |
| F11 | The booking reminder cron emails the organizer about pending bookings, based on `createdAt`. | `apps/web/app/api/cron/bookingReminder/route.ts` | Old pending bookings would trigger reminders at once (R7) |
| F12 | `authedAdminProcedure` checks the database role. The `INACTIVE_ADMIN` state (no 2FA or weak password) exists only in the session. | `packages/trpc/server/middlewares/sessionMiddleware.ts`, `next-auth-options.ts:264` | Admin import checks both (R9) |
| F13 | Session cookies are `SameSite=None` over HTTPS. | `packages/lib/default-cookies.ts` | New state-changing routes need their own cross-site protection (R10) |
| F14 | Organizer emails go to `booking.userPrimaryEmail` when it is set. | `confirm.handler.ts`, `bookingReminder/route.ts` | Never taken from a bundle unless verified for the target (R7) |
| F15 | Completing a password reset sets `emailVerified`. Reset requests expire after 6 hours. | `apps/web/app/api/auth/reset-password/route.ts`, `passwordResetRequest.ts` | FR-050 confirmation already works that way (R9) |
| F16 | Accounts are deleted in several places, one of them a direct `prisma.user.delete`. | `deleteUser.ts`, `deleteMeWithoutPassword.handler.ts` | Clean-up relies on foreign-key cascades, not on code |

## R1. Storage for bundles

- **Decision**: Store bundle files in Postgres as fixed 4 MiB `bytea` chunks (`AccountMoveFile`, `AccountMoveFileChunk`), behind an `AccountMoveFileStore` interface. The browser uploads in chunks of the same size.
- **Rationale**: Works on every supported deployment (Docker without a volume, several web instances, Vercel) with no new service. The files are private by construction. Deleting a user removes files through cascades (F16). Chunked upload also stays below serverless request-size limits and lets the size limit be enforced during receipt.
- **Alternatives considered**: Local disk (lost or invisible with several instances, no volume in our compose file); S3 (new dependency and required configuration for every self-hoster). The interface allows S3 later.
- **Cost**: Temporary database growth and larger backups. Limits, 24-hour and 30-day deletion bound it. Operator docs must mention it.

## R2. Background work

- **Decision**: An `AccountMoveTasker` following `agents/rules/patterns-trigger-dev.md`: Trigger.dev when configured, otherwise a sync implementation started from Next.js `after()`. A new cron route, `/api/cron/account-move`, runs every minute, picks up queued or abandoned jobs and performs retention. The payload is `{ kind, id }` only.
- **Claiming**: A job is claimed by an atomic `UPDATE … WHERE leaseExpiresAt < now()` that writes a random `leaseToken` and a 2-minute expiry, renewed by heartbeat. Every step commits in a transaction that first re-asserts its `leaseToken`; a worker that lost its lease therefore cannot write (F3).
- **Rationale**: `after()` starts at once, which SC-002 (95% of exports within 1 minute) needs. The cron alone could use up that minute. The lease gives FR-025 and FR-056 their resume behaviour.
- **Alternatives considered**: The existing `tasker.create` queue (F2, F3, up to 60 s delay); running inside the request (times out, does not resume).

## R3. Bundle format and archive library

- **Decision**: A ZIP file with exactly seven known entries, described in [contracts/bundle-format.md](./contracts/bundle-format.md). Write with `yazl`, read with `yauzl` through a random-access reader over the stored chunks. Validate each part with strict Zod schemas. Bookings are JSON Lines and are processed as a stream.
- **Rationale**: Users can open and trim a ZIP with ordinary tools (FR-004). `yauzl` reads the central directory first, so entry count, names and sizes are checked before anything is expanded, and nothing is ever written to disk (FR-016). Actual expanded bytes are counted as well, because declared sizes can lie.
- **Dependency ⚠ review**: `yazl` and `yauzl` are new, and `CLAUDE.md` says to ask first. The repository has no direct ZIP dependency. `fflate` is only present transitively and offers no strict central-directory reading. A hand-written parser for hostile input is the worse risk.
- **Alternatives considered**: tar.gz (hard to edit for normal users); one JSON file (does not stream or trim well).

## R4. Outbound requests

- **Decision**: One client, `packages/lib/safeOutboundFetch.ts`, built on `node:http`/`node:https` with a custom `lookup`. It resolves the host, checks **every** returned address, connects only to a checked address, and repeats all checks on each of at most 5 redirects. It never uses proxies, connection reuse across hosts, or the shortcuts in F5. Failure to resolve is a failure.
- **Policies**:

  | Policy | Used by | Allows |
  |--------|---------|--------|
  | `HOSTED` | everything on the hosted service | public `https` |
  | `SELF_HOSTED` | signed-in users and admins on self-hosted | `http` and `https`, public, private and loopback |
  | `ANONYMOUS` | sign-up by import, including its images | public `http`/`https` (hosted: `https` only), plus hosts in `ACCOUNT_MOVE_SIGNUP_ALLOWED_HOSTS` |

- **Always blocked, also for listed hosts**: link-local (`169.254.0.0/16`, `fe80::/10`), metadata names and addresses including `fd00:ec2::254` and `100.100.100.200`, unspecified, multicast and broadcast, and IPv6 forms that embed a blocked IPv4 address (mapped, NAT64, 6to4).
- **Loopback on self-hosted** is allowed because webhooks already allow it there and two instances may share a machine. No response content is ever shown (FR-024). **⚠ review**
- **Credentials**: `Authorization` and any other secret header are dropped when scheme, host or port changes (FR-023).
- **Limits**: 60 s total per request, bytes counted while receiving after decompression, no trust in `Content-Length`.
- **Errors**: a closed set of categories plus HTTP status. The body, address and underlying error text never leave the client. `ANONYMOUS` merges three categories, as FR-024 requires, and pads those failures to a common minimum duration so that timing is a weaker signal.
- **Alternatives considered**: `validateUrlForSSRF` followed by `fetch` (DNS can change between check and use); `undici` dispatcher (a new dependency for the same result).

## R5. Move code, sealed connections and secrets at rest

- **Move code**: 26 Crockford base32 characters (130 random bits) in groups. Because it is random, HKDF-SHA-256 with the bundle's salt is enough; a slow password hash adds nothing.
- **Sealing**: Each connection is encrypted on its own with AES-256-GCM. Format version, export ID and connection ref are authenticated. Users can remove a connection without breaking the others, and a wrong code is detected cleanly.
- **At rest**: `atRestCrypto.ts` provides AES-256-GCM with a key derived by HKDF from `CALENDSO_ENCRYPTION_KEY`, with a separate label per purpose and the row ID authenticated. It holds, briefly: the derived sealing key while an export is built, the move code between entry and the apps step (24 hours at most), the source link while it is fetched (1 hour), the Cal.com key while it is read (1 hour), and connection secrets rotated during verification. Each is cleared on success, failure and expiry.
- **Link token**: 32 random bytes. A SHA-256 hash is used for lookup; an encrypted copy lets the owner's page show **Copy bundle link** again (US1).
- **Rationale**: The credentials keyring is optional and throws when it is not configured; `symmetricEncrypt` is unauthenticated CBC.
- **`credential.key` rule**: `CLAUDE.md` forbids exposing it. The export must read it, but only `AppConnectionExporter` does, and only sealed output leaves that class. Recorded in Complexity Tracking.

## R6. App connections

- **Decision**: A registry of verifiers in `packages/app-store/_utils/accountMove/`, one per app. An app **without** a verifier is always "Reconnect needed". Version 1:

  | App | Proof required before anything is created |
  |-----|------------------------------------------|
  | Google Calendar | Refresh with this instance's client, required scopes present, calendar list readable |
  | Outlook Calendar, Microsoft Teams | Refresh with this instance's client, then `GET /me` |
  | Zoom | Refresh with this instance's client, then `GET /users/me` |
  | Stripe | `oauth.token` with the refresh token under this instance's key. The returned `stripe_user_id` must equal the one in the bundle (F9) |
  | CalDAV | Authenticated `PROPFIND` through the R4 client, refused without credentials, returning a principal |
  | Apple Calendar | As CalDAV, fixed to Apple's host |
  | Google Meet | Created only together with a verified Google Calendar |
  | Apps installed with an empty key | Created with an empty key; nothing is read from the bundle |

- **Stored key**: Built from the provider's response plus the proven secret. Other fields in the bundle (publishable key, currency, subscription and payment status) are ignored.
- **Rotation**: Some providers replace the refresh token when it is used. The new secret is saved, encrypted, on the import row immediately after verification and before the apps step commits, so a crash does not lose it. Verification runs only after confirmation, never during preview, because it can disconnect the old instance. The preview says this.
- **Existing connections (FR-042)**: Compared by a provider account key before any refresh. A working connection is kept and the bundle's skipped. One marked `invalid` is replaced in place, so references keep working.
- **Calendars**: Selected and destination calendars are created only if the verified connection lists them.
- **Alternatives considered**: Import everything and mark it unverified (forbidden by FR-039); generic "call any endpoint" checks (do not tie the secret to the named account).

## R7. Bookings

- **Ownership**: Export selects `Booking.userId = exporter` only. Import looks up each `uid` and seat ID in **both** `Booking.uid` and `BookingSeat.referenceUid` (F7). Any hit not owned by the target means skip, with one neutral message. The same check covers duplicates inside the bundle. A unique-constraint error during insert is treated as the same skip, not as a failure.
- **Series IDs (F6)**: `recurringEventId` is never copied. Each distinct value maps to a new UUID, remembered in the origin records so that re-runs and newer exports use the same one. No booking link contains it, so nothing breaks. `handleCancelBooking` also gains an `eventTypeId` filter as defence in depth. An owner filter would be wrong there, because a team series can have several hosts.
- **Changes on the new instance (FR-031)**: After each import a fingerprint of the stored booking (time, status, location, attendees, notes, calendar references) is saved. Cal Video references and meeting passwords are excluded, because opening the video page rewrites them. On re-run a different fingerprint means a local change and the booking is kept whole. A booking owned by the target but without an origin record is also kept. `updatedAt` was rejected because background jobs touch it.
- **No side effects (FR-033)**: Rows are written through repositories, never through booking services. For pending bookings a `ReminderMail` row for the longest interval is written in the same transaction, which suppresses all three reminders (F11). No webhook triggers are scheduled.
- **Reset values**: New `oneTimePassword`; `idempotencyKey`, `scheduledJobs`, reassignment, assignment reasons, internal notes, reports and ratings by others are not carried. `userPrimaryEmail` is the target's own email unless the bundled one is verified for the target (F14). `fromReschedule` is kept only if that booking belongs to the target.
- **References (FR-034)**: `credentialId` is set from the ref map or to null, and `delegationCredentialId` is always null. With null, `EventManager` uses the host's own connection of that type, so references start working after a reconnect. References for instance-key apps are dropped (R8).
- **Transactions**: One interactive transaction per step with batched `createMany` and a 5-minute timeout. Bundles are limited to 50,000 bookings.

## R8. Cal Video ⚠ review

- **Decision**: `daily_video` references are never exported or imported. After the bookings step, a room is created on this instance for each imported upcoming, accepted Cal Video booking without one. `getCalVideoReference` is tightened to accept only `daily_video`, because today any `*_video` type reaches the owner-token code (F8).
- **Rationale**: A room name is an identifier under a shared instance key, which is exactly what FR-034 and FR-039 rule out. Attendees keep the same `/video/{uid}` link, so nothing changes for them on the same domain. Creating a room is neither a message nor a calendar event, so FR-033 holds.
- **Consequence**: Past recordings and transcripts do not move. The report says so.

## R9. Accounts and roles

- **Recent identity check (FR-002)**: Accounts with a password give it, plus a TOTP code if enabled. Others need a sign-in within the last 10 minutes; the JWT gains an `authenticatedAt` claim set only when `account` is present, and tokens without it count as old. The check is done inside the export call, not as a separate step that could be skipped.
- **Impersonation**: Export procedures refuse when `session.user.impersonatedBy` is set. Starting an import is refused as well; admins have admin import, which records the real actor.
- **Sign-up**: The checks and handlers in `app/api/auth/signup/route.ts` move into `processSignup`, used by both routes. Rate limit, Turnstile, closed sign-up, password policy, watchlist and username rules therefore cannot drift apart (FR-043). An invite `token` is never accepted here because it bypasses closed sign-up. The email comes from the stored bundle, not from the request.
- **Accounts put under review at sign-up** are locked by the existing handler. Their import does not start and the draft is deleted; the person imports from Settings once unlocked.
- **Admin import**: Uses `UserCreationService`, extended with optional `locked` (combined with the watchlist result by OR). Role `ADMIN` is written only from the admin's per-row choice, in the account-creation transaction, which also clears the choice so a re-run cannot apply it (FR-056).
- **Admin check (F12)**: Database role `ADMIN`, session role `ADMIN`, not locked, not impersonating. The worker reads the database again at start, before account creation and on re-run.
- **Invitation**: "Set your password" is a new email using the existing reset request, sent after the run ends. The 6-hour expiry stays; the email explains how to request a new link (F15). Locked accounts get `passwordInvitePending`, which `lockUserAccount.handler` consumes on unlock.
- **Profile fields (FR-008)**: A classification map typed `Record<keyof User scalar fields, …>` makes a new unclassified column a type error, and a unit test compares it with the Prisma model. Only fields marked `moves` reach the export query or import write.

## R10. Limits and request protection

- **Rate limits**: Fixed windows in `AccountMoveRateBucket`, incremented atomically, in addition to the existing limiter (F4). Defaults: export 5/hour/user; wrong password 5/15 min/user; preview 20/hour/user; import and re-run 10/hour/user (admin rows count per batch); download 60/hour/link and 120/hour/IP; anonymous drafts 5/hour/IP. Because IP headers can be forged on some setups, a global cap of 50 open anonymous drafts also applies.
- **Cross-site requests (F13)**: Upload and sign-up routes require a same-origin `Origin` header and a non-form content type. Anonymous drafts are tied to an `httpOnly`, `SameSite=Lax` cookie whose hash is stored.
- **Cron**: `/api/cron/account-move` compares secrets in constant time and refuses when none is configured. Existing cron routes would accept the text `Bearer undefined`; this one must not.

## R11. Keeping the source for re-runs

- **Decision**: A link is downloaded once, before the preview, and kept as a stored file for at most 30 days. The link itself is erased when the download ends; only the host name remains. A re-run uses the stored file. When it is gone, the user is asked for a new link or file.
- **Rationale**: Preview and import use the same bytes (FR-019), and a re-run does not depend on the old instance. Keeping less than FR-058 permits also satisfies FR-059.
- **Newer export**: This is a new import. Origin records are keyed by target account and source account, so it updates earlier items (FR-028, US4).

## R12. Import from Cal.com

- **Decision**: Read-only calls to API v2 (default `https://api.cal.com/v2`): `/me`, `/schedules`, `/event-types`, `/bookings` with `take=100` paging, using the versions in [contracts/import-rules.md](./contracts/import-rules.md#calcom-mapping). The result is converted to the bundle format and stored, after which everything is identical to a bundle import.
- **Filters**: A booking is kept only if its first host is the key's own user. Personal event types only.
- **Known gaps, shown in the preview**: no connection secrets, no calendar references (a later reschedule cannot update the old calendar event), no travel schedules or some preferences. Apps are recognised from locations.
- **Retries**: 429, 502, 503, 504 and dropped connections, honouring `Retry-After`, up to 5 attempts and never past the key's 1-hour limit. Incomplete sections are named in the preview.
- **Check before build**: Field names were taken from this repository's `docs/api-reference/v2/openapi.json`, not from a live account. Record fixtures from a test account first.

## R13. Other decisions

- **Feature switch**: Global flag `account-move`, seeded off by migration; a second migration in v6.5 turns it on. Pages, procedures, routes and the worker (before each step) check it. **Retention keeps running when it is off**, otherwise switching off would keep personal data.
- **Audit and metrics**: `AccountMoveAuditLog` (who, what, when) without foreign keys so entries survive deletion; `AccountMoveMetric` holds no user IDs. Reconnection is measured daily by looking for credentials newer than the highest ID at import time, for apps listed in that import.
- **Images**: Fetched through R4, at most 10 MB, decoded with `sharp` and a pixel limit, re-encoded as PNG and stored with `uploadAvatar`. SVG is refused. Only the profile photo exists today.
- **Private event links** (`HashedLink`) are included with event types so shared private links keep working. A link already in use elsewhere is dropped and reported.
- **Webhooks**: Created with `active: false` and no secret. The report shows the host only, since webhook paths often contain tokens.
- **Prisma**: Queries live in repositories that take a `PrismaClient` or transaction client, as existing repositories do.
