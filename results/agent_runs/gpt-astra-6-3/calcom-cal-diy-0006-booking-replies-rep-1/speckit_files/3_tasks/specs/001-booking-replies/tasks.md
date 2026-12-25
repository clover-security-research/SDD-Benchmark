# Tasks: Booking Replies

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/booking-replies.md) and [validation](quickstart.md).

**Format** Sequential IDs, [P] for independent work within a wave and [USn] for story ownership. Paths are repository-relative. Model citations use the record names and descriptive field labels from the model table. Apply its consistency rules throughout.

## Phase 1: Setup

- [ ] T001 Prepare disposable PostgreSQL, isolated inboxes and integration sandboxes per `specs/001-booking-replies/quickstart.md`. Confirm repository approvals before schema and cross-package edits.
- [ ] T002 [P] Document disabled demo defaults, domain, guide selector, independent provider credential placeholders and private direct ingress in `.env.example` without secrets.
- [ ] T003 [P] Build reusable booking, captured MIME, provider redelivery and controllable UTC clock fixtures in `packages/features/bookings/booking-replies/fixtures.ts` using existing test dependencies.

## Phase 2: Foundational prerequisites

- [ ] T004 Add preferences, token and durable inbox schema in `packages/prisma/schema.prisma` per data-model.md (User.bookingRepliesEnabled, EventType.bookingRepliesEnabled, EventType.seatsShowAttendees, Booking.replyToken, InboundReceipt.source, InboundReceipt.receivedAt, InboundReceipt.sender, InboundReceipt.To/Cc, InboundReceipt.subject, InboundReceipt.auth reports, InboundReceipt.bookingId, InboundReceipt.route method, InboundReceipt.operation ID, InboundReceipt.status, InboundReceipt.safe error code).
- [ ] T005 Define operation, threading and work relations in `packages/prisma/schema.prisma` per data-model.md (ReplyOperation.dedup key, ReplyOperation.channel, ReplyOperation.first receipt time, ReplyOperation.booking, ReplyOperation.claimed role/address, ReplyOperation.attendee and seat binding, ReplyOperation.command, ReplyOperation.status, ReplyOperation.expiry, ReplyOperation.single-use continuation digest, MailReference.Message-ID, MailReference.direction, MailReference.booking, MailReference.operation, ReplyEffect.operation, ReplyEffect.effect kind, ReplyEffect.target, ReplyEffect.state, ReplyEffect.attempt, ReplyEffect.nextDue, ReplyEffect.lease expiry, ReplyEffect.stable outbound ID, ReplyEffect.external receipt, ReplyEffect.error code).
- [ ] T006 Define conversation, quota, audit and measurement storage in `packages/prisma/schema.prisma` per data-model.md (ConversationEntry.id, ConversationEntry.operation, ConversationEntry.booking, ConversationEntry.createdAt, ConversationEntry.role, ConversationEntry.claimed name/address, ConversationEntry.attendee, ConversationEntry.audience, ConversationEntry.plain text, ConversationEntry.truncated, ConversationEntry.omitted count, ConversationEntry.mail reference, ConversationEntry.command/result, ConversationEntry.deliveryLimited, RelayDay.booking, RelayDay.UTC acceptance date, RelayDay.count, BookingAudit.source/action, BookingAudit.actor, BookingAudit.operationId, BookingAudit.bookingUid, BookingAudit.claimed sender, BookingAudit.verified actor, BookingAudit.command, BookingAudit.time, BookingAudit.result, BookingAudit.outcome stage, Hourly aggregates.UTC bucket, Hourly aggregates.source, Hourly aggregates.route, Hourly aggregates.outcome, Hourly aggregates.counts, Hourly aggregates.first reply, Hourly aggregates.successful action attribution).
- [ ] T007 Generate and inspect `packages/prisma/migrations/20261224000000_booking_replies/migration.sql` including model indexes, checks, uniqueness and deletion behavior. Deploy locally and regenerate Prisma client.
- [ ] T008 [P] Implement server-only configuration, fail-closed owner resolution, eventless fallback and reusable gate checks in `packages/features/bookings/booking-replies/policy.ts`. Apply at send, receipt, execution, posting and dispatch.
- [ ] T009 [P] Implement explicit-select transactional persistence and leased SKIP LOCKED claims in `packages/features/bookings/booking-replies/ReplyRepository.ts` following data-model.md (ReplyEffect.state, ReplyEffect.nextDue, ReplyEffect.lease expiry).
- [ ] T010 [P] Provide transaction-scoped once-only measurement hooks for receipts, routing, replies, actions, failures, sends and verified bounces in `packages/features/bookings/booking-replies/metrics.ts` per data-model.md (Hourly aggregates.counts).
- [ ] T011 Implement atomic receipt and work enqueue, cross-source canonical deduplication with Date-preserving ID-less fallback, conflict handling, replay tombstones and payload cleanup in `packages/features/bookings/booking-replies/operations.ts` per data-model.md (ReplyOperation.dedup key, InboundReceipt.status).
- [ ] T012 Register yarn booking-replies:worker in `package.json` and implement supervised one-second polling in `apps/web/scripts/booking-replies.ts` with lease recovery, 2/8/32-second transient retries, terminal errors, uncertain-effect quarantine and receipt reconciliation before replay.

