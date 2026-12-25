# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Every booking email gets one reply address per booking (`reply+<token>@<inbound domain>`) and the booking number in its subject. Replies arrive through one authenticated HTTP entry point per mail source (Postmark, Mailgun, SendGrid, the operator's own MTA), are acknowledged at once, and are processed by the existing Tasker. Processing matches the reply to a booking, recognises and verifies the sender, and then either saves a Conversation message and relays it by email, or carries out CANCEL / CONFIRM / DECLINE through the same code the links and buttons use today.

Technical approach:

- A new vertical slice `packages/features/booking-replies` holds all logic (parsing, matching, sender recognition, permissions, audience, relay, commands, notices) behind repositories and DI, with thin entry points in `apps/web` (API route, tRPC handlers, UI) and one hook in `packages/emails/templates/_base-email.ts`.
- Two pure decision modules carry the security rules and are the only places that decide them: `resolveReplyAction` (who may do what, FR-014) and `ConversationAudiencePolicy` (who sees and receives what, FR-025). Email relays and the Conversation panel both go through the audience policy.
- Commands reuse `handleCancelBooking` and the confirm logic (extracted from the tRPC handler into `packages/features` first, without behaviour change), called with the identity of the person who sent the reply.
- Sender verification uses only evidence produced by the configured mail source and requires alignment with the From domain. Where a source gives no trustworthy evidence the sender is unverified (fail closed).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the monorepo; POSIX `sh` for the operator delivery script

**Primary Dependencies**: Next.js App Router (`apps/web`), tRPC, Prisma, nodemailer (existing `BaseEmail`), React email templates in `packages/emails`, `@evyweb/ioctopus` DI (`@calcom/features/di/di`), existing Tasker (`packages/features/tasker`), Zod. New: `mailparser`, `html-to-text`, `tldts` (see research R-12; adding dependencies is an "ask first" item, decided here because nobody is available)

**Storage**: PostgreSQL through Prisma. Three new columns, four new tables, one enum value, one feature-flag seed (see [data-model.md](./data-model.md))

**Testing**: Vitest unit tests (`TZ=UTC yarn test`), Vitest integration tests for repositories and the inbound route, Playwright only for the two UI flows; `yarn type-check:ci --force` and `yarn biome check --write .` before each push

**Target Platform**: Self-hosted Cal.diy web app (Node server or Vercel) with PostgreSQL; inbound mail from Postmark, Mailgun, SendGrid Inbound Parse, or Postfix/Exim on the operator's host

**Project Type**: Web application in a Yarn/Turbo monorepo (existing structure, no new workspace)

**Performance Goals**: Inbound route answers in under 1 s without doing any booking work; 95% of replies relayed within 2 minutes of arrival (SC-003; the internal Tasker cron runs every minute); outgoing booking emails pay at most one extra indexed query each

**Constraints**: No secrets, tokens or message text in application logs or in the admin page; entry points reject everything without the route's credential; booking emails are byte-identical to today when the feature is off; no `as any`, `select` only in Prisma, Prisma only in repositories, `ErrorWithCode` outside tRPC routers, all UI strings in `packages/i18n/locales/en/common.json`

**Scale/Scope**: Up to tens of thousands of replies per day per instance; hard limits of 50 relayed messages per booking per day and 10,000 characters per message; inbound log retained 30 days; 7 user stories, 46 functional requirements, delivered as a sequence of about ten small PRs

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The gates below are taken from the repository's binding rules (`CLAUDE.md`, `agents/rules/`).

