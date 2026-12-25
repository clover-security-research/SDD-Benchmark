# Contract: Inbound Reply Routes

**Feature**: 001-booking-replies | Implements FR-030 to FR-032, FR-040 | Plan slice 3

All routes are `POST` under `apps/web/app/api/booking-replies/inbound/`. Every route follows the same steps:

1. Authenticate with the provider's mechanism. On failure return `401` and do not parse or store the body (FR-031).
2. Parse the provider payload into a `NormalizedInbound` (below).
3. Insert an `InboundEmail` row with status `QUEUED`, using the unique key `(provider, providerMessageId)`. A duplicate insert returns `200` and marks the duplicate as `IGNORED` with reason `DUPLICATE` (FR-023).
4. Enqueue `booking-replies.process-inbound` with the inbound id.
5. Return `200` with an empty JSON body. Do not wait for processing (FR-040).

Routes never return booking details, so a response reveals nothing about bookings (FR-036).

## Routes

| Route | Provider | Request format | Auth | Success | Failure |
|-------|----------|----------------|------|---------|---------|
| `/api/booking-replies/inbound/postmark` | Postmark inbound webhook | JSON | HTTP Basic, credentials from `BOOKING_REPLIES_POSTMARK_USER` and `BOOKING_REPLIES_POSTMARK_PASSWORD`, constant-time compare | `200` | `401` bad credentials; `400` unparseable; `413` over size cap |
| `/api/booking-replies/inbound/mailgun` | Mailgun inbound route | `multipart/form-data` | Signature: `HMAC-SHA256(key = BOOKING_REPLIES_MAILGUN_SIGNING_KEY, timestamp + token)` equals `signature`. Reject if timestamp older than 10 minutes | `200` | `401` bad signature or replayed token; `400`; `413` |
| `/api/booking-replies/inbound/sendgrid?secret=<value>` | SendGrid Inbound Parse | `multipart/form-data` | Query secret from `BOOKING_REPLIES_SENDGRID_SECRET`, constant-time compare | `200` | `401`; `400`; `413` |
| `/api/booking-replies/inbound/direct` | Operator's own mail server | Raw RFC 5322 message (`message/rfc822`) | None (FR-032). Gates: body size cap, per-IP rate limit (`checkRateLimitAndThrowError`), message is ignored unless a reply token matches | `200` | `400` unparseable; `413` over size cap; `429` rate limited |

Size cap for all routes: 2 MB per request (the spec caps stored text at 10,000 characters; the request cap is for protection only).

Routes that are not configured (missing env value) return `404`, so an unconfigured provider reveals nothing. The feature flag and inbound domain are checked the same way (FR-029): when off, routes return `404`.

Provider switching (FR-030, SC-007): all four routes stay active whenever the feature is on, regardless of which provider the admin page labels as configured.

## NormalizedInbound

```ts
type NormalizedInbound = {
  provider: "POSTMARK" | "MAILGUN" | "SENDGRID" | "DIRECT";
  providerMessageId: string;        // provider id, or Message-ID header for DIRECT
  receivedAt: Date;
  fromAddress: string;              // lower-cased envelope/From address
  recipients: string[];             // lower-cased; reply addresses, including reply+<token>@domain
  inReplyTo: string | null;         // In-Reply-To header
  subject: string | null;
  textBody: string | null;          // text/plain part, or null
  htmlBody: string | null;          // used only when textBody is null (FR-005)
  attachmentCount: number;          // dropped, reported in relay (FR-024)
  authResults: Record<string, string> | null; // stored only (FR-035)
  autoSubmitted: boolean;           // Auto-Submitted header, out-of-office, bounce detection (FR-020)
  rawSizeBytes: number;
};
```

Parsing rules:

- Postmark: `MessageID`, `From`, `To`, `ToFull[]`, `Subject`, `TextBody`, `HtmlBody`, `Attachments[]`, `Headers[]`.
- Mailgun: `Message-Id`, `sender`, `recipient`, `subject`, `body-plain`, `body-html`, `attachment-count`, `In-Reply-To` in message headers.
- SendGrid: `headers`, `from`, `to`, `subject`, `text`, `html`, `attachments`, `envelope`. The Message-ID comes from the headers block.
- Direct: full MIME parse. Use the approved parser (research R-4). `Message-ID` header is the provider id. If missing, use a SHA-256 hash of the raw body.

## Error handling

- Parse failures return `400` and create no `InboundEmail` row, because nothing usable was received.
- Database insert failure returns `500`, so the provider retries. The dedup key makes a retry safe.
- Logs: provider, status code, and ids only. Never bodies, subjects, or addresses (FR-038).

## Tests (contract level)

- Each route: valid auth succeeds; invalid auth returns `401` and writes no row (FR-031).
- Duplicate delivery returns `200` and creates no second processed row (FR-023).
- Route returns before processing runs: the test enqueues with a fake tasker and asserts the response is sent before the task runs.
- Unconfigured route returns `404`.