**Checkpoint** Verify duplicate and conflicting receipts, worker interruption and booking deletion against the model before story work.

## Phase 3: User Story 1 — Reach the people on a booking (P1, MVP)

**Goal** Exchange clean, private messages by email and read them on booking pages.

**Independent test** Run quickstart trials 1–2 for ordinary messages. Compare guest and host inboxes with signed-out views, then confirm an outsider appears only for the host.

### Acceptance coverage

- [ ] T013 [P] [US1] Cover four adapter contracts, authentication, error codes, deadlines, conflicting routes, automated mail and replay in `packages/features/bookings/booking-replies/ingress.test.ts`.
- [ ] T014 [P] [US1] Cover lifecycle MIME, legacy token races, cleaning boundaries, alias exclusion, recipient cards, access revocation, visible counts and quota races in `packages/features/bookings/booking-replies/conversation.integration.test.ts`.

### Implementation

- [ ] T015 [P] [US1] Implement collision retry and conditional legacy allocation in `packages/features/bookings/booking-replies/token.ts` and wire booking creation in `packages/features/bookings/repositories/BookingRepository.ts` per data-model.md (Booking.replyToken).
- [ ] T016 [P] [US1] Implement URL-only standard-library RFC stdin conversion and temporary failure exits in `scripts/booking-replies.py`. Preserve original headers and omit attachment bytes.
- [ ] T017 [P] [US1] Implement hosted JSON, form and multipart mapping plus direct JSON validation in `apps/web/app/api/booking-replies/adapters.ts` per ingress contract, retaining automation headers, one valid sender and attachment count.
- [ ] T018 [P] [US1] Implement inert HTML fallback, quote and signature removal, Unicode clipping and blank versus attachment-only handling in `apps/web/app/api/booking-replies/clean.ts` per data-model.md (ConversationEntry.plain text, ConversationEntry.truncated, ConversationEntry.omitted count).
- [ ] T019 [US1] Implement bounded Node POST in `apps/web/app/api/booking-replies/[source]/route.ts` with independent Basic credentials, fresh Mailgun signatures and replay checks, private listener enforcement, authentication before dedup and contract responses after durable acceptance. Document MTA-only proxy ACL in `scripts/booking-replies.md`.
- [ ] T020 [US1] Thread booking context through `packages/emails/email-manager.ts` and all lifecycle, reminder and direct callers. Decorate final enabled payloads before capture in `packages/emails/templates/_base-email.ts` with stable Reply-To, single number suffix and preassigned Message-ID. Persist references and return transport receipts while preserving sender and disabled behavior.
- [ ] T021 [US1] Implement automation suppression before notices, verified bounce correlation, strict To/Cc token → terminal number → reference routing, ambiguity rejection and one generic inactive notice in `packages/features/bookings/booking-replies/routeMail.ts`. Persist incoming references per data-model.md (MailReference.Message-ID, MailReference.direction).
- [ ] T022 [US1] Implement claimed owner and verified alias precedence, participant classification and current-access projections for cards, rosters, history and views in `packages/features/bookings/booking-replies/audience.ts`. Restrict outside correspondence to owner and withhold unproven private details.
- [ ] T023 [US1] Commit messages, locked UTC allowance and deduplicated recipient snapshots together in `packages/features/bookings/booking-replies/messages.ts` per data-model.md (RelayDay.count, ConversationEntry.deliveryLimited, ReplyEffect.target). Exclude writer and owner aliases, never enroll outsiders or defer excess mail.
- [ ] T024 [US1] Build escaped per-recipient via Cal.diy mail in `packages/emails/templates/booking-reply.ts` with omission and truncation indicators, booking details, permitted actions and roster. Wire processing and isolated envelope dispatch into `apps/web/scripts/booking-replies.ts`, rechecking gates and membership without expanding targets.
- [ ] T025 [US1] Register uncached conversation query in `packages/trpc/server/routers/viewer/bookings/_router.tsx` using access from `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` on every call. Filter before cursor pagination and totals, return chronological projection, warning and canPost, deny invalid proof without counts.
- [ ] T026 [US1] Build `apps/web/modules/bookings/components/Conversation.tsx` and mount in `apps/web/modules/bookings/views/bookings-single-view.tsx` and `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` with visible count, pagination, claimed authors, limit status and retained disabled reads. Localize UI and mail in `packages/i18n/locales/en/common.json`.

