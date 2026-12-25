---

description: "Task list for Meeting Polls"
---

# Tasks: Meeting Polls

**Input**: Design documents from `/specs/001-meeting-polls/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (decisions R1–R16, findings F1–F17), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The specification's success criteria (SC-005 to SC-009) name load, concurrency and access tests, the plan lists tests that decide release, and the repository requires 80% coverage of new code. Write each story's tests first and see them fail.

**Organization**: One phase per user story, in priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Different files, and no dependency on an unfinished task in the same group
- **[Story]**: The user story the task serves
- A field written as "data-model.md `Entity.field`" takes its constraints from that row of [data-model.md](./data-model.md). They are not repeated here.

## Rules for every task

- Prisma and SQL only in `packages/features/polls/repositories/`, with `select`. Services receive repositories through `moduleLoader` and throw `ErrorWithCode`. No `features → trpc` import, no `as any`.
- Each new service or repository also gets its module in `packages/features/polls/di/`, and a container if a handler or the cron calls it. These are part of the task that creates the class.
- tRPC handlers follow the "Rules for every procedure" in [trpc-api.md](./contracts/trpc-api.md). They parse input, resolve the viewer and call one service.
- Unit tests are `*.test.ts` beside the source. Tests that need PostgreSQL are `*.integration-test.ts`.
- Each story has one task for its texts in `common.json`, so that UI tasks do not collide in that file. Add missing keys as they come up.
- Nothing personal in logs: no links, codes, calendar addresses or participant emails (FR-076).

## Decisions made while generating tasks

| Decision | Reason |
|----------|--------|
| The booking core (plan step 2) is in US3, not in the foundation | US1 and US2 do not need it. US4 therefore depends on US3. |
| Hidden attendees (plan step 5) are in US6, after finalizing | Until T133, the server refuses `HIDDEN`, `ANONYMOUS` and `INVITED`, so no poll can need the protection earlier. The plan's rule that these polls wait for step 5 still holds. |
| In US1 alone, any save that would need a code is refused without changing anything | The code step arrives in US2. This keeps US1 safe to test by itself. |
| Sign-up sheets are refused until T099 | Nobody could claim a time before that. |
| Links, codes, cookies and rate-limit keys are hashed with HMAC-SHA256 keyed with `NEXTAUTH_SECRET` | The design asks for keyed hashes without naming the key. This secret exists on every install. Changing it ends open codes, links and recognitions. |
| SC-011 has no task | It is measured during the beta. |
| Organizer row corrections are in US5, export and duplicate in US1 | They match the story that first tests them. |
| Schema approval is requested in the first pull request | Repository rules say to ask first, and nobody was available. |

---

## Phase 1: Setup

**Purpose**: The empty slice and its shared names

- [X] T001 Create DI tokens in `packages/features/polls/di/tokens.ts` and spread them into `packages/features/di/tokens.ts`
- [X] T002 [P] Add `meeting-polls` to `packages/features/flags/config.ts`, and to every exhaustive map of flags that the type check then reports
- [X] T003 [P] Create `packages/lib/dto/PollDto.ts`: string-literal unions for the enums in data-model.md, and separate Zod schemas and types for `PollView` (one variant per visibility) and `OrganizerPollView`, exactly as in the "Views" section of `contracts/trpc-api.md`
- [X] T004 [P] Add the poll error codes from the "Errors" section of `contracts/trpc-api.md` to `packages/lib/errorCodes.ts`, and their HTTP status to `packages/lib/server/getServerErrorFromUnknown.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, viewer resolution, projection, rate limits and the API shell

**⚠️ CRITICAL**: No user story can start before this phase is complete

### Schema

- [X] T005 Add the enums, `Poll` and `PollTime` with their indexes to `packages/prisma/schema.prisma`, per the data-model.md fields `Poll.id`, `Poll.uid`, `Poll.ownerId`, `Poll.eventTypeId`, `Poll.linkBookings`, `Poll.requireVerification`, `Poll.title`, `Poll.description`, `Poll.duration`, `Poll.location`, `Poll.bookingFields`, `Poll.type`, `Poll.visibility`, `Poll.access`, `Poll.opensAt`, `Poll.deadline`, `Poll.deadlineSetAt`, `Poll.reminderSentFor`, `Poll.autoFinalize`, `Poll.autoFinalizeAttempts`, `Poll.autoFinalizeNextAt`, `Poll.placesPerTime`, `Poll.timesPerParticipant`, `Poll.showOnBookingPage`, `Poll.status`, `Poll.closeReason`, `Poll.finalBookingId`, `Poll.finalStart`, `Poll.finalEnd`, `Poll.finalizedAt`, `Poll.createdAt`, `Poll.updatedAt`, `PollTime.id`, `PollTime.uid`, `PollTime.pollId`, `PollTime.startTime`, `PollTime.endTime`
- [X] T006 Add `PollParticipant`, `PollAnswer` and `PollClaim` to `packages/prisma/schema.prisma`, per the data-model.md fields `PollParticipant.id`, `PollParticipant.uid`, `PollParticipant.pollId`, `PollParticipant.name`, `PollParticipant.email`, `PollParticipant.userId`, `PollParticipant.role`, `PollParticipant.emailConfirmedAt`, `PollParticipant.anonymousNumber`, `PollParticipant.comment`, `PollParticipant.timeZone`, `PollParticipant.locale`, `PollParticipant.respondedAt`, `PollParticipant.usedCalendarCheck`, `PollParticipant.invitationState`, `PollParticipant.invitationMessage`, `PollParticipant.invitedAt`, `PollParticipant.finalizedNoticeState`, `PollParticipant.sendLeaseUntil`, `PollParticipant.sendAttempts`, `PollParticipant.version`, `PollAnswer.id`, `PollAnswer.participantId`, `PollAnswer.timeId`, `PollAnswer.value`, `PollClaim.id`, `PollClaim.participantId`, `PollClaim.timeId`, `PollClaim.bookingId`, `PollClaim.createdAt`, `PollClaim.followUpStatus`, `PollClaim.followUpLeaseUntil`, `PollClaim.followUpAttempts`, `PollClaim.calendarDoneAt`, `PollClaim.emailsDoneAt`, `PollClaim.webhooksDoneAt`
- [X] T007 Add `PollRecognition`, `PollPersonalLink` and `PollEmailConfirmation` to `packages/prisma/schema.prisma`, per the data-model.md fields `PollRecognition.id`, `PollRecognition.participantId`, `PollRecognition.browserHash`, `PollRecognition.confirmed`, `PollRecognition.createdAt`, `PollRecognition.expiresAt`, `PollPersonalLink.id`, `PollPersonalLink.participantId`, `PollPersonalLink.tokenHash`, `PollPersonalLink.createdAt`, `PollPersonalLink.revokedAt`, `PollEmailConfirmation.id`, `PollEmailConfirmation.pollId`, `PollEmailConfirmation.browserHash`, `PollEmailConfirmation.email`, `PollEmailConfirmation.purpose`, `PollEmailConfirmation.participantId`, `PollEmailConfirmation.codeHash`, `PollEmailConfirmation.heldPayload`, `PollEmailConfirmation.attempts`, `PollEmailConfirmation.expiresAt`, `PollEmailConfirmation.consumedAt`
- [X] T008 Add `PollActivity`, `PollInstanceSettings`, `PollRateLimit`, `PollMetric`, `attendeesHidden` and the back-relations to `packages/prisma/schema.prisma`, per the data-model.md fields `PollActivity.id`, `PollActivity.pollId`, `PollActivity.type`, `PollActivity.actorType`, `PollActivity.actorName`, `PollActivity.actorParticipantId`, `PollActivity.subjectName`, `PollActivity.subjectParticipantId`, `PollActivity.details`, `PollActivity.createdAt`, `PollInstanceSettings.id`, `PollInstanceSettings.maxOpenPollsPerUser`, `PollInstanceSettings.maxParticipantsPerPoll`, `PollInstanceSettings.calendarCheckEnabled`, `PollInstanceSettings.approvedCalendarHosts`, `PollInstanceSettings.lastTickAt`, `PollInstanceSettings.updatedById`, `PollInstanceSettings.updatedAt`, `PollRateLimit.key`, `PollRateLimit.windowStart`, `PollRateLimit.count`, `PollRateLimit.expiresAt`, `PollMetric.metric`, `PollMetric.bucketStart`, `PollMetric.count`, `PollMetric.sum`, `Booking.attendeesHidden`
- [X] T009 Generate the migration `add_meeting_polls` and a separate `seed_meeting_polls_feature` under `packages/prisma/migrations/`. The seed inserts the flag as `OPERATIONAL` and **disabled**, with `ON CONFLICT DO NOTHING`. Then run `yarn prisma generate`

