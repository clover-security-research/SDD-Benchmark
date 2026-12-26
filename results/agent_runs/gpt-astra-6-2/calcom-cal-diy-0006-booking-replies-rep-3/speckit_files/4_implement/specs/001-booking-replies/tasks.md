---
description: "Implementation tasks for Booking Replies"
---

# Tasks: Booking Replies

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md).

Paths are relative to the repository root. New modules below use proposed filenames. Field references use the record labels from the data model, which groups some related records in one row. Each phase ends with an observable checkpoint. Keep implementation reviews within the repository's code-size limits.

## Phase 1: Setup

Prepare the isolated mail and database environment.

- [X] T001 Configure fixture-only domain and adapter credential examples in `.env.example`; exercise PostgreSQL, MailHog and Tasker startup from `specs/001-booking-replies/quickstart.md`. Confirm the migration and bounded MIME-parser dependency choices through the repository’s implementation review process.

## Phase 2: Foundational

Establish durable records and common policy before implementing any story.

- [X] T002 Add booking identity and enablement fields to `packages/prisma/schema.prisma` per data-model.md: Booking.id, Booking.replyToken, User.bookingRepliesEnabled, EventType.bookingRepliesEnabled and Settings.selected provider. Preserve existing bookings and instance configuration.
- [X] T003 Define intake, reference and processing records in `packages/prisma/schema.prisma` per data-model.md: Receipt.ID, Receipt.actual adapter, Receipt.provider delivery ID, Receipt.acceptedAt, Receipt.From, Receipt.To/Cc, Receipt.subject, Receipt.reported auth, Receipt.bookingId, Receipt.route, Receipt.logical message key, Receipt.status, Receipt.dueAt, Receipt.failure/suppression reason; Mail reference and inbound work.canonical Message-ID, Mail reference and inbound work.bookingId, Mail reference and inbound work.direction, Mail reference and inbound work.entry, Mail reference and inbound work.recipient, Mail reference and inbound work.conversation parent, Mail reference and inbound work.canonical identity, Mail reference and inbound work.lease, Mail reference and inbound work.attempts and Mail reference and inbound work.next due time. Implement the specified indexes and separate transient content from receipts.
- [X] T004 Define entry, audience and relay tables in `packages/prisma/schema.prisma` per data-model.md: Conversation entry and audience.ID, Conversation entry and audience.bookingId, Conversation entry and audience.server timestamp, Conversation entry and audience.sender display/address/role, Conversation entry and audience.attendee, Conversation entry and audience.seat snapshot, Conversation entry and audience.source, Conversation entry and audience.parent, Conversation entry and audience.text, Conversation entry and audience.omitted attachment count, Conversation entry and audience.action/result, Conversation entry and audience.scope, Conversation entry and audience.relay result and Conversation entry and audience.(entry,principal); Daily relay count and outbox.(bookingId,UTC date), Daily relay count and outbox.count, Daily relay count and outbox.(entry,recipient,purpose), Daily relay count and outbox.Message-ID, Daily relay count and outbox.state, Daily relay count and outbox.attempt, Daily relay count and outbox.provider reference and Daily relay count and outbox.sanitized result. Implement the specified indexes and deduplication keys including notices and challenges.
- [X] T005 Define command, effect and aggregate records in `packages/prisma/schema.prisma` per data-model.md: Command attempt.inbound work ID, Command attempt.booking, Command attempt.seat snapshot, Command attempt.claimed and verified actor, Command attempt.canonical target address, Command attempt.keyword, Command attempt.reason, Command attempt.outcome, Command attempt.operationId, Command attempt.source and Command attempt.verification digest; Action operation and effects.intent ID, Action operation and effects.booking/seat transition precondition, Action operation and effects.effect type and Action operation and effects.stable per-target key; Operational aggregates.hour bucket, Operational aggregates.provider, Operational aggregates.route, Operational aggregates.outcome, Operational aggregates.effect, Operational aggregates.counts and Operational aggregates.booking-level facts. Generate and inspect the additive migration in `packages/prisma/migrations/20261225000000_booking_replies/migration.sql`, apply to a legacy fixture and regenerate Prisma types.
- [X] T006 [P] Register the operational flag in `packages/features/flags/config.ts` and implement the four-gate policy in `packages/features/bookings/booking-replies/enablement.ts` per data-model.md: Settings.instance domain, Settings.allowed source credentials and Settings.operational flag. Resolve host and event preferences using narrow selects and fail closed on missing policy.
- [X] T007 [P] Generate tokens at booking creation and implement conditional lazy allocation with collision retry and concurrent winner reread in `packages/features/bookings/booking-replies/replyToken.ts`; wire into booking creation paths writing `packages/prisma/schema.prisma` and verify stable identity across retained rows.

