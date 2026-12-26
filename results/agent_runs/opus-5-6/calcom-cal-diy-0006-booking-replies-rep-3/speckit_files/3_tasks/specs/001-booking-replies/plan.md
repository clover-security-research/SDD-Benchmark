# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

## Summary

Replies to booking emails become messages in the booking's Conversation, and replies starting with CANCEL, CONFIRM or DECLINE carry out that action.

1. **Out**: when a booking email is sent, `BaseEmail` adds the recipient's personal reply address and the booking number.
2. **In**: four authenticated routes turn provider posts into one format, store it and answer at once.
3. **Process**: a background job matches the booking, works out who sent it, cleans the text, and saves, acts, relays or notifies.
4. **Show**: one policy decides what each viewer may see in emails, in the host's panel and on the booking page.

Commands call the existing cancel and confirm logic with the real sender's identity. Details and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js as used by the repository; POSIX shell for the mail-server script

**Primary Dependencies**: Next.js 16 App Router, tRPC, Prisma 6.16, Nodemailer, React email templates, the internal tasker, `@evyweb/ioctopus`. **New: `mailparser`** and its types

**Storage**: PostgreSQL. Eight new tables, two new columns, two new enum values

**Testing**: Vitest (unit and `*.integration-test.ts`), Playwright

**Target Platform**: Self-hosted Node.js server or Docker; also Vercel, whose request size limit can be below our 25 MB default

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: 95% of messages sent on, and commands carried out, within 2 minutes (SC-002). Inbound posts acknowledged before any processing

**Constraints**: No change to emails when inactive. Reply addresses, secrets and message text never logged. No breaking change to tRPC or API v2. `packages/features` must not import `packages/trpc`

**Scale/Scope**: Sessions with 100 or more seats, 50 relayed messages per booking per day, 25 MB per email. 57 functional requirements, 8 user stories

No open clarifications remain. Three provider details need a check with real accounts (research R1).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The repository's binding rules (`CLAUDE.md`, `agents/rules/`) are used instead.

| Gate | Before research | After design | How it is met |
|---|---|---|---|
| Package direction: `features` never imports `trpc` | Fail in current code for confirm | Pass | `BookingConfirmationService` moves to `features` (R10) |
| Database access only in repositories | Pass | Pass | New repositories. Lifecycle hooks go through them, using the caller's transaction |
| Services through dependency injection | Pass | Pass | `packages/features/booking-replies/di` |
| DTOs at boundaries | Pass | Pass | `packages/lib/dto/`, checked with Zod |
| `select`, no `as any`, `ErrorWithCode` outside tRPC | Pass | Pass | Applied throughout |
| Thin routes; permission checks in `page.tsx` | Pass | Pass | Adapters only; admin page checks the role itself |
| No breaking API changes | Pass | Pass | Only optional fields and new procedures |
| Translated UI text | Pass | Pass | `packages/i18n/locales/en/common.json` |
| 80% test coverage of new code | Pass | Pass | Tests are part of each PR below |
| PRs under 500 lines and 10 files | At risk | Justified | Split into 14 PRs; see Complexity Tracking |
| Ask first: schema, new dependency, several packages | **Needs a person** | **Needs a person** | Nobody was available. Listed under Decisions to review |

**Result**: no unjustified violations. Merging still depends on the approvals listed below.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-replies/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions and findings in current code
├── data-model.md        # Tables, states, lifecycle changes
├── quickstart.md        # How to check it works
├── contracts/
│   ├── inbound-http.md  # Provider routes, script, environment
│   ├── commands.md      # Matching, senders, commands, notices
│   ├── email.md         # Headers, relays, who is shown
│   └── trpc.md          # Panel, booking page, admin, settings, metrics
├── checklists/requirements.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
packages/features/booking-replies/           # NEW, the feature
├── di/                                      # tokens, modules, containers
├── repositories/                            # Conversation, ReplyAddress, Message, InboundEmail, Notice
├── services/
│   ├── BookingRepliesActivationService.ts   # domain, flag, host, event type
│   ├── ReplyAddressService.ts               # issue, resolve, move, redirect, retain
│   ├── InboundEmailIntakeService.ts         # parse, mask, dedupe, store
│   ├── InboundEmailProcessor.ts             # the pipeline
│   ├── ReplyMatcherService.ts
│   ├── SenderClassifierService.ts
│   ├── ReplyCommandService.ts               # permissions, checks, calls cancel and confirm
│   ├── ConversationAccessService.ts
│   ├── ConversationVisibilityPolicy.ts      # the only source of rosters and labels
│   ├── ConversationService.ts               # read, write from panel
│   ├── MessageRelayService.ts
│   ├── ReplyNoticeService.ts                # notices and their limits
│   └── BookingRepliesCleanupService.ts
└── lib/
    ├── providers/                           # postmark, mailgun, sendgrid, raw
    ├── parseMime.ts                         # only user of mailparser
    ├── extractReplyText.ts  scrubCapabilities.ts  parseCommand.ts
    └── isAutomaticMail.ts  replyAddressFormat.ts

packages/features/bookings/
├── services/BookingConfirmationService.ts   # NEW, moved from trpc
└── lib/                                     # fee policy, seat check, lifecycle hooks
    ├── handleCancelBooking.ts
    ├── handleNewBooking/createBooking.ts
    ├── service/RegularBookingService.ts
    └── handleSeats/…                        # attendee move, owner merge

