---
description: "Implementation tasks for Booking Replies"
---

# Tasks: Booking Replies

**Input** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [mail contract](contracts/mail.md), [Conversation contract](contracts/conversation.md) and [validation guide](quickstart.md).

Paths are relative to the repository root. New filenames are proposed implementation locations. Field citations use the logical records and field descriptions in the data model. `[P]` identifies work on separate files that can begin together at the indicated checkpoint.

## Phase 1: Setup

- [X] T001 Prepare the isolated PostgreSQL and MailHog environment in `specs/001-booking-replies/quickstart.md`. Confirm schema and cross-package approval for implementation slices and check `packages/features/package.json` for a maintained streaming MIME parser before proposing a dependency.

## Phase 2: Foundation

- [X] T002 Add additive Prisma models and generate `packages/prisma/migrations/20261225000000_booking_replies/migration.sql` from `packages/prisma/schema.prisma`. Apply the indexes, foreign keys, defaults, uniqueness and lifecycle rules for every record in [data-model.md](data-model.md) (`Booking.id`, `Booking.uid`, `Booking.reply token`, `Booking.userId`), [data-model.md](data-model.md) (`User.reply preference`), [data-model.md](data-model.md) (`EventType.reply preference`) and [data-model.md](data-model.md) (`Instance settings.selected provider label`, `Instance settings.inbound domain`). Regenerate Prisma and check mixed-version reads on existing bookings.
- [X] T003 [P] Register the dormant operational flag in `packages/features/flags/config.ts` and centralize effective send, receipt and dispatch gates in `packages/features/bookings/replies/enablement.ts`. Handle absent event type and unresolved owner per the data model.
- [X] T004 [P] Implement the canonical intake transaction in `packages/features/bookings/replies/ingest.ts` using [data-model.md](data-model.md) (`Inbound receipt.receipt ID`, `Inbound receipt.actual trusted source`, `Inbound receipt.provider delivery key`, `Inbound receipt.receipt time`, `Inbound receipt.To/Cc`, `Inbound receipt.visible From`, `Inbound receipt.subject`, `Inbound receipt.provider-reported auth results`, `Inbound receipt.booking match`, `Inbound receipt.routing method`, `Inbound receipt.diagnostic reason`, `Inbound receipt.status`) and [data-model.md](data-model.md) (`Inbound operation.deduplication key`, `Inbound operation.canonical inputs`, `Inbound operation.tombstone`). Persist each source receipt, deduplicate logical mail across providers and enqueue work atomically. Bound input, discard attachment bytes and acknowledge only durable acceptance or duplicates.
- [X] T005 Register ID-only processing and effect jobs in `packages/features/tasker/tasks/index.ts` and `packages/features/tasker/tasks/bookingReplies.ts`. Implement recoverable atomic leases, terminal cleanup and 1/5/15-minute backoff per [data-model.md](data-model.md) (`Task.referenceUid`, `Task.type`, `Task.maxAttempts`). Preserve queued disposition during retries and keep bodies out of logs.
- [X] T006 Expose the first trusted adapter at `apps/web/app/api/booking-replies/inbound/postmark/route.ts`. Authenticate configured webhook credentials before ingest, normalize JSON per `specs/001-booking-replies/contracts/mail.md`, return 200 on acceptance and signal transient storage failure.

## Phase 3: US1 — Reach the people on a booking (P1, MVP)

**Independent check** — Reply to a Postmark-delivered fixture with “Running ten minutes late” and answer from the host sheet. Inspect separate guest/attendee/host inboxes, both booking views and a forwarded outsider reply.