### Tests for the foundation

- [X] T010 [P] Unit tests for every row of the computed-state table in data-model.md, including exact opening and deadline instants, in `packages/features/polls/lib/pollState.test.ts`
- [X] T011 [P] Unit tests for the view table in `contracts/trpc-api.md` for owner, co-organizer, participant and visitor in all three visibilities, and for `surface: "embed"`, in `packages/features/polls/lib/projection.test.ts`. Assert exact key sets, so that a new field fails the test
- [X] T012 [P] Integration tests for simultaneous increments, window change, and refusal when the store fails, in `packages/features/polls/services/PollRateLimitService.integration-test.ts`
- [X] T013 [P] Unit tests for viewer resolution in `packages/features/polls/services/PollAccessService.test.ts`: unverified account email, unconfirmed recognition of a co-organizer row, embed surface, locked owner, expired recognition, ids from another poll
- [X] T014 [P] Unit tests for matching, foreign, missing and `null` origins in `packages/trpc/server/middlewares/sameOriginMiddleware.test.ts`

### Implementation

- [X] T015 [P] Create `packages/features/polls/lib/secrets.ts`: 256-bit tokens, public uids, six-digit codes, and an HMAC-SHA256 hash keyed with `NEXTAUTH_SECRET` and a purpose prefix. Include tests
- [X] T016 [P] Create `packages/features/polls/lib/email.ts` to trim, lower-case and validate addresses, per data-model.md `PollParticipant.email`. Include tests
- [X] T017 [P] Create `packages/features/polls/lib/pollState.ts`: computed state and allowed actions, per data-model.md "States" (FR-044)
- [X] T018 Create `packages/features/polls/lib/projection.ts` as a pure function usable in the browser. It builds each view from an explicit field list, sorts anonymous rows by data-model.md `PollParticipant.anonymousNumber`, and reduces the location to what the booking page shows before booking (FR-029 to FR-033; depends on T003, T017)
- [X] T019 [P] Create `packages/features/polls/repositories/PrismaPollRepository.ts` and `PrismaPollTimeRepository.ts`: lookup by uid excluding locked owners, time lookup always together with the poll id, create, update, count of open polls, and the per-user advisory lock (R16)
- [X] T020 [P] Create `packages/features/polls/repositories/PrismaPollParticipantRepository.ts`: lookup by poll id with uid or address, create with an unused random number per data-model.md `PollParticipant.anonymousNumber`, conditional update on `PollParticipant.version`, count, and row lock on the poll
- [X] T021 [P] Create `packages/features/polls/repositories/PrismaPollRecognitionRepository.ts` and `PrismaPollPersonalLinkRepository.ts`: one recognition per browser and poll, revocation by participant, and lookup of unrevoked links by hash
- [X] T022 [P] Create `PrismaPollInstanceSettingsRepository.ts`, `PrismaPollRateLimitRepository.ts` (one atomic upsert), `PrismaPollActivityRepository.ts` and `PrismaPollMetricRepository.ts` in `packages/features/polls/repositories/`
- [X] T023 Create `packages/features/polls/services/PollSettingsService.ts`: the feature check through the cached flag repository, and instance settings with the defaults of data-model.md when no row exists (R16; depends on T022)
- [X] T024 Create `packages/features/polls/services/PollRateLimitService.ts` with the full table in R9 as typed actions. It refuses when the check itself fails (FR-043; depends on T015, T022)
- [X] T025 Create `packages/features/polls/services/PollRecognitionService.ts`: read and issue the browser cookie with the attributes in R6, recognise a browser as confirmed or unconfirmed per data-model.md `PollRecognition.expiresAt`, issue, replace and revoke personal links (FR-024 to FR-026; depends on T015, T021)
- [X] T026 Create `packages/features/polls/services/PollAccessService.ts`: resolve `owner`, `coOrganizer`, `participant` or `visitor` from session and cookie on every request, with `requireOrganizer` and `requireOwner` (FR-010, FR-013, FR-014, FR-020; depends on T019, T020, T025)
- [X] T027 [P] Create `packages/trpc/server/middlewares/sameOriginMiddleware.ts` (FR-016, R8)
- [X] T028 Create `packages/trpc/server/routers/viewer/polls/procedures.ts`: a base procedure with feature switch, on-demand session (F17), client address and `Cache-Control: private, no-store`, and a mutation procedure that adds T027 (FR-035, FR-072; depends on T023, T026, T027)
- [X] T029 Create an empty `packages/trpc/server/routers/viewer/polls/_router.ts` and register it in `packages/trpc/server/routers/viewer/_router.tsx`, in `ENDPOINTS` of `packages/trpc/react/shared.ts`, and in the new `apps/web/pages/api/trpc/polls/[trpc].ts` (depends on T028)
- [X] T030 [P] Add the headers from R8 for `/poll/:uid` and `/poll/:uid/embed` to `apps/web/next.config.ts`, and check that rewrites and `apps/web/proxy.ts` leave these routes to the app (FR-067)
- [X] T031 [P] Create the Playwright fixture `apps/web/playwright/fixtures/polls.ts`: turn on the flag, create polls and rows, read emailed links and codes, and call the cron route. Register it in `apps/web/playwright/lib/fixtures.ts`

**Checkpoint**: The API answers `NOT_FOUND` with the flag off. No visible change.

---

## Phase 3: User Story 1 - Create a poll and collect answers (Priority: P1) 🎯 MVP, part 1

**Goal**: A user proposes times and shares a link. People answer without an account.

**Independent Test**: Create a poll with five times, open its link in a private window, save answers, and see them in the organizer's results.

### Tests for User Story 1 ⚠️

