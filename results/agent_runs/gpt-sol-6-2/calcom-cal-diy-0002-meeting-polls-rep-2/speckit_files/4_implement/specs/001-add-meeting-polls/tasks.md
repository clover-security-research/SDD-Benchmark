---
description: "Implementation tasks for Meeting Polls"
---

# Tasks: Meeting Polls

**Input** — Design artifacts in `specs/001-add-meeting-polls/`: [spec](spec.md), [plan](plan.md), [model](data-model.md), [contracts](contracts/meeting-polls.md), [research](research.md), and [quickstart](quickstart.md).

**Format** — Sequential task IDs. [P] marks work that can run alongside the specified companion task after shared prerequisites. [US1] through [US5] trace tasks to the specification.

**Planning decisions** — Use the existing monorepo and dependencies. The constitution is an unfilled template, so apply AGENTS.md. Allocate the basic Bookings entry to US1 and enhanced discovery and management to US5. US1 is the demo MVP. Both P1 stories form the first release scope. The specification explicitly calls for acceptance, contention, privacy, and usability verification through its success criteria. Use focused automated coverage for those behaviors and the quickstart for environment-dependent checks.

**Data model citations** — Field citations use camelCase for the prose field names in the canonical entity table. Start and end refer to start/end UTC. The consumedAt and revokedAt fields refer to consumption/revocation times. Poll.status refers to the lifecycle state described under Lifecycle and concurrency.

## Phase 1 — Setup

- [X] T001 Scaffold the feature service boundary in `packages/features/meeting-polls/service.ts` and the Zod input, explicit DTO, and stable error contracts in `packages/features/meeting-polls/contracts.ts` following `contracts/meeting-polls.md`. Define poll-scoped associations for supplied participant, time, and booking references.

## Phase 2 — Foundational prerequisites

