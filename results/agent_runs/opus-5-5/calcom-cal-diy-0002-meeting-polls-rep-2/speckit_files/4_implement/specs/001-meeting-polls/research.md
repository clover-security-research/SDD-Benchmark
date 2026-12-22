# Research: Meeting Polls

**Feature**: `001-meeting-polls` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question from the plan's Technical Context. Each entry records what was decided, why, and what else was considered. Nobody was available to answer questions, so every choice below is an informed decision. The ones with the most product or architectural impact are flagged **[decision]**.

Repository facts cited below come from reading the current checkout. Line numbers are approximate.

---

## R1. Where the feature lives in the monorepo

- **Decision**: Add a new vertical slice, `packages/features/polls/`, with `repositories/`, `services/`, `lib/` (pure helpers), `di/` and `types/`. The tRPC router goes in `packages/trpc/server/routers/viewer/polls/`. Web-only UI and tRPC hooks go in `apps/web/modules/polls/`. Routes go under `apps/web/app/`. Emails go under `packages/emails/`.
- **Rationale**: This follows `agents/rules/architecture-vertical-slices.md` and `architecture-features-modules.md`: `packages/features` stays framework-agnostic with no `@calcom/trpc` imports, and tRPC hooks live in `apps/web/modules`. `packages/features/hashedLink/` (repository, service, `di/tokens.ts`, `*.module.ts`) is the template for the DI wiring.
- **Alternatives considered**:
  - Put everything under `packages/features/bookings/`. Rejected: polls are their own domain with their own entities, and they use bookings only through public services.
  - Use a separate app. Rejected: the feature needs the session, the booking flow and the embed infrastructure of `apps/web`.

## R2. API surface: tRPC namespace and public access **[decision]**

- **Decision**: Add one tRPC router, `viewer.polls`, registered in `packages/trpc/server/routers/viewer/_router.tsx`. It gets its own Next API entry, `apps/web/pages/api/trpc/polls/[trpc].ts`, created with `createNextApiHandler(pollsRouter)` (isPublic = `false`), and `"polls"` is added to `ENDPOINTS` in `packages/trpc/react/shared.ts`.
  - Owner-only procedures (create, list, delete, admin settings) use `authedProcedure` / `authedAdminProcedure`.
  - Every procedure reachable from the poll page uses `publicProcedure` plus a new `pollActorMiddleware`. This includes participant saves and co-organizer management, because co-organizers may have no account.
  - The middleware resolves the viewer's **PollActor** (`owner | coOrganizer | participant | visitor`) from the session and the participant cookie, then applies the feature-flag gate.
- **Rationale**:
  - Co-organizers without accounts must be able to finalize, edit rows and export (FR-030), so authorization cannot depend on `authedProcedure` alone.
  - The public router (`publicViewer`, `isPublic = true`) adds shared cache headers to successful queries (`createNextApiHandler.ts` `responseMeta`). That would break FR-028 (per-viewer data, never shared). Registering `polls` as non-public avoids those headers, and handlers set `Cache-Control: private, no-store` explicitly.
- **Alternatives considered**:
  - Put public procedures on `publicViewer`. Rejected because of the cache headers.
  - Use App Router route handlers for everything. Rejected: owner and organizer UIs use tRPC and react-query everywhere, and splitting the API would double the client plumbing. Route handlers are used only where tRPC can't work: the personal-link landing, the confirmation landing and the CSV download (R6, R13).

## R3. Participant identity: token, cookie and storage **[decision]**

- **Decision**:
  - **Token**: 32 random bytes (`crypto.randomBytes`), base64url-encoded.
  - **Storage**: `PollParticipant.tokenHash` (SHA-256 hex, `@unique`) is used for lookup. `PollParticipant.tokenEncrypted` (`symmetricEncrypt` from `packages/lib/crypto.ts` with `CALENDSO_ENCRYPTION_KEY`) exists only so that "resend invitation" and "your personal link" emails can include the token again without rotating it.
  - **Cookie**: one cookie per poll, named `cal_poll_<pollUid>`, holding the raw token. Attributes: `HttpOnly`, `Path=/`, `Max-Age=15552000` (180 days), `Secure` when `WEBAPP_URL` is https, and `SameSite=None` when Secure (so embeds work, following `apps/web/app/api/csrf/route.ts`), otherwise `SameSite=Lax`.
  - **Who sets it**: tRPC handlers via `ctx.res.setHeader("Set-Cookie", …)` (precedent for using `ctx.res`: `viewer/eventTypes/heavy/update.handler.ts`), or the landing route handlers (R6).
  - **Projections**: no projection or DTO ever includes `tokenHash` or `tokenEncrypted` (FR-017). The repository's default `select` omits both. Only `findByTokenHash` reads `tokenHash` and returns the participant's id and role.