- [X] T032 [P] [US1] Unit tests in `packages/features/polls/services/PollService.test.ts`: field limits, times per type, prefill and its notices, foreign event type, type change after an answer, confirmation before answers are deleted, duplicate without answers, owner-only delete
- [X] T033 [P] [US1] Unit tests in `packages/features/polls/services/PollParticipantService.test.ts`: new row, edit, stale version, state refusals by direct call, time from another poll, `role` in the input without effect, and no change when the address already has a row
- [X] T034 [P] [US1] Integration tests in `packages/features/polls/services/pollLimits.integration-test.ts`: simultaneous saves with one address give one row, and simultaneous creates and saves never exceed the open-poll and participant limits
- [X] T035 [P] [US1] Unit tests for quoting, line breaks and formula characters in `packages/features/polls/lib/csv.test.ts`
- [X] T036 [P] [US1] End-to-end test of quickstart scenario 1 in `apps/web/playwright/poll-create-answer.e2e.ts`, including a deadline that passes while the page is open

### Implementation for User Story 1

- [X] T037 [P] [US1] Create `packages/features/polls/repositories/PrismaPollAnswerRepository.ts`: replace a row's answers in a transaction, per data-model.md `PollAnswer.participantId`, `PollAnswer.timeId` and `PollAnswer.value`, and totals per time grouped in SQL
- [X] T038 [P] [US1] Create `packages/features/polls/lib/csv.ts` per the "CSV export" section of `contracts/trpc-api.md` (FR-008)
- [X] T039 [US1] Create `packages/features/polls/services/PollService.ts` with `prefillFromEventType`, `availability`, `create` and `list`. Validate against data-model.md `Poll.title`, `Poll.description`, `Poll.duration`, `Poll.location`, `Poll.bookingFields`, `Poll.opensAt`, `Poll.deadline`, `Poll.placesPerTime`, `Poll.timesPerParticipant`, `Poll.autoFinalize`, `Poll.showOnBookingPage`, `PollTime.startTime` and `PollTime.endTime`. Copy source rules into `Poll.linkBookings` and `Poll.requireVerification` (R14). Hold the open-poll limit under the advisory lock. For now refuse `HIDDEN`, `ANONYMOUS`, `INVITED` and `SIGN_UP` (FR-001 to FR-005; depends on T019, T023)
- [X] T040 [US1] Add `update`, `close`, `duplicate`, `export` and `delete` to `packages/features/polls/services/PollService.ts`. Keep data-model.md `Poll.type` fixed after answers or claims. Refuse changes to times with claims. Reset `Poll.deadlineSetAt`, `Poll.autoFinalizeAttempts` and `Poll.autoFinalizeNextAt` when the deadline changes, and re-check the open-poll limit when it is extended (FR-006 to FR-008; depends on T039, T038)
- [X] T041 [P] [US1] Add the "Personal link" email in `packages/emails/templates/poll-personal-link-email.ts` and `packages/emails/src/templates/PollPersonalLinkEmail.tsx`, with a new `packages/emails/poll-email-service.ts` for sending. Escape user text and remove line breaks from header names. Include tests (FR-040, FR-042)
- [X] T042 [US1] Create `packages/features/polls/services/PollParticipantService.ts` with `saveAnswers` and `saveComment`. Cover the rows "recognised" and "new address" of the table "When `saveAnswers` and `claim` need a code"; refuse every other case unchanged. Validate data-model.md `PollParticipant.name` and `PollParticipant.comment`. Set `PollParticipant.userId` only from the session. Hold the participant limit under the poll row lock. Issue and email the personal link (FR-011, FR-017, FR-018, FR-028, FR-041; depends on T037, T041, T025)
- [X] T043 [US1] Record activity, the `created`, `created_from_event_type`, `participants` and `participants_calendar_check` metrics, and creation and refusal logs in `PollService.ts` and `PollParticipantService.ts` in `packages/features/polls/services/`. Metrics are written outside the main transaction (FR-075 to FR-077; depends on T040, T042)
- [X] T044 [US1] Add `list`, `prefillFromEventType`, `availability` and `create` as `*.schema.ts` and `*.handler.ts` in `packages/trpc/server/routers/viewer/polls/`, and register them in `_router.ts` (depends on T039)
- [X] T045 [US1] Add `get`, `saveAnswers` and `saveComment` in `packages/trpc/server/routers/viewer/polls/` and register them. `get` returns only the output of T018 (depends on T042)
- [X] T046 [US1] Add `getForOrganizer`, `update`, `close`, `duplicate`, `export` and `delete` in `packages/trpc/server/routers/viewer/polls/` and register them (depends on T040)
- [X] T047 [US1] Add the US1 texts, including "If need be" and all error keys, to `packages/i18n/locales/en/common.json` (FR-078)
- [X] T048 [US1] Create the form `apps/web/modules/polls/views/poll-create-view.tsx` with `apps/web/modules/polls/components/PollTimePicker.tsx` on top of `apps/web/modules/calendars/weeklyview/components/Calendar.tsx`, marking times outside availability. Add the page `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/new/page.tsx` with its permission check (FR-004, SC-001; depends on T044, T047)
- [X] T049 [US1] Create `apps/web/modules/polls/views/polls-listing-view.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx`. Add the Polls entry to `apps/web/modules/shell/navigation/Navigation.tsx` and to the tabs in `apps/web/modules/bookings/hooks/useBookingStatusTab.ts` and `apps/web/modules/bookings/views/bookings-view.tsx`, only while the feature is on (depends on T044, T047)
- [X] T050 [US1] Add "Create poll from this event type" for personal event types to `apps/web/modules/event-types/views/event-types-listing-view.tsx` (depends on T048)
- [X] T051 [US1] Create `apps/web/modules/polls/views/poll-view.tsx`, `apps/web/modules/polls/components/PollAnswerForm.tsx`, `apps/web/modules/polls/components/PollResults.tsx` and `apps/web/modules/polls/hooks/usePoll.ts` per "Participant view" in `contracts/pages-and-emails.md`, with the time zone switcher. Add `apps/web/app/(booking-page-wrapper)/poll/[uid]/page.tsx`, which renders no participant data (FR-009, FR-078, SC-002; depends on T045, T047)
- [X] T052 [US1] Create `apps/web/modules/polls/components/OrganizerPanel.tsx` and `apps/web/modules/polls/components/PollSettingsForm.tsx`: results with emails, copy link, edit with warnings, close, duplicate, export and delete. Show the panel in `poll-view.tsx` for organizers (depends on T051, T046)

**Checkpoint**: US1 works on an instance with the flag on. A returning person in a new browser is refused safely.

---

## Phase 4: User Story 2 - Come back without creating a duplicate (Priority: P1) 🎯 MVP, part 2

**Goal**: A returning person proves their address with a code or link, and their answers go onto the existing row.

**Independent Test**: Answer in one browser, then use the same address in other letter case in another. Nothing changes before the code. Afterwards there is one row with the new answers.

### Tests for User Story 2 ⚠️

- [X] T053 [P] [US2] Integration tests in `packages/features/polls/services/PollConfirmationService.integration-test.ts`: wrong, expired, used, foreign-browser and foreign-poll codes, the sixth attempt, the same code submitted twice at once, held answers applied once, and `role` in held data without effect
- [X] T054 [P] [US2] Unit tests in `packages/features/polls/services/PollRecognitionService.test.ts`: a link confirms the address, unconfirmed browsers lose access on first confirmation, replaced links fail like unknown ones, and an email change revokes links and recognition
- [X] T055 [P] [US2] End-to-end test of quickstart scenario 2 in `apps/web/playwright/poll-return.e2e.ts`, including that the fragment is gone before any request and never sent to the server

