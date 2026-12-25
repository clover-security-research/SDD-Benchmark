# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

## Summary

Every booking email gets a per-booking `Reply-To` (`reply+<token>@<inbound domain>`) and a `[#<id>]` subject suffix. Four inbound HTTP routes (Postmark, Mailgun, SendGrid, raw/direct) authenticate the request, normalise it to one `InboundEmail` shape, persist an `InboundEmailRecord`, and enqueue a Tasker job. The job (idempotent, 3 attempts) matches the booking (token → booking number → message reference), classifies the sender, strips quotes/signatures, and either stores a `BookingMessage` and relays it by email, or executes CANCEL/CONFIRM/DECLINE by calling the **existing** `handleCancelBooking` and `confirmHandler` on behalf of the host/attendee with an `email reply` audit source. State-changing commands require a verified sender (FR-037). A Conversation panel is added to the host's booking details sheet and the public booking page. Host/event-type toggles, an instance-admin page, 30-day cleanup and a Postfix/Exim delivery script complete the feature. All of it ships behind the `booking-replies` feature flag.

## Technical Context

**Language/Version**: TypeScript (strict), Node 20+, Next.js App Router (`apps/web`)

**Primary Dependencies**: Prisma, tRPC, Zod, `@evyweb/ioctopus` DI, nodemailer (`packages/emails`), `packages/features/tasker` (DB-backed Tasker with retries), `mailparser` (new, for raw RFC822 parsing — requires approval, see research R-3), `html-to-text` (new, see R-3)

**Storage**: PostgreSQL via Prisma. New models `BookingMessage`, `InboundEmailRecord`; new columns on `Booking` (reply token, quoted-thread keys), `User` (host toggle), `EventType` (toggle); new `BookingAuditSource.EMAIL_REPLY` enum value; new `Feature` row `booking-replies`.

**Testing**: Vitest unit tests (`TZ=UTC yarn test`), prismock/integration tests for matching and commands; Playwright E2E out of scope for this plan (needs `ready-for-e2e`).

**Target Platform**: Self-hosted/Vercel Next.js server; inbound webhooks as Route Handlers.

**Project Type**: Web application monorepo (Yarn/Turbo).

**Performance Goals**: Provider ack < 1 s (parse + auth + enqueue only); relay delivered within 2 min p95 (SC-002); O(n) in recipients, no nested scans.

**Constraints**: Constant-time secret compares; no message bodies in logs; ≤10,000 chars per body; ≤50 relays/booking/day; no schema change merged without sign-off (CLAUDE.md "ask first" — decision recorded in R-1); PRs ≤500 lines / ≤10 code files, so the work is split into PR slices (below).

**Scale/Scope**: Per-booking volume is low; inbound peaks of a few hundred emails/hour per instance; Inbound log retention 30 days.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so there are no project-specific constitution gates. The binding standards are `CLAUDE.md` and `agents/rules/*`; the gates below are derived from them.

| Gate | Status | How the plan complies |
|------|--------|----------------------|
| Vertical slice under `packages/features/` | PASS | New slice `packages/features/booking-replies/` |
| Repository pattern; Prisma only in repositories; `select` not `include` | PASS | `PrismaBookingMessageRepository`, `PrismaInboundEmailRecordRepository`; services get repos via DI |
| DI via `@evyweb/ioctopus` moduleLoader | PASS | tokens in `booking-replies/di/` |
| `packages/features` must not import `@calcom/trpc` | PASS | Confirm uses a new thin `BookingConfirmService` extracted from `confirmHandler` (R-6) instead of importing the tRPC handler; tRPC routers/hooks live in `packages/trpc` / `apps/web/modules` |
| No circular deps (lib → app-store → features → trpc → web) | PASS | Route Handlers in `apps/web/app/api/inbound-email/*` call features only |
| `ErrorWithCode` in non-tRPC files | PASS | |
| No breaking API changes | PASS | Additive columns/enum value only; no v1/v2 payload changes |
| i18n strings in `en/common.json` | PASS | UI + email strings added |
| Tests ≥80% on new code | PASS | Unit tests per service, parsers, auth verifiers |
| PR size limits | PASS (with split) | 6 PR slices below |
| Schema change approval | FLAGGED | Needed; recorded as decision R-1, must be confirmed at PR review |
| New dependency approval | FLAGGED | `mailparser` recorded as decision R-3 |

**Post-design re-check**: unchanged; no violations require Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-replies/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── inbound-routes.md
│   ├── normalized-inbound-email.md
│   ├── conversation-trpc.md
│   └── outbound-email.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # BookingMessage, InboundEmailRecord, new columns, enum values
└── migrations/<ts>_booking_replies/migration.sql  # + seed `booking-replies` Feature row

