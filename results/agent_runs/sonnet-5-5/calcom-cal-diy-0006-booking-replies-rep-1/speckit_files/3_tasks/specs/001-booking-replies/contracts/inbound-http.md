# Contract: Inbound HTTP routes

All routes: `POST`, no session, no CSRF cookie. Respond `200 {"ok":true}` within ~1 s after the log row is inserted and the task enqueued; never include booking data in responses. Verification happens before any parsing or database write. Missing configuration → `401`/`403` and nothing is queued (fail closed). Duplicate (same `dedupeKey`) → `200`, nothing queued. Body size limit 10 MB; larger → `413`.

Common normalised result (`InboundMailDto`): `{ messageId?, from, fromName?, to[], cc[], subject, text?, html?, headers (inReplyTo, references, autoSubmitted, precedence, xAutoResponseSuppress, returnPath), authResults, attachmentCount }`.

| Route | Source check | Payload |
|---|---|---|
| `/api/inbound-email/postmark/[secret]` | Path secret equals `POSTMARK_INBOUND_SECRET` (constant-time compare); unset → reject | Postmark inbound JSON (`FromFull`, `ToFull`, `CcFull`, `Subject`, `TextBody`, `HtmlBody`, `Headers`, `Attachments`, `MessageID`) |
| `/api/inbound-email/mailgun` | `timestamp`, `token`, `signature` = HMAC-SHA256(`MAILGUN_SIGNING_KEY`, timestamp+token); timestamp older than 5 min rejected; token replay rejected via dedupe | `multipart/form-data` routes forwarding (`sender`, `from`, `recipient`, `To`, `Cc`, `subject`, `body-plain`, `body-html`, `stripped-text` ignored, `message-headers`, `attachment-count`) |
| `/api/inbound-email/sendgrid/[secret]` | Path secret equals `SENDGRID_INBOUND_SECRET`; unset → reject | Inbound Parse multipart (`from`, `to`, `cc`, `subject`, `text`, `html`, `headers`, `SPF`, `dkim`, `envelope`, `attachments`); raw mode (`email`) parsed with `mailparser` |
| `/api/inbound-email/direct` | Client IP in `BOOKING_REPLIES_DIRECT_TRUSTED_CIDRS`; empty → reject | Body `message/rfc822` (raw message); optional `x-envelope-to` header from the pipe script |

All four routes stay active whatever `BOOKING_REPLIES_PROVIDER` is (FR-022). The instance being off (no inbound domain or flag off) → `200` ignored without queueing (so providers do not retry forever) after the source check passes.

Idempotency: `dedupeKey` per R-13. Retries by providers are therefore safe.
