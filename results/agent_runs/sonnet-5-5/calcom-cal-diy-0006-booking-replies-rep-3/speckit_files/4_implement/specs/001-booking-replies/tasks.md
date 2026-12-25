---

description: "Task list for Booking Replies"
---

# Tasks: Booking Replies

**Input**: Design documents from `/specs/001-booking-replies/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md commits to Vitest unit tests per service, parser and auth verifier, and `agents/rules/testing-coverage-requirements.md` requires 80%+ coverage on new code. Playwright E2E is out of scope (plan.md).

**Organization**: Tasks are grouped by user story. Story phases follow spec priority (P1 → P2 → P3). Shared plumbing (schema, DI, reply address, outbound Reply-To, inbound pipeline core) is in Phase 2 because every story depends on it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (US1..US8), only in story phases
- Paths are repo-root relative. `BR` = `packages/features/booking-replies`.

## Conventions (apply to every task)

- Prisma only inside repositories, with `select` (never `include`); services get repos via `@evyweb/ioctopus` moduleLoader DI.
- `ErrorWithCode` in `packages/features/**`; never import `@calcom/trpc` from `packages/features`.
- Import directly from source files, no barrel imports. UI strings go to `packages/i18n/locales/en/common.json`.
- Never log message bodies (FR-041). Constrained fields are cited as `data-model.md` `Entity.field`; the canonical constraint lives there.
- Delivery slices from plan.md (each ≤500 lines / ≤10 code files): 1 = Phase 2 schema/settings, 2 = Phase 2 outbound, 3 = US8 + inbound core, 4 = US1/US5/US6, 5 = US2/US3, 6 = US4/US7/Polish. Commit and PR per slice.

## Phase 1: Setup

**Purpose**: Dependencies, config, folder skeleton

- [X] T001 Add `mailparser` and `html-to-text` (plus `@types/*`) to `packages/features/package.json` (approved as decision R-3 in `research.md`; flag for reviewer confirmation in the PR description)
- [X] T002 [P] Add env vars `BOOKING_REPLIES_INBOUND_DOMAIN`, `BOOKING_REPLIES_PROVIDER`, `BOOKING_REPLIES_POSTMARK_SECRET`, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, `BOOKING_REPLIES_SENDGRID_KEY`, `BOOKING_REPLIES_DIRECT_SECRET`, `BOOKING_REPLIES_DIRECT_ALLOWED_IPS` (per research R-13) to `.env.example` and `turbo.json` globalEnv
- [X] T003 [P] Create slice skeleton `packages/features/booking-replies/{di,repositories,services,lib/providers,dto}/` and `lib/constants.ts` (10,000 char cap, 50/day relay cap, 500 char reason cap, 5 min Mailgun skew, 30 day retention, 50 message-id cap)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, settings gate, reply address, outbound Reply-To/subject suffix, inbound pipeline core

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and settings (slice 1)

- [X] T004 Update `packages/prisma/schema.prisma` per `data-model.md`: `Booking.replyToken`, `Booking.emailMessageIds`, `Booking.messages`, `User.bookingRepliesEnabled`, `EventType.bookingRepliesEnabled`, `BookingAuditSource.EMAIL_REPLY`, models `BookingMessage` and `InboundEmailRecord` with all enums and indexes (schema change needs sign-off, decision R-1). Run `yarn prisma generate`
- [X] T005 Create migration `packages/prisma/migrations/<timestamp>_booking_replies/migration.sql` for T004, plus `INSERT ... 'booking-replies'` `Feature` row (`enabled=false`, `OPERATIONAL`) per `agents/rules/data-prisma-feature-flags.md` (data-model.md `Feature` row `booking-replies`)
- [X] T006 [P] Create Zod DTOs `BookingMessageDto`, `ConversationDto`, `InboundEmailDto` in `packages/lib/dto/` (string-literal unions for enums, per `agents/rules/data-dto-boundaries.md`; shape from `contracts/conversation-trpc.md` and `contracts/normalized-inbound-email.md`)
- [X] T007 [P] Implement `PrismaBookingMessageRepository` in `BR/repositories/PrismaBookingMessageRepository.ts` (create, `findByBookingId`, `findByProviderMessageId`, `countRelayedSince`, `updateRelayStatus`); cite `BookingMessage.providerMessageId` unique per booking for idempotency and `BookingMessage.relayedAt` for the daily count
- [X] T008 [P] Implement `PrismaInboundEmailRecordRepository` in `BR/repositories/PrismaInboundEmailRecordRepository.ts` (create-if-absent on `InboundEmailRecord.providerMessageId` + `provider`, `updateStatus`, `claimNoticeKey` using `InboundEmailRecord.noticeKey` unique, `findRecent(50)`, `deleteOlderThan(date)`)
- [X] T009 Create DI tokens and modules/containers in `BR/di/` (`tokens.ts`, `*.module.ts`, `*.container.ts` for both repositories), and register tokens in `packages/features/di/tokens.ts`
- [X] T010 [P] Implement `BR/lib/replyAddress.ts`: token generation (16 random bytes → base32 lowercase, `Booking.replyToken`), `buildReplyAddress`, `parseReplyAddress` (extract token from `reply+<token>@<domain>`), `parseSubjectBookingNumber` (`\[#(\d+)\]\s*$` after stripping `Re:`/`Fwd:`)
- [X] T011 [P] Add `ensureReplyToken` (idempotent `updateMany where replyToken is null`) and `findByReplyToken`/`findByIdForReplies`/`appendEmailMessageId` (cap 50, `Booking.emailMessageIds`) to the existing booking repository used by DI in `packages/features/bookings/repositories/` (select-only; extend the existing `PrismaBookingRepository.ts` if present, following `agents/rules/data-repository-methods.md` naming)
- [X] T012 Implement `BookingReplySettingsService` in `BR/services/BookingReplySettingsService.ts` (`isEnabledForBooking`: inbound domain set AND `booking-replies` flag via `FeaturesRepository` AND `User.bookingRepliesEnabled` AND `EventType.bookingRepliesEnabled`, host = booking owner) with DI module/container
- [X] T013 [P] Unit tests: `BR/lib/replyAddress.test.ts` (token entropy/format, address round trip, subject number parsing) and `BR/services/BookingReplySettingsService.test.ts` (each off-switch, FR-006/FR-031/FR-033)
- [X] T014 Call `ensureReplyToken` for new bookings in the booking creation path (`packages/features/bookings/lib/handleNewBooking/` — locate where `Booking` is created; additive, one call) so FR-003 holds at creation

### Outbound Reply-To and subject suffix (slice 2)

- [X] T015 Implement `packages/emails/lib/getReplyToAndSubjectSuffix.ts` (lazy token creation, returns `{ replyTo, subjectSuffix }` or empty when disabled, one address per booking, records outbound Message-ID into `Booking.emailMessageIds`) per `contracts/outbound-email.md`
- [X] T016 Apply the helper to every booking email template under `packages/emails/templates/` (organizer/attendee scheduled, rescheduled, cancelled, request, declined, reminder, seat variants, etc.; list found via `rg "extends BaseEmail" packages/emails/templates`) so `replyTo` and subject suffix ` [#<booking.id>]` are set (FR-001, FR-002, FR-004); `from` unchanged
- [X] T017 [P] Unit tests in `packages/emails/lib/getReplyToAndSubjectSuffix.test.ts` and a template spot-check test (disabled ⇒ no Reply-To/suffix; same address across emails; lazy creation for legacy booking)

### Inbound pipeline core (slice 3 core)

- [X] T018 [P] Zod schema + type for normalised email in `BR/lib/providers/inboundEmail.schema.ts` (per `contracts/normalized-inbound-email.md`, 1 MB body cap)
- [X] T019 [P] Implement `BR/lib/verifiedSender.ts` (FR-037 rule from research R-5: provider auth pass AND authenticated domain equals From domain, or restricted direct route) + `BR/lib/verifiedSender.test.ts` including forged-From cases (SC-003)
- [X] T020 [P] Implement `BR/lib/autoReplyDetection.ts` (all signals in research R-11) + `BR/lib/autoReplyDetection.test.ts` (FR-024)
- [X] T021 Implement `InboundEmailService` in `BR/services/InboundEmailService.ts`: store `InboundEmailRecord` (`provider`, `providerMessageId`, `subject` truncated to 500 per data-model.md, `authResults`, `senderVerified`, `status=QUEUED`), dedupe on unique key and return `duplicate`, enqueue Tasker `processInboundEmail` with `referenceUid=record.id`, `maxAttempts: 4` (FR-039, R-4); DI module/container
- [X] T022 Register payloads and task in `packages/features/tasker/tasker.ts` and create `packages/features/tasker/tasks/processInboundEmail.ts` (loads `BookingReplyProcessorService` via DI, sets exponential `scheduledAt` for the next attempt, marks `InboundEmailRecord.status` `FAILED` only after the last attempt per data-model.md state transitions); register in the tasks index
- [X] T023 [P] Unit tests `BR/services/InboundEmailService.test.ts` (dedupe returns 200 path, enqueue payload, status on retry) and `packages/features/tasker/tasks/processInboundEmail.test.ts` (backoff, final failure)
- [X] T024 [P] Shared route helper `apps/web/app/api/inbound-email/_lib/handleInbound.ts`: 404 when no inbound domain or flag off, body size limit (413), run provider verify → normalise → `InboundEmailService`, always respond `{"ok":true}` without echoing secrets/content (contracts/inbound-routes.md), constant-time compare helper in `BR/lib/providers/safeCompare.ts`

**Checkpoint**: Schema, settings gate, outbound Reply-To and the queue core exist. Stories can begin.

---

## Phase 3: User Story 1 - Reply to a booking email and the right people see it (Priority: P1) 🎯 MVP

**Goal**: A reply becomes a Conversation message and is relayed to everyone else; host panel and attendee page show it; host can answer by email or from the panel.

**Independent Test**: Feed a normalised reply (token address, attendee From) to `BookingReplyProcessorService`; verify one relay per other participant, none to sender, message visible in both panels, and a host reply returns to the attendee. (Provider routes arrive in US8; until then use the processor/task directly or the Postmark route from T058.)

### Tests for User Story 1

- [X] T025 [P] [US1] `BR/lib/parseReplyText.test.ts`: quote stripping (`>`, "On … wrote:", Outlook headers, `-- ` signature, `____`), HTML-only → text, 10,000 cap with truncated flag, attachment note, plain-text-only handling, command parse cases (case-insensitive, `cancelled` not a command, CANCLE typo, command in quote) per FR-007/008/011 and research R-16
- [X] T026 [P] [US1] `BR/services/BookingConversationService.test.ts`: viewer-specific label rewriting and participants line (host viewer, attendee viewer, seats hidden) per FR-027..029
- [X] T027 [P] [US1] `BR/services/ReplyRelayService.test.ts`: fan-out excludes sender, one email per recipient, subject/from/reply-to format, 50/day cap sets `HELD`, relay failure to one recipient does not stop others
- [X] T028 [P] [US1] `BR/services/BookingReplyProcessorService.test.ts` (message path): token match, idempotent duplicate delivery, auto-reply ignored, rate limit, truncation, attachments noted

### Implementation for User Story 1

- [X] T029 [P] [US1] Implement `BR/lib/parseReplyText.ts` (output `{ text, truncated, attachmentsDropped, command, reason }`; i18n key for attachment note); uses `html-to-text` for HTML-only (`BookingMessage.body`, `BookingMessage.truncated`, `BookingMessage.attachmentsDropped`, `BookingMessage.command` from data-model.md)
- [X] T030 [P] [US1] Implement `BookingMatcherService` in `BR/services/BookingMatcherService.ts` — token step only for now, structured so US6 adds number/reference steps; returns `{ booking, matchedBy }` (`BookingMessage.matchedBy`)
- [X] T031 [P] [US1] Implement `SenderClassifierService` in `BR/services/SenderClassifierService.ts` (host = `User.email` or verified secondary emails, attendee vs guest vs seat attendee via `Attendee.email`/`BookingSeat`, outside; host wins; case-insensitive; FR-010) — uses `UserRepository`/`VerifiedEmail` repo + attendee lookup via DI
- [X] T032 [US1] Implement `BookingConversationService` in `BR/services/BookingConversationService.ts`: `saveMessage` (enforcing `BookingMessage.senderKind`, `BookingMessage.senderEmail` lowercased, `BookingMessage.senderName` local-part fallback, `BookingMessage.visibility`, `BookingMessage.source`), `getConversationFor(viewer)`, `getParticipantsLabelFor(recipient)` with FR-027 redaction rules
- [X] T033 [P] [US1] Email templates `packages/emails/templates/booking-reply-relay-email.ts` and `packages/emails/src/templates/BookingReplyRelayEmail.tsx` (escaped plain text, booking card, "In this conversation" line, `Message-ID`/`In-Reply-To` headers, `"<name> via Cal.diy"` from) per `contracts/outbound-email.md`; add to `packages/emails/email-manager.ts` as `sendBookingReplyRelayEmail`
- [X] T034 [US1] Implement `ReplyRelayService` in `BR/services/ReplyRelayService.ts`: recipients (host + attendees + guests − sender; OUTSIDE → host only), per-recipient send, store `BookingMessage.relayMessageId`/`relayStatus`/`relayedAt`, 50/day cap → `HELD` (FR-025), structured metric log lines (R-15)
- [X] T035 [US1] Implement `BookingReplyProcessorService` in `BR/services/BookingReplyProcessorService.ts` (message path): ignore auto-replies, match, check settings gate, classify, parse, dedupe on `BookingMessage.providerMessageId`, save, relay, update `InboundEmailRecord` (status, `statusReason`, `matchedBookingId`, `matchedBy`); DI module/container wiring all services
- [X] T036 [P] [US1] tRPC `viewer.bookings.getConversation` in `packages/trpc/server/routers/viewer/bookings/getConversation.{handler,schema}.ts`, host access via `BookingAccessService`, returns `ConversationDto`, `NOT_FOUND` for forbidden (via `ErrorWithCode`); register in the bookings router
- [X] T037 [P] [US1] tRPC `viewer.bookings.postConversationMessage` in `packages/trpc/server/routers/viewer/bookings/postConversationMessage.{handler,schema}.ts` (host only, body 1..10000, relays like email, FR-022)
- [X] T038 [P] [US1] tRPC `publicViewer.bookingConversation` in `packages/trpc/server/routers/publicViewer/bookingConversation.{handler,schema}.ts` (uid + `seatReferenceUid` validated against booking, only `ALL_PARTICIPANTS` messages, viewer's slot, FR-028); register in the router
- [X] T039 [US1] Shared panel `apps/web/modules/bookings/components/BookingConversation.tsx` (renders body as text only, composer when `canPost`, empty state, i18n); hooks in `apps/web/modules/bookings/hooks/useBookingConversation.ts`
- [X] T040 [US1] Embed panel in host `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` and attendee `apps/web/modules/bookings/views/bookings-single-view.tsx` (gated by `booking-replies` flag and enabled setting)
- [X] T041 [US1] Add UI/email strings to `packages/i18n/locales/en/common.json` (panel labels, "via Cal.diy", "In this conversation", "Another attendee", attachment note pluralised, truncated marker)

**Checkpoint**: US1 works end to end through the processor and panels.

---

## Phase 4: User Story 2 - Cancel a booking by replying (Priority: P1)

**Goal**: `CANCEL [reason]` from host/attendee/guest/seat attendee cancels exactly like the Cancel link.

**Independent Test**: Reply `CANCEL feeling unwell` from a verified attendee; booking cancelled with reason, normal emails, audit source `email_reply` with sender; unverified or refused cases yield notice and no change.

### Tests for User Story 2

- [X] T042 [P] [US2] `BR/services/ReplyCommandService.test.ts` (cancel): attendee, host, seat attendee (own seat only), host on seated (whole slot), refusal mapping to notice, unverified sender treated as message, lowercase no reason, recurring
- [X] T043 [P] [US2] Extend `packages/features/bookings/lib/handleCancelBooking.test.ts` (or nearest existing test) for `actionSource: "EMAIL_REPLY"` and actor recorded, no behaviour change for existing sources

### Implementation for User Story 2

- [X] T044 [US2] Minimal additive change in `packages/features/bookings/lib/handleCancelBooking.ts` to accept `actionSource: "EMAIL_REPLY"` and an explicit actor (host `USER`, attendee/guest `ATTENDEE`/`GUEST`), mapped to `BookingAuditSource.EMAIL_REPLY` (FR-017, R-6); update the cancel schema in `packages/lib/` if it validates `actionSource`
- [X] T045 [P] [US2] Add `EMAIL_REPLY` audit source plumbing to the booking-audit producer/types in `packages/features/booking-audit/` (find with `rg "BookingAuditSource"`), keeping behind the `booking-audit` flag
- [X] T046 [US2] Implement cancel branch of `ReplyCommandService` in `BR/services/ReplyCommandService.ts`: permission check per FR-009, verified-sender gate via `verifiedSender` result (`InboundEmailRecord.senderVerified`), resolve `BookingSeat.referenceUid` for seat attendees, call `handleCancelBooking`, map `HttpError`/`ErrorWithCode` to a refusal outcome; store `BookingMessage.command`, `BookingMessage.commandOutcome`, `BookingMessage.commandOutcomeDetail` (FR-016), plus a `SYSTEM` entry "Cancelled by reply" with FR-029 actor redaction in `BookingConversationService`
- [X] T047 [P] [US2] Notice email template + service: `packages/emails/templates/booking-reply-notice-email.ts`, `packages/emails/src/templates/BookingReplyNoticeEmail.tsx`, `BR/services/ReplyNoticeService.ts` (types `command_not_permitted`, `command_failed`, `command_unverified` with pointer to original link; `Auto-Submitted: auto-generated`; one per sender/booking/day via `InboundEmailRecord.noticeKey`; no extra booking details, FR-015/026/030); DI wiring
- [X] T048 [US2] Hook command routing into `BookingReplyProcessorService` (command recognised → `ReplyCommandService`; not permitted/unverified → save as message + notice) and add notice strings to `packages/i18n/locales/en/common.json`
- [X] T049 [P] [US2] `BR/services/ReplyNoticeService.test.ts` (rate limit key, no details for outside senders, no action links for non-host)

**Checkpoint**: US1 + US2 independently functional.

---

## Phase 5: User Story 3 - Host confirms or declines by replying (Priority: P1)

**Goal**: Host-only `CONFIRM` / `DECLINE [reason]` with the same effects as the buttons.

**Independent Test**: CONFIRM from verified host confirms and creates the calendar event; CONFIRM from attendee, outside address or unverified "host" changes nothing and sender gets a notice.

### Tests for User Story 3

- [X] T050 [P] [US3] `packages/features/bookings/services/BookingConfirmService.test.ts` (moved logic: confirm, decline with reason, already confirmed, not pending)
- [X] T051 [P] [US3] Extend `BR/services/ReplyCommandService.test.ts` with CONFIRM/DECLINE: host via secondary verified email, attendee/guest/seat/outside blocked, unverified host blocked, already confirmed notice, Confirm/Decline buttons only for verified host on pending booking (FR-015)

### Implementation for User Story 3

- [X] T052 [US3] Extract `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` body into `packages/features/bookings/services/BookingConfirmService.ts` (`confirm({ bookingId, confirmed, reason, actor, source })`, DI module/container); keep the tRPC handler as a thin delegate; run existing `confirm.handler.test.ts` unchanged (R-6)
- [X] T053 [US3] Add confirm/decline branches to `BR/services/ReplyCommandService.ts` (host = booking owner only, verified required, `BookingAuditSource.EMAIL_REPLY` source, outcomes stored on the message)
- [X] T054 [US3] Extend `ReplyNoticeService` for `command_failed` on CONFIRM/DECLINE with the booking card plus Confirm/Decline buttons restricted to verified host + pending booking; add strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: All P1 stories complete — this is the MVP.

---

## Phase 6: User Story 4 - Seated events: one thread per time slot (Priority: P2)

**Goal**: Slot-wide Conversation; anonymisation when attendees are hidden.

**Independent Test**: Three seat attendees: host post reaches all; seat 1 post reaches host + seats 2, 3 with "Another attendee" when hidden; other slot isolated.

- [X] T055 [P] [US4] `BR/services/BookingConversationService.seats.test.ts`: hidden vs visible attendees (labels, participants line, panel output), slot isolation, SC-005 zero-leak assertions
- [X] T056 [US4] Seated handling in `ReplyRelayService` and `BookingConversationService`: recipients = host + all seat attendees of the booking row (one `Booking` row per slot, R-1 seats note), use `EventType.seatsShowAttendees` for label/participants rewriting (FR-021, FR-027)
- [X] T057 [US4] Enforce seat credentials in `publicViewer.bookingConversation` (`packages/trpc/server/routers/publicViewer/bookingConversation.handler.ts`): `seatReferenceUid` must belong to the booking and resolves viewer identity so "You"/"Another attendee" labels are right

---

## Phase 7: User Story 8 - Operators choose how inbound mail reaches Cal.diy (Priority: P2)

**Goal**: Four always-on authenticated inbound routes and the own-server delivery script.

**Independent Test**: Same reply through all four routes yields identical Conversation results; wrong secret, bad signature, stale timestamp store nothing (SC-010).

### Tests for User Story 8

- [X] T058 [P] [US8] Provider adapter tests with fixtures in `BR/lib/providers/__fixtures__/` and `BR/lib/providers/{postmark,mailgun,sendgrid,raw}.test.ts` (auth pass/fail, unset secret ⇒ reject, stale timestamp, equal normalised `from/to/subject/text` across providers, auth results captured per FR-038)
- [X] T059 [P] [US8] Route tests `apps/web/app/api/inbound-email/inboundRoutes.test.ts` (401 stores nothing, duplicate returns 200 without enqueue, 404 when disabled, 413 oversize, cross-provider acceptance regardless of configured provider)

### Implementation for User Story 8

- [X] T060 [P] [US8] `BR/lib/providers/postmark.ts` (Basic auth constant-time, normalise incl. `Headers[]` SPF/DKIM signals)
- [X] T061 [P] [US8] `BR/lib/providers/mailgun.ts` (HMAC-SHA256 `timestamp+token`, ±5 min skew, `X-Mailgun-*` signals)
- [X] T062 [P] [US8] `BR/lib/providers/sendgrid.ts` (`?key=` constant-time, `dkim`/`SPF` fields, raw mode via `mailparser`)
- [X] T063 [P] [US8] `BR/lib/providers/raw.ts` (`message/rfc822` via `mailparser` `simpleParser`, optional Bearer secret and CIDR allow-list, `routeTrusted` only when a restriction is configured and passed, max 10 MB; ignores attacker-controlled `Authentication-Results` otherwise, FR-036)
- [X] T064 [US8] Route handlers `apps/web/app/api/inbound-email/{postmark,mailgun,sendgrid,direct}/route.ts` using `handleInbound` (T024); auth strictly before any DB write
- [X] T065 [P] [US8] Delivery script `BR/scripts/cal-inbound-pipe.sh` (curl POST of stdin to the direct route, optional secret) and instructions `BR/docs/own-mail-server.md` for Postfix and Exim including restricting the route (FR-040)
- [X] T066 [US8] Add `.env.example` comments for provider setup and cross-check against `quickstart.md` prerequisites

---

## Phase 8: User Story 5 - Outside addresses and forwarded emails (Priority: P2)

**Goal**: Unlisted senders land host-only and cannot run commands.

**Independent Test**: Reply from an unlisted address: host receives it, no attendee does, attendee page hides it.

- [X] T067 [P] [US5] Tests in `BR/services/BookingReplyProcessorService.outside.test.ts`: OUTSIDE ⇒ `HOST_ONLY` and relay to host only, commands from outside become message + notice without booking details, attendee `getConversation` excludes it
- [X] T068 [US5] Enforce OUTSIDE rules in `BookingReplyProcessorService`/`BookingConversationService` (`BookingMessage.senderKind=OUTSIDE ⇒ BookingMessage.visibility=HOST_ONLY`, label with sender address for host, FR-019/028) and in the public conversation filter

---

## Phase 9: User Story 6 - Messages find their booking without the reply address (Priority: P2)

**Goal**: Fall back to subject booking number, then message references; unmatched get the notice.

**Independent Test**: Token stripped + `[#48213]` matches for participants only; token+number absent but `In-Reply-To` of a Cal.diy email matches; nothing matches ⇒ "no longer accepts replies" once per sender per day.

- [X] T069 [P] [US6] Tests `BR/services/BookingMatcherService.test.ts`: order token → number → reference, number-only requires host/attendee/guest else silent drop (FR-023, no notice, no host message), reference via `Booking.emailMessageIds`, `BookingMessage.relayMessageId`, `BookingMessage.providerMessageId`
- [X] T070 [US6] Extend `BookingMatcherService` with number and reference steps (`matchedBy` NUMBER/REFERENCE) and make processor drop-and-log (`statusReason: number_match_non_participant`) for non-participants
- [X] T071 [US6] `no_longer_accepts_replies` notice for unmatched/unknown token/disabled feature (FR-026) in `ReplyNoticeService`, plus rescheduled-booking handling (`booking_moved` notice, commands refused; research R-17) and the 30-days-after-end acceptance window for closed bookings (spec edge cases); tests added to `ReplyNoticeService.test.ts`

---

## Phase 10: User Story 7 - Hosts and operators control and monitor the feature (Priority: P3)

**Goal**: Host and event-type toggles; instance-admin page.

**Independent Test**: Turn host setting off: new emails have no Reply-To and replies to old ones get the notice. Admin page shows provider, domain, instructions, last 50 inbound emails; non-admin denied.

- [X] T072 [P] [US7] Host toggle: extend the user general-settings tRPC (`packages/trpc/server/routers/viewer/me/updateProfile.{handler,schema}.ts`) and UI `apps/web/modules/settings/my-account/general-view.tsx` for `User.bookingRepliesEnabled` ("Let people reply to booking emails"); expose it in the profile select
- [X] T073 [P] [US7] Event-type toggle: extend event-type update schema/handler under `packages/trpc/server/routers/viewer/eventTypes/` and the Advanced tab in `apps/web/modules/event-types/` for `EventType.bookingRepliesEnabled` ("Booking Replies"); also add to event type repository select
- [X] T074 [P] [US7] Admin procedure `packages/trpc/server/routers/viewer/admin/bookingReplies.{handler,schema}.ts` using `authedAdminProcedure` per `contracts/inbound-routes.md` (provider, domain, routes + configured flags only, per-provider instructions, `findRecent(50)` incl. `InboundEmailRecord.authResults`; never secret values); register in admin router
- [X] T075 [US7] Admin page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx` (permission check in page.tsx, not layout) and view `apps/web/modules/settings/admin/booking-replies-view.tsx`; add nav entry to admin settings sidebar
- [X] T076 [P] [US7] Extend `packages/features/tasker/api/cleanup.ts` (and `apps/web/app/api/tasks/cleanup` if needed) to call `PrismaInboundEmailRecordRepository.deleteOlderThan(now-30d)` (FR-041, R-14)
- [X] T077 [P] [US7] Tests: `bookingReplies.handler.test.ts` (non-admin denied, no secrets in output, ≤50 rows), cleanup purge test, settings-off integration test for outbound and inbound notice (extend `BookingReplySettingsService.test.ts`)
- [X] T078 [US7] i18n strings for settings, admin page and setup instructions in `packages/i18n/locales/en/common.json`

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T079 [P] Verify no message body is logged anywhere (`rg "logger" packages/features/booking-replies packages/features/tasker/tasks/processInboundEmail.ts`) and that metric log lines cover FR-043 events (R-15)
- [X] T080 [P] Security review pass: constant-time compares only, auth before DB write on all routes, no `credential.key` or secret in any select/response, plain-text-only rendering in panel and emails (FR-012)
- [X] T081 [P] Check import boundaries: no `@calcom/trpc` in `packages/features/**`, no barrel imports, no `as any`
- [X] T082 Run `yarn prisma generate`, `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/booking-replies packages/emails packages/features/bookings` and the confirm handler test; fix findings
- [X] T083 Run the `quickstart.md` manual scenarios 1–9 against a local instance and record deviations (not executable in this environment; recorded as deviation — nothing committed per instructions)
- [X] T084 Confirm PR slicing per plan.md (≤500 lines, ≤10 code files each) and note in each PR description the two flagged items: schema change (R-1) and new dependencies (R-3), plus the PRD sign-off items in spec Assumptions (sender trust, direct route trust) (not executable in this environment; recorded as deviation — nothing committed per instructions)

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup (1)** → **Foundational (2)** blocks everything.
- **US1 (3)** needs Phase 2. **US2 (4)** needs US1 (processor, conversation, notices skeleton). **US3 (5)** needs US2 (`ReplyCommandService`, `ReplyNoticeService`).
- **US4 (6)**, **US5 (8)**, **US6 (9)** extend US1 services; independent of each other.
- **US8 (7)** needs Phase 2 only (T018–T024); can run in parallel with US1. End-to-end by email needs US8 + US1.
- **US7 (10)** needs Phase 2; the notice part of its independent test needs US6 (T071).
- **Polish (11)** last.

### Within stories

- Tests precede implementation and should fail first; parsers/repositories before services; services before tRPC and UI; UI after tRPC.

### Parallel opportunities

- Phase 1: T002, T003. Phase 2: T006–T008, T010–T011, T013, T018–T020, T023–T024 once schema (T004–T005) is done.
- US1: T025–T028 together; T029–T031 together; T036–T038 together.
- US8: T060–T063 together; T058–T059 together.
- US7: T072–T074, T076–T077 together.
- After Phase 2, one developer can take US8 while another takes US1.

### Parallel example: User Story 1

```text
Task: "parseReplyText.test.ts in packages/features/booking-replies/lib/"
Task: "BookingConversationService.test.ts in packages/features/booking-replies/services/"
Task: "ReplyRelayService.test.ts in packages/features/booking-replies/services/"
Task: "parseReplyText.ts, BookingMatcherService.ts, SenderClassifierService.ts (distinct files)"
```

---

## Implementation Strategy

### MVP first

1. Phases 1–2, then US1 (T025–T041), US2, US3 (all P1).
2. Add the Postmark adapter and route (T060, T064 subset) early so the MVP can be exercised over HTTP; the remaining providers follow in US8.
3. Validate with quickstart scenarios 1–3, then stop and review.

### Incremental delivery

1. Foundation → US1 (message flow) → US2 → US3 (MVP, behind `booking-replies` flag, off by default).
2. US8 (all providers + script) → US5 → US6 → US4 → US7 → Polish.
3. Each slice ships as its own draft PR following plan.md slices; flag stays off until design-partner beta.

---

## Notes

- Constraints cited by `data-model.md` `Entity.field` are canonical; tasks add no narrower rules except: reason max 500 chars (research R-16, T029) and relay cap/retention constants (T003).
- Counts: 84 tasks. Setup 3, Foundational 21, US1 17, US2 8, US3 5, US4 3, US8 9, US5 2, US6 3, US7 7, Polish 6.
