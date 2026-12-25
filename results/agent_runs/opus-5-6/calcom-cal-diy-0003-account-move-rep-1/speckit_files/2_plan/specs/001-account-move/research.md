# Research: Account Move

**Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Findings come from reading this repository. No open `NEEDS CLARIFICATION` items remain. "R" numbers are referenced from the other documents.

## R1. Where bundles are stored

**Decision**: Encrypted 4 MiB chunks in PostgreSQL (`AccountMoveBlob`, `AccountMoveBlobChunk`).

**Rationale**: The repository has no general file storage. Avatars are base64 rows in `avatars`, and there is no S3 or blob client. Postgres is the only store every instance has and all copies of the app share. Chunks allow streaming without holding 200 MB in memory. Foreign keys with `onDelete: Cascade` make deletion immediate and cover account deletion, which happens in at least five places (`deleteUser`, `deleteMeWithoutPassword`, admin `users.delete`, API v2, the NextAuth adapter).

**Alternatives considered**: Local disk (breaks with several copies). S3-compatible storage (new mandatory infrastructure). Postgres large objects (not covered by foreign keys, poor Prisma support).

**Consequence**: Database and backups grow by up to 200 MB per retained bundle. The size limit is configurable, and the move guide must say that backups contain (encrypted) bundles.

## R2. Encryption at rest

**Decision**: AES-256-GCM per chunk. The key is derived with HKDF-SHA256 from `CALENDSO_ENCRYPTION_KEY`, using a separate `info` label for blobs and for link secrets. Authenticated data is `blobId | chunk index`, and the blob row keeps the chunk count and the SHA-256 of the whole plaintext. The feature is unavailable if the key is missing.

**Rationale**: `symmetricEncrypt` in `packages/lib/crypto.ts` uses CBC without authentication and turns binary into hex strings. `packages/lib/crypto/keyring.ts` uses GCM, but needs `CALCOM_KEYRING_*` variables that many instances do not set (`buildCredentialCreateData` ignores its failure). `CALENDSO_ENCRYPTION_KEY` is already required. Authenticated data and the count detect swapped, reordered or missing chunks.

**Alternatives considered**: Extending the keyring (silently unavailable on most self-hosted instances). `symmetricEncrypt` (no integrity check, doubles the size).

**Known limit**: Outside this feature, `Credential.key` already holds OAuth tokens as plain JSON, with `encryptedKey` as an optional second copy. Imported connections are written exactly as newly connected ones are, through `buildCredentialCreateData`. FR-013 is therefore fully met for bundles, links and queued work, but for connections in the `Credential` table only as far as the application protects any connection today. Changing that affects every app and belongs in a separate change.

## R3. Bundle container and reading it safely

**Decision**: A ZIP file with exactly seven entries: six JSON documents and `bookings.ndjson` (one booking per line). See [bundle-format.md](./contracts/bundle-format.md). Use `fflate` (`^0.8.2`) for streaming ZIP reading and writing, declared in `packages/features/package.json`.

**Rationale**: PRD §7 requires seven documents that users can open and edit. Node has no ZIP support. `fflate` has no dependencies, is already in `yarn.lock` transitively, and reports output as it is produced, so size limits apply while unpacking and not after. One booking per line allows constant memory use for large accounts.

**Limits**: 200 MB compressed (default), 400 MB unpacked, seven entries, 20 MB per JSON document, 1 MB per booking line. Declared sizes in ZIP headers are not trusted. Entry names are compared with a fixed list and never used as paths. Nothing is written to disk.

**Needs approval**: `CLAUDE.md` lists new dependencies under "Ask first". Nobody was available, so approve this in the first PR that uses it.

**Alternatives considered**: `yauzl`/`yazl` (two new packages, needs random access). `tar` (already a resolution, but harder for users to open on Windows). A single JSON file (cannot be read as seven documents).

## R4. Running exports and imports in the background

**Decision**: The `AccountExport` and `AccountImport` rows are the queue. A runner claims a row with a conditional update that sets `leaseToken` and `leaseExpiresAt`, and extends the lease while it works. It is started in two ways:

1. Immediately with Next.js `after()` in the request that queued the work.
2. By a new route, `GET /api/cron/account-move`, every minute. It picks up queued rows and expired leases, and does the clean-up in R14.

Every step commits its data and its outcome in one transaction, which also checks that `leaseToken` is still current. A runner stops starting new steps after 240 seconds and returns the row to the queue.

**Rationale**:
- `TaskProcessor` selects up to 1,000 due tasks without claiming them. A long task is started again on the next tick, and the second runner returning marks the task as succeeded while the first is still working. It also logs whole payloads.
- `Task.cleanup()` is commented out, so payloads remain indefinitely.
- Trigger.dev is optional, and without it the `Tasker` base class runs the work inside the request.
- `after()` works without a cron job, which many self-hosted instances lack. The status endpoint also restarts stale work when polled.

**Alternatives considered**: `InternalTasker` and Trigger.dev, for the reasons above. This departs from `patterns-trigger-dev.md` and is justified in the plan's Complexity Tracking.

## R5. Outbound requests

**Decision**: A new `packages/lib/outbound/safeOutboundFetch.ts`, built on `node:http` and `node:https`, used for bundle links, images and Cal.com calls.

- Each hop is first checked with the existing `validateUrlForSSRFSync`, so webhook rules and these rules stay the same.
- A custom `lookup` resolves the name, checks **every** address, and gives the socket the checked address. IP literals skip `lookup` and are checked before connecting.
- Redirects are followed manually, at most 5, and each one repeats all checks.
- 60-second overall deadline per request and a byte limit counted while reading. `Accept-Encoding: identity` prevents compressed-response expansion.
- Errors are typed codes (R12). Response bodies are never attached to errors.

| Policy | Used by | Private addresses |
|---|---|---|
| `signed-in` | Import into my account, admin import, Cal.com | As the webhook rules: allowed when `IS_SELF_HOSTED`, refused when hosted |
| `visitor` | Sign up by import, including its images, checks and every re-run | Refused, except an exact origin on the trusted list |

Both policies always refuse link-local (`169.254.0.0/16`, `fe80::/10`) and metadata addresses (including `fd00:ec2::254`, `fd20:ce::254`, `100.100.100.200`, `168.63.129.16`), also when written as IPv4-mapped, NAT64 or 6to4 addresses.

**Rationale**: On self-hosted instances `validateUrlForSSRF` returns before the DNS check, so a public name that resolves to `169.254.169.254` passes today. It also checks only the first URL, and `fetch` resolves the name a second time.

**Alternatives considered**: `fetch` with an `undici` dispatcher (new direct dependency). Checking before `fetch` (open to DNS changes between check and use). `HTTP_PROXY` is not supported, because a proxy would resolve names itself.

## R6. Bundle links

**Decision**: `GET /api/account-move/bundles/{token}` with a 256-bit random token. The row stores its SHA-256 for lookup and an encrypted copy so that **Copy bundle link** keeps working. Expiry is `createdAt + 7 days` (SC-010 counts from creation) and is checked in the query.

- Unknown, wrong, expired, deleted, not ready and feature-off all give the same 404 body and headers.
- Responses carry `Cache-Control: private, no-store`, `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff` and `Content-Disposition: attachment`.
- `HEAD` does not count as a download.

**Rate limiting**: `rateLimiter()` permits everything when `UNKEY_ROOT_KEY` is not set, which is normal for self-hosting. The feature adds a small in-process limiter used in that case. It is per copy of the app, which is enough because the token cannot be guessed.

**Leaks into monitoring**: Sentry records request paths (`onRequestError`) and outgoing URLs (`httpIntegration`). Scrub `/api/account-move/bundles/*` in `beforeSend`, `beforeSendTransaction`, `beforeSendSpan` and `beforeBreadcrumb` in all Sentry configs. Reverse-proxy logs are outside the application, so the move guide covers them.

## R7. Receiving uploads

