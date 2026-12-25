# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Every booking email gets one reply address per booking (`reply+<token>@<reply domain>`) and a booking number in its subject. Replies arrive through one of four authenticated HTTP paths (Postmark, Mailgun, SendGrid, or a hand-off script on the operator's own mail server), are stored and acknowledged at once, and are processed by the existing background tasker. An ordinary reply becomes a message in the booking's Conversation and is relayed, one email per recipient, to the people the sender is allowed to reach. A reply that starts with CANCEL, CONFIRM or DECLINE runs the same code as the matching email button, with the sender's own permissions, and only when the mail path reports that the message really came from the domain of its From address; otherwise the real person gets a one-click notice.

Technical approach: a new vertical slice `packages/features/booking-replies` (repositories, services, pure parsing and policy functions, DI modules), one hook in `BaseEmail` for outgoing mail, three new email templates, one dynamic inbound route and one clean-up cron route in `apps/web`, four tRPC procedures, a Conversation section in the booking details sheet and on the booking page, two settings toggles and an admin page. Details and the reasons for each choice are in [research.md](./research.md).

Nobody was available for questions. All choices were made by the planner and are recorded in [research.md](./research.md); those that the repository lists under "ask first" are marked **Review** there.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repository; React 18 with Next.js App Router in `apps/web`

**Primary Dependencies**: Next.js, tRPC, Prisma, nodemailer (existing email sending), `@evyweb/ioctopus` (DI), Zod, the internal tasker in `packages/features/tasker`. New: `postal-mime` (MIME parsing for the own-mail-server path) and `html-to-text` (HTML-only replies), both in `packages/features` (research D6)

**Storage**: PostgreSQL through Prisma. Five new tables, two new columns, one enum value, one feature-flag row ([data-model.md](./data-model.md))

**Testing**: Vitest (`TZ=UTC yarn test`) for unit and route tests; Playwright only for one happy-path check of the Conversation section, run when the PR gets the `ready-for-e2e` label

**Target Platform**: The Cal.diy web app (`apps/web`) on Node, serverless or self-hosted; cron by `apps/web/vercel.json` or the operator's scheduler

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: Inbound request answered within 10 seconds (FR-039), normally well under one; 95% of replies relayed within 2 minutes of arrival (SC-002), bounded by the tasker's one-minute tick; no extra database call on outgoing booking emails when no reply domain is set (SC-010), one indexed lookup otherwise

**Constraints**: `packages/features` must not import `@calcom/trpc`; no Prisma outside repositories; `select` only; no message text, reply address or credential in application logs or task payloads (FR-042); mandatory limits must hold without an external rate-limit service; request bodies capped at 10 MB

**Scale/Scope**: 43 functional requirements, 9 user stories. About 45 new source files and 20 changed ones, delivered as 12 PRs. Relay work per message is linear in the number of people on the booking (a 20-seat slot is 20 emails); recipient planning uses maps keyed by email, no nested scans

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below are taken from the repository's own binding rules (`CLAUDE.md` and `agents/rules/`).

