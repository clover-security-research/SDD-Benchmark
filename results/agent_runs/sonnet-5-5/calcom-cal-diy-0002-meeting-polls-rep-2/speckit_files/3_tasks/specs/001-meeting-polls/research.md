# Research: Meeting Polls

All Technical Context unknowns are resolved here. No clarification was available, so each decision is the one a maintainer would most plausibly accept. Items marked **Assumed** were judgment calls.

## D1. Persistence: new tables, not JSON on existing models
- **Decision**: Add `Poll`, `PollTime`, `PollParticipant`, `PollAnswer`, `PollComment`, `PollActivity` (see data-model.md). Link bookings to polls through `Booking.metadata.pollId` (additive, so no `Booking` column) plus `Poll.bookingId` / `PollAnswer.bookingId`.
- **Rationale**: Uniqueness (`pollId + lower(email)`), capacity counting and cascades on delete need real relational constraints. Poll bookings must survive poll deletion (spec edge case), so FKs to `Booking` are `onDelete: SetNull`.
- **Alternatives**: store polls in `EventType.metadata` (no constraints, no concurrency control); reuse `Booking` seats (seats model one slot, not 3–10 candidate times).
- **Assumed**: Schema changes need maintainer approval per CLAUDE.md. The feature cannot exist without them, so they go in their own first PR.

## D2. Identity and tokens
- **Decision**: Participant token = 32 random bytes, base64url. Only its SHA-256 hash is stored (`PollParticipant.tokenHash`, unique). The raw token lives in the personal link and in a `httpOnly; Secure; SameSite=Lax` cookie `poll_<pollUid>` for 180 days. Lookup is by hash, so there is no timing leak. Deleting the row revokes it. Opening a personal link sets the cookie and redirects to the clean URL so the token does not linger in history or `Referer`.
- **Rationale**: Satisfies FR-006/FR-042 and "removed participant's old link no longer works". A DB leak does not yield usable links.
- **Alternatives**: signed JWT (cannot be revoked by row deletion without a denylist); storing plaintext token (a DB read would give organizer-level access to co-organizer rows).
- **Email match (FR-007, A3)**: matching by email alone re-attaches to the row with participant-level rights only. It sets a cookie for that row's `participant` role. If the matched row is a co-organizer, the cookie is issued with the effective role **downgraded**. The role is checked from a per-cookie `grantLevel` stored on the token record, not from the row role. Co-organizer power therefore requires the personal link or the owner's session (`PollParticipant.tokenHash` for the personal link, and a separate `participantSessionHash` for email-matched browsers). Both hashes map to the same row, but only the personal-link hash carries organizer powers.

## D3. Role resolution and authorization
- **Decision**: One `PollAccessService.resolveActor({ pollUid, session, cookies, queryToken })` returns `{ kind: "owner" | "coorganizer" | "participant" | "visitor", participantId?, userId? }`. Every service method receives the actor and calls `assertCan(actor, action)` against a single permission table (owner-only: delete; owner and co-organizer: finalize, close, invite, role changes, edit times, view emails and conflict badges; participant: own row only; visitor: answer/claim creating a new row).
- **Rationale**: One choke point makes SC-005/SC-006 testable. Hidden/Anonymous leaks and other-row edits can only be introduced in one place.
- **Alternatives**: per-endpoint checks (scatters the rules).

## D4. Visibility enforcement and caching
- **Decision**: `PollViewService` builds role-specific DTOs (see contracts/poll-view-dtos.md). Repositories fetch with `select` limited to what the target DTO needs (for participants of Hidden polls: own row plus `groupBy` totals). No shared server cache of poll views; per-viewer responses set `Cache-Control: private, no-store`.
- **Rationale**: FR-012/FR-015 hold by construction. A8 allows about 10 s caching but does not require it. Claim-path load is dominated by writes, and the view query is a few indexed reads.
- **Alternatives**: cache anonymised aggregates (totals) for about 10 s keyed by poll id only. This is a safe optimisation if load tests need it, because totals contain no identity data. It is deferred until measured.

