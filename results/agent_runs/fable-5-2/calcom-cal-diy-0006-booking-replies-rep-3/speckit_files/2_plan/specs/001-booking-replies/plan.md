# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Every booking email gets a per-booking `Reply-To` address (`reply+<token>@<reply domain>`) and a `[#<booking id>]` subject suffix. Replies arrive through one of four authenticated HTTP entry points (Postmark, Mailgun, SendGrid Inbound Parse, or a shipped pipe script for the operator's own mail server), are written to an inbound log, acknowledged, and processed afterwards by the existing database-backed tasker. Processing finds the booking, classifies the sender (host, attendee, guest, outside; verified or not), reads the text above the quoted history, and then either saves and relays a message or carries out `CANCEL`, `CONFIRM` or `DECLINE` through the same code the buttons use today.

Technical approach, in one paragraph: a new vertical slice `packages/features/booking-replies` (repositories, services, DI modules, pure parsing functions) plus four new Prisma models; one hook in `BaseEmail` so all booking templates get the reply address without editing each one; one App Router route `apps/web/app/api/booking-replies/inbound/[provider]`; one tasker task `processBookingReply`; two new email templates (relay, notice); a Conversation panel in the host's booking sheet and on the public booking page; a user toggle, an event type toggle and an admin page. Commands go through `handleCancelBooking` and a `BookingConfirmService` extracted from today's `confirmHandler`.

Decisions that a reviewer should look at first (details in [research.md](./research.md)):

1. **Guests cannot CANCEL by reply.** This departs from FR-019. The spec grants it on the assumption that guests get a Cancel link today; they do not (`packages/emails/src/components/ManageLink.tsx`: "Only the original attendee can make changes to the event. Guests cannot"). Granting it would give guests a new power. The rule sits in one policy table, so product can reverse it in one line (R-11).
2. **Postmark and Mailgun verification is gated on fixture tests.** Both report sender authentication in fields that sit among the message's own headers. Until captured fixtures prove a sender cannot forge those fields, those two adapters report every sender as unverified. Nothing is lost; commands take one extra click (R-06).
3. **Notices to addresses that are not on the booking are sent only when the From domain is authenticated.** Otherwise a forged From line would make Cal.diy send mail to a stranger. This narrows FR-034/FR-035 for unauthenticated outside senders (R-14).
4. **Command history is recorded in the Conversation, not in `booking-audit`.** In this fork nothing writes to `booking-audit`, it is limited to organizations, and its history view has been removed (R-12).
5. **Recurring bookings**: `CANCEL` cancels only the occurrence the email belongs to (spec edge case), although the Cancel link in the same email cancels all remaining occurrences. `CONFIRM`/`DECLINE` act on the whole pending request, as the buttons do (R-10).
6. **Three new dependencies** (`mailparser`, `html-to-text`, `email-reply-parser`) and **schema changes** are needed. Repository rules say to ask first for both; nobody was available, so they are recorded here for the reviewer of the first PR (R-08, R-02).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repository; React 18 / Next.js App Router for UI

**Primary Dependencies**: Next.js (`apps/web`), tRPC (`packages/trpc`), Prisma (`packages/prisma`), nodemailer + React email templates (`packages/emails`), `@evyweb/ioctopus` DI (`packages/features/di`), internal tasker (`packages/features/tasker`), Zod. New: `mailparser`, `html-to-text`, `email-reply-parser`

**Storage**: PostgreSQL via Prisma. Five new models (`BookingConversation`, `BookingMessage`, `BookingMessageDelivery`, `InboundEmail`, `BookingReplyNotice`), one column on `User`, one on `EventType`, one seeded `Feature` row. See [data-model.md](./data-model.md)

**Testing**: Vitest (`TZ=UTC yarn test`), colocated `*.test.ts`; `*.integration-test.ts` for repository and end-to-end processing tests (`VITEST_MODE=integration`); emails asserted through `globalThis.testEmails` (`INTEGRATION_TEST_MODE`); Playwright only for the Conversation panel smoke test

**Target Platform**: Linux server (self-hosted Node or Vercel). Must work with no Trigger.dev, no Redis and no Unkey configured

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: Inbound entry point answers in under 1 s at p95 (one auth check, one parse, one insert, one task insert). 95% of usable replies visible and relayed within 2 minutes of receipt (SC-003), which the tasker's one-minute cron allows

**Constraints**: Inbound body capped (default 10 MB, configurable); message text capped at 10,000 characters; at most 50 relayed messages per booking per 24 h; inbound log kept 30 days; no message text in application logs or task payloads; no `include` in Prisma queries; no `as any`; features code must not import `@calcom/trpc`

**Scale/Scope**: Per booking: tens of messages, up to a few dozen recipients on seated events. Per instance: inbound volume is a fraction of outbound booking email volume. 41 functional requirements, 7 user stories, delivered as 9 stacked PRs

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it defines no gates. The gates below are taken from the repository's binding rules (`CLAUDE.md`, `agents/rules/`). Filling in the constitution is a separate step (`/speckit-constitution`).