| Gate | Source | Status | How the design meets it |
|---|---|---|---|
| Vertical slice, feature boundaries | `architecture-vertical-slices`, `architecture-feature-boundaries` | PASS | All logic in `packages/features/booking-replies`; other slices are used through their existing entry points (`handleCancelBooking`, confirm service, audit producer, Tasker) |
| No circular dependencies; `packages/features` does not import `@calcom/trpc` or `apps/web` | `architecture-circular-dependencies`, `architecture-features-modules` | PASS after PR 1 | The confirm logic lives in `packages/trpc` today. PR 1 moves it to `packages/features/bookings` so the processor can call it. tRPC hooks and UI stay in `apps/web/modules` |
| Repository pattern, Prisma only in repositories, `select` only, no business logic in repositories | `data-repository-pattern`, `data-prefer-select-over-include`, `data-repository-methods` | PASS | Three new repositories plus additions to `BookingRepository`; services receive them by DI |
| DTOs at boundaries | `data-dto-boundaries` | PASS | `packages/lib/dto/BookingMessageDto.ts`, `InboundEmailLogDto.ts`; the viewer-scoped Conversation DTO is built by the audience policy, never from raw rows |
| DI with moduleLoader | `patterns-dependency-injection` | PASS | `packages/features/booking-replies/di/` with tokens, modules, containers |
| Conditionals at entry points | `patterns-factory-pattern` | PASS | `InboundProviderFactory` picks one adapter per route; adapters contain no cross-provider branches |
| Error handling | `quality-error-handling` | PASS | `ErrorWithCode` in services; `TRPCError` only in routers; the API route maps to HTTP codes |
| No breaking API changes | `api-no-breaking-changes` | PASS | No API v1/v2 changes. New tRPC procedures and one new route only. New columns have defaults |
| No O(n²) | `performance-avoid-quadratic` | PASS | Recipient sets are built with maps keyed by attendee id or lower-cased email; fan-out is bounded by seats per slot |
| Day.js usage | `performance-dayjs-usage` | PASS | Native `Date` and `date-fns` for UTC-day windows and retention |
| Tests, 80%+ on new code | `testing-coverage-requirements` | PASS | Decision tables are pure functions with exhaustive table tests; see Testing strategy |
| Permission checks in `page.tsx` | `CLAUDE.md` | PASS | The admin page checks the admin role in its own `page.tsx` as well as in the tRPC procedure |
| PR size under 500 lines / 10 files | `CLAUDE.md`, `quality-pr-creation` | PASS with sequencing | See "Delivery sequence" |
| "Ask first": schema changes, new dependencies, multi-package change | `CLAUDE.md` Boundaries | DECIDED | Nobody is available. The decisions are recorded in research R-12 and R-14 and listed under "Open points for the PRD authors" |

Post-design re-check (after Phase 1): no new violations. The one structural deviation is tracked in Complexity Tracking.

## Design rules that must survive into tasks and code

These follow from the spec and from what the code does today. Each one is a place where a simpler implementation would be wrong.

