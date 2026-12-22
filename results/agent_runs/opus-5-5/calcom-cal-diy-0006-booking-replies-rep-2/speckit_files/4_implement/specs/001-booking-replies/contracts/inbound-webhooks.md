# Contract: Inbound reply webhooks

**Feature**: `001-booking-replies` | Requirements: FR-005, FR-009, FR-013, FR-027 – FR-031, FR-035, FR-036 | Research: R6, R10, R11

One App Router route serves all four inbound paths:

```text
POST {WEBAPP_URL}/api/booking-replies/inbound/{provider}
provider ∈ { postmark, mailgun, sendgrid, mta }
File: apps/web/app/api/booking-replies/inbound/[provider]/route.ts
Wrapped with defaultResponderForAppDir (apps/web/app/api/defaultResponderForAppDir.ts)
```

## 1. Common behaviour (all providers)

| Step | Rule |
|---|---|
| 1 | An unknown `{provider}` returns **404**. |
| 2 | If `BOOKING_REPLIES_INBOUND_DOMAIN` is unset, or the credential env var for this path is unset, return **404** without reading the body (FR-029, FR-032). No log row is written, so unauthenticated traffic cannot fill the log. |
| 3 | Check the credential (§2) **before** parsing the body, where the credential is in headers. For Mailgun the signature fields are in the form body, so the form is parsed first with a 25 MB cap. On failure return **401**, write an `InboundEmailLog` row (`status=REJECTED`, `statusReason=BAD_CREDENTIAL\|STALE_SIGNATURE\|REPLAYED`, provider, time only) and do not queue anything. |
| 4 | Bodies over **25 MB** return **413**. Unparseable bodies return **400** with log `REJECTED/PARSE_ERROR`. |
| 5 | Normalise to `InboundEmail` (§4). Compute `dedupeKey` (research R11). |
| 6 | If a `Task` with `(referenceUid=dedupeKey, type=bookingReplyInbound)` exists, or a `BookingReplyMessage.dedupeKey` matches: log `IGNORED/DUPLICATE` and return **200**. |
| 7 | In one transaction, insert `InboundEmailLog(status=QUEUED)` and `tasker.create("bookingReplyInbound", { logId, email }, { referenceUid: dedupeKey })`. Return **200** with body `{"status":"queued"}`. |
| 8 | Target latency is p95 < 1 s and hard < 10 s (FR-031). The route performs no booking lookups. |
| 9 | Never log: request body, `authorization` header, Mailgun `signature`/`token`, credentials, reply tokens (FR-036). Recipient addresses are logged only in masked form. |

Response codes are chosen so that providers retry only transient failures:

| Code | Meaning | Provider behaviour |
|---|---|---|
| 200 | Accepted (queued or duplicate) | No retry |
| 400 | Malformed payload | Provider may retry; harmless |
| 401 | Bad credential | Logged, no processing |
| 404 | Path not configured or unknown | No processing |
| 413 | Too large | No processing |
| 5xx | DB or queue unavailable | Provider retries (Postmark, Mailgun, SendGrid all retry on 5xx; the MTA script returns EX_TEMPFAIL) |

## 2. Credentials (FR-029)

All comparisons use `timingSafeEqual(sha256(a), sha256(b))`.

| Provider | Env var | Credential carried in | Verification |
|---|---|---|---|
| `postmark` | `BOOKING_REPLIES_POSTMARK_SECRET` | `Authorization: Basic base64("cal:" + secret)`. Configured in Postmark as `https://cal:<secret>@host/api/booking-replies/inbound/postmark`. | The password part equals the secret. The username is ignored. |
| `mailgun` | `BOOKING_REPLIES_MAILGUN_SIGNING_KEY` | Form fields `timestamp`, `token`, `signature` | `hex(HMAC_SHA256(key, timestamp + token)) == signature`. `abs(now − timestamp) ≤ 300 s`, else `STALE_SIGNATURE`. `token` must not already exist as `InboundEmailLog.providerRequestId` for MAILGUN, else `REPLAYED`. |
| `sendgrid` | `BOOKING_REPLIES_SENDGRID_SECRET` | `Authorization: Basic …` as for Postmark | As for Postmark. |
| `mta` | `BOOKING_REPLIES_MTA_SECRET` | `Authorization: Bearer <secret>` | Equals the secret. |

Each path is active iff its env var is set, independent of `BOOKING_REPLIES_PROVIDER` (FR-030).

## 3. Accepted request formats

### 3.1 Postmark: `Content-Type: application/json`

The fields read are below; the others are ignored. The zod schema lives in `packages/features/booking-replies/lib/inbound/postmark.ts`.

