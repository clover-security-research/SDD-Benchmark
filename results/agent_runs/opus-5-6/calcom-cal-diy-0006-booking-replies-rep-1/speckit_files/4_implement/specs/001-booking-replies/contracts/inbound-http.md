# Contract: Inbound mail endpoints

All under `POST /api/booking-replies/inbound/…`. See [research R8–R10](../research.md).

| Path | Content type | Credential |
|---|---|---|
| `postmark` | `application/json` | `Authorization: Basic`, user `calcom`, password `BOOKING_REPLIES_POSTMARK_SECRET` |
| `mailgun-json` | `application/json` | `X-Mailgun-Signature`, `X-Mailgun-Timestamp`; HMAC-SHA256 of timestamp + raw body with `BOOKING_REPLIES_MAILGUN_SIGNING_KEY` |
| `sendgrid` | `multipart/form-data`, raw MIME option | `X-Twilio-Email-Event-Webhook-Signature` and `-Timestamp`; ECDSA of timestamp + raw body with `BOOKING_REPLIES_SENDGRID_PUBLIC_KEY` |
| `mail-server` | `message/rfc822` | `Authorization: Bearer` with `BOOKING_REPLIES_MAIL_SERVER_SECRET`; envelope recipient in `X-Booking-Replies-Recipient`, envelope sender in `X-Booking-Replies-Sender` |

Secrets for Postmark and the mail server must have at least 32 characters; a shorter value counts as not configured. All routes with a credential are live, whichever provider is selected.

## Order of checks

1. Reply domain set, else 404. Feature flag on, else 503.
2. Credential configured for this route.
3. Header credential, or signature headers and timestamp.
4. Declared size, then a body read that stops at 35 MB.
5. Signature over the untouched bytes.
6. Parsing; decoded email at most 25 MB.
7. Repeat check, then store and queue in one transaction.

Nothing about a delivery is logged or stored before step 5 succeeds, except a refusal count by route and reason.

## Responses

Bodies are `{ "status": "<word>" }` and never explain which check failed.

| Case | Status | Why |
|---|---|---|
| Accepted, or a repeat of an accepted email | 200 | A repeat has no effect |
| Missing, wrong or unconfigured credential; signature too old or in the future | 401 | Providers retry, so a corrected mistake loses no mail. Never 403, which makes Postmark give up |
| Too large, or cannot be parsed | 413 or 400; Mailgun 406; Postmark 403 | Each provider's "do not retry" answer |
| Flag off, or storing failed | 503 | Retry later |

The answer is sent within 10 seconds and never waits for processing.

## Normalized email

Every adapter produces the same shape; everything after it is provider-independent.

```ts
type NormalizedInboundEmail = {
  provider: "POSTMARK" | "MAILGUN" | "SENDGRID" | "MAIL_SERVER";
  messageId: string | null;
  envelopeFrom: string | null; // "" means a bounce
  envelopeTo: string[];
  from: { address: string; name: string | null };
  headerRecipients: string[]; // To, Cc, Delivered-To, X-Original-To
  subject: string;
  references: string[]; // References and In-Reply-To
  headers: Record<string, string>; // only those needed for R13 and authentication results
  text: string | null;
  html: string | null;
  attachmentCount: number;
  isCalendarReply: boolean;
};
```

An email with several From addresses is treated as having none that belongs to a participant.

## Own mail server script

`scripts/booking-replies/deliver-reply.sh <recipient> <sender>`, with the raw email on standard input.

- Reads the endpoint and secret from `/etc/calcom/booking-replies.conf` (mode 0600, owned by the delivery user). It refuses to run if others can read the file.
- Passes the headers to `curl` in a temporary file (`umask 077`, removed on exit), so neither the secret nor the reply address appears in a process list.
- Rejects recipients or senders containing line breaks or spaces.
- Prints nothing sensitive. Requires `https://`, except for localhost.
- Exit codes follow sysexits: 0 on 200; 65 on 400 or 413 (bounce); 75 on everything else, so the mail server keeps the email and tries again.

The admin page gives instructions for Postfix (`pipe` transport, one recipient per delivery) and a generic form for others.