## D5. Creating bookings (finalize and claim)
- **Decision**: `PollBookingService` calls the existing `RegularBookingService.createBooking` (DI container) with the owner as host, using a booking payload built from the poll (title, description, location, duration, attendees). Existing `skipAvailabilityCheck` (in `PlatformParams`) is used. A **new optional** meta flag `skipConfirmationRequirement` forces `ACCEPTED` even when the source event type requires confirmation. Bookings get `creationSource = WEBAPP`, `metadata.pollId`, and no payment (priced event types are copied without price, FR-003). Polls without a source event type use a hidden per-owner event-type-less path: see D6.
- **Rationale**: Gives destination calendar, video app, emails and webhooks for free (FR-018, FR-034). The flag is additive and does not alter existing callers.
- **Alternatives**: writing `Booking` rows directly (loses calendar/email/webhook behaviour and creates drift); reusing the platform `skipAvailabilityCheck` alone (leaves "requires confirmation" and payment in the way).

## D6. Polls without a source event type
- **Decision**: `RegularBookingService` requires an event type. For polls with no source event type (or whose event type was deleted, which keeps copied details), the owner gets a lazily created, hidden, per-user event type `Poll bookings` (`hidden: true`, no slots, length 15, `requiresConfirmation: false`). Poll-specific title, duration, location and description override its values per booking. For polls created from an event type that still exists, the booking uses that event type, so booking questions apply.
- **Assumed**: A hidden helper event type is the least invasive way to reuse the booking path. The flip side is one extra hidden row per owner, which is acceptable. It is excluded from listings via `hidden` and a metadata marker `{ pollsHelper: true }`.
- **Risk**: confirm in the booking-integration PR that hidden event types are not publicly bookable. They are not, because `Poll bookings` has no schedule and the poll path skips availability.

## D7. Sheet claim concurrency (FR-023, SC-004)
- **Decision**: Claim runs in one Prisma interactive transaction at `ReadCommitted` with explicit locks:
  1. `SELECT … FROM "PollTime" WHERE id = $1 AND "pollId" = $2 FOR UPDATE` (serialises claims per time).
  2. `SELECT … FROM "PollParticipant" WHERE id = $1 FOR UPDATE` (serialises claims per person, so concurrent claims on different times cannot exceed times-per-participant).
  3. Re-check poll status/deadline, count active `PollAnswer` claims for the time and for the participant, then insert the claim row (`status = RESERVED`) and commit.
  4. Create the booking after commit, then set `bookingId` and status `CONFIRMED`. If booking creation fails, mark the claim `RELEASED` so capacity is returned, and return an error.
  Active claims (`RESERVED`, `CONFIRMED`) count against capacity. A partial unique index `(pollTimeId, participantId) WHERE status IN (RESERVED, CONFIRMED)` backs it up at the DB level. Lock order is fixed (time, then participant) to avoid deadlocks.
- **Rationale**: Capacity is enforced under lock, independently of application state, and the lock hold time is a few ms. The booking (slow external work) happens outside the lock.
- **Alternatives**: serializable isolation with retries (retry storms under a rush); a Redis counter (a second source of truth); counting inside the booking creation path (booking path is too slow to hold a lock across).

## D8. Meeting the 300 ms p95 claim target (FR-025)
- **Decision**: The synchronous portion is lock-transaction (about 10 ms) plus `RegularBookingService` DB work. Calendar event creation, video links, emails and webhooks must run after the response through the existing mechanisms (`ENABLE_ASYNC_TASKER` taskers and `waitUntil`-style deferral) with `skipCalendarSyncTaskCreation` unset. We measure with the k6 profile in quickstart.md.
- **Risk / Assumed**: if the synchronous part of `RegularBookingService` exceeds budget, fallback is to respond after the reservation with `status: CONFIRMING` and let the UI poll the claim until `bookingUid` appears. The API contract already allows this (`claim.status`), so the UI will not change.