- [X] T007 [P] [US1] Implement stable lazy token allocation, suffix decoration and pre-dispatch reference persistence in `packages/features/bookings/replies/outbound.ts` and wire booking mail through `packages/emails/email-manager.ts` and workflow reminder senders. Cover all request, confirmation, reminder, reschedule, cancellation and seat variants, including capture mode and legacy bookings. Follow [data-model.md](data-model.md) (`Mail reference.normalized RFC Message-ID`, `Mail reference.booking`, `Mail reference.entry`, `Mail reference.intended recipient`, `Mail reference.audience context`).
- [X] T008 [P] [US1] Implement precedence, collision and conflict handling in `packages/features/bookings/replies/routeMail.ts` using envelope/To/Cc, number and original/relay/inbound references. Detect loops and bounces before any response, correlate bounce evidence, and enqueue one generic closed notice for disabled or unresolved human mail.
- [X] T009 [P] [US1] Implement inert HTML-to-text fallback, signature and quote stripping, truncation, blank handling and localized attachment omissions in `packages/features/bookings/replies/cleanReply.ts` per [data-model.md](data-model.md) (`Conversation entry.cleaned plain text`, `Conversation entry.dropped attachment count`).
- [X] T010 [US1] Implement participant resolution and audience projection in `packages/features/bookings/replies/audience.ts` using [data-model.md](data-model.md) (`SecondaryEmail.userId`), [data-model.md](data-model.md) (`BookingSeat.attendeeId`, `BookingSeat.bookingId`) and [data-model.md](data-model.md) (`Entry audience.entryId`, `Entry audience.principal kind`, `Entry audience.principal key`, `Entry audience.scope`, `Entry audience.parent scope`). Classify visible From including verified owner aliases and guests regardless of reported authentication. Intersect grants with current access before serializing or sending. Keep outsiders host-only and gate seated rollout until US3.
- [X] T011 [US1] Connect worker and composer writes to `packages/features/bookings/replies/conversation.ts` per [data-model.md](data-model.md) (`Conversation entry.stable ID`, `Conversation entry.bookingId`, `Conversation entry.parentEntryId`, `Conversation entry.kind`, `Conversation entry.source`, `Conversation entry.received or posted time`, `Conversation entry.actor address/name`, `Conversation entry.role at receipt`, `Conversation entry.user/attendee/seat identity`, `Conversation entry.source operation key`) and [data-model.md](data-model.md) (`Daily distribution.bookingId`, `Daily distribution.UTC date`, `Daily distribution.counter`, `Daily distribution.relay reservation`). Commit entry, grants, quota and recipient intents together. Preserve history at the cap and enqueue one private limit notice.
- [X] T012 [US1] Render one recipient-specific message in `packages/emails/templates/booking-reply-email.ts` and dispatch via `packages/features/bookings/replies/deliver.ts` per [data-model.md](data-model.md) (`Effect intent.operationId`, `Effect intent.effect kind`, `Effect intent.logical target`, `Effect intent.rendered audience context`, `Effect intent.outbound Message-ID`, `Effect intent.delivery outcomes`). Omit sender and duplicate mailboxes, recheck gates and audience, render authorized card/links/roster, and record transport acceptance. Reconcile uncertain outcomes before resending.
- [X] T013 [US1] Expose owner compose, paginated authorized history and list counts in `packages/trpc/server/routers/viewer/bookings/_router.tsx` alongside `packages/trpc/server/routers/viewer/bookings/getBookingDetails.handler.ts`. Enforce composer body, idempotency key and parent contract server-side and order visible entries by time and ID.
- [X] T014 [US1] Wire Conversation, host compose and count into `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` and `apps/web/components/booking/BookingListItem.tsx`. Add English strings for this slice in `packages/i18n/locales/en/common.json`.
- [X] T015 [US1] Render the authorized participant projection in `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx`. Resolve seat/session access before SSR, issue a short-lived participant session after a stored-mailbox challenge for ambiguous anonymous access, and exclude private responses from shared caches.

## Phase 4: US2 — Act on a booking by reply (P1)

**Independent check** — Compare each command with its button on paired bookings. Include guest CONFIRM, a verified owner alias, a required reason, a paid seat, multiple matching seats and a concurrent decision. Compare all effects and audit outcomes.

- [X] T016 [P] [US2] Parse exact first-word commands after cleanup in `packages/features/bookings/replies/command.ts`. Persist [data-model.md](data-model.md) (`Command attempt.operation ID`, `Command attempt.booking`, `Command attempt.actor`, `Command attempt.evidence or verification state`, `Command attempt.seat`, `Command attempt.verb`, `Command attempt.first-line reason`, `Command attempt.outcome`, `Command attempt.timestamps`). Keep ordinary text on the message path.
- [X] T017 [P] [US2] Extend the audit schemas and writer in `packages/features/booking-audit/lib/bookingReplyAudit.ts` and corresponding Prisma enum migration for [data-model.md](data-model.md) (`Booking audit.BookingAuditSource`, `Booking audit.claimed actor address`, `Booking audit.resolved actor`, `Booking audit.verb`, `Booking audit.outcome`, `Booking audit.seat`, `Booking audit.operationId`). Write deterministic typed attempt/outcome records even without the organization audit producer.
- [X] T018 [US2] Share conditional booking/seat transition claims and durable effect intents between button and reply paths in `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/features/bookings/lib/handleConfirmation.ts`. Preserve existing actor, deadline, reason, last-seat, calendar, payment, notification, webhook, workflow and availability semantics. Serialize concurrent decisions and reconcile ambiguous external outcomes.
- [X] T019 [US2] Integrate verified command completion with the existing booking action flows in `packages/features/bookings/replies/completeCommand.ts` and `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`. Verify independently or direct the stored authorized recipient to the existing flow, resume the same attempt, recheck state and authority, and require explicit seat selection for ambiguity.
- [X] T020 [US2] Dispatch commands from `packages/features/tasker/tasks/bookingReplies.ts` and project [data-model.md](data-model.md) (`Conversation entry.command`, `Conversation entry.reason`, `Conversation entry.outcome`) in `packages/features/bookings/replies/conversation.ts`. Link each attempt and verified completion to its scoped action entry and EMAIL_REPLY audit. Relay denied-role text normally and send private explanations with only recipient-authorized controls. Localize notices in `packages/i18n/locales/en/common.json`.

## Phase 5: US3 — Talk to a workshop session (P2)

**Independent check** — Compare two 20-seat sessions with opposite visibility. Try a broadcast, a question and a private answer from both host interfaces. Inspect another seat and another slot for disclosures in inboxes, rosters, history and counts.

