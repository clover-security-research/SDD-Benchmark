# Inbound Booking Reply Contract

This contract is the application boundary for a supported hosted inbound mail service or an operator-managed MTA. Both transports deliver the original MIME message and envelope metadata to the same versioned endpoint; provider-specific signature validation or MTA forwarding happens at the adapter boundary. Business rules and routing remain in the Booking Replies service.

## Endpoint

`POST /api/email/booking-replies/v1/inbound`

Content type: `application/json`

The request body is limited to a configured maximum before parsing. Apply a stricter decoded-message size limit before MIME parsing. The initial implementation should document the deployed limits in operator setup guidance and reject oversized payloads before processing.

## Authentication

- Authenticate each request with an HMAC-SHA256 signature over the exact request bytes, using the instance's server-only `BOOKING_REPLIES_INBOUND_WEBHOOK_SECRET`.
- Require a timestamp header and reject requests outside the configured replay window.
- Compare signatures with a constant-time comparison.
- Hosted-provider adapters must validate the provider signature before forwarding, or sign the canonical request with the instance webhook secret.
- A self-hosted MTA relay must use the same signed canonical request contract.
- Never return the configured secret from any admin/API response.

## Request envelope

```json
{
  "schemaVersion": 1,
  "provider": "hosted-or-self-hosted-adapter-id",
  "providerMessageId": "opaque-provider-delivery-id",
  "receivedAt": "2026-12-21T12:00:00.000Z",
  "envelopeFrom": "sender@example.net",
  "envelopeTo": "opaque-reply-token@replies.example.com",
  "authenticationResults": {
    "spf": "pass",
    "dkim": "pass",
    "dmarc": "pass"
  },
  "rawMimeBase64": "UmVjZWl2ZWQ6Li4u"
}
```

`provider` is a configured adapter label, not an arbitrary URL or module name. `providerMessageId` must be stable across retries. `authenticationResults` is optional and accepted only from the authenticated adapter; values are sanitized before storage. `rawMimeBase64` contains the original RFC822/MIME message; extracted sender, subject, `Message-ID`, `In-Reply-To`, `References`, body, HTML, and attachment count are derived server-side from the message. The envelope recipient is retained as routing input because some mail relays rewrite MIME recipient headers.

## Processing behavior

1. Reject malformed schema, invalid signature, stale timestamp, invalid configured adapter, or a request over size limits before processing MIME content.
2. Hash the provider plus message ID to claim an idempotency receipt before any command or email side effect. Duplicate receipts return an accepted duplicate result and do not repeat processing.
3. Parse MIME with explicit nesting/header limits. Ignore automatic responses and bounces before routing or sending email.
4. Match a booking in order: reply-address token hash, opaque booking UID in subject, then known `In-Reply-To`/`References` message IDs.
5. Extract the new readable reply as plain text, discard quoted history where recognizable, count but do not store attachments, and reject bodies over 10,000 characters without partial delivery.
6. Store operational status without body or attachment data. Store the extracted text only as a conversation message after it is accepted by feature rules.
7. Apply exact first-word command authorization and lifecycle handling; otherwise apply ordinary message recipient, relay, and daily-cap rules.

## Responses

| Status | Meaning | Retry behavior |
|---|---|---|
| `202 Accepted` | New authenticated delivery accepted for processing, including an ignored automated response or a safely unavailable reply | Do not retry |
| `200 OK` | Duplicate of a previously claimed delivery | Do not retry |
| `400 Bad Request` | Invalid JSON/schema or malformed envelope | Do not retry |
| `401 Unauthorized` | Invalid or stale signature | Do not retry until the sender fixes authentication |
| `413 Payload Too Large` | Request or decoded MIME exceeds configured ingress limits | Do not retry |
| `503 Service Unavailable` | Processing could not claim or persist the idempotency receipt before side effects | Retry with the same provider message ID |

Application-level notices for an unavailable old/unknown reply address, oversized extracted body, or an invalid booking state are sent to the sender only when the inbound message is authenticated and is not itself an automated response or bounce. Notice delivery must be loop-suppressed and idempotent.

## Privacy and retention

- Do not log request bodies, raw MIME, extracted message content, attachment bytes, or unredacted headers.
- Retain the message body only in `BookingReplyMessage` as Conversation content.
- Retain operational routing/authentication/status metadata for 30 days, then delete it.
- Keep only a body-free hashed idempotency receipt beyond that period so provider retries cannot repeat a successful booking action.
- The admin status view returns only the 50 latest records and is accessible to instance administrators.