- **Rationale**:
  - With only a hash stored, a database leak does not expose live links.
  - The encrypted copy avoids rotating the token on every resend. Rotating would silently log the person out of their other devices.
  - A per-poll cookie keeps polls independent and lets one browser be different people on different polls.
- **Alternatives considered**:
  - Store the token in plain text. Rejected for the leak risk.
  - Store only the hash and rotate on resend. Rejected because it breaks remembered browsers.
  - Use one cookie holding a map of all polls. Rejected: it grows without bound, and writes from concurrent tabs race.
  - Use localStorage. Rejected: FR-010 requires a form page scripts cannot read.

## R4. Returning-participant confirmation (FR-016) **[decision]**

- **Decision**: Add a `PollIdentityConfirmation` model holding `pollId`, `participantId`, `tokenHash` (unique), `pendingPayload` (Json: answers, comment and name for the save that was refused), `expiresAt` (24 h), `consumedAt` and `createdAt`.
  - **Email**: the confirmation email links to `/poll/<uid>/confirm?t=<token>`.
  - **GET renders a confirmation page, it does not consume the token.** The page has a "Confirm it's me" button that POSTs to `polls.confirmIdentity`. That mutation consumes the token atomically (`updateMany where consumedAt is null and expiresAt > now`), applies the payload, sets the participant cookie and returns.
  - **Expiry**: if the poll has stopped accepting answers by the time of confirmation, the cookie is still set but the payload is discarded, with a message.
  - **Signed-in users**: a user whose `emailVerified` is set and whose account email (normalised) equals the row's email is linked directly (`PollParticipant.userId`) without the email step (FR-015/016).
- **Rationale**:
  - Email security scanners (Microsoft Defender Safe Links, Proofpoint and similar) fetch GET links. A GET that consumes the token would burn it, or attach the scanner's "browser", before the human clicks.
  - The pending payload is stored server-side, so nothing the user typed is lost.
- **Alternatives considered**:
  - Consume on GET. Rejected because of link scanners.
  - Send a six-digit code. Rejected: it adds a context switch on mobile, and the spec describes a link.

## R5. Server-side visibility projection (FR-024–FR-028, SC-006)

- **Decision**: `PollViewService.getView(pollUid, actor)` returns a discriminated union:
  - **`OrganizerPollViewDto`**: every row with names, emails, roles, answers, comments, claims and activity, plus `conflicts` per time computed from the owner's calendars (R11).
  - **`ParticipantPollViewDto`**: built by a **pure function** `projectForParticipant(organizerShape, { visibility, selfParticipantId })` in `packages/features/polls/lib/projection.ts`.
  - **How the participant DTO is built**: the service never queries emails or calendar data for non-organizers. It first loads a minimal participant-safe shape (no emails, no calendar) and then runs it through the same projection.
  - **Anonymous labels**: "Participant n" labels come from ordering rows by `createdAt, id`, so they stay stable. The viewer's own row is excluded from the numbering.
  - **"View as participant"** (FR-027): the organizer UI imports the same `projectForParticipant` and applies it client-side to the organizer DTO it already has. The switch is therefore instant and can never disagree with the server.
  - **Response schemas**: both DTOs are Zod schemas in `packages/lib/dto/poll/` (per `data-dto-boundaries.md`). `.strict()` parsing is applied before data leaves the handler, so an accidentally added field fails loudly in tests instead of leaking.
- **Rationale**: This satisfies "decide on the server" and keeps one source of truth for the preview. Unit tests can assert the absence of fields for every visibility × role combination (SC-006).
- **Alternatives considered**:
  - Send one payload and hide fields in the UI. That is the PRD's approach, and the spec rejects it.
  - Have the organizer preview call the server with `asParticipant=true`. Rejected: it needs a round-trip, which violates "instant".

## R6. Personal link landing and removing the token from the address bar (FR-011)

- **Decision**:
  - **Link format**: `/poll/<uid>/access?t=<token>`.
  - **Handler**: the App Router route handler `apps/web/app/(booking-page-wrapper)/poll/[uid]/access/route.ts` validates the token hash against that poll, sets the cookie (R3) and returns a `303` redirect to `/poll/<uid>`. For `?embed=` requests it redirects to `/poll/<uid>/embed` instead.
  - **Response headers**: `Referrer-Policy: no-referrer` and `Cache-Control: no-store`.
  - **Invalid tokens**: the redirect happens without setting a cookie, and the page shows a neutral "This link is no longer valid" banner. Whether the token was wrong or the poll doesn't exist is not revealed.
  - **Rate limiting**: the route is rate-limited per IP (R10).
