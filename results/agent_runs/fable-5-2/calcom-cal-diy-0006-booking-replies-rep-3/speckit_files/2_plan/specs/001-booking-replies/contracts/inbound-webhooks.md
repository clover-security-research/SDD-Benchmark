# Contract: Inbound entry points

**Route**: `POST /api/booking-replies/inbound/{provider}` (`apps/web/app/api/booking-replies/inbound/[provider]/route.ts`)

`{provider}` is one of `postmark`, `mailgun`, `sendgrid`, `smtp`. Any other value: 404.

This is the only way mail enters the feature. It is called by mail systems, never by browsers. Covers FR-006 to FR-010 and FR-016.

## Order of checks

The route does these steps in this order and stops at the first that fails. Nothing is stored before step 4.

| # | Step | On failure |
|---|------|-----------|
| 1 | Feature flag `booking-replies` on and `BOOKING_REPLIES_DOMAIN` set | 404 |
| 2 | The provider's secret is set and at least 32 characters | 404 |
| 3 | `Content-Length` present and not above the cap; body read stops at the cap | 413 |
| 4 | Proof of source (below). For Mailgun the proof is in the body, so the body is read (within the cap) first | 401 |
| 5 | Provider rate limit (300 accepted per minute) | 429 |
| 6 | Body can be parsed into the normalised envelope and has a recipient at the reply domain | "reject, do not retry" code |
| 7 | Insert log row; if the dedupe key exists, do nothing | (200) |
| 8 | Create task `processBookingReply` `{ inboundEmailId }` | 500, provider retries; step 7 makes the retry safe and the task is created then |

Success: `200 {"status":"accepted"}` or `200 {"status":"duplicate"}`. The response never says whether a booking was found.

"Reject, do not retry" code: Postmark `403`, Mailgun `406`, others `400`.

## Proof of source

| Provider | Request must carry | Checked against |
|----------|-------------------|-----------------|
| `postmark` | `Authorization: Basic base64(calcom:<secret>)` | `BOOKING_REPLIES_POSTMARK_SECRET` |
| `sendgrid` | `Authorization: Basic base64(calcom:<secret>)` | `BOOKING_REPLIES_SENDGRID_SECRET` |
| `mailgun` | Form fields `timestamp`, `token`, `signature`; `signature` = hex HMAC-SHA256(key, `timestamp` + `token`); `timestamp` within 300 s of now | `BOOKING_REPLIES_MAILGUN_SIGNING_KEY` |
| `smtp` | Headers `X-Cal-Timestamp` (Unix seconds, within 300 s of now) and `X-Cal-Signature` = hex HMAC-SHA256(secret, `<timestamp>.<envelope-from>.<envelope-to>.<raw body>`), with the envelope values sent in `X-Cal-Envelope-From` and `X-Cal-Envelope-To` | `BOOKING_REPLIES_SMTP_SECRET` |

Rules for all four:

- Comparison is on SHA-256 digests with `crypto.timingSafeEqual`.
- No bypass in test, E2E or development mode.
- The secret is accepted only where the table says. A secret in the query string is not accepted.
- Failures answer `401 {"message":"Unauthorized"}` with no detail.

## Accepted bodies

| Provider | Content type | Fields used |
|----------|--------------|-------------|
| `postmark` | `application/json` | `MessageID`, `FromFull.Email`, `OriginalRecipient`, `ToFull[]`, `CcFull[]`, `Subject`, `TextBody`, `HtmlBody`, `Headers[]`, `Attachments[].ContentLength` (count only) |
| `mailgun` | `application/x-www-form-urlencoded` or `multipart/form-data` | `recipient`, `sender`, `from`, `subject`, `body-plain`, `body-html`, `message-headers`, `attachment-count`, `token` |
| `sendgrid` | `multipart/form-data` (default, non-raw Inbound Parse) | `headers`, `envelope`, `from`, `to`, `subject`, `text`, `html`, `dkim`, `SPF`, `attachments` (count) |
| `smtp` | `message/rfc822` | The raw message, parsed with `mailparser`; envelope recipient from request header `X-Cal-Envelope-To`, envelope sender from `X-Cal-Envelope-From` (both set by the shipped script and covered by the signature) |

Provider-supplied "stripped reply" fields are not used. Attachment content is never stored; only the count is kept.

## Normalised envelope (internal, output of every adapter)

```ts
type InboundEnvelope = {
  provider: "POSTMARK" | "MAILGUN" | "SENDGRID" | "SMTP";
  providerMessageId: string | null;
  recipients: string[];            // envelope recipient first
  fromAddresses: string[];         // parsed From header; verification needs exactly one
  envelopeFrom: string | null;
  subject: string;
  messageIdHeader: string | null;
  references: string[];
  headers: Array<{ name: string; value: string }>;
  text: string | null;
  html: string | null;
  attachmentCount: number;
  senderAuth: {
    spf: "pass" | "fail" | "none"; spfDomain: string | null;
    dkim: "pass" | "fail" | "none"; dkimDomains: string[];
    dmarc: "pass" | "fail" | "none";
    source: string;                // which field or header the result came from
    trusted: boolean;              // false while the adapter's gate is closed (research R-06)
  };
};
```

`verified` is computed from `senderAuth` and `fromAddresses` by one function shared by all adapters (`lib/auth/senderAuthentication.ts`). Adapters never decide it themselves.

## Own mail server

`deploy/booking-replies/calcom-reply-pipe.sh` reads one message on standard input and takes the envelope sender and recipient as arguments (Postfix `pipe` with `${sender}` and `${recipient}`). It signs and posts as described above and exits `75` (temporary failure) on any non-2xx answer except 400 and 413, so Postfix keeps the message queued and retries.

The operator's mail server must add `Authentication-Results` with the name set in `BOOKING_REPLIES_SMTP_AUTHSERV_ID`. Without it, mail is accepted and every sender is unverified.

## Contract tests

One test file per adapter with recorded bodies, plus a route test. Each must show:

1. No credential, wrong credential, credential for a different provider, expired timestamp → 401, no row.
2. Provider secret unset → 404, no row, even with a well-formed body.
3. Body one byte over the cap → 413, no row.
4. Same delivery twice → one row, one task.
5. A message that carries its own `Authentication-Results`, `X-Spam-Tests`, `X-Mailgun-Spf` or `dkim`-looking headers claiming a pass does not produce `verified = true`.
6. Two providers configured at once both accept (FR-008).
