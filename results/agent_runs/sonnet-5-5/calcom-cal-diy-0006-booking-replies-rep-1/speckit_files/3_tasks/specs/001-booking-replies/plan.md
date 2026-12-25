# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

## Summary

Every booking email gets `Reply-To: reply+<token>@<inbound domain>` and a subject suffix `[#<booking id>]`. Four inbound HTTP routes (Postmark, Mailgun, SendGrid, Direct/raw MIME) verify their source, normalise the mail into one `InboundMailDto`, log it, and enqueue a task. The task (3 attempts, exponential backoff) matches the booking, identifies the sender, strips quoted text, then either stores and relays a Conversation message or runs CANCEL/CONFIRM/DECLINE through the **existing** `handleCancelBooking` and `confirmHandler`/`handleConfirmation` code paths. Commands run only with token match plus corroborated email authentication. A Conversation panel is added to the host's booking details and the attendee booking page. Instance and host/event-type settings and an admin log page complete the feature.

Technical approach: new vertical slice `packages/features/booking-replies/` (services, repositories, DI, tasker, email templates), thin route handlers in `apps/web/app/api/inbound-email/*`, tRPC for host/admin UI in `packages/trpc/server/routers/viewer/bookingReplies/`, and UI in `apps/web/modules/booking-replies/`.

## Technical Context

**Language/Version**: TypeScript (strict), Node 20+, Next.js App Router, React

**Primary Dependencies**: Prisma, tRPC, `@evyweb/ioctopus` (DI), zod, nodemailer + React email templates (`packages/emails`), existing tasker (`packages/features/tasker`). New runtime deps: `mailparser` (raw MIME for Direct route and SendGrid `email` field) and `html-to-text` (HTML-only replies). Adding dependencies is an "ask first" item in `CLAUDE.md`; nobody can answer, so this is recorded as a decision (see research.md R-09) and must be called out in the PR description.

**Storage**: PostgreSQL. New tables `BookingMessage`, `InboundEmail`; new nullable unique column `Booking.replyToken`. Host and event-type switches live in existing `User.metadata` / `EventType.metadata` JSON (no extra columns). Feature flag row `booking-replies` seeded by migration.

**Testing**: Vitest (`TZ=UTC yarn test`), unit tests per service and per route (signature checks), one integration-style test per command path using the existing cancel/confirm test fixtures, Playwright E2E for the Conversation panel only if labelled `ready-for-e2e`.

**Target Platform**: Self-hosted or Vercel Next.js deployment; inbound mail via HTTPS webhook or the operator's MTA piping raw mail to the Direct route.

**Project Type**: Web application (monorepo: `apps/web`, `packages/*`).

**Performance Goals**: Webhook acknowledges in under 1 s (verify, insert log row, enqueue); relay delivered within 2 min p95 (SC-002); all matching is by indexed unique lookups (`Booking.replyToken`, `Booking.id`, `InboundEmail.messageId`).

**Constraints**: Fail closed on missing secrets; no message bodies in logs; message text ≤ 10,000 chars; ≤ 50 relays per booking per day; notices rate-limited per address; commands never reachable by booking number or reference match.

**Scale/Scope**: Per-booking Conversation, up to a few hundred seats per slot; relay fan-out is O(recipients) per message (no nested scans, recipient sets built with `Map`/`Set`).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so it imposes no gates. The binding project standards are `CLAUDE.md` and `agents/rules/*`; those are used as the gates:

| Gate (source) | Status | How the plan meets it |
|---|---|---|
| Repository pattern, no Prisma in services (`data-repository-pattern`) | Pass | `PrismaBookingMessageRepository`, `PrismaInboundEmailRepository`; booking lookups via a new `BookingRepository` method. |
| `select` not `include` | Pass | All new queries use `select`. |
| DI with moduleLoader | Pass | `di/` folder with tokens, modules, containers. |
| `packages/features` must not import `@calcom/trpc` | Pass | tRPC router only in `packages/trpc`; hooks in `apps/web/modules`. |
| Reuse cancel/confirm logic, no duplicate business rules (FR-010) | Pass | Commands call `BookingCancelService` and the confirm path; no re-implementation. |
| Errors: `ErrorWithCode` outside tRPC | Pass | |
| Trigger.dev/tasker pattern, retries | Pass with note | Uses the existing internal/redis tasker (`TaskTypes`) like `bookingAudit`; Trigger.dev variant not needed (see R-06). |
| Translations in `en/common.json` | Pass | FR-027. |
| API: no breaking changes | Pass | Additive only. Subject suffix and Reply-To change are email-content changes (R-10). |
| Schema change / new deps are "ask first" | Recorded decision | Unanswerable here; justified in research.md R-01 and R-09; flagged for reviewers. |
| PR size < 500 lines / < 10 files | **Violation, justified** | Feature spans schema, 4 routes, services, emails, UI, admin. Delivered as the ordered PR series below. |

