---
description: "Implementation tasks for Booking Replies"
---

# Tasks: Booking Replies

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/booking-replies.md) and [quickstart](quickstart.md). Paths below are relative to the repository root. New service and test filenames are proposed implementation targets.

## Phase 1 — Setup

- [ ] T001 Prepare the PostgreSQL, SMTP catcher, private MTA, calendar, payment and webhook fixtures in `specs/001-booking-replies/quickstart.md`. Confirm implementation approvals for cross-package changes, additive schema and the reviewed streaming MIME parser before adding it to `packages/features/package.json` and updating `yarn.lock`.

## Phase 2 — Shared prerequisites

- [ ] T002 Add the shared tables, indexes, foreign keys and uniqueness rules from [data-model.md](data-model.md) to `packages/prisma/schema.prisma`. Migrate additively in `packages/prisma/migrations/20270125000000_booking_replies/migration.sql` and regenerate Prisma. Implement data-model.md fields `Booking.replyToken`, `User.allowBookingReplies` and `EventType.allowBookingReplies`, retaining compatibility with existing rows.
- [ ] T003 [P] Register the operational flag in `packages/features/flags/config.ts` and implement the four-part gate in `packages/features/bookings/booking-replies/gate.ts`, including missing event types, send-time evaluation and worker rechecks during rollback.
- [ ] T004 [P] Implement durable receipt, logical work and recipient work claims in `packages/features/bookings/booking-replies/workRepository.ts` using data-model.md fields `Inbound delivery.status`, `Inbound delivery.lease`, `Inbound delivery.nextAttemptAt`, `Logical reply and work item.optional entryId`, `Recipient outbox.state` and `Recipient outbox.lease`. Persist intake before acknowledgment, use conditional leases and recover overdue work via `packages/features/tasker/tasks/index.ts` and `apps/web/app/api/tasks/cron/route.ts`. Queue IDs only, follow the retry schedule and retain terminal errors. Map the remaining record fields per data-model.md (`Inbound delivery.attempt`, `Logical reply and work item.normalized content while pending`, `Logical reply and work item.stable operation ID`, `Logical reply and work item.disposition`, `Recipient outbox.attempt`, `Recipient outbox.last error`).
- [ ] T005 Provide a working Postmark ingress for the MVP in `packages/features/bookings/booking-replies/postmark.ts` and `apps/web/app/api/booking-replies/inbound/[source]/route.ts`. Implement the contract's source-specific Basic authentication, bounded JSON input, normalized envelope and headers, attachment counts and durable acceptance/error responses. Persist data-model.md fields `Inbound delivery.Provider`, `Inbound delivery.provider delivery ID if supplied` and `Inbound delivery.nullable bookingId`. Keep request bodies and credentials out of logs. Map the remaining record fields per data-model.md (`Inbound delivery.receivedAt`, `Inbound delivery.From`, `Inbound delivery.envelope/To/Cc`, `Inbound delivery.subject`, `Inbound delivery.authentication summary`).

## Phase 3 — US1 · Reach the people on a booking (P1, MVP)

**Goal** — Continue a booking conversation from lifecycle mail, a relay or host details.

**Independent test** — Exchange two turns among host, attendee and guest. Compare individual inboxes, counts and pages. Reply from a forwarded outside address and verify only the host receives and sees it.

