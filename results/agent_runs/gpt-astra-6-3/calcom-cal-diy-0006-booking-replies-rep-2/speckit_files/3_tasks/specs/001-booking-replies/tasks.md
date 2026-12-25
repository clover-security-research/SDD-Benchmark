# Tasks: Booking Replies

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [mail](contracts/mail.md), [application](contracts/application.md) and [validation guide](quickstart.md).

**Format** Sequential IDs use [P] for independent work within a ready group and [USn] for story ownership. Paths start at repository root. Use the model's descriptive field names where physical column names remain undecided. Acceptance scenarios drive the checks below.

## Phase 1: Setup (Shared Infrastructure)

- [ ] T001 Confirm implementation approvals for cross-package edits, packages/prisma/schema.prisma and streaming mailparser in packages/features/package.json before changes. Add the approved dependency and update yarn.lock.
- [ ] T002 Document disabled rollout, domain, independent provider credentials, guide selection, local socket and poller configuration in .env.example using placeholders only. Prepare disposable PostgreSQL and sandbox mail per specs/001-booking-replies/quickstart.md.

## Phase 2: Foundational (Blocking Prerequisites)

- [ ] T003 Define switches, routing and seat relations in packages/prisma/schema.prisma per data-model.md User.bookingRepliesEnabled, EventType.bookingRepliesEnabled, EventType.seatsShowAttendees, Booking.id, Booking.replyToken. Reuse BookingSeat.referenceUid from research.md.
- [ ] T004 Add receipt, deduplication and work tables with indexes in packages/prisma/schema.prisma per data-model.md MailReference.canonicalMessageId, MailReference.direction, MailReference.bookingId, MailReference.originalReceiptKey, MailReference.contentDigest, MailReference.fallbackDigest, MailReference.createdAt, Delivery.source, Delivery.receivedAt, Delivery.envelopeAddresses, Delivery.headerAddresses, Delivery.subject, Delivery.authenticationSummary, Delivery.reference, Delivery.booking, Delivery.matchMethod, Delivery.status, Delivery.attempts, Delivery.reason, InboundWork.canonicalKey, InboundWork.headers, InboundWork.text, InboundWork.count, InboundWork.dueAt, InboundWork.leaseUntil, InboundWork.retryCount and InboundWork.stage.
- [ ] T005 Model conversation, quota and dispatch in packages/prisma/schema.prisma per data-model.md ConversationEntry.bookingId, ConversationEntry.id, ConversationEntry.createdAt, ConversationEntry.channel, ConversationEntry.sourceKey, ConversationEntry.originalMessageId, ConversationEntry.role, ConversationEntry.address, ConversationEntry.displayName, ConversationEntry.user, ConversationEntry.attendee, ConversationEntry.seat, ConversationEntry.text, ConversationEntry.attachmentCount, ConversationEntry.audience, ConversationEntry.attempt, ConversationEntry.outcome, RelayDay.bookingId, RelayDay.utcReceiptDate, RelayDay.count, Effect.operation, Effect.step, Effect.recipient, Effect.destination, Effect.outboundMessageId, Effect.externalOperationKey, Effect.state, Effect.lease, Effect.attempts, Effect.dueAt and Effect.resultCode.
- [ ] T006 Add action and proof records in packages/prisma/schema.prisma per data-model.md ReplyAttempt.inboundReference, ReplyAttempt.bookingId, ReplyAttempt.claimedAddress, ReplyAttempt.verifiedActor, ReplyAttempt.seat, ReplyAttempt.keyword, ReplyAttempt.reason, ReplyAttempt.receivedAt, ReplyAttempt.outcome, ReplyAttempt.decidedAt, ReplyAttempt.origin, ReplyAttempt.operationId, Verification.digest, Verification.purpose, Verification.attempt, Verification.viewScope, Verification.booking, Verification.actor, Verification.seat, Verification.expiry, Verification.consumedAt, Verification.command and Verification.reason.
- [ ] T007 Generate and review packages/prisma/migrations/20261224000000_booking_replies/migration.sql including composite uniqueness, indexes, cascade/null deletion rules and no eager backfill. Deploy locally and regenerate Prisma.
- [ ] T008 [P] Implement effective rollout, domain, owner and event checks including absent relations in packages/features/booking-replies/Enablement.ts. Keep history authorization independent.
- [ ] T009 [P] Implement explicit Prisma selects, atomic receipt claims, conditional token allocation with reread, transaction helpers and leased work/effect claims in packages/features/booking-replies/ReplyRepository.ts.
- [ ] T010 Build ID-only Tasker dispatch and five-second due-work recovery in packages/features/tasker/tasks/bookingReplies.ts and packages/features/booking-replies/Worker.ts. Register the worker, enforce model retry intervals and terminal cleanup, check committed effects before reclaim and stop disabled relay/action work.
- [ ] T011 Implement bounded dispatch in packages/features/booking-replies/Effects.ts and explicit tracked acceptance in packages/emails/templates/_base-email.ts. Reserve stable keys before calls, hold uncertain sends for Message-ID log reconciliation, retry only confirmed nonacceptance and minimize completed records.