### Implementation for User Story 2

- [X] T056 [P] [US2] Create `packages/features/polls/repositories/PrismaPollEmailConfirmationRepository.ts`: replace the open request, count an attempt, and consume in one conditional update, per data-model.md `PollEmailConfirmation.attempts`, `PollEmailConfirmation.expiresAt` and `PollEmailConfirmation.consumedAt`
- [X] T057 [P] [US2] Add the "Code" email in `packages/emails/templates/poll-code-email.ts` and `packages/emails/src/templates/PollCodeEmail.tsx`, and its sender in `packages/emails/poll-email-service.ts`
- [X] T058 [US2] Create `packages/features/polls/services/PollConfirmationService.ts` with `request` and `confirm` for each data-model.md `PollEmailConfirmation.purpose`. Hold only the fields allowed in `PollEmailConfirmation.heldPayload`, and store only `PollEmailConfirmation.codeHash` (FR-019 to FR-021; depends on T056, T057, T024)
- [X] T059 [US2] Add `openPersonalLink` to `packages/features/polls/services/PollRecognitionService.ts`. It sets data-model.md `PollParticipant.emailConfirmedAt` and ends unconfirmed recognitions of the row (FR-025, FR-026)
- [X] T060 [US2] Extend `saveAnswers` in `packages/features/polls/services/PollParticipantService.ts` to return `CODE_REQUIRED` for an address with a row and for required verification, and to apply held answers after the code. Add `changeMyEmail`, which takes effect only once the new address is confirmed and refuses an address already on the poll (FR-019, FR-027; depends on T058, T059)
- [X] T061 [US2] Add `openPersonalLink`, `requestCode`, `confirmCode` and `changeMyEmail` in `packages/trpc/server/routers/viewer/polls/` and register them (depends on T060)
- [X] T062 [US2] Add the US2 texts to `packages/i18n/locales/en/common.json`
- [X] T063 [US2] Create `apps/web/modules/polls/components/PollCodeStep.tsx`, which keeps entered answers on screen and offers a new code, and use it in `PollAnswerForm.tsx`. Add "Change my email" for the own row (depends on T061, T062)
- [X] T064 [US2] Create `apps/web/modules/polls/hooks/usePersonalLink.ts`: remove `#k=` with `history.replaceState` before any other request, then exchange the token, then load the poll. Use it in `apps/web/modules/polls/views/poll-view.tsx` (FR-026; depends on T061)

**Checkpoint**: The MVP is complete. One row per person, and no takeover by typing an address.

---

## Phase 5: User Story 3 - Book the winning time (Priority: P1)

**Goal**: An organizer, or the deadline, turns a time into exactly one normal booking.

**Independent Test**: Finalize a poll with three answered rows. Verify one accepted booking, the attendees, the emails and the finalized state.

### Tests for User Story 3 ⚠️

- [X] T065 [US3] Before changing booking code, run `TZ=UTC yarn vitest run packages/features/bookings` and record the result in the pull request. Add `packages/features/bookings/lib/handleNewBooking/test/trusted-booking.test.ts`: overrides, bypassed and kept checks per `contracts/booking-integration.md`, a throwing guard that leaves no booking and calls no integration, a blocked attendee, and the `id: 0` result
- [X] T066 [P] [US3] Test in `apps/web/test/lib/poll-trusted-booking.test.ts` that `trustedBooking` in the body of `POST /api/book/event` has no effect (FR-048)
- [X] T067 [P] [US3] Tests in `packages/prisma/extensions/booking-idempotency-key.test.ts`: a supplied key is kept, a generated key is unchanged, and the existing caller in `packages/features/bookings/repositories/BookingRepository.ts` that already passes a key behaves as before (R2)
- [X] T068 [P] [US3] Unit tests for ties, past times and no Yes answers in `packages/features/polls/lib/winner.test.ts`
- [X] T069 [P] [US3] Integration tests in `packages/features/polls/services/PollFinalizeService.integration-test.ts`: simultaneous manual and automatic finalizing give one booking, a failed booking leaves the poll unchanged, attendees from another poll are refused, and rescheduling moves the poll's link
- [X] T070 [P] [US3] Integration tests in `packages/features/polls/services/PollScheduledWorkService.integration-test.ts`: two runners at once, moved and removed deadlines, a deadline set less than 24 hours ahead, exhausted retries, a slow step that hits the time budget, and the feature switched off
- [X] T071 [P] [US3] End-to-end test of quickstart scenario 3 in `apps/web/playwright/poll-finalize.e2e.ts`

### Booking core

These tasks change code that every booking uses. Without `trustedBooking`, nothing may change.

- [X] T072 [US3] Add `TrustedBookingContext` to `packages/features/bookings/lib/dto/types.d.ts`, and optional `pollUid` and `attendeesHidden` to `packages/types/Calendar.d.ts`
- [X] T073 [P] [US3] Keep a supplied key in `packages/prisma/extensions/booking-idempotency-key.ts`
- [X] T074 [US3] In `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, run the persistence guard inside the existing transaction and store data-model.md `Booking.attendeesHidden`. On reschedule, move data-model.md `PollClaim.bookingId`, `Poll.finalBookingId` and `Booking.attendeesHidden` to the new booking through a repository (R2, R3; depends on T072)
- [X] T075 [US3] In `packages/features/bookings/lib/service/RegularBookingService.ts`, load the owner by id, apply the overrides once after the event type is loaded, use the trusted attendees, and pass `pollUid` to webhooks (R1; depends on T074, T073)
- [X] T076 [US3] Allow only the owner and calendar sync to reschedule a poll booking in `RegularBookingService.ts`. Refuse it in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`. Hide the action for poll bookings without an event type in `apps/web/modules/bookings/views/bookings-single-view.tsx` and the Bookings list (R3; depends on T075)
- [X] T077 [US3] Add the server-only `ignoreEventTypeCancellationRules` and `pollUid` in the webhook payload to `packages/features/bookings/lib/handleCancelBooking.ts`. Ensure no HTTP caller can set it, and test that (FR-070)

### Finalizing

