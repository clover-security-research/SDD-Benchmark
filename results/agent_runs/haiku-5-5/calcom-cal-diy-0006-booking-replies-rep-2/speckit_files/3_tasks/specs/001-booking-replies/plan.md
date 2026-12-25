# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` (Spec Kit directory name; no git branch created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

**Note**: This plan was filled in by the `/speckit-plan` command. Decisions taken without a stakeholder answer are recorded in [research.md](./research.md).

## Summary

Every booking email gets a per-booking reply address (`reply+<token>@<inbound domain>`) and a `[#<booking id>]` subject suffix. Inbound mail from one of four routes (Postmark, Mailgun, SendGrid, direct raw MIME) is authenticated per provider, persisted as an inbound log record, and processed asynchronously. The processor matches the reply to a booking, strips quoted history and signatures, detects the CANCEL / CONFIRM / DECLINE keywords, and either runs the command through the existing cancel, confirm and decline services or saves the text as a Conversation message. Messages are relayed by email to the other booking participants through a retried background task. Hosts can turn replies off per host and per event type.

Technical approach (see research.md for rationale):

- The Conversation is scoped to the `Booking` row. On a seated event one `Booking` row already represents one time slot with many `BookingSeat` rows, so "one Conversation per time slot" falls out of the existing model.
- Seat-level CANCEL reuses `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`, which already cancels one seat, so FR-016 is reachable without touching the whole slot.
- All reply logic lives in a new feature slice `packages/features/booking-replies/`. Routes in `apps/web/app/api/booking-replies/` are thin: authenticate, persist, enqueue, acknowledge.
- Background work uses the existing Tasker pattern (`packages/features/tasker`, with the `ENABLE_ASYNC_TASKER` sync fallback).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js version as pinned by the monorepo

**Primary Dependencies**: Next.js App Router (`apps/web`), tRPC (`packages/trpc`, admin procedures only), Prisma (`packages/prisma`), `@evyweb/ioctopus` DI (`packages/features/di`), nodemailer via `packages/emails` (`BaseEmail`), the internal Tasker (`packages/features/tasker`) and Trigger.dev where `ENABLE_ASYNC_TASKER` is on. **New, needs approval before install**: a MIME parser for the direct route and HTML-to-text conversion (see research.md R-4).

**Storage**: PostgreSQL via Prisma. Four new tables or columns (see data-model.md): `Booking.replyToken`, `BookingConversationMessage`, `InboundEmail`, and two boolean settings (`User.allowBookingReplies`, `EventType.allowBookingReplies`). Plus a `booking-replies` row in `Feature`.

**Testing**: Vitest (`TZ=UTC yarn test`, or `TZ=UTC yarn vitest run <path>`). Unit tests for pure functions (parser, quote stripping, keyword detection, auth verifiers, visibility rules). Integration tests for the processing pipeline using the existing booking test helpers (pattern: `packages/features/bookings/lib/handleCancelBooking/test/`). Playwright E2E only for the admin page and the Settings toggles, and only with the `ready-for-e2e` label.

**Target Platform**: Self-hosted Linux server running the Next.js web app and background tasks. Operators bring their own inbound mail provider.

**Project Type**: Web application (monorepo feature slice in `packages/features` plus Next.js routes and UI in `apps/web`).

**Performance Goals**: Inbound request acknowledged without waiting for processing (FR-040). Relay of 99% of messages within 5 minutes (SC-002). Admin page lists the last 50 inbound emails in a single indexed query.

**Constraints**:
- Inbound routes must accept requests at all times, regardless of configured provider (FR-030).
- The direct route has no shared secret (FR-032), so its only gate is the reply-token match and body and size limits.
- Message bodies must not be written to logs (FR-038, SC-008).
- Reply content must not reveal anything the recipient could not already see on the booking page (FR-036, SC-005).
- Feature stays off until an inbound domain is set (FR-029).
- No Prisma in service or business-logic files outside repositories (CLAUDE.md, `data-repository-pattern.md`). Repositories live in `packages/features/booking-replies/repositories/`.
- No `include`, use `select`. No `as any`. `ErrorWithCode` in features code, `TRPCError` only in tRPC routers.
- Never expose `credential.key`.

