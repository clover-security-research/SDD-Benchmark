# Phase 0 Research: Meeting Polls

All Technical Context unknowns are resolved below. No question could be put to a person, so each choice was made from the spec, the Assumptions it records and what the repository already has. Repository facts were checked against the code on 2026-12-24.

## R1. Where the code lives

- **Decision**: Domain logic goes in a new vertical slice, `packages/features/polls/` (`repositories/`, `services/`, `di/`, `lib/`, `dto/`). Next.js pages, UI and route handlers go in `apps/web`. Owner-only calls go through tRPC under `packages/trpc/server/routers/viewer/polls/`. Email templates go in `packages/emails`.
- **Rationale**: This follows `agents/rules/architecture-vertical-slices.md`, `architecture-features-modules.md` (no tRPC imports inside `packages/features`) and `patterns-dependency-injection.md` (ioctopus `moduleLoader`).
- **Alternatives**: Putting it in `packages/lib` was rejected because it needs repositories and the booking services, and `lib` may not import `features`. Making it an app-store app was rejected because polls are core, not an integration.

## R2. Two API surfaces: tRPC for the owner, route handlers for actor-dependent actions

- **Decision**:
  - tRPC (signed-in owner only): create, update, delete, duplicate, list, create-from-event-type, admin settings.
  - Next.js route handlers under `apps/web/app/api/polls/**`: everything an anonymous participant or a co-organizer can do, plus management actions that co-organizers share with the owner (invite, row edits, finalize, close, role change, export, activity).
  - Both surfaces call the same `PollService`.
  - `PollActorResolver` turns the request into an `Actor`: `owner` (NextAuth session is the poll owner), `coorganizer` (valid participant token whose row has role CO_ORGANIZER), `participant`, or `anonymous`.
  - `PollAuthorizationService` is the only place that decides what an actor may do.
- **Rationale**: Co-organizers have no account (FR-016, FR-043), so organizer actions can't depend on the tRPC session. Setting and reading an httpOnly cookie is simpler in route handlers. One service and one authorization policy keeps a single validation rule set for row changes (FR-014).
- **Alternatives**: All-tRPC was rejected because cookie handling and unauthenticated organizer actions fit it badly. All-REST was rejected because the repo convention for signed-in features is tRPC. A separate public API v2 module was rejected because the spec's Assumptions put it out of scope.

## R3. Participant and co-organizer identity

- **Decision**:
  - The personal token is 32 random bytes, base64url. Only its SHA-256 hash is stored in `PollParticipant.tokenHash`. The raw token is shown once, in emails and the personal link.
  - Link form: `/poll/{pollId}?p={token}`. A server route exchanges it for an `HttpOnly; Secure; SameSite=Lax; Path=/poll/{pollId}; Max-Age=15552000` (180 days) cookie, then redirects to the clean URL. Poll pages send `Referrer-Policy: no-referrer`, and the token never appears in logs (the logger and rate-limit identifiers use the participant id, not the token).
  - `pollId` in links is a random 22-character base64url identifier, not the numeric primary key.
  - Email match on save only merges answers onto the existing row. It issues a cookie for that row, with the row's role capped at PARTICIPANT for that browser (FR-016).
  - Co-organizer rights are decided by token hash and row role on every request, so removing the role takes effect immediately (FR-043).
  - Cookie value = raw token. The row is looked up by hash, so no signing secret is needed.
- **Rationale**: Hashed tokens mean a DB leak doesn't leak credentials. A server-side role check on each request means no stale rights. Stripping the token from the URL limits referrer and history exposure (FR-052).
- **Alternatives**: A signed JWT cookie was rejected because role changes would wait for expiry. Storing raw tokens was rejected because they are credentials.

## R4. Case-insensitive uniqueness and duplicate prevention

- **Decision**: Store `emailNormalized` (trimmed, lower-cased) on `PollParticipant` with `@@unique([pollId, emailNormalized])`. Row creation is `INSERT ... ON CONFLICT DO NOTHING` followed by a fetch, so simultaneous saves yield one row (spec edge case). Validation lives in one `normalizeEmail()` helper.
- **Rationale**: The database constraint is the only race-proof guarantee.
- **Alternatives**: A functional unique index on `lower(email)` was rejected because Prisma can't express it in the schema. Check-then-insert in application code was rejected as racy.

## R5. Never over-allocating sign-up places (FR-037, FR-038, SC-005)