- [ ] T006 [P] [US1] Specify routing, transport, retry, quota and privacy acceptance cases with Postmark fixtures and captured mail in `packages/features/bookings/booking-replies/booking-replies-mail.test.ts`, including distinct legacy bookings, simultaneous first sends and interrupted fan-out.
- [ ] T007 [P] [US1] Specify host post, scoped participant reads, outsider history, pagination and count parity in `apps/web/playwright/booking-replies-conversation.e2e.ts`. Exercise a shared URL without recipient proof.
- [ ] T008 [US1] Implement stable Reply-To, once-only numeric subject suffix and pre-handoff reference storage in `packages/emails/email-manager.ts`, `packages/emails/templates/_base-email.ts`, `packages/emails/workflow-email-service.ts` and `apps/web/app/api/cron/bookingReminder/route.ts`. Cover every enabled lifecycle recipient and scheduled send, preserve configured transport and disabled behavior. Apply data-model.md fields `Booking.replyToken`, `Mail reference.RFC Message-ID` and `Mail reference.direction`, including conditional legacy allocation. Map the remaining record fields per data-model.md (`Mail reference.bookingId`, `Mail reference.sent/received time`).
- [ ] T009 [US1] Normalize new Unicode text in `packages/features/bookings/booking-replies/normalize.ts` and resolve bookings in `packages/features/bookings/booking-replies/resolve.ts`. Ignore automation and bounces first, strip quotes/signatures, convert HTML, discard attachments with count, ignore empty mail. Resolve envelope/To/Cc token, terminal number and inbound/outbound parent evidence per contract. Queue only the generic closure on unknown, conflicting, ambiguous or disabled matches. Deduplicate across sources, reject identity/content conflicts and retain tombstones per data-model.md `Logical reply and work item.Canonical identity`. Map the remaining record fields per data-model.md (`Inbound delivery.route method`, `Inbound delivery.logical message key`, `Inbound delivery.error code`).
- [ ] T010 [US1] Persist entries and original audience atomically in `packages/features/bookings/booking-replies/conversation.ts`. Classify account and verified secondary host addresses, participants and outsiders. Restrict outsider mail to host, intersect original audience with current authorization on every read and delivery, and restrict seated traffic to proven private scope pending US3. Apply data-model.md fields `Conversation entry.Booking FK`, `Conversation entry.source`, `Conversation entry.role`, `Conversation entry.nullable attendee FK`, `Conversation entry.original seat identity`, `Conversation entry.stripped plain text`, `Conversation entry.attachment count`, `Conversation entry.nullable command/outcome`, `Conversation entry.audience type`, `Entry audience.Entry FK` and `Entry audience.authorized host or scoped participant identity`. Map the remaining record fields per data-model.md (`Conversation entry.stable ID`, `Conversation entry.chronological timestamp`, `Conversation entry.claimed name/address`, `Conversation entry.mail reference`).
- [ ] T011 [US1] Allocate quota and queue individual recipients in `packages/features/bookings/booking-replies/relay.ts`. Exclude sender aliases and duplicate destinations. Implement data-model.md fields `Daily relay allocation.bookingId`, `Daily relay allocation.UTC date`, `Daily relay allocation.count`, `Daily relay allocation.original entry ID allocation`, `Recipient outbox.Origin ID`, `Recipient outbox.purpose` and `Recipient outbox.recipient mailbox`. Preserve over-limit entries and their outcome under concurrency. Map the remaining record fields per data-model.md (`Recipient outbox.recipient scope`).
- [ ] T012 [US1] Render escaped fresh text, omission count, recipient-specific card, links and visible roster in `packages/emails/templates/booking-reply-email.ts`. Send individually via configured From with sender display and booking headers. Implement data-model.md `Recipient outbox.stable outgoing Message-ID` in `packages/features/bookings/booking-replies/sendRecipient.ts`, claim before handoff, record explicit acceptance and surface uncertain results for reconciliation without resending.
- [ ] T013 [US1] Register conversation.list, post and verify in `packages/trpc/server/routers/viewer/bookings/_router.tsx`. Implement contract inputs, host-only idempotent posting, rate-limited mailbox challenges and scoped participant sessions. Enforce audience before stable pagination and counting. Route host posts through the same entry and relay services.
- [ ] T014 [US1] Connect the chronological panel and composer in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`, participant view in `apps/web/modules/bookings/views/bookings-single-view.tsx` and visible count in `apps/web/components/booking/BookingListItem.tsx`. Translate labels and proof flows in `packages/i18n/locales/en/common.json`.

## Phase 4 — US2 · Act on a booking from the inbox (P1)

**Goal** — Execute entitled commands with the same effects as their web equivalents.

**Independent test** — Compare CANCEL, CONFIRM and DECLINE with equivalent web actions, including paid seats. Try an attendee CONFIRM, repeated proof and quoted commands. Check state, inboxes, financial effects and history.

- [ ] T015 [P] [US2] Specify command, proof and action parity cases in `packages/features/bookings/booking-replies/booking-replies-commands.test.ts`, including concurrent web decisions, challenge replay, ended bookings and retries after partial side effects.
- [ ] T016 [P] [US2] Specify paid multi-seat, final-seat and ambiguous legacy allocation outcomes in `packages/features/bookings/booking-replies/booking-replies-payments.test.ts`, comparing fees, refunds and surviving seats with web cancellation.
- [ ] T017 [US2] Parse exact first-word English commands after stripping in `packages/features/bookings/booking-replies/commands.ts`. Persist data-model.md fields `Command and confirmation.Unique logical reply`, `Command and confirmation.command`, `Command and confirmation.first-line reason`, `Command and confirmation.target seat`, `Command and confirmation.expected state`, `Command and confirmation.operation ID`, `Command and confirmation.challenge digest`, `Command and confirmation.expiry` and `Command and confirmation.consumedAt`. Bind proof to purpose, actor and scope. Use explicit POST or authenticated action, scanner-safe GET and atomic single-use claim. Map the remaining record fields per data-model.md (`Command and confirmation.booking`, `Command and confirmation.verified actor or claimed address`).
- [ ] T018 [US2] Record provable seat-to-charge allocations at payment creation and preserve them before removal in `packages/prisma/schema.prisma` and `packages/features/bookings/booking-replies/seatPaymentAllocation.ts`. Wire the payment creation callers. Use data-model.md `Payment.booking FK`. In `packages/features/bookings/lib/handleCancelBooking.ts` enforce existing actor, reason, deadline and payment rules, distinguishing single, remaining and final seats. Refuse ambiguous scope before mutation and never infer series cancellation.
- [ ] T019 [US2] Extract shared pending-request decisions from `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` into `packages/features/bookings/booking-replies/bookingDecision.ts`. Invoke decision and cancellation services from `packages/features/bookings/booking-replies/commands.ts` after rechecking entitlement, gate and state. Atomically claim transitions and persist effect intents, reconcile each calendar, notification, workflow, webhook and financial effect by operation and target while preserving web callers.
- [ ] T020 [US2] Extend `packages/features/booking-audit/lib/types/actionSource.ts` and `packages/features/bookings/booking-replies/commandOutcome.ts` for EMAIL_REPLY history using data-model.md `Command and confirmation.final result`. Persist one outcome per attempt independent of optional audit, project successful actions within audience, keep reasons private, relay disallowed text normally and send private explanations with only authorized links. Restrict pending decision controls to verified hosts.

## Phase 5 — US3 · Communicate within a workshop slot (P2)

**Goal** — Deliver slot announcements and support private or shared seat replies according to Show attendees.

**Independent test** — Use two seats in each of two slots. Toggle visibility, exchange a question and announcement, and compare inboxes, rosters, counts and historical pages after membership or visibility changes.

- [ ] T021 [P] [US3] Specify slot isolation, private answers, explicit announcements and changing access across sessions in `apps/web/playwright/booking-replies-seats.e2e.ts`.
- [ ] T022 [P] [US3] Specify per-recipient SMTP cards, links, quoted content and roster privacy for both visibility modes in `packages/features/bookings/booking-replies/booking-replies-seats.test.ts`.
- [ ] T023 [US3] Extend `packages/features/bookings/booking-replies/conversation.ts` and `packages/features/bookings/booking-replies/relay.ts` to key each slot by booking row, snapshot eligible seats, intersect with current seatsShowAttendees and retain stable private identity across seat removal per data-model.md `Entry audience.seat/attendee ID where applicable`. Apply this predicate to sends, list/count and past entries. Deliver host announcements separately to each seat.
- [ ] T024 [US3] Add explicit slot announcement and private seat targets to host posting in `packages/trpc/server/routers/viewer/bookings/_router.tsx` and `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`. Default private replies to their originating audience and translate controls in `packages/i18n/locales/en/common.json`.

## Phase 6 — US4 · Operate replies on an existing mail setup (P2)

**Goal** — Connect and switch inbound sources, control availability and diagnose delivery outcomes.

**Independent test** — Submit equivalent mail through all four authorized sources during a provider switch. Inspect actual source and status as an instance admin. Disable replies and verify that old mail gets only closure.

- [ ] T025 [P] [US4] Specify all four adapter contracts, invalid credentials, raw bytes, migration retries and Mailgun acknowledgment time in `packages/features/bookings/booking-replies/booking-replies-ingress.test.ts`.
- [ ] T026 [P] [US4] Specify admin authorization, preference toggles, record limits and sanitized output in `apps/web/playwright/booking-replies-settings.e2e.ts`.
- [ ] T027 [P] [US4] Implement Mailgun form/multipart normalization, signing credential, freshness and authenticated retry checks in `packages/features/bookings/booking-replies/mailgun.ts`.
- [ ] T028 [P] [US4] Implement SendGrid multipart normalization and signed policy verification against original request bytes in `packages/features/bookings/booking-replies/sendgrid.ts`.
- [ ] T029 [P] [US4] Implement bounded streaming RFC mail parsing in `packages/features/bookings/booking-replies/direct.ts` and URL-only Postfix/Exim forwarding examples in `docs/booking-replies-direct.md`. Preserve trusted envelope metadata, propagate temporary failures and require MTA-only listener/proxy access with no public direct fallback.
- [ ] T030 [US4] Connect each independently authorized adapter to `apps/web/app/api/booking-replies/inbound/[source]/route.ts` regardless of preferred provider. Verify the durable response precedes asynchronous booking processing.
- [ ] T031 [US4] Persist authorized settings edits from `apps/web/modules/settings/my-account/general-view.tsx` and `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx` through existing user/event procedures. Add specified preference labels to `packages/i18n/locales/en/common.json`.
- [ ] T032 [US4] Add instance-admin page and server checks in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx` and `packages/trpc/server/routers/viewer/admin/_router.ts`. Wire settings navigation, domain and provider selection, four setup guides and latest 50 sanitized receipts with actual source, method, attempts and outcome. Localize in `packages/i18n/locales/en/common.json`.
- [ ] T033 [US4] Implement retention and aggregation in `packages/features/bookings/booking-replies/operations.ts` and schedule cleanup via `apps/web/app/api/tasks/cron/route.ts`. Apply data-model.md fields `Operational aggregates.UTC hour`, `Operational aggregates.provider`, `Operational aggregates.route method`, `Operational aggregates.outcome`, `Operational aggregates.command/source` and `Operational aggregates.count`. Purge temporary content and expired diagnostics while retaining minimal dedupe and adoption facts. Expose FR-017 cohort, action, hourly provider, route, failure, relay and bounce metrics through the admin procedure using the plan's denominators.