- [X] T078 [P] [US3] Create `packages/features/polls/lib/winner.ts` (FR-050)
- [X] T079 [P] [US3] Create `packages/features/polls/services/PollConflictService.ts`: conflicts per time through `packages/features/calendars/lib/CalendarManager.ts`, with a sorted sweep, titles where available (F16), and `UNKNOWN` when any calendar cannot be read. Never cached. Include tests (FR-034)
- [X] T080 [P] [US3] Add optional `pollUid` to `BookingAuditContextSchema` in `packages/features/booking-audit/lib/dto/types.ts`, and create `packages/features/polls/services/PollBookingAuditService.ts` with the actor table in `contracts/booking-integration.md`, writing through the audit repositories rather than the queue. Include tests (FR-074, R12)
- [X] T081 [US3] Create `packages/features/polls/services/PollBookingService.ts`, the only builder of `TrustedBookingContext`. Check every attendee against blocking rules first, and report a result without a stored booking as `poll_email_not_allowed` (FR-047, FR-048, F3; depends on T075)
- [X] T082 [US3] Create `packages/features/polls/services/PollFinalizeService.ts` with `prepare`, `finalize` and `autoFinalize`. The guard locks the poll, checks its state, and sets data-model.md `Poll.status`, `Poll.finalBookingId`, `Poll.finalStart`, `Poll.finalEnd` and `Poll.finalizedAt` with the booking. Handle blocked attendees and missing answers as in `contracts/booking-integration.md`. Record activity, the `finalized` metric and history (FR-045 to FR-050; depends on T081, T078, T080)
- [X] T083 [US3] Fill `finalized` in `packages/features/polls/lib/projection.ts` and its repository query from the current booking, falling back to the stored times. The booking link goes to organizers only (FR-051; depends on T082)
- [X] T084 [US3] Add the "Poll finalized", "Deadline reminder" and "Auto-finalize result" emails in `packages/emails/templates/poll-{finalized,deadline-reminder,auto-finalize-result}-email.ts` with matching components in `packages/emails/src/templates/`, and their senders in `packages/emails/poll-email-service.ts`. The calendar file has no location, link or attendees (FR-040, R15)
- [X] T085 [US3] Create `packages/features/polls/services/PollScheduledWorkService.ts` with `tick()`: feature check, time budget, isolated steps, and leases. Steps: auto-finalize with retries per data-model.md `Poll.autoFinalizeAttempts`, closing with `Poll.closeReason`, reminders per `Poll.reminderSentFor`, finalized notices per `PollParticipant.finalizedNoticeState` with `PollParticipant.sendLeaseUntil` and `PollParticipant.sendAttempts`, and removal of expired codes and rate-limit rows. Set `PollInstanceSettings.lastTickAt` (R5; depends on T082, T084)
- [X] T086 [US3] Call `tick()` after the task queue in `packages/features/tasker/api/cron.ts`, so that neither can fail the other (depends on T085)
- [X] T087 [US3] Add `conflicts`, `prepareFinalize` and `finalize` in `packages/trpc/server/routers/viewer/polls/` and register them (depends on T082, T079)
- [X] T088 [US3] Add the US3 texts to `packages/i18n/locales/en/common.json`
- [X] T089 [US3] Create `apps/web/modules/polls/components/FinalizeDialog.tsx` for "Book this time" and "Book another time", with preselection, extra people, unanswered questions and errors that name the person (FR-046, SC-004; depends on T087, T088)
- [X] T090 [US3] Show conflicts, unknown conflicts, auto-finalize and the finalized state in `apps/web/modules/polls/components/OrganizerPanel.tsx`, and the booked time in `poll-view.tsx` (depends on T089, T083)
- [X] T091 [US3] Link a finalized poll and its booking in the owner's Bookings list both ways, in `packages/trpc/server/routers/viewer/bookings/get.handler.ts`, `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` and `OrganizerPanel.tsx` (FR-071)
- [X] T092 [US3] Run the unmodified tests in `packages/features/bookings` again and compare with T065

**Checkpoint**: All P1 stories work for polls where everyone sees everything.

---

## Phase 6: User Story 4 - Claim a time on a sign-up sheet (Priority: P2)

**Goal**: Many people claim slots at once. Each gets a booking immediately, and no slot is given out twice.

**Independent Test**: Many people claim the same few times at once. Bookings never exceed the places offered.

### Tests for User Story 4 ⚠️

- [X] T093 [P] [US4] Integration tests in `packages/features/polls/services/PollClaimService.integration-test.ts`: 50 claims for one place, 10 claims by one person, several people at one time, before opening, over a lowered limit, a repeated claim, a claim racing with close, a crash between booking and claim, and a cancelled booking that frees its place once
- [X] T094 [P] [US4] Integration tests in `packages/features/polls/services/PollClaimFollowUpService.integration-test.ts`: two runners, retry after each stage, cancellation before and during calendar creation, and exhausted attempts
- [X] T095 [P] [US4] End-to-end test of quickstart scenario 4 in `apps/web/playwright/poll-sign-up-sheet.e2e.ts`

### Implementation for User Story 4

- [X] T096 [P] [US4] Create `packages/features/polls/repositories/PrismaPollClaimRepository.ts`: row locks in the order of R2, counts of claims whose booking is accepted, replacement of an inactive claim, and leases per data-model.md `PollClaim.followUpStatus`, `PollClaim.followUpLeaseUntil` and `PollClaim.followUpAttempts`
- [X] T097 [US4] Return early from `packages/features/bookings/lib/service/RegularBookingService.ts` once the booking is stored when `deferIntegrations` is set (R4)
- [X] T098 [US4] In `packages/features/bookings/lib/handleConfirmation.ts`, leave cancelled bookings unchanged and let the caller skip and record stages. In `packages/features/CalendarEventBuilder.ts`, let `fromBooking` accept overrides without an event type and carry `pollUid` and `attendeesHidden`. Add tests, with existing callers unchanged (F5, F6)
- [X] T099 [US4] Create `packages/features/polls/services/PollClaimService.ts` with `claim`, `unclaim` and `release`. Do a cheap check first, then the locked check in the guard against data-model.md `Poll.placesPerTime` and `Poll.timesPerParticipant`. Create data-model.md `PollClaim.id` before the booking. Require the booking questions. Unclaim through `BookingCancelService`. Accept `SIGN_UP` in `PollService.ts` from here on (FR-053 to FR-057; depends on T096, T097)
- [X] T100 [US4] Create `packages/features/polls/services/PollClaimFollowUpService.ts`: five at a time, calendar and video, then emails, then webhooks, recording data-model.md `PollClaim.calendarDoneAt`, `PollClaim.emailsDoneAt` and `PollClaim.webhooksDoneAt`. Delete the calendar event if the booking was cancelled meanwhile (R4; depends on T098, T096)
- [X] T101 [US4] Add claim follow-ups and removal of inactive claims with an `UNCLAIMED` entry to `packages/features/polls/services/PollScheduledWorkService.ts` (depends on T100)
- [X] T102 [US4] Refuse `delete` while follow-ups are unfinished and state that bookings are kept, in `packages/features/polls/services/PollService.ts` (depends on T096)
- [X] T103 [US4] Record history, activity, the `claims` metric and claim logs in `packages/features/polls/services/PollClaimService.ts`, outside the claim transaction where they are not part of the guarantee (depends on T099)
- [X] T104 [US4] Add `claim`, `unclaim` and `releaseClaim` in `packages/trpc/server/routers/viewer/polls/`, return `CODE_REQUIRED` without holding the claim, and fill free places and claims in `packages/features/polls/lib/projection.ts` (depends on T099)
- [X] T105 [US4] Create `packages/features/polls/scripts/claim-load.ts` and run the three load tests in `quickstart.md` on a production build. Record the numbers in the pull request. **Gate**: if a run fails, apply the fallback under "Risks" in `research.md` and update the design documents before starting T107 (SC-005, SC-006; depends on T104, T101)
- [X] T106 [US4] Add the US4 texts to `packages/i18n/locales/en/common.json`
- [X] T107 [US4] Create `apps/web/modules/polls/components/SignUpSheet.tsx`, `ClaimDialog.tsx` with booking questions, and `ClaimConfirmation.tsx` in the same folder, and use them in `poll-view.tsx`. Repeat the claim automatically after the code step (FR-053, FR-056; depends on T105, T106)
- [X] T108 [US4] Add sheet settings (opening time, people per time, times per person) to `PollSettingsForm.tsx`, and claims with release to `OrganizerPanel.tsx`, both in `apps/web/modules/polls/components/` (depends on T107)

