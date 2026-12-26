# Quickstart: Checking Booking Replies

How to prove the feature works. Rules and formats are in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Setup

```bash
yarn
yarn prisma generate
yarn workspace @calcom/prisma db-migrate
```

In `.env`:

```bash
INBOUND_EMAIL_DOMAIN=reply.example.test
INBOUND_EMAIL_PROVIDER=raw
INBOUND_EMAIL_RAW_SECRET=<openssl rand -hex 32>
EMAIL_SERVER_HOST=localhost
EMAIL_SERVER_PORT=1025
```

Start a local mail catcher (see `packages/emails/README.md`) and the app with `yarn dev`. Turn on `booking-replies` in Settings → Admin → Features. For retries, run the task cron (`apps/web/cron-tester.ts`).

## Send a reply by hand

Copy the `Reply-To` and subject from a caught email into `reply.eml`:

```text
From: Priya <priya@example.com>
To: reply+<token>@reply.example.test
Subject: Re: Intro call [#123]
Message-ID: <test-1@example.com>
Date: Fri, 25 Dec 2026 10:00:00 +0000
Content-Type: text/plain; charset=utf-8

Running 10 minutes late, sorry!
```

```bash
( umask 077; printf 'Authorization: Bearer %s\n' "$INBOUND_EMAIL_RAW_SECRET" > /tmp/auth.header )
curl -i -H @/tmp/auth.header -H 'Content-Type: message/rfc822' \
  --data-binary @reply.eml http://localhost:3000/api/inbound-email/raw
```

Expected: `200`, a relayed email for each other participant within seconds, and the message in the panel.

## Automated checks

```bash
TZ=UTC yarn vitest run packages/features/booking-replies packages/emails
VITEST_MODE=integration TZ=UTC yarn test packages/features/booking-replies
yarn type-check:ci --force
yarn biome check .
PLAYWRIGHT_HEADLESS=1 yarn e2e booking-replies.e2e.ts
```

Integration tests and E2E need a database.

## Scenarios

| # | Do | Expect | Covers |
|---|---|---|---|
| 1 | Attendee replies on a booking with a guest | Host and guest get one email each, attendee none | US1, FR-027 |
| 2 | Send the same `.eml` five times | One message, one relay per recipient | SC-010 |
| 3 | Attendee's address, From = host, "CONFIRM" | Still waiting; host-only outside message | SC-005 |
| 4 | Bare `reply@`, `[#n]` in subject, From = host, "CONFIRM" | Still waiting; notice to host on file | US3.5 |
| 5 | Host "CONFIRM", then again | Confirmed once; second gets a notice | US3.1, FR-023 |
| 6 | Seat attendee "CANCEL", 20 seats taken | One seat gone, 19 unchanged | SC-007 |
| 7 | Two seats taken, both cancel at once by reply | First removes a seat, second cancels the booking; no error | R7, F1 |
| 8 | Attendee cancels inside the fee window, then just outside | First: no charge, fee notice, host told. Second: cancelled free | SC-008 |
| 9 | Host cancels inside the fee window with a reason | Cancelled, no charge | US2.6 |
| 10 | Hidden attendees: exchange messages, search every email, page and API response for other names and addresses | None supplied by the system | SC-006 |
| 11 | Host replies with the full request email quoted in an unusual format | No Confirm link reaches the attendee | R5 |
| 12 | Reschedule, then reply to the old email | Reaches the new booking with history | FR-007 |
| 13 | Move one seat to an empty slot and to an existing one | Address follows; old Conversation closed to them | FR-007, US4.5 |
| 14 | Call `publicViewer.bookingConversation` on a seated booking without a seat, and with a cancelled seat | `NOT_FOUND` | US5.4 |
| 15 | Another signed-in user requests a *team* event booking's Conversation | `FORBIDDEN` | US5.5, F5 |
| 16 | Each route with no, wrong and unconfigured credential | `401`, nothing logged or processed | SC-009 |
| 17 | Mailgun: valid signature with a different message | `406` | FR-051 |
| 18 | Domain unset, or either setting off | Email payload identical to today's snapshot | FR-044 |
| 19 | Setting turned off, reply to an older email | Nothing saved; one notice, and no second one the same day | US7.3 |
| 20 | Out-of-office reply and a bounce | Logged as ignored, no answer | US8.4 |
| 21 | Search console output of scenarios 1–20 for tokens, secrets and message text | None | FR-053 |