**Scale/Scope**: Per-booking flood cap of 50 relayed messages per day (FR-021). Inbound log retained 30 days (FR-034). Expected volume: one inbound email per booking reply; relay fan-out is at most one email per booking participant, and seated events can have many seats, so relay must be batched per message, not per query.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principles `[PRINCIPLE_1_NAME]` etc.), so it contains no ratified gates. The gates below are taken from the repository's own rules in `CLAUDE.md` and `agents/rules/`. They apply in its place, and this should be noted at the design review.

| Gate | Source | Status | Notes |
|------|--------|--------|-------|
| No breaking API changes; new routes only | `api-no-breaking-changes.md` | PASS | All routes are new. No existing endpoint changes shape. |
| Repository pattern; no Prisma in services | `data-repository-pattern.md`, `data-repository-methods.md` | PASS (by design) | Every Prisma call sits in a `*Repository.ts` under `booking-replies/repositories/`. |
| DTOs at boundaries; no DB types to UI | `data-dto-boundaries.md` | PASS (by design) | DTOs in `packages/lib/dto/` (`BookingConversationMessageDto`, `InboundEmailDto`). Admin UI consumes DTOs only. |
| `select` not `include` | `data-prefer-select-over-include.md` | PASS (to enforce in review) | All repository queries use `select`. |
| DI via moduleLoader | `patterns-dependency-injection.md` | PASS (by design) | Services and repositories get `.module.ts` and `.container.ts` under `booking-replies/di/`. |
| Background work via Tasker with retries | `patterns-trigger-dev.md` | PASS (by design) | Tasks use `schemaTask`-style configs with `retry.maxAttempts: 3`. Relay is retried; the saved message does not depend on relay. |
| Feature boundaries; no cross-feature internals | `architecture-feature-boundaries.md` | PASS with one check | Commands call `handleCancelBooking`, `handleConfirmation`, and `cancelAttendeeSeat` through their public module entry points. Verify the decline path during tasks. |
| Layering: features must not import trpc or web | `architecture-circular-dependencies.md` | PASS (by design) | `packages/features/booking-replies` imports only `lib`, `features`, `emails`, `prisma`. Routes live in `apps/web`. |
| Schema changes need approval | `CLAUDE.md` Boundaries "Ask first" | **NEEDS APPROVAL** | The schema changes in data-model.md are proposed, not applied. They are in PR 1 and need sign-off before the migration is created. |
| New dependencies need approval | `CLAUDE.md` Boundaries "Ask first" | **NEEDS APPROVAL** | MIME parser and HTML-to-text (research.md R-4). Not installed in this step. |
| Small PRs (<500 lines, <10 code files) | `CLAUDE.md`, `quality-review-checklist.md` | PLANNED | Split into seven PRs (see Delivery Slices below). |
| Test coverage near 80% for new code | `testing-coverage-requirements.md` | PLANNED | Pure functions get unit tests; pipeline gets integration tests. |
| Feature flagged, off until domain set | spec FR-029, Assumptions | PASS (by design) | Gated by `booking-replies` flag and by the inbound-domain env var. |
| Translations for UI strings | `CLAUDE.md` Do | PLANNED | Admin page and Settings strings go to `packages/i18n/locales/en/common.json`. Relay email text is server-side and English, per the spec. |
| Comments explain why only | `quality-code-comments.md` | PLANNED | |
| Spoofing risk for CANCEL | spec Assumptions | ACCEPTED RISK | Approved in the PRD and recorded in the spec. Flagged again at design review (research.md R-9). |

