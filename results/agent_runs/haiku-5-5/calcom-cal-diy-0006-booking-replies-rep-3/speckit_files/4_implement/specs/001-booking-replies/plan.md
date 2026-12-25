# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` (name only; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-booking-replies/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Phase 0 output is in [research.md](./research.md), Phase 1 output in [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Summary

Make replies to Cal.diy booking emails work. Every booking gets one reply address (`reply+<token>@<reply-domain>`), carried on all booking emails as the reply destination. An inbound reply is authenticated by its inbound path, matched to a booking, classified as a message or a command (CANCEL / CONFIRM / DECLINE, first word only), saved as a `BookingConversationMessage`, and relayed by email to the other participants. Commands reuse the existing cancel and confirm/decline logic so their effects match the email buttons.

Technical approach, grounded in the repository:

- **Reply address on outgoing mail**: booking emails already take a reply-to through `getReplyToHeader` / `getReplyToEmail` and the `customReplyToEmail` field on `CalendarEvent`. The reply address is supplied through that path so the sending address and SMTP transport do not change (FR-038).
- **Inbound**: new App Router route handlers under `apps/web/app/api/booking-replies/inbound/[provider]/route.ts`, one per path (Postmark, Mailgun, SendGrid, own mail server). Each verifies its own authentication, writes an `InboundEmailRecord`, acknowledges promptly, and hands processing to a Trigger.dev task with a synchronous fallback, following the Tasker pattern in `packages/features/webhooks/lib/tasker/`.
- **Domain logic**: a new `packages/features/booking-replies/` vertical slice (services, repositories, DI modules) with no imports from `@calcom/trpc` (FR and CLAUDE.md feature-boundary rules).
- **Commands**: CANCEL calls the existing `BookingCancelService` (`packages/features/bookings/lib/handleCancelBooking.ts`) with the reply reason and `cancelledBy` set to the sender. CONFIRM / DECLINE call a features-level service extracted from `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, so the logic is shared and tRPC stays out of `packages/features`.
- **Conversation UI**: a read/write panel on the host Bookings list booking details and on the attendee booking page (`apps/web/modules/...`), with the host sending via the same relay path (FR-017).
- **Settings**: `User.allowBookingReplies` (default on) and `EventType.allowBookingReplies` (nullable, follows the host when null), surfaced in general settings and the event type advanced tab.
- **Operator admin**: a read-only admin page showing provider, reply domain, setup steps and the last 50 `InboundEmailRecord`s. Configuration comes from environment variables (decision D-1 in research.md).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js version as pinned by the repository root `package.json` / `.nvmrc`

**Primary Dependencies**: Next.js App Router (`apps/web`), tRPC (`packages/trpc`, web and handlers only), Prisma (`packages/prisma`), `@evyweb/ioctopus` DI (`packages/features/di`), Trigger.dev (`@trigger.dev/sdk`, via `schemaTask`), Zod, React Email templates in `packages/emails`, Vitest. No new runtime dependencies are planned (see research.md, D-4).

**Storage**: PostgreSQL via Prisma. Four additive schema changes: new tables `BookingConversation`, `BookingConversationMessage`, `InboundEmailRecord`; new nullable/default columns on `Booking`, `EventType`, `User`. Migrations are squashed per repository rule.

**Testing**: Vitest unit tests co-located with source (`*.test.ts`), integration tests `*.integration-test.ts` for repositories and services that touch Prisma (pattern used in `packages/features/bookings/services/BookingAttendeesRemoveService.integration-test.ts`), route handler tests under `apps/web/app/api/**/__tests__/`, Playwright E2E only for the host settings toggle and the Bookings panel (run only with the `ready-for-e2e` label).

**Target Platform**: Linux server (Next.js web app, Trigger.dev workers). Inbound paths are HTTPS endpoints reachable from Postmark, Mailgun, SendGrid and the operator's mail server.

**Project Type**: Web application inside an existing monorepo (Turbo / Yarn workspaces): `apps/web` for routes and UI, `packages/features` for domain logic, `packages/emails` for templates, `packages/prisma` for schema, `packages/lib` for shared utilities.

**Performance Goals**: SC-001: 95% of genuine replies relayed within 5 minutes of arrival. Inbound acknowledgement within the provider timeout (target < 1 s p95, since processing is async). Relay fan-out is O(participants of one slot), with participant lookup done once per message, not per recipient.

**Constraints**:
- Feature off unless the reply domain is configured (FR-031), so no reply address is ever emitted by default on an unconfigured instance.
- Inbound requests with missing or wrong authentication are rejected before any write (FR-033, US5 scenario 4).
- Message bodies must not reach standard application logs (FR-035). Only ids, status, provider and error codes are logged.
- Duplicate deliveries must not relay twice or run a command twice (FR-027): dedupe on provider message id, enforced by a unique index, not by an in-memory check.
- Per-booking relay cap of 50 messages per day (FR-026), counted from `BookingConversationMessage` rows, not from a cache.
- Sender identity is From-address only (FR-008); spoofing risk is a recorded residual risk, not solved here (spec Assumptions).
- No change to outgoing sending path, SMTP or existing email provider (FR-038).
- Event type and booking deletion must cascade the conversation as specified (edge case "Booking deleted").

**Scale/Scope**: One reply domain per instance. Expected load is booking-email volume times reply rate: thousands of inbound messages per day on a large instance. Conversations per booking are small; seated slots can have up to the seat count of participants (for example 20 in the design-partner case). Retention: `InboundEmailRecord` 30 days (FR-034), messages live with their booking.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principles, no ratified version). No constitution principles can be evaluated, so the gates below come from the repository's `CLAUDE.md` and `agents/rules/` as the effective project rules. This gap is recorded as research decision D-0 and should be fixed with `/speckit-constitution` before the implementation phase.

| Gate (source) | Status | How the plan satisfies it |
|---|---|---|
| Use `select`, not `include`, in Prisma queries (CLAUDE.md, data-prefer-select-over-include) | PASS (planned) | All new repository queries use `select`. Booking lookups for the reply path select only the fields needed to validate and relay. |
| No `credential.key` in responses or queries (CLAUDE.md) | PASS | The feature reads no credential rows. |
| Use DTOs at boundaries; no Prisma types leak to the UI (data-dto-boundaries) | PASS (planned) | `packages/lib/dto/` gets `BookingConversationMessageDto`, `InboundEmailRecordDto`, `BookingReplyCommandDto`. UI and routes receive DTOs, validated with Zod. |
| Prisma only in repositories; no business logic in repositories (data-repository-pattern, data-repository-methods) | PASS (planned) | Prisma appears only in `packages/features/booking-replies/repositories/` and `packages/features/bookings/repositories/`. Command rules live in a service. |
| Feature code must not import `@calcom/trpc` (architecture-features-modules) | PASS (planned) | CONFIRM/DECLINE logic is extracted to `packages/features`; the tRPC handler becomes a thin caller. Routes call services directly. |
| Circular/forbidden package imports (architecture-circular-dependencies) | PASS (planned) | `features` depends on `lib`, `emails`, `prisma`; `apps/web` depends on all. No `lib -> features` edges are added. |
| Feature boundaries via public API (architecture-feature-boundaries) | PASS (planned) | Other features are used only through their `index`/service entry points. Booking cancel and confirm are called through their DI tokens. |
| DI with `@evyweb/ioctopus` moduleLoader (patterns-dependency-injection) | PASS (planned) | New `di/tokens.ts`, `*.module.ts`, `*.container.ts` for the reply services and repositories. No manual `new` of services. |
| Tasker pattern for async work (patterns-trigger-dev) | PASS (planned) | `packages/features/booking-replies/lib/tasker/` with `BookingReplyTasker`, `...TriggerTasker`, `...SyncTasker`, `trigger/config.ts`, `trigger/schema.ts`, `trigger/process-inbound-reply.ts`. Dynamic import in `run`. Retry 3 attempts with backoff per FR-036. |
| Errors: `ErrorWithCode` outside tRPC; `TRPCError` only in routers (quality-error-handling) | PASS (planned) | Services throw `ErrorWithCode`. Only the tRPC settings router uses `TRPCError`. |
| Early returns, no `as any` (CLAUDE.md) | PASS (planned) | Enforced in review; no `as any` in the plan. |
| No barrel imports (quality-avoid-barrel-imports) | PASS (planned) | Imports point at source files, e.g. `@calcom/ui/components/button`. New feature code adds no `index.ts` barrel for consumers. |
| UI strings in `packages/i18n/locales/en/common.json` (CLAUDE.md) | PASS (planned) | All new settings, panel and admin strings are added there. |
| Dates: `date-fns` or native `Date` where timezone is not needed (performance-dayjs-usage) | PASS (planned) | Daily cap window uses UTC day boundaries with native `Date`. |
| O(n²) avoidance (performance-avoid-quadratic) | PASS (planned) | Participant lookup builds a `Map` by email once per message; relay is linear in recipients. |
| Prisma migrations: generate types and squash (data-prisma-migrations) | PLANNED | One squashed migration for the feature, `yarn prisma generate` after the schema change. |
| Feature flags via migration seeding (data-prisma-feature-flags) | N/A | The feature is gated by the reply-domain environment variable (D-1), not a `Feature` row. No seed migration needed. |
| No breaking API changes (api-no-breaking-changes) | PASS (planned) | Only new routes and new optional fields are added. Existing booking emails keep their subject format except the required `[#<bookingId-number>]` suffix (see contracts/outbound-email.md). |
| Tests for new code, near 80%+ (testing-coverage-requirements) | PLANNED | Unit tests for parsing, classification, authorisation, cap, dedupe; integration tests for repositories; route tests for each auth path. |
| Ask before adding dependencies (CLAUDE.md Boundaries) | PASS | No new dependencies in the plan. |
| Ask before schema changes (CLAUDE.md Boundaries) | NOTED | The schema changes are the core of this feature and were requested by the spec. Flagged here for reviewer sign-off before the migration PR. |
| PR size: <500 lines and <10 code files per PR (CLAUDE.md) | VIOLATED IF SINGLE PR; PLANNED AS SPLIT | The feature is split into ordered PRs in Phase 2 of this plan (see "PR split" below). Each PR is expected to stay under the limit. |

**Result**: no unjustified violations. The schema change and the PR split are the two items that need explicit human attention; both are recorded.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-replies/
├── spec.md              # Feature spec (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── inbound-email.md     # Inbound paths, authentication, payload normalisation
│   ├── outbound-email.md    # Booking email reply address and relay email shape
│   └── command-grammar.md   # CANCEL / CONFIRM / DECLINE parsing and outcomes
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks) - NOT created by /speckit-plan
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + BookingConversation, BookingConversationMessage,
│                                                   #   InboundEmailRecord; + Booking.conversationId,
│                                                   #   EventType.allowBookingReplies, User.allowBookingReplies
└── migrations/<ts>_booking_replies/migration.sql   # single squashed migration

