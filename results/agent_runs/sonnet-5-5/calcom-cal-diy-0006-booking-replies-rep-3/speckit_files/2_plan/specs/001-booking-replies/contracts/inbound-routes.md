# Contract: Inbound HTTP routes

All routes are `POST`, live regardless of `BOOKING_REPLIES_PROVIDER` (FR-034), return `200 {"ok":true}` after the record is stored and the task enqueued, `401` on failed authentication (nothing stored), `400` on unparseable payload, `404` if the instance has no inbound domain / flag off. Duplicate deliveries return `200` without re-enqueueing.

| Route | Auth | Payload | Verified-sender signal |
|-------|------|---------|------------------------|
| `/api/inbound-email/postmark` | HTTP Basic, password = `BOOKING_REPLIES_POSTMARK_SECRET` (constant-time) | Postmark inbound JSON (`From`, `FromFull`, `ToFull`, `Subject`, `TextBody`, `HtmlBody`, `StrippedTextReply`, `Headers[]`, `MessageID`, `Attachments[]`) | `Received-SPF: pass` / `Authentication-Results` dkim or spf pass aligned to From domain |
| `/api/inbound-email/mailgun` | `signature = HMAC_SHA256(BOOKING_REPLIES_MAILGUN_SIGNING_KEY, timestamp+token)`; reject if timestamp older/newer than 5 min | multipart/form-data (`sender`, `from`, `recipient`, `To`, `subject`, `body-plain`, `body-html`, `stripped-text`, `message-headers`, `Message-Id`, `attachment-count`) | `X-Mailgun-Dkim-Check-Result` / `X-Mailgun-Spf` = pass |
| `/api/inbound-email/sendgrid?key=<secret>` | `key` equals `BOOKING_REPLIES_SENDGRID_KEY` (constant-time) | multipart/form-data (`from`, `to`, `subject`, `text`, `html`, `headers`, `dkim`, `SPF`, `attachments`, optional raw `email`) | `dkim` pass and/or `SPF` pass for From domain |
| `/api/inbound-email/direct` | `Authorization: Bearer <BOOKING_REPLIES_DIRECT_SECRET>` if set; and/or source IP ∈ `BOOKING_REPLIES_DIRECT_ALLOWED_IPS` if set; if neither configured the route accepts mail but marks it unverified | `Content-Type: message/rfc822`, raw message (max 10 MB) | Verified only when a restriction is configured and passed (FR-036/037) |

Rejection rules (FR-035): secret/key unset ⇒ `401` always; bad signature, stale timestamp ⇒ `401`; body limit exceeded ⇒ `413`. Auth runs before any DB write (SC-010).

Response bodies never echo secrets or message content.

## Admin contract (tRPC `viewer.admin.bookingReplies.get`)
Input: none. Output: `{ provider: "postmark"|"mailgun"|"sendgrid"|"direct"|null, inboundDomain: string|null, routes: {provider, url, configured: boolean}[], instructions: {provider, steps: string[]}, recent: { id, receivedAt, provider, from, subject, status, statusReason, matchedBookingId, matchedBy, senderVerified, authResults }[ ≤50 ] }`. Procedure uses `authedAdminProcedure`; no secret values returned (FR-032, US7-5).
