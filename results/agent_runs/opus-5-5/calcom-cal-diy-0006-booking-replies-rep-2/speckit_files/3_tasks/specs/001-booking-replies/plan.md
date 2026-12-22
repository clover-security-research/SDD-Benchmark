# Implementation Plan: Booking Replies — just hit Reply

**Branch**: `001-booking-replies` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Every booking email gets a **per-participant, per-booking reply address** (`reply+<128-bit token>@<inbound domain>`) and a `[#<booking id>]` subject tag. Inbound replies arrive through four authenticated paths: Postmark, Mailgun, SendGrid Inbound Parse, and the operator's own MTA via a shipped script. Each path is normalised to one `InboundEmail` shape, logged, and queued on the existing DB tasker, all within the provider timeout.

A background processor then:

1. matches the reply (token → subject number → In-Reply-To);
2. classifies the sender as host, attendee, guest, seat attendee or outside. Classification uses the token **and** the From address, never SPF/DKIM;
3. strips quotes and signatures;
4. either runs CANCEL, CONFIRM or DECLINE through the **existing** cancel and confirm code in the sender's own role, or saves a Conversation message and relays it per recipient under strict visibility rules.

Hosts see and write the Conversation in the booking details sheet. Participants see a read-only panel on their booking page with today's access rules. Admins get a read-only Booking Replies page with setup instructions and a 30-day troubleshooting log. The feature is off unless an inbound domain is set and the `booking-replies` operational flag is on. Per-host and per-event-type toggles default to on.

All technical decisions and their rationale are in [research.md](./research.md) (R1–R23).

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict), Node.js 22 (repo runtime)

**Primary Dependencies**:
- Existing: Next.js 16 (App Router for API routes and pages), tRPC, Prisma 6.16, zod, nodemailer 7 (via `packages/emails`), React email templates (`renderEmail`), `@evyweb/ioctopus` DI, the internal DB tasker (`packages/features/tasker`), the booking-audit producer.
- **New** (research R6): `postal-mime` (MIME parsing for SendGrid raw mode and the MTA path) and `html-to-text` (HTML-only replies → plain text), both added to `packages/features`.

**Storage**: PostgreSQL via Prisma.
- New tables: `BookingReplyToken`, `BookingReplyMessage`, `BookingReplyDelivery`, `InboundEmailLog`.
- New columns: `User.bookingRepliesEnabled`, `EventType.bookingRepliesEnabled`.
- Enum additions: `BookingAuditSource.EMAIL_REPLY`, `BookingAuditAction.EMAIL_REPLY_COMMAND`.
- A flag seed. See [data-model.md](./data-model.md).

**Testing**: Vitest unit and integration tests (`TZ=UTC yarn test`), Prisma test DB integration tests, one Playwright spec (host panel + admin page) behind `ready-for-e2e`. See [quickstart.md](./quickstart.md).

**Target Platform**: A self-hosted Cal.diy web app (Linux server or Vercel), plus a POSIX `sh` + `curl` delivery script on the operator's Postfix or Exim host.

**Project Type**: Web application inside a Yarn/Turbo monorepo (`apps/web` + `packages/*`).

**Performance Goals**:
- Inbound acknowledgement p95 < 1 s, hard < 10 s (FR-031).
- 95% of relays and commands complete within 2 minutes of delivery (SC-002, SC-003). The tasker cron runs every minute, and the first retry happens after 2 minutes.
- Conversation list for a booking: one indexed query (`bookingId, createdAt`).

**Constraints**:
- No message bodies, tokens or credentials in application logs (FR-036).
- Constant-time credential checks (FR-029).
- No SPF/DKIM/DMARC-based decisions (FR-013).
- No copy of the cancel or confirm logic (FR-016).
- Rate limits that apply even without Unkey/Redis (R17).
- Byte-identical outbound email when the feature is inactive (acceptance 6.1).
- PRs ≤ 500 lines and ≤ 10 code files each (CLAUDE.md).

**Scale/Scope**: The 50 relays/booking/day, 20 inbound/sender/hour and 5 notices/sender/day caps bound the load. Log retention is 30 days. Roughly 8 user stories, ~40 new code files across ~12 PRs (see PR plan).

No `NEEDS CLARIFICATION` items remain. All were resolved in research.md.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, with no ratified principles. **Decision**: use the repository's binding engineering rules as the constitution: `CLAUDE.md` plus `agents/rules/*.md`. The gates below are derived from them.

