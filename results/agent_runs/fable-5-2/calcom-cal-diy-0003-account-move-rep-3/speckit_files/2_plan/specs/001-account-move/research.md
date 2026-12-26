# Phase 0 Research: Account Move

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions during planning. Every item below is a decision taken from the specification and from what the repository contains today. Items marked **Needs sign-off** touch things the project guide (`CLAUDE.md`) lists under "Ask first" (new dependency, schema change, multi-package change) or relax a project rule; they should be confirmed by the engineering lead before `/speckit-implement`.

## Repository findings that shape the plan

| Finding | Where | Consequence |
|---------|-------|-------------|
| `.specify/memory/constitution.md` is still the unfilled template | `.specify/memory/constitution.md` | No ratified principles exist. Gates are taken from `CLAUDE.md` and `agents/rules/*` (see plan.md, Constitution Check). |
| There is no file or object store; avatars are base64 rows in the `Avatar` table | `packages/lib/server/avatar.ts`, `model Avatar` | The spec's dependency "an instance file store that is not publicly reachable" does not exist and has to be provided (R3). |
| The existing URL check allows any private address and plain HTTP when `IS_SELF_HOSTED`, allows `localhost` under E2E, lets DNS failures through, and does not pin the checked address to the connection | `packages/lib/ssrfProtection.ts` | It cannot be reused as-is for FR-044–FR-046. A stricter fetcher is needed (R5). The spec already anticipated this. |
| Rate limiting is a no-op unless `UNKEY_ROOT_KEY` is set | `packages/lib/rateLimit.ts` | FR-009 and FR-051 need a limiter that also works on a plain self-hosted instance (R8). |
| App connections are stored in `Credential.key` (JSON) with an optional `encryptedKey` that is only filled when a `CALCOM_KEYRING_CREDENTIALS_*` key is configured | `packages/features/credentials/services/CredentialDataService.ts`, `packages/lib/crypto/keyring.ts` | "Protected at least as well as stored app connections" (FR-043) is met by always encrypting stored bundles (R3). Imported connections go through `CredentialDataService` so they get the same treatment as hand-made ones (FR-029). |
| Two background mechanisms exist: the database queue (`Task` table, drained every minute by `/api/tasks/cron`) and Trigger.dev behind `ENABLE_ASYNC_TASKER`, whose fallback runs the work inline in the request | `packages/features/tasker/*`, `packages/lib/tasker/Tasker.ts` | See R2. |
| `User` has `avatarUrl` only. There is no user banner field and no event-type image field in the schema | `packages/prisma/schema.prisma` | The image step (FR-038) has one real target today (R12). |
| Sign-up goes through `apps/web/app/api/auth/signup/route.ts` (rate limit, Turnstile, `disable-signup` flag, `NEXT_PUBLIC_DISABLE_SIGNUP`) and `selfHostedHandler.ts` (username/email validation, `userRepository.create`, `sendEmailVerification`) | same | Sign-up by import reuses these building blocks instead of a parallel implementation (R10). |
| Email confirmation is governed by the `email-verification` instance flag; when it is off, `sendEmailVerification` is skipped | `packages/features/auth/lib/verifyEmail.ts` | "The instance's normal email confirmation" (FR-049) means: whatever this flag does for ordinary sign-up (R10). |
| The impersonation table was dropped (`20260319100000_drop_impersonations_table`) but `impersonatedBy` is still carried in the session and JWT types | `packages/types/next-auth.d.ts`, `next-auth-options.ts` | The impersonation refusal (FR-001, FR-052) is implemented as a check on `session.user.impersonatedBy` so it holds whether or not impersonation is reintroduced. |
| Admin routes use `authedAdminProcedure`; an admin without password + 2FA is downgraded to `INACTIVE_ADMIN` | `packages/trpc/server/procedures/authedProcedure.ts` | Admins created by admin import are inactive admins until they set a password and 2FA, which is the wanted behaviour. |
| `BookingDenormalized` is kept in sync by database triggers | migrations `2025050213*` | Bookings written by the import appear in booking lists without extra work; no application-level side effect is involved. |
| No ZIP library is a direct dependency. `fflate@0.8.2` is already in `yarn.lock` transitively | `yarn.lock` | See R1. |

