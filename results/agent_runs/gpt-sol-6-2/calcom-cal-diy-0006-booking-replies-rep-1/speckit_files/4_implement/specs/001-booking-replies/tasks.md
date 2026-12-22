---
description: "Implementation tasks for Booking Replies"
---

# Tasks — Booking Replies

**Inputs** — [Spec](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/booking-replies.md), and [validation quickstart](quickstart.md).

**Task format** — Sequential ID, optional [P] for independent work, story label in story phases, and repository-relative paths. Proposed new module names identify implementation targets. Field citations use the record and field labels in the design. Story checkpoints use the spec's acceptance exercises.

## Phase 1 — Setup

- [X] T001 Trace booking email callers from `packages/emails/email-manager.ts`, `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts` and `packages/features/ee/workflows/lib/` against `specs/001-booking-replies/research.md`. Identify the actual booking on each default and custom reminder path and on reschedules that create a new row. Organize implementation into small dependency-ordered reviews and apply the implementation-stage schema and cross-package approval gates from `AGENTS.md`.

## Phase 2 — Foundational

- [X] T002 Add the additive schema and migration in `packages/prisma/schema.prisma` and `packages/prisma/migrations/`, preserving existing booking compatibility, booking-lifetime cleanup and seat scope snapshots. Implement routing fields per data-model.md `Reply address.Booking FK`, `Reply address.opaque token`, `Reply address.issued domain`, `Reply address.created time`, `Outbound reference.Unique RFC Message-ID`, `Outbound reference.booking FK`, `Outbound reference.kind`, `Outbound reference.created time`. Implement receipt fields per data-model.md `Inbound delivery.Provider`, `Inbound delivery.provider delivery key`, `Inbound delivery.canonical RFC Message-ID`, `Inbound delivery.receipt time`, `Inbound delivery.bounded routing and sender metadata`, `Inbound delivery.reported authentication`, `Inbound delivery.routing result`, `Inbound delivery.status`, `Inbound delivery.attempts`, `Inbound delivery.safe failure code`. Include isolated queue content, lease scheduling and durable dedupe keys.
- [X] T003 Extend the additive migration and schema in `packages/prisma/schema.prisma` and `packages/prisma/migrations/` with the storage and indexes for history, command/effect checkpoints, relay allowance, dispatch and preferences. Apply data-model.md `Conversation message.Booking FK`, `Conversation message.immutable sender snapshot and claimed role`, `Conversation message.verification classification`, `Conversation message.optional originating seat snapshot`, `Conversation message.audience class`, `Conversation message.sanitized text`, `Conversation message.attachment omission count`, `Conversation message.source`, `Conversation message.creation time`, `Conversation message.optional command outcome`, `Conversation message.relay status`, and identity/state rules for submission keys and chronological ordering. Apply data-model.md `Command operation and booking audit.Unique logical receipt operation`, `Command operation and booking audit.requested action`, `Command operation and booking audit.exact booking or seat scope`, `Command operation and booking audit.actor attribution`, `Command operation and booking audit.result`, `Command operation and booking audit.effect checkpoints`, `Relay allowance.Booking FK`, `Relay allowance.UTC calendar date`, `Relay allowance.count`, `Outbound work.Logical message or receipt ID`, `Outbound work.kind`, `Outbound work.individual recipient key`, `Outbound work.stable RFC Message-ID`, `Outbound work.dispatch state`, `Outbound work.safe failure code`, `Reply settings.nullable host and event-type preferences`. Regenerate Prisma types for the resulting schema.
- [X] T004 [P] Implement effective enablement and server configuration in `packages/features/bookings/lib/booking-replies/settings.ts` using the existing feature-flag pattern. Apply data-model.md `Reply settings.Instance rollout flag`, `Reply settings.inbound domain`, `Reply settings.provider display choice`, `Reply settings.server-only per-provider verification settings`, and `Reply settings.nullable host and event-type preferences`. Make the display choice independent of adapter acceptance.
- [X] T005 [P] Implement bounded normalization, durable receipt/enqueue and duplicate handling in `packages/features/bookings/lib/booking-replies/intake.ts` and `packages/features/bookings/lib/booking-replies/intakeRepository.ts`. Apply data-model.md identity/state rules for cross-provider dedupe, conflicting copies, expiring diagnostic payloads and surviving logical keys. Drop attachment contents before persistence, keep reported authentication separate from trusted evidence and acknowledge only after durable acceptance.
- [X] T006 [P] Implement worker claims, recovery and bounded retries with `packages/features/tasker/tasks/processBookingReplies.ts`, `packages/features/tasker/tasks/index.ts`, `packages/features/bookings/lib/booking-replies/workRepository.ts` and `apps/web/app/api/tasks/cron/route.ts`. Run short-interval drains with the research target and cron recovery, expiring leases and the three increasing delays. Carry work IDs in task payloads and clear queued content on terminal handling.
- [X] T007 Wire the trusted Postfix/Exim JSON handoff at `apps/web/app/api/booking-replies/inbound/direct/route.ts` with a reference gateway in `scripts/booking-replies/direct-handoff.ts` and operator setup in `docs/booking-replies-direct.md`. Enforce private mutual transport authentication and gateway assertion stripping, allow a URL-only per-route invocation with centrally configured trust, and accept exact-mailbox evidence only from authenticated submissions authorized for that address. Apply contract responses for malformed, duplicate and temporary failures.

