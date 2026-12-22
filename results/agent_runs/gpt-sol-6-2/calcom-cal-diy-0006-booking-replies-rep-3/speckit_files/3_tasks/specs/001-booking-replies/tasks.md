---
description: "Implementation tasks for Booking Replies"
---

# Tasks for Booking Replies

**Input** [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [contracts](contracts/) and [quickstart](quickstart.md).

**Format** `[ID] [P?] [Story?] Description`. Parallel tasks use separate files and may start together once their prerequisites are complete. Field references use the entity and field names from the data model.

## Phase 1 — Setup

- [ ] T001 Inventory booking email producers from `packages/emails/email-manager.ts`, `packages/emails/templates/_base-email.ts` and `apps/web/app/api/cron/bookingReminder/route.ts`. Record canonical booking and recipient context for confirmation, reminder, reschedule, cancellation, workflow and per-seat variants in `specs/001-booking-replies/quickstart.md`.

The implementation plan carries forward the repository’s approval requirements for schema and cross-package changes. Use the existing queue, transport and packages.

## Phase 2 — Foundational prerequisites

- [ ] T002 Add route, outbound reference and preference storage in `packages/prisma/schema.prisma` and `packages/prisma/migrations/<next-timestamp>_booking_replies/migration.sql`. Apply the definitions in `data-model.md` for `Booking reply route.Booking FK`, `Booking reply route.opaque random address token`, `Booking reply route.creation time`, `Reply settings.host and event-type booleans`, `Outbound reference.Unique RFC Message-ID`, `Outbound reference.booking FK`, `Outbound reference.message kind`, `Outbound reference.creation time` and `Outbound reference.optional recipient binding`.
- [ ] T003 Extend the additive schema and migration from T002 in `packages/prisma/schema.prisma` with inbox, logical deduplication and conversation state. Apply `data-model.md` definitions for `Inbound receipt.Source and source ID`, `Inbound receipt.received time`, `Inbound receipt.normalized envelope fields`, `Inbound receipt.claimed From`, `Inbound receipt.subject`, `Inbound receipt.bounded authentication diagnostics`, `Inbound receipt.safe status/reason`, `Inbound receipt.routing method`, `Inbound receipt.optional booking FK`, `Inbound receipt.temporary processing payload`, `Inbound receipt.attempts and lease`, `Conversation entry.Booking FK`, `Conversation entry.inbound receipt or panel request key`, `Conversation entry.claimed/attributed sender`, `Conversation entry.optional actor and seat identifiers`, `Conversation entry.audience kind and audience membership`, `Conversation entry.bounded plain text`, `Conversation entry.attachment count`, `Conversation entry.created time` and `Conversation entry.optional command outcome`. Keep deduplication independent of diagnostic expiry.
- [ ] T004 Extend the schema and migration from T002 in `packages/prisma/schema.prisma` with execution, quota and delivery state. Apply `data-model.md` definitions for `Command execution.Unique logical receipt FK`, `Command execution.booking`, `Command execution.action`, `Command execution.actor/seat scope when established`, `Command execution.lifecycle and outcome`, `Command execution.audit correlation ID`, `Relay quota.Booking FK`, `Relay quota.UTC day`, `Relay quota.used count`, `Delivery outbox.Unique logical effect key`, `Delivery outbox.entry or receipt FK`, `Delivery outbox.recipient identity and address`, `Delivery outbox.notice/relay kind`, `Delivery outbox.persisted Message-ID`, `Delivery outbox.attempts` and `Delivery outbox.transport outcome`.
- [ ] T005 [P] Implement configuration, reusable verified return-identity checks from trusted receiver evidence, and the effective enablement policy in `packages/features/bookings/lib/replies/settings.ts`. Apply `data-model.md` definitions for `Reply settings.Instance enablement and inbound domain`, `Reply settings.setup provider`, `Reply settings.independently configured inbound sources` and `Reply settings.host and event-type booleans`. Implement partner allowlisting in beta from February 22, 2027, configured-instance defaults and explicit opt-out in GA v6.5 from April 5, 2027, and host precedence over event settings. Use explicit release modes.
- [ ] T006 [P] Implement normalized submission validation and durable intake in `packages/features/bookings/lib/replies/intake.ts` per `specs/001-booking-replies/contracts/inbound-mail.md`. Atomically persist acceptance and the work marker, deduplicate provider retries and cross-source logical messages while retaining source diagnostics, and bound no-Message-ID replay detection.
- [ ] T007 Implement leased claims, due-work recovery and retry classification in `packages/features/bookings/lib/replies/worker.ts` and invoke through `apps/web/app/api/tasks/cron/route.ts`. Use opaque job IDs, retry transient failures after 1, 2 and 4 minutes, purge staged content after processing and retain terminal diagnostics for the prescribed window.

## Phase 3 — US1 · Reply to a booking email (P1, MVP)

**Goal**. Let participants reply to booking mail and let hosts answer from email or the Conversation panel.

**Independent test**. Reply to an enabled confirmation, answer from the host panel and reply to the relay. Confirm one thread, one copy per eligible recipient, and host-only visibility for a forwarded reply from an outsider.

- [ ] T008 [P] [US1] Implement lazy stable route creation and recipient-specific outbound references in `packages/features/bookings/lib/replies/outboundMetadata.ts`. Add the booking Reply-To and terminal booking number to eligible mail using `packages/emails/email-manager.ts`, `packages/emails/templates/_base-email.ts` and `apps/web/app/api/cron/bookingReminder/route.ts`, covering the producers in T001 and preserving existing transport, sender and links.
- [ ] T009 [P] [US1] Implement envelope-token routing and subject/reference fallback in `packages/features/bookings/lib/replies/routing.ts`. Close unknown explicit tokens, reject conflicts and ambiguous fallbacks, and resolve active state from current settings.
- [ ] T010 [P] [US1] Implement bounded plain-text extraction, HTML fallback, quote/signature removal, attachment omission counts and automatic reply, bounce and loop suppression in `packages/features/bookings/lib/replies/content.ts`.
- [ ] T011 [P] [US1] Implement host, participant and outside attribution, audience snapshots and current-access intersection in `packages/features/bookings/lib/replies/audience.ts`. Reuse existing booking authorization and project safe sender, roster, booking card and links for each viewer.
- [ ] T012 [P] [US1] Implement the authenticated Postmark JSON POST adapter in `apps/web/app/api/booking-replies/inbound/postmark/route.ts`. Apply the inbound contract’s bounds, status codes and durable acknowledgement through T006.
- [ ] T013 [US1] Wire routing, extraction and audience policy into `packages/features/bookings/lib/replies/conversation.ts` and `packages/features/bookings/lib/replies/worker.ts`. Atomically write one entry, reserve the UTC-day relay quota once per eligible entry and enqueue per-recipient work. Keep overflow entries visible. For closed addresses, queue one generic notice only when return identity is verified.
- [ ] T014 [US1] Implement outbox dispatch and restart reconciliation in `packages/features/bookings/lib/replies/delivery.ts` and `packages/emails/templates/booking-reply-email.ts`. Recheck current access and enablement, exclude the sender, deduplicate mailboxes within safe recipient contexts, and send recipient-projected mail with durable threading headers through the existing transport. Correlate observable bounces and expose unresolved outcomes.
- [ ] T015 [US1] Implement authorized chronological reads and idempotent host sends per `specs/001-booking-replies/contracts/conversation.md` in `packages/trpc/server/routers/viewer/bookings/_router.ts` and `packages/features/bookings/lib/replies/conversation.ts`.
- [ ] T016 [US1] Integrate the feed and host composer in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` and authorized participant reads in `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx`. Localize Conversation, attachment omission and closure strings in `packages/i18n/locales/en/common.json`.

## Phase 4 — US2 · Act on a booking by email (P1)

**Goal**. Execute eligible CANCEL, CONFIRM and DECLINE replies with the existing booking action rules, effects and history.

**Independent test**. Send each command against a fixture in the appropriate state and compare the outcome and effects with the web equivalent. Replay the mail, race it with the web action and try an unverified sender.

- [ ] T017 [P] [US2] Implement exact first-word parsing and first-line reasons in `packages/features/bookings/lib/replies/commands.ts`. Verify recipient-bound references with aligned sender authentication or equivalent trusted mailbox evidence with explicit scope. Resolve verified host aliases and attendee cancellation rights, and treat ambiguous seat identities as unauthorized.
- [ ] T018 [P] [US2] Add typed email-reply attempt and outcome records to `packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts` and `packages/prisma/schema.prisma` with an additive audit migration. Capture claimed From and correlation independently of the audit flag and expose permitted outcomes in booking history.
- [ ] T019 [US2] Extract shared confirmation and decline orchestration into `packages/features/bookings/lib/handleConfirmation.ts` from `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`. Integrate existing cancellation via `packages/features/bookings/lib/handleCancelBooking.ts`. Share lifecycle, reason, payment and seat checks with web actions, guard concurrent transitions, and commit the transition and stable effect intents together for notifications, refunds, calendars, webhooks and workflows.
- [ ] T020 [US2] Integrate command execution and reconciliation into `packages/features/bookings/lib/replies/worker.ts` and `packages/features/bookings/lib/replies/commandExecution.ts`. Recheck actor authority and booking state, persist/audit every routed recognized attempt, and dispatch or reconcile each effect under its stable operation key.
- [ ] T021 [US2] Wire audience-limited command outcomes and notices into `packages/features/bookings/lib/replies/conversation.ts` and `packages/features/bookings/lib/replies/delivery.ts`. Deliver unauthorized commands as ordinary messages with a safe generic notice where possible. Project failure details and booking cards to verified recipients and restrict Confirm/Decline controls to authorized hosts on pending requests. Translate copy in `packages/i18n/locales/en/common.json`.

## Phase 5 — US3 · Coordinate a seated session (P1)

**Goal**. Use one slot Conversation with seat-scoped visibility and recipient-specific broadcasts.

**Independent test**. Compare two 20-seat sessions with opposite Show attendees values. Inspect both views and delivered mail for host broadcasts and seat replies, including separate seats sharing a mailbox.

- [ ] T022 [P] [US3] Extend slot audience snapshots and access intersection in `packages/features/bookings/lib/replies/audience.ts` using validated seat identity and Show attendees. Scope hidden-seat replies to the originating seat and host and allow host broadcasts to eligible seats.
- [ ] T023 [P] [US3] Carry existing validated seat access into reads in `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx` and host slot sends in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`.
- [ ] T024 [US3] Apply seat-specific projections to isolated relay envelopes, threading references, notices, booking cards, links and rosters in `packages/features/bookings/lib/replies/delivery.ts` and `packages/emails/templates/booking-reply-email.ts`. Resolve safe context before shared-mailbox deduplication.

## Phase 6 — US4 · Enable and troubleshoot inbound mail (P2)

**Goal**. Support four authenticated mail setups, inspect delivery outcomes and control replies per host and event type.

**Independent test**. Deliver from all four setups and operate two together with different setup guidance selected. Check actual sources in diagnostics. Disable one event type and verify new headers, old-address notices and pending delivery behavior.

- [ ] T025 [P] [US4] Add Mailgun form POST in `apps/web/app/api/booking-replies/inbound/mailgun/route.ts`, verifying signed timestamp/token, recognizing accepted retries and acknowledging durable intake within ten seconds.
- [ ] T026 [P] [US4] Add SendGrid multipart POST in `apps/web/app/api/booking-replies/inbound/sendgrid/route.ts`, verifying the raw signed request before parsing or accepting verified metadata from the authenticated gateway.
- [ ] T027 [P] [US4] Add authenticated normalized MIME handoff in `apps/web/app/api/booking-replies/inbound/direct/route.ts` with trusted envelope evidence and retryable storage failures. Include Postfix and Exim handoff examples in `docs/booking-replies-inbound.md`.
- [ ] T028 [P] [US4] Add authorized host and event preference writes through `packages/trpc/server/routers/viewer/me/_router.tsx` and `packages/trpc/server/routers/viewer/eventTypes/heavy/update.handler.ts`, and controls in `apps/web/modules/settings/my-account/general-view.tsx` and `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`.
- [ ] T029 [P] [US4] Implement local operational aggregates in `packages/features/bookings/lib/replies/metrics.ts`. Use distinct eligible bookings and same-window action denominators. Measure reply adoption, replies per 100 bookings, cancellation and confirmation shares, routing outcomes, source/hour volume, queue and worker/SMTP latency, failures, sends and observable bounces with bounded labels.
- [ ] T030 [US4] Add operator diagnostics and setup guidance in `packages/trpc/server/routers/viewer/admin/_router.ts` and `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx`. Enforce admin permissions at the page and procedure, show actual source and sanitized status for the newest 50 submissions within 30 days, and expose configuration and measurements without secrets or bodies. Add translated admin and preference labels in `packages/i18n/locales/en/common.json`.
- [ ] T031 [US4] Integrate diagnostic expiry into `packages/features/bookings/lib/replies/worker.ts`. Preserve deduplication and completed operation identities beyond expiry and surface increased-delay retries and terminal failures to operators.

## Phase 7 — Polish and cross-cutting validation

- [ ] T032 Execute the scenarios and record SC-001 through SC-005 evidence in `specs/001-booking-replies/quickstart.md`, including historical bookings, quota contention and rollover, multi-source replay, delayed and ambiguous delivery, rollout modes and all provider deadlines. Run focused Vitest coverage, Biome on edited code and `yarn type-check:ci --force`.

## Dependencies and execution order

Setup → Foundation → US1 → US2 and US3 → cross-cutting validation. US3 can proceed after US1’s audience, feed and relay are in place. Coordinate shared Conversation and delivery files across US2 and US3. US4 adapters, preferences and aggregates can start after Foundation. Complete US4 end-to-end validation after US1.

| Story | Parallel example |
| --- | --- |
| US1 | T008–T012 can proceed together after Foundation. T013 joins routing, content and audience with the worker. |
| US2 | T017 and T018 can proceed together after US1. T020 needs the action orchestration from T019. |
| US3 | T022 and T023 edit separate files and can proceed after US1. Integrate recipient projections in T024 after both. |
| US4 | T025–T029 can proceed together after Foundation. T030 uses the metrics from T029 and setup details from the adapter work. Run T031 after command worker integration to avoid overlapping edits. |

## Implementation strategy

Deliver US1 first with Postmark and validate reply threading, outsider handling and the host panel. Add US2 action parity and US3 seat privacy, then finish US4 operator and rollout validation across all four sources. Sequence review units by schema and inbox, actions and audit, provider and transport integration, and UI and admin wiring. Use each story’s independent test before integrating the next increment.
