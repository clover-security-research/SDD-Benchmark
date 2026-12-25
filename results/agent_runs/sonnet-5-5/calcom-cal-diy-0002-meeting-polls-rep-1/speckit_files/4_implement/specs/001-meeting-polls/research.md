# Research: Meeting Polls

All Technical Context unknowns are resolved here. Each entry gives the decision, the rationale and the alternatives considered. Repo findings were checked against the code at the commit this plan was written on.

## R1. Data model and migrations

- **Decision**: Add dedicated Prisma models: `Poll`, `PollTime`, `PollParticipant`, `PollAnswer`, `PollActivity`, `PollSettings`. Add hand-written SQL in the migration for what Prisma cannot express: a unique index on `(pollId, lower(email))`, a partial unique index on `PollAnswer(participantId, timeId)`, and CHECK constraints for ranges. Seed a `meeting-polls` row in `Feature` (see `agents/rules/data-prisma-feature-flags.md`).
- **Rationale**: Polls are a new domain and must not touch `Booking` or `EventType` columns. A case-insensitive unique index makes FR-009 a database guarantee rather than a code convention.
- **Alternatives**: Storing polls in `EventType` metadata was rejected because it is unstructured, unconstrained and would leak into event-type queries. Extending `Deployment` for admin settings was rejected to keep the migration isolated, so a `PollSettings` single-row table is used instead.
- **Approval**: Schema changes need reviewer approval per `CLAUDE.md`. This is flagged in the plan.

## R2. Participant identity ("remembered browser", personal link)

- **Decision**: On participant creation, generate a 32-byte random token (`crypto.randomBytes`, base64url). Store only a SHA-256 hash of it (`PollParticipant.tokenHash`). The raw token appears only in the emailed personal link (`/poll/{slug}/p/{token}`). Opening the link sets a cookie `poll_p_{pollId}` that is `HttpOnly; Secure; SameSite=Lax` (`SameSite=None; Partitioned` for embeds) with a 180-day max-age, and then redirects to the clean poll URL. The cookie holds the same token. On each request the server hashes the cookie and looks up the participant row. Nothing about the role is stored in the cookie.
- **Rationale**: FR-012 requires the recognition to be unreadable by scripts (HttpOnly), to end immediately when the row or role is removed (the database is checked every time, so deletion revokes), and to last 180 days. Because the role is read from the database, removing co-organizer access applies immediately even in browsers that are already remembered. Hashing tokens means a database leak does not leak working links.
- **Alternatives**: A signed JWT in the cookie was rejected because it cannot be revoked instantly without a denylist. A cookie containing the participant ID alone was rejected as guessable. Storing raw tokens was rejected as a leak risk.

## R3. Email-match recovery without account takeover

- **Decision**: When a visitor saves with an email that already has a row and the request is not recognised, return 202 with the "we sent a link" message. Do not change the row. Send a one-time recovery email containing the participant's personal link (a fresh token is not required, because the personal link is the credential). Rate-limit per recipient email, per poll and per requester IP (FR-040). The response must be identical whether or not the email exists in the poll for visitors in anyone-with-the-link polls, so only the invited-only refusal (FR-013, accepted risk in the spec) reveals membership.
- **Rationale**: This implements FR-010 and the spec's security decision (a). Only the mailbox owner receives the link.
- **Signed-in users**: If the session user's email is verified and matches a row, link the account to that row and recognise them (US2.3). Unverified account emails are never trusted.
- **Alternatives**: A one-time code typed into the page was rejected because the link flow is what FR-010 describes and it works for embeds that block cookies.

## R4. Per-viewer projection (privacy by construction)

- **Decision**: One `PollViewService.getView(poll, viewer)` is the only code that turns poll data into something sent to a browser. `viewer` is a discriminated union: `owner | coOrganizer | participant | anonymousVisitor`. The service selects the output DTO (`OrganizerPollDto`, `ParticipantPollDto`) and builds participant rows from the source rows according to visibility. Everything is built by whitelisting fields, never by deleting fields from a rich object. DTOs are Zod schemas, parsed on the way out. Anonymous labels are assigned by sorting participants by a stable per-poll random value (`displayOrderSeed`) that is unrelated to creation time or invite order, so the numbering cannot be mapped back to the invite list. Pages and endpoints that call this service set `Cache-Control: private, no-store` and `Vary: Cookie`.
- **Rationale**: FR-016–FR-019 and SC-006. A single choke point can be tested exhaustively by serialising the output and asserting that forbidden strings are absent.
- **Calendar conflicts**: These are computed only inside organizer-scoped procedures. They are never computed in the participant path, so there is nothing to filter out. Co-organizers get a boolean `conflicts` per time. The owner gets conflict details from busy-time lookups.
- **Alternatives**: One payload with client-side display modes was rejected because it is the PRD design the spec explicitly drops.

## R5. Sign-up sheet concurrency and the 300 ms target