## Phase 3 — User Story 1 · Exchange messages by replying (P1)

**Goal** — Enable ordinary inbox replies, relays and chronological booking history.

**Independent test** — On a legacy booking, enable replies and send a confirmation and reminder. Verify the stable address and numeric suffix, reply from an attendee and through the relay, then compare both authorized booking views. Repeat with a forwarded reply, stripped alias and each fallback, conflicting references, HTML-only mail and attachments.

- [X] T008 [P] [US1] Implement atomic reply-address minting, outbound RFC Message-ID registration and the typed envelope decorator in `packages/features/bookings/lib/booking-replies/envelope.ts`. Use existing numeric booking IDs and issued domains, register references before submission, and keep existing sender and delivery configuration.
- [X] T009 [P] [US1] Implement automation suppression, ordered routing, claimed sender attribution and fresh text extraction in `packages/features/bookings/lib/booking-replies/parseAndRoute.ts`. Apply data-model.md `Conversation message.sanitized text`, `Conversation message.attachment omission count` and `Conversation message.immutable sender snapshot and claimed role`. Handle ambiguous tiers, disabled/unresolved destinations, quoted history, signatures, HTML fallback, omitted attachments and empty replies. Send attributable bounces to diagnostics.
- [X] T010 [P] [US1] Implement a server-side audience policy in `packages/features/bookings/lib/booking-replies/audience.ts` for host-only outside mail, permitted participant reads, and recipient-specific projections. Apply data-model.md `Conversation message.audience class` and `Conversation message.verification classification`. Deduplicate normalized recipients and exclude the sender across aliases. Require independently validated seat authorization before exposing seated data.
- [X] T011 [US1] Wire booking mail decoration into `packages/emails/email-manager.ts`, `packages/emails/templates/_base-email.ts`, `packages/lib/getReplyToHeader.ts`, `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts` and the workflow sender paths traced in T001 under `packages/features/ee/workflows/lib/`. Cover organizer, attendee and guest confirmations, pending requests and decisions, reminders, cancellations and reschedules. Add the suffix to booking subjects and preserve the normal Reply-To on disabled mail.
- [X] T012 [US1] Implement inbound message processing, transactional history and per-recipient work scheduling in `packages/features/bookings/lib/booking-replies/processReply.ts` and `packages/features/bookings/lib/booking-replies/conversationRepository.ts`. Enforce data-model.md `Relay allowance.count` under contention and persist suppression on the message. Enqueue at most one generic unavailable notice per logical receipt, only to a verified safe return address and after automation checks.
- [X] T013 [US1] Implement configured SMTP dispatch and recipient-specific rendering in `packages/features/bookings/lib/booking-replies/dispatch.ts` and `packages/emails/templates/booking-reply-email.ts`. Recheck live settings and entitlement, render escaped text, omission count, permitted booking card and reschedule link, and permitted participant identities. Use the branded sender display name and stable reply headers. Apply data-model.md `Outbound work.stable RFC Message-ID` and `Outbound work.dispatch state`, including reconciliation of uncertain acceptance.
- [X] T014 [US1] Add protected chronological reads in `packages/trpc/server/routers/viewer/bookings/bookingReplies.handler.ts` and `packages/trpc/server/routers/viewer/bookings/_router.tsx`. Project authorized data before serialization on the existing attendee page path in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`. Preserve guest access and verify seat capability independently of the shared booking UID.
- [X] T015 [US1] Integrate the shared panel in `apps/web/modules/bookings/components/BookingConversation.tsx`, `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` and `apps/web/modules/bookings/views/bookings-single-view.tsx`. Render chronological escaped messages and omission counts. Add English labels in `packages/i18n/locales/en/common.json`.

## Phase 4 — User Story 2 · Act on a booking by replying (P1)

**Goal** — Execute authorized booking commands with existing effects and audit each resolved attempt.

**Independent test** — Compare trusted CONFIRM, DECLINE and whole-booking and seat CANCEL replies with their existing controls. Verify unauthorized, spoofed, ambiguous-seat and state-invalid attempts leave booking state intact and produce only audience-appropriate feedback.

- [X] T016 [P] [US2] Implement first-word parsing and authoritative mailbox and action-scope resolution in `packages/features/bookings/lib/booking-replies/commandPolicy.ts`. Use the contract's reason and token rules and existing reason validation. Require actual organizer and pending state for confirm/decline and exact permitted booking or seat scope for cancellation.
- [X] T017 [P] [US2] Extract canonical confirm/decline orchestration to `packages/features/bookings/lib/resolveBookingRequest.ts` from `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, preserving its callers and `packages/features/bookings/lib/handleConfirmation.ts`. Expose a guarded operation path and preserve all applicable notifications and external effects.
- [X] T018 [P] [US2] Add host-protected email-reply audit attribution and outcome mapping in `packages/features/booking-audit/lib/emailReplyAudit.ts`, using the existing BookingAudit path and data-model.md `Command operation and booking audit.actor attribution`, `Command operation and booking audit.requested action`, and `Command operation and booking audit.result` for each resolved attempt.
- [X] T019 [US2] Integrate durable command claims and effect checkpoints in `packages/features/bookings/lib/booking-replies/executeCommand.ts` and `packages/features/bookings/lib/booking-replies/processReply.ts`. Delegate to the shared request service and `packages/features/bookings/lib/handleCancelBooking.ts`. Serialize authorization/state checks with the guarded operation; resume safe effects without duplicating notifications, calendars, payments/refunds, webhooks or workflows. Project successful outcomes in Conversation and treat unauthorized commands as messages, keeping unverified attempts host-private.
- [X] T020 [US2] Add entitlement-filtered failure feedback in `packages/features/bookings/lib/booking-replies/dispatch.ts` and outcome display in `apps/web/modules/bookings/components/BookingConversation.tsx`. Recheck verification, visibility and booking state at delivery. Any Confirm/Decline link uses the existing authorized control and is limited to the actual host while pending. Add labels in `packages/i18n/locales/en/common.json`.