packages/features/tasker/                    # new task, no payload logging
packages/features/booking-audit/             # source and action for replies
packages/features/flags/config.ts            # booking-replies
packages/emails/templates/                   # _base-email, reply targets, relay, notice
packages/emails/src/templates/               # relay and notice markup
packages/lib/dto/                            # Conversation DTOs
packages/prisma/                             # schema, migrations, zod-utils
packages/trpc/server/routers/                # viewer/bookings, publicViewer, viewer/admin, viewer/me, eventTypes

apps/web/app/api/inbound-email/{postmark,sendgrid,mailgun/mime,raw}/route.ts
apps/web/app/api/cron/booking-replies-cleanup/route.ts
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx
apps/web/modules/booking-replies/            # panel, booking page section, admin view
apps/web/modules/bookings/                   # places the panel in the sheet and page
apps/web/modules/settings/my-account/general-view.tsx
apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx
apps/web/playwright/booking-replies.e2e.ts
scripts/inbound-email/cal-inbound-pipe.sh
```

**Structure Decision**: One new vertical slice, `packages/features/booking-replies`, holds all rules. React code that uses tRPC lives in `apps/web/modules/booking-replies`. Changes to cancel, confirm, reschedule and seats stay small and remain in their own feature.

`packages/emails` calls `ReplyAddressService` through a dynamic import, and that service must not import `packages/emails`, so no import cycle arises.

## Safety Rules for Implementation

Mistakes here would break the spec's main promises. Each needs its own test.

1. **A token identifies, it does not authorise.** Always recompute rights from the live booking.
2. **Never put a reply address on `CalendarEvent`.** That object goes to webhooks and integrations.
3. **Never decide a recipient's role from the template class.** Some organizer templates go to attendees or former hosts.
4. **Scrub action links and reply addresses from every message.** A quoted request email contains working Confirm links.
5. **Never pass the host's user ID for a non-host.** It waives fees and host-only rules.
6. **Use `ConversationVisibilityPolicy` for every name and address**, including titles and subjects.
7. **Do not use `BookingAccessService` for Conversation access.** Its permission check always returns true.
8. **A Mailgun signature does not cover the message.** Bind each token to its content.
9. **Only IDs go into task payloads, and only codes into logs.**

## Delivery Order

Each PR can be merged alone. The flag stays off until PR 14.

| PR | Content | Stories |
|---|---|---|
| 1 | Schema, migrations, flag, environment variables | – |
| 2 | Move confirm logic to `BookingConfirmationService`; no change in behaviour | US3 |
| 3 | Cancel handler: fee policy, seat reference check. Tasker: no payload logging | US2 |
| 4 | Reply addresses, activation, decoration in `BaseEmail` | US1, US7 |
| 5 | Lifecycle: reschedule, seats, merge, session cancel | US1, US4 |
| 6 | MIME parsing, text extraction, scrubbing, command parsing | US1–US3 |
| 7 | Intake: Postmark, Mailgun, SendGrid, own server, script | US6 |
| 8 | Processor, matching, senders, saving; visibility policy | US1, US4 |
| 9 | Relay and notice emails, limits | US1, US8 |
| 10 | Commands and history entries | US2, US3 |
| 11 | Conversation API and host panel | US5 |
| 12 | Booking page section | US5, US4 |
| 13 | Host and event type settings; admin page, metrics, cleanup | US6, US7 |
| 14 | E2E, leak review of hidden sessions; later the GA flag migration | all |

PR 13 should be split into settings and admin if it passes the size limit.

**Milestones**: flag available 2027-01-25, beta 2027-02-22, seated and payments review 2027-03-15, GA 2027-04-05.

## Decisions to Review

Made without a reviewer present. The spec's own list of [changes from the PRD](./spec.md#decisions-that-differ-from-the-prd) also awaits confirmation.

| Decision | Why it needs a person |
|---|---|
| Add `mailparser` | New dependency |
| Eight tables and changes across several packages | Repository rule: ask first |
| Replies are off for platform-managed hosts | Narrows FR-001 |
| Merging two seated slots does not merge their histories | Spec is silent; merging would show old messages to new people |
| Panel text starting with a keyword is only a message | Spec says "same rules as a host email reply" for relaying, not for commands; buttons are next to the panel |
| Only the booking owner writes in the panel; team admins can read | "Host" is defined as the owner |
| With a custom reply-to, relays also use it, so answers do not return to the Conversation | FR-008 overrides FR-028 |
| History tab is not rebuilt | It was removed from the booking sheet earlier; entries are still stored |

## Risks

| Risk | Response |
|---|---|
| SendGrid may not send Basic credentials from the URL | Check first, before PR 7. Fallback needs one more setting |
| Self-hosters without a minute cron get no retries | Immediate processing, a warning on the admin page, setup instructions |
| Quote stripping fails for unusual mail clients | Scrubbing, own marker line, fixtures from pilot mail |
| Outbound providers may replace `Message-ID` | `References` marker is set too; threading is only the last fallback |
| A sender given the host's own reply address could forge the host | Accepted in the spec; the host still gets the usual booking email |

**Existing problem, separate from this feature**: `BookingAccessService` appears to let any signed-in user act on team bookings, including confirming them. This feature avoids it, but it should be checked and fixed on its own.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature exceeds one PR's size and touches several packages | Email, cancel, confirm, seats, API and UI all take part | A single PR breaks the size rule; leaving out a layer leaves a story unusable |
| Eight tables | Log and message text have different deletion dates; relays, replay tokens and notice limits each need their own uniqueness rule | JSON columns cannot enforce "once per recipient" or delete parts on time |
| Leases on emails and conversations | The tasker can run a job twice, and two commands can arrive together | Status checks alone allow both to run |
| Reply audits bypass the audit producer | It drops entries for bookings without an organization | Using it would silently lose FR-024 entries |
