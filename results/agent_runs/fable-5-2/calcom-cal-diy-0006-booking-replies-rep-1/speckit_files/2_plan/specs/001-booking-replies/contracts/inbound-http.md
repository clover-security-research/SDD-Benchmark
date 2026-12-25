# Contract: Inbound mail endpoints

**Feature**: `001-booking-replies` | Requirements: FR-035 to FR-039, FR-032, FR-042

Route file: `apps/web/app/api/booking-replies/inbound/[provider]/route.ts`. Method `POST` only. `provider` is one of `postmark`, `mailgun`, `sendgrid`, `smtp`; anything else is 404.

## Order of work in the request

1. Refuse a body larger than 10 MB (by `Content-Length`, and again while reading) with 413.
2. Check the path's credential (table below). A path with no credential configured, or one shorter than 32 characters, fails this step for every request.
3. If `BOOKING_REPLY_DOMAIN` is unset or the `booking-replies` flag is off: answer 200 and stop. Nothing is stored.
4. Normalise the delivery into the common shape (below) and compute `dedupeKey`.
5. In one transaction insert `InboundEmail` (status `QUEUED`) and `InboundEmailPayload`. If `dedupeKey` already exists: answer 200 and stop.
6. Create the tasker task `processInboundEmail` with payload `{ "inboundEmailId": "<id>" }`.
7. Answer 200.

No booking is read or changed in the request. Target: answer within 10 seconds (FR-039).

## Responses

| Status | When | Body |
|---|---|---|
| 200 | Accepted, duplicate, or feature off | `{}` |
| 400 | Body cannot be parsed for this provider (`406` for Mailgun, which stops its retries) | `{ "message": "Invalid payload" }` |
| 401 | Credential missing, wrong or not configured; stale timestamp | `{ "message": "Unauthorized" }` |
| 404 | Unknown provider | |
| 413 | Body over 10 MB | |

The 401 body is the same for every cause. Nothing is stored, logged with content, processed or answered by email for a 401 (FR-036).

## Credentials

| Path | Request carries | Checked against |
|---|---|---|
| `postmark` | `Authorization: Basic …` | password = `BOOKING_REPLY_POSTMARK_SECRET` (any user name) |
| `sendgrid` | `Authorization: Basic …` | password = `BOOKING_REPLY_SENDGRID_SECRET` (any user name) |
| `mailgun` | form fields `timestamp`, `token`, `signature` | `signature` = hex HMAC-SHA256(`BOOKING_REPLY_MAILGUN_SIGNING_KEY`, `timestamp + token`); `timestamp` at most 24 hours old |
| `smtp` | headers `X-Cal-Timestamp` (Unix seconds), `X-Cal-Signature: sha256=<hex>` | hex HMAC-SHA256(`BOOKING_REPLY_SMTP_SECRET`, `"<timestamp>.<raw body>"`); timestamp within 5 minutes |

All comparisons are constant-time. For `postmark` and `sendgrid` the check happens before the body is read. For `mailgun` and `smtp` the body is read (within the size cap) and then checked.

## Request bodies

| Path | Content type | Fields used |
|---|---|---|
| `postmark` | `application/json` | `FromFull`, `ToFull`, `CcFull`, `BccFull`, `OriginalRecipient`, `Subject`, `MessageID`, `TextBody`, `HtmlBody`, `Headers[]`, `Attachments.length` |
| `sendgrid` | `multipart/form-data` (default, not raw, mode) | `from`, `to`, `cc`, `subject`, `text`, `html`, `headers`, `envelope`, `dkim`, `SPF`, `attachments` |
| `mailgun` | `application/x-www-form-urlencoded` or `multipart/form-data` | `from`, `sender`, `recipient`, `To`, `Cc`, `subject`, `body-plain`, `body-html`, `message-headers`, `attachment-count`, `timestamp`, `token`, `signature` |
| `smtp` | `message/rfc822` | the raw message, as the mail server received it, including its `Authentication-Results` header |

Attachment parts are never read into storage; only their number is kept.

## Common shape after normalisation

```ts
type NormalizedInboundEmail = {
  provider: "POSTMARK" | "MAILGUN" | "SENDGRID" | "SMTP";
  from: { address: string; name: string | null }[]; // parsed From header
  to: string[];
  cc: string[];
  bcc: string[];
  envelopeFrom: string | null;
  envelopeTo: string[];
  subject: string | null;
  messageId: string | null;
  inReplyTo: string | null;
  references: string[];
  text: string | null;
  html: string | null;
  attachmentCount: number;
  autoHeaders: Record<string, string>; // the headers listed in research D16
  auth: {
    verifiedFromDomain: boolean; // research D8
    spf?: string;
    dkim?: { domain: string; result: string }[];
    dmarc?: string;
    basis?: string;
  };
};
```

## Hand-off for a self-hosted mail server

Shipped in `deploy/booking-replies/`:

- `cal-reply-handoff.sh`: reads one message on standard input and posts it to `<instance URL>/api/booking-replies/inbound/smtp` with the two headers above. Reads the instance URL and the secret from a root-readable config file, or from `CAL_URL` and `CAL_SECRET` in its environment. Refuses messages over 10 MB. Exit code 0 on 2xx, 75 otherwise.
- `README.md`: pipe transport setup for Postfix and Exim, routing `<local>` and `<local>+*` at the reply domain to the script, and the requirement that the mail server adds an `Authentication-Results` header with the authserv-id named in `BOOKING_REPLY_SMTP_AUTHSERV_ID` (for example through OpenDKIM/OpenDMARC or Rspamd) and removes any such header that arrives from outside.

## Clean-up endpoint

`GET /api/cron/booking-replies-cleanup`, guarded like `calendar-subscriptions-cleanup` (`CRON_API_KEY` or `Bearer CRON_SECRET`), scheduled daily in `apps/web/vercel.json`. Deletes `InboundEmail` rows older than 30 days and `InboundEmailPayload` rows older than 7 days. Response: `{ "deletedInboundEmails": n, "deletedPayloads": n }`.