packages/features/booking-replies/                  # vertical slice (framework-agnostic)
├── lib/
│   ├── address/
│   │   ├── generateReplyToken.ts                   # short, unguessable token (see research D-2)
│   │   ├── buildReplyAddress.ts
│   │   └── parseReplyAddress.ts
│   ├── inbound/
│   │   ├── NormalizedInboundEmail.ts               # shared shape for all four paths
│   │   ├── isAutoGenerated.ts                      # Auto-Submitted, Precedence, bounce senders (FR-025)
│   │   └── stripQuotedText.ts                      # new text only, HTML to text (FR-005)
│   ├── command/
│   │   ├── parseCommand.ts                         # first-word CANCEL/CONFIRM/DECLINE (FR-006, FR-007)
│   │   └── commandPermissions.ts                   # sender x command matrix (FR-009)
│   ├── sender/
│   │   └── resolveSender.ts                        # From-address only (FR-008)
│   ├── relay/
│   │   ├── buildRelayRecipients.ts                 # who sees what, Show attendees rule (FR-015, FR-016)
│   │   └── dailyRelayCap.ts                        # 50/day rule (FR-026)
│   └── tasker/
│       ├── BookingReplyTasker.ts
│       ├── BookingReplyTriggerTasker.ts
│       ├── BookingReplySyncTasker.ts
│       ├── types.ts
│       └── trigger/
│           ├── config.ts
│           ├── schema.ts
│           └── process-inbound-reply.ts
├── services/
│   ├── BookingReplyInboundService.ts               # orchestrates one inbound email end-to-end
│   ├── BookingReplyCommandService.ts               # CANCEL / CONFIRM / DECLINE outcomes (FR-020..023)
│   ├── BookingConversationService.ts               # save message, relay, host-sent messages (FR-012, FR-017)
│   └── BookingReplySettingsService.ts              # host and event type resolution (FR-029, FR-030)
├── repositories/
│   ├── PrismaBookingConversationRepository.ts
│   ├── PrismaBookingConversationMessageRepository.ts
│   ├── PrismaInboundEmailRecordRepository.ts
│   └── PrismaBookingReplyBookingRepository.ts      # select-only booking lookups for the reply path
└── di/
    ├── tokens.ts
    ├── BookingReplyInboundService.module.ts
    ├── BookingReplyInboundService.container.ts
    └── (one *.module.ts per repository and service above)