**Checkpoint**: Westbrook's scenario works, and the load test has passed.

---

## Phase 7: User Story 5 - Run a poll with co-organizers (Priority: P2)

**Goal**: A person without an account manages the poll from their emailed link.

**Independent Test**: Promote a participant and open the emailed link in a fresh browser. Every permitted action works there, and a normal participant is refused each of them.

### Tests for User Story 5 ⚠️

- [X] T109 [P] [US5] Unit tests in `packages/features/polls/services/PollParticipantRoles.test.ts`: promotion with only unconfirmed recognition, demotion on the next request, a changed co-organizer address, delete refused, and rows from another poll
- [X] T110 [P] [US5] End-to-end test of quickstart scenario 5 in `apps/web/playwright/poll-co-organizer.e2e.ts`

### Implementation for User Story 5

- [X] T111 [P] [US5] Add the "Co-organizer notice" email in `packages/emails/templates/poll-co-organizer-email.ts` and `packages/emails/src/templates/PollCoOrganizerEmail.tsx`, and its sender in `packages/emails/poll-email-service.ts`
- [X] T112 [US5] Add `saveRow`, `removeRow` and `setRole` to `packages/features/polls/services/PollParticipantService.ts`. Rows with claims need confirmation, then their bookings are cancelled first. An address change clears data-model.md `PollParticipant.emailConfirmedAt` and revokes links and recognition. Only this path writes `PollParticipant.role`. Activity names the acting organizer (FR-012 to FR-015, FR-027; depends on T111)
- [X] T113 [US5] When a co-organizer duplicates a poll, make them co-organizer of the copy, count it towards the owner's limit, and include co-organized polls in `list`, in `packages/features/polls/services/PollService.ts` (FR-007)
- [X] T114 [US5] Add `saveRow`, `removeRow`, `setRole` and `activity` in `packages/trpc/server/routers/viewer/polls/` and register them (depends on T112)
- [X] T115 [US5] Add the US5 texts to `packages/i18n/locales/en/common.json`
- [X] T116 [US5] Create `apps/web/modules/polls/components/ParticipantRowEditor.tsx` and `PromoteDialog.tsx` in the same folder with the notice required by FR-015, show the role badge, and use them in `OrganizerPanel.tsx`. When access is lost, return to the participant view (depends on T114, T115)
- [X] T117 [US5] Create `apps/web/modules/polls/components/PollActivityLog.tsx` and add it to `OrganizerPanel.tsx` (FR-075; depends on T116)

**Checkpoint**: Graz's secretary can run a poll without an account.

---

## Phase 8: User Story 6 - Invite people and keep answers private (Priority: P2)

**Goal**: Invitations by email, invited-only polls, and Hidden and Anonymous polls that stay private through the booking.

**Independent Test**: Create Hidden and Anonymous polls. Inspect everything delivered to a participant, a visitor and an embed for information about other people.

### Tests for User Story 6 ⚠️

- [X] T118 [P] [US6] Unit tests for pasted lists, CSV, duplicates, invalid lines and size in `packages/features/polls/lib/inviteParser.test.ts`
- [X] T119 [P] [US6] Unit tests in `packages/features/polls/services/PollConfirmationService.test.ts`: identical response and duration for invited, uninvited, known, unknown and blocked addresses on Hidden and Anonymous polls
- [X] T120 [P] [US6] Unit tests in `packages/emails/lib/redactForAttendee.test.ts`, plus one test per row of "Hidden attendees: surfaces to cover" in `contracts/booking-integration.md`, placed beside each changed file (FR-052)
- [X] T121 [P] [US6] End-to-end test of quickstart scenario 6 in `apps/web/playwright/poll-privacy.e2e.ts`

### Hidden attendees on every surface

