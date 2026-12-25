# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

## Summary

Every booking email gets a reply address personal to its recipient. A reply arrives through one of four authenticated routes, is stored and acknowledged, and is then processed in the background. It becomes either a message, relayed to the others on the booking, or a CANCEL, CONFIRM or DECLINE carried out with the sender's own rights.

The new code is a vertical slice, `packages/features/booking-replies`. It connects to existing code in four places: one hook in `BaseEmail` adds addresses, the reschedule transactions move the Conversation, commands call the existing cancel service and a confirm service extracted from tRPC, and the booking page and details sheet show messages.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js 22; a POSIX shell script for own mail servers

**Primary Dependencies**: Next.js 16 (App Router), React 18, tRPC, Prisma 6, Zod 3, nodemailer 7, `@evyweb/ioctopus` for dependency injection. New: `postal-mime`, `email-reply-parser`, `html-to-text` ([R12](./research.md#r12-parsing-emails))

**Storage**: PostgreSQL through Prisma; seven new tables, two settings columns ([data-model.md](./data-model.md))

**Testing**: Vitest unit and integration tests; Playwright for the panel, booking page and settings

**Target Platform**: Self-hosted Docker or Node servers, and Vercel (request size limited to about 4.5 MB there)

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: Acknowledge within 10 seconds; 95% of replies relayed within 2 minutes and 99% within 10 (SC-002)

**Constraints**: No change to emails while the feature is off; booking emails must go out even if this feature fails; no message text, tokens or credentials in logs; 25 MB per email

**Scale/Scope**: 50 relayed messages per booking per day; sessions with hundreds of seats, sent in batches of 10 at a time and resumable

No open clarifications remain; decisions are in [research.md](./research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template and sets no principles. The gates below come from the repository's binding rules in `CLAUDE.md` and `agents/rules/`.

| Gate | Before research | After design |
|---|---|---|
| Dependency direction: features never import tRPC or web | At risk: confirm logic is in tRPC | Pass: logic moves to `packages/features` first |
| Prisma only in repositories; DI for services | Pass | Pass: all new access is in repositories |
| `select`, no `include`; no `credential.key` exposure | Pass | Pass |
| DTOs at boundaries, validated | Pass | Pass: separate host and participant DTOs |
| No breaking API changes | Pass | Pass: new fields and inputs are optional; existing confirm callers behave the same |
| Generated files untouched; strings translated; no `as any` | Pass | Pass |
| 80% or more coverage of new code | Pass | Pass: planned with each slice |
| Under 500 lines and 10 files per PR | At risk: large feature | Pass: 15 slices, below |
| "Ask first": dependencies, schema, several packages | Needs approval | **Needs approval**, see below |

**Result**: no violation needs justifying, so implementation can be planned. The three "ask first" items could not be asked here. A maintainer must approve them before the PRs containing them merge.

## Architecture

```text
provider / mail server
   │  POST, credential checked before the content is used
   ▼
inbound route ──> adapter ──> InboundEmail + content + task (one transaction) ──> 200
                                          │
                     after() at once, or task cron as fallback
                                          ▼
InboundReplyProcessor
  1 claim entry            5 split reply, find keyword
  2 ignore automatic mail  6 command ─> cancel / confirm service ─> audit
  3 match booking          7 or message ─> save ─> relay
  4 classify sender        8 notices, delete content, final status
```

| Unit | Responsibility |
|---|---|
| `BookingReplyAddressService` | Whether replies are active; issue and resolve addresses |
| `ReplyMatchingService` | Booking by address, number or thread; sender classification |
| `ReplyTextParser` | New text, keyword, reason, near miss. No I/O |
| `ReplyCommandService` | Permission table (FR-018), call services, result, audit |
| `ConversationService` | Save messages; move or merge on reschedule; panel posts |
| `ConversationVisibilityPolicy` | Labels, recipients and views. No I/O |
| `ReplyRelayService`, `ReplyNoticeService` | Emails, limits, delivery state |
| `InboundReplyProcessor` | Order of the steps, claims and retries |

### Rules that must not be weakened

1. **Rights** come only from a valid personal address **and** a matching From address, both checked against the booking at processing time. Number, thread, From alone and SPF/DKIM/DMARC results never grant rights.
2. **Identity**: a command runs as its sender. No code path uses the host's id for an attendee, or cancels a seated booking for a seat attendee without their seat reference ([R5](./research.md#r5-running-cancel-as-the-sender)).
3. **Confirming** always uses `requirePending`, which claims the booking first ([R6](./research.md#r6-running-confirm-and-decline)).
4. **Emails with links** go to addresses on file, never to an address taken from an incoming email.
5. **Anything shown to a non-host** comes from `ConversationVisibilityPolicy`, whose output has no address field.
6. **Task payloads and error texts** contain ids and codes only, because the task system logs them.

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
│   ├── email.md
│   └── trpc-and-ui.md
└── tasks.md              # Created by /speckit-tasks
```

### Source Code (repository root)

```text
packages/features/booking-replies/          # New
├── di/                                     # tokens, modules, containers
├── inbound/                                # credential checks and one adapter per provider
├── lib/                                    # ReplyTextParser, ConversationVisibilityPolicy, masking, config
├── repositories/                           # Prisma*Repository.ts
└── services/

packages/features/bookings/
├── services/BookingConfirmationService.ts  # New, extracted from tRPC
├── lib/handleCancelBooking.ts              # rejectIfCancellationFeeApplies
├── lib/handleConfirmation.ts               # claimed booking ids
├── lib/handleNewBooking/createBooking.ts   # move Conversation
└── lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts  # merge Conversations

packages/features/booking-audit/            # new action, source and EmailCommandAuditService
packages/features/tasker/                   # processBookingReply task
packages/features/flags/config.ts           # booking-replies
packages/emails/templates/                  # BaseEmail hook; new relay and notice emails
packages/emails/src/templates/
packages/lib/dto/                           # Conversation DTOs
packages/prisma/                            # schema and migrations
packages/trpc/server/routers/viewer/        # bookings, admin, me, eventTypes
packages/i18n/locales/en/common.json

apps/web/app/api/booking-replies/inbound/{postmark,mailgun-json,sendgrid,mail-server}/route.ts
apps/web/app/api/cron/booking-replies-cleanup/route.ts
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/bookingReplies/page.tsx
apps/web/modules/bookings/                  # Conversation panel and booking page view
apps/web/modules/settings/                  # host toggle, admin view
apps/web/modules/event-types/               # event type toggle
apps/web/vercel.json                        # daily cleanup

scripts/booking-replies/deliver-reply.sh
```

**Structure Decision**: a new vertical slice in `packages/features`, following `architecture-vertical-slices.md`. tRPC hooks and UI stay in `apps/web/modules`. Changes to existing booking code are small, optional inputs, apart from the confirm extraction.

## Delivery

Each row is one PR, mergeable in this order with the feature off. Rows 1, 2 and 3 do not depend on each other.

| # | PR | Stories |
|---|---|---|
| 1 | Refactor: extract `BookingConfirmationService`, no behaviour change | 2 |
| 2 | Schema, flag, settings columns | all |
| 3 | `BaseEmail`: visible send results | 1 |
| 4 | Address service, `BaseEmail` hook, subject number | 1 |
| 5 | Move and merge Conversations on reschedule | 1, 4 |
| 6 | Text parser and new dependencies | 1 |
| 7 | Inbound storage, own-mail-server route and script | 1, 5 |
| 8 | Matching, visibility policy, message saving, processor | 1, 4, 6 |
| 9 | Relay, notices, limits | 1, 4, 6 |
| 10 | Panel, booking page view, booking number, panel posting | 1, 4, 8 |
| 11 | Audit action; CANCEL with fee check | 3 |
| 12 | CONFIRM and DECLINE with `requirePending` | 2 |
| 13 | Postmark, Mailgun and SendGrid routes | 5 |
| 14 | Host and event type toggles | 7 |
| 15 | Admin page, cleanup job, metrics, operator guide | 5 |

After row 10, Story 1 works on an instance with its own mail server. Rows 11 and 12 complete the P1 stories. **Do not switch the flag on for beta users before rows 12 and 14**: until then commands would arrive as ordinary messages and hosts could not opt out.

### Testing focus

- **Rights matrix**: every sender class × command × booking type (single, guests, seated, recurring, paid, card hold), comparing the final result with the matching button (SC-005).
- **Forgery set**: From spoofing on each address type, guessed numbers, stale addresses after reassignment, seat move and cancellation (SC-003).
- **Leak checks**: search full rendered emails and serialized page props for every name and address the viewer should not see (SC-004).
- **Unchanged behaviour**: snapshot existing email payloads with the feature off; existing confirm and cancel tests pass unmodified.
- **Concurrency**: parallel redelivery, confirm against cancel, counters at their limits.

## Risks and points for review

| Point | Handling |
|---|---|
| The audit history records nothing on instances without organizations | Commands are written directly ([R7](./research.md#r7-recording-commands-in-the-audit-history)). Showing the history still depends on the existing `booking-audit` flag |
| The spec says guests may cancel "as their Cancel link allows today". The HTML email shows that link only to the main attendee; guests get a manage link in the text version | Plan follows FR-018: guests may cancel. **Product owner to confirm** |
| Existing request emails also send working Confirm buttons to team members, against a strict reading of FR-034 | Left as today; new emails send them only to the host. **Product owner to confirm** |
| Replies typed below the quoted text are ignored (FR-013) | Counted as `IGNORED_EMPTY`; review during beta |
| Attendees of a cancelled seated session are removed before their cancellation email is sent | That email keeps today's Reply-To ([R2](./research.md#r2-emails-sent-after-the-person-has-left-the-booking)) |
| Bookings of platform-managed users | Booking Replies stays inactive for them ([R16](./research.md#r16-settings-and-roll-out)) |
| Mailgun and SendGrid details documented only in part | Real deliveries captured as fixtures before PR 13 merges |
| Someone who receives a forwarded email and also forges its owner's From address counts as verified | Accepted in the spec: that email already contains the same buttons |
| Changing the confirm path affects every booking | PR 1 is a pure move; new behaviour is opt-in |

## Complexity Tracking

No violations to justify.
