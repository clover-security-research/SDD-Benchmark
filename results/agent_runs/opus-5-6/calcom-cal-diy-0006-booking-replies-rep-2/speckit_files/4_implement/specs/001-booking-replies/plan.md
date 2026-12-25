# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

## Summary

People can answer any booking email. Replies become messages in the booking's Conversation and are relayed to the others; CANCEL, CONFIRM and DECLINE carry out that action.

**Outgoing**: `BaseEmail` asks a new service for the recipient's personal reply address just before sending, so all booking emails are covered in one place.

**Incoming**: four authenticated webhook endpoints turn each delivery into one common format, store it and queue it. A background task finds the booking and sender, reads the reply, runs the command through the *existing* cancel and confirm services, saves the message and relays it.

**Privacy**: one presenter decides what each viewer may see, for emails, booking page and host panel alike.

## Technical Context

**Language/Version**: TypeScript 5.9 (strict); Node 22 for the application, Node 18+ for the mail server script

**Primary Dependencies**: Next.js 16 (App Router), tRPC 11, Prisma 6, Zod 3, Nodemailer 7, React 18, `@evyweb/ioctopus` for DI. New in `packages/features`: `postal-mime`, `email-reply-parser`; and `busboy`, `node-html-parser`, both already in the lockfile

**Storage**: PostgreSQL: 7 new tables, 2 new columns, 2 new enum values

**Testing**: Vitest (unit and integration), Playwright (E2E)

**Target Platform**: Self-hosted Linux/Docker and Vercel; Postfix or Exim for the delivery script

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: 95% of replies take effect within 2 minutes (SC-002); webhooks answer without waiting for processing

**Constraints**: emails unchanged while inactive; no message text in logs; 40 MB request limit; no duplicate actions or emails on retry

**Scale/Scope**: up to 50 relayed messages per booking per day, each to every seat in a session; 47 functional requirements; about 10 PRs

No open clarifications. Decisions are in [research.md](./research.md).

## Constitution Check

*GATE: passed before Phase 0, re-checked after Phase 1.*

`.specify/memory/constitution.md` is still the empty template, so it sets no gates. The repository's own rules (`CLAUDE.md`, `agents/rules/`) are used instead.

| Gate | Before | After design |
|---|---|---|
| Dependency direction: `features` never imports `trpc` or `apps/web` | Needs work: confirm logic lives in `trpc` | Pass: `BookingConfirmService` is extracted first |
| Prisma only in repositories; `select`, not `include` | Pass | Pass |
| Services wired through DI | Pass | Pass |
| DTOs at boundaries, in `packages/lib/dto` | Pass | Pass: Conversation and admin DTOs |
| `ErrorWithCode` outside tRPC | Pass | Pass: `confirmHandler` converts to today's errors |
| No breaking API changes | Pass | Pass: additive only |
| Permission checks in `page.tsx`, not in layouts | Pass | Pass: admin page and its procedures both check |
| All text translated | Pass | Pass |
| 80%+ test coverage for new code | Pass | Pass: see Testing |
| PRs under 500 lines and 10 files | Feature is larger | Pass with the split below |
| **Ask first**: schema, new dependencies, several packages | Nobody available | Accepted for planning; see Needs review |

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-replies/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── configuration.md
│   ├── emails.md
│   ├── inbound-webhooks.md
│   └── trpc.md
├── checklists/requirements.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
packages/features/booking-replies/                  # NEW vertical slice
├── di/                                             # tokens, modules, containers
├── lib/
│   ├── config.ts                                   # domain, credentials, limits
│   ├── replyAddress.ts                             # create, parse, mask
│   ├── messageId.ts
│   ├── parseReply.ts                               # quotes, signature, HTML to text
│   ├── sanitizeMessage.ts                          # links, reply addresses, control characters
│   ├── parseCommand.ts                             # keywords, reason, near misses
│   └── isAutomaticEmail.ts
├── inbound/
│   ├── InboundEmailAdapter.ts                      # verify() and normalize()
│   ├── PostmarkAdapter.ts, MailgunAdapter.ts, SendgridAdapter.ts, MailServerAdapter.ts
│   ├── InboundEmailAdapterFactory.ts
│   └── readLimitedBody.ts
├── repositories/
│   ├── PrismaBookingConversationRepository.ts      # conversations and addresses
│   ├── PrismaBookingMessageRepository.ts           # messages and deliveries
│   ├── PrismaInboundEmailRepository.ts
│   ├── PrismaBookingReplyNoticeRepository.ts
│   └── PrismaBookingReplyStatRepository.ts
└── services/
    ├── BookingRepliesAvailabilityService.ts        # is it active for this booking?
    ├── BookingConversationService.ts               # ensure, move, merge, rebindSeat
    ├── BookingReplyEnvelopeService.ts              # headers for outgoing email
    ├── InboundEmailIntakeService.ts                # store and queue
    ├── InboundEmailProcessingService.ts            # orchestrates one inbound email
    ├── ReplySenderResolver.ts                      # booking, participant, verified or not
    ├── BookingReplyCommandService.ts
    ├── BookingMessageRelayService.ts
    ├── BookingReplyNoticeService.ts
    └── BookingConversationPresenter.ts             # what each viewer may see

