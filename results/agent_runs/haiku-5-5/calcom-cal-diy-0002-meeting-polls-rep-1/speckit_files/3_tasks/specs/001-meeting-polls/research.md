# Research: Meeting Polls

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each decision below resolves a point the Technical Context left open or a gap the spec left to planning. Findings were checked against the repository at the time of writing; items marked **verify in implementation** must be confirmed by reading code before the related task is closed.

## 1. Where the feature lives

**Decision**: Domain code in `packages/features/meeting-polls/` (repositories, services, DTO and visibility mappers, calendar check, DI modules). tRPC procedures in `packages/trpc/server/routers/viewer/meetingPolls/` (owner and co-organizer, logged in) and `packages/trpc/server/routers/publicViewer/meetingPolls/` (anonymous and participant). React UI in `apps/web/modules/meeting-polls/`. Routes in `apps/web/app/`.

**Rationale**: The repo's vertical-slice rule puts domain logic in `packages/features`, keeps tRPC out of `packages/features` (architecture-features-modules), and puts tRPC hooks and web-only views in `apps/web/modules`. The existing `calendar-subscription`, `bookings` and `booking-audit` slices show this shape.

**Alternatives considered**: Putting everything under `apps/web` (rejected: logic becomes untestable outside Next.js and cannot be reused by the API later). A new top-level package (rejected: more wiring for no gain in v1).

## 2. Persistence model

**Decision**: Four new Prisma models plus one audit table: `MeetingPoll`, `MeetingPollTime`, `MeetingPollParticipant`, `MeetingPollAnswer`, `MeetingPollClaim`, `MeetingPollActivity`. Details are in [data-model.md](./data-model.md).

**Rationale**: Sign-up claims need their own capacity accounting and lifecycle (reserved, then confirmed, then cancelled), which does not fit a yes/if-need-be/no answer. Keeping claims separate makes the capacity query a simple count on one indexed table.

**Deviation from the spec's wording**: The spec's Key Entities section describes claims as part of "Answer". This plan keeps them in a separate table with the same meaning. Behavior is unchanged.

**Alternatives considered**: One `Answer` table with nullable `bookingId` and a state column (rejected: mixes two state machines and makes group-poll queries carry sign-up fields). Storing claims in `Booking.metadata` only (rejected: capacity checks would need a JSON scan under concurrency).

**Note**: Adding models requires a migration in `packages/prisma/migrations/`. CLAUDE.md lists schema changes under "Ask first". This plan proposes them; the implementation step must get explicit approval before editing `schema.prisma`.

## 3. Case-insensitive participant identity

**Decision**: Store `email` lowercased (and trimmed) on `MeetingPollParticipant`, with a unique index on `(pollId, email)`. Saves use an upsert keyed on that pair.

**Rationale**: FR-015 and the edge cases require one row per email regardless of case. A lowercased stored value with a unique index gives this at the database level, which also covers two simultaneous saves (the second upsert hits the unique key and updates the same row). Assumes no existing code path needs a case-sensitive poll email, which holds because polls are new.

**Alternatives considered**: `citext` column type (rejected: needs a Postgres extension and is inconsistent with how the rest of the schema stores emails). A functional unique index on `lower(email)` (possible, but Prisma cannot express it in the schema, so it would need raw SQL in the migration; kept as a fallback).

## 4. Personal links and remembered browsers

**Decision**: Each participant row has one random 32-byte access token. Only its SHA-256 hash is stored (`accessTokenHash`). The personal link carries the token once as a query parameter; the server validates it, sets an httpOnly, SameSite=Lax cookie scoped to `/poll/<pollUid>`, and redirects to the URL without the token. The cookie holds the same token and is validated by hash. Owners can regenerate a row's token, which revokes old links and cookies.

**Rationale**: The spec calls personal links bearer credentials that must be unguessable and revocable (Risks section). Hashing means a database read does not reveal working links. Stripping the token from the URL after the first request limits leakage through history and referrers.

**Alternatives considered**: Storing the raw token (rejected: a database leak would expose working credentials). Signed JWTs without a row lookup (rejected: cannot be revoked per row without a deny list).

## 5. Concurrency for sign-up capacity and per-person limits

**Decision**: Reserve-then-confirm. Inside one short transaction, lock the `MeetingPollTime` row and the participant row (`SELECT ... FOR UPDATE` through `$queryRaw`), count active claims (`PENDING` or `CONFIRMED`) on the time and on the participant, and insert a `PENDING` claim if both are under their limits. Commit. Then create the booking through the normal booking path. On success, set the claim to `CONFIRMED` and store the booking id. On failure, delete the pending claim and return a clear error.

**Rationale**: The booking path does lots of work (calendar, video, emails) that must not run while a row lock is held, because that would break the 300 ms p95 target (FR-055, SC-006) and risk deadlocks. The pending claim counts against capacity during the booking call, so over-allocation is impossible (FR-051). If the process crashes between steps, a sweep removes `PENDING` claims older than a few minutes.

