# Quickstart: validating Booking Replies

**Feature**: `001-booking-replies` | **Date**: 2026-12-24

How to prove the feature works on a local instance. Contracts: [inbound-http.md](./contracts/inbound-http.md), [trpc.md](./contracts/trpc.md), [email.md](./contracts/email.md), [configuration.md](./contracts/configuration.md). Data: [data-model.md](./data-model.md).

## Prerequisites

- Local setup from `agents/rules/reference-local-dev.md` (database migrated, seed users `pro` and `free`).
- A local mail catcher for outgoing mail (`packages/emails/docker-compose.yml`, or `EMAIL_SERVER_HOST=localhost` with Mailhog on port 1025).
- `CRON_SECRET` set, so background tasks can be run by hand.

## Setup

```bash
# .env
BOOKING_REPLY_DOMAIN=reply.cal.local
BOOKING_REPLY_PROVIDER=postmark
BOOKING_REPLY_POSTMARK_SECRET=$(openssl rand -hex 24)
BOOKING_REPLY_SMTP_SECRET=$(openssl rand -hex 24)
BOOKING_REPLY_SMTP_AUTHSERV_ID=mx.cal.local

yarn prisma generate
yarn workspace @calcom/prisma db-migrate
yarn dev
```

Turn on the `booking-replies` flag at Settings → Admin → Features (sign in as an instance admin). Turn on `bookings-v3` for the host user to see the details sheet.

Run queued work at any time with:

```bash
curl -H "Authorization: Bearer $CRON_SECRET" http://localhost:3000/api/tasks/cron
```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/booking-replies
TZ=UTC yarn vitest run packages/emails packages/lib/getReplyToHeader.test.ts
TZ=UTC yarn vitest run apps/web/app/api/booking-replies
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/bookings
```

Expected: all pass. The unit suites listed in [plan.md](./plan.md) cover the text parser, the command parser, sender recognition, the sender check per provider, the relay plan for every row of its table, both limits, repeat deliveries and each inbound adapter's credential check.

## Scenarios

Send an inbound email locally by posting to the Postmark path. Replace `<token>` with the token from the Reply-To of a booking email in the mail catcher.

```bash
post_reply() { # $1 from, $2 text, $3 spam tests, $4 message id
  curl -s -o /dev/null -w "%{http_code}\n" -u "postmark:$BOOKING_REPLY_POSTMARK_SECRET" \
    -H 'Content-Type: application/json' \
    http://localhost:3000/api/booking-replies/inbound/postmark -d @- <<EOF
{"FromFull":{"Email":"$1","Name":"Anyone"},
 "ToFull":[{"Email":"reply+<token>@reply.cal.local"}],"CcFull":[],"BccFull":[],
 "Subject":"Re: Intro call [#1]","MessageID":"$4",
 "TextBody":"$2\n\nOn Mon, someone wrote:\n> old text",
 "Headers":[{"Name":"X-Spam-Tests","Value":"$3"}],"Attachments":[]}
EOF
}
```

| # | Do | Expect | Covers |
|---|---|---|---|
| 1 | Book an event of user `pro` as `priya@example.com`. Open both emails in the mail catcher. | Same Reply-To `reply+<token>@reply.cal.local` on both; From as before; subjects end with ` [#<id>]`. | US1-1, US1-2, FR-001 to FR-004 |
| 2 | `post_reply priya@example.com "Running late" "" m1`, run tasks. | 200. Host gets one email from "Priya … via Cal.diy" with only "Running late", the host card and the "In this conversation" line. Priya gets nothing. Admin page lists the email as processed, matched by reply address. | US1-3, US1-4, FR-008, FR-020 |
| 3 | Repeat step 2 with the same message id `m1`. | 200. No second message, no second relay. | FR-032 |
| 4 | Same request without `-u`, and with a wrong password. | 401 both times. Nothing in the admin list. | FR-036, SC-008 |
| 5 | Unset `BOOKING_REPLY_POSTMARK_SECRET`, restart, repeat step 2 with a new id. | 401. | FR-036 |
| 6 | `post_reply priya@example.com "CANCEL feeling unwell" "DKIM_SIGNED,DKIM_VALID,DKIM_VALID_AU" m2`, run tasks. | Booking cancelled with reason "feeling unwell"; the usual cancellation emails; Conversation shows "Cancelled by reply from priya@example.com". | US2-1, FR-014, FR-018 |
| 7 | On a new booking: `post_reply priya@example.com "CANCEL" "" m3` (no DKIM result). | Booking unchanged. Priya gets one notice with her own Cancel link and no Confirm or Decline. | FR-017, FR-029 |
| 8 | Event type with **Requires confirmation**; book it; `post_reply <host email> "CONFIRM" "DKIM_VALID_AU" m4`. | Booking accepted; attendee gets the normal confirmation. | US3-1 |
| 9 | New pending booking; `post_reply priya@example.com "CONFIRM" "DKIM_VALID_AU" m5`. | Still pending. Text relayed to the host as a message. Priya gets a notice without Confirm or Decline. | US3-3, FR-013, SC-006 |
| 10 | Same pending booking; `post_reply <host email> "CONFIRM" "" m6` (host named, not verified). | Still pending. The host's address gets a notice with Confirm and Decline buttons. Nothing is relayed to the attendee. | US3-4, SC-006 |
| 11 | `post_reply stranger@else.example "hello" "" m7` to a valid token. | Host gets a relay marked "not on this booking". The attendee gets nothing. The booking page does not show it; the host's panel does. | FR-020, FR-026 |
| 12 | Post to `reply@reply.cal.local` (no token) with subject `Re: x [#<id>]`, once from the attendee with `DKIM_VALID_AU`, once from `stranger@else.example`. | First: handled as in step 2. Second: "This address no longer accepts replies" notice, nothing saved. | US7, FR-006 |
| 13 | Add header `{"Name":"Auto-Submitted","Value":"auto-replied"}` to a reply. | Status ignored; no message, relay or notice. | FR-028 |
| 14 | Send six replies with unknown tokens from one address. | Five notices, not six. | FR-031 |
| 15 | Seated event, three seats, **Show attendees** off. Reply as seat attendee A; then post a host message. | A's message reaches the host only. The host's message reaches A, B and C in three separate emails, each naming only the host and the recipient. B's booking page (with B's seat link) shows the host message and not A's. The page without a seat link shows no Conversation. | US5, FR-021, FR-025, SC-007 |
| 16 | Same with **Show attendees** on. | A's message reaches the host, B and C; the line lists them. | US5-2 |
| 17 | Open the booking in the host's Bookings list; type a message in the Conversation section. | Saved; relayed as in step 2 in the other direction. A signed-in user who is not the booking's owner gets no compose box and `sendMessage` returns `FORBIDDEN`. | US4, FR-027 |
| 18 | Turn off **Let people reply to booking emails** for the host; create a booking. Then reply to the booking from step 1. | New emails: no reply address, no booking number. The old address answers with the closed notice. | US8, FR-034 |
| 19 | Unset `BOOKING_REPLY_DOMAIN`, restart, create a booking. | Emails identical to before the feature (compare with a capture taken on `main`). | SC-010 |
| 20 | Open `/settings/admin/booking-replies` as a non-admin; call `viewer.admin.bookingReplies.overview`. | Redirected; `UNAUTHORIZED`. | FR-040 |