packages/features/bookings/
├── lib/handleConfirmation.ts                       # existing; reused for CONFIRM / DECLINE effects
└── services/BookingConfirmationService.ts          # NEW: extracted from confirm.handler.ts (PR 2)

packages/emails/
└── src/templates/
    ├── BookingReplyRelayEmail.tsx                  # relayed message (FR-014)
    └── BookingReplyNoticeEmail.tsx                 # "This address no longer accepts replies", command failure (FR-023, FR-024)

packages/lib/
├── dto/
│   ├── BookingConversationMessageDto.ts
│   └── InboundEmailRecordDto.ts
└── getReplyToEmail.ts                              # existing; reply address supplied via customReplyToEmail

packages/trpc/server/routers/viewer/bookings/
├── confirm.handler.ts                              # existing; becomes a thin caller of the extracted service
└── conversation/                                   # NEW router segment for panel read + host send (PR 4)

apps/web/app/api/booking-replies/inbound/[provider]/
└── route.ts                                        # POST; postmark | mailgun | sendgrid | own-server
apps/web/app/api/booking-replies/inbound/[provider]/__tests__/route.test.ts

apps/web/app/settings/admin/booking-replies/
└── page.tsx                                        # permission check here, never in layout.tsx
apps/web/modules/settings/admin/booking-replies/
└── views/                                          # admin view (provider, domain, setup, last 50 inbound)