**Post-design re-check**: unchanged; the PR split below keeps each PR to one layer.

### Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Total change far above 500 lines | One feature with schema, ingestion, domain, email and UI layers | A single PR is unreviewable; instead split by layer (PR1 schema+flag+settings, PR2 reply address+subject, PR3 ingestion routes+log, PR4 processing+relay, PR5 commands, PR6 Conversation UI, PR7 admin page+script+docs). Each is independently mergeable behind the `booking-replies` flag. |
| Four inbound routes | Required by FR-021/022 | A single route with a provider switch would violate FR-022 (all active) less clearly and mix four verification schemes. |

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-replies/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── inbound-http.md
│   ├── trpc.md
│   ├── email-format.md
│   └── configuration.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + Booking.replyToken, BookingMessage, InboundEmail, enums
└── migrations/<ts>_booking_replies/migration.sql   # tables + seed Feature 'booking-replies'

packages/features/flags/config.ts                   # + "booking-replies"

packages/features/booking-replies/
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
├── repositories/
│   ├── PrismaBookingMessageRepository.ts
│   └── PrismaInboundEmailRepository.ts
├── services/
│   ├── BookingReplyAddressService.ts               # token create/lookup, build/parse address, enabled check
│   ├── InboundEmailVerificationService.ts          # provider checks (secret, HMAC, trusted source)
│   ├── InboundEmailIngestService.ts                # normalise -> log row -> enqueue
│   ├── ReplyParserService.ts                       # strip quotes/signature, html->text, command parse
│   ├── BookingMatcherService.ts                    # token, #id, References
│   ├── SenderIdentityService.ts                    # host/attendee/guest/seat/outside, auth corroboration
│   ├── BookingReplyProcessorService.ts             # orchestration (message vs command vs notice)
│   ├── BookingReplyCommandService.ts               # CANCEL/CONFIRM/DECLINE via existing handlers
│   ├── BookingConversationService.ts               # post/list messages, visibility rules, daily cap
│   └── BookingReplyNoticeService.ts                # failure + "no longer accepts replies", rate limit
├── lib/
│   ├── providers/{postmark,mailgun,sendgrid,direct}.ts   # payload -> InboundMailDto
│   ├── parseAuthResults.ts
│   └── constants.ts
├── dto/ (types in packages/lib/dto/BookingMessageDto.ts, InboundEmailDto.ts)
└── tasker/                                         # task payload schema + handler registration

packages/features/tasker/
├── tasker.ts                                       # + "processInboundEmail", "relayBookingMessage"
└── tasks/{processInboundEmail,relayBookingMessage}.ts

packages/features/booking-audit/lib/types/actionSource.ts   # + "EMAIL_REPLY"

packages/emails/
├── templates/booking-message-email.ts, booking-reply-notice-email.ts
├── src/templates/BookingMessageEmail.tsx, BookingReplyNoticeEmail.tsx
├── email-manager.ts                                # + sendBookingMessage, sendBookingReplyNotice
└── templates/*-email.ts (booking emails)           # Reply-To + subject suffix via shared helper
packages/lib/getReplyToHeader.ts                    # extended with booking reply address

apps/web/app/api/inbound-email/{postmark,mailgun,sendgrid,direct}/route.ts
apps/web/app/api/cron/inbound-email-cleanup/route.ts    # 30-day log purge (+ .github/workflows cron)

packages/trpc/server/routers/viewer/bookingReplies/
├── _router.tsx, listMessages / postMessage / updateSettings / adminLog handlers + schemas

apps/web/modules/booking-replies/
├── components/ConversationPanel.tsx
└── hooks/useBookingConversation.ts
apps/web/app/(booking-page-wrapper)/booking/[uid]/   # render panel for attendees
apps/web/modules/bookings/views/                     # render panel in host booking details
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx
apps/web/app/(use-page-wrapper)/settings/my-account/general  # host toggle
apps/web/modules/event-types/ (Advanced tab)         # per-event-type toggle

scripts/booking-replies/cal-inbound-pipe.sh          # Postfix/Exim pipe script
packages/i18n/locales/en/common.json                 # new strings
.env.example                                         # new variables
```

**Structure Decision**: Vertical slice under `packages/features/booking-replies` (per `architecture-vertical-slices`), thin Next.js route handlers in `apps/web/app/api/inbound-email`, tRPC only in `packages/trpc`, React only in `apps/web/modules`. Dependency direction stays lib → features → trpc → web.