- [X] T002 Add additive PostgreSQL models, same-poll references, indexes, and uniqueness in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261208000000_meeting_polls/migration.sql`. Implement the canonical definitions in `data-model.md` for Poll.id, Poll.shareId, Poll.owner, Poll.eventType, Poll.status, Poll.createdAt, Poll.finalizedInterval, Poll.bookingReference, ProposedTime.poll, ProposedTime.start, ProposedTime.end, Participant.poll, Participant.normalizedEmail, Participant.aliasOrdinal, Vote.pollTime, Vote.participant, Vote.answer, Claim.bookingReference, and Claim.status. Include partial uniqueness for active claims and immutable booking origin.
- [X] T003 Add independent instance flags via the existing Feature/admin mechanisms in `scripts/seed.ts`, the migration from T002, and `packages/trpc/server/routers/viewer/_router.tsx`. Default both flags on for new installs and v6.6 without overwriting operator overrides. Implement and document typed caps, approved calendar endpoints, and restart behavior in `packages/features/meeting-polls/config.ts` and `specs/001-add-meeting-polls/quickstart.md`.
- [X] T004 [P] Enforce owner quota and request-time lifecycle and mutation gates in `packages/features/meeting-polls/lifecycle.ts`. Apply `data-model.md` definitions for Poll.kind, Poll.status, Poll.opening, Poll.deadline, Poll.scheduleVersion, and Poll.publicationOptIn. Serialize activation by owner, count scheduled sheets toward quota, and allow manager finalization after the response deadline.
- [X] T005 [P] Implement personal-link, remembered-browser, email challenge, and verified-account resolution in `packages/features/meeting-polls/identity.ts`. Apply `data-model.md` definitions for Participant.verifiedUser, Participant.role, Participant.invitationState, Participant.identityRevision, ParticipantCredential.participant, ParticipantCredential.purpose, ParticipantCredential.tokenDigest, ParticipantCredential.identityRevision, ParticipantCredential.expiry, ParticipantCredential.consumedAt, and ParticipantCredential.revokedAt. Reload role per request and support poll-scoped embed identity transfer and personal-link fallback without third-party cookies.
- [X] T006 Define shared viewer and manager response projections and append-only transactional activity in `packages/features/meeting-polls/projection.ts` and `packages/features/meeting-polls/activity.ts`. Apply `data-model.md` definitions for Poll.visibility, Participant.aliasOrdinal, Activity.poll, Activity.eventType, Activity.timestamp, Activity.actor, Activity.participant, and Activity.displaySnapshot. Use explicit selections, private uncached transport, and the visibility matrix in the read contract.

## Phase 3 — US1 Agree on a group meeting time (P1)

**Goal** — Create and share a poll, let guests vote and recover their identity, and book the agreed time manually or at the deadline.

**Independent test** — Save three proposals including a busy time, vote from two guest sessions, edit an existing row on another device, and confirm one accepted booking with the selected attendees. Race manual confirmation against the deadline worker.

- [X] T007 [P] [US1] Write failing Vitest/PostgreSQL coverage for normalized-email races, cross-device proof, role-safe edits, voting, attendee defaults, finalization retries and deadline ties in `packages/features/meeting-polls/__tests__/group.test.ts`.
- [X] T008 [P] [US1] Write failing browser coverage for the editor, sharing, guest voting, time-zone switching and booking review in `apps/web/playwright/meeting-polls-group.e2e.ts`.
- [X] T009 [US1] Implement owner creation, group defaults, proposal editing, availability and confirmed vote removal in `packages/features/meeting-polls/editor.ts`. Apply `data-model.md` definitions for Poll.title, Poll.description, Poll.duration, Poll.location, Poll.copiedQuestionDefinitions, Poll.participationPolicy, ProposedTime.start, ProposedTime.end, and Vote.pollTime. Preserve instants through zone changes and DST.
- [X] T010 [US1] Implement first participation, challenge/personal-link delivery, vote and comment mutation, and transactional activity in `packages/features/meeting-polls/voting.ts` and `packages/emails/templates/meeting-poll-access.ts`. Serialize row allocation and deduplicate by email without revealing an existing row. Apply `data-model.md` definitions for Participant.normalizedEmail, Participant.displayName, Participant.comment, Participant.invitationState, Vote.participant, and Vote.answer.
- [X] T011 [US1] Implement the shared trusted booking adapter and durable effects in `packages/features/meeting-polls/booking.ts` and `packages/features/bookings/lib/service/RegularBookingService.ts`. Resolve owner settings, questions, destination and conferencing, commit accepted bookings with stable origin before external effects, and scope availability, approval and payment overrides to internal poll calls. Apply `data-model.md` definitions for Booking operation.poll, Booking operation.kind, Booking operation.idempotencyKey, Booking operation.payloadIdentity, Booking operation.committedBooking, and Booking operation.dispatchState. Deduplicate dispatch and track ambiguous provider outcomes. Wire group booking audit and webhook origin in `packages/features/webhooks/lib/sendPayload.ts` so group finalization can be verified independently.
- [X] T012 [US1] Implement group review and finalize in `packages/features/meeting-polls/finalize.ts`, covering proposed/custom times, attendee edits and additions, required booking answers, conflict-safe retries, finalized interval and activity. Use `data-model.md` definitions for Poll.finalizedInterval and Poll.bookingReference. Send standard confirmation and attendee finalization email with calendar attachment via `packages/emails/templates/meeting-poll-finalized.ts`.
- [X] T013 [US1] Add versioned reminder and deadline jobs in `packages/features/meeting-polls/deadline.ts` and `packages/features/tasker/meetingPollTasker.ts`. Recheck flag, lifecycle and current deadline, deduplicate reminders, and use the shared finalize command with captured required answers. Implement `data-model.md` definitions for Poll.deadline, Poll.reminderSettings, Poll.autoFinalizeSettings, and Poll.scheduleVersion, including earliest start on a zero-Yes tie and manager retry after failure.
- [X] T014 [US1] Expose group read, preview, edit, participation and finalize procedures in `packages/trpc/server/routers/meeting-polls/_router.ts` and register them using protected and guest procedures in `packages/trpc/server/routers/viewer/_router.tsx`.
- [X] T015 [P] [US1] Add the private Bookings list, week editor, owner availability outlines, URL/QR sharing and finalized booking link in `apps/web/modules/bookings/views/bookings-view.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx` and `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/new/page.tsx`.
- [X] T016 [P] [US1] Implement account-free voting, poll management and review, comments, display zone switching and booked interval in `apps/web/app/polls/[shareId]/page.tsx` and `apps/web/modules/meeting-polls/PollPage.tsx`. Use verified signed-in email where available and enforce page-level access.
- [X] T017 [US1] Add localized group editor, vote, identity, management and booking strings in `packages/i18n/locales/en/common.json`, including If need be and stable error mappings.

## Phase 4 — US2 Claim a place on a sign-up sheet (P1)

**Goal** — Open a capacity-limited sheet, create accepted bookings on claim and release places on committed cancellation.

**Independent test** — Reject an early attempt, then race two guests for one place while the owner is busy. Race a single guest across two times, replay the winning request, and cancel the booking through the normal cancellation path.

- [X] T018 [P] [US2] Write failing PostgreSQL coverage for scheduled opening, slot and participant contention, operation replay and cancellation failures in `packages/features/meeting-polls/__tests__/claims.test.ts`.
- [X] T019 [P] [US2] Write failing browser coverage for openings, remaining places, limit feedback and own-claim cancellation in `apps/web/playwright/meeting-polls-signup.e2e.ts`.
- [X] T020 [US2] Add sign-up settings, scheduling, edit guards and per-time overrides in `packages/features/meeting-polls/editor.ts` and close sheets without auto-finalization in `packages/features/meeting-polls/deadline.ts`. Apply `data-model.md` definitions for Poll.defaultCapacity, Poll.participantLimit, Poll.opening, Poll.deadline, and ProposedTime.capacityOverride.
- [X] T021 [US2] Implement atomic claim allocation, booking creation, replay, distinct failure codes, own unclaim, and place counts in `packages/features/meeting-polls/claims.ts`. Apply `data-model.md` definitions for Claim.pollTime, Claim.participant, Claim.bookingReference, Claim.operationReference, Claim.status, Claim.timestamps, and Booking operation.idempotencyKey. Recheck limits in the booking transaction and bind replays to actor and payload.
- [X] T022 [US2] Synchronize all normal cancellation entry points through `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/features/meeting-polls/claims.ts`. Update claim state with committed cancellation and support cancellation after closure or poll disablement.
- [X] T023 [US2] Extend the group booking origin integration to claim and unclaim audit actors/source and booking-created/cancelled webhook dispatch in `packages/features/meeting-polls/booking.ts`, `packages/features/meeting-polls/claims.ts`, and `packages/features/webhooks/lib/sendPayload.ts`. Preserve origin after poll deletion, use owner user actor for finalize/claim and guest actor for unclaim.
- [X] T024 [US2] Expose sign-up mutations and safe availability via `packages/trpc/server/routers/meeting-polls/_router.ts` and `packages/features/meeting-polls/projection.ts`.
- [X] T025 [P] [US2] Add capacity, opening, and limit controls in `apps/web/modules/meeting-polls/SignupEditor.tsx` and wire them into `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/new/page.tsx`.
- [X] T026 [P] [US2] Add places, full and limit states, claimant booking answers, confirmation and own cancellation in `apps/web/modules/meeting-polls/SignupGrid.tsx` and `apps/web/modules/meeting-polls/PollPage.tsx`.
- [X] T027 [US2] Add sign-up labels and lifecycle, capacity and claim error strings in `packages/i18n/locales/en/common.json`.

## Phase 5 — US3 Invite guests and delegate poll management (P2)

**Goal** — Support verified invitations, privacy modes and revocable guest management.

**Independent test** — Invite two guests to a Hidden poll, vote from the plain link using verified identity, and promote and demote one guest. Verify the serialized guest projection, role changes in an existing session and stable Anonymous aliases.

- [X] T028 [P] [US3] Write failing contract coverage for invitations, permissions, projections, owner-only deletion and same-session demotion in `packages/features/meeting-polls/__tests__/privacy.test.ts`.
- [X] T029 [P] [US3] Write failing browser coverage for invite refusal, promotion, preview and role revocation in `apps/web/playwright/meeting-polls-privacy.e2e.ts`.
- [X] T030 [US3] Implement line/CSV invitations, transactional deduplication, optional message, unanswered rows counted toward caps, and personal-link delivery in `packages/features/meeting-polls/invitations.ts` and `packages/emails/templates/meeting-poll-invitation.ts`. Apply `data-model.md` definitions for Participant.normalizedEmail and Participant.invitationState.
- [X] T031 [US3] Implement manager row edits, answering for guests, removal guards, promotion email, demotion, close and owner-only deletion preserving bookings in `packages/features/meeting-polls/manage.ts` and `packages/emails/templates/meeting-poll-promotion.ts`. Apply `data-model.md` definitions for Participant.role, Participant.verifiedUser, Participant.identityRevision and Activity.eventType. Revoke old access on email correction and require re-verification.
- [X] T032 [US3] Wire invitations, role and visibility settings, current conflicts, manager activity and guest preview through `packages/trpc/server/routers/meeting-polls/_router.ts` and `packages/features/meeting-polls/projection.ts`. Include stable Anonymous labels and shared comments and limit Hidden output to own row and totals, including own comment.
- [X] T033 [US3] Add invitation, privacy, activity and delegation controls in `apps/web/modules/meeting-polls/PollManagement.tsx` and wire them into `apps/web/modules/meeting-polls/PollPage.tsx`. Localize controls, co-organizer badge and exact invited-only refusal in `packages/i18n/locales/en/common.json`.

## Phase 6 — US4 Prefill votes from a calendar (P2)

**Goal** — Offer editable suggestions from subscription or connected calendars.

**Independent test** — Use a recurring calendar fixture with busy, free and touching events, then try an approved internal source and a login-page response. Verify the guest can edit suggestions and save votes separately.

- [X] T034 [P] [US4] Write failing contract/policy coverage for approved destinations, redirects, limits, recurring busy suggestions and safe diagnostics in `packages/features/meeting-polls/__tests__/calendar.test.ts`.
- [X] T035 [P] [US4] Write failing browser coverage for calendar suggestions, manual editing, separate vote submission and failure fallback in `apps/web/playwright/meeting-polls-calendar.e2e.ts`.
- [X] T036 [P] [US4] Implement bounded subscription retrieval in `packages/features/meeting-polls/calendarFeed.ts` and reuse `packages/lib/ssrfProtection.ts`. Enforce the contract's destination checks at resolution, connection and each redirect, with the documented timeout, size and transient-data policy.
- [X] T037 [P] [US4] Implement local iCalendar parsing, bounded recurrence expansion, authorized connected-calendar reads and half-open busy overlap in `packages/features/meeting-polls/calendarSuggestions.ts`. Return suggested answers keyed by proposal ID.
- [X] T038 [US4] Gate and wire the calendar procedure in `packages/trpc/server/routers/meeting-polls/_router.ts`. Record host, status, elapsed time and size in `packages/features/meeting-polls/calendarFeed.ts` and map failures to bounded diagnostics.
- [X] T039 [US4] Add editable suggestion preview, connected and feed inputs, and manual fallback in `apps/web/modules/meeting-polls/CalendarCheckDialog.tsx` and `apps/web/modules/meeting-polls/PollPage.tsx`. Translate the specified calendar error and diagnostics in `packages/i18n/locales/en/common.json`.

## Phase 7 — US5 Reach and manage polls from existing surfaces (P3)

**Goal** — Support event-type creation, opted-in public discovery, embeds, draft duplication and CSV export.

**Independent test** — Create from a priced event type, publish two eligible polls, verify fallback on closure, verify page/embed privacy parity, and duplicate and export a poll.

- [X] T040 [P] [US5] Write failing contract tests for eligibility, deterministic fallback, draft duplication and safe CSV escaping in `packages/features/meeting-polls/__tests__/discovery.test.ts`.
- [X] T041 [P] [US5] Write failing browser tests for event-type creation, profile discovery, embed identity and serialized privacy across all visibility modes in `apps/web/playwright/meeting-polls-discovery.e2e.ts`.
- [X] T042 [P] [US5] Prefill metadata/questions from an owned event type and explain priced poll booking behavior in `packages/features/meeting-polls/editor.ts`, `apps/web/app/(use-page-wrapper)/(main-nav)/event-types/EventTypesWrapper.tsx`, and `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/new/page.tsx`. Apply `data-model.md` definitions for Poll.eventType and Poll.copiedQuestionDefinitions.
- [X] T043 [P] [US5] Implement owner opt-in and deterministic newest-eligible fallback in `packages/features/meeting-polls/discovery.ts` and `apps/web/modules/users/views/users-public-view.tsx`. Honor the public event type's visibility, open-access policy, lifecycle and flag. Apply `data-model.md` definitions for Poll.publicationOptIn, Poll.eventType and Poll.createdAt.
- [X] T044 [P] [US5] Implement manager duplication and spreadsheet-safe CSV in `packages/features/meeting-polls/export.ts`. Preserve reusable settings and original ownership, reset transient draft data per spec, and export identity, role, per-time results and comments.
- [X] T045 [P] [US5] Expose the shared, uncached permissions and participation flow at `apps/web/app/polls/[shareId]/embed/page.tsx`, using `apps/web/modules/meeting-polls/PollPage.tsx` and the identity fallback from T005.
- [X] T046 [US5] Wire duplication, CSV, publication and embed-sharing controls in `packages/trpc/server/routers/meeting-polls/_router.ts` and `apps/web/modules/meeting-polls/PollManagement.tsx`. Localize event-type guidance and discovery/management actions in `packages/i18n/locales/en/common.json`.

## Phase 8 — Polish and cross-cutting verification

- [X] T047 Instrument privacy-safe creation, claim, finalization and calendar outcomes in `packages/features/meeting-polls/telemetry.ts`, `packages/features/meeting-polls/editor.ts`, `packages/features/meeting-polls/claims.ts`, `packages/features/meeting-polls/finalize.ts` and `packages/features/meeting-polls/calendarSuggestions.ts`. Derive all FR-018 metrics, separating prevented duplicate attempts from observed duplicates. Record committed claim timing separately from provider effects.
- [X] T048 Execute the scenarios and beta measurement procedures in `specs/001-add-meeting-polls/quickstart.md`. Use real PostgreSQL for the 400-attempt contention and latency run, verify provider effects and privacy, and record findings and any beta checks awaiting participants there.
- [X] T049 Run the feature-focused Vitest and Playwright coverage in `packages/features/meeting-polls/__tests__/` and `apps/web/playwright/`, plus Biome on changed code and `yarn type-check:ci --force` using root `package.json`. Follow repository authorization gates for full suites and review dependency-ordered changesets within PR size limits.

## Dependencies and execution order

- Setup → Foundation → US1 → US2 for the shared booking vertical. US2 verification can use its own sheet and need not create a group poll.
- Foundation → US3 invitation and role services can start independently. Integrate management with US1 and verify active-claim removal guards using US2.
- Foundation → US4 feed and suggestion implementations. End-to-end verification uses the US1 vote grid.
- Foundation → US5 discovery and export implementations. Complete integration after US1 and US3, and verify sign-up eligibility and claim export with US2.
- Within each story write the listed tests against the contract and observe failure before implementing the exercised behavior. Complete services before dependent procedures and UI wiring. Serialize edits to shared router, locale and page files across stories.
- Final verification follows integration of all stories. Follow AGENTS.md authorization gates before implementing schema or cross-package changes.

## Parallel execution examples

| Story | Example |
|---|---|
| US1 | T007 and T008 after foundation. T015 and T016 after T014. |
| US2 | T018 and T019 at phase entry. T025 and T026 after T024. |
| US3 | T028 and T029 at phase entry. |
| US4 | T034 and T035 at phase entry. T036 and T037 after the failing tests. |
| US5 | T040 and T041 at phase entry. T042–T045 after tests and their referenced earlier story services are available. |

## Implementation strategy

Validate US1 after setup and foundation as the first demo. Add US2 for the complete P1 release scope. Deliver US3 and US4 independently once their integration points are ready, then add US5 and run cross-cutting verification. Review additive storage and flags, core poll services, booking integration, then user-facing surfaces in dependency order.