- **Decision**: Claiming is a three-step reservation.
  1. **Reserve** (short DB transaction): `SELECT ... FOR UPDATE` on the `PollTime` row and then on the participant row, in that fixed order to avoid deadlocks. Count active claims for the time and for the participant, where "active" means a claim row with `status = RESERVED|BOOKED` whose booking, if any, is not cancelled or rejected. If under both limits, insert a `PollClaim` with status `RESERVED`. Commit.
  2. **Book**: create the booking through `RegularBookingService` (R7).
  3. **Confirm**: set the claim to `BOOKED` with `bookingId`. If step 2 fails, delete the `RESERVED` claim. If step 3 fails after step 2 succeeded, cancel the booking through the normal cancel path, then delete the claim.
  - A `RESERVED` claim older than 2 minutes is treated as free and swept by the poll cron job, which covers a crash between steps.
  - Cancelling the booking elsewhere frees the place because the active count joins `Booking.status`. No cancellation hook is needed (FR-039).
- **Rationale**: The lock window covers only a count and an insert, so contention is brief even for 400 people in two minutes (about 3.3 claims per second, spread across times). The heavy booking work happens outside the lock.
- **Performance risk (FR-040, 300 ms p95)**: The existing booking path does calendar and email work that may not fit in 300 ms. Mitigation: use the existing async side-effect tasker (`booking-email-sms-tasker`) for emails, and run the calendar write non-blockingly where the booking service allows it. Measure in the Westbrook-profile load test, and if p95 still exceeds the target, respond after step 3 with the booking already persisted and defer the confirmation screen's calendar link. This is recorded as an open risk, not assumed solved.
- **Async tasker (T063, checked 2026-12-24 against `RegularBookingService.ts`)**: not wired. The booking service only calls `bookingEmailAndSmsTasker` when `ENABLE_ASYNC_TASKER` is on and a local constant `isBookingEmailSmsTaskerEnabled` is true, and that constant is hard-coded to `false` (around line 2217), so the existing booking path does not expose the tasker. Per T063 `PollBookingService` therefore uses the synchronous path and adds no tasker of its own, and the 300 ms p95 target (FR-040) is not guaranteed. The calendar write also has no non-blocking option (`skipCalendarSyncTaskCreation` only concerns calendar-to-Cal.diy sync loops). The measurement with `tests/load/claimLaunch.ts` against the real booking path has not been taken yet, so this stays an open risk; if p95 is exceeded, follow the fallback above (respond once the booking row is persisted).
- **Alternatives**: Serializable isolation with retries was rejected as unpredictable under bursts. A Redis counter was rejected because it adds a second source of truth that can disagree with bookings. Booking first and recording after was rejected because it permits over-allocation.

## R6. Concurrent finalize yields one booking (FR-032, US3 scenario 6)

- **Decision**: In a transaction, `UPDATE "Poll" SET status='FINALIZING' WHERE id=$1 AND status='OPEN'` and check the affected row count. The winner creates the booking, then sets `FINALIZED` and `bookingId`. The loser gets `POLL_ALREADY_FINALIZED`. If booking creation fails, the status is reset to `OPEN` in a compensating update.
- **Rationale**: Compare-and-set on status is atomic and simple. The cron sweep resets polls stuck in `FINALIZING` for over 5 minutes.
- **Alternatives**: An advisory lock was rejected because it adds no value over the compare-and-set.

## R7. Booking through the normal path without availability checks

- **Decision**: Call `RegularBookingService.createBooking` with `skipAvailabilityCheck: true` and `skipEventLimitsCheck: true` (both options already exist in `RegularBookingService.ts`). Each poll gets a lazily created hidden `EventType` owned by the poll owner (`hidden: true`, `requiresConfirmation: false`, no price, length, locations and booking fields copied from the poll, `metadata.pollId` set). Bookings carry `metadata.pollId`, which flows into webhook payloads (FR-032). Booking-audit records use source `WEBAPP` with the owner as actor, and unclaims use the guest actor (FR-044).
- **Rationale**: The booking path requires an event type (destination calendar, video app, confirmation emails, webhooks all hang off it). A per-poll hidden event type lets location and fields differ per poll and keeps accepted-immediately semantics even when the source event type requires confirmation.
- **Risks**: The hidden event types must not appear in the owner's event-type list, so the listing repository query gets a `metadata.pollId` filter (checked during implementation). Deleting a poll must not delete an event type that has bookings.
- **Alternatives**: Reusing the source event type was rejected because it may require confirmation, charge money or have limits, and polls can have no source event type. A booking with no event type was rejected because the booking service does not support it.

## R8. Visibility enforced by server-side projection