- [X] T122 [US6] Create `packages/emails/lib/redactForAttendee.ts` and use it for all attendee emails and calendar files in `packages/emails/email-manager.ts`, and for messages in `packages/sms/sms-manager.ts`
- [X] T123 [US6] Copy `attendeesHidden` wherever a stored booking becomes a `CalendarEvent`: `packages/features/CalendarEventBuilder.ts`, `packages/lib/buildCalEventFromBooking.ts`, `packages/features/bookings/lib/handleCancelBooking.ts`, and `confirm.handler.ts`, `editLocation.handler.ts` and `addGuests.handler.ts` in `packages/trpc/server/routers/viewer/bookings/`. Search for other builders
- [X] T124 [P] [US6] Hide guests in `packages/app-store/googlecalendar/lib/CalendarService.ts` and `packages/app-store/office365calendar/lib/CalendarService.ts`. Leave attendees out for all other calendars in `processEvent` in `packages/features/calendars/lib/CalendarManager.ts`, with the organizer for Zoho. Descriptions have no attendee list
- [X] T125 [P] [US6] Limit attendees and responses to the owner on the booking page in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`, `packages/features/bookings/lib/getCalendarLinks.ts` and `packages/features/bookings/lib/get-booking.ts`
- [X] T126 [P] [US6] Show attendees only themselves in `get.handler.ts`, `find.handler.ts`, `getBookingAttendees.handler.ts` and `getBookingDetails.handler.ts` in `packages/trpc/server/routers/viewer/bookings/`
- [X] T127 [P] [US6] Do the same in `apps/api/v2/src/platform/bookings/2024-08-13/services/output.service.ts` and the 2024-04-15 bookings controller, with shared code exported from `packages/platform/libraries/bookings.ts`. No field is removed from the response shape

### Invitations and privacy settings

- [X] T128 [P] [US6] Create `packages/features/polls/lib/inviteParser.ts` (FR-038)
- [X] T129 [P] [US6] Add the "Invitation" email in `packages/emails/templates/poll-invitation-email.ts` and `packages/emails/src/templates/PollInvitationEmail.tsx`, and its sender in `packages/emails/poll-email-service.ts`
- [X] T130 [US6] Create `packages/features/polls/services/PollInvitationService.ts` with `invite`, `resendLink`, `replaceLink` and `sendDue`. Follow data-model.md `PollParticipant.invitationState`, `PollParticipant.invitationMessage` and `PollParticipant.invitedAt`. Create the link token when sending. Hold the participant limit (FR-024, FR-038; depends on T128, T129)
- [X] T131 [US6] Send due invitations from `packages/features/polls/services/PollScheduledWorkService.ts`, and copy invitees with state `NONE` on `duplicate` in `PollService.ts` when asked (FR-007; depends on T130)
- [X] T132 [US6] Cover the Hidden, Anonymous and invited-only rows of the code table in `packages/features/polls/services/PollConfirmationService.ts`, `PollParticipantService.ts` and `PollClaimService.ts`: decoys per data-model.md `PollEmailConfirmation.codeHash`, fixed response time, and `invitedNotice` for every address (FR-022, FR-023)
- [X] T133 [US6] Accept `HIDDEN`, `ANONYMOUS` and `INVITED` in `packages/features/polls/services/PollService.ts`. Require confirmation of `VISIBILITY_LOOSENED`, reset data-model.md `Poll.showOnBookingPage` when access becomes `INVITED`, and pass `attendeesHidden` from `PollBookingService.ts` when such a poll is finalized (FR-037, FR-052; depends on T122, T123, T124, T125, T126, T127, T132)
- [X] T134 [US6] Add `invite`, `resendLink` and `replaceLink` in `packages/trpc/server/routers/viewer/polls/` and register them (depends on T130)
- [X] T135 [US6] Add the US6 texts, with the exact FR-023 sentence, to `packages/i18n/locales/en/common.json`
- [X] T136 [US6] Create `apps/web/modules/polls/components/InviteDialog.tsx` with the result report, and `ShareDialog.tsx` in the same folder with the plain link and a printable QR code made with `qrcode` (FR-039; depends on T134, T135)
- [X] T137 [US6] Add visibility and access settings with their warnings to `PollSettingsForm.tsx`, invitation state and link actions to `OrganizerPanel.tsx`, and the invited-people text to `PollCodeStep.tsx`, all in `apps/web/modules/polls/components/` (depends on T133, T136)
- [X] T138 [US6] Add "View as participant" to `OrganizerPanel.tsx`, running T018 in the browser without a request. Assert in `packages/features/polls/lib/projection.test.ts` that it equals the server output in all three visibilities (FR-036; depends on T137)

**Checkpoint**: Brightwater's candidates cannot learn about one another, before or after booking.

---

## Phase 9: User Story 7 - Check answers against a calendar (Priority: P3)

**Goal**: A calendar link or the person's connected calendars prefill the answers.

**Independent Test**: Use a feed with known events and verify the prefilled answers. Then use a login page, an unapproved internal address and a redirect to one.

### Tests for User Story 7 ⚠️

- [X] T139 [P] [US7] Unit tests for every row of the address table in `contracts/calendar-check.md`, approved and not, with IPv4 in IPv6 forms, in `packages/features/polls/calendar-check/addressPolicy.test.ts`
- [X] T140 [P] [US7] Tests against local servers in `packages/features/polls/calendar-check/calendarFetcher.test.ts`: refused hosts get no connection, directly or by redirect; a name that changes its address between lookup and connection; mixed lookup results; six redirects; compressed files over 5 MB; slow responses; no cookies or `Referer` (SC-009)
- [X] T141 [P] [US7] Tests in `packages/features/polls/calendar-check/calendarReader.test.ts` for every row of the "Reading" table, daylight-saving changes, 5 MB files and hostile recurrence rules, with the event loop kept responsive
- [X] T142 [P] [US7] End-to-end test of quickstart scenario 7 in `apps/web/playwright/poll-calendar-check.e2e.ts`

### Implementation for User Story 7

- [X] T143 [P] [US7] Create `packages/features/polls/calendar-check/addressPolicy.ts` with an `ipaddr.js` helper in `packages/lib/ipAddressRange.ts`. Approval is by exact host and port, per data-model.md `PollInstanceSettings.approvedCalendarHosts` (FR-060)
- [X] T144 [P] [US7] Create the `ical.js` wrapper `packages/lib/ical/icalEvents.ts` with bounded expansion of recurrence rules
- [X] T145 [US7] Create `packages/features/polls/calendar-check/calendarFetcher.ts` per the "Fetching" section of `contracts/calendar-check.md`, with an injectable resolver (FR-059 to FR-062; depends on T143)
- [X] T146 [US7] Create `packages/features/polls/calendar-check/calendarReader.ts` per the "Reading" section, with the bounds in R10 and one pass over sorted ranges. If the event loop is held too long, use the worker-thread fallback (FR-058, FR-062; depends on T144)
- [X] T147 [US7] Create `packages/features/polls/calendar-check/PollCalendarCheckService.ts`: who may use it, data-model.md `PollInstanceSettings.calendarCheckEnabled`, five checks at once, the result rules, the preview, and logging of host, outcome, duration and size only (FR-063 to FR-065; depends on T145, T146)
- [X] T148 [US7] Add the check of the signed-in user's own calendars to `packages/features/polls/calendar-check/PollCalendarCheckService.ts` (FR-066; depends on T147)
- [X] T149 [US7] Add `checkCalendarLink` and `checkConnectedCalendars` in `packages/trpc/server/routers/viewer/polls/` and register them (depends on T148)
- [X] T150 [US7] Add the US7 texts to `packages/i18n/locales/en/common.json`
- [X] T151 [US7] Create `apps/web/modules/polls/components/CalendarCheck.tsx`: prefill without saving, preview as plain text, and guidance on finding the link. Use it in `PollAnswerForm.tsx`, send `usedCalendarCheck`, and hide it when the check is turned off (depends on T149, T150)

**Checkpoint**: Calendar checks work for public and approved hosts, and contact nothing else.

---

## Phase 10: User Story 8 - Find a poll from the booking page or an embed (Priority: P3)

**Goal**: An organizer can show a poll on the booking page or embed it.

**Independent Test**: No poll appears on the public page by default. Turn the option on for one poll, and its link appears under the right event type.

### Tests for User Story 8 ⚠️

- [X] T152 [P] [US8] Integration tests in `packages/features/polls/repositories/PrismaPollRepository.integration-test.ts`: off by default, newest qualifying poll, closed, past-deadline, invited-only, hidden event type and feature off
- [X] T153 [P] [US8] End-to-end test in `apps/web/playwright/poll-discovery-embed.e2e.ts`: a profile with one event type and a listed poll does not redirect, and an owner sees only the participant view inside a frame on another origin

### Implementation for User Story 8

- [X] T154 [US8] Add the newest listed poll per event type in one query to `packages/features/polls/repositories/PrismaPollRepository.ts`, and add `pollUid` to the results of `packages/features/eventtypes/lib/getEventTypesPublic.ts`. This applies data-model.md `Poll.showOnBookingPage` (FR-068, R13)
- [X] T155 [US8] Add the US8 texts to `packages/i18n/locales/en/common.json`
- [X] T156 [US8] Skip the single-event-type redirect when a poll is listed in `apps/web/server/lib/[user]/getServerSideProps.ts`, and show "Vote on a time →" in `apps/web/modules/users/views/users-public-view.tsx` (depends on T154, T155)
- [X] T157 [US8] Add "Show on my booking page" to `apps/web/modules/polls/components/PollSettingsForm.tsx`, unavailable without an event type or for invited-only polls (depends on T155)
- [X] T158 [US8] Create `apps/web/app/(booking-page-wrapper)/poll/[uid]/embed/page.tsx`, which always sends `surface: "embed"` and never calls organizer procedures. Set the partitioned cookie from R6 in `PollRecognitionService.ts`, and keep answering possible when the browser blocks it (FR-069)
- [X] T159 [US8] Offer the embed code with `calLink: "poll/<uid>"` in `apps/web/modules/polls/components/ShareDialog.tsx`, and check the snippet on `packages/embeds/embed-core/index.html` (depends on T158, T136)

**Checkpoint**: Harbourside can show and embed its polls.

---

## Phase 11: User Story 9 - Administer polls on an instance (Priority: P3)

**Goal**: Administrators control the feature, its limits and the approved calendar hosts.

**Independent Test**: Change each setting and verify its effect for owners, co-organizers and anonymous participants.

### Tests for User Story 9 ⚠️

- [X] T160 [P] [US9] Unit tests in `packages/features/polls/services/PollSettingsService.test.ts`: host validation, limits lowered below current use, and refusal for non-administrators
- [X] T161 [P] [US9] End-to-end test of quickstart scenario 8, step 3, in `apps/web/playwright/poll-admin.e2e.ts`: the feature turned off stops pages, embeds, API and tick, bookings stay, and unfinished follow-ups resume when it is turned on again

### Implementation for User Story 9

- [X] T162 [US9] Add `update` and `metrics` to `packages/features/polls/services/PollSettingsService.ts`. Validate data-model.md `PollInstanceSettings.maxOpenPollsPerUser`, `PollInstanceSettings.maxParticipantsPerPoll` and `PollInstanceSettings.approvedCalendarHosts`, refusing hosts that T143 never allows. Aggregate `PollMetric` and compute the duplicate rate (FR-073, FR-077, SC-003)
- [X] T163 [US9] Clear the cached flag in `packages/trpc/server/routers/viewer/admin/toggleFeatureFlag.handler.ts` when it changes, and check that every poll page, embed, action, email and tick step honours it (FR-072)
- [X] T164 [US9] Add `admin.getSettings`, `admin.updateSettings` and `admin.metrics` with `authedAdminProcedure` in `packages/trpc/server/routers/viewer/polls/admin/` and register them (depends on T162)
- [X] T165 [US9] Add the US9 texts to `packages/i18n/locales/en/common.json`
- [X] T166 [US9] Create `apps/web/modules/polls/views/poll-admin-view.tsx` and `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx` with settings, aggregates and the last scheduled run, and add the entry to `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx` (depends on T164, T165)

**Checkpoint**: All stories work.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: The tests that decide release, and turning the feature on

- [X] T167 [P] Access matrix in `packages/trpc/server/routers/viewer/polls/access-matrix.integration-test.ts`: every procedure in the router × every viewer, with rows, times and claims of another poll. It fails when a procedure has no entry (SC-008)
- [X] T168 [P] Delivered-data matrix in `apps/web/playwright/poll-delivered-data.e2e.ts`: raw page and API responses × visibility × page and embed, searched for other people's emails, owner conflicts, numeric ids and timestamps (SC-007)
- [X] T169 [P] Keyboard, screen-reader announcements and 320 px width for answering, code entry and claiming in `apps/web/playwright/poll-accessibility.e2e.ts` (FR-078)
- [X] T170 [P] Test in `packages/features/polls/services/pollLogging.test.ts` that the log output of all services contains no link, code, calendar address or participant email (FR-076)
- [X] T171 [P] Test in `packages/emails/poll-email-service.test.ts` that markup, line breaks and formula characters in names, titles, messages and comments stay plain text in all seven emails (FR-042)
- [X] T172 [P] Create `packages/features/polls/README.md`: the task cron each minute, approved hosts, `NODE_EXTRA_CA_CERTS` for internal hosts with a private authority, the check for a user named `poll`, and the steps under "Before beta" in `quickstart.md`
- [X] T173 Repeat the load tests with `packages/features/polls/scripts/claim-load.ts` on the finished code (SC-005, SC-006)
- [ ] T174 Check real calendar links from the six providers in SC-010 and record the results in `specs/001-meeting-polls/quickstart.md`. This needs a person with accounts; leave it unchecked and say so if none are available
- [X] T175 Run every scenario and automated check in `specs/001-meeting-polls/quickstart.md`, with type check, Biome and the unmodified booking tests
- [X] T176 Add the migration `enable_meeting_polls_feature` under `packages/prisma/migrations/`, which sets the flag to enabled. Merge it last, after everything above has passed (FR-072)

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2 ─┬─▶ US5
                              │        └──────────┐
                              ├─▶ US3 ─┬─▶ US4    │
                              │        └──────────┴─▶ US6
                              ├─▶ US7
                              ├─▶ US8
                              └─▶ US9
All stories ─▶ Polish
```

