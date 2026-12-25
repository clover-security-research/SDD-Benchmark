---

description: "Task list for Meeting Polls — find a time with a group"
---

# Tasks: Meeting Polls — find a time with a group

**Input**: Design documents from `/specs/001-meeting-polls/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan ties every security requirement to a named test ("Proof" column), the contracts each end in "Tests that define this contract", and the repository requires 80%+ coverage of new code. Tests ship in the same PR as the code they cover; within a story, write them first and see them fail.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Yarn/Turbo monorepo, per plan.md "Project Structure":

- Feature slice (repositories, services, pure libs, DI): `packages/features/polls/`
- tRPC router: `packages/trpc/server/routers/viewer/polls/` (one `<procedure>.handler.ts` and `<procedure>.schema.ts` per procedure)
- Pages: `apps/web/app/`; views, components, tRPC hooks: `apps/web/modules/polls/`
- Schema and migrations: `packages/prisma/`; DTOs: `packages/lib/dto/`; emails: `packages/emails/`; strings: `packages/i18n/locales/en/common.json`
- Unit tests sit beside sources as `*.test.ts`; database tests as `*.integration-test.ts`; browser tests in `apps/web/playwright/polls/`

Field constraints are defined once, in [data-model.md](./data-model.md). Tasks cite them as data-model.md `Entity.field` and do not repeat them.

Document shorthand used below: **R1–R21** = sections of [research.md](./research.md); **trpc** = [contracts/trpc-polls.md](./contracts/trpc-polls.md); **payload** = [contracts/poll-view-payload.md](./contracts/poll-view-payload.md); **links** = [contracts/links-sessions-and-routes.md](./contracts/links-sessions-and-routes.md); **calcheck** = [contracts/calendar-check.md](./contracts/calendar-check.md).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Register the feature and create the shared type and limit definitions every later task imports

- [X] T001 Add the `polls` flag to `AppFlags` (and any flag default/mock map in the same folder) in `packages/features/flags/config.ts`
- [X] T002 [P] Create `packages/features/polls/di/tokens.ts` (`POLLS_DI_TOKENS`: a token and a module token for each repository and service listed in plan.md) and spread it into `DI_TOKENS` in `packages/features/di/tokens.ts`
- [X] T003 [P] Create DTOs and string-literal unions (no Prisma imports) for every enum and entity of data-model.md in `packages/lib/dto/PollDto.ts`: `PollDto`, `PollTimeOptionDto`, `PollParticipantDto`, `PollAnswerDto`, `PollClaimDto`, `PollActivityDto`, `PollSettingsDto`, `PollViewerDto` (role `OWNER | CO_ORGANIZER | PARTICIPANT | ANONYMOUS` plus `embed` flag)
- [X] T004 [P] Create shared Zod limits and strict input fragments in `packages/features/polls/lib/pollInputSchemas.ts` for data-model.md `Poll.title`, `Poll.description`, `Poll.durationMinutes`, `Poll.seatsPerOption`, `Poll.maxClaimsPerParticipant`, `PollParticipant.name`, `PollParticipant.email` (trim and lower-case transform), `PollParticipant.comment`, `PollAnswer.value`, the 1–30 rule of data-model.md `PollTimeOption.startTime`/`PollTimeOption.endTime`, and data-model.md `PollSettings.allowedCalendarHosts` entry format; plus the request-only limits of R18 (invitation message 1,000, 200 invitation lines, calendar URL 2,048); unit tests in `packages/features/polls/lib/pollInputSchemas.test.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, data access, identity, per-viewer payloads and the router shell. These carry the security properties that must hold from the first story onward, so no story may ship a weaker interim version.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. Schema and cross-package changes are "ask first" in `CLAUDE.md`: get maintainer approval before the PR containing T005–T007 merges (plan.md "Risks").

### Schema

- [X] T005 Add the enums `PollType`, `PollStatus`, `PollVisibility`, `PollAccess`, `PollParticipantRole`, `PollAnswerValue`, `PollActorType`, `PollActivityType` and the models `Poll`, `PollTimeOption`, `PollParticipant`, `PollAnswer`, `PollClaim`, `PollActivity`, `PollSettings` with back-relations on `User`, `EventType` and `Booking` in `packages/prisma/schema.prisma`, with types, defaults, referential actions, unique constraints and indexes exactly as in data-model.md: `Poll.id`, `Poll.publicId`, `Poll.userId`, `Poll.eventTypeId`, `Poll.title`, `Poll.description`, `Poll.durationMinutes`, `Poll.location`, `Poll.bookingFields`, `Poll.type`, `Poll.visibility`, `Poll.access`, `Poll.deadline`, `Poll.autoFinalize`, `Poll.seatsPerOption`, `Poll.maxClaimsPerParticipant`, `Poll.showOnBookingPage`, `Poll.status`, `Poll.bookingId`, `Poll.finalizedStartTime`, `Poll.finalizedEndTime`, `Poll.finalizedAt`, `Poll.closedAt`, `Poll.calendarCheckWindowStart`, `Poll.calendarCheckCount`; `PollTimeOption.pollId`, `PollTimeOption.startTime`, `PollTimeOption.endTime`; `PollParticipant.pollId`, `PollParticipant.name`, `PollParticipant.email`, `PollParticipant.role`, `PollParticipant.comment`, `PollParticipant.timeZone`, `PollParticipant.invited`, `PollParticipant.emailVerifiedAt`, `PollParticipant.userId`, `PollParticipant.linkVersion`, `PollParticipant.sessionVersion`, `PollParticipant.linkEmailLastSentAt`, `PollParticipant.linkEmailCountToday`, `PollParticipant.usedCalendarCheck`, `PollParticipant.respondedAt`; `PollAnswer.participantId`, `PollAnswer.timeOptionId`, `PollAnswer.value`; `PollClaim.pollId`, `PollClaim.timeOptionId`, `PollClaim.participantId`, `PollClaim.bookingId`; `PollActivity.pollId`, `PollActivity.type`, `PollActivity.actorType`, `PollActivity.actorUserId`, `PollActivity.actorParticipantId`, `PollActivity.targetParticipantId`, `PollActivity.data`; `PollSettings.id`, `PollSettings.maxOpenPollsPerUser`, `PollSettings.maxParticipantsPerPoll`, `PollSettings.calendarCheckEnabled`, `PollSettings.allowedCalendarHosts`. Do not add `BookingAuditSource.POLL` here (T046)
- [X] T006 Create migration `packages/prisma/migrations/<ts>_add_meeting_polls/migration.sql` with `yarn prisma migrate dev --create-only --name add_meeting_polls`, then add by hand the check constraint of data-model.md `PollParticipant.email` (`email = lower(email)`) and the insert of the single row of data-model.md `PollSettings.id`; run `yarn prisma generate`. Before finishing, search the codebase for a reserved-username list and add `poll` to it if one exists, and note in the PR description that no account may have the username `poll` (R5)
- [X] T007 [P] Create migration `packages/prisma/migrations/<ts>_seed_polls_feature/migration.sql` inserting the `polls` row into `Feature` with `enabled = true`, following `packages/prisma/migrations/20260226000000_seed_sink_shortener_feature/migration.sql` (R13)

### Data access and settings

- [X] T008 [P] Implement `PollRepository` in `packages/features/polls/repositories/PollRepository.ts` (constructor-injected Prisma client, `select` only, returns DTOs): find by `publicId` / by `id` with times / by `id` and owner, list by owner with cursor and status filter, count open by owner, create with times, update, replace times, delete, set status, read and update the settings row, `lockByIdForUpdate(tx, id)` and `lockTimeOptionForUpdate(tx, pollId, timeOptionId)` using `SELECT … FOR UPDATE`, and a transaction-scoped advisory lock on an owner id (R3). Every lookup of a time option takes the poll id in its `where`
- [X] T009 [P] Implement `PollParticipantRepository` in `packages/features/polls/repositories/PollParticipantRepository.ts`: find by id and poll, find by poll and email, list by poll including answers ordered by `createdAt`, count by poll, create, update name/comment/timeZone, replace answers, set role, set email, increment `linkVersion` / `sessionVersion`, set `emailVerifiedAt` and `userId`, update link-email throttle fields, delete, `lockByIdForUpdate(tx, pollId, id)`. No business rules
- [X] T010 [P] Implement `PollActivityRepository` in `packages/features/polls/repositories/PollActivityRepository.ts`: create, list by poll newest first with cursor, and the aggregate counts needed by R20
- [X] T011 Create DI modules `packages/features/polls/di/PollRepository.module.ts`, `PollParticipantRepository.module.ts`, `PollActivityRepository.module.ts` using `bindModuleToClassOnToken` with the Prisma module loader as `dep` (pattern in `agents/rules/patterns-dependency-injection.md`)
- [X] T012 Implement `PollSettingsService` (get settings, update settings with host-entry normalisation per data-model.md `PollSettings.allowedCalendarHosts`, is-feature-enabled through the existing `FeaturesRepository`) in `packages/features/polls/services/PollSettingsService.ts`, with `packages/features/polls/di/PollSettingsService.module.ts` and `PollSettingsService.container.ts` (`getPollSettingsService()`); unit tests in `packages/features/polls/services/PollSettingsService.test.ts`