- **Decision**: `PollViewService.buildView(poll, actor)` returns a DTO per actor role.
  - Everyone mode: all names and answers, no emails.
  - Hidden mode: the viewer's own row and per-time totals only.
  - Anonymous mode: "Participant n" labels, no names, emails or comments.
  - Organizers get everything including emails and conflicts.
  - Conflicts come from a separate organizer-only endpoint and are never part of the participant DTO.
  - "View as participant" is computed client-side from the organizer DTO. The participant-facing DTOs are never widened for it.
  - DTO validation uses Zod `.strict()` schemas per role so an accidental extra field fails loudly in tests.
- **Rationale**: FR-018 requires that forbidden data never reaches the device. Projection before serialization is the only way.
- **Alternatives**: Client-side hiding was rejected as it violates FR-018. Rendering one shared payload and hiding with CSS was rejected for the same reason.

## R9. Freshness without cross-viewer leaks (FR-022)

- **Decision**: Poll data responses carry `Cache-Control: private, no-store` and `Vary: Cookie`. Clients poll every 10 seconds (React Query `refetchInterval: 10_000`, paused when the tab is hidden). The only shared cache is for role-independent per-time aggregates (remaining places and totals), keyed `pollId` with a 5-second TTL, and only used when the viewer's role is allowed to see aggregates.
- **Rationale**: Dynamic per-viewer data must never sit in a shared cache. Client polling achieves the 10 s freshness target without a push channel.
- **Alternatives**: WebSockets or SSE were rejected as heavier than the requirement.

## R10. Calendar check: SSRF-safe fetch and shared ICS parsing

- **Decision**:
  - **Fetching**: New `packages/lib/safeFetch` helper (name: `fetchWithSsrfGuard`) built on `undici` with a custom `connect.lookup`, so the validated IP is the connected IP (closing the DNS-rebinding gap that `validateUrlForSSRF` leaves, since that one resolves separately from connecting). It follows redirects manually up to 5 hops and re-validates each hop (scheme, host, resolved IP). Limits: 10 s total timeout, 5 MB streamed cap that aborts on overflow. `webcal://` is rewritten to `https://`. Blocked ranges reuse `isPrivateIP` and the metadata host list from `packages/lib/ssrfProtection.ts`, with a caller-supplied allowlist (hosts and CIDRs) that exempts internal ranges but never the cloud-metadata addresses.
  - **Refusal behaviour**: Refused addresses produce one fixed error code (`ADDRESS_NOT_PERMITTED`) with no timing or body differences between "blocked" and "unreachable-but-allowed", so nothing leaks about what is listening.
  - **Parsing**: Extract the busy-time computation from `packages/app-store/ics-feedcalendar/lib/CalendarService.ts` into `packages/app-store/ics-feedcalendar/lib/parseIcsBusyTimes.ts`, used by both the ICS Feed service and the poll check, so a link valid in one is valid in the other (FR-025). `features` may import `app-store`, so there is no layering problem.
  - **Non-calendar response**: Only for a permitted fetch, return the first 300 characters as plain text (FR-028).
  - **Storage**: The URL is never persisted or logged. The log line carries host, status, latency and size (FR-046).
- **Rationale**: This is the security decision recorded in the spec's Assumptions. The default-deny plus admin allowlist satisfies both SC-009 and the Graz on-premise case.
- **Alternatives**: Reusing `validateUrlForSSRF` alone was rejected because of the resolve-then-connect gap. Calling the ICS Feed service directly was rejected because it uses plain `fetch` with no limits and requires a stored credential.

## R11. Instance switch and admin settings

- **Decision**:
  - The on/off switch is a `Feature` row `meeting-polls` (type `OPERATIONAL`), seeded **enabled** by migration, using the pattern in `agents/rules/data-prisma-feature-flags.md`. It is added to `AppFlags` and appears in the existing admin flags page. Checked through the existing features repository on every poll page and action; off means 404 for pages and a typed error for actions, with data kept (FR-048, SC-011).
  - Numeric and list settings (max open polls per user, max participants, calendar-check switch, internal host allowlist) go in a new single-row `PollInstanceSettings` table with defaults 50, 500, true and an empty list. They are edited from a new section on the admin area's flags page.
- **Rationale**: The `Feature` table has no typed place for numbers or lists, so a small settings table is cleaner than overloading it. Defaults live in code as well, so a missing row behaves as the spec requires.
- **Alternatives**: Environment variables were rejected because admins need to change them without redeploying. Storing JSON in `Feature` was rejected as untyped.

## R12. Scheduled work (deadline, auto-finalize, reminders)