- [X] T021 [US3] Implement slot-local grants and current visibility checks in `packages/features/bookings/replies/audience.ts` using [data-model.md](data-model.md) (`EventType.seatsShowAttendees`). Cover visible sessions, private seat questions, host broadcasts and removed/reassigned seats. Apply the same projection to links, identities, counts and pagination.
- [X] T022 [P] [US3] Resolve private email continuations through recipient-specific references in `packages/features/bookings/replies/routeMail.ts`. Carry inherited scope into delivery, hold ambiguous host replies for an explicit audience choice, and keep old private entries private across visibility changes.
- [X] T023 [P] [US3] Add separate broadcast and parent-bound reply actions to `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` with labels in `packages/i18n/locales/en/common.json`. Pass explicit intent to the owner mutation and reject invalid or out-of-slot parents without distributing.
- [X] T024 [US3] Activate seated correspondence through `packages/features/bookings/replies/conversation.ts` once scoped projections and compose controls are wired. Revalidate eligible membership at dispatch and render hidden roster members by role in `packages/emails/templates/booking-reply-email.ts`.

## Phase 6: US4 — Receive replies on the instance’s own terms (P2)

**Independent check** — Submit the same fixture through each transport, switch providers during delivery, disable each preference, and send without an inbound domain. Inspect actual source, closed notices, legacy headers, admin access and expiry.

- [X] T025 [P] [US4] Implement signed timestamp-checked Mailgun form/multipart ingestion in `apps/web/app/api/booking-replies/inbound/mailgun/route.ts`. Handle repeated tokens idempotently and acknowledge durable intake within ten seconds.
- [X] T026 [P] [US4] Implement gateway-authenticated private upstream ingestion in `apps/web/app/api/booking-replies/inbound/sendgrid/route.ts`. Normalize multipart fields or raw MIME under the mail contract and reject untrusted access before enqueue.
- [X] T027 [P] [US4] Build the Postfix/Exim pipe in `scripts/booking-replies/mta-pipe.ts` and restricted Unix listener in `scripts/booking-replies/mta-listener.ts`. Stream raw mail and envelope recipients into canonical intake, propagate temporary failures and support on-premises operation using OS-level access.
- [X] T028 [US4] Wire authorized user and event preference mutations to `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/general/page.tsx` and `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`. Apply the specified default-on labels and localize settings in `packages/i18n/locales/en/common.json`.
- [X] T029 [US4] Implement admin-only settings, provider selection and latest-50 receipt procedures in `packages/trpc/server/routers/viewer/admin/_router.ts`. Selection controls setup guidance while individually configured sources remain trusted until revoked. Use bounded diagnostics and narrow selects.
- [X] T030 [US4] Add the protected, discoverable admin page in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/admin/booking-replies/page.tsx`. Show domain, provider-specific setup and receipt projections per the Conversation contract. Add translated setup, status and diagnostic labels to `packages/i18n/locales/en/common.json`.
- [X] T031 [US4] Schedule diagnostic expiry in `packages/features/tasker/api/cleanup.ts`. Purge 30-day receipts independently of booking history, audit, aggregate counters and required deduplication records.

## Phase 7: Polish and cross-cutting validation

- [X] T032 Instrument durable transitions and expose the aggregate report in `packages/features/bookings/replies/metrics.ts`. Follow `specs/001-booking-replies/plan.md` for cohort denominators, route shares, genuine unmatched rate, reply action shares, hourly source volume, failures, accepted sends and bounces. Deduplicate events and use privacy-safe dimensions.
- [X] T033 Run `specs/001-booking-replies/quickstart.md` including existing regression suites, scoped browser journeys, PostgreSQL races, restart/ambiguous send recovery, gate changes, the 51-message quota and midnight reset. Run Biome on changed files and `yarn type-check:ci --force`.
- [ ] T034 Record release evidence against `specs/001-booking-replies/plan.md` and `specs/001-booking-replies/quickstart.md`: unaided exchanges and partner diagnosis, measured unmatched rate, paid/seat parity, pilot comparisons and all four transport checks. Apply the dated rollout and rollback criteria at their respective milestones.

## Dependencies and parallel execution

Setup → foundation → US1. After US1, US2, US3 and US4 can use the same ordinary-booking fixture independently. Integrate shared worker, audience and translation edits sequentially. Complete all four stories before final validation.

- **Foundation** — T003 and T004 can proceed together after schema generation.
- **US1** — T007–T009 can proceed together before integrating entry creation.
- **US2** — T016 and T017 can proceed together before wiring command outcomes.
- **US3** — After T021 settles the audience rules, T022 and T023 can implement the two continuation paths in parallel.
- **US4** — T025–T027 can implement separate adapters against the established intake contract.

## Implementation strategy

Deliver setup, foundation and US1 as the ordinary-booking MVP using Postmark. Demonstrate the two-way exchange before enabling commands or seated sessions. Integrate action parity, workshop privacy and operator controls in priority order. Split schema, service and UI changes into reviewable PRs under repository size limits. Keep rollout controlled by the operational flag throughout.