1. **The token identifies the booking, never the sender.** Everyone on a booking holds the same reply address. No right is granted because a reply reached the right address.
2. **Rights come from a verified From address only.** `verified` is computed by the provider adapter from evidence the mail source produced, and only when that evidence is aligned with the From domain (DKIM signing domain or SPF envelope domain, organisational-domain match). "SPF pass" alone proves nothing about the From line. Headers the author can write (`Authentication-Results`, `X-Spam-*`, `X-Mailgun-*`, `Received-SPF`) are used only under the per-provider rules in [contracts/inbound-http.md](./contracts/inbound-http.md); ambiguity means unverified.
3. **The From address is parsed with an address parser** (`nodemailer/lib/addressparser`), never with a pattern over the raw line. A From line without exactly one mailbox is ignored. Display names from mail are never used as the name of a person on the booking.
4. **One function decides permissions.** `resolveReplyAction(senderKind, verified, command)` returns `message`, `execute`, or `notice-to-claimed-person`. Nothing else may call the cancel or confirm services from a reply.
5. **Commands run as their sender.** Attendee CANCEL calls `handleCancelBooking` with `userId: -1`, `cancelledBy` set to the attendee's address on record, and no validation-skipping flags: the call the cancel link makes today. Host commands pass the booking owner's user id. On an event type with seats, an attendee CANCEL always carries that attendee's own `seatReferenceUid`; if it cannot be found the command fails closed. `allRemainingBookings` and `cancelSubsequentBookings` are never set.
6. **CONFIRM and DECLINE need three things at once**: sender is the booking owner, the reply is verified, and the booking is `PENDING` and not over. The reply layer checks the status itself, because the existing confirm logic only refuses bookings that are already accepted and would otherwise accept a cancelled or rejected one.
7. **Confirm and Decline links are rendered in one place** and only when the recipient is the booking owner, taken from the database, and the booking is `PENDING`. Relays and notices to anyone else are built from the attendee card, which cannot contain them.
8. **One policy decides visibility and reach.** `ConversationAudiencePolicy` produces the recipients of a message, the messages a viewer may read, how each sender is shown to that viewer, and the "In this conversation" line. Relay emails and the panel both use it. Each message stores the audience it was sent to; a later change of **Show attendees** never widens it.
9. **Messages for a seat viewer are filtered in the query**, not hidden after loading: host messages plus that attendee's own. Other attendees' rows never reach the DTO mapper.
10. **Addresses for outgoing mail come from the database**, never from the inbound message. This applies to relays, notices and above all to FR-019 notices.
11. **Nothing about a booking goes to an outside address.** The only email an outside address can receive is the fixed "no longer accepts replies" text, at most once per address per day, and never for a reply that matched a booking with the feature on.
12. **The HTTP answer does not depend on the content.** After the credential check the route returns the same 200 for matched, unmatched, duplicate and ignored deliveries.
13. **Secrets and tokens never reach logs or the admin page.** Reply tokens are redacted in the inbound log at write time. The admin API returns `configured: true/false` for each secret, never a value, a prefix or a length.
14. **Text from mail is always data.** Bodies, subjects and names are stored as plain text, rendered through React's escaping in the app and in email templates, and never passed to `dangerouslySetInnerHTML`, markdown rendering or i18n interpolation with escaping switched off. Header values built from them (From display name, Subject) are stripped of CR, LF and angle brackets first.
15. **Feature-off is silent.** With the flag off or no inbound domain, booking emails are unchanged, and authenticated deliveries are acknowledged, logged as ignored, and cause no email.

## Architecture

### Outgoing: reply address and booking number (FR-001 to FR-004, FR-041 to FR-043)

`BaseEmail.sendEmail()` is the single choke point for all email. It gains one step after `getNodeMailerPayload()`, applied on the normal path and on the `INTEGRATION_TEST_MODE` path so tests see the result:

- `BaseEmail` gets `protected getBookingReplyContext(): { bookingUid: string } | null`, returning `null` by default. `AttendeeScheduledEmail`, `OrganizerScheduledEmail` (the parents of every booking template, including the request reminder) and the four Cal Video recording/transcript templates override it with `this.calEvent.uid`.
- `BookingReplyEmailDecorator.decorate(payload, context)` asks `BookingRepliesSettingsService.resolveForBookingUid(uid)`. That is one repository query for the booking id, its token, `fromReschedule`, the owner's `allowBookingReplies` and the event type's `bookingRepliesEnabled`, plus the cached global flag and the inbound domain. When the feature is off for any reason the payload is returned untouched.
- When on: `replyTo` is replaced by the booking's reply address, ` [#<booking id>]` is appended to the subject, and `messageId` is set to `<br.<booking id>.<random>@<inbound domain>>` for reference matching. `from` is not touched.
- `BookingReplyTokenService.getOrCreate(bookingId)` creates the token lazily (FR-003). If the booking has no token and was created by a reschedule, the predecessor's token and messages move to it in one transaction, so every email of a rescheduled booking keeps the same address (US1 scenario 2). Concurrent creation is settled by the unique index.
- A failure in decoration is logged without the token and the email goes out undecorated. Booking emails must never be blocked by this feature.

### Incoming: entry points and ingestion (FR-035 to FR-040)

`apps/web/app/api/booking-replies/inbound/[provider]/route.ts` accepts `postmark`, `mailgun`, `sendgrid` and `direct`; anything else is 404. The route is thin and calls `InboundEmailIngestService`:

1. `InboundProviderFactory.get(provider)` returns the adapter.
2. `adapter.authenticate(request, rawBody)`. Each adapter reads its own secret from `bookingRepliesConfig`. A missing secret, or one shorter than 32 characters, rejects every request. Comparison is constant-time over SHA-256 digests. Failure: `401` with a fixed body, an application log line without the credential, IP rate limit, and no database write (FR-036, US7 scenarios 4 and 5). The route never looks at `BOOKING_REPLIES_PROVIDER`, so every configured route stays live (FR-037).
3. `adapter.parse()` returns a `NormalizedInboundEmail` including `SenderAuthEvidence`.
4. One transaction inserts the `InboundEmailLog` row (status `QUEUED`, unique `dedupeKey`) and its `InboundEmailPayload`. A duplicate key means a provider retry: the route makes sure the task exists and returns 200 (FR-038).
5. `tasker.create("processBookingReply", { inboundEmailLogId }, { referenceUid: logId })`, then `200`.

Task payloads carry only the log id. Message text lives in `InboundEmailPayload`, which the log repository and the admin API cannot select.

### Processing (Tasker task `processBookingReply`)

`packages/features/tasker/tasks/processBookingReply.ts` is a thin wrapper around `InboundEmailProcessorService.process(logId)`, in this fixed order:

1. **Feature and loop checks**: global flag and inbound domain; sender is the instance's own `EMAIL_FROM` or an address at the inbound domain → ignored.
2. **Automatic mail** (`isAutomaticReply`, FR-030) → ignored, nothing sent.
3. **Match** (`BookingReplyMatcher`, FR-005/FR-006): token in the envelope recipient, then in To/Cc; else `[#n]` in the subject; else `In-Reply-To`/`References` with our `br.<id>.` pattern. Matches by number or reference follow the reschedule chain to the live booking and stand only if step 4 finds a verified host or attendee.
4. **Recognise the sender** (`SenderRecognitionService`, FR-007/FR-008): owner's account email or verified secondary email → host; else attendee record by email, case-insensitive (seat attendee if it has a seat, guest if listed in the booking's guests, else attendee); else outside. Host wins over attendee. Not verified → effective kind `OUTSIDE`, with the claimed person kept for FR-019.
5. **Unmatched, or Booking Replies off for the booking's host or event type** → `ReplyNoticeService.sendNoLongerAccepts(from)`, throttled; log status `IGNORED`; nothing saved.
6. **Read** (`extractReplyText`, `parseCommand`, FR-011/FR-012): text above the quoted history and signature, HTML converted to text, cut at 10,000 characters, attachments counted and dropped. Empty text and no attachment → ignored.
7. **Decide** with `resolveReplyAction`:
   - `message` → save and relay (step 8).
   - `execute` → `ReplyCommandService` (step 9).
   - `notice-to-claimed-person` (FR-019) → save as an outside message for the host, and send the claimed person, at the address on record, a notice with the links their own emails carry for that action.
8. **Save and relay**: `ConversationService.addMessage` stores the message with the audience from the policy. `ConversationRelayService` claims one of the day's 50 relay slots under a row lock on the booking (FR-031) and sends one `BookingReplyRelayEmail` per recipient.
9. **Command**: check state (FR-032), mark the message `EXECUTING`, call the cancel or confirm service as the sender, store the result on the message, queue the audit entry with source `EMAIL_REPLY` (FR-020). A failure sends the sender a notice that says why. A retried task that finds `EXECUTING` reads the booking's state before doing anything again.
10. Set the log status (`PROCESSED`, `IGNORED`, `FAILED`) and delete the payload row, except on `FAILED`, where it stays until the 30-day clean-up.

### Conversation in the product (FR-021, FR-028, FR-029)