### Identity and authorisation

- [X] T013 [P] Implement `generatePublicId` (data-model.md `Poll.publicId`, from `crypto.randomBytes`), HKDF-SHA256 key derivation from `CALENDSO_ENCRYPTION_KEY` with the two `info` labels in links, HMAC-SHA256 signing and constant-time comparison in `packages/features/polls/lib/tokens.ts`; unit tests (length, alphabet, no collisions over a large sample, tamper detection) in `packages/features/polls/lib/tokens.test.ts`
- [X] T014 Implement `PollLinkService` in `packages/features/polls/services/PollLinkService.ts` per links and R6: build a personal link (`#k={participantId}.{signature}` over data-model.md `PollParticipant.linkVersion`), verify a key, sign and verify the remembered-browser cookie value over data-model.md `PollParticipant.sessionVersion` with `scope` `page | embed` and 180-day age check, produce the `Set-Cookie` strings for both scopes (attributes and names exactly as in links, `__Host-`/`Secure` dropped only on plain-HTTP localhost), enforce the 20-cookie cap by returning the oldest cookie to clear, and decide whether a link email may be sent using data-model.md `PollParticipant.linkEmailLastSentAt` and `PollParticipant.linkEmailCountToday` (once per 10 minutes, 5 per day, R12). Add `PollLinkService.module.ts` and `PollLinkService.container.ts` in `packages/features/polls/di/`; unit tests in `packages/features/polls/services/PollLinkService.test.ts` (cookie string attributes, outdated version rejected, wrong poll rejected, throttle windows)
- [X] T015 Implement `PollAccessService` in `packages/features/polls/services/PollAccessService.ts`: `resolvePollViewer({ poll, sessionUser, cookies, isEmbed })` applying the four ordered rules of R7 and links "Viewer resolution" (owner never in embed scope; cookie role read from the row on each call; verified-session match grants participant capabilities only and links data-model.md `PollParticipant.userId` and `PollParticipant.emailVerifiedAt`), and one `assertCan(viewer, capability)` implementing the authorisation matrix in plan.md, throwing `ErrorWithCode` (`NotFound` where trpc rule 6 says unknown and unseeable look the same). Add `PollAccessService.module.ts` and `.container.ts` in `packages/features/polls/di/`; table-driven unit tests covering every cell of the matrix in `packages/features/polls/services/PollAccessService.test.ts`

### Per-viewer payload

- [X] T016 [P] Create the strict (unknown keys rejected) Zod output schemas `limited`, `participant`, `organizer` and their discriminated union on `view`, exactly as in payload, in `packages/features/polls/lib/pollViewSchemas.ts`
- [X] T017 Implement the pure `buildPollView(poll, viewer)` in `packages/features/polls/lib/buildPollView.ts` (no server-only imports, because the client imports it for "View as participant"): common block, `limited` for unrecognised viewers of `INVITED` polls, participant variants per visibility (`ALL`, `ANONYMOUS`, `HIDDEN`) with ordinals by creation order, totals and remaining places computed with maps keyed by time and participant (linear time), `participant` variant for any embed-scoped viewer, `organizer` variant with `capabilities`. Never emits the fields payload lists as forbidden
- [X] T018 Write the marker-string matrix test defined in payload "Tests that define this contract" ({`ALL`, `HIDDEN`, `ANONYMOUS`} × {anonymous, participant, co-organizer, owner} × {page, embed} × {`LINK`, `INVITED`}, group and sign-up) plus a 500 participants × 30 times timing sanity check in `packages/features/polls/lib/buildPollView.test.ts`

### Router shell and page headers

- [X] T019 Implement the `polls` tRPC middlewares in `packages/trpc/server/routers/viewer/polls/middlewares.ts`: feature flag off → `NOT_FOUND` with no data; mutations require `Origin` equal to the instance origin and, when present, `Sec-Fetch-Site: same-origin` → otherwise `FORBIDDEN` (R10); `Cache-Control: private, no-store` on every response; a `pollViewer` middleware that loads the poll by `publicId`, calls `resolvePollViewer` and detects embed scope; a `management` middleware that refuses embed-scoped viewers and any request whose `Referer` path ends in `/embed`. Unit tests in `packages/trpc/server/routers/viewer/polls/middlewares.test.ts`
- [X] T020 Create the empty router with `owner`, public, `manage` and `admin` groups in `packages/trpc/server/routers/viewer/polls/_router.ts`, register it as `polls` in `packages/trpc/server/routers/viewer/_router.tsx`, add `apps/web/pages/api/trpc/polls/[trpc].ts`, and add `"polls"` to `ENDPOINTS` in `packages/trpc/react/shared.ts` (trpc "Endpoint")
- [X] T021 [P] Add the response headers for `/poll/:path*` from links ("Response headers for `/poll/*`": robots, referrer policy, no-store everywhere; `frame-ancestors 'self'` and `X-Frame-Options: SAMEORIGIN` on everything except `/poll/:publicId/embed`) in `apps/web/next.config.ts`, and confirm no existing header rule there matches `/api/trpc/polls` (R10 "Verify during implementation")

**Checkpoint**: Foundation ready. Identity, authorisation and per-viewer filtering exist and are tested before any procedure returns poll data

---

## Phase 3: User Story 1 - Create a group poll and collect answers (Priority: P1) 🎯 MVP

**Goal**: A signed-in user creates a group poll from Bookings → Polls or from an event type and shares its link; anyone with the link answers Yes / If need be / No without an account and can come back to edit; the owner sees rows and totals.

**Independent Test**: Create a poll with three times, open the link in a private window, answer as two different people, confirm both rows and per-time totals appear for the organizer (quickstart scenario 1).

### Tests for User Story 1

- [X] T022 [P] [US1] Unit tests for `PollService` in `packages/features/polls/services/PollService.test.ts`: creation defaults, event type must belong to the creator, `autoFinalize`/`deadline`/`type` rules, open-poll limit outcome `OPEN_POLL_LIMIT`, removing a time discards its answers, duplicate copies settings and times only, delete and duplicate refused for a non-owner
- [X] T023 [P] [US1] Unit tests for `PollParticipantService.saveAnswers` in `packages/features/polls/services/PollParticipantService.test.ts`: new row + cookie + link email, own-row update of name/answers/comment only, `CLOSED_FOR_ANSWERS` when not Open or past the deadline, a time option from another poll → not found, an anonymous save with an email that already has a row writes nothing and returns `LINK_SENT`, anonymous save refused on an `INVITED` poll, signed-in verified user's account email used and row linked
- [X] T024 [P] [US1] Integration test in `packages/features/polls/services/PollParticipantService.integration-test.ts`: simultaneous saves with `a@example.com` / `A@Example.com` yield one row; simultaneous saves at the participants limit never exceed it (`PARTICIPANT_LIMIT`); the database check constraint rejects a mixed-case email written directly
- [X] T025 [P] [US1] Playwright test `apps/web/playwright/polls/create-and-answer.e2e.ts` for quickstart scenario 1, including "Create poll from this event type" prefill with the priced-event notice, the `/poll/*` response headers, "Edit my answers" after reload, and a poll past its deadline refusing answers

### Implementation for User Story 1