**Alternatives considered**: Holding the lock across the whole booking call (rejected: long transactions, lock contention at 400 families in two minutes). Optimistic check with a unique constraint per claim slot (rejected: a unique key per slot does not express capacity above 1 without slot-number rows).

**Verify in implementation**: Prisma interactive transactions with raw `FOR UPDATE` against the Prisma version in use (6.16.1). Load test with 1,000 concurrent claims (SC-005).

## 6. Booking creation for finalize and claim

**Decision**: Finalize and claim go through the existing booking creation path (`packages/features/bookings/lib/service/RegularBookingService.ts`, `createBooking`) so calendar sync, video, webhooks, booking audit and confirmation email behave as usual (FR-044). Because that path expects an event type, each poll owns one hidden `EventType` created with the poll (duration, location, booking questions copied from the source event type when present). Bypasses required by the spec (FR-045 accepted without confirmation, FR-048 and FR-053 availability and minimum notice ignored, FR-069 free) are passed as explicit options to that path, not by editing the path's behavior for other callers.

**Rationale**: Writing `Booking` rows directly would skip calendar and webhook behavior that FR-044 requires. A hidden event type is the smallest change that satisfies the path's contract without special-casing the booking service.

**Alternatives considered**: Reusing the source event type (rejected: it carries its own availability, confirmation rules and price, which the spec overrides). One shared hidden event type per user (rejected: poll settings such as duration and location would need per-booking overrides, which is more code than one hidden type per poll). Direct Prisma writes (rejected, see above).

**Verify in implementation**: That the booking path accepts an event type with no schedule and that the bypass options can be added without changing other callers. If not, the fallback is a narrow internal entry point that calls the same downstream steps. Either choice needs its own review because it touches the core booking path.

## 7. Calendar check (outbound fetch)

**Decision**: A dedicated fetcher in `packages/features/meeting-polls/lib/calendarCheck/`. It normalizes `webcal://` to `https://`, accepts only `http` and `https` schemes, follows redirects (limit 5), sends no cookies or Cal.diy credentials, sets a 10-second timeout, reads at most 5 MB, parses with `ical.js` (already a dependency of `packages/lib` and `apps/web`), expands recurring events, and computes busy overlaps with a sorted sweep. The link is held only in memory for the request. On failure it returns the "couldn't read" result with at most 300 characters of the response body. The instance switch is a feature flag (see section 9); when off, the API refuses the call and the UI does not show the option.

**Rationale and key tension**: `packages/lib/ssrfProtection.ts` blocks private, loopback and link-local addresses by design, which is the opposite of FR-029. The generic guard is therefore not reused. The narrower fetcher keeps the other protections the spec asks for (no credentials, bounded time and size, admin off switch, limited response). The spec's Risks section already requires a security review of this path before beta; this plan makes that review a gating task (see tasks step).

**Alternatives considered**: Reusing `ssrfProtection` and blocking internal addresses (rejected: violates FR-029 and SC-008 for self-hosted instances). Allowing internal addresses only when `IS_SELF_HOSTED` (considered: it matches the spec's wording more closely, but the spec says the feature must work on the instance's own network without distinguishing deployment type, so it is left to the security review). Reusing the ICS feed app reader (partially: **verify in implementation** whether its parsing is a pure function that can be imported; the app-store boundary rule means it must not depend on `packages/features`).

**Verify in implementation**: ical.js recurrence expansion on the sample feeds from Google, iCloud, Outlook, Nextcloud, Fastmail and Proton (SC-008 fixtures).

## 8. Visibility enforcement

**Decision**: The server builds a response per viewer role (owner, co-organizer, participant, anonymous) from one internal aggregate. Hidden and Anonymous filtering happens in those mappers, which are the only code that produces participant-facing DTOs. Each DTO is validated with a Zod output schema. Conflict data for the owner's calendar is only added in the owner and co-organizer DTO (FR-041). The "View as participant" toggle (FR-040) switches the rendered view on the client from the already-fetched owner payload, using the participant DTO mapper output that the server returns alongside it, so no page reload or extra request is needed.

**Rationale**: FR-038, FR-039 and SC-007 require that a response never contains hidden data, even if the UI would not show it. Filtering in the client does not meet this. Keeping the mappers pure makes them easy to test exhaustively.

**Alternatives considered**: One payload with UI filtering (rejected by the spec, see Assumptions). Separate endpoints per role (rejected: more surface, same mapper logic).

## 9. Feature flags and instance limits

**Decision**: Two flags in `packages/features/flags/config.ts` (`AppFlags`): `meeting-polls` (feature on or off, FR-063) and `meeting-polls-calendar-check` (FR-031). Each gets a seed migration following the repo's feature seeding pattern (`data-prisma-feature-flags` rule), inserting with `enabled = true` so new and upgraded installs have the feature on (FR-065). Instance limits (open polls per user default 50, participants per poll default 500; FR-064) are environment variables read once in `packages/lib`, with the defaults above.

**Rationale**: Flags are how the repo already expresses on and off for instance features, and the admin can change them without a deploy. Limits change rarely and are tied to capacity, so environment variables are enough.

