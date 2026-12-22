# Phase 0 Research: Meeting Polls

**Feature**: `001-meeting-polls` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

No one was available to answer questions, so every open point below was decided from the spec, the PRD decisions recorded in the spec's Assumptions, and the existing code in this repository. Each decision names the code it builds on.

---

## R1. Effective constitution / quality gates

- **Decision**: `.specify/memory/constitution.md` is still the unfilled template (only placeholders, no ratified principles). The plan therefore uses the repository's binding engineering rules as its gates: `CLAUDE.md` and `agents/rules/*.md`. These cover vertical slices, DI with `moduleLoader`, repositories as the only Prisma users, DTOs in `packages/lib/dto`, `select` over `include`, `ErrorWithCode` outside tRPC, no `as any`, no barrel imports, avoiding O(n²) work, 80%+ coverage for new code, PRs under 500 lines and 10 files, i18n for every UI string, and permission checks in `page.tsx`.
- **Rationale**: Gates must come from something ratified. These rules are what the repository's CI and reviewers enforce.
- **Alternatives considered**: Running `/speckit-constitution` first. Rejected because the user asked for this step only.

## R2. Where the feature lives (architecture)

- **Decision**: New vertical slice `packages/features/polls/` with `repositories/`, `services/`, `lib/` (pure functions), `di/` and `tasker/`. tRPC router `packages/trpc/server/routers/viewer/polls/` with a new endpoint `apps/web/pages/api/trpc/polls/[trpc].ts`. Web UI in `apps/web/modules/polls/` and App Router pages under `apps/web/app/`. DTOs in `packages/lib/dto/PollDto.ts`.
- **Rationale**: This follows `architecture-vertical-slices`, `architecture-features-modules` (tRPC hooks only in `apps/web/modules`) and `data-dto-boundaries`.
- **Alternatives considered**: Putting poll procedures in `viewer.bookings`. Rejected because that router is already large, and polls need their own public procedures that work with a participant token.

## R3. Creating bookings from polls (finalize and claim)

- **Decision**: Go through the existing `RegularBookingService.createBooking` (DI container `getRegularBookingService`), behind a thin `PollBookingAdapter` in `packages/features/polls/services/`. Extend `CreateBookingMeta` (`packages/features/bookings/lib/dto/types.d.ts`) with an optional `pollBooking?: { pollUid: string; title: string; description: string | null; guestNames: Record<string, string> }` context. When it is present, `RegularBookingService`:
  1. forces `isConfirmedByDefault = true` (accepted even if the event type requires confirmation, FR-034/FR-039),
  2. skips payment (`paymentAppData.price` is treated as 0),
  3. is called with the existing `skipAvailabilityCheck: true` and `skipEventLimitsCheck: true` flags,
  4. uses the poll title and description as the booking title and description,
  5. writes `metadata.pollUid` (booking metadata is `Record<string,string>`, so no schema change),
  6. applies `guestNames` when it builds guest attendees (around `RegularBookingService.ts` lines 1234–1286, where today guests get only an email).
- Event type resolution: if the poll has `sourceEventTypeId`, the booking uses that event type. Otherwise it uses the owner's dynamic event (`eventTypeSlug: "dynamic"`, `user: owner.username`) and passes the poll duration as the length. **Implementation must verify** that `validateEventLength` accepts arbitrary poll durations on the dynamic path. If it does not, the `pollBooking` context also skips the length validation, because the poll's own validation (5–720 minutes) already applies.
- Booker and attendees: the first selected attendee is the booker (`responses.name/email`) and the rest go in `responses.guests`. For claims, the claimant is the booker. Event-type booking questions answered in the poll are passed through `responses`.
- Booker email blocking (`checkIfBookerEmailIsBlocked`) and booker email verification stay active. These are instance safety rules, and polls must not bypass them.
- **Rationale**: Normal destination calendar, video conferencing, emails and webhooks come for free (FR-034, FR-039, FR-044). The change to the core booking service is small, explicit and typed.
- **Alternatives considered**: (a) Writing booking rows directly from `PollService`. Rejected because it would duplicate EventManager, email and webhook logic and break the "normal booking" guarantee. (b) Auto-creating a hidden "Poll" event type per user. Rejected because it clutters event types and leaks into the public page and API.