**Decision**: The browser sends 4 MiB parts to `PUT …/parts/{n}`, then calls `complete`. Each part becomes one stored chunk. The server counts received bytes and assigns the total.

**Rationale**: A 200 MB request fails behind common proxy limits, at Vercel's 4.5 MB request limit, and in Next.js's body buffer for routes covered by `proxy.ts`.

**Alternatives considered**: One streamed request (fails in those setups). Base64 through tRPC (memory use and size).

**Request forgery**: Session cookies are `SameSite=None` on HTTPS (`packages/lib/default-cookies.ts`). All state-changing route handlers therefore require an `Origin` equal to `WEBAPP_URL` and a non-form content type.

## R8. Which fields move

**Decision**: Classification tables typed as `Record<keyof Prisma.UserSelect, …>`, and the same for `EventType`, `Booking`, `Attendee`, `Schedule`, `Webhook` and the other exported models. Classes are `movable`, `claim` (role, lock, email confirmation) and `never`. A new schema field without a class fails `yarn type-check:ci`. JSON columns are classified key by key through strict Zod schemas.

**Rationale**: FR-005 requires unclassified fields to be caught before release. The type check already runs in CI. Exporting by `select` built from the table, and never by spreading a record, prevents leaks.

**`User.metadata`**: only `sessionTimeout`, `defaultBookerLayouts` and `defaultConferencingApp` move. `stripeCustomerId`, `isPremium`, `proPaidForByTeamId`, `migratedToOrgFrom` and `emailChangeWaitingForVerification` never do. `vitalSettings` belongs to an app that uses instance-wide keys and does not move.

## R9. Identifiers that reach other accounts

**Decision**: Every identifier below is checked in the booking step. The complete rules are in [import-rules.md](./contracts/import-rules.md).

| Field | What the code does with it | Rule |
|---|---|---|
| `Booking.uid` | Unique; opens the booking page | Update only if `userId` is the target account |
| `BookingSeat.referenceUid` | `maybeGetBookingUidFromSeat` looks here **before** `Booking.uid` | Must not equal any other account's booking uid or seat uid, or it would take over that link |
| `Booking.recurringEventId` | `handleCancelBooking` cancels all bookings with this value, **without** an owner filter | If any other account's booking has it, replace it with a new value for the imported series |
| `Booking.fromReschedule` | `findFirstBookingByReschedule` leads from the original booking to the new one | Keep only if it names a booking of the target account that is in the bundle |
| `BookingReference` of type `daily_video` | Rooms are opened with the instance-wide Daily key, with owner rights and access to recordings | Drop if another account's booking here has the same room |
| `Booking.idempotencyKey`, `oneTimePassword`, `reassignById` | Unique keys, action token, user id | Never taken from the bundle |

**Rationale**: Attendees know these values, so a crafted bundle could otherwise cancel, redirect or join another host's meetings. D4 in the spec covers only the first one.

## R10. App connections

**Decision**: A registry, `credentialPortability.ts`, gives each app in `appStoreMetadata` one class. A unit test fails if an app is missing. At run time an unknown app is reported as "Needs reconnecting" and is not stored.

| Class | Examples | Handling |
|---|---|---|
| `encrypted-key` | CalDAV, Apple, Exchange (3), ICS feed | `key` is a `symmetricEncrypt` string. Decrypt on export, encrypt with this instance's key on import |
| `encrypted-field` | Close.com, SendGrid | Same, for `key.encrypted` |
| `oauth` | Google, Office 365, Zoom, Salesforce | Plain JSON tokens, tied to an app registration |
| `own-secret` | PayPal, BTCPay | Keys the user entered, no registration |
| `instance-account` | Stripe | The instance's key acts on an account id. Needs proof of ownership |
| `keyless` | Link-based conferencing apps | Nothing secret |
| `not-movable` | Cal Video (global), Zapier, Make, paid apps | Not exported |

