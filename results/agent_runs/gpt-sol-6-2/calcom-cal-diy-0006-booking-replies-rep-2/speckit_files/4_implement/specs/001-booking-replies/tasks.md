---
description: "Implementation tasks for Booking Replies"
---

# Tasks for Booking Replies

**Input** [Specification](spec.md), [implementation plan](plan.md), [data model](data-model.md), [research](research.md), [interface contracts](contracts/booking-replies.md), and [validation quickstart](quickstart.md).

Tasks marked `[P]` can proceed alongside the identified sibling tasks once their prerequisites are met. Story labels map to the specification. New source paths below are proposed integration points. Use the existing development guide for schema, dependency, cross-package, and E2E approvals during implementation. Stage focused reviews for persistence, ingress, actions, outbound mail, and UI.

## Phase 1 — Setup

- [X] T001 Prepare the existing PostgreSQL and SMTP test environment using `specs/001-booking-replies/quickstart.md`, `packages/prisma/docker-compose.yml`, and `packages/emails/docker-compose.yml`. Use isolated fixtures for historical, pending, paid, and seated bookings.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Add the additive persistence schema and migration in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261209000000_booking_replies/migration.sql`. Apply these canonical definitions from `data-model.md`:
  - `Booking Conversation.Booking FK`, `Booking Conversation.opaque reply token`, `Booking Conversation.issued domain`, `Booking Conversation.created time`.
  - `Conversation entry.Conversation FK`, `Conversation entry.origin`, `Conversation entry.sender role/name/address`, `Conversation entry.internal attendee or seat scope`, `Conversation entry.creation time`, `Conversation entry.plain text`, `Conversation entry.omitted-attachment count`, `Conversation entry.optional inbound operation ID`, `Conversation entry.command outcome`, `Conversation entry.original audience restriction`, `Conversation entry.participant identity keys`.
  - `Message reference.Unique outbound RFC Message-ID`, `Message reference.Conversation FK`, `Message reference.recipient identity`, `Message reference.applicable seat/action scope`, `Message reference.optional parent reference`.
  - `Inbound delivery.actual provider`, `Inbound delivery.provider receipt key`, `Inbound delivery.normalized MIME/thread references`, `Inbound delivery.accepted time`, `Inbound delivery.envelope sender/recipients`, `Inbound delivery.claimed From`, `Inbound delivery.subject`, `Inbound delivery.trusted auth summary`, `Inbound delivery.route outcome`, `Inbound delivery.retry/lease fields`, `Inbound delivery.status`, `Inbound delivery.sanitized error category`.
  - `Inbound operation.canonical envelope/message fingerprint`, `Inbound operation.opaque operation ID`, `Inbound operation.optional conversation link`, `Inbound operation.terminal disposition`, `Inbound operation.action state`.
  - `Booking action audit.Booking FK`, `Booking action audit.attempt ID`, `Booking action audit.claimed sender`, `Booking action audit.email-reply source`, `Booking action audit.command`, `Booking action audit.reason`, `Booking action audit.actual outcome`. Reuse existing booking audit storage where compatible.
  - `Daily relay counter.Conversation FK`, `Daily relay counter.UTC date`, `Daily relay counter.ordinary relay count`.
  - `Outbound intent.operation/entry ID`, `Outbound intent.purpose`, `Outbound intent.recipient identity`, `Outbound intent.Message-ID`, `Outbound intent.state`, `Outbound intent.timestamps`.
  - `Preferences.host Boolean` and `Preferences.event Boolean`.
- [X] T003 [P] Implement server-side configuration and reusable effective preferences in `packages/features/flags/config.ts` and `packages/features/bookings/lib/bookingReplies/preferences.ts` using `Preferences.instance domain and rollout`, `Preferences.primary provider`, and `Preferences.accepted provider configs` in `data-model.md`. Use runtime preference inputs so callers can re-evaluate at send, processing, and read time.
- [X] T004 Implement transactional intake and provider-independent dedupe in `packages/features/bookings/lib/bookingReplies/intake.ts` and `packages/features/tasker/repository.ts`, using the normalized contract in `specs/001-booking-replies/contracts/booking-replies.md`. Enqueue opaque IDs atomically, distinguish independent messages sharing a Message-ID, and acknowledge duplicates from overlapping providers after durable acceptance.
- [X] T005 [P] Implement the Postmark adapter in `packages/features/bookings/lib/bookingReplies/providers/postmark.ts` and wire it through `apps/web/app/api/booking-replies/inbound/[provider]/route.ts` after T004. Authenticate before normalization, bound input, preserve trusted envelope and authentication provenance, and return generic provider-appropriate acknowledgements and failures.
- [X] T006 [P] Implement short polling, claims, lease recovery, terminal content cleanup, and transient retries at 5, 20, and 60 seconds in `packages/features/bookings/lib/bookingReplies/worker.ts` and `packages/features/tasker/tasks/processBookingReply.ts`. Register the task in `packages/features/tasker/tasks/index.ts` and connect pickup through `apps/web/app/api/tasks/cron/route.ts`. Start after T004.

## Phase 3 — US1 Continue a booking conversation by email (P1, MVP)

**Goal** Participants exchange email and read their permitted history through existing booking access.

**Independent test** Reply to an enabled reminder and then to its relay. Verify the host and authorized attendee can read the exchange, an outside reply is host-only, and verified subject or parent fallback reaches the same Conversation. Repeat outbound issuance on a historical booking.

- [X] T007 [P] [US1] Implement lazy atomic address issuance and winning-tier lookup in `packages/features/bookings/lib/bookingReplies/routing.ts`. Keep accepted historical domains routable, use the existing booking ID for display, stop at invalid or ambiguous winning references, and require a verified current participant for tokenless routing.
- [X] T008 [P] [US1] Implement bounded text extraction and suppression in `packages/features/bookings/lib/bookingReplies/parseReply.ts`. Remove quotes and signatures from plain or HTML candidates, count and discard attachments, accept an attachment-only human reply, and ignore blanks, automated replies, null reverse paths, bounces, and self-generated loops. Report bounces to operations.
- [X] T009 [P] [US1] Implement claimed sender classification and independent return-mailbox verification in `packages/features/bookings/lib/bookingReplies/identity.ts`. Resolve current host email and verified secondary emails plus current attendee, guest, and seat identities. Preserve trust provenance and admit outside messages only via a valid token.
- [X] T010 [US1] Implement original audience capture and recipient-specific booking history, roster, card, and action-link projection in `packages/features/bookings/lib/bookingReplies/projection.ts`, using T009 and intersecting original visibility with current booking permissions and preferences. Keep outside entries host-only and pending decision actions host-only.
- [X] T011 [US1] Implement inbound routing and entry orchestration plus idempotent host posting in `packages/features/bookings/lib/bookingReplies/conversation.ts` and connect the worker in `packages/features/bookings/lib/bookingReplies/worker.ts`. Commit one entry per operation, charge the ordinary UTC-day quota atomically with eligible fanout intents, save entries above quota, and queue at most one generic notice for unknown tokens or disabled bookings when safe to answer a verified return path.
- [X] T012 [P] [US1] Integrate enabled Reply-To, final subject suffix, recipient-bound Message-ID persistence and lazy issuance into `packages/emails/email-manager.ts`, `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts`, and `apps/web/app/api/cron/bookingReminder/route.ts` after T007. Trace both email template paths and cover host and participant reminders, confirmations, requests, reschedules, and cancellations while preserving configured From.
- [X] T013 [US1] Implement the per-recipient outbox sender in `packages/features/bookings/lib/bookingReplies/outbox.ts`, `packages/emails/templates/booking-reply.ts`, and `packages/emails/src/templates/booking-reply.tsx` after T010–T012. Recheck access before submission, exclude the sender, render escaped text and omitted attachments with sender attribution, projected links and roster, and thread against persisted references. Preserve configured SMTP, retry definite pre-submit failures, and quarantine ambiguous submissions for reconciliation.
- [X] T014 [P] [US1] Expose owner-only history and authenticated posting with a stable client submission key through `packages/features/bookings/services/BookingDetailsService.ts` and `packages/trpc/server/routers/viewer/bookings/_router.tsx` after T011.
- [X] T015 [P] [US1] Render participant and guest history using existing server-resolved booking-page access in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` and `apps/web/modules/bookings/views/bookings-single-view.tsx` after T011.
- [X] T016 [US1] Render the host history and composer after T014 in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` and add Conversation and relay strings in `packages/i18n/locales/en/common.json`.

## Phase 4 — US2 Take booking actions by reply (P1)

**Goal** Eligible senders can cancel, confirm, or decline through existing booking actions with equivalent effects and audited outcomes.

**Independent test** Cancel a paid booking with a reason and confirm and decline separate pending requests. Check resulting state, audit, notifications, calendar, payments, workflows and webhooks. Repeat with unauthorized, stale, and duplicate replies and inspect notice permissions.

- [X] T017 [P] [US2] Parse the exact first standalone keyword and optional first-line reason in `packages/features/bookings/lib/bookingReplies/parseCommand.ts`. Treat misspellings and RESCHEDULE as ordinary text.
- [X] T018 [P] [US2] Implement action authority in `packages/features/bookings/lib/bookingReplies/actionAuthority.ts` after T009 and T012. Require operator-attested mailbox evidence or an applicable recipient-bound unguessable reference plus trusted aligned authentication, then enforce current equivalent action credentials and host-only decision authority.
- [X] T019 [P] [US2] Make the cancellation path reusable with durable operation and side-effect keys in `packages/features/bookings/lib/handleCancelBooking.ts`. Preserve existing reason, timing, scope, permission, notifications, calendar, payment, workflow and webhook behavior.
- [X] T020 [P] [US2] Extract request decision orchestration to `packages/features/bookings/lib/bookingReplies/decideBookingRequest.ts` and reuse it in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`. Preserve existing effects and make pending transitions conditional under concurrent attempts.
- [X] T021 [US2] Implement command execution and attempt audit in `packages/features/bookings/lib/bookingReplies/executeCommand.ts`, `packages/features/bookings/lib/bookingReplies/conversation.ts`, and `packages/features/booking-audit/lib/bookingReplyAudit.ts` after T017–T020 and T011. Commit transition and operation marker within one consistency boundary, checkpoint effects, reconcile ambiguous outcomes before retry, record every resolved exact attempt including denials, and save projected outcomes. Relay unauthorized text under ordinary visibility rules.
- [X] T022 [US2] Add verified eligible sender failure notices through `packages/features/bookings/lib/bookingReplies/outbox.ts` and `packages/emails/templates/booking-reply.ts` after T021 and T013. Generate cards from current recipient entitlements, include usual reschedule access where permitted, and handle command outcomes and notices independently of the ordinary quota.