## R4. Unclaim, and freeing places when bookings are cancelled elsewhere

- **Decision**: Unclaim calls `BookingCancelService.cancelBooking` (`getBookingCancelService`). Authorization has already been done by `PollSignupService`, and the call is made as the owner (`userId: owner.id`) with `cancelledBy: participant.email`. A claim counts against the limits only while it is active: `PENDING` and newer than 2 minutes, or `CONFIRMED` with a booking whose status is not `CANCELLED` or `REJECTED`. A place freed by cancellation through any route (owner list, API, email link) is therefore free right away, with no hooks in every cancel path. Claim rows whose booking was cancelled are deleted lazily during the next claim transaction on that time.
- **Rationale**: Covers FR-040 and US3-7 without touching the many cancellation entry points.
- **Alternatives considered**: A hook in `handleCancelBooking`. Rejected because it misses API v1/v2 and reject paths and couples bookings to polls.

## R5. Concurrency: claims (SC-004) and finalize (FR-036)

- **Claims decision**: Use two phases.
  1. **Reserve** in one interactive Prisma transaction inside `PrismaPollClaimRepository`: `SELECT … FOR UPDATE` on the `PollParticipant` row, then on the `PollTime` row (always in that order, so no deadlocks), count active claims for both, and insert a `PENDING` claim, or refuse with `ErrorWithCode` `PollTimeFull` / `PollClaimLimitReached`.
  2. **Book** outside the transaction through `PollBookingAdapter`. On success the claim becomes `CONFIRMED` with `bookingId`. On failure the `PENDING` row is deleted and the error is returned (edge case "booking creation fails").
  
  Stale `PENDING` rows older than 2 minutes do not count, which covers process crashes.
- **Finalize decision**: Use a conditional state transition: `updateMany({ where: { id, status: { in: [OPEN, CLOSED] } }, data: { status: FINALIZING, statusBeforeFinalizing: <current>, finalizingStartedAt: now } })`. CLOSED is included because organizers may finalize after the deadline (US8-1). If the update count is 0, the poll is already finalizing or finalized, and the caller gets "This poll was already finalized". The booking is then created. On success the poll becomes `FINALIZED` with `bookingId` and `finalizedStart`. On failure it goes back to `statusBeforeFinalizing`. A `FINALIZING` row older than 5 minutes (crash) can be re-acquired, but only after checking that no booking with `metadata.pollUid` exists. If one exists, the poll is repaired to `FINALIZED`.
- **Rationale**: Row locks give exact limits under 400 concurrent claimants without serializable-transaction retries. The conditional update makes finalize idempotent.
- **Alternatives considered**: Serializable isolation (retry storms under load); a Redis lock (Redis is optional on self-hosted instances); `@@unique` on (time, slot index) (awkward with variable limits).
- **SC-004 latency note**: The reserve step is a few indexed row operations (well under 50 ms). End-to-end claim latency includes `RegularBookingService`. To meet the p95 of 300 ms, email and SMS sending goes through the existing `booking-email-sms-tasker` path when that flag is on, and a load test (k6 script in `quickstart.md`) is part of the beta gate. This is recorded as the main performance risk.

## R6. Viewer identity, personal links and remembered browsers