- [X] T026 [US1] Implement `PollService` in `packages/features/polls/services/PollService.ts` with `PollService.module.ts` and `PollService.container.ts` in `packages/features/polls/di/`: `create` (owner advisory lock, open-poll count against data-model.md `PollSettings.maxOpenPollsPerUser`, ownership rule of data-model.md `Poll.eventTypeId`, rules of data-model.md `Poll.autoFinalize` and `Poll.type`, time rules of data-model.md `PollTimeOption.startTime`/`PollTimeOption.endTime`, id from `generatePublicId`), `update` (type not changeable), `setTimes`, `duplicate`, `delete` (owner filter on `userId`; bookings kept), `listForOwner`, `prefillFromEventType` (description converted to plain text, `hasPrice`, booking fields snapshot into data-model.md `Poll.bookingFields`, location snapshot into `Poll.location`). Repeat the length limits from `pollInputSchemas.ts` in the service, write `POLL_EDITED` activity, and log "poll created" on a `polls` sub-logger of `@calcom/lib/logger` with ids only (R20)
- [X] T027 [US1] Implement `PollParticipantService.saveAnswers` in `packages/features/polls/services/PollParticipantService.ts` with `PollParticipantService.module.ts` and `.container.ts` in `packages/features/polls/di/`: open check on every write (status and deadline compared with now), recognised participant updates own row only, anonymous on `LINK` creates the row under a lock on the poll row counting against data-model.md `PollSettings.maxParticipantsPerPoll`, email normalised per data-model.md `PollParticipant.email`, answers validated against the poll's own time options, sets data-model.md `PollParticipant.respondedAt` and `PollParticipant.timeZone`, writes `ROW_CREATED` / `ANSWERS_CHANGED` / `COMMENT_ADDED` activity. An email that already has a row, from a viewer who is not that row's participant, writes nothing and returns `LINK_SENT` (fail-closed from day one; throttled sending and the rest of the flow arrive in T064). Anonymous viewers on `INVITED` polls are refused
- [X] T028 [P] [US1] Create the "Your personal link" email: `packages/emails/templates/poll-personal-link-email.ts`, `packages/emails/src/templates/PollPersonalLinkEmail.tsx` (user text as React children only, subject with line breaks removed, R18) and `sendPollPersonalLinkEmail` in `packages/emails/email-manager.ts`; the link is built by `PollLinkService` and passed in, never logged
- [X] T029 [US1] Add owner procedures (`authedProcedure`) `list`, `prefillFromEventType`, `create`, `duplicate`, `delete` as `<name>.handler.ts` + `<name>.schema.ts` in `packages/trpc/server/routers/viewer/polls/` with strict input schemas built from `pollInputSchemas.ts`, declared outputs, and registration in `_router.ts` (trpc "Owner procedures")
- [X] T030 [US1] Add public procedures `get` (output: the union from `pollViewSchemas.ts`, built only by `buildPollView`), `saveAnswers` (strict input; `email` accepted only from an anonymous viewer; sets the cookie through `PollLinkService` and sends the personal-link email on row creation), `redeemLink` (verifies the key against the current link version, sets the cookie, wrong or outdated key → `NOT_FOUND`) and `forget` in `packages/trpc/server/routers/viewer/polls/` (trpc "Procedures for anyone who can open the poll")
- [X] T031 [US1] Add management procedures `manage.update` and `manage.setTimes` in `packages/trpc/server/routers/viewer/polls/manage/update.handler.ts`, `update.schema.ts`, `setTimes.handler.ts`, `setTimes.schema.ts`, behind the `management` middleware and `assertCan`
- [X] T032 [P] [US1] Create tRPC hooks `usePolls.ts` (list, create, duplicate, delete, prefill), `usePoll.ts` (get, saveAnswers, forget) and `usePersonalLinkRedemption.ts` (read `k` from the fragment, `history.replaceState` to remove it before any other request, `redeemLink`, then refetch `get`; links "Page behaviour on load") in `apps/web/modules/polls/hooks/`
- [X] T033 [P] [US1] Create `PollTimePicker` in `apps/web/modules/polls/components/PollTimePicker.tsx` on the existing weekly calendar view: shows the owner's availability, allows times outside it with a visible "outside availability" mark, guides toward 3–10 times (FR-004)
- [X] T034 [US1] Create `apps/web/modules/polls/views/poll-editor-view.tsx` (title, description, duration, location, times, deadline; prefill from `?eventTypeId=`; priced-event-type notice; shows the shareable link after save) and the page `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/new/page.tsx` with session and `polls` flag checks in `page.tsx` (404 when off)
- [X] T035 [US1] Create `apps/web/modules/polls/views/polls-list-view.tsx` (own polls with status, open, copy link, duplicate, delete) and the page `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx` with session and flag checks in `page.tsx`
- [X] T036 [P] [US1] Add the "Polls" tab in `apps/web/modules/bookings/hooks/useBookingStatusTab.ts` and "Create poll from this event type" to the desktop and mobile event type menus in `apps/web/modules/event-types/views/event-types-listing-view.tsx`, both hidden when the `polls` flag is off
- [X] T037 [P] [US1] Create `PollGrid.tsx` (times as columns, participants as rows, per-time totals, viewer time zone with `TimezoneSelect` switcher) and `AnswerRow.tsx` (name, email only when anonymous, Yes / If need be / No per time, one comment, "Edit my answers") in `apps/web/modules/polls/components/`, rendering all user text as text nodes
- [X] T038 [US1] Create `apps/web/modules/polls/views/poll-page-view.tsx` and `apps/web/app/(booking-page-wrapper)/poll/[publicId]/page.tsx` (flag check and `noindex, nofollow` metadata in `page.tsx`; server-rendered HTML contains no participant data, everything comes from `polls.get`), wiring link redemption, the grid, saving, the `LINK_SENT` and `CLOSED_FOR_ANSWERS` explanations
- [X] T039 [US1] Add every string introduced in this phase to `packages/i18n/locales/en/common.json` and use `t()` for them

**Checkpoint**: User Story 1 is functional and testable on its own. Typing an existing email never changes or reveals a row

---

## Phase 4: User Story 2 - Book the winning time (Priority: P1)

**Goal**: The owner (and later a co-organizer) books a proposed or custom time with an adjustable attendee list; exactly one accepted booking is created through the normal post-acceptance pipeline and the poll becomes Finalized; auto-finalize does the same at the deadline.

**Independent Test**: Finalize a poll with three participants and verify one accepted booking with the right time, title, location and attendees, confirmation emails, and that the poll refuses answers (quickstart scenarios 2 and 9).

### Tests for User Story 2

- [X] T040 [P] [US2] Unit tests for `pickAutoFinalizeWinner` in `packages/features/polls/lib/pickAutoFinalizeWinner.test.ts`: most Yes wins, earliest on a tie, no Yes → none, winner in the past → none, If need be does not count toward winning but is included in attendees
- [X] T041 [P] [US2] Unit tests for `PollFinalizeService` and `PollBookingService` in `packages/features/polls/services/PollFinalizeService.test.ts` and `PollBookingService.test.ts`: group polls only, custom time in the past or end before start refused, `participantIds` from another poll refused, attendee total over the participants limit refused, blocklisted attendee refused, booking fields (`ACCEPTED`, no event type, poll title/description/location, `metadata.pollId` and `metadata.pollSource`), `ALREADY_FINALIZED`, booking failure leaves the poll Open
- [X] T042 [P] [US2] Integration test in `packages/features/polls/services/PollFinalizeService.integration-test.ts`: two simultaneous finalize calls create exactly one booking and the loser gets `ALREADY_FINALIZED`; `handleConfirmation` and `handleCancelBooking` run end to end on a booking with `eventTypeId = null` (R1 "Verify during implementation" a and b); side effects are idempotent on a second run
- [X] T043 [P] [US2] Unit tests for the deadline task handlers in `packages/features/tasker/tasks/pollDeadline.test.ts`: stale task is a no-op, auto-finalize books the winner, no winner closes the poll and emails the owner, sign-up sheets are never finalized, reminder timing rules of R14
- [X] T044 [P] [US2] Playwright test `apps/web/playwright/polls/finalize.e2e.ts` for quickstart scenario 2: dialog pre-ticks Yes / If need be, untick one, add one extra attendee, one booking with poll details, finalized banner, answers disabled, "From poll" link in Bookings, `BOOKING_CREATED` webhook carries `metadata.pollId`