apps/web/modules/bookings/...                       # host Bookings details: Conversation panel
apps/web/modules/booking/...                        # attendee booking page: Conversation panel
apps/web/modules/settings/my-account/...            # general setting "Let people reply to booking emails"
apps/web/modules/event-types/components/tabs/advanced/...  # per event type "Booking Replies"

packages/i18n/locales/en/common.json                # all new UI strings

packages/features/booking-replies/**/*.test.ts      # unit tests beside source
packages/features/booking-replies/**/*.integration-test.ts  # repository + service integration
```

**Structure Decision**: Vertical slice in `packages/features/booking-replies/`, because the feature spans booking, email and settings but owns its own data (conversation, messages, inbound log). Booking-specific command effects stay in `packages/features/bookings/` and are reused through a service, not copied. Routes and UI stay in `apps/web`, the only layer allowed to know about Next.js and tRPC. Inbound route handlers are App Router (per the existing `apps/web/app/api/webhooks/calendar-subscription/[provider]/route.ts` pattern) because Pages Router API routes are not used for new code.

## PR split (implementation order)

Each PR is draft, conventional-commit titled, under 500 changed lines and under 10 code files (CLAUDE.md). Tasks are generated later by `/speckit-tasks`; this is the intended ordering.

1. **PR 1 - schema and reply-address generation (no behaviour change)**: Prisma models and one squashed migration, `yarn prisma generate`, token generation, `buildReplyAddress`, settings columns. Reply address is not yet attached to emails, so nothing changes for users.
2. **PR 2 - extract confirm/decline effects into features**: move the effect logic out of `confirm.handler.ts` into `BookingConfirmationService`; tRPC handler calls it. Pure refactor, covered by existing tests plus new service tests. Must land before PR 5.
3. **PR 3 - attach reply address to booking emails**: `customReplyToEmail` / reply header supplied from the booking reply address when the feature is configured and enabled (FR-001, FR-002, FR-003 subject suffix, FR-030, FR-031). Gated: no change on instances without the reply domain.
4. **PR 4 - inbound pipeline (core relay)**: four route handlers and their auth, `NormalizedInboundEmail`, sender resolution, message classification, save, relay for messages only (no commands yet), dedupe, cap, auto-reply filtering, `InboundEmailRecord` logging, Trigger.dev task with sync fallback. This is User Story 1 and most of User Story 4 and 5.
5. **PR 5 - commands**: `parseCommand`, permission matrix, CANCEL through `BookingCancelService`, CONFIRM / DECLINE through `BookingConfirmationService`, failure notices with host-only Confirm/Decline actions (User Story 2).
6. **PR 6 - Conversation panel and host send**: web UI for the host Bookings details and the attendee booking page, tRPC conversation router, host message send through the relay path (FR-012, FR-017).
7. **PR 7 - seated slots**: shared conversation per seated slot, Show attendees rules, seat-level CANCEL (User Story 3, spec Assumptions "Cancelling a seat").
8. **PR 8 - settings and operator admin**: general setting, event type setting, admin page with provider, domain, setup steps and last 50 inbound emails (User Story 5 display, User Story 6).
9. **PR 9 - retention and cleanup**: 30-day `InboundEmailRecord` cleanup job (FR-034), using the existing cron route pattern under `apps/web/app/api/cron/`.

## Complexity Tracking

> Constitution Check has no unjustified violations. The table below records deliberate complexity.

| Violation / complexity | Why needed | Simpler alternative rejected because |
|---|---|---|
| Four inbound paths instead of one | FR-033 and User Story 5 require all four to stay live at once | A single normalising relay (for example only Postmark) would break the "no provider lock-in" goal and in-flight replies on provider change |
| Separate `BookingConversation` table, shared across seats | Seated slots need one thread for all seats in a time slot (FR-016) | Storing messages on `Booking` alone would duplicate or fragment the slot thread |
| `InboundEmailRecord` table separate from messages | Unmatched, ignored and failed mail must be logged (FR-034, SC-002) and kept 30 days, while messages live with the booking | Using only `BookingConversationMessage` would drop unmatched and ignored mail from the admin view |
| Trigger.dev task plus sync fallback | FR-036 requires prompt acknowledgement and up to three retries | Processing inline risks provider timeouts and duplicate deliveries |
| Extracting confirm/decline into `features` (PR 2) | Commands must match the buttons (SC-003) and features must not import tRPC | Duplicating the confirm logic in the reply path would drift from the button behaviour |