**Checkpoint** Keep public rollout off until command handling, group safeguards and controls pass.

## Phase 4: User Story 2 — Act on a booking by reply (P1)

**Goal** Complete authorized actions with button parity and durable history.

**Independent test** Run quickstart trial 3. Compare paid, unpaid, pending, ended and seated pairs. Forged mail cannot mutate state and competing decisions produce one winning set of effects.

### Acceptance coverage

- [ ] T027 [P] [US2] Exercise exact tokens, typo hints, quoted keywords, role failures, invalid state, continuation replay and private cards in `packages/features/bookings/booking-replies/commands.test.ts`.
- [ ] T028 [P] [US2] Compare reply and button transitions, seat scope, fees, refunds, history and interrupted side effects under concurrency in `packages/features/bookings/booking-replies/actions.integration.test.ts`.

### Implementation

- [ ] T029 [P] [US2] Parse only the first cleaned email word and applicable first-line reasons in `packages/features/bookings/booking-replies/commands.ts`. Keep near misses as messages with private single-edit or transposition hints.
- [ ] T030 [P] [US2] Extract reusable pending-owner decision logic from `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` into `packages/features/bookings/booking-replies/decisions.ts` preserving existing button authorization.
- [ ] T031 [US2] Coordinate both entry points in `packages/features/bookings/booking-replies/actions.ts` and `packages/features/bookings/lib/handleCancelBooking.ts`. Lock booking then exact live seat, recheck actor, state, timing, reason and financial rules, and commit conditional mutation, audit, successful Conversation entry and effect intents atomically.
- [ ] T032 [US2] Move calendar, payment, notification, workflow and webhook work behind committed IDs in `packages/features/bookings/booking-replies/actionEffects.ts`. Wire both button handlers and worker to reconciled effects independent of relay limits and subsequent disablement.
- [ ] T033 [US2] Bind expiring continuations to recorded actor, booking, operation and seat in `packages/features/bookings/booking-replies/continuation.ts` per data-model.md (ReplyOperation.expiry, ReplyOperation.single-use continuation digest). Open existing controls without mutation in `apps/web/modules/bookings/views/bookings-single-view.tsx` and require matching existing proof on POST in `packages/trpc/server/routers/viewer/bookings/_router.tsx`. Consume once inside T031 and close superseded requests.
- [ ] T034 [US2] Integrate command dispatch before messaging in `packages/features/bookings/booking-replies/routeMail.ts`. Record each request and outcome, project history via `packages/features/bookings/booking-replies/audience.ts`, route forbidden roles through messaging plus private feedback, suppress invalid commands and send generic continuations to recorded mailboxes. Restrict cards and pending controls to proven access. Localize in `packages/i18n/locales/en/common.json`.

## Phase 5: User Story 3 — Discuss a workshop (P2)

**Goal** Share a slot conversation while protecting seat identities and links.

**Independent test** Run quickstart trial 4. Require 20 separate host-post deliveries, anonymous peer replies when hidden, permitted fields when visible, no cross-slot access and correct midnight reset.

### Acceptance coverage

- [ ] T035 [P] [US3] Exercise postReply input, ownership, literal keywords, duplicate request IDs, disabled gates and mixed-channel quota in `packages/features/bookings/booking-replies/postReply.test.ts`.
- [ ] T036 [P] [US3] Compare raw MIME, API counts, history and cards across two slots, visibility changes and missing, stale or unrelated seat proofs in `packages/features/bookings/booking-replies/workshop.integration.test.ts`.

### Implementation

- [ ] T037 [P] [US3] Scope projections and target resolution in `packages/features/bookings/booking-replies/audience.ts` to Booking.id and current BookingSeat.referenceUid. Enforce field visibility across surfaces, anonymize hidden peers, reject personal rights from shared links and suppress revoked seats on retry.
- [ ] T038 [P] [US3] Implement authenticated owner-only postReply in `packages/trpc/server/routers/viewer/bookings/_router.tsx` with contract text validation, current gates and actor/booking-scoped request UUID per data-model.md (ReplyOperation.dedup key). Pass literal text to T023 and return projected limit status.
- [ ] T039 [US3] Add host composer, stable retry ID, refresh and group audience warnings in `apps/web/modules/bookings/components/Conversation.tsx` and all reply-enabled group mail via `packages/emails/templates/_base-email.ts`. Translate in `packages/i18n/locales/en/common.json`.