## D9. Idempotent finalize (FR-019)
- **Decision**: `PollFinalizeService` runs `UPDATE "Poll" SET status='FINALIZING' WHERE id=$1 AND status='OPEN' RETURNING …` as the guard. Only the caller that wins creates the booking, then sets `FINALIZED`, `bookingId`, `finalizedTimeId`. On booking failure it reverts to `OPEN`. A second concurrent call gets a "already finalized" error and no booking.
- **Alternatives**: unique constraint on `Poll.bookingId` only (does not prevent creating the second booking before the second write fails).

## D10. Calendar check: safe fetching (FR-030–032)
- **Decision**: `safeCalendarFetch`:
  - `webcal://` → `https://`. Only `http`/`https` are allowed.
  - Resolve DNS, validate **every** resolved address, and connect to the validated IP via a custom `undici` dispatcher/`lookup` (DNS pinning, so rebinding cannot swap in a private address). Redirects are followed manually (max 5), re-validating each hop.
  - Cloud-metadata and link-local (`169.254.0.0/16`, `fe80::/10`, metadata hostnames) are always blocked. Loopback/private/CGNAT/reserved are blocked unless the host or CIDR is in `POLLS_CALENDAR_CHECK_ALLOWED_HOSTS` (comma separated hostnames, IPs and CIDRs).
  - 10 s overall timeout (AbortController), 5 MB cap enforced while streaming, response content type not trusted.
  - Preview of 300 characters is returned only when the final destination was public or allow-listed, and is HTML-escaped by the client. For everything else the message is generic, so blind-SSRF content probing is not possible.
  - Rate limits: `checkRateLimitAndThrowError` with identifiers `polls-cal-check:poll:<id>` and `polls-cal-check:ip:<ip>`.
  - Logging: sub-logger `polls`, fields `host`, `status`, `latencyMs`, `bytes`; never the URL path or query (Google secret addresses are in the path).
- **Reuse**: extend `ssrfProtection.ts` additively with `validateUrlForSSRFWithAllowList` (existing functions stay unchanged). The existing `isPrivateIP`, `isBlockedHostname` and metadata list are reused.
- **Parsing**: extract the ICS parsing and recurrence-expansion from `packages/app-store/ics-feedcalendar/lib/CalendarService.ts` into an exported helper in that package, consumed by both the integration and the poll check (FR-030 "identically"). The refactor is behaviour-preserving and covered by the existing tests plus a new unit test.
- **Alternatives**: use `validateUrlForSSRF` as-is (no allow-list, no pinning, no redirect re-checks); a client-side fetch (CORS makes subscription links unfetchable).
- **Connected calendars option**: use the existing busy-times path (`getBusyCalendarTimes`/`CalendarManager`) for the signed-in user.

## D11. Admin settings and rollout (FR-040, FR-032)
- **Decision**:
  - On/off: feature flag `meeting-polls` (`AppFlags`), seeded `enabled = true` in a migration (follows `data-prisma-feature-flags` rule), toggled in the existing admin flags UI.
  - Limits and calendar-check: environment variables `POLLS_MAX_OPEN_PER_USER` (50), `POLLS_MAX_PARTICIPANTS` (500), `POLLS_CALENDAR_CHECK_ENABLED` (true), `POLLS_CALENDAR_CHECK_ALLOWED_HOSTS` (empty). They are documented in `.env.example`.
- **Rationale**: The allow-list is a security control that should live with infrastructure config rather than in a DB-editable UI. This keeps the schema small. The `Deployment` single row is reserved for licensing and theme.
- **Assumed**: Spec calls these "admin settings". Env vars satisfy "administrators can set" for self-hosted instances. A DB-backed settings page can be added later without contract changes, because the settings are read through one `getPollSettings()` helper.

## D12. Share dialog QR code
- **Decision**: Reuse an existing QR dependency if one is already in the monorepo (to be verified in the UI task); otherwise add a small one-component renderer. Rendering is client-side only, so the poll link never goes to a third party.
- **Assumed**: Adding a dependency needs approval; the task list will flag it.