- **Decision**: One cron route handler `apps/web/app/api/cron/polls/route.ts`, authenticated with `CRON_API_KEY` like `bookingReminder`, run every minute. It (a) closes sign-up sheets and group polls past their deadline, (b) runs auto-finalize (most Yes, ties earliest, Yes-only ranking per Assumptions), (c) sends owner deadline reminders (24 h before, sent once, tracked by `deadlineReminderSentAt`), (d) frees stale `RESERVED` claims and stuck `FINALIZING` polls. Every write path also checks the deadline directly, so correctness never depends on the cron running on time (FR-017).
- **Rationale**: This mirrors an existing, deployed pattern. Trigger.dev tasks need a managed account the self-hosted audience of Cal.diy may not have, and the spec lists "scheduled-task" capability as reused as-is.
- **Alternatives**: A Trigger.dev schedule was rejected for the self-host reason. Per-poll delayed tasks were rejected as harder to reschedule when deadlines are edited.

## R13. Emails

- **Decision**: New templates in `packages/emails` following the existing email-manager pattern: participant personal link, invitation (with optional organizer message), co-organizer request, poll finalized (with ICS attachment), owner deadline reminder, owner auto-finalize result. All user text is HTML-escaped; names and messages never pass through template markup. Finalize additionally sends the normal booking confirmation, because the booking path does; the "poll finalized" email is the poll-specific extra (FR-032a). For sign-up claims the normal confirmation email is the receipt and no extra email is sent.
- **Rationale**: Reuses delivery infrastructure; keeps FR-050 in one place.

## R14. Rate limiting

- **Decision**: Use `checkRateLimitAndThrowError` from `packages/lib`. Identifiers: `poll-answer:{pollId}:{visitorKey}`, `poll-claim:{pollId}:{visitorKey}`, `poll-calcheck:{visitorKey}` and `poll-calcheck:poll:{pollId}`, where `visitorKey` is the participant row id when a cookie is held, else the client IP. Initial limits are generous (claims 30 per minute per visitor, 3000 per minute per poll) so a school network behind one IP isn't blocked during launch. Responses are HTTP 429 with a translatable "try again shortly" message.
- **Alternatives**: A pure per-IP limit was rejected as it punishes shared school networks.

## R15. Embed

- **Decision**: Reuse the existing embed mechanism. The poll page supports the embed query parameter and the existing `WithEmbedSSR` and embed layout handling, so the existing inline and modal snippets work with a poll URL. The same server projection applies, so privacy rules are identical (FR-054).
- **Open item**: Confirm during implementation whether a new embed "type" needs registering in `packages/embeds`; if the snippet only needs a URL, nothing changes there.

## R16. Output safety

- **Decision**: All user text is rendered by React as text (no `dangerouslySetInnerHTML`), escaped in email templates, and CSV export goes through `neutraliseCsvCell()` which prefixes a single quote to cells starting with `=`, `+`, `-`, `@`, tab or carriage return and quotes per RFC 4180. Poll pages set `robots: noindex, nofollow` (FR-021). The public booking page query that adds "Vote on a time →" selects only open, anyone-with-link, in-deadline polls (FR-033).

## R17. Observability and metrics

- **Decision**: A dedicated logger sub-prefix `polls` records create, finalize, claim and calendar-check events with ids and counts, never emails or URLs. Metrics in FR-047 are answerable from the database (poll createdAt, finalizedAt, source event type id, claims table, a nullable `usedCalendarCheck` flag on participants, duplicate-merge counter in `PollActivity`) so no extra analytics service is required.

## R18. Delivery in slices

- **Decision**: CLAUDE.md caps PRs at about 500 lines and 10 code files. The feature is far larger, so `plan.md` defines ordered slices (S1 to S9) that each leave the tree green and flag-protected. `/speckit-tasks` should map tasks onto these slices.

## Implementation notes (recorded during /speckit-implement)

- **Email-only merge and tokens (R3)**: personal tokens are stored only as hashes, so a raw token cannot be re-issued. When a save merges into an existing `PARTICIPANT` row from a browser that does not hold its token, the row's token is rotated and the new cookie is issued to that browser (older personal links stop working). `CO_ORGANIZER` rows are never rotated by an email match, so typing their address grants participant-level merge only and no cookie (FR-016). Promoting a participant also rotates their token so the co-organizer email carries a working link.
- **ICS parsing**: `parseIcsBusyTimes` is a verbatim extraction. The existing sub-daily recurrence guard compares an object with strings and never triggers; this was left as is to stay behaviour-preserving.
- **Connected-calendar check (FR-029)** is not implemented; the URL mode is complete.
- **Verification done without a database**: Prisma client generation, `tsc` for `packages/features` and `packages/trpc` (no poll-related errors), Biome and Vitest unit suites (242 tests) pass. Integration tests, the load script, coverage measurement (T114), the manual quickstart scenarios (T115) and PR slicing (T116) were not run.