- **Decision**: Claiming runs in two steps.
  1. A short transaction does `SELECT ... FOR UPDATE` on the `PollTime` row, counts active claims for that time and for that participant, checks the limits, and inserts the claim as `PollAnswer(claimed=true, bookingId=null)`.
  2. Straight after it commits, the booking record is created synchronously through the booking service (R6), and the claim is updated with `bookingId`. Only calendar sync, video link creation and emails are deferred to the background (the booking service's existing deferral options and `BookingEmailAndSmsTasker`). The reply to the participant is sent once the booking record exists (FR-033).
  3. If booking creation fails, the claim row is deleted in a compensating step and the participant sees a retryable error (FR-037). If the process dies between steps, the cron sweep (R9) deletes claims that have no booking after 2 minutes.
  - The 300 ms target (SC-005) covers steps 1 and 2 as the spec's Assumptions define ("recording the claim and confirming the booking"). The implementation must measure this early in slice 7. If the booking record creation cannot meet p95 under 300 ms, the fallback is to record the claim and return a provisional confirmation, then create the booking within seconds. The spec would then need a clarification, so this is flagged as the main performance risk.
- **Rationale**: Locking the time row serialises claims per time, so each time can never exceed capacity, and a participant's total is checked inside the same lock order (time lock first, then participant count under the participant row lock) to avoid deadlocks. Different times do not block each other.
- **Idempotency**: The client sends an `Idempotency-Key` header. A unique index on `(pollId, participantId, idempotencyKey)` makes double-click and retry safe (edge case in the spec).
- **Alternatives**: Redis counters were rejected because they add a second source of truth. Serializable isolation with retries was rejected because it degrades badly under the launch burst.

## R6. Booking creation and finalize

- **Decision**: Create bookings via `RegularBookingService` (`packages/features/bookings/lib/service/RegularBookingService.ts`), which already accepts `skipAvailabilityCheck`. It is called through the DI container with the owner as the organizer and the poll's copied duration and location. Where the service forces confirmation or payment (event types that require confirmation or have a price), the poll-owned booking path passes a poll-specific event-type snapshot with `requiresConfirmation=false` and no payment app, so FR-005 holds without mutating the real event type. For polls with no source event type, the owner's default "poll" booking uses a hidden event-type-less path. **Open task for implementation (tracked in research, not a blocker for design)**: confirm in the first implementation slice whether `RegularBookingService` can run without a persisted `EventType`. If it cannot, the fallback is a lazily created hidden event type per owner, excluded from all listings (flag `hidden=true`, `metadata.pollOwned=true`) and from the "Vote" link query.
- **Finalize idempotency**: `Poll.finalizedBookingId` is nullable and the finalize transaction first runs `UPDATE "Poll" SET status='FINALIZING' WHERE id=$1 AND status='OPEN'` and checks that one row was affected. A second concurrent caller affects zero rows and gets "already being finalized". The booking is created, then the poll moves to `FINALIZED` with `finalizedBookingId`. On booking failure the status is reverted to `OPEN` and nothing is half-finalized (edge case). A stuck `FINALIZING` poll older than 5 minutes is reset by the cron sweep.
- **Audit**: Extend booking-audit sources and actors (`packages/features/booking-audit/lib`) with the poll identifier in the audit data (FR-042).
- **Webhooks**: Booking webhooks fire from the normal flow. The poll identifier is added to the booking metadata (`metadata.pollId`) and so appears in the payload (FR-029).

## R7. Calendar check and SSRF

- **Finding**: `packages/lib/ssrfProtection.ts` validates a URL and resolves DNS separately from the fetch, and it skips the private-IP checks when `IS_SELF_HOSTED`. The ICS Feed app (`packages/app-store/ics-feedcalendar/lib/CalendarService.ts`) calls plain `fetch(url)` with no checks. Neither is safe for FR-025.
- **Decision**: New `packages/lib/safeCalendarFetch.ts`:
  1. Parse the URL, rewrite `webcal(s)://` to `https://`, allow only `http`/`https` on ports 80/443 unless the host is allowlisted.
  2. Resolve the host with `dns.lookup(all: true)`. Reject if any address is loopback, link-local, private, unique-local, CGNAT, unspecified, multicast or reserved (including IPv4-mapped IPv6), unless the hostname is on the admin allowlist.
  3. Connect to the validated IP with the original `Host` and SNI set (using an `undici` Agent with a custom `lookup`) so a second DNS answer cannot redirect the connection (rebinding).
  4. Follow redirects manually, at most 5 hops, re-running steps 1–3 for every hop.
  5. Abort at 10 s total and stop reading at 5 MB.
  6. The preview of non-calendar content is returned only from a response that went through the steps above, truncated to 300 characters, and only after confirming the content is text.
  7. Log only host, status, latency and size. Never log the URL, which may contain a secret token.
- **Parsing**: Move the busy-interval logic from the ICS Feed service into a pure `packages/lib/busyFromIcs.ts` that both use (FR-027). That respects the dependency direction.
- **Signed-in users (FR-023)**: Use the existing busy-time retrieval for the user's own connected calendars. Results go to the participant only, as pre-filled answers.
- **Limits**: Rate-limited per requester and per poll (FR-026, FR-040). The admin switch is read from `PollSettings`.
- **Alternatives**: Reusing `validateUrlForSSRF` was rejected (see Finding). A proxy service was rejected as extra infrastructure.

## R8. Rate limiting

- **Decision**: Use `checkRateLimitAndThrowError` (`packages/lib/checkRateLimitAndThrowError.ts`, backed by Unkey via `rateLimit.ts`) with identifiers `poll:answer:{ip}`, `poll:answer:{pollId}`, `poll:recovery-email:{sha256(email)}`, `poll:claim:{ip}`, `poll:calcheck:{ip}`, `poll:calcheck:{pollId}`. Hash emails so raw addresses are not used as keys.
- **Note**: Unkey is not configured on all self-hosted installs (the helper disables itself without `UNKEY_ROOT_KEY`). For FR-040 the email-send limiter therefore also has a database-backed floor: `PollParticipant.lastRecoveryEmailAt` blocks more than one recovery email per row per 60 seconds, which works without Unkey.

## R9. Scheduled work (auto-finalize, deadline reminder, close at deadline)

- **Decision**: Add a cron route `apps/web/app/api/cron/polls/route.ts` and a GitHub workflow in the style of existing ones (`.github/workflows/cron-*.yml`), running every 5 minutes. It handles three things:
  - Sends the 24-hour reminder once, guarded by `Poll.reminderSentAt`.
  - Closes sign-up sheets at the deadline.
  - Auto-finalizes group polls at the deadline, using the same `PollFinalizeService` and the same status-guard as manual finalize, so the concurrent-finalize case is covered.
  Also runs the reconciliation sweeps from R5 and R6.
- **Alternatives**: A Trigger.dev tasker (`agents/rules/patterns-trigger-dev.md`) was considered. It fits per-poll delayed jobs, but it is unavailable when `ENABLE_ASYNC_TASKER=false`, and self-hosted installs commonly use plain cron. The cron route works everywhere and the services are tasker-ready if that is wanted later.
- **Authentication**: Follow the existing cron routes' secret-header convention.

## R10. Feature flag and admin settings

- **Decision**: The on/off switch uses the existing `Feature` table through the flags repository, seeded `enabled=true` (spec US8.4). Limits, the calendar-check switch and the allowlist go in `PollSettings` (single row, id=1), read through `PrismaPollSettingsRepository` with a short in-memory cache (30 s). Admin UI is added under the existing admin settings area.
- **Rationale**: The flag table is the repo's pattern for on/off. Numeric limits and a host list do not fit it.

## R11. QR code, CSV export, plain-text rendering

- **QR**: First search the monorepo for an existing QR dependency (`yarn why qrcode`, and check `packages/features/ee/**`). Reuse it if present. If none is found, adding one needs approval, so this is the only new-dependency decision.
  - **Outcome (implementation)**: `qrcode` (1.5.1) is already a dependency of `apps/web`, so the share dialog reuses it and no new dependency was added.
- **CSV**: `packages/lib/csvSafe.ts` prefixes cells that begin with `=`, `+`, `-`, `@`, tab or carriage return with a single quote, and applies standard CSV quoting (FR/US7.6).
- **Plain text**: React escapes by default, so participant text is never rendered with `dangerouslySetInnerHTML` or markdown. The poll description is rendered as plain text with line breaks. Email templates use text nodes only. Subjects strip CR/LF to prevent header injection. This is a deliberate difference from event-type descriptions, which go through `markdownToSafeHTML`.

## R12. Embeds

- **Decision**: Reuse the embed infrastructure under `packages/features/embed` and the `WithEmbedSSR` wrapper pattern. The embedded view calls the same `PollViewService` for the same viewer. In embeds, third-party cookies may be blocked, so the page shows the emailed-link continuation path (spec edge case). Partitioned cookies are set where supported.

## R13. Public page opt-in link ("Vote on a time →")

- **Decision**: `Poll.showOnBookingPage` (default false). The public user page query selects the most recent poll with `showOnBookingPage && status=OPEN && access=LINK && sourceEventTypeId = this event type`. No other public surface queries polls. The poll slug is a 128-bit random value, and there is no list, search or sitemap route for polls. The poll page is `noindex`.

## R14. Metrics (FR-044)

- **Decision**: Emit structured log events through the existing logger with a fixed schema (`poll.created`, `poll.created_from_event_type`, `poll.finalized` with creation-to-finalize duration, `poll.calendar_check_used`, `poll.duplicate_attempt`, `poll.claim`). Weekly and median values are derived from the database for the dashboard (`Poll.createdAt`/`finalizedAt`, and an events counter table is not added). Duplicate-participant rate is measured as the number of refused second-row attempts over total saves.
- **Note**: The repo has no analytics sink beyond logs and PostHog-style hooks in specific places, so the plan keeps this inside the log and database. Revisit only if the product team names a sink.

## R15. Time zones

- **Decision**: Store all times as UTC instants (`startTime`, `endTime`). The participant UI formats in the browser zone with a switcher, using `Intl.DateTimeFormat`. No organizer-pinned zone.