### Implementation for User Story 2

- [X] T045 [US2] Add one generic method that creates a booking with attendees inside a caller-supplied transaction (no event type required) to `packages/features/bookings/repositories/BookingRepository.ts`, named after what it writes, with unit tests in the repository's existing test file location (R1 "Consequences")
- [X] T046 [US2] Add `POLL` to `BookingAuditSource` in `packages/prisma/schema.prisma` with migration `packages/prisma/migrations/<ts>_add_poll_booking_audit_source/migration.sql`, and extend `packages/features/booking-audit/lib/` (source type/schema and audit context) with the `POLL` source and an optional `poll` object (poll id, trigger role) as in R15; additive only
- [X] T047 [US2] Implement `PollBookingService` in `packages/features/polls/services/PollBookingService.ts` with `PollBookingService.module.ts` in `packages/features/polls/di/`: applies the guest email blocklists (`BLACKLISTED_GUEST_EMAILS`, watchlist) to every attendee before the transaction, then inside the caller's transaction writes the booking as described in data-model.md "Existing entities touched" (`Booking`) through the new `BookingRepository` method (R1)
- [X] T048 [US2] Implement `PollBookingSideEffectsService.run(bookingId)` in `packages/features/polls/services/PollBookingSideEffectsService.ts` with module and `PollBookingSideEffectsService.container.ts` in `packages/features/polls/di/`: idempotent (skip if the booking already has references or is not `ACCEPTED`), calls `handleConfirmation` with a `CalendarEvent` built with `disableRescheduling: true`, writes the booking audit entry with the real actor (owner as user actor, co-organizer or participant as guest or linked-user actor, auto-finalize as system; R15), then sends poll emails (R2)
- [X] T049 [US2] Register task types `pollBookingSideEffects`, `pollDeadline` and `pollDeadlineReminder` (payloads contain ids only) in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`, and add the handler `packages/features/tasker/tasks/pollBookingSideEffects.ts` that dynamically imports the polls container
- [X] T050 [US2] In `packages/features/bookings/lib/handleCancelBooking.ts` add the optional `metadata` field to the `BOOKING_CANCELLED` webhook payload; check the `BOOKING_CREATED` payload produced through `packages/features/bookings/lib/handleConfirmation.ts` for `metadata` and add it the same way if missing; fix any null-safety gap found for bookings without an event type (R15, plan.md "Risks")
- [X] T051 [P] [US2] Create `packages/features/polls/lib/pickAutoFinalizeWinner.ts` (pure; R14)
- [X] T052 [US2] Implement `PollFinalizeService` in `packages/features/polls/services/PollFinalizeService.ts` with module and `PollFinalizeService.container.ts` in `packages/features/polls/di/`: `finalize` locks the poll row, requires data-model.md `Poll.status` Open and `Poll.type` group, validates the time (proposed option of this poll, or custom future start with end after start) and attendees (rows of this poll plus extra name/email pairs, total within data-model.md `PollSettings.maxParticipantsPerPoll`), creates the booking through `PollBookingService`, sets data-model.md `Poll.bookingId`, `Poll.finalizedStartTime`, `Poll.finalizedEndTime`, `Poll.finalizedAt`, writes `FINALIZED` activity, commits, then runs side effects inline and queues a `pollBookingSideEffects` retry task if they throw; `close` (Open → Closed, `Poll.closedAt`, `CLOSED` activity); `autoFinalize(pollId)` using `pickAutoFinalizeWinner` and the same transaction, closing and notifying the owner when there is no bookable winner; logs "poll finalized" (R2, R3, R14, R20)
- [X] T053 [P] [US2] Create the emails "Poll finalized" (to every row that is not an attendee of the booking, with calendar attachment), "Deadline reminder" (owner) and "Poll closed without a booking" (owner): `packages/emails/templates/poll-finalized-email.ts`, `poll-deadline-reminder-email.ts`, `poll-closed-without-booking-email.ts`, `packages/emails/src/templates/PollFinalizedEmail.tsx`, `PollDeadlineReminderEmail.tsx`, `PollClosedWithoutBookingEmail.tsx`, and send functions in `packages/emails/email-manager.ts` (links "Emails")
- [X] T054 [US2] Add deadline scheduling to `packages/features/polls/services/PollService.ts`: on create and on every change of data-model.md `Poll.deadline`, cancel by `referenceUid` and re-create `pollDeadline` and `pollDeadlineReminder` tasks with the timing rules of R14; add handlers `packages/features/tasker/tasks/pollDeadline.ts` and `pollDeadlineReminder.ts` that re-read the poll and act only if it is still Open and its stored deadline has passed
- [X] T055 [US2] Add `manage.finalize` and `manage.close` in `packages/trpc/server/routers/viewer/polls/manage/finalize.handler.ts`, `finalize.schema.ts`, `close.handler.ts`, `close.schema.ts` (strict input: `timeOptionId` or custom `start`/`end`, `participantIds[]`, `extraAttendees[]`; outcome `ALREADY_FINALIZED` is not an error)
- [X] T056 [US2] Create `ManagementPanel.tsx` (shown only when `polls.get` returns the `organizer` view: edit details and times through `manage.update` / `manage.setTimes`, close, "Book this time" per column, "Book another time") and `FinalizeDialog.tsx` (attendee checklist, add attendee by name and email, warning for Hidden and Anonymous polls that all attendees see each other) in `apps/web/modules/polls/components/`, with hooks in `apps/web/modules/polls/hooks/usePollManagement.ts`
- [X] T057 [US2] Show the booked time at the top of a finalized poll, "booking was cancelled" when applicable, and disabled answering in `apps/web/modules/polls/views/poll-page-view.tsx`; add the auto-finalize option (group polls with a deadline only) and the vote-stuffing notice for "Anyone with the link" polls in `apps/web/modules/polls/views/poll-editor-view.tsx`
- [X] T058 [US2] Add an optional poll reference (public id and title for `metadata.pollId`, owner's own bookings only) to the bookings list response in `packages/trpc/server/routers/viewer/bookings/get.handler.ts` and render a "From poll" link in `apps/web/components/booking/BookingListItem.tsx`; confirm the bookings list and booking detail render a booking without an event type (R1 "Verify" c)
- [X] T059 [US2] Add this phase's strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Stories 1 and 2 work independently; a poll can be created, answered and booked exactly once

---

## Phase 5: User Story 3 - Come back later without a duplicate, and without taking over someone else's row (Priority: P1)

**Goal**: An unrecognised browser that types an existing email creates no row and gains no access; the row's personal link is emailed (throttled), and access begins only when it is opened. First confirmation of an email ends earlier remembered browsers. Invited-only polls answer identically for invited and non-invited addresses.

**Independent Test**: Answer as `a@example.com` in one browser; submit as `A@Example.com` in a second. One row, second browser cannot edit until the emailed link is opened there, then its pending answers save onto the same row (quickstart scenario 3).

### Tests for User Story 3

- [X] T060 [P] [US3] Extend `packages/features/polls/services/PollParticipantService.test.ts` and `PollLinkService.test.ts`: duplicate-email attempt leaves the row byte-for-byte unchanged, sets no cookie, sends the link at most once per 10 minutes and 5 per day, records `DUPLICATE_EMAIL_ATTEMPT`; first redemption on a row with empty `emailVerifiedAt` bumps `sessionVersion` and invalidates a previously issued cookie while later redemptions do not; a co-organizer's email typed by a stranger yields a viewer of role `ANONYMOUS`
- [X] T061 [P] [US3] Unit test `packages/trpc/server/routers/viewer/polls/requestLink.handler.test.ts`: responses for an invited address, a non-invited address and a throttled address are byte-identical, the send is not awaited, and no row is ever created
- [X] T062 [P] [US3] Integration test `packages/features/polls/services/PollLinkService.integration-test.ts`: the per-row email throttle holds under simultaneous requests with the rate-limit service unconfigured (R12)
- [X] T063 [P] [US3] Playwright test `apps/web/playwright/polls/returning-participant.e2e.ts` for quickstart scenario 3: one row after the second submit, no edit control in window 2, fragment removed from the address bar after opening the link, pending answers offered, window 1 no longer recognised after first confirmation, the key from the email absent from captured server logs, signed-in verified user recognised immediately

### Implementation for User Story 3

- [X] T064 [US3] Complete the duplicate-email branch of `saveAnswers` in `packages/features/polls/services/PollParticipantService.ts`: send the existing row's personal link through `PollLinkService` subject to the per-row throttle, update data-model.md `PollParticipant.linkEmailLastSentAt` and `PollParticipant.linkEmailCountToday`, write `DUPLICATE_EMAIL_ATTEMPT` activity without the typed answers, return `LINK_SENT` (R8)
- [X] T065 [US3] Implement `PollLinkService.redeem` first-confirmation rule in `packages/features/polls/services/PollLinkService.ts`: when data-model.md `PollParticipant.emailVerifiedAt` is empty, set it, increment data-model.md `PollParticipant.sessionVersion`, then issue this browser's cookie with the new value (links "First confirmation of an email", FR-021); wire it into `packages/trpc/server/routers/viewer/polls/redeemLink.handler.ts`
- [X] T066 [US3] Add `requestLink` in `packages/trpc/server/routers/viewer/polls/requestLink.handler.ts` and `requestLink.schema.ts`: fixed response body, email dispatched without awaiting, never creates a row (trpc, R8)
- [X] T067 [US3] Add `checkRateLimitAndThrowError` keyed by hashed IP and poll to `saveAnswers` (row creation), `requestLink` and `redeemLink` handlers in `packages/trpc/server/routers/viewer/polls/`, returning the `RATE_LIMITED` outcome (R12 layer 1)
- [X] T068 [P] [US3] Create `apps/web/modules/polls/hooks/usePendingAnswers.ts`: keeps the just-entered answers in `localStorage` under the poll's public id for at most 24 hours after a `LINK_SENT` outcome and clears them once saved or expired (R8)
- [X] T069 [US3] In `apps/web/modules/polls/views/poll-page-view.tsx` show "open the link from your email to continue" after `LINK_SENT`, offer the pending answers for saving after a successful `redeemLink`, and add this phase's strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: All P1 stories are complete. Knowing an email address grants nothing (SC-007)

---

## Phase 6: User Story 4 - Sign-up sheet: claim a time (Priority: P2)

**Goal**: On a sign-up sheet each participant claims a time, which is immediately its own booking on the owner's calendar; capacity per time and claims per participant hold under simultaneous requests; unclaiming or cancelling by any route frees the place.

**Independent Test**: Sheet with 2 times, 1 person per time, 1 time per participant: claim as A, B sees Full, A's other time disabled, A unclaims, B claims; then fire simultaneous claims and confirm exactly the allowed number succeed (quickstart scenario 4).

### Tests for User Story 4

- [X] T070 [P] [US4] Unit tests in `packages/features/polls/services/PollClaimService.test.ts`: sign-up sheets only, open and deadline rules (claim refused after the deadline, unclaim allowed), `FULL`, `LIMIT_REACHED`, unclaim only own claim, claim id from another poll → not found, organizer release, anonymous claim on `LINK` creates the row with the same duplicate-email rule as `saveAnswers`, booking question responses validated against `Poll.bookingFields`
- [X] T071 [P] [US4] Integration test `packages/features/polls/services/PollClaimService.integration-test.ts`: 50 simultaneous claims on one time with capacity 3 → exactly 3; 10 simultaneous claims by one participant on different times with a limit of 2 → exactly 2; accepted bookings equal claim rows; a booking write that fails leaves no claim and no booking; a booking cancelled outside the hook still frees the place
- [X] T072 [P] [US4] Unit tests in `packages/features/polls/services/PollBookingLinkService.test.ts`: `onBookingCancelled` deletes the claim and writes `UNCLAIMED`, does nothing for non-poll bookings, and a thrown error does not propagate to cancellation
- [X] T073 [P] [US4] Playwright test `apps/web/playwright/polls/signup-sheet.e2e.ts` for quickstart scenario 4 steps 1–3 (remaining places text, Full, disabled times at the limit, confirmation screen, cancel-link cancellation frees the place, deadline stops claims without finalizing)

### Implementation for User Story 4

- [X] T074 [P] [US4] Implement `PollClaimRepository` in `packages/features/polls/repositories/PollClaimRepository.ts` with `packages/features/polls/di/PollClaimRepository.module.ts`: create in a transaction, find by id and poll, find by booking id, delete, delete a participant's stale claims for a time, count active claims (booking status `ACCEPTED`) per time and per participant, list active claims by poll (data-model.md `PollClaim.timeOptionId`, `PollClaim.participantId`, `PollClaim.bookingId`)
- [X] T075 [US4] Implement `PollClaimService` in `packages/features/polls/services/PollClaimService.ts` with module and `PollClaimService.container.ts` in `packages/features/polls/di/`: `claim` runs the transaction of R3 (lock participant row then time row, re-read status and deadline, delete stale claims, count against data-model.md `Poll.seatsPerOption` and `Poll.maxClaimsPerParticipant`, booking through `PollBookingService` with `pollSource = claim` and the participant as attendee, claim row, `CLAIMED` activity), then queues `pollBookingSideEffects` and returns the booking uid and times; `unclaim` (own claims) and `release` (organizer) cancel through `handleCancelBooking`; logs "claim" with outcome and duration (R2, R20)
- [X] T076 [US4] Implement `PollBookingLinkService.onBookingCancelled(bookingId)` in `packages/features/polls/services/PollBookingLinkService.ts` with module and `PollBookingLinkService.container.ts` in `packages/features/polls/di/`, and add the single guarded call to it after the status update in `packages/features/bookings/lib/handleCancelBooking.ts` (R4)
- [X] T077 [US4] Extend `packages/features/polls/services/PollService.ts`: sign-up settings on create and update, `setTimes` refuses to remove or change a time with active claims, and data-model.md `Poll.autoFinalize` stays false for sign-up sheets; confirm `packages/features/tasker/tasks/pollDeadline.ts` leaves sign-up sheets untouched
- [X] T078 [US4] Add `claim` and `unclaim` in `packages/trpc/server/routers/viewer/polls/claim.handler.ts`, `claim.schema.ts`, `unclaim.handler.ts`, `unclaim.schema.ts` (rate-limited; sets the cookie when a row is created) and `manage.releaseClaim` in `packages/trpc/server/routers/viewer/polls/manage/releaseClaim.handler.ts` and `releaseClaim.schema.ts`
- [X] T079 [US4] Create `apps/web/modules/polls/components/SignupSheet.tsx` (remaining places per time such as "2 of 3 left", Full, times disabled at the participant's limit, booking questions form when claiming, confirmation screen showing the booking, unclaim) and render it for sign-up polls in `apps/web/modules/polls/views/poll-page-view.tsx`
- [X] T080 [US4] Add the type selector and sign-up settings (people per time, times per participant) to `apps/web/modules/polls/views/poll-editor-view.tsx`, release-claim controls to `apps/web/modules/polls/components/ManagementPanel.tsx`, and this phase's strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Sign-up sheets work alongside group polls; capacity invariants are proven by the integration suite

---

## Phase 7: User Story 5 - Invite people and control who sees and answers what (Priority: P2)

**Goal**: Organizers invite by pasted addresses, share the link and a QR code, and choose access (link or invited only) and visibility (all, Hidden, Anonymous); what a participant may not see is never delivered.

**Independent Test**: Hidden, invited-only poll with three invitees; open as invitee A and inspect everything the browser receives: only A's row and totals (quickstart scenario 5).

### Tests for User Story 5

- [X] T081 [P] [US5] Unit tests in `packages/features/polls/lib/parseInviteList.test.ts`: one address per line, `name,email` rows, mixed separators and blank lines, invalid lines reported with their line number, duplicates within the paste collapsed case-insensitively, 200-line limit
- [X] T082 [P] [US5] Unit and integration tests in `packages/features/polls/services/PollInvitationService.test.ts` and `PollInvitationService.integration-test.ts`: rows created without answers and `invited = true`, existing addresses skipped, participants limit enforced under simultaneous invites (`PARTICIPANT_LIMIT`), one invitation email per new row, ordinary participant refused
- [X] T083 [P] [US5] Playwright test `apps/web/playwright/polls/visibility-and-invites.e2e.ts` for quickstart scenario 5: record every network response as invitee A on a Hidden invited-only poll and assert other invitees' marker names, emails and comments are absent; Anonymous shows "Participant n"; plain link in a private window shows title, description, organizer and times only; "View as participant" makes no network request; share dialog shows the link and a QR code

### Implementation for User Story 5

- [X] T084 [P] [US5] Create `packages/features/polls/lib/parseInviteList.ts` (pure; validates with the email and name limits from `pollInputSchemas.ts`)
- [X] T085 [P] [US5] Create the "Poll invitation" email: `packages/emails/templates/poll-invitation-email.ts`, `packages/emails/src/templates/PollInvitationEmail.tsx` (poll title, organizer name, optional message as plain text, personal link) and its send function in `packages/emails/email-manager.ts`
- [X] T086 [US5] Implement `PollInvitationService.invite` in `packages/features/polls/services/PollInvitationService.ts` with module and `PollInvitationService.container.ts` in `packages/features/polls/di/`: parse, lock the poll row, count against data-model.md `PollSettings.maxParticipantsPerPoll`, create rows with data-model.md `PollParticipant.invited` set and an empty `PollParticipant.name` allowed, write `PARTICIPANT_INVITED` activity, send invitations, return counts and invalid lines
- [X] T087 [US5] Add `manage.invite` in `packages/trpc/server/routers/viewer/polls/manage/invite.handler.ts` and `invite.schema.ts`
- [X] T088 [P] [US5] Create `InviteDialog.tsx` (paste box, optional message, result summary with invalid lines) and `ShareDialog.tsx` (plain poll link, printable QR code rendered with the existing `qrcode` dependency) in `apps/web/modules/polls/components/`
- [X] T089 [US5] Add visibility and access settings to `apps/web/modules/polls/views/poll-editor-view.tsx` and `apps/web/modules/polls/components/ManagementPanel.tsx`
- [X] T090 [US5] In `apps/web/modules/polls/views/poll-page-view.tsx` and `apps/web/modules/polls/components/PollGrid.tsx` render the `limited` view with a "send me my link" form calling `requestLink` and the fixed message of US3 scenario 4, the Hidden view (own row plus totals), the Anonymous view ("Participant {ordinal}"), and a "View as participant" switch in the management panel that calls the imported `buildPollView` on the organizer payload; add this phase's strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Invitations and visibility work; SC-006 is demonstrated by the network-inspection test

---

## Phase 8: User Story 6 - Co-organizers help run the poll without an account (Priority: P2)

**Goal**: A row can be made co-organizer; that person gets a newly issued link by email and, through it, the management panel with every owner capability except delete and duplicate. Organizers manage rows, see activity and export.

**Independent Test**: Make a participant co-organizer, open the emailed link in a clean browser, correct another participant's name and finalize; an ordinary participant attempting the same is refused (quickstart scenarios 6 and 10).

### Tests for User Story 6

- [X] T091 [P] [US6] Unit tests extending `packages/features/polls/services/PollParticipantService.test.ts`: promotion bumps both versions and emails a new link, a cookie issued before promotion no longer resolves to any viewer, demotion is effective on the next request, a co-organizer may demote themself, change of email requires an address not on the poll and clears `emailVerifiedAt` and `userId`, reset link invalidates the old link and cookies, removing a participant on a sign-up sheet cancels their bookings first, each change writes activity naming the actor
- [X] T092 [P] [US6] Table-driven test `packages/trpc/server/routers/viewer/polls/manage/authorization.test.ts`: every `manage.*` procedure called as participant, anonymous, embed-scoped owner and embed-scoped co-organizer is refused and changes nothing; `saveAnswers` with an extra `role` or `email` key from a recognised participant fails as a whole; `delete` and `duplicate` refused for a co-organizer; participant and time ids from another poll → `NOT_FOUND`
- [X] T093 [P] [US6] Unit tests for `sanitizeSpreadsheetCell` in `packages/lib/csvUtils.test.ts` (leading `=`, `+`, `-`, `@`, tab, carriage return; existing quoting preserved) and for `PollExportService` in `packages/features/polls/services/PollExportService.test.ts`
- [X] T094 [P] [US6] Playwright test `apps/web/playwright/polls/co-organizer.e2e.ts` for quickstart scenarios 6 and 10, including a name containing HTML markup shown as text in the grid, the activity list and the co-organizer email

### Implementation for User Story 6

- [X] T095 [US6] Add organizer operations to `packages/features/polls/services/PollParticipantService.ts`: `updateParticipant` (name, comment, answers of any row of this poll, allowed after the deadline), `changeEmail`, `setRole`, `resetLink`, `removeParticipant`, applying the version changes in the R6 table to data-model.md `PollParticipant.linkVersion` and `PollParticipant.sessionVersion`, the uniqueness of data-model.md `PollParticipant.email`, the allowed values of data-model.md `PollParticipant.role`, and writing `ROW_EDITED_BY_ORGANIZER`, `EMAIL_CHANGED`, `CO_ORGANIZER_ADDED`, `CO_ORGANIZER_REMOVED`, `LINK_RESET`, `PARTICIPANT_REMOVED` activity with actor and target name snapshots (data-model.md `PollActivity.data` never contains links or cookie values)
- [X] T096 [P] [US6] Create the "You're now a co-organizer" email: `packages/emails/templates/poll-co-organizer-email.ts`, `packages/emails/src/templates/PollCoOrganizerEmail.tsx` (owner's name, poll title, newly issued link) and its send function in `packages/emails/email-manager.ts`
- [X] T097 [US6] Add `manage.updateParticipant`, `manage.changeEmail`, `manage.setRole`, `manage.resetLink`, `manage.removeParticipant` and `manage.activity` as handler + schema pairs in `packages/trpc/server/routers/viewer/polls/manage/` (strict inputs; `activity` paginated newest first)
- [X] T098 [P] [US6] Add `sanitizeSpreadsheetCell` to `packages/lib/csvUtils.ts` (applied before the existing quoting; used only by the polls export, R17)
- [X] T099 [US6] Implement `PollExportService` in `packages/features/polls/services/PollExportService.ts` with module and `PollExportService.container.ts` in `packages/features/polls/di/`, and `manage.export` in `packages/trpc/server/routers/viewer/polls/manage/export.handler.ts` and `export.schema.ts` (CSV text built on the server, every cell sanitised)
- [X] T100 [US6] Extend `apps/web/modules/polls/components/ManagementPanel.tsx` and `PollGrid.tsx`: row menu (edit row, change email, make or remove co-organizer, reset link, remove), "Co-organizer" badge, export button, and owner-only controls driven by `capabilities` from the organizer payload so co-organizers get no delete or duplicate; create `apps/web/modules/polls/components/ActivityList.tsx`; add this phase's strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: A co-organizer without an account can go from the notification email to a finalized poll (SC-010)

---

## Phase 9: User Story 7 - Check against my calendar (Priority: P3)

**Goal**: A participant pastes a calendar subscription link (or uses their connected calendars) and gets No pre-filled for overlapping times and Yes for the rest; the fetch reaches only public destinations or admin-allowed hosts and never returns received content.

**Independent Test**: A calendar with one overlapping event pre-fills that time No and the others Yes with nothing saved; a web page address gives the helpful hint with none of the page's content (quickstart scenario 7).

### Tests for User Story 7

- [X] T101 [P] [US7] Address-table tests in `packages/features/polls/lib/calendar-check/isPublicAddress.test.ts`: public IPv4 and IPv6, each non-public family listed in calcheck "Destination rules" 4, IPv4-mapped forms, NAT64, 6to4, Teredo, bracketed IPv6 and numeric host forms normalised by the URL parser
- [X] T102 [P] [US7] Fetcher suite in `packages/features/polls/lib/calendar-check/SafeCalendarFetcher.test.ts` against local test servers and a stub resolver, covering every case in calcheck "Tests that define this contract": mixed public/private resolution refused, exactly one lookup per hop, redirects to private / instance / `http:` / four in a row → `UNREADABLE` with no connection to the refused target, allow-listed internal host works, slow server, endless body, oversized `Content-Length`, compressed response, `webcal://` rewrite, URL credentials and non-default ports refused
- [X] T103 [P] [US7] Parser and classifier tests in `packages/features/polls/lib/calendar-check/getBusyRangesFromIcs.test.ts` and `classifyFailure.test.ts`: overlap detection, unbounded high-frequency recurrence stays within the event, iteration and time budgets, parity with `packages/app-store/ics-feedcalendar/lib/CalendarService.ts` on shared fixtures, HTML sign-in page → `WEB_PAGE` with no body text in the result, status-to-reason mapping
- [X] T104 [P] [US7] Service tests in `packages/features/polls/services/PollCalendarCheckService.test.ts` and `PollOwnerConflictsService.test.ts`: preconditions (feature on, admin switch, poll open, viewer may answer; unrecognised viewer on `INVITED` refused), per-poll window and two-at-once limits, connected calendars require a session, nothing is written to answers, log lines contain host/outcome/duration/bytes only and never the URL, owner gets event details while a co-organizer gets booleans only
- [X] T105 [P] [US7] Playwright test `apps/web/playwright/polls/calendar-check.e2e.ts` for the quickstart scenario 7 table using a local fixture server

