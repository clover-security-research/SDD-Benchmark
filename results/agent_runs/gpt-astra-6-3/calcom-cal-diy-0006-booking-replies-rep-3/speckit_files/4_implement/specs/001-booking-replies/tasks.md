# Tasks: Booking Replies

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [mail](contracts/mail.md), [application](contracts/application.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at the repository root. New filenames are proposed. [P] indicates independent files within the indicated execution group. Use the independent checks below as acceptance criteria. The specification requests acceptance trials without prescribing new test files.

## Phase 1: Setup

**Goal** Prepare isolated infrastructure. **Check** Confirm the quickstart environment points only to disposable services.

- [X] T001 Prepare Node 22, Yarn, isolated PostgreSQL, SMTP capture, payment and calendar sandboxes and internal Tasker per specs/001-booking-replies/quickstart.md. Obtain implementation approvals for schema, dependencies and cross-package changes before those edits.
- [X] T002 [P] Document disabled rollout, inbound domain, displayed provider and separate hosted credential placeholders in .env.example.
- [X] T003 [P] Add reviewed streaming mailparser support and required typings to packages/features/package.json and regenerate yarn.lock through Yarn.

## Phase 2: Foundational prerequisites

**Goal** Install shared storage and enforcement before writers. **Check** Deploy to the isolated database, read legacy bookings and confirm disabled policy and booking deletion behavior.

- [X] T004 Define routing and preferences in packages/prisma/schema.prisma per data-model.md (Booking.id, Booking.replyToken, Booking.userId, User.bookingRepliesEnabled, EventType.bookingRepliesEnabled).
- [X] T005 Add indexed intake and proof records in packages/prisma/schema.prisma per data-model.md (MailReference.Message-ID, MailReference.direction, MailReference.bookingId, MailReference.recipient, MailReference.seat, MailReference.timestamp, InboundDelivery.provider, InboundDelivery.deliveryId, InboundDelivery.receivedAt, InboundDelivery.id, InboundDelivery.from, InboundDelivery.to, InboundDelivery.cc, InboundDelivery.subject, InboundDelivery.reportedChecks, InboundDelivery.bookingId, InboundDelivery.route, InboundDelivery.status, InboundDelivery.errorCode, InboundDelivery.originalKey).
- [X] T006 Add recoverable work and single-use claims in packages/prisma/schema.prisma per data-model.md (ReplyWork.originalKey, ReplyWork.sender, ReplyWork.routingEvidence, ReplyWork.text, ReplyWork.attachmentCount, ReplyWork.truncated, ReplyWork.bookingId, ReplyWork.attempts, ReplyWork.nextRunAt, ReplyWork.leaseExpiry, ReplyWork.state, Verification.tokenDigest, Verification.originalKey, Verification.booking, Verification.principal, Verification.seat, Verification.registeredAddress, Verification.contentDigest, Verification.expiry, Verification.consumedAt).
- [X] T007 Add durable history and audit relations in packages/prisma/schema.prisma per data-model.md (ConversationEntry.booking, ConversationEntry.createdAt, ConversationEntry.id, ConversationEntry.origin, ConversationEntry.claimedName, ConversationEntry.claimedAddress, ConversationEntry.role, ConversationEntry.verification, ConversationEntry.actorId, ConversationEntry.attendee, ConversationEntry.seat, ConversationEntry.audienceCeiling, ConversationEntry.text, ConversationEntry.action, CommandAttempt.originalKey, CommandAttempt.booking, CommandAttempt.source, CommandAttempt.reportedAddress, CommandAttempt.verifiedActor, CommandAttempt.scope, CommandAttempt.command, CommandAttempt.reason, CommandAttempt.time, CommandAttempt.outcome, CommandAttempt.cause).
- [X] T008 Add reservations and effect claims in packages/prisma/schema.prisma per data-model.md (RelayDay.bookingId, RelayDay.utcDate, RelayDay.allocatedCount, Effect.origin, Effect.kind, Effect.recipient, Effect.actionScope, Effect.providerKey, Effect.status, Effect.attempts, Effect.receipt). Generate packages/prisma/migrations/20261225000100_booking_replies/migration.sql with model deletion rules and regenerate the client.
- [X] T009 [P] Implement live owner, event, domain and rollout checks with legacy-compatible reads in packages/features/bookings/replies/policy.ts. Fail closed without an owner and allow an absent event.
- [X] T010 [P] Implement atomic claims, stable keys, suppression, receipt reconciliation and unfinished-effect recovery in packages/features/bookings/replies/effects.ts. Require evidence before retrying uncertain external calls.
- [X] T011 [P] Add narrow Prisma select operations for booking context, references, current identities and history in packages/features/bookings/replies/repository.ts. Keep authorization in services.

## Phase 3: User Story 1 - Reach the right people (P1, MVP)

**Goal** Support verified conversations on ordinary calls. **Independent test** Follow quickstart scenarios 1–2 and 5–6 for messaging. Compare three inboxes and both views, verify outsider isolation, one effect set across adapters, retry recovery and no replay of message 51.

### Implementation

- [X] T012 [P] [US1] Implement token generation, collision retry and conditional legacy initialization in packages/features/bookings/replies/tokens.ts per data-model.md (Booking.replyToken). Wire all booking creation paths including imports and recurring instances, preserving existing tokens on updates.
- [X] T013 [P] [US1] Implement bounded MIME and structured input normalization in packages/features/bookings/replies/normalize.ts per contracts/mail.md, preserving original headers separately, suppressing automation and bounces first, stripping quotes and signatures, converting HTML safely and budgeting Unicode text, omission counts and truncation markers.
- [X] T014 [P] [US1] Implement atomic receipt and work persistence in packages/features/bookings/replies/intake.ts using original Message-ID or the model fingerprint, rejecting conflicting reuse, linking duplicate outcomes and notifying Tasker only after commit.
- [X] T015 [US1] Thread explicit booking context through packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts and packages/emails/email-manager.ts into packages/emails/templates/_base-email.ts. Decorate all enabled lifecycle sends before capture, including reminder and workflow bypass paths, preserving From, recording Message-ID and limiting parents to visible mail per contracts/mail.md.
- [X] T016 [US1] Implement common trusted adapter handling in apps/web/app/api/booking-replies/inbound/accept.ts with predecode limits, sanitized errors, contract HTTP statuses and durable acknowledgement within ten seconds including duplicates.
- [X] T017 [P] [US1] Connect TLS Basic-authenticated Postmark JSON in apps/web/app/api/booking-replies/inbound/postmark/route.ts.
- [X] T018 [P] [US1] Connect Mailgun multipart with fresh signed timestamp, token and persistent replay protection in apps/web/app/api/booking-replies/inbound/mailgun/route.ts.
- [X] T019 [P] [US1] Connect restricted HTTPS Basic SendGrid multipart and raw MIME in apps/web/app/api/booking-replies/inbound/sendgrid/route.ts, stripping forwarded identity headers.
- [X] T020 [P] [US1] Provide an OS-restricted Postfix/Exim executable in packages/features/bookings/replies/local.ts with separate envelope arguments, bounded stdin, shared intake and contract exit codes without HTTP or shared secret.
- [X] T021 [US1] Implement token, subject and parent precedence, conflicting evidence rejection, inbound reference registration and once-only neutral responses in packages/features/bookings/replies/route.ts. Ignore empty and automated mail before responding.
- [X] T022 [US1] Match owner and user-verified aliases before current participants, preserving plus tags in packages/features/bookings/replies/identity.ts. Separate reported diagnostics from proof and bind account-free access to a current participant.
- [X] T023 [US1] Capture the maximum audience at receipt and intersect with current access in packages/features/bookings/replies/audience.ts. Keep outsiders permanently host-only, provisionally mark unverified text for host only, exclude senders and owner aliases and deduplicate primary recipients. Fail closed on shared seats until US3.
- [X] T024 [US1] Issue registered-mailbox challenges and consume bound proof atomically in packages/features/bookings/replies/verification.ts per data-model.md (Verification.expiry, Verification.consumedAt). Reject stale claims, upgrade the same entry without repeating host delivery and support participant proof for anonymous shared links.
- [X] T025 [US1] Expose explicit confirmation in apps/web/app/api/booking-replies/verify/route.ts with validated preview, inert GET and Zod POST rechecks per contracts/application.md. Keep challenge mail free of booking identifiers.
- [X] T026 [US1] Persist one entry per origin and reserve UTC quota with recipient intents in packages/features/bookings/replies/conversation.ts per data-model.md (ConversationEntry.origin, RelayDay.allocatedCount). Warn the author privately once on overflow and never defer excess fan-out.
- [X] T027 [US1] Render escaped individual relays in packages/emails/templates/booking-reply.ts with permitted sender attribution, booking details, fresh recipient links and visibility-filtered roster per contracts/mail.md. Recheck policy and audience before each send.
- [X] T028 [US1] Connect routing, proof, storage and delivery in packages/features/bookings/replies/process.ts. Register ID-only work in packages/features/tasker/tasks/bookingReplies.ts and recover missed jobs in apps/web/app/api/cron/booking-replies/route.ts with conditional leases, 1/5/15-minute retries, terminal outcomes and temporary content clearing.
- [X] T029 [US1] Register Zod list and owner-only post procedures in packages/trpc/server/routers/viewer/bookingReplies.ts and account-free list in packages/trpc/server/routers/public/bookingReplies.ts. Apply contracts/application.md access, unavailable responses, private caching, filtered counts and cursors, submission UUID deduplication and literal panel text.
- [X] T030 [US1] Add localized chronological Conversation, count, pagination, proof prompt and owner composer in apps/web/modules/bookings/components/Conversation.tsx and packages/i18n/locales/en/common.json.
- [X] T031 [P] [US1] Mount owner reads and enabled posting in apps/web/modules/bookings/components/BookingDetailsSheet.tsx with refresh after submission.
- [X] T032 [P] [US1] Mount read-only participant history in apps/web/modules/bookings/views/bookings-single-view.tsx using current booking and seat access.

## Phase 4: User Story 2 - Act from the inbox (P1)

**Goal** Match existing booking controls. **Independent test** Run quickstart scenarios 3 and 6 on equivalent UI and mail bookings. Compare all normal effects and audit outcomes under forged claims, expired proof, concurrent decisions and retries.

### Implementation

- [X] T033 [P] [US2] Parse exact first words and first-line reasons per contracts/mail.md in packages/features/bookings/replies/commands.ts. Keep typos and later commands as text and block truncated execution.
- [X] T034 [P] [US2] Extract existing confirmation and decline orchestration from packages/trpc/server/routers/viewer/bookings/confirm.handler.ts into packages/features/bookings/lib/bookingDecision.ts preserving UI authorization, handleConfirmation and normal effects.
- [X] T035 [US2] Serialize UI and mail transitions in packages/features/bookings/lib/bookingDecision.ts and packages/features/bookings/lib/handleCancelBooking.ts. Commit effect intents with state, preserve availability, payments, calendar, notices, hooks and workflows and recover individual effects without repeating mutations.
- [X] T036 [US2] Record each recognized attempt and its proof lifecycle in packages/features/bookings/replies/actions.ts per data-model.md (CommandAttempt.source, CommandAttempt.outcome). Recheck live policy, verified actor, pending ownership, cancellation control, scope, end time, deadlines, reasons and payments inside the claim. Reject series expansion and uncertain seats.
- [X] T037 [US2] Integrate command holds and proof resumption in packages/features/bookings/replies/process.ts and packages/features/bookings/replies/verification.ts before ordinary distribution. Publish successful attribution once, route unauthorized text normally and keep normal action notifications outside quotas.
- [X] T038 [US2] Send one private denial or failure explanation in packages/emails/templates/booking-reply-error.ts with localized copy in packages/i18n/locales/en/common.json. Use generic text without proof, cards only with access and controls only for the pending owner.

## Phase 5: User Story 3 - Coordinate a workshop (P1)

**Goal** Isolate slots and private seats. **Independent test** Follow quickstart scenario 4 with two slots. Expect 20 announcement recipients, host plus 19 visible peers for a question, no hidden peer disclosure and only the cancelling seat charged or refunded.

### Implementation

- [X] T039 [P] [US3] Resolve stable booking and exact live seat bindings in packages/features/bookings/replies/identity.ts from participant proof and authorized seat context. Reject missing, removed, ambiguous and cross-slot references for private access.
- [X] T040 [P] [US3] Extend packages/features/bookings/replies/audience.ts for one thread per booking, host broadcasts, visible questions and default-private seat exchanges. Intersect original and current visibility after toggles and removals.
- [X] T041 [US3] Apply seat projections before pagination, counts and attribution in packages/features/bookings/replies/conversation.ts and before notices, roster and private link rendering in packages/emails/templates/booking-reply.ts. Prevent hidden count and identity leaks.
- [X] T042 [US3] Pass only validated seatReferenceUid through packages/features/bookings/replies/actions.ts to packages/features/bookings/lib/handleCancelBooking.ts under a seat claim. Prevent fallback to whole-session cancellation and isolate payment effects.

## Phase 6: User Story 4 - Operate and control replies (P2)

**Goal** Support live controls, migration and diagnostics. **Independent test** Follow quickstart scenarios 2 and 5–7. Switch providers, disable each gate, compare admin and non-admin access, age receipts and reconcile metrics with known traffic.

### Implementation

- [X] T043 [P] [US4] Extend authorized profile reads and mutations in packages/trpc/server/routers/viewer/me.ts and bind the General toggle in apps/web/modules/settings/my-account/general-view.tsx.
- [X] T044 [P] [US4] Extend existing event edit validation and persistence in packages/trpc/server/routers/viewer/eventTypes/update.handler.ts and load and save the Advanced toggle in apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx.
- [X] T045 [P] [US4] Implement and register instance-admin overview in packages/trpc/server/routers/viewer/admin/bookingReplies.ts returning configured provider, domain, setup and latest 50 sanitized delivery projections ordered by receipt and ID descending per contracts/application.md.
- [X] T046 [US4] Add protected Settings navigation and admin view in apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx with actual provider, delivery fields, outcomes and setup instructions for all transports. Localize both toggles and admin strings in packages/i18n/locales/en/common.json.
- [X] T047 [US4] Extend apps/web/app/api/cron/booking-replies/route.ts to expire diagnostics after 30 days, resolve expired proofs and clear temporary data while preserving durable history and irreversible duplicate fingerprints.
- [X] T048 [US4] Instrument enabled sends, all action sources, original routing, provider receipts, terminal failures, accepted effects and correlated bounces in packages/features/bookings/replies/metrics.ts and their service call sites. Persist privacy-safe UTC aggregates before cleanup and expose every contracts/application.md measurement with cohort denominators, exclusions and unavailable empty ratios.

## Phase 7: Polish & Cross-Cutting Concerns

**Goal** Establish rollout readiness. **Check** Require documented SC-001–005 evidence before general availability.

- [X] T049 Audit packages/features/bookings/replies/process.ts and packages/features/tasker/tasks/bookingReplies.ts for body-free logs, redacted errors and rollback behavior. Suppress pending relays and actions while retaining neutral intake, readable history and committed normal effects.
- [X] T050 Run affected checks, Biome and forced CI type checking per specs/001-booking-replies/quickstart.md. Record acceptance evidence against scenarios 1–7 as environments become available, obtaining approval before full build or E2E runs.
- [X] T051 Document release gates and rollback in specs/001-booking-replies/quickstart.md following plan.md dates and partner allowlist. Require pre-beta audience checks, beta unmatched rate below 2%, exact delivery and action parity, workshop privacy, 9/10 unaided users and every partner locating a receipt.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → US4 → Polish is the recommended delivery order. US2 consumes US1 proof and effects. US3 messaging needs US1 and seat cancellation needs US2. US4 settings and overview can start after foundation, with measurement integration following US1–US3. Within phases follow ID order except for the parallel groups below.

### Parallel opportunities and examples

- Setup and foundation run T002 with T003, then T009–T011 together after migration.
- US1 runs T012–T014 together, T017–T020 after T016 and T031 with T032 after T030.
- US2 runs parser T033 alongside decision extraction T034.
- US3 runs binding T039 alongside visibility policy T040 using the model snapshots.
- US4 runs T043–T045 together before shared localization and admin integration.

## Implementation Strategy

Deliver foundation and US1 as the ordinary-call MVP behind disabled rollout. Check private reads before enabling distribution in isolation. Add commands, then workshops, then operational controls, validating each checkpoint independently. Split reviews by storage, service, transport and UI under 500 changed code lines and 10 code files each. Keep production disabled until the planned rollout gates are met.

## Notes

Field citations use the logical record names in data-model.md. Descriptive fields without schema identifiers use camelCase here. Use service-level ErrorWithCode and translate at tRPC boundaries.