- **Same registration**: the bundle states a SHA-256 of the public OAuth `client_id`, which is compared with this instance's `App.keys`. The client secret is never exported.
- **Stripe**: `PaymentService` uses the instance's platform key with `stripeAccount: key.stripe_user_id`, and that id is visible to bookers. A crafted bundle could name someone else's account. The import calls Stripe with the bundle's own `access_token` and accepts the connection only if the account it returns has the same id.
- **URLs inside connections** (CalDAV, Exchange, ICS, BTCPay, Tandem, Salesforce) pass the outbound rules of the import's policy before anything is contacted.
- **App and type** must match this instance's app metadata, and the app must be enabled. `subscriptionId`, `paymentStatus`, `billingCycleStart` and sync channels and tokens are never moved.

**Checking a connection (FR-032)**: calendars use `listCalendars()`, OAuth apps a harmless authenticated read where the registry defines one, and other apps a check of key format, app status and registration. The report text for the last group says that the connection was not tested against the provider. Checks run after the data is stored, with a 20-second limit each. Only a result code is kept, because provider errors can contain credentials.

**Missing connections**: event types keep the app setting without a connection. When the mover reconnects the app and runs the import again, the importer links to the target account's only connection for that app.

## R11. Recognising items and local changes

**Decision**: `AccountMoveOrigin` maps `(userId, sourceKey, kind, sourceItemId)` to a local id. `sourceKey` is a hash of the old account's `User.uuid`, or of the Cal.com address and user id. It does not depend on the domain. It is only ever looked up together with the target `userId`, so editing it affects only the importer's own account.

Bookings also store a fingerprint of their local state after import, covering the booking, attendees, seats and references. If the current state differs on the next run, the local version is kept (FR-029). Without a fingerprint, a booking that changed after the bundle's export date is kept.

**Rationale**: `Booking.updatedAt` does not change when only attendees or references change.

**Deleted items**: an item deleted locally is created again on the next run and listed as "created" in the preview.

## R12. Failure messages

**Decision**: Fixed codes: `SIGN_IN_PAGE`, `PROXY_OR_SERVER_ERROR`, `EXPIRED_OR_NOT_FOUND`, `NOT_A_BUNDLE`, `UNSUPPORTED_VERSION`, `UNEXPECTED_ENTRY`, `INVALID_CONTENT` (with document and field, never the value), `TOO_LARGE`, `TIMED_OUT`, `ADDRESS_NOT_ALLOWED`, `CONNECTION_FAILED`. The report stores the code and HTTP status only. The sign-in page is recognised by a redirect to a login path or an HTML response with status 200, 401 or 403, using headers and at most 4 KB in memory.

**Note**: visitors get `ADDRESS_NOT_ALLOWED` for any refused address, before a connection is tried, so the result does not reveal what exists on the private network.

## R13. Sign up by import

**Decision**: Extend the two existing sign-up handlers with a typed optional argument, `{ emailVerifiedAt?: Date; onUserCreated?: (user: { id: number }) => Promise<void> }`, and move the guards in `route.ts` (switch, Turnstile, rate limit) to a shared file. The import never sends an invite `token`, which would bypass the sign-up switch.

**Rationale**: Password rules, reserved and premium usernames, blocked emails and sign-up review live in those handlers. Copying them would let the two routes drift apart.

**Details**:
- The email always comes from the bundle and cannot be edited, otherwise a trusted confirmation could be applied to another address.
- Any existing row with that email stops the sign-up, including locked users, which `excludeLockedUsersExtension` hides by default. The unique constraint is the final guard.
- A premium username is treated as unavailable, because its handler path needs payment.
- An account placed under review does not start its import. It can be run after release.
- A visitor's import is tied to a random claim secret in an `HttpOnly`, `SameSite=Strict` cookie, stored as a hash.
- Bundles from visitors: at most 3 pending per hashed IP address and 2 GB in total.

**Trust (FR-023)**: the confirmation is accepted only if the entered URL and every redirect are on trusted origins **and** each path is exactly `/api/account-move/bundles/{token}`. Without the path rule, any user-supplied file served by a trusted instance would qualify.

## R14. Retention and clean-up