## Decisions

### R1 — Bundle container format

- **Decision**: A `.calmove` file is a ZIP archive with up to seven top-level entries (`manifest.json`, `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json`, `webhooks.json`), DEFLATE or stored, no encryption, no directories. It is read and written with `fflate`, added as a direct dependency of `@calcom/features`. **Needs sign-off** (new direct dependency; the version is already resolved in the lockfile, so no new code enters the tree).
- **Rationale**: The spec requires a single file that its holder can open and edit and from which whole files can be removed (User Story 2, scenario 9). ZIP opens natively on every desktop OS. `fflate` has no dependencies and no filesystem access: the reader works on buffers, lets us inspect each entry's name and declared size before inflating, and lets us stop inflating once a byte budget is spent, which is what FR-015 needs.
- **Reader rules (FR-015)**: reject if there is any entry whose name is not exactly one of the seven names (this also rejects path components, directories, duplicates and symlink-style entries); reject if `manifest.json` is missing or `formatVersion !== 1`; inflate with a running counter and abort when a file exceeds its expanded limit or the total exceeds the total limit; nothing is ever written to disk.
- **Limits**: compressed bundle ≤ admin setting (default 200 MB); expanded size per file ≤ 100 MB and total ≤ 400 MB (constants, lower than what a default Node heap tolerates for `JSON.parse`); item-count caps per section (see data-model.md). These numbers are constants in `packages/features/account-move/lib/limits.ts`.
- **Alternatives considered**: *gzip-compressed tar* using the `tar` package (only present as a resolution pin, extraction-oriented API with a history of path-traversal advisories, awkward for users to edit); *one JSON document* (contradicts "files" in FR-004 and FR-016); *hand-written ZIP reader* (security-sensitive parsing code we would own).

### R2 — Background execution

- **Decision**: Use the existing database task queue (`packages/features/tasker`, `Task` table, `/api/tasks/cron`). Three task types are added: `accountMoveBuildExport`, `accountMoveFetchBundle` (pull + validate + preview), `accountMoveRunImportStep`. An import is a chain of step tasks; each task runs one step in one database transaction and enqueues the next.
- **Rationale**: Account Move targets self-hosted instances, where Trigger.dev is usually not configured. The Trigger.dev `Tasker` base class falls back to *inline* execution in that case, which would put a 200 MB import inside a web request and violate FR-003/FR-020. The database queue works on every instance, already retries, and is already drained by a cron entry. One task per step keeps each unit short enough for serverless time limits and gives FR-020 ("each step applies fully or not at all") and User Story 3 (resume after a failed step) directly.
- **Consequence for SC-001**: the queue is polled once a minute, so an export is ready within about a minute of the request plus build time, not "under one minute" in every case. To close the gap the mutation that enqueues a task also asks the queue to process immediately through Next.js `after()` (best effort; the cron remains the guarantee). Task claiming is not atomic in the current processor, so every task handler starts by taking a row-level claim on its `AccountExport`/`AccountImport` record (compare-and-set on `status`) and exits quietly if it loses.
- **Alternatives considered**: *Trigger.dev tasker pattern* (`agents/rules/patterns-trigger-dev.md`) — rejected for the reason above; it can be layered on later without changing services because the step logic lives in `AccountImportService`, not in the task handlers. *Inline execution* — violates the spec.

### R3 — Where bundles are stored