| # | Gate (source) | Pre-research | Post-design | How the design complies |
|---|---|---|---|---|
| 1 | Vertical slices; `packages/features` stays framework-agnostic (architecture-vertical-slices, architecture-features-modules) | PASS | PASS | Domain code is in `packages/features/booking-replies`. tRPC is in `packages/trpc`, React/hooks in `apps/web/modules/booking-replies` (R1). |
| 2 | No circular deps; features must not import trpc (architecture-circular-dependencies) | **RISK**: the confirm logic lives in a tRPC handler | PASS | Preparatory extraction of `BookingConfirmationService` into `packages/features/bookings/services` (R14). |
| 3 | Repositories own Prisma; services are DI-injected; no static repositories (data-repository-pattern, patterns-dependency-injection) | PASS | PASS | Four repositories with constructor-injected `PrismaClient`, services in `di/` modules and containers with `bindModuleToClassOnToken`. |
| 4 | DTOs at boundaries; no Prisma types in tRPC or React (data-dto-boundaries) | PASS | PASS | DTOs in `packages/lib/dto/` (data-model §8). |
| 5 | `select` not `include`; never expose `credential.key` (data-prefer-select-over-include) | PASS | PASS | All new queries use `select`. No credential tables are touched. |
| 6 | `ErrorWithCode` outside tRPC; `TRPCError` only in routers (quality-error-handling) | PASS | PASS | Services throw `ErrorWithCode`. The extracted confirm service converts its `TRPCError`s. |
| 7 | Factory pattern / conditionals at entry points (patterns-factory-pattern) | PASS | PASS | `InboundProviderAdapterFactory.forProvider(name)` returns one adapter per provider (auth + normalise). Per-sender-kind logic is a policy table in `lib/permissions.ts`, not nested `if`s. |
| 8 | No O(n²) (performance-avoid-quadratic) | PASS | PASS | Recipient and visibility computations index participants with `Map`/`Set`. Seats ≤ a few hundred. |
| 9 | No breaking API changes (api-no-breaking-changes) | PASS | PASS | Only optional input fields are added. The confirm handler keeps its signature. `handleCancelBooking` behaviour changes only when the new optional `actor` is passed. |
| 10 | 80%+ coverage of new code (testing-coverage-requirements) | PASS | PASS | Pure `lib/` modules are 100% unit-tested. Services have fake-repository tests. Matrices for permissions and visibility. |
| 11 | i18n for all UI strings (CLAUDE.md) | PASS | PASS | `booking_replies_*` keys in `packages/i18n/locales/en/common.json`. Emails are localised per recipient. |
| 12 | Permission checks in `page.tsx`, not `layout.tsx` (CLAUDE.md) | PASS | PASS | The admin page re-checks the role in `page.tsx`, in addition to the existing admin layout redirect. |
| 13 | PR size ≤ 500 lines / ≤ 10 files (CLAUDE.md) | **RISK**: the whole feature is far larger | PASS (with split) | Split into 12 dependency-ordered PRs (below). Each fits the limit. |
| 14 | "Ask first": schema, new deps, multi-package changes (CLAUDE.md Boundaries) | **RISK** | PASS (justified) | Nobody was available, so each is decided and flagged **[ASK-FIRST, decided]** in research.md and in Complexity Tracking. Each lands in its own small PR for review. |
| 15 | Security: no secrets in logs; G4/G5 hard constraints (spec) | PASS | PASS | Redacting logger, token masking in logs, the FR-012 permission matrix, server-side visibility, notice link rules (contracts/outbound-email.md §3). |

**Result**: No unjustified violations. The three RISK items are resolved by design or justified in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-replies/
├── spec.md                # Feature spec (/speckit-specify)
├── plan.md                # This file (/speckit-plan)
├── research.md            # Phase 0: decisions R1–R23
├── data-model.md          # Phase 1: schema, enums, state machines, DTOs
├── quickstart.md          # Phase 1: validation guide
├── contracts/
│   ├── inbound-webhooks.md     # POST /api/booking-replies/inbound/{provider}, InboundEmail, task payload
│   ├── outbound-email.md       # Reply-To/subject/Message-ID decoration, relay + notice emails, limits
│   ├── trpc-api.md             # viewer.bookingReplies, viewer.public.bookingReplies, viewer.admin.bookingReplies, settings fields
│   └── mta-delivery-script.md  # Postfix/Exim delivery script contract
├── checklists/requirements.md
└── tasks.md               # Phase 2 (/speckit-tasks; NOT created here)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + 4 models, enums, 2 columns, audit enum values
└── migrations/
    ├── <ts>_add_booking_replies/migration.sql
    └── <ts>_seed_booking_replies_feature/migration.sql