- Bookings list: a Conversation section in `BookingDetailsSheet`, read through `viewer.bookings.getConversation`, with a compose box for the booking owner (`viewer.bookings.sendConversationMessage`). Access uses the existing `BookingAccessService`; posting is limited to the booking owner.
- Booking page: a read-only Conversation in `bookings-single-view`, read through `publicViewer.getBookingConversation({ bookingUid, seatReferenceUid? })`. The server works out the viewer (signed-in owner, identified seat attendee, or holder of the booking link) and applies the audience policy. Attendees write by email only.
- Both go through `ConversationService.getForViewer`, which returns a `ConversationViewDto` already filtered and redacted.

### Settings and administration (FR-042 to FR-045)

- `User.allowBookingReplies` in Settings → General through the existing `viewer.me.updateProfile`.
- `EventType.bookingRepliesEnabled` in the Advanced tab through the existing event-type update. The switch is disabled, with an explanation, while the host's setting is off. Managed event types propagate the field like other advanced settings.
- `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx` checks the admin role itself and renders provider, domain, per-route `configured` flags, setup instructions and the last 50 log entries from `viewer.admin.getBookingRepliesOverview` (`authedAdminProcedure`).
- `apps/web/app/api/cron/booking-replies-cleanup/route.ts` deletes log rows and throttle rows older than 30 days, following the existing cron routes (`CRON_API_KEY` / `CRON_SECRET`), with an entry in `apps/web/vercel.json`.
- `deploy/booking-replies/` ships `cal-inbound-pipe.sh` and a README with Postfix and Exim configuration (FR-039).

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-replies/
├── plan.md              # This file
├── research.md          # Phase 0: decisions and code findings
├── data-model.md        # Phase 1: schema changes and entities
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── inbound-http.md        # Entry points, credentials, verification evidence
│   ├── reply-processing.md    # Matching, sender, permission and audience tables
│   ├── outbound-email.md      # Decoration, relay email, notices
│   ├── trpc-api.md            # Conversation and admin procedures, DTOs
│   └── configuration.md       # Environment variables, flag, operator script
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # columns, models, enums (data-model.md)
└── migrations/<ts>_booking_replies/                # schema migration
└── migrations/<ts>_seed_booking_replies_feature/   # flag seed, disabled

packages/features/booking-replies/
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
├── lib/
│   ├── bookingRepliesConfig.ts                     # reads env; the only reader of the secrets
│   ├── replyAddress.ts                             # build and parse reply+<token>@domain
│   ├── replyToken.ts                               # 128-bit random, lower-case base32
│   ├── messageIds.ts                               # build and parse <br.<id>.<rand>@domain>
│   ├── parsing/
│   │   ├── extractReplyText.ts
│   │   ├── parseCommand.ts
│   │   ├── isAutomaticReply.ts
│   │   └── parseSubjectBookingNumber.ts
│   ├── auth/
│   │   ├── domainAlignment.ts                      # organisational-domain match (tldts)
│   │   └── parseAuthenticationResults.ts           # RFC 8601, direct route only
│   ├── policy/
│   │   ├── resolveReplyAction.ts                   # FR-014 table
│   │   └── ConversationAudiencePolicy.ts           # FR-022 to FR-027
│   └── providers/
│       ├── types.ts                                # NormalizedInboundEmail, SenderAuthEvidence
│       ├── InboundProviderFactory.ts
│       ├── PostmarkInboundAdapter.ts
│       ├── MailgunInboundAdapter.ts
│       ├── SendgridInboundAdapter.ts
│       └── DirectInboundAdapter.ts
├── repositories/
│   ├── PrismaBookingMessageRepository.ts
│   ├── PrismaInboundEmailLogRepository.ts
│   └── PrismaBookingReplyNoticeRepository.ts
├── services/
│   ├── BookingRepliesSettingsService.ts
│   ├── BookingReplyTokenService.ts
│   ├── BookingReplyEmailDecorator.ts
│   ├── InboundEmailIngestService.ts
│   ├── InboundEmailProcessorService.ts
│   ├── BookingReplyMatcher.ts
│   ├── SenderRecognitionService.ts
│   ├── ConversationService.ts
│   ├── ConversationRelayService.ts
│   ├── ReplyCommandService.ts
│   ├── ReplyNoticeService.ts
│   └── InboundEmailLogService.ts
└── **/__tests__/                                   # unit tests and mail fixtures