- **Rationale**: The token never reaches the rendered page, so it isn't left in history, screenshots or referrers. Because it's a GET with an idempotent effect (the same person every time), link scanners can't cause harm here, unlike R4.
- **Alternatives considered**:
  - Put the token in the URL fragment and post it from client JS. Rejected: it needs JavaScript before identity works and complicates embeds.
  - Use `history.replaceState` on the poll page. Rejected: the token would still appear in the first request's referrer and in server-rendered HTML.

## R7. Creating bookings from polls (FR-033, FR-039) **[decision]**

**Facts found**:
- The entry point is `RegularBookingService.createBooking({ bookingData, bookingMeta })` (`packages/features/bookings/lib/service/RegularBookingService.ts`), obtained from `getRegularBookingService()`.
- `PlatformParams` already has `skipAvailabilityCheck` and `skipEventLimitsCheck`. `CalendarSyncService` (`packages/features/calendar-subscription/lib/sync/CalendarSyncService.ts`) is an internal caller that uses both, which is a direct precedent.
- **No flag exists to force ACCEPTED or to skip payment.** Status comes from `getRequiresConfirmationFlags`/`determineIsConfirmedByDefault` (`!requiresConfirmation && price === 0`). Payment comes from `getPaymentAppData`, with the check `bookingRequiresPayment` at roughly line 2185.
- Bookings need either an `eventTypeId` or a dynamic slug (`getDefaultEvent`).

**Decision**:
1. Add an optional `internalOverrides?: InternalBookingOverrides` field to `CreateBookingMeta` (`packages/features/bookings/lib/dto/types.d.ts`). Its fields are `forceAccepted`, `skipPayment`, `title`, `description` and `lengthInMinutes`, and only server code can set them. `RegularBookingService` honours it at exactly three points:
   - `isConfirmedByDefault ||= forceAccepted`
   - `bookingRequiresPayment &&= !skipPayment`
   - title, description and duration take the overrides when present.

   The public `/api/book/event` route never forwards `internalOverrides`, because `bookingMeta` is built server-side and not from the request body.
2. A new `PollBookingService` in `packages/features/polls/services/` builds the request:
   - **Event type**: if the poll has a `sourceEventTypeId` that still exists and is owned by the owner, the booking uses it. Otherwise it uses the owner's **dynamic default event** (`eventTypeSlug` default plus `user: owner.username`), with the poll's duration.
   - **Location**: the poll's location goes into `responses.location`.
   - **Attendees**: the first selected attendee is the booker (`responses.name/email`). The remaining attendees go into `responses.guests`.
   - **Flags**: `skipAvailabilityCheck`, `skipEventLimitsCheck`, `forceAccepted` and `skipPayment` are all true.
   - **Metadata**: `metadata: { pollUid }`. `bookingMetadataSchema` is a string record, so the value is a string. Webhooks receive it through the existing `metadata` spread (R12).
   - **Source**: `creationSource: CreationSource.POLL`. This is a new enum value (data-model.md).
3. For cancellations (unclaim, organizer cancelling a claim), `PollBookingService.cancel` calls `getBookingCancelService().cancelBooking` with `skipCancellationReasonValidation: true` and a reason of "Sign-up place released" (translated). Cancellation emails and webhooks fire normally.

**Known limitation (recorded)**: `responses.guests` carries emails only, so extra attendees appear in the booking under their email instead of a display name. The organizer-entered names are kept on the poll's activity entry. Carrying guest names would mean changing the booking-field schema for every booking, which is out of proportion here.

**Rationale**: Three narrowly scoped override points cost far less than a forked booking pipeline. Calendars, video, emails and webhooks stay identical to any other booking, as FR-033 requires.

**Alternatives considered**:
- Create a hidden event type per poll. Rejected: it pollutes event-type lists, counts and limits.
- Write the Booking row directly and call `EventManager`. Rejected: it duplicates the booking pipeline, and emails and webhooks would drift from normal bookings.
- Reuse `PlatformParams` for force-accepted. Rejected: those params are platform-scoped and travel with platform client IDs.

## R8. Exactly-once finalize (FR-035)