## Phase 5 — US3 Converse in a seated session (P1)

**Goal** A slot has a shared Conversation whose entries and actions preserve the existing visibility and cancellation scope of each seat.

**Independent test** Announce to all seats, reply from one seat with Show attendees on and off, inspect both booking pages and individual emails, widen sharing again, and cancel just the replying seat. Private history and hidden seat identities stay private.

- [X] T023 [P] [US3] Resolve a seated slot's canonical booking for address issuance, fallback and thread lookup in `packages/features/bookings/lib/bookingReplies/routing.ts` after T007. Keep the slot address stable through individual seat cancellation.
- [X] T024 [P] [US3] Apply seat audience and current Show attendees rules in `packages/features/bookings/lib/bookingReplies/projection.ts` after T010. Capture original restrictions, project announcements individually, restrict private replies to the owning host and originating seat audience, and filter participant identities, outcome details and links across history, roster, relay and notices.
- [X] T025 [P] [US3] Carry verified originating seat credentials through cancellation in `packages/features/bookings/lib/bookingReplies/executeCommand.ts` and `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts` after T021. Check current seat entitlement, reuse seat removal effects and operation idempotency, and scope action audit to permitted viewers.
- [X] T026 [US3] Integrate seat-aware routing and audience capture into host posts and inbound messages in `packages/features/bookings/lib/bookingReplies/conversation.ts` and pass existing page seat scope in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` after T023–T025 and T015. Use the same policy for history, fanout, notices, and command outcomes.

## Phase 6 — US4 Enable and troubleshoot inbound mail (P2)

**Goal** Operators can migrate providers and diagnose deliveries. Hosts can control current reply eligibility globally and per event.

**Independent test** Deliver mail through all four ingress modes including overlapping old and new credentials. Check actual-provider status in admin, disable the event and then the host, reply to an old address, and submit unauthenticated mail.

- [X] T027 [P] [US4] Implement Mailgun signed form authorization, timestamp and replay binding, normalization and response mapping in `packages/features/bookings/lib/bookingReplies/providers/mailgun.ts` using the inbound contract.
- [X] T028 [P] [US4] Verify SendGrid Inbound Parse signatures over raw request bytes before multipart parsing and normalize trusted metadata in `packages/features/bookings/lib/bookingReplies/providers/sendgrid.ts` using the inbound contract.
- [X] T029 [P] [US4] Implement bounded RFC 822 normalization and operator gateway authorization in `packages/features/bookings/lib/bookingReplies/providers/direct.ts` and document private mTLS Postfix/Exim forwarding in `docs/booking-replies/direct-ingress.md`. Map approved client certificates, strip caller-controlled identity metadata at the gateway, prevent route bypass, and map temporary and permanent failures for the MTA. Check installed MIME parsing support before proposing a dependency.
- [X] T030 [US4] Register adapters after T027–T029 and T005 in `apps/web/app/api/booking-replies/inbound/[provider]/route.ts`. Accept independently authorized old and new providers concurrently, report actual source, and keep the configured primary provider for setup display.
- [X] T031 [P] [US4] Integrate existing account edit authorization and host preference read/write in `apps/web/modules/settings/my-account/general-view.tsx` and `packages/trpc/server/routers/viewer/me/updateProfile.handler.ts`. Use the central gate when applying the host override.
- [X] T032 [P] [US4] Integrate existing event edit authorization and event preference read/write in `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx` and `packages/trpc/server/routers/viewer/eventTypes/heavy/update.handler.ts`. Apply the same effective gate to lifecycle mail, worker processing, history and host posting.
- [X] T033 [P] [US4] Add admin-authorized configuration and diagnostics projection in `packages/trpc/server/routers/viewer/admin/_router.ts` and `packages/features/bookings/lib/bookingReplies/diagnostics.ts`. Include setup details and the most recent 50 accepted deliveries, newest first, with actual provider, envelope, subject, auth summary and status. Exclude content and credentials. Add retention cleanup via `packages/features/tasker/api/cleanup.ts` while preserving minimal dedupe markers.
- [X] T034 [US4] Implement the admin page with authorization in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx` after T033. Render escaped fields, primary provider and domain, and setup instructions. Add translated settings and admin strings in `packages/i18n/locales/en/common.json` after T016 and coordinate setting labels with T031–T032.