packages/features/bookings/
├── lib/confirmBooking.ts                           # PR 1: body of confirm.handler.ts, moved
└── repositories/BookingRepository.ts               # reply-context and participant queries

packages/features/booking-audit/lib/types/actionSource.ts   # + EMAIL_REPLY
packages/features/flags/config.ts                           # + "booking-replies"
packages/features/tasker/{tasker.ts,tasks/index.ts,tasks/processBookingReply.ts}

packages/lib/dto/{BookingMessageDto.ts,InboundEmailLogDto.ts}

packages/emails/
├── templates/_base-email.ts                        # decoration hook
├── templates/{attendee,organizer}-scheduled-email.ts and 4 daily-video templates  # context override
├── templates/booking-reply-relay-email.ts
├── templates/booking-reply-notice-email.ts
├── src/templates/{BookingReplyRelayEmail,BookingReplyNoticeEmail}.tsx
└── lib/getConfirmDeclineLinks.ts                   # shared with OrganizerRequestEmail.tsx

packages/trpc/server/routers/
├── viewer/bookings/{getConversation,sendConversationMessage}.{handler,schema}.ts
├── viewer/bookings/confirm.handler.ts              # thin wrapper after PR 1
├── viewer/admin/getBookingRepliesOverview.{handler,schema}.ts
└── publicViewer/getBookingConversation.{handler,schema}.ts

apps/web/
├── app/api/booking-replies/inbound/[provider]/route.ts
├── app/api/cron/booking-replies-cleanup/route.ts
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx
├── modules/bookings/components/conversation/       # panel, message list, compose box, hooks
├── modules/bookings/components/BookingDetailsSheet.tsx
├── modules/bookings/views/bookings-single-view.tsx
├── modules/settings/my-account/general-view.tsx
├── modules/settings/admin/booking-replies-view.tsx
├── modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx
└── vercel.json