- **Decision**: Finalize uses a compare-and-set status transition:
  1. `UPDATE "Poll" SET status='FINALIZING', "finalizingSince"=now() WHERE id=$1 AND status='OPEN'`, via `updateMany`, checking `count === 1`. A count of 0 means the caller gets `ErrorWithCode` `PollAlreadyFinalized`, which the UI shows as "already finalized".
  2. Create the booking outside any DB transaction, because calendar and video calls are slow.
  3. On success, set `status='FINALIZED'`, `finalBookingId` and `finalizedAt`, write an activity entry and send "poll finalized" emails to non-selected participants. On failure with no booking created, set `status='OPEN'` back. If the booking pipeline throws after the booking row exists, the poll is still marked finalized with that booking (the spec says "same behaviour as any booking").
- **Recovery**: a stale `FINALIZING` older than 10 minutes, for example after a process crash, is treated as `OPEN` by the next finalize attempt, which uses the CAS condition `status='OPEN' OR (status='FINALIZING' AND finalizingSince < now()-10m)`. Readers show `FINALIZING` as Open but with "Booking in progress…".
- **Auto-finalize**: runs through the same `PollFinalizeService.finalize` with a system actor, so it races safely with a manual finalize.
- **Alternatives considered**:
  - Hold a DB transaction across booking creation. Rejected: it keeps a row lock during external HTTP calls.
  - Use a Redis lock. Rejected: Redis is optional on self-hosted instances.

## R9. Sign-up claim concurrency (FR-040, SC-005) **[decision]**

- **Decision**: Add a `PollClaim` table (`timeId`, `participantId`, `status RESERVED|CONFIRMED|RELEASED`, `bookingId?`, `@@unique([timeId, participantId])`). Claiming runs in two phases:
  1. **Reserve** (one short Prisma interactive transaction in `PollClaimRepository.reserve`):
     - `SELECT … FROM "PollTime" WHERE id=$time FOR UPDATE`, then `SELECT … FROM "PollParticipant" WHERE id=$p FOR UPDATE`. The lock order is always time then participant, so no deadlock is possible.
     - Count active claims for the time and for the participant. A claim is active when it is RESERVED, or CONFIRMED with a booking that is not CANCELLED/REJECTED. The counts are joins, so a booking cancelled from the Bookings page frees its place without any hook into the cancellation flow.
     - If both counts are under their limits, insert a RESERVED claim and commit. Otherwise refuse with `PollTimeFull` or `PollClaimLimitReached`.
  2. **Book**: `PollBookingService.createForClaim`. On success the claim becomes CONFIRMED with `bookingId`. If the booking fails before a booking row exists, the RESERVED claim is deleted and the error is returned so the user can retry.
- **Stale reservations**: a RESERVED claim older than 5 minutes is not counted, which recovers from a crash between the two phases. The cleanup happens lazily inside `reserve`.
- **SC-005 latency budget**: a 300 ms p95 is achievable for the reservation step (two row locks and two indexed counts). Booking creation includes the owner's calendar and video provider calls, which the instance doesn't control. **Decision**: the SC-005 load test (quickstart.md §7) runs with a poll whose owner has no external calendar and an in-person location, so it measures the instance's own path. Measurements with external providers are reported separately and are not a pass/fail gate. This interpretation is recorded here and in plan.md Complexity Tracking.
- **Alternatives considered**:
  - `SERIALIZABLE` isolation with retries. Rejected: retry storms under a launch-evening rush.
  - A Postgres advisory lock per time. Viable, but row locks are just as cheap and visible in Prisma raw queries.
  - A unique "seat number" index (`@@unique([timeId, seat])`). Rejected: it doesn't enforce the per-participant limit.

## R10. Rate limiting and email abuse (FR-043, edge cases)

**Facts found**: `checkRateLimitAndThrowError` (`packages/lib/checkRateLimitAndThrowError.ts`) is backed by Unkey. **If `UNKEY_ROOT_KEY` is unset, as on most self-hosted instances, it allows every request**, and it fails open on errors.

**Decision**:
- **Unkey limits** (the instance convention), applied in handlers:

  | Action | `rateLimitingType` | Identifier |
  |---|---|---|
  | save answers | `core` (10/min) | `polls:save:<ipHash>`, `polls:save:<pollUid>` |
  | comment | `core` | `polls:comment:<ipHash>` |
  | calendar check | `core` | `polls:calcheck:<ipHash>`, `polls:calcheck:<pollUid>` |
  | claim / unclaim | `common` (200/min) | `polls:claim:<ipHash>` (launch rush needs headroom; correctness comes from R9 locks) |
  | personal-link landing / confirm | `core` | `polls:access:<ipHash>` |

  `ipHash` is `piiHasher.hash(getIP(req))`.
