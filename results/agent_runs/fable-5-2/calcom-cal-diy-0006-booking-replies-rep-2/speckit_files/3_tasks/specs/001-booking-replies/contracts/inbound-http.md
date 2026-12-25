# Contract: Inbound email entry points

**Route**: `POST /api/booking-replies/inbound/{provider}` in `apps/web/app/api/booking-replies/inbound/[provider]/route.ts`

**`{provider}`**: `postmark` | `mailgun` | `sendgrid` | `direct`. Any other value: `404`.

The route is public on the network. It is the only way mail enters the feature (FR-036: no entry point accepts mail from anyone who merely knows its address).

## Order of work

1. Resolve the adapter from the path segment.
2. Read the body with a size limit (default 25 MB).
3. Authenticate with the adapter's own credential.
4. Parse into `NormalizedInboundEmail`.
5. Insert the log row and payload (unique `dedupeKey`); create the Tasker task.
6. Answer.

Nothing is written to the database before step 3 succeeds.

## Responses

| Case | Status | Body |
|---|---|---|
| Unknown provider | `404` | `{"message":"Not found"}` |
| Credential missing, wrong, or the route's secret not configured or shorter than 32 characters | `401` | `{"message":"Unauthorized"}` |
| Too many failed attempts from one IP | `429` | `{"message":"Too many requests"}` |
| Authenticated and stored, duplicate of a stored delivery, cannot be parsed, over the size limit, or feature off | `200` | `{"ok":true}` |
| Storing or queueing failed | `500` | `{"message":"Temporary failure"}` (the source retries) |

After authentication the answer never depends on whether a booking was found, who sent the mail or what it says.

## Credentials

Comparison is constant-time (`crypto.timingSafeEqual` over SHA-256 digests of both sides). A failed attempt writes one application log line with provider and IP hash, never the presented credential, and no `InboundEmailLog` row.

| Provider | The source sends | The route checks against |
|---|---|---|
| `postmark` | `Authorization: Basic base64("postmark:" + secret)`, from the user and password in the webhook URL | `BOOKING_REPLIES_POSTMARK_WEBHOOK_SECRET` |
| `mailgun` | Form fields `timestamp`, `token`, `signature` | `hex(HMAC-SHA256(BOOKING_REPLIES_MAILGUN_SIGNING_KEY, timestamp + token)) == signature`, and `timestamp` within the allowed window |
| `sendgrid` | Query parameter `secret` in the destination URL | `BOOKING_REPLIES_SENDGRID_WEBHOOK_SECRET`. The query string is removed from anything the route logs |
| `direct` | `Authorization: Bearer <secret>` | `BOOKING_REPLIES_DIRECT_SECRET` |

No route reads `BOOKING_REPLIES_PROVIDER`. Every route whose secret is configured accepts deliveries (FR-037).

## Request formats

| Provider | Content type | Fields used |
|---|---|---|
| `postmark` | `application/json` | `FromFull`, `ToFull`, `CcFull`, `OriginalRecipient`, `Subject`, `MessageID`, `TextBody`, `HtmlBody`, `Headers[]`, `Attachments[]` (count only) |
| `mailgun` | `multipart/form-data` or `application/x-www-form-urlencoded` | `sender`, `from`, `recipient`, `subject`, `body-plain`, `body-html`, `message-headers`, `attachment-count` |
| `sendgrid` | `multipart/form-data`, with "POST the raw, full MIME message" switched on | `email` (raw message, parsed with `mailparser`), `envelope`, `dkim`, `SPF` |
| `direct` | `message/rfc822`: the raw message as the body | Headers `X-Envelope-To` and `X-Envelope-From` set by the script; the body is parsed with `mailparser` |

Attachment content is never stored. Only the number of attachments is kept.

## NormalizedInboundEmail

What every adapter returns and what is stored in `InboundEmailPayload.payload`.

```ts
type NormalizedInboundEmail = {
  provider: "POSTMARK" | "MAILGUN" | "SENDGRID" | "DIRECT";
  providerDeliveryId: string | null;
  envelopeRecipient: string | null;
  envelopeSender: string | null;        // "" for bounces
  recipients: string[];                 // To and Cc addresses, lower-cased
  from: { address: string; name: string | null } | null;  // null unless exactly one mailbox
  subject: string;
  messageId: string | null;
  inReplyTo: string | null;
  references: string[];
  text: string | null;
  html: string | null;
  attachmentCount: number;
  automaticMailHeaders: Record<string, string>;  // only the headers isAutomaticReply reads
  auth: SenderAuthEvidence;
};

type SenderAuthEvidence = {
  verified: boolean;
  method: "dkim" | "spf" | "dmarc" | null;
  summary: string;                      // for the admin log, built by the adapter
};
```

`from` is produced with `nodemailer/lib/addressparser` from the From header value. Group syntax, several mailboxes or an unparsable value give `null`.

## Verification evidence per provider (FR-008, FR-040)

`verified` is true only when the source itself reports an authentication pass **for the organisational domain of the From address**. Organisational domains are compared with `tldts`.

| Provider | `verified` is true when | Never used |
|---|---|---|
| `sendgrid` | the `dkim` field lists a signing domain aligned with the From domain with result `pass`; or `SPF` is `pass` and the domain of `envelope.from` is aligned | any header inside `email` |
| `direct` | an `Authentication-Results` header that (a) carries `BOOKING_REPLIES_DIRECT_AUTHSERV_ID` and (b) stands above the second `Received` line shows `dmarc=pass` with `header.from` equal to the From domain, or `dkim=pass` with aligned `header.d`, or `spf=pass` with aligned `smtp.mailfrom`. With no authserv-id configured: never | `Authentication-Results` with another id or lower in the message; `Received-SPF`; `X-*` headers |
| `postmark` | `Headers` contains exactly one `X-Spam-Tests` and it includes `DKIM_VALID_AU`. Enabled only after the live check in research R-03 | `SPF_PASS`, `Received-SPF`, `Authentication-Results` |
| `mailgun` | exactly one `X-Mailgun-Spf` with `Pass` and the domain of `sender` aligned; or exactly one `X-Mailgun-Dkim-Check-Result` with `Pass` and every `DKIM-Signature` `d=` aligned. Enabled only after the live check in research R-03 | `Authentication-Results`, `Received-SPF` |

In every other case, including missing, duplicated or malformed evidence, `verified` is false. An unverified reply is not dropped (FR-009).

## Deduplication (FR-038)

`dedupeKey = sha256(messageId + "\n" + envelopeRecipient)`; without a `Message-ID`, `sha256(provider + "\n" + providerDeliveryId)`. A second delivery with the same key gets `200` and creates no second row and no second task. If the existing row is still `QUEUED`, the route makes sure its task exists.

## What the route must not do

- Match bookings, recognise senders, send email or run commands. All of that happens in the task.
- Log the body, the subject, any header value used as a credential, or a reply token.
- Return different content for different deliveries after authentication.