### Implementation for User Story 7

- [X] T106 [P] [US7] Implement `packages/features/polls/lib/calendar-check/isPublicAddress.ts` with `ipaddr.js` as an "is public unicast" test, not a block-list (R11 rule 3)
- [X] T107 [P] [US7] Implement `packages/features/polls/lib/calendar-check/classifyFailure.ts` mapping fetch and parse outcomes to the six reason codes of calcheck
- [X] T108 [P] [US7] Implement `packages/features/polls/lib/calendar-check/getBusyRangesFromIcs.ts` with `ical.js`, bounded by the limits table in calcheck and following the ICS Feed app's interpretation rules (R11 rule 7)
- [X] T109 [US7] Implement `packages/features/polls/lib/calendar-check/SafeCalendarFetcher.ts` on Node's `https` module per R11 rules 1–6 and calcheck "Destination rules" and "Limits": scheme, credential and port checks, instance host names refused, allow-list from data-model.md `PollSettings.allowedCalendarHosts`, resolve once and connect to the checked address through a custom `lookup` with the original host name for TLS, manual redirects (maximum 3) re-running every check, one 10-second deadline, 5 MB streaming cap, `Accept-Encoding: identity`, no cookies, no connection reuse, randomised delay before reporting a refused destination
- [X] T110 [US7] Implement `PollCalendarCheckService` in `packages/features/polls/services/PollCalendarCheckService.ts` with module and `PollCalendarCheckService.container.ts` in `packages/features/polls/di/`: preconditions including data-model.md `PollSettings.calendarCheckEnabled`, rolling per-poll window on data-model.md `Poll.calendarCheckWindowStart` and `Poll.calendarCheckCount`, at most 2 checks parsing per process, URL path or connected calendars through the existing `BusyTimesService`, Yes/No per time only, sets data-model.md `PollParticipant.usedCalendarCheck` for a recognised participant, one log line per check as in calcheck "Logging"
- [X] T111 [US7] Add `checkCalendar` in `packages/trpc/server/routers/viewer/polls/checkCalendar.handler.ts` and `checkCalendar.schema.ts` (mutation so the URL travels in the body; strict input `url` or `useConnected: true`; rate-limited; output exactly the two shapes in calcheck)
- [X] T112 [US7] Implement `PollOwnerConflictsService` in `packages/features/polls/services/PollOwnerConflictsService.ts` with module and container in `packages/features/polls/di/` (live fetch following `calendarOverlay.handler.ts`; never exposes `credential.key`), and `manage.ownerConflicts` in `packages/trpc/server/routers/viewer/polls/manage/ownerConflicts.handler.ts` and `ownerConflicts.schema.ts` with two distinct strict output schemas and a rate limit (R19)
- [X] T113 [US7] Create `apps/web/modules/polls/components/CalendarCheckDialog.tsx` (paste link, "Use my connected calendars" for signed-in users, pre-fill into the unsaved answer row, "We couldn't read this as a calendar" plus one fixed hint per reason), offer it from `AnswerRow.tsx` only when `calendarCheckAvailable`, show owner conflicts or co-organizer conflict flags per time in `ManagementPanel.tsx`, and add this phase's strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: The calendar check works and never contacts a non-public destination that is not allow-listed (SC-008)