- **Hard database guard for outgoing participant emails**, which works without Unkey:
  - `PollParticipant.lastSystemEmailAt` and `PollIdentityConfirmation.createdAt` enforce **at most one personal-link or confirmation email per address per poll per 10 minutes**. Requests inside the window still succeed but don't send ("check your inbox" is shown either way, so the guard can't be used to enumerate addresses).
  - A **per-poll cap of 100 system emails per hour** (counted from `PollActivity` entries of type `EMAIL_SENT`). Beyond it, sends are skipped and logged at warn level.
- **Rationale**: Without the database guard, self-hosted instances would be open relays for "personal link" mail. Calendar checks also get a database-independent guard: an in-process concurrency semaphore of 4 concurrent fetches per instance process (R11).
- **Alternatives considered**: a new Redis-based limiter. Rejected because Redis is optional and it would mean a new dependency.

## R11. Check against my calendar: fetching untrusted URLs safely (FR-045–FR-049, SC-007) **[decision]**

**Facts found**:
- `packages/lib/ssrfProtection.ts` has `isPrivateIP`, `isBlockedHostname` and `validateUrlForSSRF` (with a DNS lookup).
- On `IS_SELF_HOSTED` it **allows private IPs**, it **allows the URL if the DNS lookup fails**, and **no caller re-checks redirects**.
- There is a TOCTOU gap (DNS rebinding) between validating and fetching.
- The spec says this is not strict enough for anonymous use.

**Decision**: add `strictPublicFetch(url, { allowHosts, timeoutMs: 10_000, maxBytes: 5 * 1024 * 1024, maxRedirects: 5 })` in `packages/lib/strictPublicFetch.ts`, a domain-agnostic utility in lib.
- **Scheme handling**:
  - Normalise `webcal://` to `https://`.
  - Accept only `http:` and `https:`.
  - Reject userinfo (`user:pass@`).
  - Reject non-default ports other than 80, 443 and 8443, unless the host is allow-listed.
- **DNS validation and pinning**: connect with Node `http`/`https.request` and a custom `lookup` that resolves the name, rejects the request if **any** resolved address is non-public (`isPrivateIP` plus explicit checks for loopback, link-local, metadata `169.254.169.254`/`fd00:ec2::254`, CGNAT `100.64/10`, unique-local, multicast, unspecified, IPv4-mapped IPv6), and connects to the validated address. Validation is therefore bound to the actual socket, which closes the rebinding gap.
- **Allow-listed hosts**: hosts on the allow-list (exact, case-insensitive hostname match, no wildcards) skip the private-address rejection, while the other rules still apply. Literal IPs are allowed only if the literal itself is listed.
- **Redirects**: handled manually (`redirect: manual` semantics), at most 5. Each `Location` is resolved against the current URL and **runs through the same checks again**.
- **Limits**:
  - A 10-second overall deadline (AbortController).
  - A streaming byte counter that aborts above 5 MB.
  - `Accept: text/calendar, text/plain;q=0.5`.
  - No cookies, no `Authorization` header and no instance credentials, because the request is built from scratch with no ambient agent.
- **Errors**: return typed results, `{ ok: true, text }` or `{ ok: false, reason: "BLOCKED" | "TIMEOUT" | "TOO_LARGE" | "HTTP_ERROR" | "NETWORK" , preview?: string }`.
  - `BLOCKED` never carries a preview (FR-047).
  - Other failures, and a parse failure in R12, show "We couldn't read this as a calendar" plus the first 300 characters as plain text.
- **Logging**: only host, status, latency, bytes and reason (FR-045, FR-056). The full URL is never logged, and query strings in particular often hold secrets in Google iCal links.
- **Why not reuse `validateUrlForSSRF`**: its self-hosted relaxation is deliberate for webhooks configured by admins and owners. The calendar check is reachable by anonymous visitors, so it needs the stricter policy without changing webhook behaviour.
- **Alternatives considered**:
  - Undici `Agent` with `connect.lookup`. Equivalent, but `undici` isn't a direct dependency, and adding one needs approval. Node core is enough.
  - Fetching via a separate egress proxy. Rejected: too much operational burden for self-hosters.

## R12. ICS parsing without credentials

