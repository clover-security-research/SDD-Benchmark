# Research: Meeting Polls — find a time with a group

**Feature**: `001-meeting-polls` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question raised while filling the Technical Context of the plan. Each entry is recorded as Decision / Rationale / Alternatives considered. No stakeholder was available, so every choice below is a decision made by the planner from the spec and the current codebase. File references are to the repository at the time of planning.

---

## R1. Effective constitution

- **Decision**: `.specify/memory/constitution.md` is still the unfilled template. The plan uses the repository's binding engineering rules as the constitution: `CLAUDE.md` plus `agents/rules/*` (vertical slices, repository + DI, DTOs at boundaries, `select` over `include`, no Prisma outside repositories, `ErrorWithCode` outside tRPC, no `@calcom/trpc` imports in `packages/features`, dependency direction lib → app-store → features → trpc → web, translations for all strings, 80%+ coverage for new code, PRs < 500 lines / < 10 files, no O(n²) on large lists).
- **Rationale**: These are the rules reviewers and CI already enforce. Gating against placeholders would be meaningless.
- **Alternatives considered**: Running `/speckit-constitution` first — out of scope for this step (the user asked for the plan step only).

## R2. Where the feature lives

- **Decision**: New vertical slice `packages/features/polls/` (repositories, services, DTOs, DI, tasker handlers, lib helpers). tRPC router in `packages/trpc/server/routers/viewer/polls/`. Web UI in `apps/web/modules/polls/`. Routes in `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/` (organizer list/editor) and `apps/web/app/(booking-page-wrapper)/poll/[uid]/` (+ `/embed`). Emails in `packages/emails`. Generic SSRF-safe fetcher in `packages/lib`.
- **Rationale**: Mirrors `ooo`, `feature-opt-in`, `hashedLink`. Keeps tRPC hooks out of `packages/features` (`architecture-features-modules.md`).
- **Alternatives considered**: An app-store app — rejected: polls are a core scheduling primitive, need their own tables and public pages, and app-store must not import features.

## R3. Creating the booking on finalize / claim

Findings: `getRegularBookingService()` (`packages/features/bookings/di/RegularBookingService.container.ts`) → `createBooking({ bookingData, bookingMeta })`. `bookingData.eventTypeId` is required (0 + `eventTypeSlug` → dynamic default event via `getEventType`). Accepted vs pending and payment are derived only from the event type (`getRequiresConfirmationFlags`, `getPaymentAppData`). `bookingMeta` already supports `skipAvailabilityCheck` and `skipEventLimitsCheck`; `CalendarSyncService.ts:208-220` is an existing internal caller.

- **Decision**: Reuse `RegularBookingService.createBooking` (one booking path for calendar events, video, emails, webhooks, workflows). Add one server-only field to `CreateBookingMeta`:
  ```ts
  pollOverrides?: {
    pollUid: string;
    title: string;          // used as eventName/title
    description: string | null;
    lengthInMinutes: number;
    locations: EventTypeLocation[];
    bookingFields: BookingField[] | null; // copied from source event type, or default name/email
  };
  ```
  When present, the handler applies the overrides to the loaded event type *before* any decision is made and forces `requiresConfirmation = false`, `requiresConfirmationForFreeEmail = false`, strips payment app data (price 0), disables seats, and the poll service always passes `skipAvailabilityCheck: true`, `skipEventLimitsCheck: true`. `bookingData.metadata.pollUid = <pollUid>` (metadata is `Record<string,string>`), `creationSource: WEBAPP`.
  - Poll with source event type → `eventTypeId = poll.sourceEventTypeId`.
  - Poll without source event type (or source deleted) → `eventTypeId: 0`, `eventTypeSlug: "<duration>"`, `user: owner.username` (single-user dynamic default event), with `pollOverrides` supplying title/length/location/default booking fields.
- **Rationale**: FR-033/FR-038 demand "otherwise behave like any booking". A meta field (not a body field) cannot be set by HTTP callers: `apps/web/pages/api/book/event.ts` and API v2 build `bookingMeta` from server values only. One narrowly-scoped hook is smaller and safer than forking the booking handler.
- **Alternatives considered**:
  - Creating a hidden per-user "poll" event type for each poll — pollutes event types, leaks into public listings and APIs, and still needs payment/confirmation toggling.
  - Writing `Booking` rows directly + calling `EventManager` — duplicates ~2,000 lines of side-effect logic (emails, webhooks, workflows, references); would drift.
  - Mutating the source event type temporarily — racy and visible to others.
