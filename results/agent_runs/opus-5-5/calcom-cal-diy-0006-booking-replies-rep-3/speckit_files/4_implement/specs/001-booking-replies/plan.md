# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Every booking email gets a per-booking reply address, `reply+<token>@<inbound domain>`, and a `[#<booking id>]` subject suffix. Inbound replies arrive through one of four authenticated endpoints: Postmark, Mailgun, SendGrid, or the operator's own mail server through a shipped pipe script. Each endpoint normalises the email to a single DTO, logs it without the body, and queues it on the existing DB tasker. A background processor then does the following:

- matches the email to a booking: token first; subject number and In-Reply-To are host-only;
- classifies the sender, using provider-reported DMARC/aligned SPF/DKIM as the authentication signal;
- either saves and relays the message to the participants allowed to see it (one email each, with the recipient's own links, and hidden-attendee rules on seated sessions);
- or runs CANCEL / CONFIRM / DECLINE through the **existing** cancel service and a newly extracted confirmation service, with the sender's own rights. Unauthenticated commands fall back to the one-click link, sent to the address on file.

Hosts read and write the Conversation in the booking details sheet. Attendees read it on their booking page. Settings are a user toggle and an event-type toggle (both default on), an operational flag `booking-replies`, and env-based instance config. Instance admins get a troubleshooting page. Technical decisions are in [research.md](./research.md) (R1–R18).

## Technical Context

**Language/Version**: TypeScript 5.9 (strict) on Node.js 22 (repo runtime v22.20)

**Primary Dependencies**: Next.js 16 App Router (route handlers, pages), tRPC (viewer routers), Prisma 6.16 / PostgreSQL, nodemailer 7 via `packages/emails` `BaseEmail`, zod 3.25, `@evyweb/ioctopus` DI (`packages/features/di`), legacy DB tasker (`packages/features/tasker`), `sanitize-html` (already in monorepo), **new: `postal-mime`** for MIME parsing (R3, needs sign-off)

**Storage**: PostgreSQL via Prisma. Six new tables (`BookingReplyThread`, `BookingReplyMessage`, `BookingReplyDelivery`, `BookingReplyInboundEmail`, `BookingReplyPendingPayload`, `BookingReplySenderNotice`), two boolean columns (`User`, `EventType`), one enum value (`BookingAuditSource.EMAIL_REPLY`), and one `Feature` seed row. See [data-model.md](./data-model.md)

**Testing**: Vitest unit tests (`TZ=UTC yarn vitest run …`), Vitest integration tests (`*.integration-test.ts`, `VITEST_MODE=integration`) against Postgres, Playwright E2E (`apps/web/playwright/booking-replies.e2e.ts`) using signed `mta` fixtures. The target is ≥ 80% coverage of new code (agents/rules/testing-coverage-requirements.md)

**Target Platform**: Linux server: Vercel-style deployments and self-hosted Docker. Mail through hosted inbound providers or Postfix/Exim

**Project Type**: Web application in a Yarn/Turbo monorepo (`apps/web` + `packages/*`)

**Performance Goals**: The inbound endpoint answers at p95 < 2 s (hard < 10 s, FR-040). 95% of relays reach the mailbox within 2 min of arrival (SC-002): tasker cron every 1 min plus an optional inline processing switch. Lazy reply-token resolution costs ≤ 1 extra query per booking-email batch

**Constraints**:
- no message bodies in logs or the inbound log (FR-035, FR-044);
- secrets compared in constant time, and empty secret ⇒ reject (FR-038);
- 25 MB request cap;
- ≤ 50 relayed messages per booking per UTC day;
- 3 retries with growing delays (1/5/25 min);
- emails stay byte-identical when the feature is inactive;
- `packages/features` must not import tRPC;
- Prisma only in repositories;
- `select` over `include`.

**Scale/Scope**: All booking emails of an instance, including large orgs and 20+ seat sessions. Relay fan-out is O(recipients) per message, recipient resolution is O(attendees) with hash-set lookups, and the admin log list is bounded to 50 rows (indexed `receivedAt`). About 10 user-facing surfaces (2 panels, 2 toggles, 1 admin page, 4 new email templates) and about 60 new i18n keys

No NEEDS CLARIFICATION items remain. All were resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, with no ratified principles. The gates below are therefore taken from the repository's binding engineering rules (`CLAUDE.md`, `agents/rules/*`), which serve as this project's de-facto constitution.

| # | Gate (source) | Pre-design | Post-design | How the design satisfies it |
|---|---|---|---|---|
| G-1 | Vertical slices: feature code in `packages/features/<domain>` (architecture-vertical-slices) | ✅ | ✅ | New slice `packages/features/booking-replies/` (inbound, lib, repositories, services, di, mta) |
| G-2 | No circular deps; `features` ↛ `trpc`; `lib` ↛ `features` (architecture-circular-dependencies, -features-modules) | ✅ | ✅ | tRPC handlers stay in `packages/trpc`. The confirm logic is *moved down* into `packages/features` (R12). `packages/emails` → `features` uses a dynamic import, following the existing `flags` precedent (R1) |
| G-3 | Prisma only in repositories; DI containers; no static repo methods (data-repository-pattern, patterns-dependency-injection) | ✅ | ✅ | `BookingReplyThreadRepository`, `BookingReplyMessageRepository`, `BookingReplyInboundEmailRepository` (instance methods, `prismaClient` injected). Services are wired through `di/*.module.ts` + `*.container.ts` |
| G-4 | DTOs at boundaries; string-literal unions (data-dto-boundaries) | ✅ | ✅ | `packages/lib/dto/bookingReplies/*` (R15, data-model §DTOs). No Prisma types in UI |
| G-5 | `select` not `include`; never expose `credential.key` (CLAUDE.md) | ✅ | ✅ | All new queries use explicit `select`. No credential access |
| G-6 | Factory pattern at entry points (patterns-factory-pattern) | ✅ | ✅ | `InboundProviderAdapterFactory` picks the adapter by route segment. Services have no provider conditionals |
| G-7 | Errors: `ErrorWithCode` outside tRPC (quality-error-handling) | ✅ | ✅ | Services throw `ErrorWithCode`. Route handlers map to HTTP codes per [contracts/inbound-endpoints.md](./contracts/inbound-endpoints.md) |
| G-8 | No O(n²) (performance-avoid-quadratic) | ✅ | ✅ | Recipient and sender resolution use `Map`/`Set` keyed by normalised email |
| G-9 | i18n for all UI strings (CLAUDE.md, FR-036) | ✅ | ✅ | `booking_replies_*` keys in `packages/i18n/locales/en/common.json` |
| G-10 | Permission checks in `page.tsx`, not `layout.tsx` | ✅ | ✅ | Admin page checks `UserPermissionRole.ADMIN` in `page.tsx` (R18) |
| G-11 | Feature flags via migration seed (data-prisma-feature-flags) | ✅ | ✅ | `…_seed_booking_replies_feature` (`OPERATIONAL`, disabled) |
| G-12 | Tests ≥ 80% new code; `TZ=UTC` (testing-*) | ✅ | ✅ | Pure modules (parse, auth, match, classify, recipients, sanitise) are unit-tested. Endpoint→processor is integration-tested. E2E covers the P1 stories |
| G-13 | No API breaking changes (api-no-breaking-changes) | ✅ | ✅ | Only additive tRPC fields/procedures. No API v1/v2 change. `confirm.handler` keeps its signature |
| G-14 | No `as any`; type imports; no barrel imports | ✅ | ✅ | Enforced in review and by Biome/type-check |
| G-15 | PR ≤ 500 lines / ≤ 10 files (CLAUDE.md) | ⚠ | ⚠ justified | The feature as a whole exceeds this. It is delivered as the ordered PR sequence below. See Complexity Tracking |
| G-16 | "Ask first": new dependency, schema change, multi-package change (CLAUDE.md) | ⚠ | ⚠ recorded | Nobody was available. The decisions are recorded in research R3 (`postal-mime`), R12/R14 (schema), R1/R12 (multi-package) and flagged "⚠ Needs sign-off" for PR review |
| G-17 | Security: no new visibility, no forged actions (spec G4/G5, D1–D10) | ✅ | ✅ | R4 (endpoint auth), R5 (trusted auth results only), R6 (no-token = host-only), R12 (own rights), R15/R16 (audience), R17 (notice targeting) |

**Result**: PASS. The two ⚠ gates are process constraints, not design violations, and are justified below. There are no unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-replies/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── inbound-endpoints.md
│   ├── inbound-email.md
│   ├── outbound-emails.md
│   ├── notices.md
│   └── trpc-and-ui.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + 6 models, 10 enums, 2 columns, BookingAuditSource.EMAIL_REPLY
└── migrations/<ts>_add_booking_replies_tables/ … _add_booking_replies_settings/ … _add_email_reply_booking_audit_source/ … _seed_booking_replies_feature/

packages/lib/dto/bookingReplies/                    # BookingReplyMessageDto, BookingReplyInboundEmailLogDto, BookingReplyStatusDto

packages/types/Calendar.d.ts                        # CalendarEvent.bookingReply?

packages/features/booking-replies/                  # NEW vertical slice
├── lib/
│   ├── config.ts                                   # env → instance config (R14)
│   ├── token.ts                                    # 80-bit base32 token (R2)
│   ├── text/{extractReply,htmlToText,linkify}.ts   # R8
│   ├── automaticMail.ts                            # R9
│   ├── senderAuth.ts                               # alignment + verdict (R5)
│   ├── parseCommand.ts                             # keywords, reason, near-miss (FR-010, R17)
│   ├── cleanReplySenderName.ts                     # R16
│   ├── resolveRecipients.ts + conversationLine.ts  # R16, pure
│   └── *.test.ts
├── inbound/
│   ├── types.ts                                    # ZInboundEmail (contracts/inbound-email.md)
│   ├── parseMime.ts                                # postal-mime wrapper
│   ├── adapters/{Postmark,Mailgun,SendGrid,Mta}InboundAdapter.ts
│   ├── InboundProviderAdapterFactory.ts
│   └── InboundEndpointService.ts                   # gate → cap → verify → normalise → log → enqueue
├── repositories/
│   ├── BookingReplyThreadRepository.ts
│   ├── BookingReplyMessageRepository.ts            # + deliveries
│   ├── BookingReplyInboundEmailRepository.ts       # + pending payloads, sender notices
│   └── BookingReplyBookingRepository.ts            # booking/attendee/seat/secondary-email projection used for matching
├── services/
│   ├── BookingReplyAddressService.ts               # active? + lazy token (used by email-manager)
│   ├── BookingReplyInboundProcessor.ts             # pipeline (contracts/inbound-email.md)
│   ├── BookingReplyCommandService.ts               # CANCEL/CONFIRM/DECLINE + link fallback (R12)
│   ├── BookingReplyRelayService.ts                 # cap, deliveries, per-recipient sends (R10, R16)
│   ├── BookingReplyNoticeService.ts                # FR-030/033 (R17)
│   ├── BookingReplyConversationService.ts          # listForViewer / postFromWebApp (R15)
│   └── BookingReplyAdminService.ts                 # status + last 50
├── di/{tokens.ts, *.module.ts, *.container.ts}
└── mta/calcom-booking-replies-pipe.sh              # FR-041

packages/features/bookings/services/BookingConfirmationService.ts   # extracted from trpc confirm.handler (prereq, R12)
packages/features/bookings/di/BookingConfirmationService.{module,container}.ts
packages/features/booking-audit/lib/types/actionSource.ts           # + EMAIL_REPLY
packages/features/flags/config.ts                                   # + "booking-replies"
packages/features/tasker/{tasker.ts,tasks/index.ts,task-processor.ts,repository.ts,tasks/bookingReplyInbound.ts,tasks/bookingReplyRelay.ts}  # new task types + backoff factor

packages/emails/
├── templates/_base-email.ts                        # getBookingReplyContext hook, Reply-To/subject/Message-ID, header merge (R1)
├── templates/{organizer,attendee}-scheduled-email.ts  # implement hook
├── templates/booking-reply-{relay,action-link,notice,no-longer-accepts}-email.ts
├── src/templates/BookingReply{Relay,ActionLink,Notice,NoLongerAccepts}Email.tsx
├── lib/getBookingRequestActionLinks.ts             # shared Confirm/Decline link builder (R12)
└── email-manager.ts                                # withBookingReplyContext + new send functions

packages/trpc/server/routers/viewer/
├── bookings/{_router.tsx, getConversation.{schema,handler}.ts, sendConversationMessage.{schema,handler}.ts, confirm.handler.ts (thin wrapper)}
├── admin/{_router.ts, bookingReplies/getStatus.handler.ts}
├── me/{updateProfile.schema.ts, get.handler.ts}
└── eventTypes/types.ts

apps/web/
├── app/api/booking-replies/inbound/[provider]/[[...format]]/route.ts
├── app/api/cron/booking-replies-cleanup/route.ts   (+ vercel.json crons)
├── app/api/link/route.ts                           # use BookingConfirmationService
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx
├── app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx
├── modules/settings/admin/booking-replies-view.tsx
├── modules/settings/my-account/general-view.tsx
├── modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx
├── modules/bookings/components/{BookingConversation,BookingConversationReadOnly}.tsx
├── modules/bookings/components/BookingDetailsSheet.tsx
├── modules/bookings/views/{bookings-single-view.tsx, bookings-single-view.getServerSideProps.tsx}
└── playwright/booking-replies.e2e.ts

packages/platform/atoms/event-types/hooks/useEventTypeForm.ts      # form default
packages/prisma/zod-utils.ts                                       # allManagedEventTypeProps
packages/i18n/locales/en/common.json                               # booking_replies_* keys
.env.example, turbo.json                                           # BOOKING_REPLIES_* env
```

**Structure Decision**: This is the existing monorepo web-application layout. Domain logic lives in a new vertical slice, `packages/features/booking-replies`. HTTP entry points (inbound routes, cron) and UI live in `apps/web`. Typed RPC lives in `packages/trpc`. Email rendering lives in `packages/emails`. Schema lives in `packages/prisma`. Two existing slices are touched deliberately: `bookings`, where the confirmation service is extracted, and `tasker`, which gets new task types and the backoff factor.

### Processing flow (overview)

```text
Provider/MTA ──POST──► /api/booking-replies/inbound/{provider}
                         gate → size cap → verify → normalise (postal-mime, extract text, auth verdict, automatic?)
                         → BookingReplyInboundEmail (no body) + PendingPayload + Task("bookingReplyInbound")
                         → 200
Tasker cron (1 min) ──► BookingReplyInboundProcessor
                         match → active? → classify → parse command
                         ├─ CommandService ─► BookingCancelService / BookingConfirmationService | link email | notice
                         └─ RelayService   ─► reserve cap slot → BookingReplyDelivery[] → BookingReplyRelayEmail ×N
Host web panel ──tRPC──► ConversationService.postFromWebApp → Task("bookingReplyRelay") → RelayService
email-manager ─────────► BookingReplyAddressService.resolveForBooking → CalendarEvent.bookingReply → BaseEmail headers
```

### Delivery sequence (each step is one draft PR of ≤ 500 lines / ≤ 10 code files, merged in order)

1. **Schema**: booking-replies tables, enums and settings columns. Migrations, plus the flag seed and `AppFlags`.
2. **Refactor (no behaviour change)**: extract `BookingConfirmationService` from `confirm.handler.ts` and update `/api/link` and `/api/verify-booking-token`. Extract `getBookingRequestActionLinks`.
3. **Outbound**: `BookingReplyThreadRepository`, `BookingReplyAddressService`, `CalendarEvent.bookingReply`, the `BaseEmail` hook (Reply-To / subject / Message-ID / header merge), `email-manager` enrichment, plus tests. This delivers US6-4 and US7-1.
4. **Inbound core libs**: config, token, MIME parsing, text extraction, HTML→text, automatic-mail detection, sender auth, command parsing, name cleaning. These are pure and come with unit tests.
5. **Inbound endpoints**: the four adapters, the factory, `InboundEndpointService`, the route, the size cap, the rate limit and the pipe script. Integration tests.
6. **Tasker**: the backoff factor plus the `bookingReplyInbound` / `bookingReplyRelay` task types, and the processor skeleton (match, classify, log transitions).
7. **Messages & relay (US1)**: recipient resolution, `RelayService`, `BookingReplyRelayEmail`, the cap and deliveries. Seated audiences (US4).
8. **Commands (US2/US3)**: `CommandService`, the `BookingReplyActionLinkEmail` fallback, audit source `EMAIL_REPLY`.
9. **Notices (US5)**: `NoticeService`, notice emails, the FR-033 throttle.
10. **Conversation UI**: tRPC `getConversation`/`sendConversationMessage`, the sheet panel, the booking-page panel and getServerSideProps visibility.
11. **Settings UI (US6)**: the user toggle and the event-type toggle (form, schema, selects, managed props).
12. **Admin & ops (US7)**: the admin tRPC + page + nav, the cleanup cron, `.env.example`/`turbo.json`, and the E2E suite.

Steps 4 and 5 can proceed in parallel with 2–3. Everything else follows the order above.

#### PR split record (implementation run)

The working tree holds all twelve steps uncommitted. Suggested draft PR titles, in merge order, with the ⚠ sign-off items each PR body must list:

1. `feat(prisma): add booking replies schema and feature flag`: ⚠ schema change
2. `refactor(bookings): extract BookingConfirmationService`: ⚠ multi-package change (features, trpc, web)
3. `feat(emails): add booking reply address, subject tag and Message-ID`: ⚠ multi-package change
4. `feat(booking-replies): add inbound parsing and text extraction libraries`: ⚠ new dependency `postal-mime`
5. `feat(booking-replies): add inbound provider endpoints and pipe script`: ⚠ Postmark authserv-id default unconfirmed
6. `feat(tasker): add retry backoff and booking reply task types`
7. `feat(booking-replies): relay messages to booking participants`
8. `feat(booking-replies): run CANCEL/CONFIRM/DECLINE commands from replies`
9. `feat(booking-replies): send sender notices`
10. `feat(bookings): show the booking conversation in the sheet and booking page`
11. `feat(settings): add booking replies user and event type toggles`
12. `feat(admin): add booking replies admin page, cleanup cron and e2e`

Steps 7–9 and 12 are close to or over the 10-code-file limit once their tests are counted. If review needs it, split their tests into a follow-up PR in the same series.

## Assumptions and design decisions beyond the spec

These were recorded because nobody was available to answer questions. Full reasoning is in research.md.

- **Reply-To override (R1)**: when the feature is active, the reply address replaces `customReplyToEmail` / the organizer / attendee Reply-To values. Replies still reach those people through the relay (G1). The email body still respects `hideOrganizerEmail`.
- **Team-member co-hosts (R7)**: they can send messages but cannot run any command, including CANCEL. This is the conservative reading of the spec's edge case.
- **Seat guests (R7)**: per-seat guests are not stored today, so the "seat's own guests" recipient group is empty. The resolver keeps the group so the rule stays correct if per-seat guests are added later.
- **Web panel never parses commands (contracts/trpc-and-ui.md)**: the panel only sends messages. Actions keep their existing buttons.
- **Audit (R12)**: `BookingReplyMessage` command fields are the guaranteed history for every booking. The existing booking-audit producer is also called with `EMAIL_REPLY`, but it is only persisted where that subsystem is active (organisation bookings with `booking-audit` on).
- **Postmark authserv-id (R5)**: its default value must be confirmed against a live Postmark account during implementation. Until then Postmark senders default to "not authenticated", which is the safe direction.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G-15: the feature exceeds 500 lines / 10 files | The spec spans schema, four inbound providers, a processing pipeline, four new emails, two UI panels, two settings toggles and an admin page | One PR would be unreviewable. Cutting scope (for example, a single provider) would break G3/FR-037. Resolved with the 12-step PR sequence above, where each step is within limits |
| G-16: new dependency `postal-mime` | Charset, encoded-word and multipart parsing of raw MIME is needed for all four providers (R3) | `mailparser` is heavier with more transitive CVE surface. Provider JSON fields alone would mean four inconsistent header models and would weaken automatic-mail and In-Reply-To detection. A hand-rolled MIME parser is error-prone |
| G-16: six new tables instead of fewer | They separate the body-free log (FR-035), the transient body (R11), per-recipient idempotency (FR-032), the per-address throttle (FR-033) and the token/counter kept off the hot `Booking` table (R2) | Putting the body in the log violates FR-035/044. Putting the token on `Booking` needs a full-table unique index build. A JSON array of deliveries loses atomic per-recipient retry safety |
| G-16: extracting `BookingConfirmationService` from tRPC | `packages/features` may not import tRPC, but CONFIRM/DECLINE must behave exactly like the button (FR-014) | Re-implementing confirmation would drift from the button's behaviour. Calling over HTTP to `/api/link` would need a forged session/token |