- **Decision**:
  - Personal token: 32 bytes from `crypto.randomBytes`, base64url (256 bits, more than FR-012's 128). Stored as `tokenHash` (SHA-256, `@unique`, used for lookup) plus `tokenEncrypted` (`symmetricEncrypt` with `CALENDSO_ENCRYPTION_KEY`, needed to re-send the same link). Neither field ever appears in a DTO.
  - Remembered browser: an HttpOnly, `Secure` (on HTTPS) cookie named `cal-poll-<pollUid>` whose value is the raw token, `Max-Age` 180 days, `Path=/`. Use `SameSite=Lax` on first-party pages. On the embed route use `SameSite=None; Secure; Partitioned` (CHIPS), so the cookie works inside third-party iframes and stays partitioned per embedding site. **Reset link** rotates the token, which invalidates the old link and every cookie holding it.
  - Redeeming `?p=<token>`: the poll page client calls `polls.redeemToken`, which validates the token and sets the cookie through `ctx.res`, then `router.replace`s the URL without `p`. Poll pages send `Referrer-Policy: no-referrer` and `robots: noindex, nofollow`. The `p` query parameter is added to the logger's redaction list.
  - Resolution order, in `PollAccessService.resolveViewer`: (1) session user is the poll owner → `OWNER`; (2) valid token from the `x-cal-poll-token` header (embed fallback) or the cookie → that participant (`CO_ORGANIZER` or `PARTICIPANT`); (3) session user with a **verified** email (`emailVerified != null`) matching a row → that participant, with `userId` linked on first match; (4) otherwise `VISITOR`.
- **Rationale**: Meets FR-011–FR-013 and the anti-takeover rule. A raw-token cookie is simple, and rotating the token revokes it.
- **Alternatives considered**: Signed cookie with participant id and version (more code, same guarantees); storing only a hash and generating a new token on every "send my link" (that would invalidate links already emailed, which confuses invitees).

## R7. Enforcing visibility on the data (FR-020–FR-023)

- **Decision**: One pure function `projectPollForViewer(snapshot, viewer)` in `packages/features/polls/lib/projectPollForViewer.ts` builds the DTO for each role (see [contracts/poll-view-dto.md](./contracts/poll-view-dto.md)). Participants get a `PollParticipantViewDto` that has no `email` field for other rows, no tokens, and no `conflicts` or `activity` fields at all, so missing data is structural, not hidden by the UI. Organizers get `PollOrganizerViewDto`. The browser runs the same projector (imported from `packages/features/polls/lib`, which has no server dependencies) to render **View as participant** instantly from the organizer data.
- Caching: only the **raw snapshot** (poll, times, rows, answers, claims, comments) is cached, keyed `poll:<uid>:v<version>`, with a 10 s TTL through the existing `RedisService` when Redis is configured, or skipped otherwise. Every write increments `Poll.version` in the same transaction, so the next read uses a new key and is never stale after a save. Projected per-viewer payloads are never cached, so no viewer can get another viewer's projection.
- **Rationale**: Applies the spec's security deviation. The projection is testable as a pure function (SC-005).
- **Alternatives considered**: Next.js `unstable_cache` per page (cache keys hard to make per-viewer safe); hiding data in the UI only (forbidden by the spec).

## R8. Owner calendar conflicts (FR-022, US7)

- **Decision**: `PollConflictService` uses the owner's credentials and selected calendars and calls `getBusyCalendarTimes(..., mode: "overlay")` (`packages/features/calendars/lib/CalendarManager.ts`). Overlay mode returns event titles from calendars that support `getAvailabilityWithTitles`, the same path as `viewer.availability.calendarOverlay`. The range is from the earliest to the latest proposed time. Matching uses sort plus a two-pointer sweep (O((n+m) log)). It is called only from organizer procedures (`polls.getForOrganizer`). Calendar name comes from the credential's `SelectedCalendar` / `externalId`.
- **Rationale**: Reuses existing calendar code, and the privacy rule ("titles shown only to the calendar owner") is extended only to co-organizers, as the spec allows.

## R9. Check against my calendar (FR-024–FR-030): SSRF-safe fetching

- **Findings**: `packages/lib/ssrfProtection.ts#validateUrlForSSRF` **allows private IPs and HTTP on self-hosted instances** (`IS_SELF_HOSTED`) and **allows the request when DNS fails**. It also validates DNS separately from the connection, so DNS rebinding can get through. It cannot be used as is for an endpoint any anonymous visitor can call. `ICSFeedCalendarService.fetchCalendars` uses plain `fetch` with no limits.
- **Decision**: Add a strict fetcher `fetchUntrustedUrl` in `packages/lib/safeFetch/fetchUntrustedUrl.ts`, using Node's built-in `node:http`/`node:https` (no new dependency):
  - Schemes `http:`, `https:` and `webcal:` (rewritten to `https:`) only. URLs with userinfo are accepted, but the credentials are never echoed or logged.
  - A custom `lookup` on the request agent resolves the name and validates **the address actually used for the socket** with `isPrivateIP` / `isBlockedHostname` from `ssrfProtection.ts` (both exported for reuse). This blocks rebinding. Literal-IP hosts are checked directly. Cloud-metadata names and addresses are always blocked, even if allowlisted.
  - Allowlist: `PollInstanceSettings.calendarCheckAllowlist` entries are hostnames (exact or `*.suffix`) or CIDRs. A destination is "internal-allowed" only if its hostname or resolved IP matches an entry.
  - Redirects are followed manually (`maxRedirects: 5`), and the full check runs again on every hop.
  - Limits: 10 s total deadline (AbortController), body read stops at 5 MB, `Accept: text/calendar, */*;q=0.1`, no cookies or auth forwarded.
  - Blocked attempts are logged with host and reason only.
- Parsing: extract the VEVENT-to-busy-interval logic from `ICSFeedCalendarService.getAvailability` into `packages/app-store/ics-feedcalendar/lib/parseIcsBusyTimes.ts`, and have both the ICS Feed app and polls call it (FR-025: "a link working in one works in the other"). The ICS Feed app keeps its behaviour. Its fetching is left as is (out of scope).
- Diagnosis: `classifyNonCalendar(body, contentType)` → `EMPTY | HTML_PAGE | SIGN_IN_PAGE | NOT_A_CALENDAR`. Public destinations also return `preview` (first 300 characters, control characters stripped, rendered as text). Allowlisted internal destinations never return `preview`.
- Admin switch and rate limit: when `calendarCheckEnabled` is false, the procedure throws `NOT_FOUND` and the UI hides the option. The limit is 10 checks per visitor (IP hash) per poll per hour (R11).
- **Rationale**: Meets FR-026–FR-029 and SC-006, and reuses the existing IP classification.
- **Alternatives considered**: Adding `undici` with a custom dispatcher (new dependency, which needs approval); fetching the ICS in the browser (CORS blocks most feeds, and it would leak the feed URL to fewer controls).

## R10. "Use my connected calendars" (FR-030)

- **Decision**: An authed procedure `polls.checkConnectedCalendars` calls `getBusyCalendarTimes` with the **viewer's own** credentials in `"slots"` mode (no titles) and returns per-time busy/free booleans only.

## R11. Rate limiting without Unkey

- **Findings**: `packages/lib/rateLimit.ts` turns into a no-op when `UNKEY_ROOT_KEY` is missing, which is the common case on self-hosted instances. The spec's limits (3 link emails per email per poll per hour; 10 calendar checks per visitor per poll per hour) must hold everywhere.
- **Decision**: Add a small DB-backed fixed-window limiter, `PrismaPollRateLimitRepository.hit(key, windowSeconds, limit)`, using one atomic `INSERT … ON CONFLICT ("key") DO UPDATE SET count = CASE WHEN windowStart < now()-window THEN 1 ELSE count+1 END … RETURNING count`. Keys are `link:<pollId>:<emailLower>`, `cal:<pollId>:<ipHash>`, `save:<pollId>:<ipHash>` (30/h), `comment:<pollId>:<ipHash>` (20/h) and `claim:<pollId>:<ipHash>` (30/h). The IP is HMAC-SHA256'd with `NEXTAUTH_SECRET` so raw IPs are never stored. The existing `checkRateLimitAndThrowError` (Unkey `core`) is also applied when configured. Expired rows are removed by the poll deadline task sweep and by a `DELETE … WHERE windowStart < now() - 1 day` piggybacked on the deadline cron.
- **Alternatives considered**: Redis only (optional on self-hosted instances); in-memory limits (break with several instances).

## R12. Deadlines, auto-finalize and reminders

- **Decision**: Use the existing legacy Tasker (`packages/features/tasker`), which supports `scheduledAt`, `referenceUid` and `cancelWithReference` and is processed by `apps/web/app/api/tasks/cron`. Add two task types, `pollDeadline` and `pollDeadlineReminder`, both with `referenceUid = poll:<uid>:deadline|reminder`. They are (re)scheduled whenever the deadline is set or changed and cancelled on close, finalize and delete. `pollDeadline` runs `PollFinalizationService.autoFinalize` (group with autoFinalize) or `close` (otherwise). Both are idempotent through the R5 state transition. Deadline enforcement for answers and claims does **not** rely on the task: every write checks `deadline <= now` at request time.
- Auto-finalize choice: `selectAutoFinalizeTime(times, answers)` returns the most YES answers, ties broken by earliest start, or `null` when nobody answered YES. That function is pure and unit-tested.
- **Alternatives considered**: Trigger.dev `schemaTask` (optional infrastructure and `ENABLE_ASYNC_TASKER` toggles; the legacy Tasker is always available on self-hosted instances).

## R13. Feature flag and instance settings

- **Decision**: Add `"meeting-polls": boolean` to `AppFlags` (`packages/features/flags/config.ts`) and a migration seeding `('meeting-polls', true, 'OPERATIONAL', …) ON CONFLICT DO NOTHING`. That makes the flag ON for new installs and upgrades (FR-001), and admins toggle it in the existing Settings → Admin → Features page. The global check is `FeaturesRepository.checkIfFeatureIsEnabledGlobally("meeting-polls")`, enforced in a `pollsFeatureEnabledMiddleware` on every poll procedure, in every poll `page.tsx` (`notFound()`), and in the `/<username>` poll-link query.
- Instance settings: a new single-row model `PollInstanceSettings` (id = 1, the same pattern as `Deployment`) with defaults, edited on a new page `settings/(admin-layout)/admin/polls/page.tsx` through `viewer.admin.pollSettings.{get,update}` (`authedAdminProcedure`).
- **Alternatives considered**: Adding columns to `Deployment` (mixes unrelated concerns); environment variables (FR-002 requires an admin UI).

## R14. Booking audit actor (FR-045)

- **Findings**: `BookingAuditProducerService.queueCreatedAudit/queueCancelledAudit` exist but `RegularBookingService` does not call them, and actors are built with `makeUserActor`, `makeGuestActor` and `makeSystemActor`.
- **Decision**: `PollBookingAdapter` queues the audit after booking creation or cancellation with the real actor (owner → `makeUserActor(owner.uuid)`, co-organizer or claimant → `makeGuestActor({email,name})`, auto-finalize → `makeSystemActor()`) and source `WEBAPP` (or `SYSTEM` for auto-finalize). Extend `BookingAuditContextSchema` with an optional `pollUid`. `isBookingAuditEnabled` comes from the `booking-audit` flag, as elsewhere.

## R15. Emails

- **Decision**: New templates in `packages/emails/templates/` (class style, `BaseEmail`) with React bodies in `packages/emails/src/templates/`: `PollInvitationEmail`, `PollPersonalLinkEmail`, `PollCoOrganizerEmail`, `PollFinalizedEmail` (with an ICS attachment built with the existing `generateIcsString` helper), `PollDeadlineReminderEmail` and `PollAutoFinalizeResultEmail`. They are exposed through `packages/emails/poll-email-service.ts` (same pattern as `workflow-email-service.ts`). All user text is rendered as React text nodes, which escapes it (FR-043). Subjects strip CR and LF. Sending is wrapped in `PollNotificationService` so services do not import email code directly.

## R16. Public booking page link (FR-041)

- **Decision**: `@server/lib/[user]/getServerSideProps` gets one extra repository call, `PollRepository.findLatestOpenLinkedByEventTypeIds(eventTypeIds)`. It is a single `DISTINCT ON ("sourceEventTypeId") … ORDER BY "sourceEventTypeId", "createdAt" DESC` query filtered by `status = OPEN`, `showOnBookingPage = true` and `deadline IS NULL OR deadline > now()`, run only when the flag is on. It returns a map `eventTypeId → pollUid`, which `users-public-view.tsx` renders as "Vote on a time →". Hidden event types are already excluded from the list.

## R17. Embed (`<cal-poll uid="…">`, FR-048)

- **Decision**: Register a `cal-poll` custom element in `packages/embeds/embed-core/src/embed.ts`. Its `connectedCallback` creates the same inline iframe as `cal-inline`, pointing at `/poll/<uid>/embed`. The route `apps/web/app/(booking-page-wrapper)/poll/[uid]/embed/page.tsx` uses `withEmbedSsrAppDir` and the same `PollPage` component. The middleware already handles `/:path*/embed`. Privacy rules are identical because the same procedures and projector are used. Remembered browsers inside the embed use the partitioned cookie (R6). If third-party cookies are fully blocked, the iframe keeps the token in memory for the session and sends it through `x-cal-poll-token`.

## R18. Bookings list integration (FR-042, US1-7)

- **Decision**: Bookings → Polls is a static route `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/` (a static segment takes precedence over `[status]`), plus `polls/new` and `polls/[uid]` (management). A "Polls" tab is added to the bookings tab navigation. Booking list items whose `metadata.pollUid` is set show a "From poll" badge linking to `/bookings/polls/<uid>`. The poll links to `/booking/<bookingUid>`.

## R19. CSV export (FR-008, US8-7)

- **Decision**: `buildPollCsv(snapshot)` runs on the server in `PollExportService` and returns a string. Every cell goes through `neutralizeCsvFormula` (prefix `'` when the value starts with `=`, `+`, `-`, `@`, `\t` or `\r`) and then the existing `sanitizeValue` from `packages/lib/csvUtils.ts`. Columns: name, email, role, one column per time, booking-question answers, comment. Tokens are never included. The client downloads it with the existing `downloadAsCsv`.

## R20. Invite list parsing (FR-009)

- **Decision**: `parseInviteList(text)` is a pure function. It takes one entry per line, either `email` or `name,email` (trimmed, optional quotes), validates with the existing `isValidEmail`, lower-cases emails, and reports `invalid[]` and `duplicates[]` (both within the paste and against existing rows). Inserts use `createMany({ skipDuplicates: true })` and respect `maxParticipantsPerPoll`. Up to 500 lines are accepted per request.

## R21. Week-view time picker and availability (FR-004)

- **Decision**: Reuse the owner's availability from the existing `viewer.availability.user` query and the existing weekly calendar component used by troubleshooter and calendar-view (`apps/web/modules/calendar-view`). Times outside availability get a dashed outline class. Times are stored in UTC, and the participant view converts them with the browser time zone and the existing `TimezoneSelect`.

## R22. Testing strategy

- **Decision**:
  - Unit tests (Vitest, `TZ=UTC`) for every pure lib function: projection, row-save rules, invite parsing, CSV neutralization, auto-finalize selection, the claim-limit arithmetic, the token helpers, IP and allowlist matching, and the ICS non-calendar classifier.
  - Service tests with fake repositories.
  - DB integration tests (`*.integration-test.ts`, existing pattern) for claim concurrency (50 parallel claims on one place → exactly 1), finalize idempotency (parallel finalize → 1 booking) and rate-limit upserts.
  - `fetchUntrustedUrl` tests against a local `http.createServer` with redirect chains to `127.0.0.1`, `169.254.169.254`, `[::ffff:127.0.0.1]` and an allowlisted host.
  - Playwright E2E `apps/web/playwright/polls.e2e.ts` for US1–US3 and US5 (needs the `ready-for-e2e` label).
- **Rationale**: `testing-coverage-requirements` (80%+). Security-critical paths (SC-005, SC-006) are covered by automated tests, as the success criteria require.