---

## Phase 10: User Story 8 - Booking page link, embed and administration (Priority: P3)

**Goal**: An owner can opt an eligible poll into their public booking page; a poll can be embedded with participant functions only; the instance admin can switch the feature off and set limits; the owner's Polls list offers every owner action.

**Independent Test**: Opt a poll in and see the link under its event type; Hidden, invited-only and non-opted polls never appear; turn the feature off and poll pages stop working (quickstart scenario 8).

### Tests for User Story 8

- [X] T114 [P] [US8] Unit tests extending `packages/features/polls/services/PollService.test.ts`: `setShowOnBookingPage` owner only and only when every condition of data-model.md `Poll.showOnBookingPage` holds, reset to false when any condition changes, eligible-poll query returns the most recent eligible poll per event type and none for hidden event types, Hidden, invited-only, closed or past-deadline polls
- [X] T115 [P] [US8] Unit tests for the admin procedures in `packages/trpc/server/routers/viewer/polls/admin/updateSettings.handler.test.ts`: non-admin refused, limits validated, host entries with a scheme, path or wildcard rejected, stats contain no participant data
- [X] T116 [P] [US8] Playwright test `apps/web/playwright/polls/booking-page-and-admin.e2e.ts` for quickstart scenario 8 steps 1, 2, 5, 6 and a cross-origin mutation attempt (step 4), plus list actions for own polls only, checked with a second user
- [X] T117 [P] [US8] Embed test `packages/embeds/embed-core/playwright/tests/polls.e2e.ts` (the `@calcom/embed-core` Playwright project only collects tests under `packages/embeds/embed-core/`; run with `yarn e2e:embed --grep polls`) for quickstart scenario 8 step 3: participant functions work in the embed, no management controls for the signed-in owner, the non-embed page refuses framing, the embed cookie has the attributes in links