- **Risk / test**: Single-user dynamic default event path must be covered by an integration test (owner with no event types, Cal Video location).

## R4. Attendees on a finalized group booking

- **Decision**: First selected attendee goes into `bookingData.responses` (`name`, `email`, plus `guests` for the remaining selected attendees' emails). Names of guests are set after creation by updating `Attendee.name` through `PollBookingRepository.updateAttendeeNames` (guests are created with email-as-name by default). Extra attendees added in the dialog are treated identically. The dialog and the API require at least one attendee (a booking with only the owner is refused).
- **Rationale**: `guests` is the existing multi-attendee mechanism; confirmation emails go to every attendee.
- **Alternatives considered**: Seats — wrong semantics (one booking per seat holder).

## R5. Cancelling claim bookings (unclaim)

- **Decision**: `getBookingCancelService().cancelBooking({ bookingData: { uid, cancellationReason: t("poll_unclaimed"), skipCancellationReasonValidation: true, cancelledBy: actorEmail }, userId: ownerIdIfOwnerActs })`. If the booking is already `CANCELLED` (cancelled elsewhere), catch the 400, treat as success and release the claim (spec edge case).
- **Rationale**: Normal path sends cancellation emails and webhooks (FR-039).
- **Alternatives considered**: Updating status directly — skips emails/webhooks/calendar deletion.

## R6. Finalize-once and failure rollback (FR-035)

Booking creation calls external calendar/video providers, so it cannot run inside a DB transaction.

- **Decision**: Two-phase status transition with a conditional update:
  1. `UPDATE "Poll" SET status='FINALIZING', "finalizingAt"=now() WHERE id=$1 AND status='OPEN'` (Prisma `updateMany`, check `count === 1`). The loser gets `ErrorWithCode(PollAlreadyFinalized)` → "This poll was already finalized".
  2. Create booking (R3).
  3. Success → `status='FINALIZED', bookingId=…`. Failure → `status='OPEN', finalizingAt=null`, error surfaced; no half state.
  4. Crash recovery: a `FINALIZING` row older than 10 minutes is repaired by the `pollDeadline`/cleanup task: if a booking with `metadata.pollUid` exists, mark FINALIZED with it; else revert to OPEN.
  Public reads present `FINALIZING` as "Open – finalizing…" with writes refused.
- **Rationale**: Atomic compare-and-set in PostgreSQL is the simplest correct guard; no long-held locks around network I/O.
- **Alternatives considered**: `SELECT … FOR UPDATE` held across booking creation (holds a row lock during slow provider calls; connection-pool pressure); advisory locks (no precedent in repo).

## R7. Sign-up claim concurrency (FR-038, SC-005)

The repo's only precedent is `createNewSeat.ts:37-71` (`$transaction` + `SELECT … FOR UPDATE`).

- **Decision**: Reserve-then-book:
  1. Short interactive transaction: `SELECT id FROM "PollTime" WHERE id=$t FOR UPDATE`, then `SELECT id FROM "PollParticipant" WHERE id=$p FOR UPDATE` (fixed lock order time → participant avoids deadlocks), count active claims (`claimStatus IN ('PENDING','CONFIRMED')`) for the time and for the participant, compare with `peoplePerTime` / `timesPerParticipant`, check `startTime > now()` and poll state, then upsert `PollAnswer` with `claimStatus='PENDING'`. Commit.
  2. Create booking outside the transaction (R3).
  3. Success → `claimStatus='CONFIRMED', bookingId`. Failure → delete the PENDING claim (place freed), error returned.
  4. PENDING claims older than 10 minutes without a booking are swept by the cleanup task.
  PENDING counts against the limits, so a place can never be double-sold while a booking is in flight. Losers get `ErrorWithCode(PollTimeFull)` → "This time just filled up" plus refreshed counts.
- **Rationale**: Locks held for milliseconds; correctness guaranteed by Postgres row locks; same pattern reviewers already know.
- **Alternatives considered**: `SERIALIZABLE` isolation with retries (retry storms at 400 users); DB check constraint/trigger (Prisma migrations can do it but it hides business rules in SQL and can't express per-participant limits cleanly); Redis lock (Redis optional on self-hosted).
- **SC-005 latency**: The 0.3 s p95 target is measured on the claim endpoint with calendar/video providers stubbed (Cal Video / no external calendar), because third-party provider latency is outside our control. The load test is a k6-free Vitest integration test firing 400 concurrent claims through the service against a real DB (see quickstart) plus an optional Playwright smoke.

## R8. Participant identity, personal token, remembered browser (FR-013–FR-016)

- **Decision**:
  - Token: `randomBytes(32).toString("base64url")` (node:crypto). Stored as `tokenHash = sha256(token)` (lookup, unique) and `tokenEncrypted = symmetricEncrypt(token, CALENDSO_ENCRYPTION_KEY)` (to re-send the same link). The plaintext token is never returned by any API except inside emails.
  - Remembered browser: HttpOnly cookie `cal_poll_<pollUid>` = token, `Path=/`, `Max-Age=180 days`, `Secure` when `WEBAPP_URL` is https, `SameSite=None` when Secure (embeds are third-party iframes) else `Lax`. Set via `ctx.res.setHeader("Set-Cookie", serialize(...))` from the polls tRPC router served by `apps/web/pages/api/trpc/polls/[trpc].ts` (the Pages API context has `res`; `cookie` is already a trpc dependency).
  - Personal link `/poll/<uid>?p=<token>`: page loads, client calls `polls.identify({ pollUid, token })` which validates and sets the cookie, then `router.replace` strips `?p=`. If third-party cookies are blocked in an embed, the client keeps the token in memory for the session and sends it as `token` on each call (never persisted to `localStorage`).
  - Signed-in recognition: session user with `emailVerified` set and `lower(email)` matching a row → identified; row gets `userId`. Unverified account emails are not trusted.
  - Removed row → cookie token no longer matches → treated as new visitor; cookie is cleared on next response.
- **Rationale**: HttpOnly satisfies "page scripts cannot read" (FR-013). Hash-at-rest limits blast radius of a DB read; encrypted copy allows resending the same link without invalidating other devices.
- **Alternatives considered**: Plaintext token column (like `Booking.oneTimePassword`) — simpler, but tokens grant co-organizer rights; storing only the hash and rotating on resend — would log out the participant's other devices.

## R9. Returning participant with an existing email (FR-015)

- **Decision**: On save by an unidentified visitor whose normalised email matches a row: no write to the row; store `pendingAnswers` (JSON answers + name + comment) and `pendingExpiresAt = now + 24h` on the row (overwriting any older pending set); send the "your personal link" email (rate-limited, R13); return `{ outcome: "LINK_SENT" }`. When the participant later identifies via that link, the response includes `pendingAnswers` and the UI pre-fills them with a "Save these answers?" banner; nothing is applied until they save. Pending data is cleared on save, dismiss or expiry. The same response shape and timing is returned whether or not an email exists on an invited-only poll (no email enumeration beyond what the spec's message implies).
- **Rationale**: Proof of address before any row change (spec Assumption). Server-side storage works across devices (laptop → phone).
- **Alternatives considered**: `sessionStorage` only — fails when the email is opened on another device.

## R10. Server-side visibility and caching (FR-022–FR-028)

- **Decision**: A pure function `buildPollViewForViewer(pollAggregate, viewer)` in `packages/features/polls/lib/pollView.ts` produces one of four DTOs (`OWNER`, `CO_ORGANIZER`, `PARTICIPANT`, `ANONYMOUS`), validated by Zod output schemas in `packages/features/polls/dto/`. Participant/anonymous DTOs never contain other participants' emails; Hidden → own row + totals; Anonymous → others as `{ label: "Participant n" }` with stable ordering by `createdAt`. Owner conflicts (titles, calendar names) are added only for `OWNER`; `CO_ORGANIZER` gets `hasConflict: boolean`. Organizer "View as participant" is client-side: the organizer DTO contains everything needed; the client renders it through the same projection function (shared, isomorphic, no Prisma).
  - The polls tRPC endpoint is registered with `createNextApiHandler(pollsRouter)` **without** the public flag, and every response sets `Cache-Control: private, no-store`. RSC pages use `export const dynamic = "force-dynamic"` and fetch per request. No CDN/unstable_cache layer.
- **Rationale**: SC-006 is verified by snapshot tests over the DTO, not by the UI.
- **Alternatives considered**: Short-lived shared cache keyed by permission level — no measured need; risk of cross-viewer leaks (FR-028).

## R11. Owner calendar conflicts (FR-025)

- **Decision**: `PollConflictService` uses the busy-times service (`packages/features/di/containers/BusyTimes.ts`) / owner's connected calendars for the poll's time range at view time, returning `{ timeId, title, start, end, calendarName }[]` for the owner. Computed by sorting busy intervals once and sweeping proposed times (O((n+m) log(n+m))). Not cached.
- **Rationale**: "Reflecting the calendar at time of viewing".
- **Alternatives considered**: Storing conflicts — stale.

## R12. Calendar check — SSRF-safe fetch (FR-042–FR-046)

Findings: `packages/lib/ssrfProtection.ts` has `isPrivateIP`, `validateUrlForSSRF` (DNS check, not pinned), and on self-hosted only blocks metadata hosts. No code validates redirect hops. ICS feed app (`packages/app-store/ics-feedcalendar/lib/CalendarService.ts`) uses bare `fetch` and inline `ical.js` parsing; no `webcal://` handling. `undici` is not a direct dependency.

- **Decision**:
  - New `packages/lib/safeFetch/fetchPublicUrl.ts`: uses `node:http`/`node:https` `request` with a custom `lookup` that resolves all addresses, rejects if **any** is private/loopback/link-local/CGNAT/metadata (via `isPrivateIP` + explicit metadata list), and pins the connection to the validated address (closes the DNS-rebinding gap). Manual redirects (max 5), each hop re-validated (scheme http/https only). `AbortSignal.timeout(10_000)` over the whole chain; streamed body aborted at 5 MB. Allowlist parameter: hostnames (exact, case-insensitive) that may resolve to private ranges; cloud-metadata addresses are **always** blocked, even for allowlisted hosts. This policy is strict regardless of `IS_SELF_HOSTED` (spec Assumption).
  - `webcal://` → `https://` normalisation shared helper `packages/lib/webcal.ts`; ICS feed app adopts it so "links work both ways" (FR-042). The ICS feed app keeps its existing fetch policy (changing it is out of scope and could break existing self-hosted feeds).
  - Parsing: extract the ICS parse + recurrence expansion from the ICS feed `CalendarService` into `packages/app-store/ics-feedcalendar/lib/parseIcsBusyTimes.ts` (pure, exported) and use it from both the app and polls (features → app-store direction is allowed). All-day events become busy for the whole local day; events without TZ use UTC; recurring expansion capped (existing 365 iterations) and bounded to the poll's time range.
  - Error mapping: blocked destination → `CALENDAR_UNREACHABLE` (generic message, no content); non-calendar response → `CALENDAR_UNREADABLE` + first 300 chars as text (React text node, never `dangerouslySetInnerHTML`); oversize/timeout → `CALENDAR_UNREADABLE` without preview.
  - Logging: only `{ host, status, durationMs, bytes }`, never the URL path/query (FR-043). The URL is a mutation input; tRPC error logging must not include input — the polls router uses a logger wrapper that redacts `calendarUrl`.
  - "Use my connected calendars": signed-in users → busy times from their own connected calendars via the busy-times service.
- **Rationale**: Anonymous users can trigger the fetch and see a preview, so it must be strictly external-only (SC-007). Node built-ins avoid adding a dependency ("Ask first" for dependencies).
- **Alternatives considered**: `validateUrlForSSRF` then `fetch` (TOCTOU via DNS rebinding; redirects unchecked); adding `undici` for a pinned dispatcher (new dependency); `ssrf-req-filter` package (new dependency).

## R13. Rate limiting (FR-046, FR-049)

- **Decision**: `checkRateLimitAndThrowError` (`packages/lib/checkRateLimitAndThrowError.ts`) with identifiers:
  - Calendar check: `polls:calcheck:ip:${piiHasher.hash(ip)}` (`core`, 10/min) and `polls:calcheck:poll:${pollId}` (`common`, 200/min).
  - Unauthenticated emails (personal-link, "already answered"): `polls:email:addr:${piiHasher.hash(email)}` (`core`) and `polls:email:poll:${pollId}` (`common`); when the per-address limit is hit the API still returns the same `LINK_SENT` outcome but sends nothing (no flooding, no enumeration).
  - Answer saves: `polls:save:ip:${hash}` (`common`).
  Rate limiter is a no-op without `UNKEY_ROOT_KEY` (self-hosted) — documented; additionally a DB-backed guard prevents re-sending the personal link to the same row more than once per 10 minutes (`lastLinkEmailAt` on the row), so self-hosted instances still get flood protection.
- **Alternatives considered**: New in-memory limiter — not shared across instances.

## R14. Feature flag and instance admin settings (FR-047, FR-048)

- **Decision**:
  - Flag `meeting-polls` added to `AppFlags` (`packages/features/flags/config.ts`) and `useFlags.ts` defaults; seed migration `INSERT INTO "Feature" … ('meeting-polls', true, 'OPERATIONAL', …) ON CONFLICT DO NOTHING` (on by default, new installs and upgrades). Checked with `checkIfFeatureIsEnabledGlobally` in a `pollFeatureGuard` middleware on every poll procedure and in poll pages (`notFound()` when off).
  - New single-row model `PollInstanceSettings` (`id = 1`, like `Deployment`) with `maxOpenPollsPerUser` (50), `maxParticipantsPerPoll` (500), `calendarCheckEnabled` (true), `calendarCheckAllowedHosts String[]` (empty). Read via `PollInstanceSettingsRepository.get()` which returns defaults if the row is missing. Admin page `settings/admin/polls` with `authedAdminProcedure` handlers in the polls router.
- **Rationale**: No generic instance-settings store exists; `Deployment` is the precedent for single-row config. Keeps limits editable without redeploy.
- **Alternatives considered**: Env vars — not "admins can set" from the UI; adding columns to `Deployment` — mixes unrelated concerns.

## R15. Deadlines, auto-finalize, reminders, cleanup (FR-036, FR-050)

- **Decision**: Tasker (`packages/features/tasker`): new task types `pollDeadline` and `pollDeadlineReminder`, created with `{ scheduledAt, referenceUid: poll.uid }`; on deadline change, `cancelWithReference` then recreate. Handlers re-read the poll and no-op if the deadline no longer matches (idempotent). `pollDeadline`: group + autoFinalize → pick time with most YES (tie → earliest start), attendees = YES ∪ IF_NEED_BE, run the same `PollFinalizeService` with a system actor; if no YES → status CLOSED and email owner. Sign-up → CLOSED (existing claims and bookings remain). Stale `FINALIZING`/`PENDING` repair (R6/R7) runs lazily whenever a poll is read or written and in a daily sweep hooked into `apps/web/app/api/tasks/cleanup`; no extra task type is needed.
  - Deadline enforcement for writes is evaluated on every request (`deadline <= now()` ⇒ closed for answers) so it never depends on task timing.
- **Rationale**: Tasker is the existing DB-backed scheduler with a 1-minute cron on all deployments.
- **Alternatives considered**: Trigger.dev — optional on self-hosted (`ENABLE_ASYNC_TASKER`); a new cron route — duplicate infrastructure.

## R16. Emails (FR-050)

- **Decision**: New `BaseEmail` subclasses + React templates in `packages/emails`: `PollInvitationEmail`, `PollPersonalLinkEmail`, `PollCoOrganizerEmail`, `PollFinalizedEmail` (with `icalEvent` from `generateIcsString`), `PollDeadlineReminderEmail`, `PollAutoFinalizeFailedEmail`. Sent through a new `packages/emails/poll-email-service.ts` (pattern of `workflow-email-service.ts`). Times rendered in recipient time zone where known (account timezone for linked users), else owner's. All strings via `t()`.
- **Alternatives considered**: Workflow emails — not configurable per poll.

## R17. Booking audit and poll activity (FR-053, FR-054)

- **Decision**: After a successful finalize/claim, `PollBookingService` calls `getBookingAuditProducerService().queueCreatedAudit({ actor, source: "WEBAPP", context: { pollUid } … })`; after unclaim, `queueCancelledAudit`. Actor: owner → `makeUserActor(owner.uuid)`; co-organizer/participant → `makeGuestActor({ email, name })`; auto-finalize → `makeSystemActor()`. Poll-level activity goes into a new `PollActivity` table written by services (FR-054).
- **Rationale**: The audit producer exists but has no booking-creation hook; calling it from the poll service records the real actor without changing core booking flow.
- **Alternatives considered**: Adding `actor` to `CreateBookingMeta` — broader change to the core path; can be done later by the audit owners.

## R18. Booking ↔ poll links (FR-041)

- **Decision**: `Poll.bookingId Int? @unique` (group result, `onDelete: SetNull`) and `PollAnswer.bookingId Int? @unique` (claim, `onDelete: SetNull`); booking side carries `metadata.pollUid`. Bookings list (`apps/web/components/booking/BookingListItem.tsx` → `BookingItemBadges`) shows a "From poll" badge linking to `/bookings/polls/<uid>` when `metadata.pollUid` is set (metadata is already selected by `get.handler.ts`, no query change).
- **Alternatives considered**: New column on `Booking` — touches the hottest table for one badge.

## R19. Public page "Vote on a time →" (FR-040)

- **Decision**: `apps/web/server/lib/[user]/getServerSideProps.ts` calls `PollRepository.findLatestListedOpenByEventTypeIds(ownerId, eventTypeIds)` (single query, `DISTINCT ON ("sourceEventTypeId") … ORDER BY "createdAt" DESC`, `showOnBookingPage = true`, status OPEN, deadline null or future) only when the flag is on. `users-public-view.tsx` renders the link as a sibling of the event-type `<Link>` (nested anchors are invalid). The page loader's single-event-type auto-redirect is unchanged.

## R20. Organizer UI

- **Decision**: `bookings/polls/page.tsx` (static segment wins over `[status]`), tab entry added to `useBookingStatusTab.ts`; editor at `bookings/polls/new` and `bookings/polls/[uid]` (management panel). Week view reuses `apps/web/modules/calendars/weeklyview/components/Calendar.tsx` fed with availability from `getUserAvailabilityService()`; out-of-availability times rendered with a dashed border class. "Create poll from this event type" added to the listing dropdown (`event-types-listing-view.tsx`) and editor header (`EventTypeLayout.tsx`) as a link to `bookings/polls/new?eventTypeId=…` (server verifies ownership, FR-002). QR code: `qrcode` (already in `apps/web`) rendered to a data URL client-side; download as PNG, print via `window.print` on a print stylesheet. CSV export built server-side (organizer-only data) and downloaded via `downloadAsCsv` (`packages/lib/csvUtils.ts`) — values sanitised against CSV formula injection (prefix `'` for cells starting with `= + - @`).
- **Permission checks** in `page.tsx` (session); organizer-by-token pages are the public `/poll/<uid>` page, where the panel is shown based on the server-resolved role.

## R21. Embed (FR-052)

- **Decision**: `apps/web/app/(booking-page-wrapper)/poll/[uid]/embed/page.tsx` using `withEmbedSsrAppDir`, rendering the same view. Cookie `SameSite=None; Secure` on HTTPS; in-memory token fallback (R8). `robots: noindex, nofollow` on both pages.

## R22. Testing strategy

- **Decision**: Vitest unit tests for pure logic (`pollView` projections, `pickAutoFinalizeTime`, email normalisation, CSV sanitisation, ICS overlap, URL/redirect validation with mocked DNS). Integration tests (`*.integration-test.ts`, real Postgres) for repositories, finalize-once race, 400-claim race, identity/FR-015 flow, booking creation via `pollOverrides`. Playwright E2E `apps/web/playwright/polls.e2e.ts` for the P1 stories and visibility. Coverage ≥ 80% for `packages/features/polls`.

## R23. Delivery / PR split

- **Decision**: Ship behind the `meeting-polls` flag in ordered PRs each < 500 lines / < 10 code files (see plan "Delivery sequence"). Schema change (normally "ask first") is necessary; recorded as a planner decision because no stakeholder is available.