| Gate (source) | Status | Notes |
|---------------|--------|-------|
| Vertical slice; feature boundaries (`architecture-*`) | PASS | All domain code in `packages/features/booking-replies`. No import from `@calcom/trpc` or `apps/web` in features; the confirm logic is moved into features first (PR 1) so the task handler can call it |
| Repository pattern, DI, no business logic in repositories (`data-repository-*`, `patterns-dependency-injection`) | PASS | Prisma only in `Prisma*Repository.ts`; services receive repositories through `bindModuleToClassOnToken` modules |
| `select` not `include`; never expose `credential.key` (`data-prefer-select-over-include`) | PASS | New queries use `select`; no credential access |
| DTOs at boundaries (`data-dto-boundaries`) | PASS | `packages/lib/dto/BookingConversationDto.ts`, `InboundEmailLogDto.ts`; viewers get DTOs filtered server-side |
| `ErrorWithCode` outside tRPC, `TRPCError` only in routers (`quality-error-handling`) | PASS | |
| No breaking API changes (`api-no-breaking-changes`) | PASS | Only new optional fields and new procedures; API v2 is not changed in this release |
| No O(n²) (`performance-avoid-quadratic`) | PASS | Recipient and participant lookups use maps keyed by lower-cased email |
| Translations for all UI and email strings (`CLAUDE.md`) | PASS | Keys added to `packages/i18n/locales/en/common.json` (FR-041) |
| 80%+ coverage of new code (`testing-coverage-requirements`) | PASS (planned) | Pure parsing and policy functions near 100%; services with fakes; integration tests for the security matrix |
| PRs under 500 lines / 10 files (`CLAUDE.md`) | PASS (planned) | Nine stacked PRs, see Project Structure. Each is behind the `booking-replies` flag |
| Ask first: schema changes, new dependencies, multi-package changes (`CLAUDE.md` Boundaries) | **JUSTIFIED** | Nobody available. Recorded in Complexity Tracking and in research R-02 and R-08; each PR is opened as a draft and names the decision for its reviewer |
| Trigger.dev Tasker pattern for async work (`patterns-trigger-dev`) | **JUSTIFIED** | Internal tasker used instead; see Complexity Tracking |
| Permission checks in `page.tsx`, not `layout.tsx` | PASS | The new admin page checks the admin role in its own `page.tsx` in addition to the existing layout redirect |

**Post-design re-check (after Phase 1)**: no new violations. The data model adds no Prisma access outside repositories, the contracts add no public unauthenticated tRPC procedure (the public booking page gets its Conversation through server-side props), and the two justified items are unchanged.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-replies/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── inbound-webhooks.md
│   ├── email-contract.md
│   ├── authorization-matrix.md
│   └── trpc-api.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/features/booking-replies/
├── di/
│   ├── tokens.ts                                 # spread into packages/features/di/tokens.ts
│   ├── *.module.ts                               # one per repository and service
│   └── *.container.ts                            # getBookingReplyAddressService(), getInboundEmailIngestService(), ...
├── repositories/
│   ├── PrismaBookingConversationRepository.ts    # + I*.ts interfaces, *.integration-test.ts
│   ├── PrismaBookingMessageRepository.ts
│   ├── PrismaInboundEmailRepository.ts
│   └── PrismaBookingReplyNoticeRepository.ts
├── services/
│   ├── BookingReplySettingsService.ts            # instance flag + domain + host + event type -> enabled?
│   ├── BookingReplyAddressService.ts             # get-or-create conversation, address, subject suffix, reschedule carry-over
│   ├── InboundEmailIngestService.ts              # dedupe, limits, log row, enqueue
│   ├── InboundEmailProcessingService.ts          # orchestrates one inbound email (task entry)
│   ├── BookingMatchService.ts                    # reply address -> booking number -> message reference
│   ├── SenderResolutionService.ts                # role + verified
│   ├── BookingReplyCommandService.ts             # policy check, then delegates to a command executor
│   ├── commands/{Cancel,Confirm,Decline}CommandExecutor.ts + CommandExecutorFactory.ts
│   ├── ConversationService.ts                    # save message, audience, relay fan-out, daily cap
│   ├── ConversationViewService.ts                # what one viewer may see
│   ├── BookingReplyNoticeService.ts              # notices + their limits
│   └── BookingReplyRetentionService.ts           # 30-day cleanup
└── lib/
    ├── providers/{Postmark,Mailgun,Sendgrid,Smtp}InboundAdapter.ts + InboundAdapterFactory.ts
    ├── auth/verifyInboundRequest.ts              # basic-auth / HMAC checks, timing-safe
    ├── auth/senderAuthentication.ts              # provider result -> aligned + verified
    ├── parse/{extractReplyText,parseCommand,detectAutoReply,replyAddress,editDistance}.ts
    ├── policy/commandPolicy.ts                   # FR-019 table
    └── policy/audience.ts                        # FR-023, FR-027, FR-028