### Implementation for User Story 8

- [X] T118 [US8] Add `setShowOnBookingPage` and the reset-on-change rule to `packages/features/polls/services/PollService.ts`, an eligible-polls-by-owner lookup to `packages/features/polls/repositories/PollRepository.ts`, and the procedure in `packages/trpc/server/routers/viewer/polls/setShowOnBookingPage.handler.ts` and `setShowOnBookingPage.schema.ts`
- [X] T119 [US8] Load the eligible poll `publicId` per public event type in `apps/web/server/lib/[user]/getServerSideProps.ts` (only when the `polls` flag is on, conditions re-checked at render) and render "Vote on a time →" in `apps/web/modules/users/views/users-public-view.tsx`, restructuring the event type row so the link is not nested inside the row link (R16)
- [X] T120 [US8] Create the embed page `apps/web/app/(booking-page-wrapper)/poll/[publicId]/embed/page.tsx` rendering `poll-page-view` in participant-only mode, set and read the embed-scoped cookie (`__Host-cal-poll-e-{publicId}`) in the `saveAnswers`, `claim`, `redeemLink` and `forget` handlers in `packages/trpc/server/routers/viewer/polls/` when the request comes from the embed route, and register the poll route with the existing embed mechanism (embed snippet generator) so it can be embedded
- [X] T121 [US8] Add `admin.getSettings`, `admin.updateSettings` (also toggles the `polls` flag) and `admin.stats` (aggregates of R20 for SC-011) as handler + schema pairs with `authedAdminProcedure` in `packages/trpc/server/routers/viewer/polls/admin/`
- [X] T122 [US8] Create `apps/web/modules/polls/views/polls-admin-view.tsx` and `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx` (admin check in `page.tsx`; feature switch, the two limits, calendar check switch, allowed hosts, figures) and add its entry to the admin settings navigation
- [X] T123 [US8] Complete the Polls list in `apps/web/modules/polls/views/polls-list-view.tsx` (edit, close, export CSV, "Show on my booking page" toggle for eligible polls) and show the `OPEN_POLL_LIMIT` and `PARTICIPANT_LIMIT` messages wherever polls, rows or invitations are created in `apps/web/modules/polls/`; add this phase's strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: All user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories and the proof steps the plan and quickstart require