**Checkpoint** Verify concurrent claims, crash recovery and safe disabled operation before enabling any story.

## Phase 3: User Story 1 - Reach people by replying (Priority: P1) 🎯 MVP

**Goal** Exchange inbox and owner web messages on ordinary bookings. Keep seat rollout closed until US3 and withhold command candidates from ordinary delivery until US2.

**Independent test** Follow quickstart checks 1–3 with owner alias, attendee, guest and outsider. Compare chronological counts and individual inboxes, including owner-only forwarded mail and the cap boundary.

### Tests

- [ ] T012 [P] [US1] Cover mail contract headers, matching precedence, ambiguous and automatic mail, HTML, Unicode, attachments, signatures and quoted commands in packages/features/booking-replies/mail.test.ts.
- [ ] T013 [P] [US1] Cover application list/post/view verification, shared UID denial, visible pagination, UUID replays, concurrent quota at 49, UTC reset and recipient isolation in packages/features/booking-replies/conversation.integration.test.ts.

### Implementation

- [ ] T014 [P] [US1] Decorate organizer and participant requests, confirmations, reschedules, cancellations and reminders before capture in packages/emails/email-manager.ts and packages/emails/templates/_base-email.ts. Register outbound IDs, preserve From and apply enabled routing and suffix exactly once per mail contract.
- [ ] T015 [P] [US1] Normalize bounded original mail in packages/features/booking-replies/Normalize.ts per mail contract. Drain attachments, strip history and signatures, suppress uncertain commands, ignore empty mail and classify automation, ambiguous senders and bounces before responses.
- [ ] T016 [P] [US1] Build current membership and audience projections in packages/features/booking-replies/Audience.ts for owner and verified aliases, attendee, guest and outside claims. Preserve plus addresses, distinguish viewing proof from From and restrict outside entries to owner.
- [ ] T017 [US1] Pass explicit booking and recipient context through packages/emails/workflow-email-service.ts and packages/emails/templates/organizer-request-reminder-email.ts including bypass sends. Leave unrelated mail unchanged.
- [ ] T018 [US1] Implement trusted local Postfix/Exim stdin and envelope intake via restricted Unix socket in packages/features/booking-replies/direct.ts and durable acceptance in packages/features/booking-replies/Receipt.ts. Apply mail limits and exit codes, retain every receipt, deduplicate across sources by original ID and fallback digest, quarantine conflicts and flag indistinguishable copies.
- [ ] T019 [US1] Wire packages/features/booking-replies/Inbound.ts into packages/features/booking-replies/Worker.ts. Resolve To/Cc token, number and incoming/outgoing parents, reject conflicts or unknown tokens, recheck switches and queue one generic unavailable notice per rejected human original. Record method, tombstones and outcomes.
- [ ] T020 [US1] Commit authorized entries, receipt-day reservation and recipient intents atomically in packages/features/booking-replies/Conversation.ts. Collapse aliases, exclude author, retain excess entries with one private notice and return stable replay results for web and mail.
- [ ] T021 [US1] Render and send separate envelopes in packages/features/booking-replies/Relay.ts using fresh recipient projections across headers, text, HTML, calendar and URLs. Escape content, include omission counts, permitted audience, card, rescheduling and keyword help. Suppress routing on private notices.
- [ ] T022 [US1] Implement rate-limited recorded-mailbox challenges and atomic redemption in packages/features/booking-replies/Verification.ts with model expiry, generic responses, secure scoped HttpOnly view sessions and no token logging.
- [ ] T023 [US1] Register Zod list and verify procedures in packages/trpc/server/routers/publicViewer/bookingReplies.ts and packages/trpc/server/routers/publicViewer/_router.tsx per application contract. Resolve current access before counting or cursor pagination, prevent public caching and require same-origin explicit POST from apps/web/app/booking-replies/verify/page.tsx with inert GET.
- [ ] T024 [US1] Register authenticated owner post in packages/trpc/server/routers/viewer/bookingReplies.ts and packages/trpc/server/routers/viewer/_router.tsx with contract text and UUID validation, enabled check and message-only semantics.
- [ ] T025 [US1] Add localized Conversation count, ordered pagination, challenge and owner composer in apps/web/modules/bookings/components/Conversation.tsx and packages/i18n/locales/en/common.json. Respect canPost and reuse UUID on retry.
- [ ] T026 [US1] Mount Conversation in apps/web/modules/bookings/components/BookingDetailsSheet.tsx and apps/web/modules/bookings/views/bookings-single-view.tsx. Resolve participant access in apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx without trusting query email.

