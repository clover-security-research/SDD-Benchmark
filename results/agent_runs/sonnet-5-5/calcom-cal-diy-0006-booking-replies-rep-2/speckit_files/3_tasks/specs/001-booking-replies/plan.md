# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

## Summary

Every booking email gets a per-booking `Reply-To: reply+<token>@<inbound domain>` and a `[#<booking id>]` subject suffix. Four inbound routes (Postmark, Mailgun, SendGrid, raw) authenticate, normalise and durably log a reply, then a tasker task matches it to a booking, parses new text, and either stores and relays a message or runs CANCEL/CONFIRM/DECLINE through the existing booking flows. Commands run only for authenticated senders with the right role (FR-020). A single privacy function decides what each viewer sees (FR-013). Hosts see the Conversation in booking details, attendees on the booking page. Settings, an admin troubleshooting page and a pipe script complete it. See [research.md](./research.md) for decisions.

## Technical Context

**Language/Version**: TypeScript (strict), Node per repo `.nvmrc`

**Primary Dependencies**: Next.js App Router, tRPC, Prisma, Zod, nodemailer via `BaseEmail`, `@evyweb/ioctopus` DI, internal tasker. No new dependencies planned (parser uses libraries already in the repo; any addition needs approval).

**Storage**: PostgreSQL via Prisma: 5 new tables, 1 enum value, 1 feature-flag row (see [data-model.md](./data-model.md))

**Testing**: Vitest (`TZ=UTC yarn test`), existing cancel and confirm tests kept green; Playwright not required

**Target Platform**: Self-hosted Cal.diy web app (Linux server)

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: Receipt acknowledged within provider timeout (well under 10 s, target <500 ms); relay within 2 minutes for 95% (SC-003)

**Constraints**: Idempotent on duplicate delivery; 3 retries with backoff; 50 relays per booking per day; no message bodies in logs; no new visibility of attendees

**Scale/Scope**: Inbound mail volume proportional to bookings; per-email work is O(participants)

## Constitution Check

`.specify/memory/constitution.md` is an unfilled template with no ratified principles, so there are no constitution gates. The binding gates are `CLAUDE.md` and `agents/rules`:

| Gate | Status |
|---|---|
| Prisma `select`, not `include`; no business logic in repositories | Pass (planned) |
| Services via DI (`moduleLoader`), repositories own Prisma | Pass: `packages/features/booking-replies/{di,repositories,services}` |
| No `@calcom/trpc` imports in `packages/features` | Pass: confirm logic extracted to `packages/features/bookings/lib/confirmBooking.ts` (R7) |
| `ErrorWithCode` outside tRPC | Pass |
| No circular dependencies / barrel imports | Pass |
| No API breaking changes | Pass: additive only (new routes, optional fields) |
| i18n strings in `en/common.json` | Pass (planned) |
| Schema changes need approval | Flagged: decision recorded here; autonomous run proceeds, reviewers should confirm |
| PR size under 500 lines / 10 files | **Violation**, justified below |
| Tests for new code (80%+) | Planned in every slice |

**Post-design re-check**: unchanged. No new violations from Phase 1.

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
│   └── trpc-and-pages.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                         # new models, BookingAuditSource.EMAIL_REPLY
└── migrations/<ts>_booking_replies/      # tables, enum, seed booking-replies flag

packages/features/booking-replies/
├── di/                                   # tokens, *.module.ts, *.container.ts
├── repositories/                         # PrismaBookingReply*Repository.ts
├── services/
│   ├── BookingReplyAddressService.ts     # token create/lookup, enablement checks
│   ├── InboundReplyProcessor.ts          # match, role, command policy, relay
│   ├── ConversationViewService.ts        # FR-013 privacy view
│   └── ReplyNoticeService.ts             # notices + rate limit
├── lib/
│   ├── parseReplyText.ts
│   ├── senderAuth.ts                     # provider results -> authenticated?
│   ├── inboundEmail.schema.ts
│   ├── providers/{postmark,mailgun,sendgrid,raw}.ts
│   └── isAutomatedEmail.ts
└── __tests__/

packages/features/bookings/lib/confirmBooking.ts   # extracted from tRPC confirm handler
packages/features/tasker/tasks/processInboundBookingReply.ts  # + index.ts, tasker.ts
packages/features/booking-audit/lib/{types/actionSource.ts,dto}  # EMAIL_REPLY
packages/features/flags/config.ts                  # "booking-replies"

packages/emails/
├── email-manager.ts                      # attach reply address + subject suffix
├── lib/getReplyToHeader (existing)       # accept reply address
└── templates/booking-reply-relay-email.ts, booking-reply-notice-email.ts
packages/emails/src/templates/            # React email bodies

packages/trpc/server/routers/viewer/bookings/replies.{list,post}.{handler,schema}.ts
packages/trpc/server/routers/viewer/admin/bookingReplies.*.ts

apps/web/app/api/inbound-email/{postmark,mailgun,sendgrid/[secret],raw}/route.ts
apps/web/app/api/cron/booking-replies-cleanup/route.ts
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx
apps/web/modules/bookings/ (Conversation panel), settings general + event type advanced toggles
apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx   # conversation for attendees
scripts/booking-replies/pipe-to-calcom.sh
packages/i18n/locales/en/common.json, .env.example
```

**Structure Decision**: A new vertical slice `packages/features/booking-replies` (per `architecture-vertical-slices`) holds logic and data access; web-only and tRPC code stays in `apps/web` and `packages/trpc`; emails extend the existing `packages/emails` pipeline.

## Delivery Slicing

To respect the PR size rule, implement as ordered PRs: (1) schema, flag, audit source, address service; (2) outbound Reply-To and subject suffix; (3) inbound routes, auth, log, task skeleton; (4) parsing, matching, message relay, privacy view; (5) commands and notices; (6) Conversation UI and booking page; (7) settings, admin page, pipe script, cleanup.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Feature exceeds 500 lines / 10 files | The spec spans mail ingress, data, relay, commands and UI | Mitigated by the seven-PR slicing above; a single smaller PR cannot deliver a working path |
| Extracting `confirmBooking` from the tRPC handler | Commands must reuse confirm behaviour without importing tRPC into features | Calling the tRPC handler breaks the layering rule |
