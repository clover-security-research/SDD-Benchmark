# Contract: Inbound email channels

**Covers**: FR-037 to FR-041, US7, and the inbound half of FR-005, FR-008, FR-031.

All channels live under `apps/web/app/api/booking-replies/inbound/` as App Router `route.ts` files, and each is wrapped in `defaultResponderForAppDir`. Every route follows the same steps:

1. **Channel configured?** If the channel's env vars are missing, return `404 {}` without logging anything and without parsing the body (FR-040).
2. **Authenticate** with `safeCompare` (constant time, FR-039). On failure, return `401 {}`. Nothing is logged to `InboundEmailLog`, nothing is processed, no notice is sent, and only `{ channel, reason }` goes to the app log.
3. **Size guard**: if the body is larger than 10 MB, return `413`.
4. **Normalise** the request into an [`InboundEmail`](#normalised-inboundemail). Reply text is stripped and truncated here, and attachments are only counted.
5. **Log**: insert an `InboundEmailLog` row with status `QUEUED` and metadata only.
6. **Dispatch**: call `BookingRepliesTasker.processInboundEmail({ logId, email })`. The sync fallback runs inside `after()`.
7. **Return `200 { ok: true }`** within 5 seconds (FR-038).

If parsing fails after authentication succeeded, the route still logs a `FAILED` row with `error = parse_error` and returns `200`. Returning 200 stops the provider from retrying a message that can never be parsed. The one exception is the MTA channel, which returns `400`, so that Postfix bounces the message back to the sender.

---

## Postmark: `POST /api/booking-replies/inbound/postmark`

**Auth**: `Authorization: Basic base64(user:password)`. Both values are compared with `safeCompare` against `BOOKING_REPLIES_POSTMARK_USER` and `BOOKING_REPLIES_POSTMARK_PASSWORD`. The operator puts the credentials into the inbound webhook URL, `https://user:pass@host/api/booking-replies/inbound/postmark`.

**Body**: Postmark inbound JSON (`application/json`). Fields used:

| Postmark field | → InboundEmail |
|---|---|
| `FromFull.Email`, `FromFull.Name` | `from.email`, `from.name` |
| `ToFull[].Email`, `CcFull[].Email`, `OriginalRecipient` | `recipients[]` |
| `Subject` | `subject` |
| `MessageID` header (from `Headers[]` `Message-ID`) | `messageId` |
| `Headers[]` `In-Reply-To`, `References` | `inReplyTo`, `references[]` |
| `TextBody` / `HtmlBody` | input for reply extraction |
| `Attachments.length` | `omittedAttachmentCount` |
| `Headers[]` `Auto-Submitted`, `Precedence`, `X-Autoreply`, `List-Id`, … | `autoReplySignals` |
| topmost `Headers[]` `Authentication-Results`, `Received-SPF` | `authResults` |

---

## Mailgun: `POST /api/booking-replies/inbound/mailgun`

**Auth**: form fields `timestamp`, `token` and `signature`, checked in this order:
1. `hex(HMAC_SHA256(BOOKING_REPLIES_MAILGUN_SIGNING_KEY, timestamp + token))` must equal `signature`, compared with `safeCompare`.
2. `|now − timestamp| ≤ 300 s`.
3. `token` must not have been seen before. The route inserts `InboundEmailLog.providerNonce = "mailgun:" + token`. A unique-constraint violation means a replay, and the route returns `406`, which Mailgun treats as "do not retry". Nothing is processed.

**Body**: `multipart/form-data` or `application/x-www-form-urlencoded` from the Mailgun Routes "forward" action. Fields used: `sender`, `from`, `recipient`, `To`, `Cc`, `subject`, `Message-Id`, `In-Reply-To`, `References`, `body-plain`, `body-html`, `attachment-count`, `message-headers` (JSON array of header pairs, used for the auto-reply signals and the topmost `Authentication-Results`), `X-Mailgun-Spf`, `X-Mailgun-Dkim-Check-Result`.

---

## SendGrid Inbound Parse: `POST /api/booking-replies/inbound/sendgrid/[key]`

**Auth**: the `[key]` path segment must equal `BOOKING_REPLIES_SENDGRID_KEY`, compared with `safeCompare`. Because the key is in the URL, the route never logs `request.url`.

**Body**: `multipart/form-data` in default (parsed) mode. Fields used: `headers` (raw header block), `from`, `to`, `cc`, `envelope` (JSON `{to:[],from}`), `subject`, `text`, `html`, `attachments` (count), `SPF`, `dkim` (e.g. `{@example.com : pass}`).
- If the operator turned on "POST the raw, full MIME message", the `email` field holds raw MIME. It is parsed with `postal-mime` in the same way as the MTA channel. In that mode authentication results come only from the `SPF` and `dkim` fields, never from headers inside the message.

---

## Own mail server (MTA): `POST /api/booking-replies/inbound/mta`

**Auth**: `Authorization: Bearer <secret>`, compared with `safeCompare` against `BOOKING_REPLIES_MTA_SECRET`.

**Body**: `Content-Type: message/rfc822`, the raw message exactly as the MTA delivered it. It is parsed with `postal-mime`. The optional header `X-Cal-Envelope-Recipient` carries the envelope recipient (Postfix `${recipient}`), which is added to `recipients[]`.

**Authentication results (FR-041)**: only `Authentication-Results` headers whose authserv-id (the first token before `;`) equals `BOOKING_REPLIES_MTA_AUTHSERV_ID`, compared case-insensitively, are used. All others are ignored. If that env var is unset, the sender is unverified.

**Responses** (the pipe script maps them to Postfix exit codes):

| HTTP | Meaning | Script exit |
|---|---|---|
| 200 | accepted | 0 |
| 400 | unparseable | 65 (EX_DATAERR, bounce) |
| 401 / 404 | bad secret / channel off | 77 (EX_NOPERM, bounce) |
| 413 | too large | 65 |
| 5xx / network | transient | 75 (EX_TEMPFAIL, Postfix retries) |

### Shipped pipe script: `packages/features/booking-replies/scripts/cal-booking-replies-pipe.sh`

```
Usage (Postfix master.cf):
  calreplies unix - n n - 10 pipe
    flags=Rq user=calreplies argv=/usr/local/bin/cal-booking-replies-pipe.sh ${recipient}

Environment / config:
  CAL_URL          base URL of the Cal.diy instance (required)
  CAL_SECRET_FILE  path to a file containing BOOKING_REPLIES_MTA_SECRET (default /etc/cal-booking-replies/secret, mode 0400)
Behaviour:
  reads stdin → curl --fail-with-body --max-time 30 -H "Authorization: Bearer $(cat "$CAL_SECRET_FILE")"
  -H "Content-Type: message/rfc822" -H "X-Cal-Envelope-Recipient: $1" --data-binary @- "$CAL_URL/api/booking-replies/inbound/mta"
  maps HTTP status to sysexits as in the table above
```

Rotating the secret: write the new value into `BOOKING_REPLIES_MTA_SECRET` and into the secret file, then restart the app. Mail that is in flight during the switch gets a 401 and bounces back to the sender. To avoid that, do the switch while Postfix is holding mail (`postsuper -h ALL`, then `postsuper -H ALL`). The admin page shows these steps.

---

## Normalised `InboundEmail`

Defined in `packages/features/booking-replies/lib/inbound/InboundEmail.ts` as a zod schema. It is also the Trigger.dev task payload schema, so it must stay small and must not contain raw MIME.

```ts
InboundEmail = {
  channel: "POSTMARK" | "MAILGUN" | "SENDGRID" | "MTA";
  from: { email: string /* lower-cased */; name: string | null };
  recipients: string[];               // To + Cc + envelope recipient, lower-cased, deduped
  subject: string;                    // ≤ 998 chars
  messageId: string | null;           // angle brackets stripped
  inReplyTo: string | null;
  references: string[];               // ≤ 50 entries
  replyText: string;                  // already quote/signature-stripped, HTML→text, ≤ 10_000 chars
  replyTextTruncated: boolean;
  omittedAttachmentCount: number;
  isAutoReply: boolean;               // computed from autoReplySignals in the adapter
  autoReplyReason: string | null;
  authResults: {
    verified: boolean;
    dmarc: string | null;
    spf: { result: string; domain: string | null } | null;
    dkim: { result: string; domain: string | null }[];
    raw: string[];                    // authentication header values only (≤ 4 KB total)
  };
  receivedAt: string;                 // ISO
}
```

## Matching rules (consumed by `InboundReplyProcessingService`)

1. **Token**: any `recipients[]` entry that matches `^reply\+([a-z2-7]{20})@<inbound domain>$` (case-insensitive). If the token is found, `matchedBy = TOKEN`. If the token is unknown, the reply is unmatched and gets the "no longer accepts replies" notice, throttled on scope `token:<hash>`.
2. **Booking number**: the regex `\[#(\d{1,10})\]` on `subject`, last occurrence wins. The booking must exist and have Booking Replies enabled. `matchedBy = BOOKING_NUMBER` (weak).
3. **Thread**: `inReplyTo` and then `references[]` (newest first) matching `^b\.([a-z2-7]{16})\.[^@]+@<inbound domain>$`. `matchedBy = THREAD` (weak).
4. No match, or matched but Booking Replies is off for that booking: notice (FR-006), log `PROCESSED`/`unmatched|disabled`, nothing is saved.

These steps run first, in this order: auto-reply check (log `IGNORED`), then duplicate check (log `IGNORED`/`duplicate`), then empty-text check (log `IGNORED`/`empty`). Matching happens only after all three pass.