packages/features/bookings/services/BookingConfirmService.ts   # extracted from confirm.handler.ts (PR 1)
packages/features/tasker/tasks/processBookingReply.ts          # + entries in tasker.ts and tasks/index.ts
packages/lib/dto/{BookingConversationDto,InboundEmailLogDto}.ts

packages/emails/
├── templates/_base-email.ts                      # new protected decoratePayload() hook
├── templates/{organizer,attendee}-scheduled-email.ts   # override the hook once each
├── templates/booking-reply-{relay,notice}-email.ts
├── src/templates/BookingReply{Relay,Notice}Email.tsx
└── email-manager.ts                              # sendBookingReplyRelayEmail, sendBookingReplyNoticeEmail

packages/prisma/schema.prisma + migrations/<ts>_booking_replies/, <ts>_seed_booking_replies_feature/
packages/features/flags/config.ts, apps/web/modules/feature-flags/hooks/useFlags.ts   # "booking-replies"

packages/trpc/server/routers/viewer/
├── bookings/{getConversation,sendConversationMessage}.{handler,schema}.ts
├── admin/bookingReplies/{_router,getStatus,listInboundEmails}.ts
├── me/updateProfile.{schema,handler}.ts          # bookingRepliesEnabled
└── eventTypes/types.ts                           # bookingRepliesEnabled

apps/web/
├── app/api/booking-replies/inbound/[provider]/route.ts
├── app/api/cron/booking-replies-cleanup/route.ts
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx
├── modules/settings/admin/booking-replies-view.tsx
├── modules/settings/my-account/general-view.tsx                       # toggle
├── modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx   # toggle
├── modules/bookings/components/BookingConversation.tsx                 # shared panel
├── modules/bookings/components/BookingDetailsSheet.tsx                 # host: panel + composer
└── modules/bookings/views/bookings-single-view{,.getServerSideProps}.tsx   # read-only panel

deploy/booking-replies/                           # own-mail-server pipe script, Postfix example, send-test-reply.sh
packages/i18n/locales/en/common.json
.env.example, turbo.json, packages/lib/constants.ts
```

**Structure Decision**: Web application inside the existing monorepo. Domain logic is one vertical slice, `packages/features/booking-replies`. HTTP entry points and React views live in `apps/web`; tRPC handlers in `packages/trpc` are thin and call services from the slice. Email rendering stays in `packages/emails`.

**Delivery as stacked draft PRs** (each behind the `booking-replies` flag, each aiming at under 500 changed lines and 10 code files):

| PR | Content | Stories |
|----|---------|---------|
| 1 | `refactor`: extract `BookingConfirmService` from `confirm.handler.ts`, no behaviour change | prerequisite for US3 |
| 2 | Schema, migration, feature flag seed, env constants, DTOs | all |
| 3 | Pure parsing, policy and authentication functions with tests | US1, US2, US3, US6 |
| 4 | Conversation repositories, settings and address services, `BaseEmail` hook (Reply-To, subject, Message-ID) | US1, US7 |
| 5 | Inbound route, four adapters, ingest service, tasker task, matching and sender resolution, save message | US1, US4, US6 |
| 6 | Relay and notice emails, audience rules, daily cap, notice limits | US1, US5, US6 |
| 7 | Commands: policy, executors, outcome entries | US2, US3 |
| 8 | Conversation panel (host sheet with composer, public page read-only), tRPC procedures | US1, US5 |
| 9 | Host and event type toggles, admin page, cleanup cron, own-mail-server script and setup text | US4, US7 |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Internal DB tasker instead of the Trigger.dev Tasker pattern | FR-009 needs acknowledge-then-process with retries on every instance, including self-hosted ones with no Trigger.dev (US4, Hartmann & Vogel) | The Trigger.dev pattern's fallback without Trigger.dev runs inline in the request with no queue and no retry. `booking-audit` already sets the precedent of a feature task on the internal tasker |
| Schema changes without prior approval (5 models, 2 columns) | Messages, the inbound log and the reply token have to be stored; none fits an existing table | Storing messages in `Booking.metadata` cannot be filtered per viewer, cannot be deleted by age, and would be copied into webhooks and calendar events |
| Three new dependencies without prior approval | Raw MIME parsing (own mail server), HTML-to-text, and quoted-reply stripping are each error-prone to hand-write and are security-relevant inputs | `turndown` (already present) produces Markdown, not plain text; provider-supplied stripped text exists for only two of four inbound options and would make results differ per provider |
| Preparatory refactor of `confirmHandler` (multi-package change) | The task handler lives in `packages/features` and must not import `@calcom/trpc`; the handler's own comment asks for this conversion | Importing the tRPC handler from features breaks `architecture-circular-dependencies` rule 8; duplicating the confirm logic would break FR-021 (same result as the button) over time |
| First nullable "follow the host" boolean on `EventType` | FR-037: the event type setting follows the host setting until changed | A non-null default would stop following the host setting the moment the row is created |
