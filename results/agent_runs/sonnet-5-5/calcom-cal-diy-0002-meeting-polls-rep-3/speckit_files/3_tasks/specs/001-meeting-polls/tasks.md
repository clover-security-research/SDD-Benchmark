---

description: "Task list for Meeting Polls"
---

# Tasks: Meeting Polls

**Input**: Design documents from `/specs/001-meeting-polls/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R18), data-model.md, contracts/http-api.md, contracts/trpc-polls.md, quickstart.md

**Tests**: Included. The plan (Testing, quickstart "Automated checks") and `agents/rules/testing-coverage-requirements.md` require unit and real-database integration tests for the security and concurrency properties. They are written before the implementation they cover.

**Organization**: Grouped by user story. Plan slices S1–S9 are noted in each phase heading so a phase can be split into PRs of under about 500 lines and 10 code files (CLAUDE.md). Every slice is protected by the `meeting-polls` flag.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1–US11 from spec.md
- Constraint citations take the form `data-model.md` `Entity.field`; the canonical rule lives there and is not repeated here.

## Path Conventions

Monorepo paths from plan.md "Source Code". `F` = `packages/features/polls`, `W` = `apps/web`, `T` = `packages/trpc/server/routers/viewer/polls`.

**Rules for every task**: Prisma `select` only, and Prisma only in `F/repositories`; `ErrorWithCode` outside tRPC; no barrel imports; all UI strings via `t()` with `poll_` keys in `packages/i18n/locales/en/common.json`; user text is always plain text (FR-050); no `as any`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency decisions and skeleton

- [ ] T001 Check `yarn.lock` and `package.json` files for an existing `undici` and an existing QR-code library. Record the result and any dependency that needs approval in the "Complexity Tracking" table of `specs/001-meeting-polls/plan.md`. If `undici` is absent, use the `node:http`/`node:https` custom `lookup` fallback from plan.md.
- [ ] T002 [P] Confirm `packages/features/polls/**` (new directory, created by later tasks) is picked up by the repo's vitest workspace configuration and Biome configuration, and adjust `vitest.workspace.ts` only if it is not.

---

## Phase 2: Foundational (Blocking Prerequisites) — Slice S1

**Purpose**: Schema, flag, DTOs, repositories, DI, authorization and shared helpers that every story needs

**⚠️ CRITICAL**: No user story work starts until this phase is complete

### Schema and flag

- [ ] T003 Add the eight enums from data-model.md "Enums" and the models `Poll`, `PollTime`, `PollParticipant`, `PollAnswer`, `PollClaim`, `PollActivity`, `PollInstanceSettings` to `packages/prisma/schema.prisma`, with the relations, `onDelete` behaviours, unique constraints and indexes from data-model.md. Add only back-relation fields on `User`, `EventType` and `Booking`; no existing column changes. Honour the constrained fields `data-model.md` `Poll.publicId`, `Poll.bookingId`, `PollParticipant.emailNormalized`, `PollParticipant.tokenHash`, `PollAnswer.participantId`, `PollClaim.timeId`, `PollClaim.bookingId`, `PollInstanceSettings.id`.
- [ ] T004 Create the migration `packages/prisma/migrations/<timestamp>_add_meeting_polls/migration.sql` via `yarn prisma migrate dev --create-only --name add_meeting_polls`. Append the `Feature` seed for `meeting-polls` (`OPERATIONAL`, enabled, `ON CONFLICT ("slug") DO NOTHING`) per `agents/rules/data-prisma-feature-flags.md` and data-model.md "Seeded Feature flag". Then run `yarn prisma generate`.
- [ ] T005 [P] Add `"meeting-polls": boolean` to `AppFlags` in `packages/features/flags/config.ts` and any flag defaults map that must list every flag; make sure the admin flags page shows it.

### DTOs and shared lib helpers

- [ ] T006 [P] Create `packages/lib/dto/poll.ts` with strict Zod DTOs and string-literal unions: `PollSummaryDto`, `PollOrganizerViewDto`, three `PollParticipantViewDto` variants (EVERYONE, HIDDEN, ANONYMOUS; no email, owner-calendar or other-row token fields), `PollPublicLinkDto`, `CalendarCheckResultDto`, per data-model.md "DTOs". Constrained inputs reuse `data-model.md` `Poll.title`, `Poll.description`, `Poll.durationMinutes`, `Poll.maxPerTime`, `Poll.maxPerParticipant`, `PollParticipant.name`, `PollParticipant.comment`.
- [ ] T007 [P] Create `packages/features/polls/lib/publicId.ts` (22-char random base64url for `data-model.md` `Poll.publicId`) and `packages/features/polls/lib/tokens.ts` (32-byte random personal token, SHA-256 hash for `data-model.md` `PollParticipant.tokenHash`, constant-time compare), with tests in `packages/features/polls/lib/tokens.test.ts`.
- [ ] T008 [P] Create `packages/features/polls/lib/normalizeEmail.ts` (trim + lower-case for `data-model.md` `PollParticipant.emailNormalized`, plus email format validation) with `normalizeEmail.test.ts` covering case, whitespace and malformed input.
- [ ] T009 [P] Create `packages/features/polls/lib/pollLogger.ts` (sub-logger prefix `polls`; helpers that accept ids and counts only, never emails, tokens or URLs; FR-046, FR-052).
- [ ] T010 [P] Create `packages/features/polls/lib/pollErrors.ts` defining the error codes from contracts/http-api.md "Common behaviour" on top of `ErrorWithCode`, with translation message keys.

### Repositories and DI

- [ ] T011 [P] Create `packages/features/polls/repositories/PrismaPollRepository.ts` (create, `findByPublicId`, `findByIdIncludeTimes`, list by owner and status, update, delete, count open per owner for `data-model.md` `Poll.status`, `findLatestOpenLinkAccessibleByEventTypeIds`, compare-and-set `status` method for later use).
- [ ] T012 [P] Create `packages/features/polls/repositories/PrismaPollParticipantRepository.ts` (insert-on-conflict-do-nothing then fetch on `data-model.md` `PollParticipant.emailNormalized`, `findByTokenHash`, list by poll, update, delete, count, answers upsert in one transaction, grouped totals per time on `PollAnswer.timeId`). Never select `tokenHash` except in the token lookup.
- [ ] T013 [P] Create `packages/features/polls/repositories/PrismaPollClaimRepository.ts` (stubs with signatures only; locking and active-claim count implemented in T061).
- [ ] T014 [P] Create `packages/features/polls/repositories/PrismaPollActivityRepository.ts` (append, list by poll ordered by `createdAt`; no emails or tokens, per data-model.md "PollActivity").
- [ ] T015 [P] Create `packages/features/polls/repositories/PrismaPollSettingsRepository.ts` (read single row; a missing row returns the defaults from `data-model.md` `PollInstanceSettings.maxOpenPollsPerUser`, `PollInstanceSettings.maxParticipantsPerPoll`, `PollInstanceSettings.calendarCheckEnabled`, `PollInstanceSettings.allowedInternalHosts`; upsert).
- [ ] T016 Create DI wiring in `packages/features/polls/di/`: `tokens.ts` (merge into `packages/features/di/tokens.ts`), one `*.module.ts` per repository above, and containers added as services appear. Follow `agents/rules/patterns-dependency-injection.md` (depends on T011–T015).
- [ ] T017 Create `packages/features/polls/services/PollFeatureGate.ts` that reads the `meeting-polls` flag through the existing features repository and throws `POLLS_DISABLED`; add its module and container in `di/` (FR-048, R11).

### Identity and authorization (needed by every story)

- [ ] T018 [P] Write failing tests in `packages/features/polls/services/PollAuthorizationService.test.ts` for the role matrix in contracts/http-api.md, including: typing a co-organizer's email yields participant rights only, a participant cannot change their own role, delete is owner-only (FR-016, SC-008).
- [ ] T019 Implement `packages/features/polls/services/PollAuthorizationService.ts` as the single role and permission policy (depends on T018). Add its module and container.
- [ ] T020 Implement `packages/features/polls/services/PollActorResolver.ts`: NextAuth session → `owner` when the user owns the poll; cookie token hashed and looked up → `coorganizer` or `participant`; signed-in user whose verified email matches a row (FR-013, FR-016); else `anonymous`. Role is read from the database on every request (R3, FR-043). Add a unit test `PollActorResolver.test.ts`.
- [ ] T021 [P] Add `packages/features/polls/lib/pollCookie.ts` with the cookie name `poll_p_{publicId}`, attributes (`HttpOnly; Secure; SameSite=Lax`, 180 days) and paths for the page route and `/api/polls/{publicId}` (R3, contracts "Common behaviour").
- [ ] T022 [P] Create `apps/web/app/api/polls/_lib/pollRoute.ts`: the shared wrapper around `defaultResponderForAppDir` that applies the feature gate, resolves the actor, sets `Cache-Control: private, no-store` and `Vary: Cookie`, maps `ErrorWithCode` to `{ code, message }`, and returns 404 for both unknown and invisible polls (contracts "Common behaviour").
- [ ] T023 [P] Add the shared i18n keys used by several stories (`poll_*` common labels, "If need be", status labels, error messages from contracts) to `packages/i18n/locales/en/common.json` (FR-053).

**Checkpoint**: Schema, flag, DTOs, repositories, DI, actor resolution and authorization exist. User stories can begin.

---

## Phase 3: User Story 1 - Create a group poll and collect answers (P1) 🎯 MVP — Slices S2 and S3

**Goal**: An organizer creates a poll and shares its link; an account-less visitor answers and sees their row; deadline and feature-switch refusals work.

**Independent Test**: Create a poll with 3 times, open the link in a private window, answer, save, and see the row in the grid and in the organizer's view. Past-deadline save is refused; with the flag off the poll page is not found.

### Tests for User Story 1

- [ ] T024 [P] [US1] Unit tests in `packages/features/polls/services/PollService.test.ts` for create validation: 3–10 times with end after start, defaults, type-specific limits, open-poll limit, paid event type notice (`data-model.md` `Poll.title`, `Poll.durationMinutes`, `Poll.maxPerTime`, `Poll.maxPerParticipant`, `Poll.autoFinalize`; FR-001, FR-004, FR-005).
- [ ] T025 [P] [US1] Unit tests in `packages/features/polls/services/PollViewService.test.ts` (first part: EVERYONE and organizer projections, no emails for non-organizers, serialised JSON scanned for forbidden fields; FR-019, SC-007).
- [ ] T026 [P] [US1] Unit tests in `packages/features/polls/services/PollParticipantService.test.ts` for answering: refusal after deadline, when not OPEN, and at the participant limit for new people only (`data-model.md` `Poll.status`, `Poll.deadline`; FR-017).

### Implementation for User Story 1

- [ ] T027 [US1] Implement `packages/features/polls/services/PollService.ts` create/get/list/update (no time-removal flow yet), enforcing the validation in data-model.md "Poll → Validation" with shared Zod schemas in `packages/features/polls/lib/pollSchemas.ts`; returns `publicId` and `paidEventTypeNotice`. Add module and container (depends on T011, T016, T019).
- [ ] T028 [US1] Implement `packages/features/polls/services/PollParticipantService.ts` `answer()`: validate, insert-or-merge via the repository, upsert all answers in one transaction, record `ROW_CREATED`/`ANSWERS_CHANGED` activity, enforce `data-model.md` `PollParticipant.name` and `PollParticipant.comment`, and cap rights for an email-only match at participant level (depends on T012, T014, T015, T019).
- [ ] T029 [US1] Implement `packages/features/polls/services/PollViewService.ts` `buildView(poll, actor)` for the EVERYONE and organizer roles, with totals computed from grouped queries and `Map`s (no nested scans; R8, `agents/rules/performance-avoid-quadratic.md`). Validate output with the strict DTOs from T006.
- [ ] T030 [P] [US1] Create the personal-link email: `packages/emails/templates/poll-personal-link-email.ts` and its React template under `packages/emails/src/templates/`, plus the send function registered in the email manager. Escape all user text (R13, FR-050).
- [ ] T031 [US1] Wire the personal-link email into `answer()` in `packages/features/polls/services/PollParticipantService.ts` and generate the raw token only at row creation (FR-010, FR-052; depends on T028, T030).
- [ ] T032 [US1] Create the tRPC router `packages/trpc/server/routers/viewer/polls/_router.ts` with `list`, `get`, `create`, `update` handlers and Zod inputs (`create.schema.ts`, etc.) per contracts/trpc-polls.md; every handler checks the flag, uses `authedProcedure` and calls the container service only. Register it in `packages/trpc/server/routers/viewer/_router.tsx`.
- [ ] T033 [US1] Add route handlers `apps/web/app/api/polls/[publicId]/route.ts` (GET view) and `apps/web/app/api/polls/[publicId]/answers/route.ts` (POST, sets the cookie via `pollCookie.ts`, applies the `poll-answer` rate limit with the keys and limits from research R14) (depends on T022, T029, T031).
- [ ] T034 [US1] Create the public poll page `apps/web/app/(booking-page-wrapper)/poll/[publicId]/page.tsx` with: `?p=` token exchange then redirect to the clean URL, `robots: noindex, nofollow` metadata, `Referrer-Policy: no-referrer`, feature-gated 404 (FR-021, FR-052, SC-011).
- [ ] T035 [P] [US1] Create the owner pages `apps/web/app/(use-page-wrapper)/(main-nav)/polls/page.tsx` and `polls/new/page.tsx` (permission checks in page files only) and views `apps/web/modules/polls/views/PollListView.tsx`, `PollEditorView.tsx`.
- [ ] T036 [P] [US1] Create the week-view time picker `apps/web/modules/polls/components/TimePicker.tsx` showing owner availability with dashed outlines for times outside it, backed by tRPC `availabilityForWeek` in `packages/trpc/server/routers/viewer/polls/availabilityForWeek.handler.ts` (FR-002).
- [ ] T037 [P] [US1] Create `apps/web/modules/polls/components/ShareDialog.tsx` showing the plain link (QR added in US5) and `apps/web/modules/polls/hooks/usePoll.ts` with a 10 s `refetchInterval` paused while the tab is hidden (FR-003, FR-022).
- [ ] T038 [US1] Create the participant UI: `apps/web/modules/polls/views/PollView.tsx`, `components/ResultsGrid.tsx`, `components/AnswerForm.tsx` (name/email, three-state answers, "Edit my answers" when a row is remembered, signed-in users skip the email field), `hooks/useAnswerPoll.ts`. Show "answers closed" for deadline, Finalized and Closed (FR-009, FR-013, FR-017).
- [ ] T039 [US1] Add the remaining US1 translation keys to `packages/i18n/locales/en/common.json` and confirm no hard-coded strings remain in the new components (FR-053).

**Checkpoint**: US1 works end to end and is the MVP.

---

## Phase 4: User Story 2 - Returning participants never create duplicates (P1) — Slice S3

**Goal**: One row per normalised email, including simultaneous saves, invited rows, invited-only refusals and signed-in users.

**Independent Test**: Answer in one browser, answer again from another browser with the same email in different case; exactly one row with the newer answers exists and the new browser is remembered.

### Tests for User Story 2

- [ ] T040 [P] [US2] Integration test `packages/features/polls/tests/PollParticipantRepository.integration-test.ts`: parallel saves with the same email in mixed case yield one row on `data-model.md` `PollParticipant.emailNormalized` (FR-011, SC-002).
- [ ] T041 [P] [US2] Unit tests added to `packages/features/polls/services/PollParticipantService.test.ts`: invited-only refusal with the exact message from FR-012, invited row reuse via the plain link, signed-in account email used, co-organizer email typed by someone else grants participant rights only (US2 scenarios 1–5).

### Implementation for User Story 2

- [ ] T042 [US2] Extend `PollParticipantService.answer()` in `packages/features/polls/services/PollParticipantService.ts`: refuse non-invited emails when `data-model.md` `Poll.access` is `INVITED_ONLY` using the `INVITED_ONLY` code; link `PollParticipant.userId` for signed-in answers; reuse the owner's or an existing co-organizer's row without changing roles; refuse the "email already used on this poll" case for organizer email edits with `EMAIL_TAKEN`.
- [ ] T043 [US2] Add the `invited-only` message and the personal-link-not-found message ("treated as a new visitor") to `common.json` and render them in `apps/web/modules/polls/components/AnswerForm.tsx`.
- [ ] T044 [US2] Handle a personal link whose participant was removed in `apps/web/app/(booking-page-wrapper)/poll/[publicId]/page.tsx`: clear the cookie and show the clear message.

**Checkpoint**: US1 and US2 independently verifiable.

---

## Phase 5: User Story 3 - Finalize a group poll into a booking (P1) — Slice S4

**Goal**: Owner or co-organizer books a time (or a custom time) with an editable attendee list, creating exactly one accepted booking.

**Independent Test**: Finalize a time and confirm one accepted booking in the owner's Bookings list linked to the poll, a "poll finalized" email, and a Finalized poll; a second parallel finalize is refused.

### Tests for User Story 3

- [ ] T045 [P] [US3] Integration test `packages/features/polls/tests/PollFinalizeService.integration-test.ts`: two parallel finalize calls yield one booking and one `POLL_ALREADY_FINALIZED`; booking failure resets status to OPEN (FR-032, R6).
- [ ] T046 [P] [US3] Unit tests `packages/features/polls/services/PollBookingService.test.ts`: hidden event type is created lazily with `hidden: true`, `requiresConfirmation: false`, no price and `metadata.pollId`; booking uses `skipAvailabilityCheck` and `skipEventLimitsCheck`; past time requires `allowPast` (R7, data-model.md "PollTime → Rules").

### Implementation for User Story 3

- [ ] T047 [US3] Implement `packages/features/polls/services/PollBookingService.ts` wrapping `RegularBookingService` (`packages/features/bookings/lib/service/RegularBookingService.ts`) with the lazily created hidden event type, `metadata.pollId`, `WEBAPP` source with the owner as actor (FR-044). Add the module and container.
- [ ] T048 [US3] Implement `packages/features/polls/services/PollFinalizeService.ts`: compare-and-set `OPEN → FINALIZING` through the poll repository, create the booking via `PollBookingService`, then set `FINALIZED`, `data-model.md` `Poll.bookingId` and `Poll.finalizedAt`; compensating reset to `OPEN` on failure; default attendee list = YES and IF_NEED_BE for the chosen time; custom time support; activity `FINALIZED` (depends on T045–T047).
- [ ] T049 [P] [US3] Create `packages/emails/templates/poll-finalized-email.ts` (+ React template) with the booked time and an ICS attachment, sent from `PollFinalizeService` after the booking succeeds (FR-032a).
- [ ] T050 [US3] Filter hidden poll event types out of the owner's event-type listing by `metadata.pollId` in the existing event-type listing repository (path found with `rg` under `packages/features/eventtypes`), with a test; risk from plan.md "Risks and Open Items".
- [ ] T051 [US3] Add `apps/web/app/api/polls/[publicId]/finalize/route.ts` (organizers only; body per contracts/http-api.md; returns `{ bookingUid }`).
- [ ] T052 [US3] Add the organizer-only `PollViewService` branch for conflicts: `packages/features/polls/services/PollConflictService.ts` and `apps/web/app/api/polls/[publicId]/conflicts/route.ts` returning owner-calendar conflicts per time (FR-020).
- [ ] T053 [US3] Create `apps/web/modules/polls/components/FinalizeDialog.tsx` (attendee list with untick and add-extra, "Book this time" and "Book another time", past-time override, conflict badges from the conflicts route) and the minimal `components/ManagementPanel.tsx` shell that hosts it.
- [ ] T054 [US3] Link the booking to the poll in the Bookings list: use `Booking.metadata.pollId`, `Poll.bookingId` and `PollClaim.bookingId` to render a "From poll" link in `apps/web/modules/bookings/views/bookings-view.tsx` (and its item component), behind the flag.
- [ ] T055 [US3] Show the Finalized state and booked time on the poll page, and the "already finalized" message for the losing request, in `apps/web/modules/polls/views/PollView.tsx`.

**Checkpoint**: US1–US3 deliver the full group-poll value.

---

## Phase 6: User Story 4 - Sign-up sheets with limited places (P1) — Slice S5

**Goal**: Claims create bookings immediately and never over-allocate places or per-participant limits, even under bursts.

**Independent Test**: A sheet with 1 place; two simultaneous claims produce exactly one booking, one `BOOKED` claim and one "Full".

### Tests for User Story 4

- [ ] T056 [P] [US4] Integration test `packages/features/polls/tests/PollClaimService.integration-test.ts`: 100 parallel claims on a 1-place time give one booking and one `BOOKED` claim; per-participant limit holds; booking failure leaves no claim; record failure cancels the booking (FR-037, FR-038, SC-005).
- [ ] T057 [P] [US4] Unit tests `packages/features/polls/services/PollClaimService.test.ts`: refusal after deadline, on closed or finalized polls and for past times; cancelled booking frees the place; stale `RESERVED` older than 2 minutes is not active (FR-041, data-model.md "PollClaim → Active claim").
- [ ] T058 [P] [US4] Load script `packages/features/polls/tests/load/claimLaunch.ts`: about 400 claimants over 2 minutes across 20 times with mixed `data-model.md` `Poll.maxPerTime` capacities; asserts p95 < 300 ms and capacity invariants (FR-040, SC-006).

### Implementation for User Story 4

- [ ] T059 [US4] Extend `PollService` validation for sign-up sheets in `packages/features/polls/services/PollService.ts` and `pollSchemas.ts` (`data-model.md` `Poll.maxPerTime` default 1 and `Poll.maxPerParticipant` default 1 apply to `SIGN_UP_SHEET` only; `autoFinalize` rejected).
- [ ] T060 [US4] Add the editor fields for places per time and times per participant (hidden for group polls) in `apps/web/modules/polls/views/PollEditorView.tsx`.
- [ ] T061 [US4] Implement `PrismaPollClaimRepository.ts` methods in `packages/features/polls/repositories/PrismaPollClaimRepository.ts`: `SELECT ... FOR UPDATE` on the time row then the participant row in that fixed order, active-claim counts joining `Booking.status`, insert `RESERVED`, set `BOOKED` with `data-model.md` `PollClaim.bookingId`, delete, stale `RESERVED` sweep, per-time remaining counts (R5).
- [ ] T062 [US4] Implement `packages/features/polls/services/PollClaimService.ts`: reserve → book via `PollBookingService` → confirm; compensations per R5; unclaim cancels through the normal cancellation path with the participant as guest actor (FR-039, FR-044). Add module and container.
- [ ] T063 [US4] Use the async email tasker for claim confirmation side effects, following `agents/rules/patterns-trigger-dev.md` only if the existing booking path already exposes it; otherwise record the measurement result in `specs/001-meeting-polls/research.md` R5 (open risk).
- [ ] T064 [US4] Add `apps/web/app/api/polls/[publicId]/claims/route.ts` (POST) and `claims/[timeId]/route.ts` (DELETE), with the `poll-claim` rate limits from contracts "Rate limits" and typed `TIME_FULL`, `CLAIM_LIMIT_REACHED`, `TIME_IN_PAST` responses.
- [ ] T065 [US4] Extend `PollViewService` in `packages/features/polls/services/PollViewService.ts` with sign-up-sheet remaining-place counts ("2 of 3 left", "Full") using the role-independent aggregate cache (`pollId` key, 5 s TTL) from R9, only for roles allowed aggregates.
- [ ] T066 [US4] Create `apps/web/modules/polls/components/ClaimGrid.tsx`, `hooks/useClaim.ts` and the confirmation screen with the booking details; disable other times at the participant's limit (FR-035, FR-036).

**Checkpoint**: Sign-up sheets work and are load-verified.

---

## Phase 7: User Story 5 - Invite people by email (P2) — Slice S6

**Goal**: Pasted lists become pre-created rows with personal-link emails; share dialog adds a QR code.

**Independent Test**: Paste three addresses plus a duplicate and a malformed line; get three rows, three emails and a skipped report; QR resolves to the plain link.

- [ ] T067 [P] [US5] Tests `packages/features/polls/services/PollInviteParser.test.ts`: one per line, `name,email` CSV, duplicates, malformed lines with reasons, over-limit excess.
- [ ] T068 [US5] Implement `packages/features/polls/services/PollInviteParser.ts` using `normalizeEmail` and the participant limit `data-model.md` `PollInstanceSettings.maxParticipantsPerPoll`.
- [ ] T069 [US5] Implement `PollParticipantService.invite()` in `packages/features/polls/services/PollParticipantService.ts`: pre-create rows with `data-model.md` `PollParticipant.invitedAt`, reuse existing owner or co-organizer rows without role changes, refuse excess over the limit, record `INVITED` activity.
- [ ] T070 [P] [US5] Create the invitation email `packages/emails/templates/poll-invitation-email.ts` (+ React template) including the optional organizer message, escaped (FR-007).
- [ ] T071 [US5] Add `apps/web/app/api/polls/[publicId]/invitations/route.ts` (organizers only; returns `{ invited, skipped }`).
- [ ] T072 [P] [US5] Create `apps/web/modules/polls/components/InviteDialog.tsx` and extend `ShareDialog.tsx` with a printable QR code, using the library chosen in T001 or a server-generated SVG (FR-008).

---

## Phase 8: User Story 6 - Check against my calendar (P2) — Slice S7

**Goal**: A pasted subscription link pre-fills answers through an SSRF-safe, size- and time-limited fetch that never stores the link.

**Independent Test**: A feed with one event overlapping time 2 pre-fills No for time 2 and Yes elsewhere; internal addresses are refused unless allowlisted.

### Tests for User Story 6

- [ ] T073 [P] [US6] Tests `packages/lib/safeFetch/fetchWithSsrfGuard.test.ts`: loopback, private, link-local, metadata, redirect-to-private, DNS-to-private refused; allowlisted host admitted; metadata never allowed; 10 s and 5 MB limits; identical error for blocked and unreachable (FR-026, FR-027, SC-009).
- [ ] T074 [P] [US6] Tests `packages/app-store/ics-feedcalendar/lib/parseIcsBusyTimes.test.ts` plus a regression test confirming `CalendarService` output is unchanged (FR-025).
- [ ] T075 [P] [US6] Tests `packages/features/polls/services/PollCalendarCheckService.test.ts`: overlap pre-fill with `Date.valueOf()` comparisons, non-calendar response returns a 300-character plain-text preview only for permitted fetches, disabled switch, nothing persisted or logged beyond host, status, latency and size.

### Implementation for User Story 6

- [ ] T076 [US6] Implement `packages/lib/safeFetch/fetchWithSsrfGuard.ts` (pinned-IP connect through `undici` or the `node:http`/`node:https` fallback, manual redirects up to 5 hops with per-hop validation, `webcal://` to `https://`, streaming 5 MB cap, 10 s timeout, allowlist of hosts and CIDRs). It imports only `packages/lib`, reusing `isPrivateIP` and the metadata host list from `packages/lib/ssrfProtection.ts` (R10, `agents/rules/architecture-circular-dependencies.md`).
- [ ] T077 [US6] Extract busy-time computation from `packages/app-store/ics-feedcalendar/lib/CalendarService.ts` into `packages/app-store/ics-feedcalendar/lib/parseIcsBusyTimes.ts` and call it from the service; behaviour-preserving (existing tests must pass).
- [ ] T078 [US6] Implement `packages/features/polls/services/PollCalendarCheckService.ts` (fetch → parse → overlap → `CalendarCheckResultDto`; connected-calendar mode for signed-in users, FR-029; sets `data-model.md` `PollParticipant.usedCalendarCheck` only at save time, and logs through `pollLogger`).
- [ ] T079 [US6] Add `apps/web/app/api/polls/[publicId]/calendar-check/route.ts` with `poll-calcheck:{visitor}` and `poll-calcheck:poll:{publicId}` rate limits (5/min and 300/min), the typed errors `ADDRESS_NOT_PERMITTED`, `CALENDAR_UNREADABLE`, `CALENDAR_TOO_LARGE`, `CALENDAR_TIMEOUT`, `CALENDAR_CHECK_DISABLED`.
- [ ] T080 [US6] Create `apps/web/modules/polls/components/CalendarCheckDialog.tsx` (link input, connected-calendars option, review before save, "We couldn't read this as a calendar" with the preview as plain text, hidden when disabled by the admin; FR-028, FR-030).
- [ ] T081 [US6] Implement admin settings in `packages/trpc/server/routers/viewer/polls/admin/getSettings.handler.ts` and `updateSettings.handler.ts` (`authedAdminProcedure`; validate `data-model.md` `PollInstanceSettings.allowedInternalHosts` entries as hostnames or CIDRs and reject metadata addresses) and the admin UI section on the existing flags page under `apps/web/modules/settings/admin/` (FR-049).

---

## Phase 9: User Story 7 - Co-organizers without an account (P2) — Slice S6

**Goal**: Owner or co-organizer promotes a participant; the co-organizer manages via personal link and loses access immediately on removal.

**Independent Test**: Promote, open the personal link in a clean browser and see the management panel (no delete), finalize, then demote and confirm the panel is gone.

- [ ] T082 [P] [US7] Extend `PollAuthorizationService.test.ts` with promotion, demotion, immediate loss of rights, and delete refusal for co-organizers (FR-042, FR-043).
- [ ] T083 [US7] Implement role change and row edit/remove in `PollParticipantService.updateRow()` and `removeRow()` in `packages/features/polls/services/PollParticipantService.ts` using one shared validator for self and organizer edits (FR-014); `data-model.md` `PollParticipant.role` changes only by organizers; record `COORGANIZER_ADDED` and `COORGANIZER_REMOVED`.
- [ ] T084 [P] [US7] Create the co-organizer email `packages/emails/templates/poll-coorganizer-email.ts` (+ React template): "{name} asked you to help organize '{title}'".
- [ ] T085 [US7] Add `apps/web/app/api/polls/[publicId]/participants/[participantId]/route.ts` (PATCH, DELETE).
- [ ] T086 [US7] Extend `ManagementPanel.tsx` to open for owner and co-organizer actors only, with row editing, role toggle, "Co-organizer" badge, and close-on-demotion on the next refetch (FR-043).

---

## Phase 10: User Story 8 - Visibility modes and organizer privacy (P2) — Slice S3 and S6

**Goal**: Hidden and Anonymous polls deliver nothing identifying to participants; organizers can preview each mode instantly.

**Independent Test**: In a Hidden poll, a participant's `GET /api/polls/{publicId}` response contains only their own row and per-time totals.

- [ ] T087 [P] [US8] Extend `PollViewService.test.ts` for HIDDEN and ANONYMOUS projections: no other names, emails, answers or comments; no owner-calendar fields in any non-organizer DTO; strict-schema failure on extra fields (FR-018–FR-020, SC-007).
- [ ] T088 [US8] Implement the HIDDEN and ANONYMOUS projections ("Participant 1…n") in `packages/features/polls/services/PollViewService.ts`.
- [ ] T089 [P] [US8] Create `apps/web/modules/polls/components/ViewAsParticipantToggle.tsx` computing each mode client-side from the organizer DTO, without a reload and without any change to participant-facing DTOs (FR-023).
- [ ] T090 [US8] Add the visibility selector to `PollEditorView.tsx` and ensure `ResultsGrid.tsx` renders only what the DTO variant contains.

---

## Phase 11: User Story 9 - Comments, close, duplicate, delete, export, auto-finalize (P3) — Slice S8

**Goal**: Lifecycle features around a poll.

**Independent Test**: With auto-finalize on and a past deadline, the cron run books the most-Yes time (ties earliest) and notifies the owner.

### Tests for User Story 9

- [ ] T091 [P] [US9] Tests `packages/lib/csv/neutraliseCsvCell.test.ts`: cells starting `=`, `+`, `-`, `@`, tab, CR are prefixed; RFC 4180 quoting (FR-050).
- [ ] T092 [P] [US9] Tests `packages/features/polls/services/PollCronService.test.ts`: deadline close, auto-finalize ranking (YES only, ties earliest), no-Yes closes without booking and tells the owner, sheets close without auto-finalize, reminder sent once, stale `RESERVED` and `FINALIZING` sweeps.
- [ ] T093 [P] [US9] Tests for `PollExportService` and duplicate/delete/time-removal rules in `PollService.test.ts` (copy of settings and times only; co-organizers cannot delete; confirm flag for removed times).

### Implementation for User Story 9

- [ ] T094 [P] [US9] Implement `packages/lib/csv/neutraliseCsvCell.ts` (R16).
- [ ] T095 [US9] Implement `packages/features/polls/services/PollExportService.ts` (one row per participant: name, email, role, answers per time, comment; single pass using `Map`s).
- [ ] T096 [US9] Add `apps/web/app/api/polls/[publicId]/export.csv/route.ts`, `activity/route.ts`, and `close/route.ts` (organizers only; headers per contracts).
- [ ] T097 [US9] Implement `PollService.duplicate()`, `delete()`, `close()` and time-removal handling (`confirmRemovedTimes`, cancel affected claims through the normal path with notification) in `packages/features/polls/services/PollService.ts`; add the `duplicate`, `delete` handlers and the `CONFIRM_TIME_REMOVAL` response to the tRPC router (US9 scenarios 5–6; deleting a poll must not delete a hidden event type that has bookings, R7).
- [ ] T098 [US9] Implement comments: `PollParticipantService.setComment()` (one editable comment per row, `data-model.md` `PollParticipant.comment`; recorded as `COMMENT_ADDED`) and the comment box in `AnswerForm.tsx`.
- [ ] T099 [US9] Implement `packages/features/polls/services/PollCronService.ts` per R12 (deadline close, auto-finalize through `PollFinalizeService`, reminders 24 h before using `data-model.md` `Poll.deadlineReminderSentAt`, stale sweeps) and `apps/web/app/api/cron/polls/route.ts` authenticated with `CRON_API_KEY` like `bookingReminder`.
- [ ] T100 [P] [US9] Create owner emails `packages/emails/templates/poll-deadline-reminder-email.ts` and `poll-auto-finalize-result-email.ts` (+ React templates).
- [ ] T101 [P] [US9] Create `apps/web/modules/polls/components/ActivityLog.tsx` and add close, duplicate, delete, export and time-removal confirmation UI to `PollListView.tsx` and `PollEditorView.tsx`.

---

## Phase 12: User Story 10 - Event type entry point and booking-page link (P3) — Slice S9

**Goal**: Create a poll from an event type and show "Vote on a time →" on the public page.

**Independent Test**: Create a poll from an event type, see the link on the logged-out owner page, close the poll and see it disappear.

- [ ] T102 [P] [US10] Tests for `PollRepository.findLatestOpenLinkAccessibleByEventTypeIds` in `packages/features/polls/repositories/PrismaPollRepository.integration-test.ts`: only `ANYONE_WITH_LINK`, `OPEN`, deadline unset or future; one batched query.
- [ ] T103 [US10] Implement the `prefillFromEventType` tRPC query in `packages/trpc/server/routers/viewer/polls/prefillFromEventType.handler.ts` (duration, location, booking questions, `paidEventTypeNotice`) and use it from `apps/web/app/(use-page-wrapper)/(main-nav)/polls/new/page.tsx` via `?eventTypeId=` (FR-005).
- [ ] T104 [US10] Add the "Create poll from this event type" entry to the event-type menu in `apps/web/modules/event-types/views/event-types-listing-view.tsx`, behind the flag.
- [ ] T105 [US10] Add the optional `PollPublicLinkDto` to the public user page loader and render "Vote on a time →" under the event type, behind the flag; no other poll data crosses into the page (FR-033).
- [ ] T106 [US10] Show the paid-event-type notice in `PollEditorView.tsx` and add the strings to `common.json`.

---

## Phase 13: User Story 11 - Embed and instance administration (P3) — Slice S9

**Goal**: Polls embed with the same privacy rules; admins control the switch and limits.

**Independent Test**: Turn the flag off and all poll pages and `/api/polls/*` return not-found; turn it on and data is intact. Embed snippet renders a working poll.

- [ ] T107 [US11] Verify and wire embed support: apply `WithEmbedSSR` and the embed layout to the poll page, check whether `packages/embeds` needs a registered type (R15), and confirm embed CSP in `apps/web/proxy.ts`.
- [ ] T108 [US11] Enforce `data-model.md` `PollInstanceSettings.maxOpenPollsPerUser` on create ("You can have up to {{count}} open polls.") and `PollInstanceSettings.maxParticipantsPerPoll` on new rows ("poll is full") with tests in `PollService.test.ts` and `PollParticipantService.test.ts`.
- [ ] T109 [P] [US11] Add a Playwright spec `apps/web/playwright/polls.e2e.ts` for the main journeys: group poll answer and finalize, sign-up claim, flag off (run only with the `ready-for-e2e` label).
- [ ] T110 [US11] Add log events and counters for FR-046 and FR-047 (create, finalize, claim, calendar check with host, status, latency, size) in `PollService`, `PollFinalizeService`, `PollClaimService` and `PollCalendarCheckService`, and document the SQL for each metric in `specs/001-meeting-polls/quickstart.md`.

---

## Phase 14: Polish & Cross-Cutting Concerns

- [ ] T111 [P] Add the cross-viewer leak test: scan serialised JSON of every DTO variant for emails, tokens and owner-calendar fields in `packages/features/polls/services/PollViewService.test.ts`, and assert `Cache-Control: private, no-store` and `Vary: Cookie` on all `/api/polls` responses (R9).
- [ ] T112 [P] Audit `rg "tokenHash|raw token|calendar url"` over logs, analytics and email templates to confirm nothing credential-like is logged (FR-052).
- [ ] T113 Run `yarn prisma generate`, `cd packages/trpc && yarn build`, `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/polls packages/lib/safeFetch packages/lib/csv packages/app-store/ics-feedcalendar`, and fix every failure.
- [ ] T114 Check coverage of new code is at least 80% (`agents/rules/testing-coverage-requirements.md`) and add missing unit tests.
- [ ] T115 Execute the quickstart.md manual scenarios 1–11 and the load profile, and record results (and the R5 latency finding) in `specs/001-meeting-polls/research.md`.
- [ ] T116 Verify slice sizes: for each of S1–S9 confirm the diff is under about 500 lines and 10 code files, splitting commits or PRs as needed; create PRs as drafts with conventional-commit titles.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks all stories.
- **US1 (3)** is the MVP and needed by every later story (it creates polls, rows and the poll page).
- **US2 (4)** extends US1 participant logic; **US8 (10)** extends US1 view logic.
- **US3 (5)** needs US1. **US4 (6)** needs US1 and T047 (`PollBookingService`) from US3.
- **US5, US7** need US1 (and share `PollParticipantService` with US2: do them in order to avoid same-file conflicts).
- **US6 (8)** needs only Foundational plus US1's answer UI for the dialog; `fetchWithSsrfGuard` and the ICS extraction can start right after Phase 2.
- **US9 (11)** needs US3 (auto-finalize) and US4 (claim sweeps). **US10, US11** need US1; US10 benefits from US3's hidden event type filtering (T050).
- **Polish (14)** after the desired stories.

### Within Each Story

Tests first (they must fail), then services, then routes/tRPC, then UI. Tasks touching `PollParticipantService.ts`, `PollViewService.ts`, `PollService.ts`, `common.json` or `ManagementPanel.tsx` are not marked [P] against each other.

### Parallel Opportunities

- Phase 2: T005–T010, T011–T015, T018, T021–T023 in parallel after T003/T004.
- US6 backend (T073–T077) can run in parallel with US3 and US4 once Phase 2 is done.
- Emails (T030, T049, T070, T084, T100) are independent files.
- Test tasks within a story are all [P].

## Parallel Example: User Story 4

```bash
Task: "Integration test in packages/features/polls/tests/PollClaimService.integration-test.ts"   # T056
Task: "Unit tests in packages/features/polls/services/PollClaimService.test.ts"                # T057
Task: "Load script in packages/features/polls/tests/load/claimLaunch.ts"                       # T058
```

## Implementation Strategy

### MVP First

1. Phases 1–2 (S1), then Phase 3 (US1, S2+S3). Validate US1 independently and stop.
2. Add US2 and US3 (all P1 group-poll value), then US4 (sign-up sheets and the load test).

### Incremental Delivery

Then P2 stories (US5, US6, US7, US8), then P3 (US9, US10, US11), then Polish. Each slice merges behind the `meeting-polls` flag, so partial delivery is harmless.

### Notes

- Items needing human approval (schema, dependencies, multi-package change) are listed in plan.md "Complexity Tracking" and must be flagged in the relevant PRs.
- Never edit `*.generated.ts` files; never expose `credential.key`.
