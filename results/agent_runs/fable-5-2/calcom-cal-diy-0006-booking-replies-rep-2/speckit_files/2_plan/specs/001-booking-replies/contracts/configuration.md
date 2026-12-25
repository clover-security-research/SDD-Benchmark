# Contract: Configuration and operator tooling

## Environment variables

Added to `.env.example` (empty) and to `turbo.json`. Read only by `packages/features/booking-replies/lib/bookingRepliesConfig.ts`. None is exposed to the browser.

| Variable | Meaning | When unset |
|---|---|---|
| `BOOKING_REPLIES_INBOUND_DOMAIN` | Domain of the reply addresses, for example `reply.example.com` | The feature is off (FR-041) |
| `BOOKING_REPLIES_PROVIDER` | `postmark`, `mailgun`, `sendgrid` or `direct`. Chooses the instructions shown on the admin page. Does not switch any route on or off | The admin page shows instructions for all four |
| `BOOKING_REPLIES_POSTMARK_WEBHOOK_SECRET` | Password of the Basic auth in the Postmark webhook URL | The `postmark` route rejects everything |
| `BOOKING_REPLIES_MAILGUN_SIGNING_KEY` | Mailgun webhook signing key | The `mailgun` route rejects everything |
| `BOOKING_REPLIES_SENDGRID_WEBHOOK_SECRET` | Value of `?secret=` in the SendGrid destination URL | The `sendgrid` route rejects everything |
| `BOOKING_REPLIES_DIRECT_SECRET` | Bearer secret used by the delivery script | The `direct` route rejects everything |
| `BOOKING_REPLIES_DIRECT_AUTHSERV_ID` | The authserv-id the operator's mail server writes into `Authentication-Results` | No sender on the `direct` route is ever verified |

Rules:

- A secret shorter than 32 characters counts as unset.
- Secrets are compared in constant time and never written to logs, error messages, task payloads, the database or API responses.
- Several routes may be configured at once, for a change of provider (FR-037).

## Feature flag

`booking-replies`, type `OPERATIONAL`, seeded disabled, checked globally. The feature is on when the flag is enabled and `BOOKING_REPLIES_INBOUND_DOMAIN` is set.

## Host and event-type settings

| Setting | Stored in | Default | Where |
|---|---|---|---|
| "Let people reply to booking emails" | `User.allowBookingReplies` | on | Settings → General |
| "Booking Replies" | `EventType.bookingRepliesEnabled` | on | Event type → Advanced. Disabled while the host's setting is off |

## Scheduled clean-up

`GET /api/cron/booking-replies-cleanup`, authorised like the other cron routes (`CRON_API_KEY` or `Bearer CRON_SECRET`), daily in `apps/web/vercel.json`. Deletes `InboundEmailLog` rows (with their payloads) and `BookingReplyNoticeLog` rows older than 30 days (FR-045).

## Delivery script for the operator's own mail server (FR-039)

`deploy/booking-replies/cal-inbound-pipe.sh`, POSIX `sh`, needs `curl`.

| Aspect | Contract |
|---|---|
| Input | the raw message on standard input; envelope recipient and envelope sender as the two arguments |
| Settings | `CAL_INBOUND_URL` and `CAL_INBOUND_SECRET`, read from `/etc/cal-booking-replies.conf` (owner-only permissions). The secret is never passed on a command line |
| Request | `POST <CAL_INBOUND_URL>` with `Content-Type: message/rfc822`, `Authorization: Bearer <secret>`, `X-Envelope-To`, `X-Envelope-From`, the message as the body |
| Exit code | `0` on HTTP 200. `75` (temporary failure) on anything else or on a network error, so the mail server keeps the message queued and retries |
| Output | no message content and no secret on standard output or standard error |

`deploy/booking-replies/README.md` covers:

- DNS: an MX record for the inbound domain.
- Postfix: a `pipe` transport in `master.cf`, a transport map entry for the inbound domain, recipient delimiter `+`.
- Exim: a router for the inbound domain and a `pipe` transport.
- Authentication results: adding `Authentication-Results` with a fixed authserv-id (OpenDKIM with OpenDMARC, or rspamd), removing incoming headers that carry the same id, and setting `BOOKING_REPLIES_DIRECT_AUTHSERV_ID`. Without this, replies are still delivered and commands become one-click notices.
- A test with `swaks` or `sendmail` and where to look on the admin page.

## Admin page instructions per provider

Shown on Settings → Admin → Booking Replies, with the route URL filled in and `<secret>` as a placeholder:

| Provider | Steps shown |
|---|---|
| Postmark | Inbound stream, inbound domain forwarding (MX), webhook URL with user `postmark` and the secret as password |
| Mailgun | MX records, a route matching `reply\+.*@<domain>` with `forward("<url>")`, the webhook signing key |
| SendGrid | MX record to SendGrid, Inbound Parse host and URL with `?secret=<secret>`, "POST the raw, full MIME message" on |
| Direct | Link to `deploy/booking-replies/README.md`, the URL, the name of the secret variable |