packages/features/bookings/
├── services/BookingConfirmService.ts               # NEW, moved out of confirm.handler.ts
├── di/                                             # its module and container
└── lib/
    ├── handleCancelBooking.ts                      # daily counter
    ├── service/RegularBookingService.ts            # rebindSeat after a seat gets a new session
    └── handleSeats/reschedule/owner/combineTwoSeatedBookings.ts   # merge

packages/features/booking-audit/                    # EMAIL_REPLY source, EMAIL_COMMAND action
packages/features/tasker/                           # processInboundEmail, relayBookingMessage
packages/features/flags/config.ts                   # booking-replies

packages/emails/
├── templates/_base-email.ts                        # reply target hook; sending that reports errors
├── templates/{attendee,organizer}-scheduled-email.ts and the exceptions in research.md R2
├── templates/booking-reply-{relay,notice}-email.ts # NEW
├── src/templates/BookingReply{Relay,Notice}Email.tsx   # NEW
└── booking-reply-email-service.ts                  # NEW

packages/lib/dto/                                   # Conversation and admin DTOs
packages/prisma/                                    # schema, migrations, flag seed
packages/i18n/locales/en/common.json

packages/trpc/server/routers/viewer/
├── bookings/                                       # getConversation, sendConversationMessage; confirm becomes a wrapper
├── admin/bookingReplies/                           # getSetup, listInboundEmails
├── me/                                             # host setting
└── eventTypes/                                     # event type setting

apps/web/
├── app/api/webhooks/inbound-email/[...provider]/route.ts
├── app/api/cron/inbound-emails-cleanup/route.ts
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx
├── modules/booking-replies/                        # Conversation panel and list
├── modules/bookings/                               # details sheet and booking page
├── modules/settings/                               # admin view, General setting
├── modules/event-types/                            # Advanced tab setting
└── playwright/booking-replies.e2e.ts