- **Facts found**: `packages/app-store/ics-feedcalendar/lib/CalendarService.ts` `getAvailability` (lines 139–293) handles recurrence, time zones and all-day events with `ical.js`, but it's tied to a decrypted credential and to `fetchCalendars()`. `ical.js@1.5.0` is already a dependency of `packages/lib`.
- **Decision**: extract the pure part into `packages/lib/ics/parseIcsBusyTimes.ts`, with signature `parseIcsBusyTimes(icsText, { from, to, fallbackTimeZone }) → { start, end }[]`. The ICS feed `CalendarService.getAvailability` is refactored to call it (behaviour-preserving, covered by its existing tests plus new parser unit tests).
  - The poll calendar check calls it with `fallbackTimeZone` set to the participant's browser zone.
  - Text that doesn't contain `BEGIN:VCALENDAR`, or that `ICAL.parse` rejects, counts as "can't read as a calendar".
  - Events with `TRANSP:TRANSPARENT` or `STATUS:CANCELLED` don't count as busy.
- **Overlap rule**: a proposed time is No when `busy.start < time.end && busy.end > time.start`. Busy intervals are sorted once and each time does a binary search, which gives O((n+m) log n) (`performance-avoid-quadratic.md`).
- **Connected calendars (FR-048)**: for a signed-in participant, `getBusyCalendarTimes(credentials, from, to, selectedCalendars)` (`packages/features/calendars/lib/CalendarManager.ts`) runs over their own credentials with the same overlap rule. Only Yes/No per time is returned.
- **Alternatives considered**: `node-ical`. Rejected because it's a new dependency and duplicates `ical.js`.

## R13. Owner conflicts for organizers (FR-025, User Story 7 scenario 4)

- **Decision**: `PollConflictService.getConflicts(owner, times)` follows `viewer/availability/calendarOverlay.handler.ts`:
  - It enriches the owner's credentials (`enrichUserWithDelegationCredentialsIncludeServiceAccountKey`).
  - It calls `getBusyCalendarTimes(..., "overlay")`, which returns titles where providers support them.
  - It adds the owner's own accepted Cal.diy bookings in the window via `BookingRepository`, excluding bookings created by this poll.
  - The result is `{ timeId, titles: string[] }[]`, and it is called **only** when building the organizer DTO.
  - Results are memoised per poll for 60 seconds in-process to keep the organizer's 10-second polling cheap.
- **Owner availability in the editor (FR-003)**: `polls.ownerAvailability` wraps the existing availability service (`getUserAvailability`) for the week being viewed. Times outside it are accepted and flagged `outsideAvailability` for the dashed outline. This is an organizer-only endpoint.

## R14. Booking audit and poll references (FR-054) **[decision]**

**Facts found**:
- `packages/features/booking-audit` is present, with actors (`makeUserActor`, `makeGuestActor`, `makeSystemActor`, `makeAttendeeActor`), `BookingAuditTaskerProducerService.queueCreatedAudit/queueCancelledAudit` and a `BookingAuditContextSchema` that has only `impersonatedBy`.
- **Nothing currently calls the producer.** It's gated by `isBookingAuditEnabled`, and the flag `booking-audit` exists in `AppFlags`.
- A booking history UI exists (`apps/web/modules/booking-audit/components/BookingHistory.tsx`, `viewer.bookings.getBookingHistory`).

**Decision**:
- **Schema**: extend `BookingAuditContextSchema` with an optional `pollUid: z.string().optional()`. The history UI renders "via poll <title>" when it's present, which is a small change in `BookingHistory.tsx`.
- **Producer**: `PollBookingService` calls `queueCreatedAudit` and `queueCancelledAudit` itself, with `isBookingAuditEnabled` set to the global `booking-audit` flag. The source is `WEBAPP` for owner, co-organizer and participant actions and `SYSTEM` for auto-finalize.
- **Actor mapping**:

  | Action | Actor |
  |---|---|
  | Owner finalizes | `makeUserActor(owner.uuid)` |
  | Co-organizer finalizes | `makeGuestActor({ name, email })` |
  | Auto-finalize | `makeSystemActor()` |
  | Claim / unclaim | `makeGuestActor` for the participant, or `makeUserActor` if their row is linked to a user |
  | Organizer cancels a claim | the organizer's actor |

- **Webhooks**: they carry `metadata.pollUid` through the booking metadata (R7). Cancellation webhook payloads currently don't include booking metadata, so `handleCancelBooking` is extended to include `metadata` in the cancel event payload. This is an additive field, which is non-breaking (`api-no-breaking-changes.md`).
- **Rationale**: Calls are scoped to poll-originated actions, so the change doesn't start auditing every booking platform-wide, which would be a separate decision.
- **Alternatives considered**:
  - Wire audit into `RegularBookingService` globally. Rejected: out of scope, and it would change behaviour for all bookings.
  - Add a new `POLL` `ActionSource`. Rejected: "source" means the channel (web, API, system), and the poll is context.