## Phase 3: US1 — Reach the people on a booking (P1, MVP)

**Independent test.** Reply to a reminder, answer from booking details, then reply to a forwarded copy. Compare three inboxes and pages for content, copy counts and host-only visibility. Use an ordinary booking for this increment and keep seated relay closed until US3.

- [X] T008 [P] [US1] Add failing mail and ingress contract fixtures in `packages/features/bookings/booking-replies/booking-replies.mail.test.ts` for decorated booking mail, unchanged unrelated mail, Postmark responses, route precedence, MIME variants, loops and closed destinations.
- [X] T009 [P] [US1] Add failing database and page-access scenarios in `packages/features/bookings/booking-replies/booking-replies.conversation.integration.test.ts` for guest round trips, outside mail, owner-only posts, retries, concurrent legacy sends and the UTC quota boundary.
- [X] T010 [US1] Decorate organizer, attendee, guest and workflow booking sends in `packages/emails/email-manager.ts`, `packages/emails/templates/_base-email.ts` and `apps/web/app/api/cron/bookingReminder/route.ts`. Cover requests, confirmations, reminders, reschedules and cancellations; preserve transport options, record Message-ID before dispatch and apply contract headers once.
- [X] T011 [US1] Implement bounded normalized intake in `packages/features/bookings/booking-replies/intake.ts` and authenticated Postmark JSON in `apps/web/app/api/inbound-email/postmark/route.ts`. Atomically persist each physical receipt and acquire one logical operation across adapters using the identity fallback chain. Implement all hosted response codes and acknowledgment deadline in contracts/interfaces.md.
- [X] T012 [US1] Implement claimed, due-time processing in `packages/features/bookings/booking-replies/processReceipt.ts` and register with `packages/features/tasker/task-processor.ts`. Queue opaque IDs, recover expired leases, schedule 1/5/15-minute retries, sanitize errors and erase transient content on terminal outcomes.
- [X] T013 [US1] Implement normalization and matching in `packages/features/bookings/booking-replies/parseReply.ts` and `packages/features/bookings/booking-replies/resolveBooking.ts`: validate one From, suppress automated/OOO/DSN mail before responses, correlate bounces, strip HTML/quotes/signatures, bound Unicode text, count omitted attachments and ignore empty replies. Resolve local To/Cc token, number or thread, reject conflicts and deduplicate the exact closed-address notice.
- [X] T014 [US1] Classify roles and snapshot entry principals in `packages/features/bookings/booking-replies/audience.ts`; preserve plus tags, include verified owner addresses, limit outside messages to host and intersect snapshots with current access for sends and reads. Reject cross-booking parents and prevent broader child scope.
- [X] T015 [US1] Implement common inbound/panel append and dispatch in `packages/features/bookings/booking-replies/conversation.ts` and `packages/features/bookings/booking-replies/relay.ts`. Atomically reserve daily capacity before fan-out, save suppressed entries, exclude sender aliases, recheck enablement, claim per-recipient intents and reconcile uncertain handoffs before retry. Render escaped text, via display, visible audience and recipient-specific booking card per contract.
- [X] T016 [US1] Expose list and owner-only idempotent post through `packages/trpc/server/routers/viewer/bookings/_router.tsx` and public booking capability reads in `packages/features/bookings/booking-replies/conversationRead.ts`. Validate text, parent and key reuse; apply principal filtering before keyset pagination and total. Return chronological entries with deterministic ties.
- [X] T017 [US1] Wire Conversation reads, owner composer, private parent selection and scoped list counts into `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`, `apps/web/modules/bookings/views/bookings-single-view.tsx`, `apps/web/components/booking/BookingListItem.tsx` and `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx`. Translate UI and relay strings in `packages/i18n/locales/en/common.json`.

## Phase 4: US2 — Act on a booking by reply (P1)

**Independent test.** Compare verified CANCEL, CONFIRM and DECLINE with the existing controls on equivalent bookings. Inspect downstream effects and history. Try attendee CONFIRM, stale decisions, expired proof and a concurrent UI decision.