**Result**: No blocking violations. Three items need a human decision before implementation: the schema migration, the new dependency, and the accepted CANCEL spoofing risk.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-replies/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions and rationale
├── data-model.md            # Phase 1 output: entities, fields, state
├── quickstart.md            # Phase 1 output: how to validate end to end
├── contracts/
│   ├── inbound-routes.md    # HTTP contracts for the four inbound routes
│   ├── reply-commands.md    # Keyword grammar and command results
│   └── relay-email.md       # Outbound reply address, subject, headers, relay email
├── checklists/              # Existing
└── tasks.md                 # Phase 2 output (/speckit-tasks). NOT created by /speckit-plan.
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # + Booking.replyToken, User/EventType flags, BookingConversationMessage, InboundEmail, enums
└── migrations/<ts>_booking_replies/migration.sql  # schema + seed of `booking-replies` flag (INSERT ... ON CONFLICT DO NOTHING)

packages/features/booking-replies/                 # NEW vertical slice (framework-agnostic)
├── lib/
│   ├── replyAddress.ts              # build/parse reply+<token>@domain, subject suffix, token generation
│   ├── quotes/stripQuotedText.ts    # keep only text above quoted history and signatures
│   ├── commands/parseCommand.ts     # first word CANCEL|CONFIRM|DECLINE, reason from first line
│   ├── auth/verifyPostmark.ts       # basic auth, constant-time compare
│   ├── auth/verifyMailgun.ts        # HMAC-SHA256 over timestamp+token, replay window
│   ├── auth/verifySendgrid.ts       # secret token, constant-time compare
│   ├── parse/parsePostmark.ts       # provider payload -> NormalizedInbound
│   ├── parse/parseMailgun.ts
│   ├── parse/parseSendgrid.ts
│   ├── parse/parseRawMime.ts        # direct route; uses approved MIME parser
│   ├── matchReply.ts                # token -> In-Reply-To -> booking number in subject (FR-004)
│   ├── senderRole.ts                # host | attendee | guest | seatAttendee | outside (FR-008)
│   ├── visibility.ts                # "Another attendee" and "In this conversation" rules (FR-014)
│   ├── floodLimit.ts                # 50 relayed per booking per day (FR-021)
│   └── errors.ts                    # ErrorWithCode-based errors
├── services/
│   ├── BookingInboundService.ts     # pipeline: persist -> match -> classify -> command or message -> relay enqueue
│   ├── BookingCommandService.ts     # CANCEL/CONFIRM/DECLINE -> existing services; writes audit with source "email reply"
│   ├── ConversationService.ts       # save message, list for host and attendee views
│   ├── BookingReplyRelayService.ts  # build and send relay for one message to each recipient
│   └── InboundRetentionService.ts   # delete InboundEmail rows older than 30 days
├── repositories/
│   ├── PrismaBookingReplyRepository.ts        # reply token lookup, participant lookup (select only)
│   ├── PrismaBookingConversationRepository.ts # message create/list/count-today
│   └── PrismaInboundEmailRepository.ts        # insert-if-new (dedup), status updates, admin list
├── tasker/
│   ├── BookingReplyTasker.ts        # subclass: async (trigger) or sync fallback
│   ├── BookingReplyTriggerTasker.ts
│   ├── BookingReplySyncTasker.ts
│   ├── types.ts                     # ITasker + payload types
│   └── trigger/                     # config.ts (queue, retry 3x), schema.ts (zod), process-inbound.ts, relay-message.ts
├── di/                              # tokens.ts, *.module.ts, *.container.ts
└── __tests__/                       # unit + integration tests

packages/emails/templates/
├── booking-reply-relay-email.ts     # NEW BaseEmail subclass: "<name> via Cal.diy", message, booking card, "In this conversation"
└── _base-email.ts                   # + optional replyTo header from calEvent (one place, not per template)

packages/emails/email-manager.ts     # pass replyAddress through to templates for all booking email types

packages/features/bookings/
├── lib/handleCancelBooking.ts       # reused; cancelledBy = sender address, reason from command
├── lib/handleConfirmation.ts        # reused; confirm / decline
└── lib/handleSeats/cancel/cancelAttendeeSeat.ts   # reused for seat-level CANCEL

