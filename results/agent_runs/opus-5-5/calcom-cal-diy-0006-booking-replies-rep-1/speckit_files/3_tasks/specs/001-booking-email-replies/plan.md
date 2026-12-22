# Implementation Plan: Booking Replies — just hit Reply

**Branch**: `001-booking-email-replies` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-email-replies/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Every booking email gets a per-booking reply address, `reply+<token>@<inbound domain>`, and a `[#<booking id>]` subject suffix. Replies come in through four authenticated channels: Postmark, Mailgun, SendGrid Inbound Parse, and the operator's own MTA via a shipped pipe script. Each channel turns the email into a common `InboundEmail`, writes a metadata-only log row, and processes the rest in the background with the existing Tasker pattern (Trigger.dev when configured, otherwise in-process with retries).

Processing does the following:
- matches the booking (token, then booking number, then thread reference);
- classifies the sender (host / attendee / guest / outside) and whether they are verified;
- strips quotes and signatures.

Then, depending on the reply:
- **An ordinary reply** is saved as a `BookingReplyMessage` and relayed by email, one email per recipient. One visibility service applies the no-new-visibility rules (G5), so seated events with "Show attendees" off never leak attendees.
- **`CANCEL` / `CONFIRM` / `DECLINE`** are run through the **existing** `handleCancelBooking` and a confirmation service extracted from the tRPC `confirmHandler`. They run with the sender's own rights (G4). Unverified senders and weak matches get a one-click confirmation sent to the address on record instead.

Hosts see and post in a Conversation segment in the booking details sheet, and attendees see a read-only panel on their booking page. Hosts and event types get opt-out toggles, and admins get an inbound-log page. A daily cron deletes log rows after 30 days.

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js 22 (repo runs v22.20)