## D13. Transport split
- **Decision**: tRPC `viewer.polls.*` for signed-in owner management; `/api/polls/[uid]/*` route handlers for the poll page actions, with auth `session OR token cookie OR ?p= token`. Route handlers use `defaultResponderForAppDir` conventions, Zod-parse input and return DTOs.
- **Rationale**: Participants have no session, need cookies set on responses, and the sheet needs minimal per-request overhead. tRPC public procedures cannot set cookies cleanly.

## D14. Deadlines and reminders (FR-020, FR-026)
- **Decision**: A cron route `/api/cron/polls-deadline` (registered in `vercel.json`, every 5 minutes, protected like the existing cron routes by `CRON_API_KEY`/`CRON_SECRET`) runs `PollDeadlineService`: (a) close open polls past their deadline, (b) auto-finalize group polls (most Yes, ties earliest, none → close and notify owner), (c) send deadline reminders (24 h before, once, tracked by `Poll.reminderSentAt`). Each poll is processed under the finalize guard from D9, so repeated or overlapping runs are safe. Answering/claiming also checks `deadline < now` directly, so correctness does not depend on cron timing.

## D15. Emails, webhooks, audit
- **Emails** (FR-033): five react-email templates in `packages/emails` following `organizer-*-email.ts`; sent through `email-manager` with `withReporting`. Finalized email attaches an ICS using the existing ICS generation helper.
- **Webhooks** (FR-034): nothing new. The booking path already fires `BOOKING_CREATED`/`BOOKING_CANCELLED`. `metadata.pollId` is included in the payload through existing booking metadata.
- **Audit** (FR-035): use `booking-audit` `makeActor` helpers: the owner as `user` actor with source `WEBAPP` for finalize and claim; unclaim uses a guest actor built from the participant's email.
- **Poll activity log** (FR-036): `PollActivity` rows written in the same transaction as the change.

## D16. Embeds (FR-041)
- **Decision**: Reuse the public poll page with `WithEmbedSSR`, plus a small `cal-poll`-style inline embed in `embed-core` that takes `pollId` (the poll uid) and renders the embed route. Same server-side visibility rules apply because the page is the same.

## D17. CSV export safety (FR-042)
- **Decision**: `csv.ts` quotes every field and prefixes cells that start with `=`, `+`, `-`, `@`, tab or CR with `'`. Columns are name, email, answers per time, comment, role.
- Participant text is rendered through React (escaped). No `dangerouslySetInnerHTML` anywhere in poll views or emails (emails escape through react-email).

## D18. Event-type integration (FR-003, FR-029)
- **Decision**: "Create poll from this event type" appears in the event-type actions menu and opens `/polls/new?eventTypeId=`. The server copies duration, location and booking questions, and records `sourceEventTypeId` with `onDelete: SetNull`. The public-page link comes from a lookup in the existing user public-page loader (`getPublicEventTypes` area): one grouped query for open, open-access, `showOnBookingPage` polls, newest per event type. It is a single indexed query and no N+1.
- **Booking list link** (FR-028): the bookings list item reads `metadata.pollId` and links to `/polls/<id>`. No extra query is needed.

## D19. Testing strategy
- Unit: every service with mocked repositories (permission matrix, visibility matrix, email-upsert, invited-only message, auto-finalize tie-break, CSV, token hashing, invite-list parsing).
- Integration (real Postgres, `*.integration-test.ts`): concurrent claim race (N parallel claims on capacity 1 → exactly 1), per-participant limit under parallel claims, double finalize, deadline cron idempotency.
- Security tests: Hidden/Anonymous DTO snapshots contain no other-person fields; SSRF suite (loopback, private, metadata, DNS rebinding stub, redirect to private, `file://`, allow-list pass, preview suppression).
- Load: k6 script (in quickstart) at the Westbrook profile.
- E2E (Playwright, label `ready-for-e2e`): US1 and US3 happy paths.