apps/web/app/api/booking-replies/inbound/
├── postmark/route.ts                # POST, basic auth, persist + enqueue, 200
├── mailgun/route.ts                 # POST multipart, HMAC signature, persist + enqueue, 200
├── sendgrid/route.ts                # POST multipart, secret token in path/query, persist + enqueue, 200
└── direct/route.ts                  # POST raw RFC 5322 body, no secret (FR-032), size cap, persist + enqueue, 200

apps/web/app/api/cron/booking-replies-retention/route.ts   # daily retention (pattern: apps/web/app/api/cron/*)

apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx   # admin page (FR-033)
apps/web/modules/admin/booking-replies/                    # view + hooks (tRPC hooks belong here, not in features)
apps/web/modules/settings/my-account/                      # "Let people reply to booking emails" toggle (FR-026), if not already under general settings
apps/web/modules/event-types/...                           # "Booking Replies" toggle in Advanced tab (FR-027)

packages/trpc/server/routers/viewer/admin/                 # admin procedures: getBookingRepliesStatus, listInboundEmails (select-only)
packages/trpc/server/routers/viewer/bookings/               # host conversation list + host message send (FR-013)

packages/i18n/locales/en/common.json                       # UI strings
```

**Structure Decision**: Web application inside the existing monorepo. The domain logic goes in one new feature slice, `packages/features/booking-replies/`, following the vertical-slice rule. Routes and UI stay in `apps/web`, and tRPC wiring stays in `packages/trpc`, because `packages/features` must not import tRPC. Relay email is a template in `packages/emails` and is reached through the existing email manager. Command execution reuses the existing cancel, confirm and seat-cancel services unchanged, so outcomes and notifications stay identical (SC-003).

## Delivery Slices (PR plan)

Each slice stays under the 500-line and 10-file limits. Slices merge in this order. Each one is a draft PR.

1. **Schema and flags**: Prisma fields and models, migration, `booking-replies` flag seed. Needs schema approval first.
2. **Reply address on outgoing mail**: token generation, `reply+` address, subject suffix, `Reply-To` header, `allowBookingReplies` checks in the email path. No inbound yet. Existing booking emails get the address on first send.
3. **Inbound intake**: four routes, auth verifiers, parsers, `InboundEmail` persistence with dedup, enqueue, admin status query. Processing stub that marks ignored with reason.
4. **Message path**: quote stripping, sender classification, matching (token, subject number, In-Reply-To), Conversation save, relay task with retries, flood limit, empty-reply notice, length cap, "This address no longer accepts replies" notice.
5. **Seat visibility**: `visibility.ts` rules applied to relay and to the Conversation view. Lands with or just after slice 4 because relay depends on it.
6. **Commands**: `parseCommand`, CANCEL via `handleCancelBooking` or `cancelAttendeeSeat`, CONFIRM / DECLINE via `handleConfirmation`, audit source "email reply", failure replies with the request card.
7. **Settings, admin and retention**: Settings toggles, Advanced tab toggle, admin page, host Conversation panel and host-send (FR-013), 30-day retention job.

Slice 2 can ship behind the flag with no inbound domain, which means it is safe before inbound exists (FR-029).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Four inbound routes instead of one | The spec requires all four providers to work at all times (FR-030) and a direct route with no secret (FR-032). Each provider has a different payload and auth scheme. | One generic route cannot authenticate all four. A shared route would also need provider sniffing, which is less safe than explicit routes. |
| Seven PR slices | Repo rule limits PRs to 500 lines and 10 files. | A single PR would exceed both limits. |
| Schema change to `Booking` and `EventType` and `User` (repo rule: ask first) | Required for reply tokens and the on/off settings. | Storing the token in a side table adds a join on every booking email and gains nothing. Storing settings in the `metadata` JSON loses type safety. |