## Phase 7 — Polish and cross-cutting validation

- [ ] T034 Run the focused Vitest and targeted browser scenarios, Biome and forced CI type check from `specs/001-booking-replies/quickstart.md`. Exercise restarts, uncertain handoffs, midnight quota reset, retention and rollback with pending work.
- [ ] T035 Validate SC-001–004 against `specs/001-booking-replies/spec.md` using the four partner journeys and measurement windows in `specs/001-booking-replies/plan.md`. Capture delivery, forbidden-view, action parity and unmatched-rate evidence at the documented demo, beta and GA gates.

## Dependencies and parallel execution

Setup → shared prerequisites → US1 (MVP) → {US2, US3, US4} → cross-cutting validation. After T002, T003 and T004 can proceed together. T005 integrates durable intake. Begin each story with its acceptance fixtures and confirm new behavior fails before implementing it.

| Story | Parallel example | Integration order |
|---|---|---|
| US1 | T006 and T007 cover transport and browser access in separate files. | T008–T012 establish the mail round trip, then T013–T014 expose it on the booking. |
| US2 | T015 and T016 cover command parity and financial scope independently. | T017–T020 bind proof, execute the scoped action and publish its outcome. |
| US3 | T021 and T022 independently cover web and mail visibility. | T023 establishes server-side scope before T024 adds destination controls. |
| US4 | T025 and T026 cover separate boundaries. After fixtures, T027–T029 implement separate codecs concurrently. | T030 integrates the codecs. T031–T033 complete controls, diagnostics and reporting. |

## Implementation strategy

Deliver the additive schema first. Validate US1 through Postmark as the smallest end-to-end increment. Add inbox actions, seated conversations and operator support in priority order. Coordinate shared router and translation edits when integrating parallel story branches. Split implementation by dependency into reviewable PRs under the repository's code-size limits and validate each story at its independent checkpoint. Use the plan's rollout dates and domain gate for deployment.