| Gate | Rule source | Before research | After design |
|---|---|---|---|
| Vertical slice: feature code lives in `packages/features/booking-replies` | `architecture-vertical-slices` | Pass | Pass |
| No `@calcom/trpc` import from `packages/features`; no `apps/web` import from `packages/trpc` | `architecture-circular-dependencies` | At risk: confirm/decline live in `packages/trpc` | Pass: port defined in the feature, implemented and registered in `apps/web` (research D10) |
| tRPC hooks and web UI in `apps/web/modules` | `architecture-features-modules` | Pass | Pass |
| Database access only in repositories; services get them through DI modules and containers | `data-repository-pattern`, `patterns-dependency-injection` | Pass | Pass |
| `select`, never `include`; `credential.key` never read | `data-prefer-select-over-include` | Pass | Pass: no credential table is read |
| DTOs at boundaries, in `packages/lib/dto`, string-literal unions | `data-dto-boundaries` | Pass | Pass ([contracts/trpc.md](./contracts/trpc.md)) |
| `ErrorWithCode` in services, `TRPCError` only in routers | `quality-error-handling` | Pass | Pass |
| No breaking API change | `api-no-breaking-changes` | Pass | Pass: API v1 and v2 untouched; tRPC inputs gain optional fields only |
| No O(n²) in backend code | `performance-avoid-quadratic` | Pass | Pass: relay plan and sender recognition use maps |
| Permission checks in `page.tsx`, not `layout.tsx` | `CLAUDE.md` | Pass | Pass: the admin page checks the role itself and its data uses `authedAdminProcedure` |
| UI strings in `packages/i18n/locales/en/common.json` | `CLAUDE.md` | Pass | Pass |
| Tests for new code, 80%+ | `testing-coverage-requirements` | Pass | Pass: see Test plan |
| PRs under 500 lines and 10 code files | PR size guidelines | At risk: large feature | Pass: 12 PRs (below) |
| Ask first: schema changes, new dependencies, changes across packages | `CLAUDE.md` boundaries | Open | Decided without a maintainer, recorded as **Review** items in research D6, D11, D13, D18. See Complexity Tracking |

No gate fails. The one open item is a process rule (prior consent) that could not be met because nobody was available; it is tracked below and must be settled in PR review.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-replies/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── inbound-http.md
│   ├── trpc.md
│   ├── email.md
│   └── configuration.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # new models, enums, columns (data-model.md)
├── zod-utils.ts                                   # bookingRepliesEnabled in managed event type props
└── migrations/
    ├── <ts>_add_booking_reply_settings/           # User + EventType columns
    ├── <ts>_add_booking_replies_tables/           # five tables, enums, BookingAuditSource value
    └── <ts>_seed_booking_replies_feature/         # Feature row, disabled