## R15. Deadline jobs: auto-finalize, close and reminder (FR-036, FR-037)

- **Decision**: add two tasker task types in `packages/features/tasker/tasks/index.ts`:
  - `pollDeadline` (`scheduledAt = deadline`). For group polls with auto-finalize, it picks the time with the most Yes answers (ties go to the earliest start) and finalizes with Yes and If-need-be attendees as the system actor. With no Yes answers anywhere, it closes the poll and emails the owner. Without auto-finalize, or for sign-up sheets, it only closes.
  - `pollDeadlineReminder` (`scheduledAt = max(now, deadline − 24h)`).
- **Reference and rescheduling**: both use `referenceUid = poll.uid`. A deadline change or removal, closing or reopening the poll, or deleting it calls `tasker.cancelWithReference` and re-creates the tasks.
- **Idempotency**: both handlers are idempotent and no-op unless the poll is Open and the deadline matches the payload's `deadline` (stale task detection).
- **Enforcement doesn't depend on tasks**: saves, claims and comments compare `now()` with `deadline` directly (FR-023). If the tasker cron isn't running on a self-hosted instance, answering still closes on time, and only the auto-finalize and the reminder are delayed.
- **Alternatives considered**: a new cron sweep route in `apps/web/app/api/cron/` (the `bookingReminder` style). Rejected as the primary mechanism because the tasker already supports `scheduledAt` and references. It remains a possible follow-up if operators report missed tasks.

## R16. Feature flag and instance settings (FR-051, FR-052)

- **Feature flag**:
  - Add `"meeting-polls": boolean` to `AppFlags` (`packages/features/flags/config.ts`).
  - The seed migration is `INSERT INTO "Feature" (slug, enabled, type, description, "createdAt", "updatedAt") VALUES ('meeting-polls', true, 'OPERATIONAL', …) ON CONFLICT (slug) DO NOTHING`, following `20260226000000_seed_sink_shortener_feature` and the enabled-by-default `20230329000000_add_insights_feature_flag`.
  - Checked with `FeaturesRepository.checkIfFeatureIsEnabledGlobally("meeting-polls")` in `pollActorMiddleware`, the poll pages (returning `notFound()`), the Bookings → Polls page, the public-page link loader and the task handlers.
  - The flag appears automatically in Settings → Admin → Features.
- **Instance settings**: there's no generic key/value table, and the single-row `Deployment` model holds license data. **Decision**:
  - Add a single-row `MeetingPollSettings` model (`id Int @id @default(1)`) with `maxOpenPollsPerUser` (50), `maxParticipantsPerPoll` (500), `calendarCheckEnabled` (true) and `calendarCheckAllowedHosts String[]` (`[]`).
  - Read via `MeetingPollSettingsRepository.get()`, which returns the defaults when the row is missing, so no seed is needed.
  - Edited at Settings → Admin → Meeting polls (`apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/meeting-polls/page.tsx`) through `viewer.polls.admin.getSettings/updateSettings` (`authedAdminProcedure`).
  - Allow-list entries are validated as hostnames (no scheme, no path, no wildcard).
- **Alternatives considered**:
  - A JSON column on `Deployment`. Rejected: it mixes concerns with licensing, and typed columns are clearer.
  - Environment variables. Rejected: FR-052 requires admins to change these in the UI.

## R17. Pages, embed, SEO and the public-page link

- **Poll pages**:
  - `apps/web/app/(booking-page-wrapper)/poll/[uid]/page.tsx` and `.../poll/[uid]/embed/page.tsx`, following the `booking/[uid]` and `[user]/embed` pairs. The `/embed` suffix gets embed headers from `apps/web/proxy.ts` and `next.config.ts` automatically.
  - `export const metadata = { robots: { index: false, follow: false } }`, plus an `X-Robots-Tag: noindex, nofollow` header set in the route's proxy matcher branch (FR-007).
  - New top-level routes are excluded from org rewrites by the glob in `apps/web/pagesAndRewritePaths.ts`. This is verified in quickstart.