## Own mail server path

```bash
printf 'From: Priya <priya@example.com>\r\nTo: reply+<token>@reply.cal.local\r\nSubject: Re: Intro call\r\nMessage-ID: <q1@example.com>\r\nAuthentication-Results: mx.cal.local; dkim=pass header.d=example.com\r\n\r\nSee you then\r\n' \
  | CAL_URL=http://localhost:3000 CAL_SECRET=$BOOKING_REPLY_SMTP_SECRET deploy/booking-replies/cal-reply-handoff.sh
```

Expect exit code 0 and the message relayed. With a wrong `CAL_SECRET`: exit code 75 and nothing stored.

## Forged-header checks (before commands are enabled on a hosted path)

For each hosted provider, through a real account:

1. Send a reply from a mailbox whose domain has no DKIM, with a hand-added header that imitates the provider's result header (`X-Spam-Tests: DKIM_VALID_AU`, `X-Mailgun-Dkim-Check-Result: Pass`).
2. Start the reply with `CANCEL`.

Expect: the admin page shows `verifiedFromDomain: false`, the booking is unchanged and a notice is sent. If a path shows `true`, its adapter must be changed to report `false` always until the evidence it reads cannot be supplied by the sender (research D8, R3).

## Retention

```bash
curl -H "Authorization: Bearer $CRON_SECRET" http://localhost:3000/api/cron/booking-replies-cleanup
```

Expect a JSON count. After setting an `InboundEmail.receivedAt` back 31 days, the row is gone on the next run; its `BookingMessage` stays.