scripts/inbound-email/deliver.mjs                   # NEW, for Postfix and Exim
```

**Structure Decision**: a new vertical slice, `packages/features/booking-replies`, holds everything framework-independent. tRPC-dependent UI goes in `apps/web/modules`, as the repository requires. Existing packages get small hooks only.

## Processing one reply

1. Claim the lease; stop if already finished.
2. Ignore automatic mail and bounces.
3. Find the booking and sender ([research.md](./research.md) R5). No match, or feature off: send the "no longer accepts replies" notice and stop.
4. Extract the new text and read the command from it, then sanitise. Ignore the reply if it is empty and had no attachments.
5. Save the message once, with its visibility and any command marked `PENDING`.
6. If there is a command, check it against the FR-014 table and the booking's live state:
   - allowed → run it, record the outcome in the message and the history;
   - failed → notice;
   - not allowed → handle as a message, plus a notice.
7. For messages, check the daily limits, then send one email per recipient.
8. Clear the stored content, update the counters and finish.

Each step can be repeated safely, so a retry continues where the last attempt stopped.

## Security requirements for implementation

These are easy to get wrong and each needs a test:

1. A From address never grants anything unless the reply came to that same person's address.
2. Only `booking.userId` counts as the host for commands and host-only messages.
3. Permission and seat checks use the database at the time of execution, not when the email arrived.
4. A reply address never appears in webhooks, `CalendarEvent`, logs, API responses, message text or another person's email.
5. Confirm and Decline links are only rendered into email sent to the host's address on file.
6. Proof of source is checked in constant time and before anything is parsed or stored (Postmark: before the body is read).
7. Names and subjects are stripped of line breaks after decoding; message text is always escaped.

## Testing

| Level | Focus |
|---|---|
| Unit | Command and near-miss parsing; quote removal using real samples from Gmail, Outlook, Apple Mail and mobile clients; sanitiser including wrapped links; each adapter's proof checks; the full FR-014 table; presenter output for every viewer type |
| Email | Every booking template: correct recipient address when active, and headers unchanged when inactive. A test lists all templates so a new one cannot be missed |
| Integration | Duplicates, parallel processing, limits under parallel load, all four reschedule paths, seat cancellation, retention |
| Parity (SC-005) | Each command and its button run on identical bookings; status, emails, webhooks, refund and fee compared |
| Regression | Existing confirm, cancel and seat tests pass unchanged after the extraction |
| E2E | Quickstart scenarios 1, 4, 5, 8, 11, 12 and 21 |

## Delivery

Each PR can be merged alone and stays inactive until the domain and flag are set. PRs near the size limit should be split further by `/speckit-tasks`.

| PR | Contents | Depends on |
|---|---|---|
| 1 | Extract `BookingConfirmService` (no behaviour change) | — |
| 2 | Schema, migrations, flag, repositories | — |
| 3 | Conversations, addresses, availability, reschedule hooks | 2 |
| 4 | Outgoing headers in `BaseEmail` and templates | 3 |
| 5 | Webhook endpoint, four adapters, intake, delivery script | 2 |
| 6 | Reply parsing, sender recognition, presenter | 3 |
| 7 | Processing task, relay and notice emails, limits — **Story 1, 5, 6** | 4, 5, 6 |
| 8 | Commands and booking history — **Stories 2, 3** | 1, 7 |
| 9 | Conversation on the booking page and in booking details — **Stories 1, 4** | 7 |
| 10 | Host settings, admin page, counters, cleanup — **Stories 7, 8** | 5, 7 |

PRs 1, 2 and then 3 and 5 can proceed in parallel. Do not enable the flag for real hosts before PR 10, because hosts could not switch the feature off.

## Risks

| Risk | Response |
|---|---|
| Provider signatures differ from the documentation | Capture real deliveries early in PR 5; keep them as fixtures |
| Quote removal misses a mail client or language | The sanitiser still removes action links; add samples during beta |
| Operator has no minute scheduler, so replies are late | Admin page states the requirement and warns when queued emails are old |
| Unknown-address notices go to forged senders | 3 per address per day; automatic mail is never answered |
| Hosting platform limits request size below 25 MB | Stated on the admin page |

## Needs review

Decided without a reviewer; confirm before merging the PR concerned.

1. **Schema changes** (PR 2) and **four dependencies** (PRs 5 and 6), two of them new to the lockfile.
2. **Platform OAuth client bookings are excluded**, which narrows FR-001 ([research.md](./research.md) R3).
3. **People removed from a booking** are treated as outside senders, so their reply reaches the host rather than being refused.
4. **The delivery script needs Node 18+** on the mail server.
5. **After a crash in the middle of sending**, a relayed email is skipped rather than risked twice.
6. The nine **departures from the PRD** in the spec are still marked for PM and eng lead review.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Own state and lease on top of the Tasker | The Tasker has no locking and logs its payloads | Using it alone could run a command twice and would log message text |
| Writing history through repositories, bypassing the audit queue | The queue drops every booking without an organisation, which is all of them here | Changing that rule would start recording all other booking events, a separate decision |
| Two hooks in seat rescheduling | These paths delete the attendee or merge sessions, leaving nothing to follow | Without them a moved attendee would lose their address and Conversation |
| Daily counter table | Log entries are deleted after 30 days, and cancellation channel is not stored | Shares by reply (FR-046, SC-008) could not be computed |
