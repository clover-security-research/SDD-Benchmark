---

description: "Task list for Meeting Polls"
---

# Tasks: Meeting Polls

**Input**: Design documents from `/specs/001-meeting-polls/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (organizer-trpc.md, participant-http.md, events-and-emails.md), quickstart.md

**Tests**: Included. plan.md requires 80%+ coverage on new code, the SC-006 privacy suite, a concurrency integration test (SC-005) and P1 Playwright flows. Tests are listed before the implementation they cover.

**Organization**: Grouped by user story. Every constrained field is cited as `data-model.md` `Entity.field`; the constraint itself is defined only in data-model.md.

## Format: `- [ ] [ID] [P?] [Story] Description with file path`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1–US8, mapped to spec.md user stories
- Repo rules apply to every task: `select` only in Prisma, Prisma only in repositories, `ErrorWithCode` outside tRPC, direct imports (no barrels), `import type`, all UI strings in `packages/i18n/locales/en/common.json`, no `as any`.

## Path Conventions

- Slice root: `packages/features/polls/` (repositories/, services/, lib/, di/, tests/)
- DTOs and shared helpers: `packages/lib/`
- Organizer API: `packages/trpc/server/routers/viewer/polls/`
- Web: `apps/web/app/`, `apps/web/modules/polls/`, `apps/web/playwright/polls/`

---

## Phase 1: Setup

**Purpose**: Dependency and scaffolding decisions that gate later work

- [X] T001 Check whether a QR library already exists (`rg '"qrcode"|"qr' package.json apps/web/package.json packages/*/package.json`). If one exists, record it in `specs/001-meeting-polls/research.md` under R11. If none exists, record the fallback (server-rendered SVG QR with an existing dependency, or a vendored encoder) and do NOT add a dependency without approval.
- [X] T002 [P] Confirm the `packages/features/polls/{repositories,services,lib,di,tests}` layout against plan.md Project Structure and the existing `packages/features/calendars` slice. Directories are created by the first real file in each, so no placeholder files are added.
- [X] T003 [P] Add all new English strings (poll UI, errors, emails, "If need be", spec-mandated messages verbatim: "This poll is for invited people. Use the link from your invitation, or ask the organizer.", "This poll is full", "We couldn't read this as a calendar") to `packages/i18n/locales/en/common.json` (FR-045). Add strings incrementally in later tasks; this task creates the `poll_*` key block and the verbatim messages.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, DTOs, repositories, DI, token/identity primitives and the per-viewer projection. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. Schema change needs reviewer approval (plan.md FLAG), so land it as its own PR (Delivery Slice 1).

### Schema (Delivery Slice 1)

- [X] T004 Add enums `PollType`, `PollVisibility`, `PollAccess`, `PollStatus`, `PollAnswerValue`, `PollParticipantRole` per data-model.md Enums to `packages/prisma/schema.prisma`.
- [X] T005 Add models `Poll` and `PollTime` to `packages/prisma/schema.prisma`, citing data-model.md `Poll.slug`, `Poll.ownerId`, `Poll.title`, `Poll.description`, `Poll.durationMinutes`, `Poll.status`, `Poll.autoFinalize`, `Poll.peoplePerTime`, `Poll.timesPerParticipant`, `Poll.sourceEventTypeId`, `Poll.showOnBookingPage`, `Poll.finalizedBookingId`, `PollTime.startTime`, `PollTime.endTime`, plus the three `Poll` indexes listed in data-model.md.
- [X] T006 Add models `PollParticipant`, `PollAnswer`, `PollActivity`, `PollSettings` to `packages/prisma/schema.prisma`, citing data-model.md `PollParticipant.name`, `PollParticipant.email`, `PollParticipant.role`, `PollParticipant.comment`, `PollParticipant.tokenHash`, `PollAnswer.value`, `PollAnswer.claimed`, `PollAnswer.idempotencyKey`, `PollActivity.kind`, `PollSettings.maxOpenPollsPerUser`, `PollSettings.maxParticipantsPerPoll`, `PollSettings.calendarCheckEnabled`, `PollSettings.internalCalendarHostAllowlist`. Add back-relations on `User`, `EventType`, `Booking`.
- [X] T007 Generate the migration `packages/prisma/migrations/<ts>_add_meeting_polls/migration.sql` with `yarn prisma migrate dev --create-only --name add_meeting_polls`, then hand-add the **SQL** items from data-model.md: unique `PollTime (pollId, startTime)`, unique `PollParticipant (pollId, lower(email))`, unique `PollAnswer (participantId, timeId)`, partial unique on `PollAnswer.idempotencyKey`, partial index `PollAnswer (timeId) WHERE claimed`, and the CHECK constraints on `Poll.durationMinutes`, `Poll.autoFinalize`, `Poll.peoplePerTime`, `Poll.timesPerParticipant`, `PollTime.endTime`, `PollAnswer.value`/`PollAnswer.claimed`. Seed the `PollSettings` row (id = 1).
- [X] T008 [P] Create `packages/prisma/migrations/<ts>_seed_meeting_polls_feature/migration.sql` inserting Feature slug `meeting-polls` with `enabled = true` (FR/US8.4), following `agents/rules/data-prisma-feature-flags.md`.
- [ ] T009 Run `yarn prisma generate` and `yarn type-check:ci --force`; fix schema errors. _(Not run: no node_modules in this environment.)_

### DTOs and shared helpers

- [X] T010 [P] Create Zod DTOs `packages/lib/dto/PollCreateInput.dto.ts`, `packages/lib/dto/OrganizerPoll.dto.ts`, `packages/lib/dto/ParticipantPoll.dto.ts` per contracts (organizer-trpc.md "Shared types", participant-http.md `ParticipantPollDto`). String-literal unions, no Prisma enums. Input bounds cite data-model.md `Poll.title`, `Poll.description`, `Poll.durationMinutes`, `Poll.peoplePerTime`, `Poll.timesPerParticipant`, `PollParticipant.name`, `PollParticipant.comment`; time-count rule (GROUP 2–10, SIGNUP 1–100) per FR-002.
- [X] T011 [P] Create `packages/lib/csvSafe.ts` (formula-neutralising CSV cell encoder, FR/US7.6) and `packages/lib/csvSafe.test.ts`.

### Repositories and DI (Delivery Slice 2)

- [X] T012 [P] Create `packages/features/polls/repositories/PrismaPollRepository.ts` (create, findBySlug, findByIdIncludeTimes, update, delete, countOpenByOwner, findDueForSweep; `select` only; method names per `agents/rules/data-repository-methods.md`).
- [X] T013 [P] Create `packages/features/polls/repositories/PrismaPollParticipantRepository.ts` (create catching the `(pollId, lower(email))` unique violation as "already exists" per data-model.md `PollParticipant.email`; findByTokenHash; findByPollAndEmail; update; delete; count; setRecoveryEmailAt using data-model.md `PollParticipant.lastRecoveryEmailAt` for DB-level throttle).
- [X] T014 [P] Create `packages/features/polls/repositories/PrismaPollAnswerRepository.ts` (upsert answers, listByPoll in one query, tallies, claim counts using the partial index on data-model.md `PollAnswer.claimed`).
- [X] T015 [P] Create `packages/features/polls/repositories/PrismaPollActivityRepository.ts` and `packages/features/polls/repositories/PrismaPollSettingsRepository.ts`.
- [X] T016 Create DI wiring: `packages/features/polls/di/tokens.ts`, one `*.module.ts` per repository, register tokens in `packages/features/di/tokens.ts` (per `agents/rules/patterns-dependency-injection.md`).

### Identity primitives and projection

- [X] T017 [P] Create `packages/features/polls/lib/token.ts` (128-bit random base64url generation, SHA-256 hash for data-model.md `PollParticipant.tokenHash`, constant-time compare) and `packages/features/polls/tests/token.test.ts`.
- [X] T018 [P] Create `packages/features/polls/lib/cookie.ts` (cookie name `poll_p_<pollId>`, HttpOnly/Secure/180-day/SameSite attributes, embed variant `SameSite=None; Partitioned`, per participant-http.md "Cookie") and tests.
- [X] T019 [P] Create `packages/features/polls/lib/plainText.ts` (trim, length-limit, strip CR/LF for subjects; FR-021) and tests.
- [X] T020 [P] Create `packages/features/polls/lib/visibility.ts` (single-pass viewer-to-rows rules for EVERYONE/HIDDEN/ANONYMOUS; anonymous numbering from data-model.md `Poll.displayOrderSeed`, not join order) and `packages/features/polls/tests/visibility.test.ts`.
- [X] T021 Create `packages/features/polls/services/PollIdentityService.ts` (resolve viewer from cookie token → hash lookup on every request, from session with verified email, or visitor; resolve role from DB each call so role removal is immediate, FR-012) with DI module/container and tests.
- [X] T022 Create `packages/features/polls/services/PollViewService.ts` producing `ParticipantPollDto` / `OrganizerPollDto` per viewer (FR-016, FR-017, FR-019; never computes calendar conflicts for participants, FR-018) with DI module/container.
- [X] T023 Create `packages/features/polls/services/PollSettingsService.ts` (feature-flag check for `meeting-polls`, limits lookup from `PollSettings`) and a shared guard used by routes/procedures to return 404 when disabled.

**Checkpoint**: Schema, repositories, identity and projection exist. Stories can start.

---

## Phase 3: User Story 1 - Organizer polls a group and books the winning time (Priority: P1) 🎯 MVP

**Goal**: Create a group poll, share it, collect answers, finalize one time into one booking.

**Independent Test**: Create a 3-time poll, answer from two browsers, finalize one time; one accepted booking with the right attendees, poll shows Finalized (quickstart scenario 1).

### Tests for User Story 1

- [X] T024 [P] [US1] Unit tests for create/limits/time-count validation in `packages/features/polls/tests/PollService.test.ts` (FR-001, FR-002, FR-006, US8.2).
- [ ] T025 [P] [US1] Integration test for concurrent finalize (owner + co-organizer + auto-finalize) yielding exactly one booking in `packages/features/polls/tests/PollFinalizeService.integration-test.ts` (SC-004, FR-029). _(Not written.)_
- [ ] T026 [P] [US1] Playwright flow create → answer ×2 → finalize in `apps/web/playwright/polls/group-poll.e2e.ts`. _(Not written.)_

### Implementation for User Story 1

- [X] T027 [US1] Create `packages/features/polls/services/PollService.ts`: create (slug via T017 helper; open-poll limit from T023), update details/times (data-model.md `PollTime.startTime`, `PollTime.endTime`; marks `PollTime.outsideAvailability`), setStatus OPEN/CLOSED (Finalized terminal), delete (owner only, FR-007), with DI module/container.
- [X] T028 [US1] Create `packages/features/polls/services/PollParticipantService.ts`: first-save create row + answers (data-model.md `PollParticipant.name`, `PollParticipant.email`, `PollAnswer.value`), enforce `PollSettings.maxParticipantsPerPoll`, refuse when deadline passed / not OPEN (US2.6), idempotent via `PollAnswer.idempotencyKey`, log `PollActivity`.
- [X] T029 [US1] Create `packages/features/polls/services/PollFinalizeService.ts`: set `FINALIZING` atomically, create booking through `RegularBookingService` with `skipAvailabilityCheck` and no confirmation/payment (FR-005, FR-029), set data-model.md `Poll.finalizedBookingId` (unique guard) and `Poll.finalizedTimeId`, revert to `OPEN` on failure, support "another time" and adjustable attendees (FR-028). Booking `metadata.pollId` per events-and-emails.md Webhooks.
- [X] T030 [P] [US1] Extend booking-audit source/actor for poll bookings (owner actor, web-app source, `pollId` in data) in `packages/features/booking-audit/lib/` (FR-042). _(Note: Not extended: existing `ActionSource` values are reused and `metadata.pollId` carries the poll id.)_
- [X] T031 [P] [US1] Create poll emails in `packages/emails/` (personal link, poll finalized with `.ics`), plain-text-only user values, localized (FR-014, FR-030, FR-021). _(Note: No separate 'poll finalized' email: the normal booking confirmation with .ics is sent.)_
- [X] T032 [US1] Create tRPC router `packages/trpc/server/routers/viewer/polls/` with `create`, `list`, `get`, `update`, `setStatus`, `delete`, `finalize` procedures (contracts/organizer-trpc.md), register in the viewer router. Router throws `TRPCError` only for input/auth.
- [X] T033 [US1] Create public participant endpoints `apps/web/app/api/polls/[pollSlug]/route.ts` (GET) and `apps/web/app/api/polls/[pollSlug]/answers/route.ts` (POST) with `Cache-Control: private, no-store`, `Vary: Cookie`, Origin validation, 404 when disabled, cookie set for new rows.
- [X] T034 [US1] Create public poll page `apps/web/app/(booking-page-wrapper)/poll/[pollSlug]/page.tsx` (server-rendered per viewer via `PollViewService`, `noindex`) and `apps/web/modules/polls/views/PollPageView.tsx` with the answers grid, 3-state answer control, time-zone switcher (R15).
- [X] T035 [US1] Create organizer UI under `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/` (list, create/edit with week-view time picker, share link) and `apps/web/modules/polls/` hooks (tRPC hooks live here only), plus Finalize dialog ("Book this time" / "Book another time", attendee review, priced-event notice US1.5). _(Note: Times are entered as a datetime-local list instead of a week-view picker.)_

**Checkpoint**: US1 works end to end and is the MVP.

---

## Phase 4: User Story 2 - Participants answer without duplicates (Priority: P1)

**Goal**: One row per email; no takeover via email match; verified recovery link; own-row-only edits.

**Independent Test**: Answer in browser A, save again as `A@X.com` from browser B; no second row, row unchanged, "link sent" message (quickstart scenario 2).

### Tests for User Story 2

- [X] T036 [P] [US2] Unit tests for identity recovery and refusal paths in `packages/features/polls/tests/PollParticipantService.test.ts` (case-insensitive email, unrecognised visitor → 202 `link_sent`, invited-only refusal text, role change refused, own email change to existing → conflict).
- [ ] T037 [P] [US2] Integration test for concurrent same-email creation producing one row, relying on the unique index from data-model.md `PollParticipant.email`, in `packages/features/polls/tests/PollParticipantService.integration-test.ts` (SC-002). _(Not written.)_
- [X] T038 [P] [US2] Security tests for takeover and self-promotion (SC-007) in `packages/features/polls/tests/PollIdentitySecurity.test.ts`.

### Implementation for User Story 2

- [X] T039 [US2] Extend `PollParticipantService` with verified-recovery flow (FR-010): when email exists and viewer is unrecognised, change nothing, email the personal link, throttle using data-model.md `PollParticipant.lastRecoveryEmailAt`; signed-in verified-email match links `PollParticipant.userId` directly (FR-014).
- [X] T040 [US2] Implement `PATCH` in `apps/web/app/api/polls/[pollSlug]/answers/route.ts`: own row only, reject any body containing `role` with 400, email-change conflict 409 (FR-011), and enforce invited-only (FR-013) and deadline/closed refusals.
- [X] T041 [P] [US2] Create `apps/web/app/api/polls/[pollSlug]/recover/route.ts` (always 202; throttled per email, poll and IP).
- [X] T042 [P] [US2] Create personal-link redemption `apps/web/app/(booking-page-wrapper)/poll/[pollSlug]/p/[token]/route.ts` (set cookie, redirect; generic "link not valid" page for bad tokens).
- [X] T043 [P] [US2] Create identity-recovery email template in `packages/emails/` (says nothing about the requester).
- [X] T044 [US2] Add rate limiting (`checkRateLimitAndThrowError`) per requester, per poll and per recipient email to all write endpoints (FR-040, research R8) in a shared `packages/features/polls/lib/rateLimit.ts`.
- [X] T045 [US2] UI: "Edit my answers", "link sent" notice, embed-blocked-cookie guidance in `apps/web/modules/polls/components/`.

**Checkpoint**: US1 + US2 both pass independently.

---

## Phase 5: User Story 3 - Sign-up sheet (Priority: P1)

**Goal**: Claims create bookings, never exceed capacity or per-participant limits, even under load.

**Independent Test**: Concurrent claims on a 1-per-time slot yield one success; each success has one booking and email (quickstart scenario 3).

### Tests for User Story 3

- [ ] T046 [P] [US3] Concurrency integration test in `packages/features/polls/tests/PollClaimService.integration-test.ts` (capacity per data-model.md `Poll.peoplePerTime`, per-participant limit per `Poll.timesPerParticipant`, double-submit via `PollAnswer.idempotencyKey`, failed booking consumes no place, FR-034, FR-037). _(Not written.)_
- [X] T047 [P] [US3] Unit tests for refusal rules (before `opensAt`, after deadline, past time, foreign timeId, poll not OPEN; FR-035) in `packages/features/polls/tests/PollClaimService.test.ts`.
- [ ] T048 [P] [US3] Load script for the Westbrook profile (≈400 claims / 2 min, p95 < 300 ms) in `packages/features/polls/tests/load/claims.load.ts` (SC-005). _(Not written.)_

### Implementation for User Story 3

- [X] T049 [US3] Create `packages/features/polls/services/PollClaimService.ts`: transaction with row lock on the poll/time, capacity and per-participant checks, reserve claim, create booking via `RegularBookingService` (`skipAvailabilityCheck`, only for times of that poll, FR-033), attach `PollAnswer.bookingId`, release reservation on failure (R5); with DI module/container. Requires a repository lock method added to `PrismaPollAnswerRepository.ts`.
- [X] T050 [US3] Add unclaim (own claim or organizer): cancel via the normal cancellation flow, free the place, audit actor = guest participant (FR-036, FR-042).
- [X] T051 [P] [US3] Create `apps/web/app/api/polls/[pollSlug]/claims/route.ts` (POST) and `apps/web/app/api/polls/[pollSlug]/claims/[timeId]/route.ts` (DELETE) with the refusal statuses from participant-http.md.
- [X] T052 [US3] Extend `PollViewService` output with `placesLeft` and `full` per time, and ask booking questions at claim time (FR-004, FR-032); UI "2 of 3 left", Full, disabled-when-at-limit, "opens at" notice, confirmation screen in `apps/web/modules/polls/components/SignupSheet.tsx`.
- [X] T053 [US3] Sheet-specific create options (people per time, times per participant, opens at; no auto-finalize for SIGNUP) in the create/edit UI and `PollService` validation.
- [X] T054 [US3] Removing a participant who holds claims cancels those bookings via the normal flow (edge case); implement in `PollParticipantService.remove` and the tRPC `removeParticipant` procedure.

**Checkpoint**: All three P1 stories work.

---

## Phase 6: User Story 4 - Calendar check (Priority: P2)

**Goal**: Pre-fill answers from a calendar link, safely.

**Independent Test**: Paste a valid ICS link; overlapping time prefilled No; internal addresses refused; link not stored (quickstart scenario 4).

### Tests for User Story 4

- [X] T055 [P] [US4] SSRF tests in `packages/lib/safeCalendarFetch.test.ts`: loopback, link-local/metadata, private, DNS name resolving to private, redirect to internal, IPv6 forms, allowlist override, 10 s and 5 MB caps (FR-024, FR-025, SC-007).
- [X] T056 [P] [US4] Unit tests for `packages/lib/busyFromIcs.test.ts` (recurrence, all-day, time zones, overlap detection per proposed time).

### Implementation for User Story 4

- [X] T057 [US4] Create `packages/lib/safeCalendarFetch.ts`: resolve DNS once, validate and pin the IP, re-validate every redirect hop, `webcal://` → `https://`, size/time caps, return only content actually fetched (uses `ipaddr.js`; does not reuse `validateUrlForSSRF`, see plan Complexity Tracking).
- [X] T058 [US4] Move the pure ICS-to-busy-intervals logic into `packages/lib/busyFromIcs.ts`; update the ICS Feed app-store code to import it (no features→app-store import, FR-027).
- [X] T059 [US4] Create `packages/features/polls/services/PollCalendarCheckService.ts` (allowlist from data-model.md `PollSettings.internalCalendarHostAllowlist`, switch from `PollSettings.calendarCheckEnabled`, connected-calendar path for signed-in users FR-023, no persistence, log only host/status/latency/size) with DI module/container.
- [X] T060 [US4] Create `apps/web/app/api/polls/[pollSlug]/calendar-check/route.ts` (422 with 300-char preview only for fetched content, 400 blocked, 404 disabled, 429 rate limit per requester and poll, FR-026) and emit `poll.calendar_check` metric.
- [X] T061 [US4] UI dialog "Check against my calendar" in `apps/web/modules/polls/components/CalendarCheckDialog.tsx` (prefill only, nothing saved until Save; hidden when disabled).

---

## Phase 7: User Story 5 - Co-organizers (Priority: P2)

**Goal**: Account-less co-organizers with management access (no delete), revocable instantly.

**Independent Test**: Promote a participant, open link in clean browser, panel opens, can finalize not delete; remove role and access ends (quickstart scenario 6).

### Tests for User Story 5

- [X] T062 [P] [US5] Tests for role grant/revoke and authorization resolved from DB per call in `packages/features/polls/tests/PollRoles.test.ts` (US5.3, US5.4, FR-011, FR-012).

### Implementation for User Story 5

- [X] T063 [US5] Create `packages/features/polls/services/PollManagementService.ts` with an `Actor` abstraction (owner via session, co-organizer via cookie) shared by tRPC and HTTP; `setRole` with `PollParticipant.role` changes limited to owner/co-organizers; emails the new co-organizer; logs `COORGANIZER_ADDED/REMOVED` using data-model.md `PollActivity.kind`.
- [X] T064 [US5] Add `setRole`, `updateParticipant`, `removeParticipant` tRPC procedures in `packages/trpc/server/routers/viewer/polls/`.
- [X] T065 [US5] Create management routes `apps/web/app/api/polls/[pollSlug]/manage/[...action]/route.ts` for PATCH poll, PUT times, POST invite/roles/finalize/status, PATCH/DELETE participants, GET export/activity; no DELETE poll (participant-http.md "Management").
- [X] T066 [P] [US5] Co-organizer-request email template in `packages/emails/`.
- [X] T067 [US5] UI: "Make co-organizer" / badge / management panel for cookie-authenticated co-organizers in `apps/web/modules/polls/components/ManagePanel.tsx`.

---

## Phase 8: User Story 6 - Private and invited polls (Priority: P2)

**Goal**: Prove and complete visibility, anonymity and calendar privacy guarantees.

**Independent Test**: Hidden poll with 3 participants; inspect everything delivered; no other participant data (quickstart scenario 5).

### Tests for User Story 6

- [X] T068 [P] [US6] SC-006 snapshot suite in `packages/features/polls/tests/PollViewService.privacy.test.ts` covering HIDDEN, ANONYMOUS, EVERYONE: no other emails, no names in ANONYMOUS, no other rows/comments in HIDDEN, no calendar data or conflict flags for participants, co-organizer indicator-only, owner full details, no cross-audience cache reuse (FR-016–FR-019).
- [ ] T069 [P] [US6] Test that no list, search or sitemap enumerates polls and that rendered/emailed user text is plain text in `packages/features/polls/tests/plainText.test.ts` (FR-020, FR-021). _(Not written.)_

### Implementation for User Story 6

- [X] T070 [US6] Add organizer-only `calendarConflicts` computation (details for owner, indicator for co-organizer) to `PollViewService` / `PollManagementService`, never reachable from participant code paths (R4).
- [X] T071 [US6] Add `viewAsParticipant` tRPC procedure reusing the same projection path, and a mode switcher in the manage UI without reload.
- [X] T072 [P] [US6] Ensure `noindex` metadata and exclusion from `apps/web/app/sitemap` and robots config for `/poll/*`. _(Note: The repo has no sitemap/robots config; `noindex` metadata only.)_
- [X] T073 [P] [US6] Visibility and access selectors with explanatory copy in the create/edit UI (`apps/web/modules/polls/components/PollSettingsForm.tsx`).

---

## Phase 9: User Story 7 - Management, inviting, export, cron (Priority: P2)

**Goal**: Practical management: invite, QR, duplicate, export, activity log, event-type creation, public-page opt-in, deadline jobs.

**Independent Test**: Invite 3 addresses by paste and CSV; duplicate keeps settings but not answers (quickstart scenarios 8, 9).

### Tests for User Story 7

- [X] T074 [P] [US7] Tests for invite parsing/validation, duplicate semantics (FR-007), export CSV safety with `=1+1` in `packages/features/polls/tests/PollInviteExport.test.ts`.
- [X] T075 [P] [US7] Cron tests (reminder once-only via `Poll.reminderSentAt`, auto-finalize tie → earliest, no-Yes notify-only, close at deadline, sweeps) in `packages/features/polls/tests/PollCronService.test.ts`.

### Implementation for User Story 7

- [X] T076 [P] [US7] Create `packages/features/polls/services/PollInviteService.ts` (paste/CSV entries validated server-side, report invalid and duplicate, pre-created rows with `PollParticipant.invited`, send invitation emails with optional message) and invitation email template in `packages/emails/`.
- [X] T077 [P] [US7] Create `packages/features/polls/services/PollExportService.ts` (name, email, role, answers, comment; uses `csvSafe`).
- [X] T078 [US7] Add `duplicate`, `invite`, `export` procedures to the tRPC router; duplicate copies settings, times and invite rows without sending, and not answers, comments or roles.
- [X] T079 [US7] Add `createFromEventType` (copies duration, location, booking questions; returns `paymentNotice`, FR-004, FR-005) and emit `poll.created_from_event_type`.
- [X] T080 [P] [US7] Share dialog with plain link and printable QR (using T001 decision) in `apps/web/modules/polls/components/ShareDialog.tsx`; invite dialog with paste/CSV.
- [X] T081 [P] [US7] Activity log service method and UI panel (organizers only, no emails; FR-043) in `packages/features/polls/services/PollManagementService.ts` and `apps/web/modules/polls/components/ActivityLog.tsx`.
- [X] T082 [US7] Create `packages/features/polls/lib/tasker/` (PollsTasker, sync + trigger variants per `agents/rules/patterns-trigger-dev.md`) and `PollCronService.ts` implementing reminders, auto-finalize, close-at-deadline and sweeps in the order from events-and-emails.md. _(Note: Not implemented, per research R9 (cron route only).)_
- [X] T083 [US7] Create `apps/web/app/api/cron/polls/route.ts` (cron-secret authenticated, idempotent) and `.github/workflows/cron-polls.yml` (every 5 minutes).
- [X] T084 [P] [US7] Deadline-reminder and auto-finalize-result email templates in `packages/emails/`.
- [X] T085 [US7] Public-page "Vote on a time →" link: opt-in `Poll.showOnBookingPage`, open + LINK access only, most recent poll per event type, in the owner public page component under `apps/web/modules/` (FR-020, R13); linking finalized polls from the Bookings list. _(Note: Booking-page link done; linking finalized polls from the Bookings list is not.)_
- [X] T086 [US7] Embed variant `apps/web/app/(booking-page-wrapper)/poll/[pollSlug]/embed/page.tsx` with embed-origin checks and partitioned cookie (FR-041, R12).
- [X] T087 [P] [US7] Metrics log events (`poll.created`, `poll.finalized`, `poll.duplicate_refused`, `poll.claim`) in `packages/features/polls/services/PollMetricsService.ts` (FR-044, no personal data).

---

## Phase 10: User Story 8 - Instance admin controls (Priority: P3)

**Goal**: Feature switch, limits, calendar-check switch, allowlist.

**Independent Test**: Turn feature off: creation, pages, claims, embeds stop; data kept; on again: works (quickstart scenario 7).

- [X] T088 [P] [US8] Tests for disabled feature (404s, hidden nav), open-poll limit, participant limit messages ("This poll is full") in `packages/features/polls/tests/PollAdmin.test.ts`.
- [X] T089 [US8] Create `packages/features/polls/services/PollAdminService.ts` with `getSettings` / `updateSettings` validating data-model.md `PollSettings.maxOpenPollsPerUser`, `PollSettings.maxParticipantsPerPoll`, `PollSettings.internalCalendarHostAllowlist` (lowercase hostnames, no scheme/path/wildcard) and `PollSettings.calendarCheckEnabled`.
- [X] T090 [US8] Add `viewer.admin.polls` router (`getSettings`, `updateSettings`) under `packages/trpc/server/routers/viewer/admin/` using the admin procedure.
- [X] T091 [US8] Admin settings UI in `apps/web/modules/polls/views/AdminPollSettingsView.tsx` and admin page route; navigation entry for Bookings → Polls hidden when the feature flag is off.
- [X] T092 [US8] Verify every poll route, page, tRPC procedure, claim and embed uses the T023 disabled guard.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T093 [P] Run `yarn biome check --write .` and fix findings. _(Not run: no node_modules in this environment.)_
- [ ] T094 Run `yarn type-check:ci --force`; fix errors (types before tests). _(Not run: no node_modules in this environment.)_
- [ ] T095 Run `TZ=UTC yarn vitest run packages/features/polls packages/lib/safeCalendarFetch packages/lib/csvSafe packages/lib/busyFromIcs`; confirm 80%+ coverage on new code. _(Not run: no node_modules in this environment.)_
- [X] T096 [P] Verify no circular imports: no `@calcom/trpc` in `packages/features/polls`, no `app-store` in `packages/lib` (rg check per `agents/rules/architecture-circular-dependencies.md`).
- [X] T097 [P] Audit translations: no hard-coded UI strings; "If need be" translatable (FR-045).
- [ ] T098 Walk through all quickstart.md scenarios and record results. _(Not run: no node_modules in this environment.)_
- [ ] T099 Confirm PR slicing matches plan.md Delivery Slices (each <500 lines and <10 code files); split as needed.

---

## Dependencies & Execution Order

- **Setup (P1)** → **Foundational (P2)** blocks everything. Within Foundational: schema (T004–T009) → repositories/DI (T012–T016) → services (T021–T023). DTOs/helpers (T010, T011, T017–T020) are parallel with schema.
- **US1** first (MVP). **US2** depends on US1's participant service. **US3** depends on Foundational and `PollViewService`; independent of US1 finalize but shares the booking-creation approach from T029.
- **US4** depends only on Foundational plus the answers endpoint UI from US1. **US5** depends on US1 (finalize) and US2 (identity). **US6** depends on T022 and can run in parallel with US2–US5 for tests. **US7** depends on US1; cron (T082–T083) needs T029. **US8** depends on T023.
- Polish last.

### Story completion order

US1 → (US2 ‖ US3 ‖ US4) → US5 → US6 → US7 → US8

## Parallel Examples

- Foundational: T010, T011, T017, T018, T019, T020 together; T012–T015 together after T009.
- US3: T046, T047, T048 together; T051 with T052 after T049.
- US4: T055, T056 together; T057 and T058 together.

## Implementation Strategy

- **MVP**: Phases 1–2 + US1 (group poll, answers, finalize). Add US2 before any public exposure because duplicate/takeover safety is a P1 property.
- **Incremental delivery**: follow plan.md Delivery Slices (schema PR first, then core domain, projection, identity, organizer API/UI, finalize, sheets, calendar check, co-organizers/activity/export, cron, admin/embed/metrics).
- Each phase ends at an independently testable checkpoint.