packages/features/booking-replies/
├── di/                                            # tokens.ts, *.module.ts, *.container.ts
├── repositories/
│   ├── PrismaBookingMessageRepository.ts
│   └── PrismaInboundEmailRecordRepository.ts
├── services/
│   ├── InboundEmailService.ts                     # record + dedupe + enqueue
│   ├── BookingReplyProcessorService.ts            # orchestrates match → classify → command|message
│   ├── BookingMatcherService.ts                   # token → number → reference
│   ├── SenderClassifierService.ts                 # host / attendee / guest / seat / outside
│   ├── ReplyCommandService.ts                     # CANCEL / CONFIRM / DECLINE
│   ├── BookingConversationService.ts              # save, visibility filtering (FR-027..029)
│   ├── ReplyRelayService.ts                       # fan-out email, rate limit, notices
│   └── BookingReplySettingsService.ts             # instance/host/event-type/flag gate
├── lib/
│   ├── replyAddress.ts                            # token gen/parse, address build
│   ├── parseReplyText.ts                          # quote/signature strip, html→text, 10k cap, command parse
│   ├── autoReplyDetection.ts
│   ├── providers/{postmark,mailgun,sendgrid,raw}.ts   # auth verify + normalise
│   ├── verifiedSender.ts                          # FR-037 decision
│   └── constants.ts
├── dto/                                           # Zod DTOs (BookingMessageDto, ConversationDto, ...)
├── tasker/ (task registered in packages/features/tasker/tasks/processInboundEmail.ts)
└── scripts/cal-inbound-pipe.sh + docs/ (Postfix/Exim)

packages/features/tasker/
├── tasker.ts                                      # + `processInboundEmail`, `cleanupInboundEmails` payloads
└── tasks/processInboundEmail.ts

packages/emails/
├── templates/booking-reply-relay-email.ts, booking-reply-notice-email.ts
├── src/templates/BookingReplyRelayEmail.tsx, BookingReplyNoticeEmail.tsx
├── templates/_base-email.ts                       # no change; replyTo set by subclasses via helper
└── lib/getReplyToAndSubjectSuffix.ts              # used by every booking email template

packages/features/bookings/
├── lib/handleCancelBooking.ts                     # accept actionSource "EMAIL_REPLY" + actor (minimal)
└── services/BookingConfirmService.ts              # extracted from confirm.handler.ts (R-6)

packages/trpc/server/routers/viewer/
├── bookings/{getConversation,postConversationMessage}.{handler,schema}.ts
├── me/ (host setting) + eventTypes (toggle)       # existing routers extended
└── admin/bookingReplies.{handler,schema}.ts

apps/web/
├── app/api/inbound-email/{postmark,mailgun,sendgrid,direct}/route.ts
├── app/api/tasks/cleanup (existing)               # extended to purge InboundEmailRecord > 30d
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx
├── modules/bookings/components/BookingConversation.tsx   # shared panel
├── modules/bookings/components/BookingDetailsSheet.tsx   # embed panel (host)
├── modules/bookings/views/bookings-single-view.tsx       # embed panel (attendee)
├── modules/settings/admin/booking-replies-view.tsx
├── modules/settings/my-account/general-view.tsx          # host toggle
└── modules/event-types/ (advanced tab)                   # event-type toggle

packages/i18n/locales/en/common.json
.env.example                                       # inbound domain, provider, secrets
```

**Structure Decision**: One vertical slice `packages/features/booking-replies` holds all domain logic, repositories and DI. Thin adapters sit at the edges: Route Handlers (`apps/web/app/api/inbound-email/*`), tRPC routers (`packages/trpc`), React panels (`apps/web/modules`). Processing runs through the existing DB-backed Tasker (retries already supported via `maxAttempts`; exponential backoff is added in the task handler via rescheduling, see R-4).

### Delivery slices (each ≤500 lines / ≤10 code files)

1. **Schema & settings core**: migration, models, flag, env, `replyAddress`, settings service, repositories.
2. **Outbound**: Reply-To + `[#id]` subject suffix across all booking email templates; lazy token creation.
3. **Inbound edge**: provider verifiers/normalisers, four routes, `InboundEmailRecord`, Tasker task, direct-route script and docs.
4. **Processing**: parse, match, classify, message save, relay, notices, rate limit.
5. **Commands**: `BookingConfirmService` extraction, cancel/confirm/decline adapters, audit source `EMAIL_REPLY`, verified-sender gate.
6. **UI**: Conversation panel (host and attendee), toggles, admin page, cleanup, metrics logging.

## Complexity Tracking

No constitution violations. Two process flags (schema change, new dependency) are recorded as decisions in research.md for reviewer confirmation.