## Phase 5 — User Story 3 · Share a workshop conversation (P2)

**Goal** — Allow host pre-reads and seat conversations in the existing workshop visibility model.

**Independent test** — Use two 20-seat workshops with opposite Show attendees settings. Post a host pre-read and reply from a seat. Compare each permitted view, individual relay, participant line and booking link. Check hidden seats through direct access, embed and refresh, and verify privacy after settings changes and seat deletion.

- [X] T021 [US3] Refine workshop projection in `packages/features/bookings/lib/booking-replies/audience.ts` and `packages/features/bookings/lib/booking-replies/parseAndRoute.ts`. Apply data-model.md `Conversation message.optional originating seat snapshot` and `Conversation message.audience class` across bodies, identities, participant lines and booking cards. Intersect live seat visibility with scope at ingestion, and fail closed for stale or ambiguous seat membership.
- [X] T022 [P] [US3] Add the host composer and submission ID in `apps/web/modules/bookings/components/BookingConversationComposer.tsx`, including audience cues, and add its English strings in `packages/i18n/locales/en/common.json`. Use the organizer-only post contract and the existing panel data and mutation patterns.
- [X] T023 [US3] Wire the organizer-only post and shared broadcast path in `packages/trpc/server/routers/viewer/bookings/bookingReplies.handler.ts`, `packages/trpc/server/routers/viewer/bookings/_router.tsx`, `packages/features/bookings/lib/booking-replies/conversationRepository.ts` and `apps/web/modules/bookings/components/BookingConversation.tsx`. Apply data-model.md `Conversation message.source` and submission identity rules. Reuse the UTC allowance, per-recipient work, rendering and view-time visibility for web and email.

## Phase 6 — User Story 4 · Operate Booking Replies on an existing mail setup (P2)

**Goal** — Support provider migration, protected diagnostics and host/event opt-outs.

**Independent test** — Deliver through all four verified setups, switch the displayed provider during delivery, disable an event and then the host, and verify safe behavior for old replies and outbound mail. Check the admin limit, retention, metrics and body-free logs.

