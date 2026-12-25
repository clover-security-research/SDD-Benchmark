# Contract: Inbound Email

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) (D-5, D-6)

This is the external interface the operator's mail setup calls. It is the only way an email reaches Booking Replies. Each path is an HTTPS `POST` to a route under `apps/web/app/api/booking-replies/inbound/[provider]/route.ts`.

## Endpoints

| Path | Provider value | Authentication | Body |
|---|---|---|---|
| `POST /api/booking-replies/inbound/postmark` | `POSTMARK` | HTTP Basic, username/password checked against `BOOKING_REPLIES_POSTMARK_SECRET` | Postmark inbound JSON |
| `POST /api/booking-replies/inbound/mailgun` | `MAILGUN` | HMAC-SHA256 of `timestamp + token`, key `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`; timestamp within 15 minutes | Mailgun inbound form fields |
| `POST /api/booking-replies/inbound/sendgrid` | `SENDGRID` | Basic auth, `BOOKING_REPLIES_SENDGRID_USERNAME` / `BOOKING_REPLIES_SENDGRID_PASSWORD` | SendGrid Inbound Parse multipart form |
| `POST /api/booking-replies/inbound/own-server` | `OWN_SERVER` | HMAC-SHA256 (hex) of `<timestamp>.<rawBody>`, header `x-booking-replies-signature`, key `BOOKING_REPLIES_OWN_SERVER_SECRET`; header `x-booking-replies-timestamp` within 15 minutes | Normalised JSON (below) |

All paths are live at the same time, regardless of which provider is configured for display (FR-033, US5 scenario 3). The configured provider only affects the admin page.

> **Verified** (research D-6): Postmark uses Basic auth in the webhook URL; Mailgun signs `timestamp + token` with the HTTP webhook signing key. SendGrid documents no request signature, so its Basic-auth check is **not confirmed** and stays an open item before beta. The field lists are the minimum the normaliser needs.

## Responses

| Situation | Status | Body | Side effects |
|---|---|---|---|
| Authentication missing or wrong | `401` | `{"error":"unauthorized"}` | None. No record written (research D-6). |
| Timestamp outside window (Mailgun, own-server) | `401` | `{"error":"unauthorized"}` | None. |
| Body not parseable for the provider | `400` | `{"error":"invalid_payload"}` | None. |
| Accepted (new message id) | `200` | `{"status":"accepted"}` | `InboundEmailRecord` created with `QUEUED`; task enqueued. |
| Accepted (duplicate message id) | `200` | `{"status":"duplicate"}` | None beyond existing record. Not enqueued again (FR-027). |
| Internal error writing the record | `500` | `{"error":"temporarily_unavailable"}` | Provider retries. The unique index makes the retry safe. |

Providers retry on non-2xx, so `500` is the correct response for a transient failure. `200` is returned as soon as the record is written, never after processing (FR-036).

## Own-server normalised payload

The operator's own mail server forwards each inbound message as JSON. This shape is what `NormalizedInboundEmail` expects; the other three paths map their payloads onto it.

```json
{
  "messageId": "<unique-id@sender.example>",
  "receivedAt": "2027-02-22T10:00:00Z",
  "from": { "address": "attendee@example.com", "name": "Sam Attendee" },
  "to": ["reply+k3x9q2m7p1t8v5w6y4z0@replies.example.com"],
  "subject": "Re: Your booking [#48213]",
  "inReplyTo": "<booking-email-id@cal.example.com>",
  "references": ["<booking-email-id@cal.example.com>"],
  "text": "CANCEL feeling unwell\n\n> quoted history",
  "html": null,
  "attachmentCount": 0,
  "headers": { "auto-submitted": "no", "precedence": null },
  "auth": { "spf": "pass", "dkim": "pass", "dmarc": "pass" }
}
```

Field rules:
- `messageId` is required. It becomes `providerMessageId` (FR-027).
- `from.address` is required and normalised (trimmed, lowercased).
- `to` must include at least one address on the reply domain for a token match. Others are ignored for matching.
- `text` or `html` must be present. If only `html` is given, it is converted to plain text (FR-005).
- `attachmentCount` is counted, not stored (FR-018).
- `headers` carries only the headers needed for auto-reply detection (`auto-submitted`, `precedence`, `x-autoreply`, `x-autorespond`) and bounce detection.
- `auth` is stored in `authResults`, never used to reject (FR-008).

## Matching order (FR-004)

1. Reply token: local part of an address in `to` that matches `reply+<token>@<reply domain>` and an existing `BookingConversation.token`.
2. Booking number: `[#<number>]` in `subject` matched to a booking. Used when the token is missing or was stripped.
3. Thread reference: `inReplyTo` or `references` matching the `Message-ID` of a booking email Cal.diy sent. Requires the outbound side to record the `Message-ID` of each booking email it sends (**UNVERIFIED**: whether that is already stored; if not, PR 3 adds it).

If the token matches and the booking number disagrees, the token wins and `mismatchNote` is recorded (spec edge case). A reply matching none of these is recorded as `IGNORED` with `UNKNOWN_ADDRESS` and the sender gets the notice in FR-024 when a token was present but unknown; if no token was present at all and nothing matched, no reply is sent (avoids confirming the address exists to an outsider).

## Idempotency

The unique index on `providerMessageId` is the idempotency key. Two deliveries of the same message produce one record, one relayed message and at most one command execution (FR-027, SC-006).

## Non-goals

- Raw MIME upload from the own-server path (research D-4). Follow-up needing approval.
- Sending or receiving attachments (FR-018).
- Any change to outbound sending (FR-038).
