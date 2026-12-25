# Research: Meeting Polls

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each decision below resolves an unknown from the Technical Context or a choice the spec left open. Decisions taken without a human to ask are marked **(assumed)**.

## R-1: Where the code lives

**Decision**: Vertical slice in `packages/features/meeting-polls/`; tRPC routers in `packages/trpc/server/routers/{viewer,publicViewer}/meetingPolls/`; UI in `apps/web/modules/meeting-polls/`; routes in `apps/web/app/poll/[pollId]/`.

**Rationale**: `agents/rules/architecture-vertical-slices.md` and `architecture-features-modules.md` place domain logic in `packages/features` and tRPC-coupled hooks in `apps/web/modules`. Existing features (for example `packages/features/calendars/lib/tasker/`, `packages/features/booking-audit/`) follow the same split.

**Alternatives considered**: A new top-level package (`packages/meeting-polls`). Rejected because it adds a package boundary and build wiring for no gain, and the feature depends on bookings anyway.

## R-2: Persistence model

**Decision**: Four models: `MeetingPoll`, `MeetingPollTime`, `MeetingPollParticipant`, `MeetingPollAnswer`. Invitations are stored as `invitedAt` on the participant row (a row exists before the person answers, which is exactly what an invitation is).

**Rationale**: The spec's "Invitation" entity carries only an address, a link and a date, all of which the participant row already has (spec Key Entities, FR-017). A separate table would duplicate the unique-per-poll email rule. Answers are a separate table so tallies and per-time indexes stay simple and the claim relation to `Booking` is a foreign key.

**Alternatives considered**: One JSON `answers` column on the poll. Rejected: no DB-enforced uniqueness on email, no atomic capacity counters (see R-3).

## R-3: Concurrency for sign-up capacity and per-participant limits

**Decision**: Each `MeetingPollTime` has `claimedCount Int @default(0)` and `capacity Int`. A claim runs in one transaction:
1. `UPDATE "MeetingPollTime" SET "claimedCount" = "claimedCount" + 1 WHERE id = $1 AND "claimedCount" < capacity` (the `capacity` value is the per-time limit copied from the poll). If zero rows are updated, refuse with `Full`.
2. Per-participant limit: `UPDATE "MeetingPollParticipant" SET "claimCount" = "claimCount" + 1 WHERE id = $2 AND "claimCount" < "maxClaims"`. If zero rows, roll back and refuse with "limit reached".
3. Insert the `MeetingPollAnswer` with the claim and create the `Booking` in the same transaction (or immediately after with compensation, see below).

Unclaim decrements both counters in one transaction with a `WHERE "claimedCount" > 0` guard, and cancels the booking through the normal cancellation path (FR-050).

**Rationale**: A conditional update is atomic in Postgres under READ COMMITTED, so 1,000 concurrent attempts on one time cannot exceed the limit (SC-006). It avoids `SELECT ... FOR UPDATE` contention on popular times and needs no Redis lock.

**Booking side-effects**: Creating a booking involves external calls (calendar, video, email). These must not run inside a DB transaction that holds the counter row. Plan: reserve (counter update, committed), then create the booking; on booking failure, run a compensating decrement and mark the answer as failed. Unclaim-after-external-cancel (edge case, spec line 179) is tolerated: unclaim decrements regardless of booking status.

**Alternatives considered**: Serializable isolation with retry. Rejected: retry storms under the 400-family spike in SC-005. Advisory locks: rejected, not used elsewhere in the repo.

## R-4: Booking creation path changes