```jsonc
{
  "MessageID": "string",                 // → providerRequestId
  "From": "string", "FromFull": { "Email": "string", "Name": "string" },
  "ToFull": [{ "Email": "string" }], "CcFull": [{ "Email": "string" }],
  "OriginalRecipient": "string",         // envelope recipient
  "Subject": "string",
  "TextBody": "string", "HtmlBody": "string",
  "Headers": [{ "Name": "string", "Value": "string" }],   // Message-ID, In-Reply-To, References, Auto-Submitted, Authentication-Results, …
  "Attachments": [{ "Name": "string", "ContentLength": 0 }]  // counted only; Content is discarded unread
}
```

### 3.2 Mailgun: `multipart/form-data` (Route action `forward()`)

The fields read are `recipient`, `sender`, `from`, `To`, `Cc`, `subject`, `body-plain`, `body-html`, `message-headers` (a JSON array of `[name, value]`), `Message-Id`, `In-Reply-To`, `References`, `attachment-count`, `timestamp`, `token` and `signature`. Attachment file parts are not read.

### 3.3 SendGrid Inbound Parse: `multipart/form-data`, **"POST the raw, full MIME message" enabled**

The fields read are `email` (raw RFC 5322 message, parsed with `postal-mime`), `envelope` (JSON `{ to: string[], from: string }`), `SPF` and `dkim` (copied into `authResults`). A request without `email`, meaning parsed mode is configured, returns **400**, and the admin page's instructions call this out.

### 3.4 Own mail server (`mta`): `Content-Type: message/rfc822`

The body is the raw message as received by the MTA, parsed with `postal-mime`. Optional headers set by the shipped script are `X-Cal-Envelope-To` (the envelope recipient, from Postfix `${original_recipient}` or Exim `$local_part@$domain`) and `X-Cal-Envelope-From`.

## 4. Normalised `InboundEmail` (internal; the task payload)

```ts
// packages/features/booking-replies/lib/inbound/types.ts
type InboundEmail = {
  provider: "POSTMARK" | "MAILGUN" | "SENDGRID" | "MTA";
  providerRequestId: string | null;
  messageId: string | null;            // normalised: lowercased, angle brackets stripped
  inReplyTo: string[];                 // In-Reply-To ids
  references: string[];                // References ids
  from: { address: string; displayName: string | null }; // displayName is NEVER shown (D8)
  to: string[]; cc: string[]; envelopeTo: string[];      // lowercased bare addresses
  subject: string;                     // ≤ 998 chars
  text: string | null;                 // ≤ 256 KB
  html: string | null;                 // ≤ 256 KB
  attachmentCount: number;
  autoReplySignals: {                  // raw values; evaluated in the processor (R17)
    autoSubmitted?: string; xAutoreply?: boolean; xAutoResponseSuppress?: string;
    precedence?: string; listId?: boolean; listUnsubscribe?: boolean;
    returnPathEmpty?: boolean; contentTypeReport?: boolean;
  };
  authResults: { spf?: string; dkim?: string; dmarc?: string; raw?: string } | null; // log only (FR-013)
  receivedAt: string;                  // ISO
};
```

Task payload (`packages/features/tasker/tasker.ts` `TaskPayloads["bookingReplyInbound"]`):

```ts
{ logId: string; email: InboundEmail }
```

The task config is `maxAttempts: 3` with linear backoff (R11). The handler (`packages/features/tasker/tasks/bookingReplyInbound.ts`) parses the payload with zod and calls `getInboundReplyProcessor().process(payload)`. It throws to trigger a retry only on transient errors (DB, SMTP). Permission and state outcomes are terminal and never throw.

## 5. Processing outcomes (what the sender observes)

| Situation | Saved message | Relay | Command | Notice to sender | Log status |
|---|---|---|---|---|---|
| Auto-reply or bounce (FR-009) | no | no | no | **none** | IGNORED/AUTO_REPLY |
| Sender over 20/h | no | no | no | none | IGNORED/SENDER_RATE_LIMIT |
| Unmatched, or booking inactive (FR-024) | no | no | no | "This address no longer accepts replies" (≤ 5/day/sender) | IGNORED/UNMATCHED or INACTIVE |
| Empty after stripping | no | no | no | none | IGNORED/EMPTY_AFTER_STRIP |
| Message (any sender) | yes | per FR-019 (unless 50/day reached) | — | none | PROCESSED |
| Misspelt keyword (D9) | yes | yes | no | typo notice listing keywords | PROCESSED |
| Command allowed by FR-012 and executable | yes (with outcome) | **no**; the command's own standard emails go out | executed | none (standard emails suffice) | PROCESSED |
| Command refused (matrix, fallback match, or state) | yes (as a message, outcome REFUSED) | yes, as a message per FR-019 | no | refusal notice (FR-025, see [outbound-email.md](./outbound-email.md) §3) | PROCESSED |

**Note on refused commands**: FR-012 says a refused command "is handled as a message". The text is therefore saved and relayed to the recipients that sender may reach. An OUTSIDE or fallback-matched sender reaches the host only.