- [X] T024 [P] [US4] Implement the HTTPS Basic-authenticated inbound JSON adapter in `apps/web/app/api/booking-replies/inbound/postmark/route.ts` using the shared normalization, acknowledgement and work contract.
- [X] T025 [P] [US4] Implement the authenticated route-form adapter in `apps/web/app/api/booking-replies/inbound/mailgun/route.ts`, including documented content types, timestamp/HMAC checks, durable replay-key binding and retryable storage failures. Verify durable acceptance within 10 seconds.
- [X] T026 [P] [US4] Implement signed Inbound Parse in `apps/web/app/api/booking-replies/inbound/sendgrid/route.ts`. Verify ECDSA over the timestamp and original bytes before multipart normalization. Apply shared queue and safe response handling.
- [X] T027 [P] [US4] Wire owner-scoped preference validation, reads and updates through `packages/trpc/server/routers/viewer/me/updateProfile.schema.ts`, `packages/trpc/server/routers/viewer/me/updateProfile.handler.ts`, `packages/trpc/server/routers/viewer/eventTypes/heavy/update.schema.ts` and `packages/trpc/server/routers/viewer/eventTypes/heavy/update.handler.ts`. Use the effective settings service and preserve null defaults on preexisting rows.
- [X] T028 [P] [US4] Implement projected admin diagnostics reads and scheduled cleanup in `packages/features/bookings/lib/booking-replies/diagnostics.ts` and `apps/web/app/api/tasks/cleanup/route.ts`. Use data-model.md `Inbound delivery.receipt time`, `Inbound delivery.status`, `Inbound delivery.safe failure code` and `Inbound delivery.reported authentication`. Return the latest 50 safe records, expire diagnostics and payloads per retention, and retain compact dedupe keys as specified.
- [X] T029 [US4] Apply the protected admin page pattern in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx`. Show domain, displayed provider, setup guidance for all four options and bounded recent diagnostics. Apply page-level admin authorization and include localized labels in `packages/i18n/locales/en/common.json`.
- [X] T030 [US4] Integrate host General and event Advanced settings in `apps/web/modules/settings/my-account/general-view.tsx` and `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx` with English strings in `packages/i18n/locales/en/common.json`. Reflect instance availability, inherited defaults and host override.
- [X] T031 [US4] Instrument operational counters in `packages/features/bookings/lib/booking-replies/diagnostics.ts`, `packages/features/bookings/lib/booking-replies/processReply.ts` and `packages/features/bookings/lib/booking-replies/dispatch.ts`. Use the plan's cohort denominators for bookings with replies, replies per 100 bookings and reply-driven cancellation/confirmation shares. Add route and unmatched rates, hourly provider volume, processing failures, relay sends, suppression and correlated bounces. Keep message bodies and raw addresses out of metric labels and bodies out of application logs.

## Phase 7 — Polish and cross-cutting validation

- [ ] T032 Run the staged acceptance cases in `specs/001-booking-replies/quickstart.md` against provider deliveries, action parity, privacy, legacy mail and concurrent duplicates, SMTP uncertainty, UTC rollover and the combined web/email cap. Run the quickstart's focused package checks, `yarn type-check:ci --force` and Biome on changed files. Use manual browser verification or the repository-approved targeted browser suite.
- [ ] T033 Record staged timing, match rate and usability results against SC-001–SC-005 in `specs/001-booking-replies/quickstart.md`. Measure the 60-second end-to-end target and Mailgun acknowledgement separately. Record the design-partner beta and v6.5 GA rollout targets and collect the beta match and usability measurements during the corresponding rollout.

## Dependencies and execution order

- Setup → Foundation → US1. T002 → T003 precedes the independent settings, intake and worker tasks T004–T006. T007 integrates their shared contracts.
- US1 → US2 and US3. Both extend shared processing or Conversation files. Complete US2 first in a single worktree, or sequence their shared-file integrations after the independent work.
- Foundation → US4 adapter, settings API and diagnostics work. Final US4 wiring and measurements use the implemented reply, action and workshop flows. Sequence shared translation and telemetry edits with the other stories.
- All story checkpoints → cross-cutting release validation. Within each phase, integration tasks follow the prerequisites they wire.

### Parallel examples

| Story | Independent work | Integration |
|---|---|---|
| US1 | T008 envelope, T009 routing and T010 audience policy | T011–T015 |
| US2 | T016 command policy, T017 shared request service and T018 audit mapping | T019–T020 |
| US3 | T021 seat scope and T022 host composer | T023 |
| US4 | T024–T028 provider routes, preference API and diagnostics | T029–T031 |

## Implementation strategy

1. Deliver setup, foundation and US1 as the messaging MVP. Validate with trusted direct intake, existing SMTP and ordinary booking views.
2. Add US2 and validate canonical action parity, authority and feedback. Add US3 and verify shared workshop storage with recipient-specific privacy.
3. Complete US4 for multi-provider operation and settings, then validate all stories together before staged rollout.


## Implementation decisions

T001 review order is schema and migration, intake and worker, delivery and Conversation, command and seat scope, then settings and operations. The implementation request authorized resolving the schema and cross-package decisions without waiting for confirmation.

The pending organizer reminder uses the booking UID selected in `apps/web/app/api/cron/bookingReminder/route.ts`. Booking email tasks construct the calendar event from their booking ID, including the new booking row on reschedule. The shared template transport supplies the reply envelope using that event's current UID. Cal.diy has no `packages/features/ee/workflows/lib/` custom workflow senders in this checkout.

T032 and T033 remain open for the staging and rollout portions recorded in the quickstart.
