# Contract: Inbound Booking Reply Webhook

## Route

`POST /api/webhooks/booking-replies/{provider}`

Supported `{provider}` values are `postmark`, `mailgun`, `sendgrid`, and `custom`. The route is public to provider delivery but every request must pass provider-specific authentication before the application trusts message fields. `custom` is for an operator-controlled mail server that forwards the documented normalized envelope using a configured shared secret over HTTPS.

## Provider adapter boundary

Each adapter accepts the provider's native representation, validates it, then returns this internal envelope. The internal envelope is not a requirement that hosted providers send identical JSON.

```ts
type NormalizedInboundEmail = {
  provider: "POSTMARK" | "MAILGUN" | "SENDGRID" | "CUSTOM";
  providerMessageId: string;
  from: { address: string; name?: string };
  to: string[];
  subject: string;
  messageId?: string;
  inReplyTo?: string[];
  references?: string[];
  textBody?: string;
  htmlBody?: string;
  strippedTextReply?: string;
  attachmentCount: number;
  receivedAt?: string;
  authenticationResults?: string[];
  autoSubmitted?: string;
  precedence?: string;
};
```

The adapter validates bounded field sizes and attachment count and discards attachment bytes. Signature verification for signed provider requests must use the exact raw request representation required by that provider before framework parsing mutates it. Provider credentials and custom shared secrets are read only from server configuration.

## Custom mail-server payload

The operator mail-server forwarder sends `application/json` matching the normalized envelope, excluding `provider` (the route supplies `CUSTOM`). It includes the unique provider message identifier and the original threading headers when available. The route requires a constant-time verified shared-secret header configured by the operator. The secret must not be logged or included in status responses.

## Processing and response

1. Authenticate the provider request and validate the provider name/content type.
2. Normalize and persist a body-free `InboundEmailRecord` using `(provider, providerMessageId)` idempotency.
3. For a duplicate identifier whose work is already scheduled or completed, return success without scheduling another message or command. If a previous delivery persisted the receipt but failed before durable handoff, safely resume that handoff.
4. Match recipient token, subject booking UID, then known thread reference; extract text and persist an accepted Conversation message before acknowledging. Ambiguous/conflicting matches are recorded as `UNMATCHED`; disabled and ignored mail receive their own status and do not persist body content.
5. Schedule command/relay work using the persisted Conversation message ID only, then return `200 OK` after durable handoff. If persistence or handoff fails, return a retryable server error; malformed or unauthenticated requests return `400` or `401`/`403` without persisting mail content.
6. No response echoes participant addresses or message content.

The processor treats out-of-office/automatic responses and bounces as ignored. It does not trust a provider's sender address for command authorization until the provider request itself is authenticated and the sender mailbox is mapped to the booking.

## Operational data

The route may log provider, status, and a correlation ID only. Do not log raw request bodies, MIME headers, attachment content, or message text. `InboundEmailRecord` contains no body fields and is deleted after 30 days. The admin view returns only the 50 newest rows and redacts reply tokens from destinations.