**Primary Dependencies**:
- Next.js 16 App Router (API routes, `after()`), tRPC, Prisma, zod, React Email components in `packages/emails`, nodemailer (existing transport).
- Trigger.dev SDK through the existing `Tasker` base (`packages/lib/tasker/Tasker.ts`).
- DI with `@evyweb/ioctopus` (`packages/features/di/di.ts`).
- **New**: `postal-mime` (MIME parsing for the MTA and raw SendGrid channels) and `email-reply-parser` (quote and signature stripping).
- **Reused in a new package**: `sanitize-html`, already in the lockfile, added to `packages/features` (HTML→text). See [research R7](./research.md#r7-parsing-a-reply-mime-quote-and-signature-stripping-html-auto-replies).

**Storage**: PostgreSQL through Prisma.
- New models: `BookingReplyAddress`, `BookingReplyMessage`, `InboundEmailLog`, `PendingReplyAction`, `BookingReplyNoticeThrottle`.
- New columns: `User.bookingRepliesEnabled`, `EventType.bookingRepliesEnabled`.
- New enum value: `BookingAuditSource.EMAIL_REPLY`.
- New seeded flag: `booking-replies`.
- Details in [data-model.md](./data-model.md).

**Testing**:
- Vitest (`TZ=UTC yarn test`): pure parsers and services, route tests modelled on `apps/web/app/api/cron/calendar-subscriptions-cleanup/__tests__`, and email template tests with `INTEGRATION_TEST_MODE`.
- Playwright E2E only for the panel and settings UI, once labelled `ready-for-e2e`.

**Target Platform**: Linux server: self-hosted Docker/Node and Vercel-style hosting. Inbound routes are Node runtime (crypto, raw bodies).

**Project Type**: Web application inside the existing Yarn/Turbo monorepo (`apps/web` plus `packages/*`).

**Performance Goals**:
- Channel ack < 5 s (FR-038); target p95 < 500 ms. The route only authenticates, parses (≤ 10 MB), inserts one row, and dispatches.
- 95% of relays leave within 2 min (SC-002).
- Header resolution adds at most one indexed lookup per booking email: the flag result is memoised for 60 s, and the reply address is upserted by unique `bookingId`.

**Constraints**:
- No message bodies in logs or `InboundEmailLog` (FR-036).
- Constant-time credential comparison (FR-039).
- Fail closed on unconfigured channels (FR-040).
- Outgoing booking email must never fail because of this feature: header resolution errors fall back to today's behaviour.
- `packages/features` must not import `@calcom/trpc`.
- No `as any`.
- Prisma only in repositories, always with `select`.

**Scale/Scope**:
- Bookings with up to ~hundreds of seats per slot. Relay fan-out is O(recipients), and visibility uses `Set`/`Map` lookups (no O(n²)).
- 50 relays per booking per UTC day cap.
- Admin log shows the last 50 rows.
- 7 user stories, 41 FRs, about 9 reviewable PRs (see [PR sequence](#delivery-pr-sequence)).

All Technical Context unknowns are resolved in [research.md](./research.md). No `NEEDS CLARIFICATION` remains.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The effective governance for this repo is `CLAUDE.md` plus `agents/rules/*`, and the gates below come from those files.

| # | Gate (source) | Pre-research | Post-design | How the design complies |
|---|---|---|---|---|
| G1 | Vertical slices; feature code in `packages/features/<domain>` (architecture-vertical-slices) | ✅ | ✅ | New slice `packages/features/booking-replies/` (lib, services, repositories, di, tasker, scripts). Web-only UI in `apps/web/modules/booking-replies/`. |
| G2 | No circular deps; `features` ↛ `trpc`; `lib` ↛ `features` (architecture-circular-dependencies, architecture-features-modules) | ⚠️ confirm logic lives in trpc | ✅ | PR 1 moves confirm/decline into `packages/features/bookings/services/BookingConfirmationService.ts`, so the inbound task never imports tRPC. `safeCompare` goes in `packages/lib` and imports nothing from features. `packages/emails` → `features` already exists (`FeaturesRepository`). |
| G3 | Repository pattern, Prisma only in repositories, `select` only, no business logic in repositories (data-repository-pattern, data-repository-methods, data-prefer-select-over-include) | ✅ | ✅ | Five repositories with generic method names (`findByToken`, `findByBookingIdIncludeVisibilityFields`, `createIfAbsent`, `markUsedIfValid`, `touchIfOlderThan`). All rules live in services. |
| G4 | DTOs at boundaries, string-literal unions, no Prisma types in UI (data-dto-boundaries) | ✅ | ✅ | `ConversationMessageDto`, `ConversationParticipantsDto`, and the admin log DTO are validated with zod before leaving tRPC. |
| G5 | DI with moduleLoader; no static-method services (patterns-dependency-injection) | ✅ | ✅ | Tokens in `packages/features/booking-replies/di/tokens.ts`, spread into `DI_TOKENS`, with a module and container per service. |
| G6 | Trigger.dev Tasker layout, `schemaTask`, explicit queue/retry/OOM config, dynamic imports in `run` (patterns-trigger-dev) | ✅ | ✅ | `lib/tasker/{types,BookingRepliesTasker,BookingRepliesTriggerTasker,BookingRepliesSyncTasker,BookingRepliesTaskService}.ts` + `trigger/{config,schema,process-inbound-email}.ts`, registered in `packages/features/trigger.config.ts` (research R11). |
| G7 | Factory/conditionals at entry points (patterns-factory-pattern) | ✅ | ✅ | `InboundChannelAdapterFactory` chooses the adapter per route. `ReplyCommandService` dispatches on the command type to `CancelByReplyExecutor` / `ConfirmByReplyExecutor`, with no flags threaded through. |
| G8 | Errors: `ErrorWithCode` outside tRPC, `TRPCError` only in routers (quality-error-handling) | ✅ | ✅ | Services throw `ErrorWithCode`. Routers rely on `errorConversionMiddleware`. |
| G9 | Security: no `credential.key`, no secrets in responses, no `as any` (CLAUDE.md Don't) | ✅ | ✅ | Admin `getConfig` returns booleans only. The SendGrid key is never echoed or logged. Tokens are stored hashed where they authorise actions (`PendingReplyAction.tokenHash`). |
| G10 | i18n for all UI and email strings (CLAUDE.md) | ✅ | ✅ | Keys listed in [contracts/trpc-procedures.md §5](./contracts/trpc-procedures.md). |
| G11 | Performance: no O(n²), avoid Day.js where TZ not needed (performance-*) | ✅ | ✅ | Visibility uses Map/Set. The daily cap uses an indexed count. Date math uses native `Date`/date-fns; the booking card reuses existing components. |
| G12 | ≥ 80% coverage of new code (testing-coverage-requirements) | ✅ | ✅ | Pure-function-heavy design (parsers, visibility, rights matrix). Matrix tests listed in [quickstart.md](./quickstart.md#automated-checks). |
| G13 | No breaking API changes (api-no-breaking-changes) | ✅ | ✅ | Only new optional input fields and new procedures. API v1 and v2 are untouched. |
| G14 | PRs < 500 lines / < 10 files (CLAUDE.md PR Size) | ❌ as one PR | ✅ | Split into 9 dependency-ordered PRs, see [Delivery PR sequence](#delivery-pr-sequence) and Complexity Tracking. |
| G15 | "Ask first": new deps, schema changes, multi-package changes (CLAUDE.md Boundaries) | ⚠️ | ✅ recorded | Nobody was available to ask, as the user instructions state. The decisions are recorded in research R3/R7/R16 and listed under Complexity Tracking, and each PR description will call them out for reviewer sign-off. |
| G16 | Permission checks in `page.tsx`, not `layout.tsx` (CLAUDE.md) | ✅ | ✅ | The admin page re-checks `role === ADMIN` in `page.tsx`, on top of the existing `(admin-layout)` redirect. The `/booking-replies/action/[token]` page does its token check in `page.tsx`. |
| G17 | Comments explain why only; Biome; conventional commits; draft PRs (quality-*) | ✅ | ✅ | Process requirements for implementation. |

**Result**: PASS. G14 and G15 are justified below and do not block.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-email-replies/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── inbound-channels.md
│   ├── outbound-email.md
│   └── trpc-procedures.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # new models/enums/columns (data-model.md)
└── migrations/
    ├── <ts>_add_booking_replies/migration.sql
    └── <ts>_seed_booking_replies_feature/migration.sql

packages/lib/
└── crypto/safeCompare.ts (+ .test.ts)              # constant-time compare helper

packages/features/
├── flags/config.ts                                 # + "booking-replies"
├── trigger.config.ts                               # + booking-replies tasker dir
├── booking-audit/lib/types/actionSource.ts         # + EMAIL_REPLY
├── bookings/services/BookingConfirmationService.ts # PR 1: extracted from trpc confirm.handler
└── booking-replies/
    ├── di/                                         # tokens.ts, *.module.ts, *.container.ts
    ├── lib/
    │   ├── types.ts                                # DTOs + zod (SenderClassification, ParsedReply, …)
    │   ├── replyAddress.ts                         # token/threadKey gen, address + Message-ID format, subject suffix
    │   ├── outbound/resolveBookingReplyHeaders.ts  # called from BaseEmail.sendEmail()
    │   ├── inbound/
    │   │   ├── InboundEmail.ts                     # normalised schema (contracts/inbound-channels.md)
    │   │   ├── InboundChannelAdapterFactory.ts
    │   │   ├── adapters/{Postmark,Mailgun,SendGrid,Mta}InboundAdapter.ts
    │   │   ├── authenticateChannel.ts              # per-channel credential checks via safeCompare
    │   │   ├── authResults.ts                      # Authentication-Results parsing + alignment
    │   │   └── autoReply.ts
    │   ├── parsing/
    │   │   ├── extractReplyText.ts                 # email-reply-parser + marker + HTML→text + truncation
    │   │   ├── parseCommand.ts                     # keywords, reason, near-miss
    │   │   └── sanitizeRelayDisplayName.ts
    │   ├── tasker/
    │   │   ├── types.ts  BookingRepliesTasker.ts  BookingRepliesTriggerTasker.ts
    │   │   ├── BookingRepliesSyncTasker.ts  BookingRepliesTaskService.ts
    │   │   └── trigger/{config,schema,process-inbound-email}.ts
    │   └── __tests__/fixtures/                     # .eml, Postmark JSON, Mailgun/SendGrid form samples
    ├── services/
    │   ├── BookingRepliesEnablementService.ts      # FR-034
    │   ├── InboundReplyProcessingService.ts        # orchestration: dedupe → match → classify → save → command/relay
    │   ├── BookingMatcherService.ts                # FR-005
    │   ├── SenderClassifierService.ts              # FR-007/FR-008, host-wins
    │   ├── ConversationVisibilityService.ts        # FR-020–FR-022, FR-024, FR-026 (pure)
    │   ├── ConversationRelayService.ts             # FR-019, FR-023, FR-030
    │   ├── ConversationService.ts                  # list/post for tRPC
    │   ├── ReplyCommandService.ts                  # FR-011–FR-017 rights table + executors
    │   ├── PendingReplyActionService.ts            # FR-012 one-click
    │   ├── ReplyNoticeService.ts                   # FR-006/FR-027/FR-029
    │   └── BookingRepliesMaintenanceService.ts     # 30-day purge, stale-queued sweep
    ├── repositories/
    │   ├── BookingReplyAddressRepository.ts  BookingReplyMessageRepository.ts
    │   ├── InboundEmailLogRepository.ts  PendingReplyActionRepository.ts
    │   └── BookingReplyNoticeThrottleRepository.ts
    └── scripts/cal-booking-replies-pipe.sh

packages/emails/
├── templates/_base-email.ts                        # getBookingReplyContext() hook + header application
├── templates/organizer-scheduled-email.ts          # override hook
├── templates/attendee-scheduled-email.ts           # override hook
├── templates/booking-reply-{relay,notice,action-request}-email.ts
└── src/templates/BookingReply{Relay,Notice,ActionRequest}Email.tsx (+ index.ts exports)

packages/trpc/server/routers/
├── viewer/bookings/confirm.handler.ts              # PR 1: thin wrapper over BookingConfirmationService
├── viewer/bookings/replies/{_router.ts,list.handler.ts,post.handler.ts,*.schema.ts}
├── publicViewer/bookingReplies.handler.ts (+ schema) # read-only attendee view
├── viewer/admin/bookingReplies/{_router.ts,getConfig.handler.ts,listInboundLog.handler.ts}
├── viewer/me/updateProfile.schema.ts, viewer/me/get.handler.ts      # + bookingRepliesEnabled
└── viewer/eventTypes/types.ts                      # + bookingRepliesEnabled

apps/web/
├── app/api/booking-replies/
│   ├── inbound/{postmark,mailgun,mta}/route.ts
│   ├── inbound/sendgrid/[key]/route.ts
│   └── action/route.ts                             # POST one-click execution
├── app/api/cron/booking-replies-cleanup/route.ts
├── app/(booking-page-wrapper)/booking-replies/action/[token]/page.tsx
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx
├── app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx   # nav item
├── app/api/link/route.ts, app/api/verify-booking-token/route.ts                       # PR 1: use service
├── modules/booking-replies/components/{ConversationPanel,ConversationMessage,InThisConversation,PostMessageForm}.tsx
├── modules/booking-replies/hooks/{useHostConversation,usePublicConversation}.ts
├── modules/bookings/components/BookingDetailsSheet.tsx       # "Conversation" segment + "Booking #n"
├── modules/bookings/store/bookingDetailsSheetStore.tsx       # + "conversation" segment
├── modules/bookings/views/bookings-single-view.tsx           # read-only panel
├── modules/settings/my-account/general-view.tsx              # host toggle
├── modules/settings/admin/booking-replies-view.tsx
├── modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx   # event-type toggle
└── vercel.json                                               # daily cron

packages/features/eventtypes/…, packages/platform/atoms/event-types/hooks/useEventTypeForm.ts,
packages/prisma/zod-utils.ts (allManagedEventTypeProps), packages/features/users/repositories/UserRepository.ts
                                                    # setting field plumbing (research R16)
packages/i18n/locales/en/common.json                # strings
.env.example, turbo.json                            # BOOKING_REPLIES_* env vars
```

**Structure Decision**: This uses the existing monorepo layout as-is. Domain logic, repositories, the tasker and the pipe script form one vertical slice in `packages/features/booking-replies`. Email classes and templates stay in `packages/emails`, beside every other email. tRPC handlers stay in `packages/trpc` and are thin. Web-only components and hooks that use tRPC go in `apps/web/modules/booking-replies` (`architecture-features-modules`). HTTP entry points (inbound channels, the one-click POST, the cron) are App Router routes in `apps/web/app/api`.

## Design Overview

### Inbound pipeline (per email)

```
route (auth → normalise → log QUEUED → dispatch → 200)
  └─ BookingRepliesTaskService.processInboundEmail({logId, email})
       └─ InboundReplyProcessingService
            1. isAutoReply → log IGNORED/auto_reply                                        (FR-028)
            2. duplicate messageIdHash → log IGNORED/duplicate                             (FR-031)
            3. empty replyText → log IGNORED/empty
            4. BookingMatcherService → {booking, matchedBy} | none
               none / disabled → ReplyNoticeService(no_longer_accepts_replies) → PROCESSED (FR-006)
            5. SenderClassifierService → {role, verified, attendeeId, seat…}                (FR-007/8)
            6. parseCommand(replyText) → command? nearMiss?                                 (FR-010)
            7. insert BookingReplyMessage (unique inboundMessageIdHash; abort on conflict)  (FR-031)
            8a. command && rights(role) → ReplyCommandService
                    strong && verified → execute (handleCancelBooking / BookingConfirmationService)
                    else → PendingReplyActionService.request (to address on record)        (FR-012)
                    refused → ReplyNoticeService(reason)                                    (FR-027)
                    always → system line + BookingAudit(EMAIL_REPLY)                        (FR-017)
            8b. otherwise (message, or command without right → NOT_PERMITTED)
                    hostOnly = visibility.isHostOnly(msg) (outside, weak, seated+hidden, unverified host→seats)
                    ConversationRelayService.relay(msg) with daily cap                      (FR-019–FR-023, FR-030)
                    nearMiss → ReplyNoticeService(near_miss_keyword)
            9. log PROCESSED
```

### Rights table (FR-011) as implemented by `ReplyCommandService.isPermitted(role, command)`

| role \ command | CANCEL | CONFIRM / DECLINE |
|---|---|---|
| HOST | ✓ (host path, whole booking/slot) | ✓ (only while `PENDING`) |
| ATTENDEE / GUEST | ✓ (attendee path; own seat via `seatReferenceUid`) | ✗ → message, no links |
| OUTSIDE | ✗ → message to host only | ✗ → message to host only |

Direct execution requires `matchedBy === TOKEN && verified`. Everything else that is permitted goes through `PendingReplyAction`.

### Outbound headers

`BaseEmail.sendEmail()` → `getBookingReplyContext()` → `resolveBookingReplyHeaders(calEvent)`. This replaces Reply-To, appends `[#id]`, and sets `Message-ID`. It never throws. See [contracts/outbound-email.md §1](./contracts/outbound-email.md).

## Delivery PR sequence

Each PR is under 500 changed lines of code and touches 10 or fewer code files where possible. Migrations, generated Prisma types, fixtures, i18n JSON and docs don't count toward the limits. PRs are merged in this order, and each one passes `yarn type-check:ci --force`, Biome and its own tests.

| PR | Title (conventional) | Contents | Stories |
|---|---|---|---|
| 1 | `refactor(bookings): extract BookingConfirmationService from confirm handler` | Move logic out of `confirm.handler.ts` into `features`, using `ErrorWithCode`. The tRPC handler, `/api/link` and `/api/verify-booking-token` delegate to it. No behaviour change. | prep |
| 2 | `feat(booking-replies): schema, feature flag and repositories` | Prisma models/enums/columns, two migrations, `AppFlags` + `useFlags`, `EMAIL_REPLY` audit source, five repositories plus DI, `safeCompare` | foundation |
| 3 | `feat(booking-replies): booking reply address and subject suffix on outgoing emails` | `replyAddress.ts`, `BookingRepliesEnablementService`, `resolveBookingReplyHeaders`, `BaseEmail` hook + two overrides, env vars | US5-1, FR-001–004, FR-034 |
| 4 | `feat(booking-replies): inbound channels and normalisation` | 4 routes, adapters, auth, authResults, autoReply, `extractReplyText`, `InboundEmail`, log writes, Tasker skeleton, new deps | US7, FR-037–041, FR-008–009 |
| 5 | `feat(booking-replies): conversation messages and relays` | Matcher (token/number/thread), classifier, visibility service, relay service + relay email, processing service (message path), daily cap, dedupe | US1, US4, US5, FR-005–007, FR-018–024, FR-030–031 |
| 6 | `feat(booking-replies): reply commands with confirmation fallback` | `parseCommand`, `ReplyCommandService`, executors, `PendingReplyAction` + email + page + POST route, notices + throttle, audit | US2, US3, FR-010–017, FR-027–029 |
| 7 | `feat(booking-replies): conversation panel for hosts and attendees` | tRPC host + public routers, `ConversationPanel`, sheet segment, "Booking #n", attendee page panel | US1-6, US4-5, FR-025–026 |
| 8 | `feat(booking-replies): host and event-type settings` | User/EventType toggle plumbing and UI | US6-1/2, FR-032–033 |
| 9 | `feat(booking-replies): admin page, retention cron and pipe script` | Admin router + page + nav, cleanup cron + `vercel.json`, pipe script, setup copy | US6-4/5, US7-3, FR-035–036 |

US1 (the MVP) is usable after PR 5 with the flag on, and the defaults are already "on" for host and event type (the columns default to `true` in PR 2). PRs 6–9 add P1 commands and P2/P3 capabilities. The flag stays off by default until beta (2027-02-22).

## Risks & Mitigations

| Risk | Mitigation |
|---|---|
| Provider payload or authentication field names drift | Recorded fixtures per provider. If an adapter finds no auth data, the result is "unverified", which only routes commands through confirmation (research R5). |
| Quote stripping misses some clients | `email-reply-parser`, our own "Reply above this line" marker, and an extra "On … wrote:" rule. The fixture suite covers Gmail, Outlook and Apple Mail. |
| Sync fallback loses work if the process dies | In-process retries. The stale-`QUEUED` sweep marks the row `FAILED` (`worker_lost`) so admins see it. Trigger.dev is recommended for production. |
| Booking emails broken by header resolution | `resolveBookingReplyHeaders` never throws and falls back to today's headers. A unit test covers the repository throwing. |
| Seated-event guest-to-seat mapping is ambiguous | An ambiguous guest is treated as its own seat (restrictive). This is covered by the SC-006 matrix. |
| Audit trail not written for non-org bookings | The Conversation command line is the authoritative history entry on every instance (research R10). |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Total change far exceeds 500 lines / 10 files (G14) | 41 FRs across email, inbound HTTP, background processing, UI, settings and admin | Fewer features is not an option: the spec is approved. The work is split into 9 ordered PRs that each fit the limits. |
| Two new runtime dependencies, `postal-mime` and `email-reply-parser` (G15 "ask first") | Correct MIME parsing and quote stripping are security- and correctness-critical (SC-001, SC-007) | Hand-written parsers risk header-injection and multipart bugs. `mailparser` is heavier. Mailgun's `stripped-text` covers only one provider. |
| Schema changes: 5 models, 2 columns, enums (G15) | Persistent Conversation, idempotency, one-time actions, throttling and a metadata log are spec requirements | Storing them in `Booking.metadata` JSON can't enforce uniqueness, isn't indexable, and bloats every booking read. |
| Changes span emails, features, trpc, lib, prisma, web (G15) | The feature touches every booking email and adds new entry points | It can't be confined to one package. Dependency direction is kept acyclic (G2). |
| Preparatory refactor of `confirm.handler` (PR 1) | `features` must not import `trpc` (G2), and FR-016 requires reuse of the exact Confirm/Decline behaviour | Duplicating the confirm logic would drift. Injecting a callback from `apps/web` doesn't work in background workers. |