## Phase 4: User Story 2 - Act on a booking (Priority: P1)

**Goal** Apply verified commands once through existing booking operations.

**Independent test** Run quickstart check 4 against button twins. Compare financial and calendar effects, notices, audit and reasons. Spoofing, replay and simultaneous button clicks must produce no unauthorized or repeated effects.

### Tests

- [ ] T027 [P] [US2] Exercise exact first-word grammar, first-line reasons, quoted text, unauthorized distribution and private failure cards in packages/features/booking-replies/commands.test.ts.
- [ ] T028 [P] [US2] Exercise verify POST, scanner GET, expiry, reuse, button races, policy failures and downstream parity on paid and pending fixtures in packages/features/booking-replies/actions.integration.test.ts.

### Implementation

- [ ] T029 [P] [US2] Implement candidate parsing, claimed scope checks and attempt transitions in packages/features/booking-replies/Commands.ts with owner-only history through packages/features/booking-audit/ReplyHistory.ts including failures without entries.
- [ ] T030 [P] [US2] Extract shared decision logic from packages/trpc/server/routers/viewer/bookings/confirm.handler.ts into packages/features/bookings/lib/decideBooking.ts preserving owner checks, pending state and decline reason.
- [ ] T031 [US2] Fence both button and email mutations in packages/features/bookings/lib/decideBooking.ts and packages/features/bookings/lib/handleCancelBooking.ts. Lock expected state, derive actor from verified records, enforce existing policy and persist winning operation with transition. Propagate effect keys through fees, refunds, calendar, notices, workflows and webhooks with uncertain-result reconciliation.
- [ ] T032 [US2] Route matched commands from packages/features/booking-replies/Inbound.ts through packages/features/booking-replies/Commands.ts. Distribute unauthorized text normally, hold eligible requests for recorded-address proof and bind saved scope, keyword and reason in packages/features/booking-replies/Verification.ts.
- [ ] T033 [US2] Extend packages/trpc/server/routers/publicViewer/bookingReplies.ts verification and packages/features/booking-replies/Worker.ts expiry handling. Recheck rollout, rights, deadlines, required reasons and state, execute once and append one attributed success entry without another relay.
- [ ] T034 [US2] Deliver localized guidance from packages/features/booking-replies/ActionNotice.ts and packages/i18n/locales/en/common.json outside quota. Distinguish fresh completed-state requests from duplicates, keep unverified failures generic and restrict verified cards and pending decision controls to current permissions.

## Phase 5: User Story 3 - Discuss a workshop privately (Priority: P1)

**Goal** Share one slot conversation while preserving individual seat permissions.

**Independent test** Run quickstart check 5 with 20 seats and a second slot. Inspect every copy and both views with visibility off and on. Verify isolated cancellation and removed-seat denial.

### Tests

- [ ] T035 [P] [US3] Assert recipient counts, slot separation, peer masking across raw mail and projected history after removal in packages/features/booking-replies/workshop.integration.test.ts.
- [ ] T036 [P] [US3] Cover ambiguous seat proof, stale links and cancellation payment isolation in packages/features/booking-replies/seatActions.integration.test.ts.

### Implementation

- [ ] T037 [US3] Resolve exact seat references through handleSeatsEventTypeOnBooking in apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx and revalidate in packages/features/booking-replies/Audience.ts. Group by booking, fail closed on ambiguity and mask historical peers unless visibility permits.
- [ ] T038 [P] [US3] Apply fresh seat projection to packages/features/booking-replies/Relay.ts and apps/web/modules/bookings/components/Conversation.tsx including notices, author labels, audience and links. Localize “Workshop participant” and explain group reach before replies in packages/i18n/locales/en/common.json.
- [ ] T039 [P] [US3] Bind proof to the current individual seat in packages/features/booking-replies/Commands.ts and pass verified seatReferenceUid to packages/features/bookings/lib/handleCancelBooking.ts. Fence only the authorized transition and preserve other seats and payments.

## Phase 6: User Story 4 - Operate and control replies (Priority: P2)

**Goal** Switch providers without losing work, control availability and diagnose delivery safely.