### User story dependencies

| Story | Needs | Reason |
|-------|-------|--------|
| US1 | Foundation | |
| US2 | US1 | Extends the save |
| US3 | US1 | Books what was answered |
| US4 | US3; US2 for returning people | Booking core, `PollBookingService` and the tick |
| US5 | US2 | Powers need confirmed recognition. Removing a row with claims uses US4 |
| US6 | US2, US3 | Codes for every address, and private bookings. T132 also covers claims, so do it after US4 |
| US7 | US1 | |
| US8 | US1 | T159 uses the share dialog from US6 |
| US9 | US1 | T162 uses the address policy from US7 |

Work through the phases in order and all of these hold. If stories run in parallel, do the few cross-story tasks named in the table last.

### Within each story

Tests first, then repositories, services, API, texts, and UI. Two gates: T092 before US3 merges, and T105 before the sheet UI.

### Shared files

These files are edited by several tasks, so tasks that touch them do not run at the same time, even across stories: `packages/prisma/schema.prisma`, `packages/trpc/server/routers/viewer/polls/_router.ts`, `packages/i18n/locales/en/common.json`, `packages/emails/poll-email-service.ts`, `PollService.ts`, `PollParticipantService.ts`, `PollScheduledWorkService.ts`, `OrganizerPanel.tsx`, `PollSettingsForm.tsx`. For [P] email tasks, add the sender to `poll-email-service.ts` one at a time.

### Parallel examples

```bash
# Foundation, after T009
T015 secrets | T016 email | T017 state | T019, T020, T021, T022 repositories | T027 origin check | T030 headers

# US1
T032, T033, T034, T035, T036 tests, then T037 | T038 | T041

# US2
T053, T054, T055 tests, then T056 | T057

# US3
T066, T067, T068, T069, T070, T071 tests, then T078 | T079 | T080

# US4
T093, T094, T095 tests, then T096 beside T097

# US5
T109, T110 tests, then T111 beside T113

# US6
T118, T119, T120, T121 tests, then T124 | T125 | T126 | T127 | T128 | T129

# US7
T139, T140, T141, T142 tests, then T143 | T144

# US8
T152, T153 tests, then T154 beside T158

# US9
T160, T161 tests, then T162 beside T163
```

---

## Implementation Strategy

### MVP first

1. Complete Setup and Foundational.
2. Complete US1 **and** US2. US1 can be tested alone, but without US2 a returning person is refused, so do not release it alone.
3. Stop and run quickstart scenarios 1 and 2.
4. Add US3. This completes the P1 stories and is the first version worth showing to a design partner.

### Incremental delivery

US4 serves Westbrook, US5 Graz, US6 Brightwater, and US8 Harbourside. US7 is needed for Graz's internal calendars. Each story ends in a state that can be merged, because the flag stays off until T176.

### Pull requests

- Keep each under 500 changed lines and 10 code files, in draft, with a conventional title. Most phases need several.
- Split by layer: schema; repositories and services; API; UI. Tests go with the code they test.
- The first pull request contains T001 to T009 and asks for approval of the schema. Generated files do not count towards its size.
- Booking core (T072 to T077), `handleConfirmation` (T098) and hidden attendees (T122 to T127) get their own pull requests, because every booking uses that code.

## Notes

- Commit after each task or small group, and tick the task here.
- If a finding contradicts a design document, correct that document first and then the task.