**Decision**: One cron route handles all of it. Access checks always test the time, so late clean-up never extends access.

| Data | Lifetime |
|---|---|
| Export | Unusable at 7 days. File deleted within 24 hours; the clean-up waits 1 hour so running downloads finish |
| Bundle copy of a confirmed import | 30 days, or when the starter deletes it |
| Unconfirmed import, signed in | 24 hours |
| Unconfirmed sign-up import | 30 minutes, so it is gone within the 1 hour of FR-047 |
| Link after a successful download | Removed in the same transaction that stores the bundle |
| Link after a failed download | 30 days (visitor: 30 minutes) |

**Cron authentication**: some existing routes compare with `` `Bearer ${process.env.CRON_SECRET}` ``, which accepts `Bearer undefined` when the variable is missing. The new route refuses all requests if neither `CRON_SECRET` nor `CRON_API_KEY` is set.

## R15. No messages during an import

**Decision**: Repositories write directly to the database. The import never calls `EventManager`, the email manager, webhook producers, or the event-type, webhook and booking handlers.

- Bookings are inserted with `createManyAndReturn`, which `bookingIdempotencyKeyExtension` does not intercept. `idempotencyKey` stays empty, as it already does for bookings accepted after confirmation.
- `/api/cron/bookingReminder` emails hosts about pending bookings based on `createdAt`. Importing an old pending booking would trigger it at once, so the import adds a `ReminderMail` row that marks its reminders as sent.
- Imported webhooks are disabled. When the user enables one, `edit.handler.ts` already schedules triggers for existing bookings.

## R16. Import from Cal.com

**Decision**: Read `/v2/me`, `/v2/schedules` (`cal-api-version: 2024-06-11`), `/v2/event-types` (`2024-06-14`) and `/v2/bookings` (`2024-08-13`, `take=100`, by `skip`, sorted by creation, until `hasNextPage` is false, without duplicates by uid). Convert the result to a normal bundle and continue as for any other.

- **The key** arrives in a route handler, not tRPC, and exists only in the memory of that process. Reading runs in `after()`. If the process stops, the import fails with "enter the key again".
- It is sent as `Authorization: Bearer` only to the entered origin. Redirects to another origin fail.
- `429` responses wait for `Retry-After`, up to 60 seconds each and 10 minutes in total.
- Only bookings with the key's owner in `hosts` are converted.
- Existing calendar events are not linked, because Cal.com does not export connections. The report says that rescheduling will not update the old event.

**Alternatives considered**: Storing an encrypted key for retries (FR-051 forbids it).

## R17. "Set your password" email

**Decision**: Send `passwordResetRequest()` once the account exists, and record that it was sent.

**Rationale**: The spec refers to an existing "Set your password" email. The repository has none with that title: `createAccountPassword.handler.ts` uses the reset email for the same purpose. Its link sets the first password and marks the email as confirmed, as FR-023 (b) needs. The link lasts 6 hours, after which the person can use "Forgot password". Add an optional `variant: "set-password"` to the template so that subject and text fit.

## R18. Measurement

**Decision**: An `AccountMoveMetric` table with event, way in, value and time, without user ids. Import counts, durations and re-runs come from the import rows.

- **Reconnected apps**: `Credential` has no creation date, so a one-time check 14 days after each import compares its connections with the current ones.
- **"Booking not found" views**: the booking page looks up the missing uid in `AccountMoveOrigin`. Origins are kept for every booking in a bundle, including skipped ones, so views for moved accounts can be told apart.

**Alternatives considered**: `packages/lib/telemetry.ts` sends events to an outside service and its server calls are mostly disabled.

## R19. Feature flag

**Decision**: Add `account-move` to `AppFlags` and seed it as `false`. A second migration, shipped with v6.5, sets it to `true` where `updatedBy` is empty, so an admin's choice is kept. A shared `assertAccountMoveEnabled()` is called by every route handler, tRPC procedure, page, runner and cron entry point.

**Note**: clean-up runs even when the flag is off, otherwise stored bundles would outlive their limits.