## Phase 7 — Polish and cross-cutting concerns

- [X] T035 Publish durable, body-free operational metrics in `packages/features/bookings/lib/bookingReplies/metrics.ts` and instrument `packages/features/bookings/lib/bookingReplies/worker.ts` and `packages/features/bookings/lib/bookingReplies/outbox.ts`. Count unique bookings with replies and replies per 100 bookings using the same cohort, cancellation and confirmation outcomes, route methods and unmatched rate, hourly provider volume, failures, retries, relay sends, bounces and turnaround. Preserve self-hosted access and external telemetry opt-out.
- [ ] T036 Run the scenarios in `specs/001-booking-replies/quickstart.md` and the Biome and type checks defined in `package.json`. Verify concurrent and cross-provider delivery dedupe, retry recovery and ambiguous submissions, UTC quota rollover, body-free logs, diagnostic expiry, action parity, and zero hidden-seat disclosure. Record four-provider and pilot results against SC-001–SC-005 and the beta and v6.5 GA targets in `specs/001-booking-replies/quickstart.md`. Local integration results are recorded there. Live provider, payment, browser, and design-partner acceptance remain pending.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 → US3 → Polish
        Foundation → US4 ────────────────┘
```

T002 and T003 can start together. T004 follows shared persistence and configuration. T005 and T006 follow T004. US2 consumes US1 routing, identity, references, Conversation and mail. US3 consumes the Conversation and action paths. US4 adapters, settings and diagnostics can start after the foundation. Verify its disablement and provider migration scenario once US1 is usable. Polish follows all stories.

### Parallel examples

- **US1** T007 routing, T008 parsing, and T009 identity can start together. After T011, T014 and T015 can run together.
- **US2** T017 parsing, T018 authority, T019 cancellation and T020 request decisions can proceed in separate files when their listed prerequisites are ready.
- **US3** T023 slot routing, T024 audience projection and T025 seat cancellation can run concurrently after their respective prerequisites.
- **US4** T027–T029 can run concurrently before route registration. T031–T033 can also proceed in separate files, coordinating the translation file at T034.

## Implementation strategy

Deliver US1 with Postmark as the first end-to-end increment and verify it with authorized and outside mailboxes before adding commands. Deliver US2 with durable action parity, then US3 with seat-specific validation. Integrate the remaining ingress modes, settings and diagnostics through US4. Complete the operational and pilot checks before rollout.

The specification supplies acceptance scenarios. Use those scenarios and the quickstart for verification. Source filenames introduced by this task list and the choice of Postmark for the first increment are implementation planning decisions.