packages/features/booking-replies/
├── di/
│   ├── tokens.ts
│   ├── *.module.ts                                # one per repository and service
│   ├── BookingReplyAddressService.container.ts
│   ├── InboundEmailIngestService.container.ts
│   ├── InboundEmailProcessorService.container.ts
│   ├── BookingConversationService.container.ts
│   └── BookingRepliesAdminService.container.ts
├── repositories/
│   ├── PrismaBookingReplyAddressRepository.ts
│   ├── PrismaBookingMessageRepository.ts          # messages, recipients, relay count with advisory lock
│   ├── PrismaInboundEmailRepository.ts            # log, payload, claim, notice count, clean-up, stats
│   └── PrismaBookingReplyContextRepository.ts     # booking + owner + attendees + seats + settings, by token / id / uid
├── services/
│   ├── BookingReplyAddressService.ts              # applies? get or create token, build address and Message-ID
│   ├── InboundEmailIngestService.ts               # dedupe, store, enqueue
│   ├── InboundEmailProcessorService.ts            # the pipeline below
│   ├── BookingReplyCommandService.ts              # CANCEL / CONFIRM / DECLINE, audit entry
│   ├── BookingMessageRelayService.ts              # relay plan → emails, limit, recipient rows
│   ├── BookingReplyNoticeService.ts               # notices and their limit
│   ├── BookingConversationService.ts              # list for host, list for booking page, send from panel
│   └── BookingRepliesAdminService.ts              # overview for the admin page
├── lib/
│   ├── config.ts                                  # reads BOOKING_REPLY_* once; "configured" tests
│   ├── replyAddress.ts                            # build / parse address, token generation
│   ├── messageId.ts                               # build / verify signed Message-ID
│   ├── extractReplyText.ts
│   ├── parseReplyCommand.ts
│   ├── detectAutomaticMail.ts
│   ├── recognizeSender.ts
│   ├── computeRelayPlan.ts                        # recipients and what each may be shown
│   ├── buildInConversationLine.ts
│   ├── ports/BookingRequestDecisionPort.ts        # interface + registry
│   ├── inbound/
│   │   ├── InboundAdapter.ts                      # interface: authenticate, normalize
│   │   ├── getInboundAdapter.ts                   # factory by provider
│   │   ├── PostmarkInboundAdapter.ts
│   │   ├── MailgunInboundAdapter.ts
│   │   ├── SendgridInboundAdapter.ts
│   │   ├── SmtpInboundAdapter.ts
│   │   ├── parseAuthenticationResults.ts
│   │   └── verifyCredential.ts                    # constant-time Basic and HMAC checks
│   └── types.ts
└── **/__tests__/*.test.ts

packages/features/tasker/
├── tasker.ts                                      # processInboundEmail payload type
└── tasks/{index.ts, processInboundEmail.ts}

packages/features/booking-audit/lib/
├── types/actionSource.ts                          # EMAIL_REPLY
└── dto/types.ts                                   # emailReplyFrom in context

packages/features/bookings/services/BookingAccessService.ts   # replace permission stub (prerequisite PR)
packages/features/flags/config.ts                             # "booking-replies"

packages/emails/
├── templates/_base-email.ts                       # getBookingReplyTarget hook, apply reply address
├── templates/{attendee-scheduled-email.ts, organizer-scheduled-email.ts, *-daily-video-download-*.ts}  # override hook
├── templates/booking-message-relay-email.ts
├── templates/booking-reply-command-notice-email.ts
├── templates/booking-reply-closed-notice-email.ts
├── src/templates/{BookingMessageRelayEmail.tsx, BookingReplyCommandNoticeEmail.tsx, BookingReplyClosedNoticeEmail.tsx, index.ts}
└── email-manager.ts                               # sendBookingMessageRelayEmail, sendBookingReply*NoticeEmail

packages/lib/dto/BookingConversationDto.ts
packages/i18n/locales/en/common.json

packages/trpc/server/routers/
├── viewer/bookings/{getConversation,sendMessage}.{schema,handler}.ts, _router.tsx
├── publicViewer/bookingConversation.{schema,handler}.ts, _router.tsx
├── viewer/admin/bookingReplies/{_router.ts, overview.handler.ts}, ../_router.ts
├── viewer/me/{updateProfile.schema.ts, get.handler.ts}
└── viewer/eventTypes/types.ts

apps/web/
├── app/api/booking-replies/inbound/[provider]/route.ts
├── app/api/cron/booking-replies-cleanup/route.ts
├── app/api/tasks/cron/route.ts                    # imports the port registration
├── lib/booking-replies/registerBookingRequestDecisionPort.ts
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx
├── app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx   # nav entry
├── modules/settings/admin/booking-replies-view.tsx
├── modules/settings/my-account/general-view.tsx   # host toggle
├── modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx   # event type toggle
├── modules/bookings/components/conversation/{ConversationMessageList.tsx, BookingConversationSection.tsx, BookingConversationPublic.tsx}
├── modules/bookings/components/BookingDetailsSheet.tsx                 # mount the section
├── modules/bookings/views/bookings-single-view.tsx                     # mount the public list
└── vercel.json                                    # clean-up schedule

packages/platform/atoms/event-types/hooks/useEventTypeForm.ts   # form default for the toggle
packages/features/eventtypes/{lib/types.ts, lib/defaultEvents.ts, repositories/eventTypeRepository.ts}
packages/features/users/repositories/UserRepository.ts          # session user select
packages/lib/test/builder.ts                                    # fixtures

deploy/booking-replies/{cal-reply-handoff.sh, README.md}
.env.example, turbo.json, packages/types/environment.d.ts
```

**Structure Decision**: The repository's existing layout is used as is: a vertical slice under `packages/features/booking-replies` for all rules and data access; `packages/emails` for templates; thin entry points in `apps/web` (routes, pages, React components) and `packages/trpc` (procedures). No new package or app is introduced.

## How a reply is processed

`InboundEmailProcessorService.process(inboundEmailId)`, called from the tasker task. Each step names the requirement it serves.

1. Claim the `InboundEmail` row; stop if it is not `QUEUED` or is locked (FR-032).
2. Automatic mail or our own header → `IGNORED`, no notice (FR-028, research D16).
3. Find the booking: reply address in any recipient field, else booking number in the subject, else our Message-ID in `In-Reply-To` / `References` (FR-005, D5).
4. Recognise the sender from the single From address (FR-007, D8) and read the sender check result from the stored `authResults` (FR-017).
5. Match was by booking number or answered email and the sender is an outside address or not verified → treat as no booking (FR-006).
6. No booking, or Booking Replies is off for its host or event type → closed notice within the limit, `IGNORED` (FR-030, FR-031, FR-034).
7. Extract the new text; convert HTML-only mail; count attachments; cut at 10,000 characters. Empty → `IGNORED` (FR-008, FR-010).
8. Parse the first word (FR-009):
   - **Command, sender allowed, check passed** → set `commandStartedAt`, run it through `BookingReplyCommandService` (D9, D10), write a `COMMAND` entry with the outcome, queue the audit entry (FR-018). On a failed outcome send the command notice (FR-029).
   - **Command, sender recognised and allowed, check not passed** → `COMMAND` entry `SENDER_NOT_VERIFIED`, command notice to the address on record, no relay (FR-017).
   - **Command, sender not allowed** (attendee CONFIRM or DECLINE, any command from an outside address) → save as `MESSAGE`, relay under the sender's rules, command notice without anyone else's buttons (FR-013, FR-016, FR-029).
   - **Near miss of a keyword** → save as `MESSAGE`, relay, typo notice (FR-029).
   - **Anything else** → save as `MESSAGE`, relay.
9. Relay: `computeRelayPlan` → recipient rows → within the 50-per-day limit send one email per recipient; over it, mark `LIMIT_REACHED` and send none (FR-020 to FR-025, FR-028).
10. Set `PROCESSED`, delete the payload row.
11. On an unexpected error: schedule the next attempt after 1, 5 or 15 minutes, or set `FAILED` after the third retry (FR-039).

## Delivery sequence

Each PR stays within the repository's size limits and can be merged on its own. Nothing is user-visible until the flag and the reply domain are set.

| PR | Content | Requirements |
|---|---|---|
| 0 | `fix(bookings)`: replace the always-true permission stub in `BookingAccessService` with a membership-role check; tests | prerequisite for FR-026 (research R1) |
| 1 | `feat(booking-replies)`: host and event type settings: two columns, migrations, form plumbing, toggles, i18n | FR-033 |
| 2 | Schema for the five tables, enums, flag seed, `AppFlags`, env variable declarations, `lib/config.ts` | FR-038, data model |
| 3 | Reply address: token, address and Message-ID helpers, address repository and service, `BaseEmail` hook and overrides, tests that emails are unchanged without a domain | FR-001 to FR-004, FR-034, SC-010 |
| 4 | Pure reading functions: `extractReplyText`, `parseReplyCommand`, `detectAutomaticMail`, `recognizeSender`, `parseAuthenticationResults`, with tests | FR-007 to FR-010, FR-028 |
| 5 | Inbound intake: adapters for Postmark and the own-server path, credential checks, ingest service, route, tasker task skeleton, hand-off script and its instructions | FR-032, FR-035 to FR-037, FR-039 |
| 6 | Mailgun and SendGrid adapters | FR-035, FR-037 |
| 7 | Messages and relay: `computeRelayPlan`, in-conversation line, message repository, relay service, relay email template, processor steps 1 to 7, 9 to 11 | FR-005, FR-006, FR-011, FR-019 to FR-025, FR-028 |
| 8 | Notices: two templates, notice service and limit, processor step 6 and the notice parts of step 8 | FR-029 to FR-031 |
| 9 | Commands: command service, decision port and its registration, audit source and context, processor step 8 | FR-012 to FR-018 |
| 10 | Conversation in the app: DTOs, three tRPC procedures, section in the details sheet, list on the booking page | FR-019, FR-026, FR-027 |
| 11 | Operations: admin overview procedure and page, nav entry, clean-up cron route and schedule, 30-day counts | FR-040, FR-041, FR-043 |

PRs 1, 2 and 4 have no dependencies on each other. PR 3 needs 1 and 2. PR 5 needs 2 and 4. PRs 7 to 9 follow in order. PR 10 needs 0 and 7. PR 11 needs 5.

## Test plan

| Area | Kind | What is asserted |
|---|---|---|
| `extractReplyText` | unit, table of fixtures | new text only for Gmail, Outlook, Apple Mail and plain `>` quoting; signature removed; empty result; 10,000-character cut |
| `parseReplyCommand` | unit | three keywords in any case; reason is the rest of the first line; "Please cancel" is a message; every distance-1 typo; no other interpretation |
| `recognizeSender` | unit | owner email, `userPrimaryEmail`, verified secondary email → host; unverified secondary → outside; attendee and guest; host wins over attendee; case ignored; two From addresses → outside |
| Sender check | unit per adapter | each row of the table in research D8; duplicated result header → not verified; missing → not verified; wrong authserv-id → not verified |
| Credentials | unit + route | correct, wrong, missing, not configured, short secret, stale timestamp → 401 with no row stored |
| Ingest | unit | repeat delivery → one row, one task; feature off → nothing stored |
| `computeRelayPlan` | unit | every row of the table in research D12; sender never a recipient; removed attendee not a recipient; duplicates merged |
| In-conversation line | unit | every row of the table in `contracts/email.md`; never an address; hidden people only counted |
| Relay service | unit with fake repositories | one email per recipient, single To, no Cc/Bcc; 51st message saved and not relayed; retry sends only unsent recipients |
| Notice service | unit | sixth notice in 24 hours dropped; none for automatic mail; host notice has Confirm/Decline only while pending; attendee and outside notices never do; outside and closed notices contain no booking data |
| Command service | unit with `handleCancelBooking` and the port mocked | exact inputs per sender type (research D9); attendee never gets `userId`; seat attendee gets their `seatReferenceUid`; confirm and decline only for `booking.userId`; handler errors mapped to outcomes; not run twice when `commandStartedAt` is set |
| Processor | unit, scenario per branch of step 8 and of steps 2, 5, 6 | status, entries, relays and notices for each acceptance scenario of User Stories 1 to 3, 6 and 7 |
| `BaseEmail` | unit in `packages/emails` | Reply-To, subject suffix and Message-ID set when the feature applies; payload deep-equal to today's when no domain, flag off, host off or event type off |
| Relay and notice templates | unit | header values never contain inbound text; CR/LF in a name on record cannot add a header; text is escaped in HTML |
| tRPC | handler tests | `getConversation` forbidden without booking access; `sendMessage` forbidden for anyone but the owner; public query returns nothing for a seated booking without a valid seat, never an email address, never an outside entry |
| Admin | handler + page test | non-admin refused; output has no credential; tokens shortened |
| Clean-up | route test | auth; rows older than 30 days deleted, messages kept |
| End to end | Playwright, one spec, on request | host sends from the panel; message appears in the sheet and on the attendee's booking page |

Manual validation: [quickstart.md](./quickstart.md), including the forged-header checks that must pass on a hosted path before commands are relied on there.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| "Ask first" items decided without a maintainer: schema changes (five tables, two columns, one enum value), two new dependencies, changes across packages | The feature cannot store a Conversation, settings or an inbound log without schema changes, and the own-mail-server path needs a MIME parser. Nobody was available to ask. | Storing settings in existing JSON metadata and messages in `Booking.metadata` would avoid migrations but give no indexes, no retention job and no uniqueness for repeat deliveries. Each item is a **Review** entry in research and is isolated in its own PR (1, 2, 5) so it can be discussed or changed there. |
| Tightening `BookingAccessService` (PR 0) changes behaviour outside this feature | FR-026 ties Conversation access to booking-details access, which today is open to any signed-in user for team event types (research F6). | Leaving it would publish every team booking's messages and outside senders' addresses to any signed-in user who knows a booking uid. A feature-local check would diverge from "exactly the people who can open the details"; it is kept as the fallback if PR 0 is declined (research R1). |
| A registry for the confirm/decline port, filled in by `apps/web` | `confirmHandler` is in `packages/trpc`, which `packages/features` may not import, and the tasker's handler map is in `packages/features` (research D10). | Importing the handler directly breaks the dependency rule and its lint check. Moving the 487-line handler first is a separate refactor larger than one PR. |