packages/lib/dto/
└── BookingReplies.types.ts                         # DTOs (data-model §8)

packages/features/booking-replies/                  # NEW vertical slice
├── lib/                                            # pure, framework-free, 100% unit-tested
│   ├── config.ts                                   # env reading (R23)
│   ├── constants.ts                                # limits, keywords, lengths
│   ├── replyToken.ts                               # generate / parse / mask tokens & addresses (R2)
│   ├── messageId.ts                                # Message-ID MAC build/verify (R9)
│   ├── extractReplyText.ts                         # quote/signature stripping, HTML→text (R7)
│   ├── parseCommand.ts                             # keywords + typo detection (R8)
│   ├── autoReply.ts                                # auto-reply/bounce detection (R17)
│   ├── permissions.ts                              # FR-012 matrix (sender kind × command)
│   ├── visibility.ts                               # recipients, labels, participant line, filters (R15)
│   └── inbound/
│       ├── types.ts                                # InboundEmail
│       ├── verifyCredential.ts                     # constant-time checks (R10)
│       ├── InboundProviderAdapterFactory.ts
│       ├── postmark.ts  mailgun.ts  sendgrid.ts  mta.ts   # adapters: authenticate + normalise
├── repositories/
│   ├── BookingReplyTokenRepository.ts
│   ├── BookingReplyMessageRepository.ts            # + deliveries
│   ├── InboundEmailLogRepository.ts
│   └── BookingRepliesBookingRepository.ts          # booking/participants/owner/secondary-email reads for this slice
├── services/
│   ├── BookingRepliesAvailabilityService.ts        # isActiveForBooking (R12)
│   ├── BookingRepliesOutboundService.ts            # getEmailDecoration (contracts/outbound-email §1)
│   ├── InboundIntakeService.ts                     # route-side: log + dedupe + enqueue (R11)
│   ├── ReplyMatcher.ts                             # FR-005 + reschedule chain (R4, R5)
│   ├── SenderClassifier.ts                         # FR-011 (R3)
│   ├── InboundReplyProcessor.ts                    # orchestration of one inbound email
│   ├── ReplyCommandService.ts                      # CANCEL/CONFIRM/DECLINE via existing services (R13, R14)
│   ├── ConversationService.ts                      # save, list (host/participant views), postHostMessage
│   ├── RelayService.ts                             # per-recipient relay, delivery records, 50/day
│   ├── NoticeService.ts                            # notice variants + link rules (D6)
│   ├── ReplyRateLimitService.ts                    # DB-backed limits (R17)
│   └── InboundEmailLogCleanupService.ts            # 30-day purge
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
├── scripts/cal-booking-replies-deliver.sh          # R21
└── __tests__/                                      # unit + integration (fixtures/ for .eml corpus)

packages/features/bookings/
├── services/BookingConfirmationService.ts          # EXTRACTED from trpc confirm.handler (R14)
└── lib/handleCancelBooking.ts                      # honour attendee `actor` for host detection (R13)

packages/features/booking-audit/
├── lib/types/actionSource.ts                       # + EMAIL_REPLY
├── lib/actions/EmailReplyCommandAuditActionService.ts
└── lib/service/{BookingAuditTaskerProducerService,BookingAuditTaskConsumer,BookingAuditActionServiceRegistry}.ts  # enforce flag (R18)

packages/features/tasker/
├── tasker.ts  tasks/index.ts                       # + bookingReplyInbound type/config
├── tasks/bookingReplyInbound.ts
└── repository.ts                                   # optional linear backoff (R11)

packages/features/flags/config.ts                   # + "booking-replies"

packages/emails/
├── templates/_base-email.ts                        # applyBookingReplies hook + header merge
├── templates/organizer-scheduled-email.ts          # override hook
├── templates/attendee-scheduled-email.ts           # override hook
├── templates/booking-reply-relay-email.ts          # NEW
├── templates/booking-reply-notice-email.ts         # NEW
├── src/templates/BookingReplyRelayEmail.tsx        # NEW
├── src/templates/BookingReplyNoticeEmail.tsx       # NEW
└── email-manager.ts                                # sendBookingReplyRelayEmail / sendBookingReplyNoticeEmail

packages/trpc/server/routers/
├── viewer/bookingReplies/{_router.ts,list.*,send.*}
├── publicViewer/bookingReplies/{list.schema.ts,list.handler.ts}   (+ _router.tsx entry)
├── viewer/admin/bookingReplies/{_router.ts,getConfig.*,listInboundLog.*,revealMtaSecret.*}
├── viewer/bookings/confirm.handler.ts             # thin wrapper over BookingConfirmationService
├── viewer/me/{updateProfile.schema.ts,get.handler.ts}
└── viewer/eventTypes/types.ts