- [X] T018 [P] [US2] Add failing verification contract tests in `packages/features/bookings/booking-replies/booking-replies.commands.test.ts` covering exact first words, quoted commands, authorization, reason, challenge destination, read-only GET, expiry and replay.
- [X] T019 [P] [US2] Add failing PostgreSQL action parity and race scenarios in `packages/features/bookings/booking-replies/booking-replies.actions.integration.test.ts` including paid bookings, concurrent decisions and interrupted effects.
- [X] T020 [US2] Implement command classification and durable attempt handling in `packages/features/bookings/booking-replies/commands.ts` after normalization. Use first-line reason; classify typos as messages. Route unauthorized commands as ordinary messages with separate safe explanations, record stale/refused outcomes and restrict cards/controls to proven access.
- [X] T021 [US2] Implement bound single-use challenges in `packages/features/bookings/booking-replies/verifyCommand.ts` and `apps/web/app/booking-replies/verify/route.ts`. Send only to entitled stored address, preview on GET and consume on explicit POST; recheck all gates, role, scope, state, timing and required reason.
- [ ] T022 [US2] Share transition guards and resumable lifecycle effects between `packages/features/bookings/lib/handleCancelBooking.ts`, `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` and `packages/features/bookings/booking-replies/actionOperation.ts`. Win the transition atomically before calendar, refund/payment, notifications, workflows or webhooks; use stable effect keys and reconcile ambiguous external results.
- [X] T023 [US2] Project all attempts into host history and successful actions into the authorized Conversation in `packages/features/bookings/booking-replies/commandHistory.ts`; integrate the existing booking audit projection, correlate by operationId even when audit is optional, and translate proof and result strings in `packages/i18n/locales/en/common.json`.

## Phase 5: US3 — Talk to the workshop audience (P2)

**Independent test.** Repeat a three-seat exchange with Show attendees on and off. Inspect a second slot and generic link, broadcast to 20 seats and cancel one paid seat.

- [X] T024 [P] [US3] Add failing visibility and delivery matrix tests in `packages/features/bookings/booking-replies/booking-replies.seats.integration.test.ts` for visible/hidden seats, separate slots, historical visibility changes, deleted registrations, private parent references and ambiguous host replies.
- [X] T025 [P] [US3] Add failing seat cancellation parity tests in `packages/features/bookings/booking-replies/booking-replies.seat-actions.test.ts` for payment, remaining registrations and stale verification.
- [X] T026 [US3] Extend `packages/features/bookings/booking-replies/audience.ts` and `packages/features/bookings/booking-replies/conversationRead.ts` to resolve current seat-link capabilities, restrict to one slot and preserve private seat/host threads across reads, counts, broadcasts and replies. Apply restrictions to identities, headers and links, including generic-link reads.
- [X] T027 [US3] Extend `packages/features/bookings/booking-replies/relay.ts` and `packages/features/bookings/booking-replies/resolveBooking.ts` to recover parent scope from per-recipient Message-ID, send individual broadcast copies, and direct ambiguous host responses to panel selection. Verify visible-seat discussion against the same-slot audience.
- [X] T028 [US3] Enforce the existing seat cancellation control at challenge and consumption in `packages/features/bookings/booking-replies/verifyCommand.ts` and `packages/features/bookings/booking-replies/actionOperation.ts`; bind payment and lifecycle effects to the affected registration.

## Phase 6: US4 — Operate inbound mail (P2)

**Independent test.** Deliver one message through all four trusted sources across a provider switch. Inspect admin receipts, revoke a source, disable replies and retry an old address.

- [X] T029 [P] [US4] Add failing hosted/local ingress contract tests in `packages/features/bookings/booking-replies/booking-replies.adapters.test.ts` covering credentials, replay, malformed/oversize input, unavailable storage and local caller permissions.
- [X] T030 [P] [US4] Add failing operations tests in `packages/features/bookings/booking-replies/booking-replies.operations.integration.test.ts` for migration overlap, physical versus logical counts, receipt ordering, retention, admin authorization and preference precedence.
- [X] T031 [P] [US4] Implement Mailgun form signature/timestamp and retry-aware replay validation in `apps/web/app/api/inbound-email/mailgun/route.ts`; normalize contract fields into shared durable intake with the actual adapter.
- [X] T032 [P] [US4] Implement credential-checked SendGrid multipart handling in `apps/web/app/api/inbound-email/sendgrid/route.ts`; bound input and discard attachment bytes before durable intake.
- [X] T033 [P] [US4] Implement restricted Postfix/Exim stdin pipe in `scripts/booking-replies-ingest.ts` and permission-limited local ingestion in `packages/features/bookings/booking-replies/localIngest.ts`. Stream and bound RFC 5322 parsing, enforce OS access, exit successfully only after durable acceptance and signal temporary storage failure.
- [X] T034 [US4] Wire host General and event Advanced preferences through existing permission-aware update procedures and `apps/web/modules/settings/my-account/general-view.tsx` and `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`; translate specified labels in `packages/i18n/locales/en/common.json`.
- [X] T035 [US4] Add admin settings, navigation and translated source-specific setup guidance via `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/admin/booking-replies/page.tsx` and `packages/features/bookings/booking-replies/adminSettings.ts`. Enforce admin at page and procedure, show domain and newest 50 sanitized receipts by time then ID; switch guidance independently of trusted credentials.
- [X] T036 [US4] Implement receipt retention, bounce correlation reporting and durable aggregate updates in `packages/features/bookings/booking-replies/metrics.ts`; register cleanup with `packages/features/tasker/task-processor.ts` and expose FR-016 reports through `packages/features/bookings/booking-replies/adminSettings.ts`. Use plan denominators, deduplicate logical replies/actions, count physical arrivals by actual provider/hour, and preserve non-identifying aggregate facts after cleanup.