## Phase 6: User Story 4 — Operate and control replies (P2)

**Goal** Let hosts opt out and administrators migrate, diagnose and measure delivery.

**Independent test** Run quickstart trial 5 and disable one event. Old and new configured sources remain live across guide changes. Verify inactive notices, unaffected events, admin-only newest 50, retention and fixture metrics.

### Acceptance coverage

- [ ] T040 [P] [US4] Cover authorized preference updates, gate precedence, queued disablement, guide switching and retained reads in `packages/features/bookings/booking-replies/controls.test.ts`.
- [ ] T041 [P] [US4] Verify admin authorization, redaction, expiry, recovery, deduplicated counters and zero denominators in `packages/features/bookings/booking-replies/operations.integration.test.ts`.

### Implementation

- [ ] T042 [P] [US4] Persist “Let people reply to booking emails” via `apps/web/modules/settings/my-account/general-view.tsx` and `packages/trpc/server/routers/viewer/me/updateProfile.handler.ts` with authorized input and reads per data-model.md (User.bookingRepliesEnabled).
- [ ] T043 [P] [US4] Wire “Booking Replies” in `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx` through authorized event reads and updates in `packages/trpc/server/routers/viewer/eventTypes/heavy/update.handler.ts` per data-model.md (EventType.bookingRepliesEnabled). Show owner override.
- [ ] T044 [P] [US4] Implement UTC cohort percentage, replies per 100, reply action shares including seats, routing shares, hourly source volumes, failures, sends and bounces in `packages/features/bookings/booking-replies/metrics.ts` per contract. Exclude automation and duplicates from engagement and return unavailable for empty denominators.
- [ ] T045 [P] [US4] Schedule daily diagnostic expiry and backlog, terminal failure and uncertain-send alerts in `apps/web/scripts/booking-replies.ts` per data-model.md (InboundReceipt.receivedAt). Preserve audit and replay protection and redact logs.
- [ ] T046 [US4] Register admin-only procedure in `packages/trpc/server/routers/viewer/bookings/_router.tsx` returning contract metrics, domain, selected sanitized guide and newest 50 safe receipt projections with actual source, masked destinations and sanitized subject.
- [ ] T047 [US4] Add protected, navigable Settings page in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx` with four provider guides including Postfix and Exim, diagnostics and metrics. Localize settings and admin copy in `packages/i18n/locales/en/common.json`.

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T048 [P] Review logs, headers, links, history and API responses against `specs/001-booking-replies/contracts/booking-replies.md` for restricted data and credentials. Check English keys in `packages/i18n/locales/en/common.json`.
- [ ] T049 [P] Run focused UTC Vitest suites and forced CI type check from `specs/001-booking-replies/quickstart.md`, plus Biome on changed code. Resolve regressions before rollout.
- [ ] T050 Rehearse migration → worker and ingress → outbound enablement and flag rollback per `specs/001-booking-replies/plan.md`. Verify inactive notices, existing reads and committed action completion survive rollback.
- [ ] T051 Record controlled trial results against SC-001–005 using `specs/001-booking-replies/quickstart.md` steps 1–6. Gate staged release on weekly unmatched rate, acknowledgement and delivery timings, parity, privacy and uncoached usability. Use pilot shares only as baselines.

## Dependencies & Execution Order

Setup → foundation → US1 → {US2, US3, US4} → polish. Prioritize US2 after US1. US3 can use seeded seat changes without US2. US4 can use fixture action and post events. Repeat integrated trials after merging all stories.

Complete each phase's acceptance fixtures before its implementation. T004–T007 are sequential. Join T008–T010 before T011–T012. Serialize shared router, worker, projection and translation edits across stories. Keep each review below 500 changed code lines and 10 code files, splitting by layer.

## Parallel examples

- US1 pairs T013 with T014, then runs T015–T018 concurrently.
- US2 pairs T027 with T028, then T029 with T030.
- US3 pairs T035 with T036, then T037 with T038.
- US4 pairs T040 with T041, then runs T042–T045 concurrently.

## Implementation Strategy

Deliver phases 1–3 as an isolated two-way messaging MVP. Validate each subsequent story independently before integration. Keep the January demo disabled by default, then follow the February partner beta, March seat/payment review and April domain-gated GA milestones in the plan.