- [X] T124 [P] Audit every poll page and email for plain-text rendering and length limits (FR-032): add a markup-in-title/description/comment/invitation-message case to `apps/web/playwright/polls/create-and-answer.e2e.ts` and unit tests for the email components in `packages/emails/src/templates/Poll*.test.tsx`
- [X] T125 [P] Audit operational logging in `packages/features/polls/services/` (FR-061, R20): poll created, finalized, claim and calendar check each log ids, outcome and duration, and no log line, activity entry or task payload contains an email address, a personal link, a cookie value or a pasted URL; add assertions to the service tests where missing
- [X] T126 [P] Add a load script `packages/features/polls/services/PollClaimService.load.integration-test.ts` for SC-005 (400 participants claiming within two minutes: no time over capacity, 95% of claim responses under 300 ms) and record the measured figures in the PR description
- [X] T127 Verify every `apps/web` poll page, tab and menu entry responds 404 or is hidden with the `polls` flag off, and that existing poll bookings still open (quickstart scenario 8 step 6); fix gaps in the affected `page.tsx` files under `apps/web/app/`
- [ ] T128 Run `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn test packages/features/polls` and `VITEST_MODE=integration yarn test packages/features/polls`; fix type errors before test failures; confirm 80%+ coverage of the new code in `packages/features/polls/` and `packages/trpc/server/routers/viewer/polls/`
  - Implementation note: type check, Biome and the unit tests were run (see completion report). Not run: the integration suite (no Postgres in the implementation environment) and a coverage measurement. `yarn type-check:ci` stops at `@calcom/trpc#build` on two errors that exist without this feature (`type BookingAuditTaskConsumerPayload = string` in `packages/features/tasker/tasker.ts`).
- [ ] T129 Run all ten scenarios of `specs/001-meeting-polls/quickstart.md` against a local instance with the task runner active and fix what fails
  - Implementation note: not run. The implementation environment has no database, browser or task runner; the Playwright files for the scenarios are written but unexecuted.
- [ ] T130 Split the work into the 14 draft PRs of plan.md "Delivery sequence" (each under 500 lines and 10 code files, conventional-commit titles, all behind the `polls` flag) and list in the first PR description the open points from plan.md "Risks and open points for design review"
  - Implementation note: not done. The implementation step was instructed to leave all changes uncommitted in the working tree, so no branches or PRs were created.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **US1 (Phase 3)**: depends on Foundational only
- **US2 (Phase 4)**: depends on Foundational; needs answers to finalize, so in practice follows US1
- **US3 (Phase 5)**: depends on US1 (`saveAnswers`, `redeemLink`, poll page)
- **US4 (Phase 6)**: depends on US1 (poll page, editor) and on T045–T050 of US2 (`BookingRepository` method, `PollBookingService`, side-effects service and task)
- **US5 (Phase 7)**: depends on US1; uses `requestLink` from US3 (T066) for the invited-only plain link and `ManagementPanel` from US2 (T056)
- **US6 (Phase 8)**: depends on US1 and on `ManagementPanel` (T056); `removeParticipant` on sign-up sheets uses `PollClaimService` from US4 when present
- **US7 (Phase 9)**: depends on US1; the owner-conflicts part uses `ManagementPanel` (T056)
- **US8 (Phase 10)**: depends on US1; the embed claim path uses US4, list export uses US6 (T099), list close uses US2 (T055)
- **Polish (Phase 11)**: after all desired stories

### User Story Completion Order

```text
Setup → Foundational → US1 ─┬→ US2 ─┬→ US4
                            │       ├→ US5 (also needs US3)
                            │       ├→ US6
                            │       └→ US7 (owner conflicts)
                            ├→ US3
                            └→ US8 (complete after US2, US4, US6)
```

P1 stories (US1, US2, US3) are the release floor. US3 is a separate phase for testing, but its fail-closed rule (an existing email never writes or grants access) is already in US1 (T027), so no intermediate build allows a takeover.

### Within Each User Story

- Tests first, failing, then implementation; both in the same PR
- Repositories → services and DI → emails → tRPC handlers → hooks → components → views and pages → strings
- A story is complete when its checkpoint and its quickstart scenario pass

### Parallel Opportunities

- Setup: T002, T003, T004 together
- Foundational: T008, T009, T010 together after T006; T013 and T016 at any time; T021 alongside the router work
- Every story's test tasks marked [P] together
- US1: T028, T032, T033, T036, T037 together once T026–T027 exist
- US2: T051 and T053 alongside T045–T048
- US7: T106, T107, T108 together before T109
- After US2: US4, US5, US6 and US7 can be staffed in parallel; they touch `ManagementPanel.tsx`, `poll-page-view.tsx`, `poll-editor-view.tsx`, `email-manager.ts` and `common.json` in common, so merge those files in story order

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Unit tests for PollService in packages/features/polls/services/PollService.test.ts"
Task: "Unit tests for PollParticipantService.saveAnswers in packages/features/polls/services/PollParticipantService.test.ts"
Task: "Integration test in packages/features/polls/services/PollParticipantService.integration-test.ts"
Task: "Playwright test apps/web/playwright/polls/create-and-answer.e2e.ts"

# Independent UI and email pieces together, once the services exist:
Task: "Personal link email in packages/emails/templates/poll-personal-link-email.ts"
Task: "tRPC hooks in apps/web/modules/polls/hooks/"
Task: "PollTimePicker in apps/web/modules/polls/components/PollTimePicker.tsx"
Task: "PollGrid and AnswerRow in apps/web/modules/polls/components/"
```

## Parallel Example: User Story 7

```bash
Task: "isPublicAddress in packages/features/polls/lib/calendar-check/isPublicAddress.ts"
Task: "classifyFailure in packages/features/polls/lib/calendar-check/classifyFailure.ts"
Task: "getBusyRangesFromIcs in packages/features/polls/lib/calendar-check/getBusyRangesFromIcs.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational (identity, authorisation and per-viewer payloads are not optional even for the MVP)
3. Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart scenario 1; keep the `polls` flag off on shared instances until US2 and US3 are in

US1 alone demonstrates the core loop. The feature is not fit for beta without US2 (the booking is the reason to run the poll here) and US3 (the duplicate and takeover rules), so the first releasable scope is US1 + US2 + US3.

### Incremental Delivery

1. Setup + Foundational → foundation ready (plan PRs 1–4)
2. US1 → validate (PRs 5–6)
3. US2 → validate (PRs 7–9); US3 → validate → **P1 complete, beta candidate**
4. US4 (PR 10) → US5 (PR 11) → US6 (PR 12), each validated with its quickstart scenario
5. US7 (PR 13) → US8 (PR 14)
6. Polish, then switch the flag on by default

### Parallel Team Strategy

1. Everyone on Setup + Foundational
2. One developer on US1, then US3; a second starts US2's booking plumbing (T045–T050), which does not depend on US1's UI
3. After US2: one developer each on US4, US5 + US6, US7; US8 last

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task
- Decisions made without anyone available to confirm, to be checked at review:
  - **Tests are included**, because plan.md names a proof for each security requirement and the repository requires coverage of new code
  - **US3's fail-closed rule is implemented in US1** (T027); US3 adds the emailed-link flow, throttles, first confirmation and pending answers
  - **Owner delete and duplicate are in US1** (plan delivery step 5); close is in US2, export in US6, and US8 finishes the list
  - **Admin procedures are in US8** with the admin page, not in plan step 2; `PollSettingsService` itself is foundational because limits are enforced from US1
  - **`BookingAuditSource.POLL` is added in US2** (T046), where it is first used, as its own migration per data-model.md "Migration plan"
- `.specify/memory/constitution.md` is an unfilled template; the gates used are the repository rules listed in plan.md "Constitution Check"
- Schema changes (T005–T007, T046) and changes to shared booking code (T045, T050, T076) are "ask first" in `CLAUDE.md`; nobody was available, so approval is needed before those PRs merge
- Never weaken a strict input or output schema to make a test pass; an unexpected key is a finding
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