- **Owner list**: a static route `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx` takes precedence over `[status]`. A `polls` entry is added to `useBookingStatusTab` `baseTabConfigs`, **not** to `validStatuses`. Permission and flag checks live in `page.tsx`, never in the layout (CLAUDE.md).
- **Poll editor**: `/bookings/polls/new` and `/bookings/polls/[uid]/edit`. The "Create poll from this event type" action goes in the event-type list's dropdown and links to `/bookings/polls/new?eventTypeId=…`.
- **Public-page link (FR-050)**:
  - `apps/web/server/lib/[user]/getServerSideProps.ts` adds `PollRepository.findLatestOpenShownOnBookingPageByEventTypeIds(ownerId, eventTypeIds)`. That query only matches Open polls with `showOnBookingPage = true`, `visibility != HIDDEN`, `access = OPEN` and a deadline that is null or in the future.
  - `users-public-view.tsx` renders the "Vote on a time →" link under the matching event type.
  - **[decision]** When the user has exactly one event type, the existing auto-redirect to that event type is skipped if that event type has a poll link, so the link is reachable.
- **QR code (FR-005)**: `qrcode@1.5.1` is already a dependency of `apps/web`. It's rendered client-side as a data-URL image, with a print stylesheet.
- **Time zones**: times are stored as UTC instants. The participant view uses the browser zone with the existing `TimezoneSelect` switcher.

## R18. Emails (FR-008, FR-013, FR-016, FR-029, FR-034, FR-036, FR-037)

- **Decision**: add seven templates to `packages/emails`, following `attendee-verify-email.ts` (class extending `BaseEmail`) and `src/templates/*.tsx` (React, using `BaseEmailHtml`), with senders in a new `packages/emails/poll-email-service.ts`:

  | Template | When it's sent |
  |---|---|
  | `poll-invitation` | invite, with the organizer message and personal link |
  | `poll-personal-link` | new participant saved |
  | `poll-identity-confirmation` | returning email from an unknown browser |
  | `poll-co-organizer-added` | participant made co-organizer |
  | `poll-finalized` | to participants not selected as attendees |
  | `poll-closed-no-winner` | auto-finalize had no Yes answers; sent to the owner |
  | `poll-deadline-reminder` | to the owner |

- **Language**: emails use the recipient's locale when they're a user, and the poll owner's locale otherwise (participants have no locale field).
- **Content safety**: all text is escaped by React rendering. Organizer messages are rendered as plain text with line breaks.
- **Not new**: booking confirmations and cancellations are the existing booking emails, sent by the booking pipeline.

## R19. Data access and DTOs

- **Decision**:
  - Repositories in `packages/features/polls/repositories/` are instance classes with an injected `PrismaClient`, always using `select` and never `include`. The method names are generic (`findByUid`, `findByUidIncludeTimes`, `countOpenByOwnerId` …).
  - Services take repositories by DI (`packages/features/polls/di/*.module.ts`, tokens merged into `packages/features/di/tokens.ts`).
  - Business rules (limits, state transitions, visibility) live only in services. Pure rules (projection, winner selection, overlap, CSV building, email normalisation) live in `packages/features/polls/lib/` and are unit-tested.
  - DTO Zod schemas live in `packages/lib/dto/poll/` and use string-literal unions instead of Prisma enums.
  - Errors are `ErrorWithCode` with new `ErrorCode` members (`PollNotFound`, `PollClosed`, `PollAlreadyFinalized`, `PollTimeFull`, `PollClaimLimitReached`, `PollInviteOnly`, `PollParticipantLimit`, `PollOpenLimit`, `PollEmailTaken`, `PollForbidden`, `PollCalendarCheckDisabled`), converted by the existing `errorConversionMiddleware`.
- **Email normalisation**: `trim().toLowerCase()` is stored in `PollParticipant.email`, with `@@unique([pollId, email])`. This enforces FR-012 in the database, not only in code.

## R20. PR slicing (CLAUDE.md: <500 lines, <10 files per PR)

- **Decision**: the implementation ships as a dependency-ordered stack of PRs. The list is in plan.md under "Delivery slices". Each slice is independently type-checkable and tested, and the feature flag keeps unfinished slices invisible. The Prisma schema change needs maintainer sign-off ("Ask first" in CLAUDE.md). It's isolated in slice 1 so that review happens before anything depends on it.

---

## Resolved unknowns summary

| Technical Context item | Resolution |
|---|---|
| How to force ACCEPTED, skip payment and skip availability | R7 (`internalOverrides` + existing `skipAvailabilityCheck`) |
| Booking without an event type | R7 (owner's dynamic default event) |
| Cookie and token mechanics in tRPC | R3, R6 |
| Concurrency strategy for finalize and claims | R8, R9 |
| SSRF policy and fetcher | R11 |
| ICS parsing reuse | R12 |
| Rate limiting on self-hosted (Unkey absent) | R10 |
| Audit actor and poll reference | R14 |
| Deadline scheduling | R15 |
| Instance settings storage | R16 |
| SC-005 measurement scope | R9 |