## Phase 7: Polish and cross-cutting verification

Verify the integrated journeys and pilot gates.

- [ ] T037 Exercise focused Playwright journeys and MailHog/PostgreSQL checks from `specs/001-booking-replies/quickstart.md`; verify billing parity, adapter overlap, crash recovery, per-recipient privacy and all acceptance thresholds. Run focused Vitest suites, Biome on changed files and `yarn type-check:ci --force`.
- [ ] T038 Validate staged flag settings and metrics against `specs/001-booking-replies/plan.md` at the Jan 25 demo, Feb 22 partner beta, Mar 15 privacy/payment review and Apr 5 configured-instance GA gates. Check unmatched rate, copy counts, unauthorized transitions and pilot action-share comparisons before expanding rollout.

## Dependencies and parallel execution

Setup → foundation → US1. US2 builds on US1 intake and Conversation. US3 needs US1 audience handling and US2 for verified seat cancellation. US4 can start after US1 while US2/US3 proceed. Integrate shared worker, translation and configuration edits sequentially. All four stories feed final verification.

| Story | Parallel example after prerequisites |
|---|---|
| US1 | Write the mail contract fixtures alongside the database and access scenarios. |
| US2 | Write verification tests alongside the action-effect parity fixtures. |
| US3 | Write the seat visibility matrix alongside the paid-seat cancellation tests. |
| US4 | After the contract tests, implement the Mailgun, SendGrid and local adapters independently against shared intake. |

## Implementation strategy

Deliver US1 with Postmark on an ordinary booking as the first independently demonstrable slice. Keep rollout gated while adding verified actions, seated privacy and the remaining operator workflows. Run each story’s independent test at its checkpoint, then validate all four together before enabling the pilot.

Implementation decisions: use an additive PostgreSQL migration with a database default for new booking tokens across all writers. Use MailParser's streaming API behind a bounded local pipe. The operational switch starts disabled.

## Implementation verification

- The PostgreSQL migration applied to an empty database after all preceding migrations. A legacy booking acquired one token across concurrent writers.
- Chromium exercised the public conversation, owner composer, admin receipts and explicit confirmation pages. Verified CONFIRM, DECLINE and CANCEL changed state through the existing handlers. Preview left the original state intact.
- MailHog and PostgreSQL recorded two eligible recipients for the ordinary guest reply, twenty individual copies for the workshop broadcast, and one logical reply across Postmark, Mailgun, SendGrid and local ingestion. Changing workshop visibility preserved the private parent thread.
- The paid-seat fixture used a simulated payment boundary. It verified one refund, one deleted registration, unchanged payment and registration for the other seat, and replay rejection. Ambiguous external handoffs are retained for reconciliation. Recovery covers pre-transition verified commands, completed transitions awaiting history projection, and refund effects confirmed by stored payment evidence.
- T038 requires observations from the four design partners and the January–April 2027 rollout gates. The default operational flag stays disabled pending those observations. Local fixture counts do not establish beta traffic rates or pilot adoption.
- T022 remains open for interruptions partway through a lifecycle when a calendar, notification or webhook provider has accepted a request but supplied no durable acknowledgement. Such operations retain their uncertain effect identifiers and require provider evidence before retry. The worker does not replay an ambiguous handoff.
- T037 local checks passed for browser journeys, distinct recipients, seat privacy, simulated payment isolation, concurrent decisions, the UTC quota reset, increasing retry delays, receipt retention and terminal content erasure. The beta unmatched rate and four-partner acceptance threshold still require external observations.
- Final verification: the production web build completed, all nine repository type-check tasks passed, 71 focused unit tests passed with two skipped, and all 10 PostgreSQL integration tests passed.