packages/i18n/locales/en/common.json                # all new strings
deploy/booking-replies/{cal-inbound-pipe.sh,README.md}
.env.example, turbo.json                            # new environment variables
```

**Structure Decision**: Existing monorepo layout, one new feature slice (`packages/features/booking-replies`) with thin entry points in `apps/web`, `packages/trpc` and `packages/emails`. No new workspace package. Web-only code (tRPC hooks, components) stays in `apps/web/modules`, as `agents/rules/architecture-features-modules.md` requires.

## Testing strategy

| Area | Kind | What it must prove |
|---|---|---|
| `resolveReplyAction` | Unit, full table | Every cell of FR-014 for 5 sender kinds × verified/unverified × 3 commands + message. No path reaches CONFIRM or DECLINE unless the sender is the verified host (SC-005) |
| `ConversationAudiencePolicy` | Unit, matrix | Plain, seated with Show attendees off and on, hidden organizer email, outside sender, removed attendee, setting changed after sending. For each viewer: readable messages, shown names and addresses, recipients, "In this conversation" text (SC-007) |
| Provider adapters | Unit with recorded fixtures | Authentication accepts only the right credential and rejects a missing or short secret. Evidence: aligned DKIM passes; SPF pass with a foreign envelope domain does not; an author-written `Authentication-Results`, `X-Spam-Tests` or `X-Mailgun-*` header does not; duplicate evidence headers do not |
| Inbound route | Integration | No credential → 401 and no rows (SC-006). Valid → one log row, one task. Same delivery twice → one row. Response identical for matched and unmatched |
| `extractReplyText`, `parseCommand`, `isAutomaticReply` | Unit with a fixture corpus | Gmail, Outlook, Apple Mail, mobile clients, several languages; HTML-only; keyword only as the exact first word; quoted lines never yield a command |
| `ReplyCommandService` | Unit with the cancel and confirm services mocked, plus integration with `bookingScenario` | The arguments match those of the link or button for the same person (SC-008): attendee cancel, seat cancel with the right `seatReferenceUid`, host cancel, reason rules, disabled cancelling, hold-payment fee, non-pending CONFIRM refused before the service is called |
| Processor | Unit, scenario per acceptance scenario | Matching order, fallback only for verified participants, FR-019 notice goes to the address on record, unmatched notice once per day, relay limit, retry idempotency |
| Email decoration | Unit on `BaseEmail` | Off → payload deep-equals today's. On → reply address, subject suffix, unchanged `from`; same address across email types and after a reschedule |
| Templates | Unit (render) | Markup in a message body and in a sender name comes out escaped; the relay to an attendee contains no Confirm/Decline link and, with hidden organizer email, no host address |
| tRPC | Unit | `getConversation` refuses users without booking access; `sendConversationMessage` refuses non-owners; the public query returns nothing for a seated event without seat reference; admin overview refuses non-admins and returns no secret |
| UI | Playwright, two flows | Host sends a message from the panel; admin page loads for an admin and is refused for a user |

## Delivery sequence

Each step is one PR within the size limits; later steps depend on earlier ones. The feature flag stays off until the last step is merged.

1. `refactor(bookings)`: move the confirm logic from `packages/trpc/.../confirm.handler.ts` to `packages/features/bookings/lib/confirmBooking.ts`; the handler becomes a wrapper that maps errors to `TRPCError` with the same codes and messages. No behaviour change.
2. `feat(prisma)`: columns, tables, enums, `EMAIL_REPLY` audit source, flag seed, `AppFlags`.
3. `feat(booking-replies)`: pure library (token, address, message ids, parsing, alignment, both policies) with tests.
4. `feat(booking-replies)`: settings and token services, repositories, email decoration in `BaseEmail`.
5. `feat(booking-replies)`: provider adapters, inbound route, ingestion, inbound log, env variables.
6. `feat(booking-replies)`: processor task, matching, sender recognition, messages, relay email.
7. `feat(booking-replies)`: commands, notices, audit entries.
8. `feat(bookings)`: Conversation panel in the Bookings list and on the booking page, tRPC procedures.
9. `feat(settings)`: host and event-type switches.
10. `feat(admin)`: admin page, clean-up cron, operator script and README.

## Open points for the PRD authors

Nobody was available. These were decided as stated in [research.md](./research.md) and should be confirmed before the beta:

- **Custom reply-to (R-05)**: with Booking Replies on, the booking's reply address replaces the event type's custom reply-to address and the list of other attendees that Reply-To carries today. Hosts who rely on the custom address must switch Booking Replies off for that event type.
- **Platform bookings (R-05)**: bookings of platform-managed users get no reply address.
- **Provider evidence (R-03)**: Postmark and Mailgun expose authentication results only as headers. Their adapters verify under narrow rules that must be confirmed against live mail before the beta; until then they report every sender as unverified, which turns commands into one-click notices (FR-019) and sends messages to the host only.
- **Booking history (R-09)**: commands by reply are written through the existing booking-audit pipeline, which records only where the `booking-audit` feature is enabled. The Conversation line is always written.
- **Workflow triggers (R-09)**: this repository no longer contains workflows, so FR-020 covers emails, calendar updates, webhooks, refunds and fees.
- **Schema changes and three new dependencies (R-12, R-14)**: both are "ask first" items in `CLAUDE.md`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Total change far above 500 lines / 10 files | 46 requirements across mail, booking actions, UI and administration | Delivered as ten sequential PRs behind a flag that stays off; no single PR exceeds the limits |
| `packages/emails/templates/_base-email.ts` calls into `packages/features/booking-replies` | Every booking email, present and future, must carry the reply address (FR-001); `sendEmail()` is the only place all of them pass | Editing each of about 25 templates repeats the logic and lets a new template miss it. `_base-email.ts` already imports `@calcom/features/flags` |
| Moving the confirm logic out of `packages/trpc` (PR 1) | The processor runs in `packages/features`, which may not import `@calcom/trpc` | Calling the handler from `apps/web` would put command execution outside the Tasker, without retries, and duplicate the entry point |