- **Decision**: Bundles (exports, and bundles retained for re-runs) are stored in Postgres as encrypted chunks: a new `AccountMoveBlob` row plus `AccountMoveBlobChunk` rows of at most 4 MB (`Bytes`). Each chunk is encrypted with AES-256-GCM; the key is derived with HKDF-SHA-256 from `CALENDSO_ENCRYPTION_KEY` (info string `account-move/blob/v1`); the blob id and chunk index are bound as additional authenticated data. Access goes through one `BundleBlobRepository`; no route serves a blob except the two download routes in contracts/http-routes.md. **Needs sign-off** (schema change).
- **Rationale**: The repository has no object store and the product already keeps binary assets in the database. Postgres storage works on single-node Docker, multi-node and serverless deployments alike, is covered by existing backups, is not publicly reachable, and is removed with a plain `DELETE` (FR-011). `CALENDSO_ENCRYPTION_KEY` is mandatory on every instance, so encryption never depends on optional configuration, which makes stored bundles strictly better protected than `Credential.key` is on an instance without a keyring.
- **Cost**: up to 200 MB per stored bundle in the database, bounded by the 7-day (export) and 30-day (import) retention and by one active export per user. Reads and writes are chunk-wise, so no query carries more than 4 MB.
- **Alternatives considered**: *local directory* (breaks on multi-node and serverless, easy to expose by accident); *S3-compatible store* (new infrastructure dependency every self-hoster would need); *new keyring ring `ACCOUNT_MOVE`* (requires new environment configuration before the feature can be switched on; HKDF from the existing mandatory key gives domain separation without that).

### R4 — Bundle link and its secret