**Independent test** Run quickstart checks 2, 6 and 7. Expect four receipts for one original, one fan-out, safe old addresses, retained history and only the newest 50 of 51 records visible to admins.

### Tests

- [ ] T040 [P] [US4] Test all source trust boundaries, payload limits, response codes, acknowledgement timing, migration replay and lost acknowledgements in packages/features/booking-replies/transport.integration.test.ts.
- [ ] T041 [P] [US4] Test settings permissions, disabled behavior, admin projections, retention and aggregate denominators in packages/features/booking-replies/operations.integration.test.ts.

### Implementation

- [ ] T042 [US4] Implement shared bounded Node intake in packages/features/booking-replies/Hosted.ts per mail contract with durable acknowledgement, safe errors, redacted telemetry and independent source configuration.
- [ ] T043 [P] [US4] Authenticate Postmark Basic credentials before JSON parsing and map original fields in apps/web/app/api/booking-replies/postmark/route.ts.
- [ ] T044 [P] [US4] Validate Mailgun form signature, timestamp freshness and replay payload binding before normalization in apps/web/app/api/booking-replies/mailgun/route.ts.
- [ ] T045 [P] [US4] Enforce trusted ingress Basic authentication and stream SendGrid multipart raw MIME in apps/web/app/api/booking-replies/sendgrid/route.ts.
- [ ] T046 [US4] Extend authorized General and Advanced reads and updates in packages/trpc/server/routers/viewer/bookingReplies.ts and bind switches in apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/general/page.tsx and apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx. Localize contract labels in packages/i18n/locales/en/common.json.
- [ ] T047 [US4] Implement admin.bookingReplies in packages/trpc/server/routers/viewer/admin/bookingReplies.ts and register in packages/trpc/server/routers/viewer/_router.tsx. Enforce instance admin and return only contract fields, deterministic newest-first receipts and all setup guides independent of intake.
- [ ] T048 [US4] Add admin navigation and page-level guard for apps/web/app/(use-page-wrapper)/settings/(settings-layout)/admin/booking-replies/page.tsx. Show selected provider, domain, localized setup and diagnostic table using packages/i18n/locales/en/common.json.
- [ ] T049 [US4] Persist nonpersonal aggregates in packages/features/booking-replies/Reporting.ts and packages/prisma/schema.prisma with packages/prisma/migrations/20261224000001_reply_metrics/migration.sql. Instrument canonical matches, booking cohorts, all successful actions by origin, hourly physical source volumes, terminal failures, accepted copies and correlated bounces. Expose plan ratios with unavailable empty denominators to admins.
- [ ] T050 [US4] Schedule daily batched receipt expiry in packages/features/tasker/tasks/bookingReplies.ts preserving aggregate counts, durable deduplication keys and conversation history.

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T051 [P] Add targeted browser coverage for owner, accountless participant, hidden seat and admin paths in apps/web/playwright/booking-replies.e2e.ts. Check keyboard access, counts and disabled controls.
- [ ] T052 [P] Document trusted pipe permissions, upstream limits, provider migration, reconciliation and switch rollback in packages/features/booking-replies/README.md including retained history and pending work handling.
- [ ] T053 Run specs/001-booking-replies/quickstart.md checks 1–7 including PostgreSQL races, captured mail, fault injection, targeted browser checks, UTC Vitest, changed-path Biome and forced CI type check. Record results and outstanding beta measurements in specs/001-booking-replies/quickstart.md.
- [ ] T054 Record release readiness in packages/features/booking-replies/README.md against SC-001–005 and reconciliation evidence. Keep demo disabled January 25, gate four-partner beta February 22 and configured default April 5, 2027 per plan. Do not mark unmeasured targets passed.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → final validation. US1 → US4 transport and settings. Complete US4 reporting after US2 action instrumentation. All four stories gate release. US3 uses US1 projections and US2 cancellation. Within each story run contract tests first, then integrate and repeat the independent check. Serialize changes to shared files and regenerate Prisma after each migration.

## Parallel examples

- US1 pairs T012 with T013, then T014–T016 can proceed together.
- US2 pairs T027 with T028, then T029 with T030.
- US3 pairs T035 with T036, then T038 with T039 after T037.
- US4 pairs T040 with T041, then T043–T045 after T042.

## Implementation Strategy

Validate US1 first with the trusted local pipe and isolated ordinary bookings. Add verified actions, then seat support and operator controls. Keep unfinished paths disabled outside fixtures. Split schema, services, mail families and UI into dependent reviews under 500 changed code lines and 10 code files each. Use explicit Prisma selects, service-owned policy, direct type imports and ErrorWithCode outside tRPC.