## With real providers, before beta

For Postmark, Mailgun, SendGrid and Postfix with the supplied script: follow only the admin page, time it (goal under 30 minutes), send a genuine reply, then change the secret. This also settles the three open provider questions in [research.md](./research.md#r1-inbound-providers-and-one-common-format).

For Postfix, also check with `ps` that the secret is never visible, and that a wrong secret leaves mail in the queue.

## Results, 2026-12-26

Run locally with a PostgreSQL 15 container, the raw route and a mail catcher. No provider account was used.

### Automated checks

| Check | Result |
|---|---|
| `yarn type-check:ci --force` | Passed |
| Integration tests (Booking Replies and seat changes) | 144 passed |
| Unit tests (whole repository, in six parallel parts) | Everything passed except `calendar-subscriptions` and `calendar-subscription/[provider]`. Their first import takes longer than 10 seconds under load. The same files fail on the unchanged base commit, and all 29 tests pass when run alone. |
| `booking-replies.e2e.ts` | 5 passed, and 20 of 20 when repeated four times |
| `booking-sheet-keyboard.e2e.ts` (existing) | 6 passed |
| Biome | New files are formatted and have no errors. Existing files that already had errors were not cleaned up. `biome check .` on the whole repository was not run. |
| `next build` | Compiles and writes the complete build, then exits with 1 because Next.js 16.4.3 has a published security advisory. Not caused by this feature. |

`reschedule.test.ts` can report unhandled "No email sent" errors under load. The helper `expectSuccessfulRoundRobinReschedulingEmails` does not await its checks, and four of its eight checks also fail on the base commit.

### Scenarios

| # | Result | Checked by |
|---|---|---|
| 1, 2 | Passed | `InboundEmailProcessor.integration-test.ts`; 1 also in the E2E test with a mail catcher |
| 3, 4 | Passed | `ReplyCommandService.confirm.integration-test.ts`, `InboundEmailProcessor.integration-test.ts` |
| 5 | Passed | `ReplyCommandService.confirm.integration-test.ts`, E2E |
| 6, 7 | Passed | `ReplyCommandService.cancel.integration-test.ts`. This found the seat deletion problem described in tasks.md. |
| 8, 9 | Passed, with the payment provider replaced by a mock | `ReplyCommandService.cancel.integration-test.ts`, `handleCancelBooking.test.ts` |
| 10 | Passed | `seatedConversation.integration-test.ts`, `ConversationService.integration-test.ts` |
| 11 | Passed | `scrubCapabilities.test.ts`, `InboundEmailProcessor.integration-test.ts` |
| 12, 13 | Passed | `replyAddressLifecycle.integration-test.ts`, `reschedule.test.ts` |
| 14, 15 | Passed | `ConversationAccessService.integration-test.ts` |
| 16 | Passed | `providers.test.ts`, and by hand: all four routes answer `401` without and with a wrong credential |
| 17 | Passed | `providers.test.ts` |
| 18, 19 | Passed | `inactiveReplies.integration-test.ts` |
| 20 | Passed | `isAutomaticMail.test.ts`, `InboundEmailProcessor.integration-test.ts` |
| 21 | Passed for the main scenarios, not for all of 1–20 | `capabilityLeak.integration-test.ts` |

### Gaps

- Nothing was tried with a real Postmark, Mailgun, SendGrid or Postfix. The three open provider questions remain, and so does the 30-minute setup goal.
- No real payment was made.
- E2E tests ran in headless Chromium only.