- **Decision**: The link is `{WEBAPP_URL}/api/account-move/bundle/{exportId}.{secret}` where `exportId` is a random UUID and `secret` is 32 random bytes, base64url. Only `SHA-256(secret)` is stored (`AccountExport.secretHash`). The route looks the export up by id, compares hashes with `crypto.timingSafeEqual` (against a dummy hash when the export does not exist, so both paths do the same work), and returns one fixed 404 response for: feature off, malformed token, unknown id, wrong secret, expired, deleted, not ready, owner locked or deleted. The plain link is returned exactly once, in the response of the mutation that creates the export; "Copy bundle link" copies from client memory. After a page reload the link cannot be shown again; the page offers "Create new export" (which invalidates the old one, FR-010).
- **Rationale**: FR-009 forbids a secret recoverable from stored data, logs or admin screens. A 256-bit secret is not guessable, so hashing without a salt is sufficient. Putting the secret in the path (not the fragment) is required because the importing instance and a plain browser both have to be able to fetch it without a session (FR-008).
- **Log hygiene**: the route never logs the request URL; the fetcher on the importing side logs `origin + path prefix` only. The importing side stores the source *host* and nothing else (FR-043).
- **Response headers**: `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow, noarchive`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`, `Content-Disposition: attachment; filename="account.calmove"`, `Content-Type: application/vnd.cal.move+zip`.
- **Alternatives considered**: *secret retrievable for later copying* (encrypted at rest) — recoverable from stored data, so it fails FR-009; *signed, self-contained token* — cannot be invalidated immediately without state, so it gains nothing.

### R5 — Outbound requests made by an import

- **Decision**: A new module `packages/lib/server/safeOutboundFetch.ts` is the only way an import makes a request (bundle links, images, Cal.com). It is built on `node:http`/`node:https` so that the socket connects to the address that was checked:
  1. Parse the URL; allow `https:` always and `http:` only when the host is a trusted source instance; refuse credentials in the URL.
  2. Resolve the host with `dns.lookup({ all: true })`; a resolution failure is a refusal.
  3. Classify **every** resolved address with `ipaddr.js` (IPv4-mapped IPv6 is unwrapped): loopback, unspecified, link-local and the cloud-metadata names/addresses are refused always; private, unique-local, carrier-grade NAT, reserved and benchmarking ranges are refused unless the URL's host (`hostname[:port]`, lower-cased) is on the trusted-source list.
  4. Connect with a custom `lookup` that returns only the addresses validated in step 3 (no second resolution, so DNS rebinding cannot swap the address).
  5. Redirects are handled manually, at most 5, each hop going through steps 1–4 again. Request headers that carry credentials are dropped when the host changes; for Cal.com requests a redirect to another host is not followed at all.
  6. One 60-second deadline per request covering connect, headers and body; the body is counted while streaming and the request is destroyed when the caller's byte limit is reached (bundle limit or image limit).
  7. The result reports the final URL's host and whether any hop left the first host, which R10 needs.
- **Rationale**: FR-044 demands that the check apply "to the address actually connected to". Reusing `validateUrlForSSRF` would inherit the self-hosted bypass, the E2E `localhost` exception and fail-open DNS. The module lives in `packages/lib` because it has no feature dependencies and the existing image and webhook fetches can move to it later; that migration is out of scope here.
- **Trusted-source list**: stored in a new table, managed by admins (R9). Matching is exact on `hostname[:port]`; no wildcards.
- **Alternatives considered**: *patch `ssrfProtection.ts`* — changes behaviour of webhooks and logos for every self-hoster, far outside this feature; *`undici` Agent with a `connect.lookup`* — `undici` is not a direct dependency and the built-in `fetch` does not expose the hook.

### R6 — Failure excerpts (FR-041)

- **Decision**: When a bundle-link pull or a Cal.com request fails, the report stores the HTTP status and up to 1024 bytes of the body, after: decoding as UTF-8 with replacement, removing control characters other than newline and tab, and replacing every occurrence of the link secret or API key. It is rendered as a React text node inside `<pre>`; it is never passed to `dangerouslySetInnerHTML`, Markdown or a link detector. No excerpt is stored for image downloads, for requests refused by R5 before a connection was made, or for drafts that have no account yet (sign-up); those get a reason code only.
- **Rationale**: Directly what the spec asks; storing nothing in the excluded cases is simpler and safer than storing and hiding.

### R7 — Provenance and repeat imports (FR-021, FR-028, FR-030, SC-004)

- **Decision**: New table `AccountMoveProvenance` keyed by `(targetUserId, sourceKey, entityType, sourceItemId)` → `localId`. `sourceKey` is `SHA-256(manifest.sourceInstance + "|" + manifest.sourceUserId)`. Lookups are always scoped to the target user, and the local record's ownership is re-checked before it is updated; a provenance row whose record no longer exists or is no longer owned by the target is discarded and the item is treated as new.
- **Rationale**: The manifest is attacker-controlled, so `sourceKey` must never select anything outside the target account; scoping by `targetUserId` makes a forged `sourceKey` harmless (it can only match the forger's own earlier imports).
- **Natural keys used instead of provenance**: bookings (`uid`, instance-wide unique), booking seats (`referenceUid`), webhooks (`[userId, subscriberUrl]` is already unique), selected calendars (`[userId, integration, externalId, eventTypeId]`). Provenance is used for schedules, event types, credentials, travel schedules and out-of-office entries.
- **Alternatives considered**: *extra columns on each model* — touches six hot tables; *match by slug/name only* — cannot tell "same item, renamed" from "unrelated item with the same slug", which is the exact conflict FR-028 resolves.

### R8 — Throttling that works without Unkey

- **Decision**: Keep calling `checkRateLimitAndThrowError` (so instances with Unkey get the existing behaviour), and add a small Postgres fixed-window counter (`AccountMoveThrottle`, key + window start → count, incremented with a single upsert) used by: the bundle-link route (per client IP, and per export id), anonymous sign-up drafts (per client IP, plus at most one unfinished anonymous draft per IP), and Cal.com import starts (per user). Keys are hashed with the existing `piiHasher`.
- **Rationale**: FR-009 and FR-051 say MUST; on a default self-hosted instance the existing limiter returns "allowed" for everything. A counter table is the least machinery that is correct across multiple app nodes.
- **Limits (constants)**: bundle link 30 requests/min per IP and 10 failures/10 min per export id (responses stay the uniform 404; a 429 is only ever returned per IP, before the token is looked at); anonymous drafts 3/hour per IP; Cal.com imports 5/hour per user.
- **Alternatives considered**: *in-memory counters* (wrong on more than one node); *Redis* (`packages/features/redis` falls back to a no-op service when unconfigured — same problem).

### R9 — Feature switch and admin settings

- **Decision**: Add `"account-move"` to `AppFlags` and seed it disabled with a migration (pattern in `agents/rules/data-prisma-feature-flags.md`). Every entry point — tRPC procedures, route handlers, pages, the sign-up link, task handlers — checks `checkIfFeatureIsEnabledGlobally("account-move")`. A second migration, shipped with v6.5, sets `enabled = true` (FR-060). Other settings live in a singleton `AccountMoveSettings` row (`maxBundleSizeMb`, default 200) and a table `AccountMoveTrustedSource` (`host`, `addedById`, `createdAt`).
- **Rationale**: The flag system and its admin screen (`/settings/admin/flags`) already exist. Trusted sources are rows, not a string array, so each addition records who made it.

### R10 — Sign-up by import

- **Decision**: Two phases, both under `/api/auth/signup/import/*` (contracts/http-routes.md), guarded exactly like `/api/auth/signup`: IP rate limit, Turnstile, `disable-signup` flag, `NEXT_PUBLIC_DISABLE_SIGNUP`, plus the `account-move` flag and the stricter anonymous limits of R8.
  1. *Draft*: the visitor uploads or links a bundle. The server stores it as an `AccountImport` with no target, validates it, and returns an unguessable draft token (stored hashed). The preview shown to an anonymous visitor contains section counts and the bundle's own name/email/username only.
  2. *Confirm*: token + password. The server runs the same checks as `selfHostedHandler` (`signupSchema` password rules, `validateAndGetCorrectedUsernameAndEmail`, `isUsernameReservedDueToMigration`, watchlist/blocked-email check), then `userRepository.create` with `role` and `locked` left at their defaults — these values are literals in the service, never read from the bundle.
- **Email confirmation (FR-049)**: `emailVerified` is set at creation only if **all** hold: the draft's source is a pull (not an upload); the request went to `https://{trusted host}/api/account-move/bundle/…`; no redirect left that host and the final response came from it (R5.7); `profile.emailVerified` in the bundle is true. Otherwise the account is created unverified, `sendEmailVerification` runs, the import is parked in `AWAITING_EMAIL_VERIFICATION`, and `/api/auth/verify-email` enqueues it once the address is confirmed. Trusted hosts reached over plain `http` are reachable (FR-047, first effect) but never count as proof of a confirmed email — a deliberate narrowing because an unauthenticated transport cannot vouch for anything.
- **Instances with `email-verification` off**: ordinary sign-up there has no confirmation step, so there is nothing to wait for; the account is created unverified (`emailVerified` stays null unless the trusted path applies) and the import starts immediately. This matches "the instance's normal email confirmation".
- **Existing email (FR-050)**: same status and message as ordinary sign-up (`409`, "Username or email is already taken"); the UI adds the pointer to *Import into my account*. The draft is discarded.
- **Abandonment (FR-051)**: drafts without an account expire after 30 minutes; parked imports expire with the verification token (24 h). The cleanup job deletes their blobs.
- **Organisation invite tokens** are not accepted on this route; sign-up by import always creates a personal account (scope decision in the spec).

### R11 — Re-confirming identity before export (FR-002)

- **Decision**: `createExport` takes `password` and, when two-factor is enabled, `totpCode`, verified the same way `deleteMe.handler.ts` does (`verifyPassword`, `totpAuthenticatorCheck`). Accounts without a local password (identity-provider sign-in) must have signed in within the last 10 minutes; for that a `signedInAt` timestamp is added to the JWT in the `jwt` callback **only** on the initial sign-in event and compared server-side.
- **Rationale**: Mirrors the one existing re-authentication pattern. A sign-in timestamp is the only honest re-confirmation for accounts whose credentials this instance cannot check.
- **Alternatives considered**: *force such users to create a password first* — changes their sign-in surface as a side effect of exporting.

### R12 — What is in a bundle, concretely

- **Decision**: Each file has a Zod schema in `packages/features/account-move/bundle/schemas/`. Export builds every object field by field from `select`ed columns (no spreading of database rows), and import parses with the same schemas in strict mode for known sections and strips unknown keys. The profile schema is the allow-list of FR-006/FR-024; see data-model.md for every field.
- **Facts carried but not applied**: `email`, `emailVerified` (boolean), `role`, `locked` appear in `profile.json` under an `account` object so that R10 and the admin preview can read them. The profile step has no code path that writes them.
- **Images**: `profile.avatarUrl` is the one image field with a destination in today's schema. The bundle schema also accepts optional `profile.bannerUrl` and `eventType.imageUrl` so the format does not need a version bump when those fields exist; on this codebase they are reported as "skipped: not supported on this instance" and no request is made for them. Avatars are fetched through R5 with the image byte limit, verified by decoding with `sharp` (PNG, JPEG, WebP, GIF; SVG is refused), re-encoded, and stored with `uploadAvatar`. Any `avatarUrl` that still points off-instance after the step is set to null.
- **Bookings**: hosted by the exporting user (`Booking.userId = user.id`), `startTime` within the last 24 months or in the future, event type not team-owned and not managed. Team and managed event types are excluded from `event-types.json`; the export page lists what was left out (edge case in the spec).
- **App connections**: `Credential` rows with `userId = user.id`, `teamId = null`, `delegationCredentialId = null`. This is the single place where `credential.key` is read for output — see Complexity Tracking in plan.md. The export dialog has "Include app connections" (default on, FR-007).

### R13 — Applying app connections safely (FR-029–FR-031)

- **Decision**: An app connection is carried over only if (a) an `App` row with that slug exists and is enabled, (b) the credential `type` equals the type the app store declares for that slug, (c) the app is on the carry-over allow-list, and (d) its `key` parses against that app's credential schema. The v1 allow-list is the set of apps whose credentials are OAuth tokens for endpoints fixed by the app itself (Google Calendar, Office 365 Calendar, Zoom, and other OAuth video/calendar apps confirmed during implementation). Everything else is reported as "reconnect needed": apps whose credential contains a server address or is encrypted with the old instance's key (CalDAV, Apple Calendar, Exchange, ICS feed), payment apps, and apps not installed here.
- **Rationale**: A credential that names its own server would turn the app's later background requests into a way around R5. Allow-listing by credential shape is the only check that is as strong as connecting by hand. OAuth tokens only work when both instances share the app registration; when they do not, the first use fails and the existing invalid-credential handling flags it — the report says "reconnect needed" if the read-only verification call (list calendars) fails during import.
- **Writes**: through `CredentialRepository.create`/update with `CredentialDataService`, always with `userId = target`, `teamId = null`. Selected calendars and the destination calendar are written only with a `credentialId` that this import created or matched.
- **Secrets**: report entries for apps contain app slug and outcome only. Bundle contents are never logged; the logger calls in this feature take ids and counts.

### R14 — Applying bookings (FR-032–FR-037)

- **Decision**: Bookings are written by `AccountMoveBookingRepository` directly, not through the booking services, so that no email, SMS, webhook, reminder, calendar call or payment can be triggered (FR-036). Per booking:
  1. Look up `uid` selecting `id`, `userId`, `updatedAt` only.
  2. Not found → create with the bundle's `uid`, `userId = target`, `userPrimaryEmail = target email`, relations resolved per FR-018 (event type via provenance or null; reference → credential via this import's map or null; `destinationCalendarId` null). A unique-constraint error on `uid` (lost race) is treated as case 3 or 4.
  3. Found, `userId = target` → if `updatedAt` is later than the bundle's export time (clamped to the time the bundle was received), skip as "changed here since export"; otherwise update the allowed fields and replace attendees and references.
  4. Found, any other `userId` (including null) → no further read, no write; report "skipped: conflict" with the `uid` from the bundle and nothing from the existing row.
- **Seats**: `BookingSeat.referenceUid` follows the same rule — reused only if free or already attached to a booking of the target.
- **Never taken from a bundle**: `id`, `userId`, `idempotencyKey`, `oneTimePassword`, `scheduledJobs`, `reassignById`, `destinationCalendarId`, payment rows, internal notes, reports, audit rows. `metadata` is reduced to `videoCallUrl`. `fromReschedule` is kept only when it names a `uid` that is in the bundle or already hosted by the target.
- **Links (FR-037)**: the existing `/booking/[uid]`, `/reschedule/[uid]` and cancel routes resolve by `uid` and seat `referenceUid`; preserving those is sufficient. No route changes.
- **Transaction size**: the bookings step is one transaction (FR-020). Work is done in batches of 500 inside it with an explicit transaction timeout; the item cap in `limits.ts` (50 000 bookings) keeps it bounded.

### R15 — Import from Cal.com (FR-056–FR-059)

- **Decision**: `CalcomSourceClient` reads `/v2/me`, `/v2/schedules`, `/v2/event-types` and `/v2/bookings` (paged, last 24 months) from the entered base address (default `https://api.cal.com`) through R5, with the key in the `Authorization` header, and converts the result with `CalcomBundleConverter` into a normal bundle with an empty `apps.json` and a list of app slugs seen in event-type locations (for the "reconnect" list). The bundle is stored as an ordinary import draft; from there the common path applies.
- **Key handling**: the key is a parameter of one function call chain that runs inside the web process — started by the mutation and continued with `after()` — and is never written to `Task.payload`, the database, a log line or an error message (errors pass through the same redaction as R6). If the process stops mid-read the draft fails with "start again"; that is the price of not storing the key. Re-runs use the retained converted bundle (FR-058).
- **Alternatives considered**: *queue task with the key in the payload* (stores the key); *encrypt the key into the task payload* (still stored, and recoverable by anyone with the instance key).

### R16 — Records for oversight and measurement (FR-054, FR-061, FR-063)

- **Decision**: One append-only table `AccountMoveEvent` (`type`, `actorUserId`, `subjectUserId`, `exportId`/`importId`, `data` JSON with counts, durations and booleans only). It records: export created/downloaded/deleted, import started/completed/failed per way in with per-step timings, re-runs, admin account creation (including approved role/locked), trusted-source changes. The admin *Account moves* view reads `AccountImport`; the events table is the audit trail.
- **Rationale**: The repository has no general admin audit log (only booking and watchlist audits). A feature-local table is the smallest thing that satisfies "recorded with the admin's identity".

### R17 — One import per account at a time (FR-022)

- **Decision**: A partial unique index on `AccountImport(targetUserId) WHERE status IN ('QUEUED','RUNNING')`, created in the migration's SQL. Confirming or re-running an import moves it to `QUEUED`; a unique violation is returned to the caller as "another import is running for this account". **Needs sign-off** (raw SQL in a migration; Prisma cannot express partial indexes).
- **Alternatives considered**: *advisory locks* (released when a step's transaction ends, so they do not span the whole chain).

### R18 — Uploads

- **Decision**: The browser sends the file in parts of at most 4 MB (`PUT …/parts/{n}`, raw body), then calls *complete*. Each part is streamed into one encrypted chunk; the server tracks received bytes and refuses to exceed the configured limit.
- **Rationale**: Avoids buffering 200 MB in a route handler and works behind platforms and proxies with small request-body limits. It maps one-to-one onto the chunked blob store of R3.

## Open points carried forward

1. **Needs sign-off** items above: `fflate` as a direct dependency (R1); nine new tables, one partial index, one new flag and one new `CreationSource` value (R3, R7, R8, R9, R16, R17; data-model.md).
2. The eight **Deviation** items in the spec's Assumptions are still unconfirmed by the PRD author. The plan implements the spec as written.
3. Exact v1 carry-over allow-list of apps (R13) is finalised during implementation against the app store's credential shapes; the rule that decides membership is fixed here.
4. This plan narrows one more thing beyond the spec: a trusted source reached over plain HTTP does not vouch for a confirmed email (R10).