apps/web/
├── app/api/booking-replies/inbound/[provider]/route.ts   (+ __tests__)
├── app/api/cron/booking-replies-cleanup/route.ts         (+ __tests__)
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx
├── app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx   # nav entry
├── modules/booking-replies/
│   ├── components/ConversationPanel.tsx            # shared host/participant rendering (text only)
│   ├── components/ConversationComposer.tsx         # host only
│   ├── components/ConversationDialog.tsx           # legacy list (no bookings-v3)
│   └── hooks/useConversation.ts                    # tRPC hooks
├── modules/settings/admin/booking-replies-view.tsx
├── modules/settings/my-account/general-view.tsx    # host toggle
├── modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx   # event-type toggle
├── modules/bookings/components/BookingDetailsSheet.tsx                 # "conversation" segment + #id
├── modules/bookings/store/bookingDetailsSheetStore.tsx                 # segment type
├── components/booking/BookingListItem.tsx                              # #id + Conversation action
├── modules/bookings/views/bookings-single-view.tsx                     # participant panel
├── vercel.json                                                         # cleanup cron
└── playwright/booking-replies.e2e.ts

packages/i18n/locales/en/common.json                 # booking_replies_* strings
turbo.json, .env.example                             # BOOKING_REPLIES_* vars
```

**Structure Decision**: This is the existing monorepo web-application layout. New domain logic is one vertical slice, `packages/features/booking-replies`. Integration points are small, targeted edits in `packages/emails`, `packages/features/bookings`, `packages/features/booking-audit`, `packages/features/tasker`, `packages/trpc` and `apps/web`, each owned by the slice that already holds that responsibility.

## Key Flows

**Outbound (every booking email)**:

```text
email-manager → OrganizerScheduledEmail/AttendeeScheduledEmail.sendEmail()
  → applyBookingReplies(payload)
      → BookingRepliesOutboundService.getEmailDecoration()
          → AvailabilityService.isActiveForBooking() ─ no → null (unchanged email)
          → TokenRepository.findOrCreate(booking, participant)
      → replace replyTo, append [#id], merge Message-ID header
```

**Inbound**:

```text
POST /api/booking-replies/inbound/{provider}
  → adapter.authenticate()  (401/404 on failure, log REJECTED)
  → adapter.normalise() → InboundEmail
  → InboundIntakeService: dedupe → InboundEmailLog(QUEUED) + tasker.create(bookingReplyInbound) → 200

/api/tasks/cron → bookingReplyInbound task → InboundReplyProcessor.process()
  1. autoReply? → IGNORED
  2. ReplyRateLimitService.senderAllowed? → IGNORED
  3. ReplyMatcher.match() → {booking (after reschedule chain), token?, method} | UNMATCHED → notice
  4. AvailabilityService.isActiveForBooking? no → NO_LONGER_ACCEPTS notice
  5. SenderClassifier.classify(token, from, booking) → HOST|ATTENDEE|GUEST|SEAT_ATTENDEE|OUTSIDE
  6. extractReplyText() → empty? IGNORED
  7. parseCommand() → command | typo | message
  8a. command & permissions.allows(kind, command, method) → ReplyCommandService.execute()
        (message row PENDING → BookingCancelService / BookingConfirmationService → EXECUTED|REFUSED)
        → audit EMAIL_REPLY_COMMAND; refusal → NoticeService
  8b. otherwise → ConversationService.save() → RelayService.relay() (per recipient, idempotent)
        (+ typo/refusal/fallback notice where applicable)
  9. InboundEmailLog → PROCESSED / IGNORED / FAILED
```

## PR Plan (dependency-ordered; each ≤ 500 lines / ≤ 10 code files)

| # | PR title (conventional commit) | Contents | Depends on |
|---|---|---|---|
| 1 | `refactor(bookings): extract BookingConfirmationService from confirm handler` | Move logic, keep the tRPC handler as a wrapper, tests | — |
| 2 | `feat(bookings): honour attendee actor in handleCancelBooking host detection` | `actor`-based host detection + tests | — |
| 3 | `feat(booking-replies): schema, migrations and feature flag` | Prisma models/enums/columns, 2 migrations, `AppFlags`, `useFlags` default | — |
| 4 | `feat(booking-audit): EMAIL_REPLY source and EMAIL_REPLY_COMMAND action` | Enum mirror, action service, registry, enforce flag + tests | 3 |
| 5 | `feat(booking-replies): pure reply libraries` | `lib/` (token, messageId, extractReplyText, parseCommand, autoReply, permissions, visibility) + fixture tests | 3 |
| 6 | `feat(booking-replies): repositories, DTOs and DI` | 4 repositories, DTOs, DI tokens/modules/containers | 3 |
| 7 | `feat(emails): reply addresses and booking number on booking emails` | BaseEmail hook, two overrides, OutboundService, AvailabilityService, `[#id]` in Bookings list/sheet | 5, 6 |
| 8 | `feat(booking-replies): inbound webhook route and provider adapters` | Route, 4 adapters, credential checks, IntakeService, task registration, tasker linear backoff, env vars | 5, 6 |
| 9 | `feat(booking-replies): process replies, relay and notices` | Matcher, classifier, processor, Conversation/Relay/Notice/RateLimit services, 2 email templates | 1, 2, 4, 7, 8 |
| 10 | `feat(booking-replies): commands by reply` | ReplyCommandService wiring + integration tests (SC-006 forgery matrix) | 9 |
| 11 | `feat(booking-replies): conversation panel and settings toggles` | tRPC host/public routers, ConversationPanel/Composer/Dialog, booking page panel, general/advanced toggles, i18n | 9 |
| 12 | `feat(booking-replies): admin page, delivery script and log cleanup` | Admin router + page + view + nav, MTA script, cleanup cron + vercel.json, i18n, e2e spec | 8 |

If any PR exceeds the limit during implementation, split it further along the same seams (e.g. PR 9: relay vs notices; PR 11: host vs participant UI).

## Decisions recorded during planning (no one available to ask)

- **D-P1**: The participant panel on the booking page is read-only. Participants reply by email. The spec only requires host writing in the panel (FR-023).
- **D-P2**: The booking number is `Booking.id`. A visible `#<id>` is added to the host Bookings list and details sheet, so FR-004's "number shown to hosts" holds (R9).
- **D-P3**: Booking Replies is configured through env vars. The admin page is read-only plus instructions, consistent with how self-hosted Cal.diy configures integrations (R20).
- **D-P4**: The internal DB tasker is used instead of Trigger.dev, because Trigger.dev falls back to inline execution when unconfigured (R11).
- **D-P5**: Rate limits are DB-count based, because Unkey fails open on self-hosted instances (R17).
- **D-P6**: Command audit entries bypass the organisation gate via an explicit `enforce` flag, because FR-017 is mandatory and Cal.diy bookings have no organisation (R18).
- **D-P7**: Relay "host" means the booking owner only. Team co-hosts keep today's Reply-To and get no token (R15).
- **D-P8**: Executed commands are not relayed as messages. Their standard booking emails already inform everyone, and the Conversation shows a system line ("Cancelled by reply from …"). Refused commands are relayed as messages (FR-012).

## Complexity Tracking

> Filled because several "Ask first" boundaries are crossed. Each is justified below.

| Violation / boundary | Why needed | Simpler alternative rejected because |
|---|---|---|
| Schema changes: 4 tables, 2 columns, enum values (Ask first) | Tokens (FR-002/003), messages (FR-018/037), idempotent relay (FR-027), troubleshooting log (FR-035), settings (FR-033), audit source (FR-017) | Booking/User `metadata` JSON can't enforce uniqueness (tokens, dedupe), cascade deletes or indexed rate-limit counts |
| New dependencies `postal-mime`, `html-to-text` (Ask first) | Raw MIME parsing (SendGrid raw, MTA) and safe HTML→text (FR-006) | No MIME parser exists in the repo, and hand-rolling one is a security risk. `sanitize-html`/`dompurify` are not converters and live only in `apps/web` |
| Multi-package change (emails, bookings, booking-audit, tasker, trpc, web) | The feature decorates all booking emails and reuses the cancel, confirm and audit paths (FR-001, FR-016, FR-017) | Duplicating the cancel/confirm logic is forbidden by FR-016. Decorating ~25 templates individually is a larger, riskier diff |
| Audit `enforce` flag bypassing the org gate | FR-017 requires audit entries on every instance | Removing the org gate globally would change existing audit behaviour out of scope |
| Own DB-backed rate limiting instead of `checkRateLimitAndThrowError` | FR-026 must hold on self-hosted instances | Unkey fails open without `UNKEY_ROOT_KEY` (`packages/lib/rateLimit.ts`) |
| Feature exceeds PR size limits as a whole | Scope of the spec | Split into 12 PRs (PR plan above) |