**Alternatives considered**: Storing limits in the `Feature` table (rejected: the table is boolean-only, per the flags config comment). A per-team switch (not in the spec).

**Verify in implementation**: Whether the admin feature UI lists new flags automatically from `AppFlags`.

## 10. Deadlines, auto-finalize and reminders

**Decision**: One scheduled Trigger.dev task (`schedules.task`, every 5 minutes) that runs a sweep: close polls and sign-up sheets past their deadline, auto-finalize group polls with the rules in FR-057 and FR-058, send owner reminders due within 24 hours (tracked by `reminderSentAt`), and clear stale `PENDING` claims. Each step is idempotent. The work sits behind a Tasker with a synchronous fallback (`ENABLE_ASYNC_TASKER=false`) following the pattern in `patterns-trigger-dev`, with the sweep logic in a plain service so the fallback can call it from an API route.

**Rationale**: A single sweep is simpler than one delayed task per poll and survives restarts, deadline edits and cancellations, because it reads state from the database. Idempotence (checks on `status` and `reminderSentAt`) covers overlapping or repeated runs.

**Alternatives considered**: A delayed task per deadline (rejected: deadline edits must cancel and reschedule, which is fragile). Checking deadlines on read only (rejected: auto-finalize and the owner's reminder need a clock).

**Verify in implementation**: Concurrency settings and machine config in the `trigger/config.ts` pattern, and the production sweep cost at the planned poll volume.

## 11. Public route and username collision

**Decision**: Public poll page at `apps/web/app/poll/[pollUid]/page.tsx`. Add `poll` to the reserved usernames list in `packages/lib/constants.ts` so an existing or future user named `poll` cannot be shadowed by the static route.

**Rationale**: App Router gives static segments precedence over the dynamic `[user]` route, so `/poll` would hide a user with that username. Reserving the name stops this at signup.

**Verify in implementation**: That no existing account has the username `poll` (a one-time query before the migration is merged).

## 12. Embed

**Decision**: The poll embed reuses the existing embed approach (`packages/embeds/embed-core`, `embed-react`, `embed-snippet`) and the same public poll page with an embed flag, so it shows the same content and visibility rules (FR-061).

**Rationale**: The spec requires reuse of the embed snippet and no change in its behavior. A separate embed renderer would duplicate the visibility logic.

**Verify in implementation**: The exact embed route and the snippet options in `packages/embeds/embed-snippet`.

## 13. Email

**Decision**: Templates and sends live with the existing email services in `packages/emails` (for example `auth-email-service.ts` and `billing-email-service.ts` as patterns). New templates cover invitation, personal link after a first answer without an invite, co-organizer appointment, finalized (with an `.ics` attachment built with the existing `ics` package), and owner deadline reminder (FR-062).

**Rationale**: The spec requires the normal booking confirmation for claims and finalize, so only poll-specific emails are new.

**Alternatives considered**: Sending through the workflows engine (rejected: workflows are tied to event types, and poll emails are not).

## 14. Paid event types

**Decision**: A poll created from a paid event type copies only duration, location and booking questions into the hidden event type, not price or payment settings (FR-069). The editor shows a notice that bookings are free.

**Rationale**: Copying no payment fields means the booking path has nothing to charge, so no payment bypass is needed.

**Verify in implementation**: That the booking path does not infer payment from anything other than event type fields.

## 15. Testing approach

**Decision**: Unit tests (Vitest, `TZ=UTC`) for the visibility mappers, the time and capacity rules, the tie-break, the calendar parser and overlap sweep, token hashing, and the CSV export. Integration tests (`*.integration-test.ts`, existing pattern) for the repositories against Postgres: upsert dedupe, the claim reservation transaction under concurrency, and the sweep. A Playwright E2E suite for the owner-create, participant-answer and finalize paths, gated by the `ready-for-e2e` label. Coverage target 80%+ for new code (`testing-coverage-requirements`).

**Rationale**: The spec's success criteria SC-003, SC-005 and SC-007 are concurrency and data-leak properties that unit tests can only partly cover. Integration tests against real Postgres are needed for them.

## 16. Delivery in several PRs

**Decision**: Deliver as a stack of PRs, each under 500 changed lines and 10 code files, in this order: (1) schema and migrations plus flags and seeds; (2) repositories and domain DTOs with tests; (3) owner poll create, edit and share (group polls, FR-001 to FR-005); (4) participant answers and personal links (US2); (5) finalize (US3); (6) invitations, co-organizers and activity log (US4, US7); (7) sign-up sheets (US5); (8) calendar check (US6); (9) visibility modes (US8); (10) deadlines and sweep (US9); (11) discoverability, embed, export, duplicate (US10, FR-061, FR-070, FR-071). Each PR is a draft.

**Rationale**: CLAUDE.md requires small PRs and splitting by layer and dependency. The spec is large (72 functional requirements); a single PR would violate the size limit by a wide margin.

**Note**: Each PR listed above will likely exceed 10 code files on its own once migrations, routers, services and UI are counted. The task breakdown in tasks.md must split further where needed.