**Decision**: Finalize and claim call the existing booking creation pipeline (`packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `create-booking.ts`) with two new inputs:
- `skipAvailabilityCheck: true` (FR-045, FR-051), and
- `forceAccepted: true` (FR-042), which overrides `doesBookingRequireConfirmation`.

The booking's `metadata` carries `{ meetingPollId }` (FR-065), and the audit record carries the poll id and the acting user (FR-071).

**Rationale**: FR-041 requires the normal path so that destination calendar, video, webhooks and emails behave as for any booking. The two flags are the minimum surgery on that path. Both are opt-in, so existing bookings are unaffected.

**Risk**: `handleNewBooking` is shared and high-traffic. Changes must be additive, behind the opt-in inputs, with tests asserting the default path is unchanged. This is a multi-package change (features and trpc), which CLAUDE.md lists under "Ask first". Recorded as gate G-2 in the plan.

## R-5: Calendar check: fetching a pasted link safely

**Decision**:
- Accept only `http:` and `https:` after rewriting `webcal:` to `https:` (FR-027).
- Follow redirects manually, up to 5 hops, and **re-validate every hop** against the address policy below (not only the first URL).
- Per-request timeout 10 s total and a 5 MB body cap, streamed and aborted early (FR-031).
- Parse with `ical.js` 1.5.0 (already a dependency). On parse failure or non-VCALENDAR body, return "We couldn't read this as a calendar" plus the first 300 characters of the body (FR-032).
- Never store or return the URL after the check. Logs record only the host name (FR-073).
- Address policy: **always block** link-local (`169.254.0.0/16`, `fe80::/10`) including the cloud metadata address `169.254.169.254` and `fd00:ec2::254`, plus `0.0.0.0/8` and multicast. **Allow** loopback and RFC 1918 private ranges, because FR-033 requires the Graz beta to read internal addresses.
- Resolve DNS once per hop and connect to the validated IP (to prevent DNS rebinding between check and connect). Use `ipaddr.js` (already a dependency) for range checks.

**Rationale**: The spec's security assumptions (spec line 361) require a block on link-local and metadata addresses before this ships. FR-033 forces private ranges to remain readable, so the metadata block is the key safety rule. The 300-character preview means an anonymous visitor can read the start of any response; that exposure is accepted for private ranges by the spec and must be re-reviewed.

**Open gate (G-3)**: A security review must confirm this policy, and whether per-instance allowlists are needed, before the calendar check ships. The check is behind the admin switch (FR-035), default on per FR-068, so the plan ships it last and it can be switched off until review passes.

**Alternatives considered**: Client-side fetch. Rejected: CORS blocks most providers. Blocking all private ranges: rejected by FR-033.

## R-6: Visibility and conflict privacy enforced on the server

**Decision**: One mapper per viewer role (`owner | coOrganizer | participant | visitor`) in `MeetingPollVisibilityService`. It runs before any DTO leaves the service. Participant DTOs are built from an allowlist of fields, not by stripping fields from a full object (so a future field is hidden by default). Calendar conflicts are only added in the owner / co-organizer mapper. Tests assert, for each mode, that no name or email string appears in participant responses (SC-007, SC-008).

**Rationale**: FR-055 and spec Assumptions state that UI-only hiding is not sufficient.

**Alternatives considered**: Shared payload with client-side hiding, which the PRD proposed. Rejected by the spec.

## R-7: Auto-finalize scheduling

**Decision**: A Trigger.dev `schedules.task` running every 5 minutes, in the Tasker layout from `agents/rules/patterns-trigger-dev.md` (`packages/features/meeting-polls/lib/tasker/`). It selects open auto-finalize group polls whose deadline has passed and that have no `autoFinalizedAt`, then runs the finalize logic. Idempotency is guaranteed by setting `autoFinalizedAt` in a conditional update before booking. A synchronous fallback runs the same service when `ENABLE_ASYNC_TASKER=false`.

**Rationale**: Deadlines are enforced at request time (FR-015 refuses writes after the deadline regardless of the job), so the job's latency only affects when the booking appears. Sign-up sheets never auto-finalize (FR-054), so they are excluded from the query.

**Concurrency config** (per the Tasker rules): queue `meeting-polls`, `concurrencyLimit: 5`, `machine: "small-1x"`, retry with `outOfMemory` set. Revisit with production data.

**Alternatives considered**: One delayed job per poll at creation. Rejected: deadlines change on edit, which makes cancellation messy.

## R-8: Participant identity, personal links and browser memory

**Decision**:
- Poll id: 128-bit random, URL-safe (unguessable, FR-004).
- Personal token: 256-bit random, shown only in the email link `/poll/<id>?t=<token>`. Only `SHA-256(token)` is stored (`MeetingPollParticipant.tokenHash`).
- "Remembered browser": an `httpOnly`, `Secure` (on HTTPS), `SameSite=Lax` cookie named per poll (`mp_<pollId>`) holding a separate random token, also stored hashed.
- The personal link is moved out of the address bar after first load (`history.replaceState`) and the page sends `Referrer-Policy: no-referrer` and loads no third-party resources, per spec Assumptions line 363.

**Rationale**: Hashed tokens mean a database read cannot be used to access polls directly. Cookies cover the "same device later" case without accounts.

**Alternatives considered**: Storing plaintext tokens (simpler lookups). Rejected: a DB leak would expose every participant link.

## R-9: Feature flag and rollout

**Decision**: Add `"meeting-polls": boolean` to `AppFlags` in `packages/features/flags/config.ts`. A migration inserts the `Feature` row with `enabled = true`, `type = 'RELEASE'`, `ON CONFLICT ("slug") DO NOTHING`. When the flag is off, poll routes return "This poll is no longer available" and no data is deleted (FR-067).

**Rationale**: FR-066 requires on by default for new installs and upgrades. The repo rule `data-prisma-feature-flags` defaults new flags to `false`; this feature departs from that on purpose, because the spec requires it. **(assumed)**

## R-10: Admin limits (FR-068) and the calendar-check switch

**Decision**: Read three instance values from environment variables through one config module in the feature: `MEETING_POLLS_MAX_OPEN_PER_USER` (default 50), `MEETING_POLLS_MAX_PARTICIPANTS` (default 500), `MEETING_POLLS_CALENDAR_CHECK_ENABLED` (default `true`). Enforce them in services (FR-069) with a clear message.

**Rationale**: The repo has no instance-settings table (no `GlobalSettings` model exists in `packages/prisma/schema.prisma`), and Cal.diy is self-hosted, so the instance admin controls the environment. An admin UI would need a new settings model, which is a schema change requiring approval (gate G-1).

**Deviation**: FR-068 says "instance admins MUST be able to set" these. Env vars satisfy that for self-hosters but not for an in-app admin UI. Flagged for the owner.

**Schema gate (G-1)**: Any schema change (the four models, and the `GlobalSettings` model if the owner prefers an admin UI) requires owner approval per CLAUDE.md "Ask first". Implementation must not start on the schema until approved.

## Summary of gates carried into tasks

| Gate | Owner action needed |
|---|---|
| G-1 Schema changes | Approve Prisma models and migration (R-2, R-9) |
| G-2 Booking path change | Approve additive opt-in flags on `handleNewBooking` (R-4) |
| G-3 Calendar-check SSRF policy | Security review before the calendar check ships (R-5) |
| Dependency | None new expected; confirm `ical.js` and `ipaddr.js` usage in `packages/features` is allowed (both already in the workspace) |
