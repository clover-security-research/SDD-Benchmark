# Booking Replies Interface Contracts

## Inbound provider webhook

### Endpoint

`POST /api/webhooks/booking-replies/{provider}`

`provider` is one of `postmark`, `mailgun`, `sendgrid`, or `operator`. A deployment configures the matching provider-specific signing secret/verification key. The operator adapter accepts a documented normalized envelope from a self-managed mail server and requires its configured shared-secret authentication.

Provider adapters validate the provider's request signature or secret, validate the payload shape, and normalize it before calling the booking-replies service. Provider authentication protects the webhook endpoint. Sender SPF/DKIM/DMARC results are stored as diagnostics and do not alone reject a reply.

### Normalized inbound envelope

| Field | Type | Required | Notes |
|---|---|---:|---|
| `provider` | enum | yes | Adapter identity |
| `providerEventId` | string | yes | Stable provider delivery ID used for idempotency |
| `from` | email address | yes | Sender identity used for participant classification |
| `to` | email address | yes | Booking token address or configured inbound recipient |
| `subject` | string | no | Used for booking-number fallback |
| `textBody` | string | no | Preferred plain-text content |
| `htmlBody` | string | no | Converted to plain text if no usable text body exists |
| `attachmentCount` | non-negative integer | yes | Payloads/attachment bytes are never saved or relayed |
| `messageId` | string | no | Current RFC Message-ID |
| `inReplyTo` | string | no | Candidate conversation message reference |
| `references` | string array | no | Candidate conversation message references |
| `authenticationResults` | object/string | no | SPF/DKIM/DMARC diagnostics |
| `automaticReply` | boolean | yes | True for auto-reply/out-of-office/bounce classifications |

The adapter may read the provider's raw message during request processing, but must not persist raw MIME or body content in `InboundEmailRecord`, logs, or durable task payloads. Extracted user text is stored only on `ConversationMessage` after cleanup and size validation.

### Response behavior

| HTTP | Meaning |
|---|---|
| `200` | Accepted, processed, ignored as automatic, or duplicate provider event; safe for provider retries to stop |
| `400` | Invalid/malformed envelope |
| `401` | Provider authentication failed |
| `413` | Request exceeds configured inbound size limit |
| `500` | Transient processing failure; provider may retry using the same event ID |

Processing is idempotent per `(provider, providerEventId)`. Unknown or disabled booking addresses receive one short unavailable notice unless the message is an automatic response, bounce, or duplicate. The endpoint must suppress generated responses to automatic mail and bounces.

## Conversation API

The Conversation is exposed through the existing booking page access model for participants and the existing authenticated booking-detail model for hosts. New endpoints must return only conversation messages and sender identity/content required for the shared conversation. They must not return attendee contact details or hidden booking fields.

### Host and participant read

- `bookings.getConversation({ bookingUid, pageToken? })`
- Returns chronological messages with `id`, `senderName`, `senderEmail` as visible conversation identity, `senderCategory`, `body`, `omittedAttachmentCount`, `createdAt`, and safe command status.
- The authenticated host path uses `BookingAccessService`/existing booking permission rules. The participant path validates the same booking access or seat token used by the booking page.

### Host booking-page send

- `bookings.sendConversationMessage({ bookingUid, body })`
- Requires host booking access. It validates non-empty text and the 10,000-character maximum, then persists and delivers using the same recipient resolution and visibility rules as email-originated messages.
- Uses the signed-in host as the sender; excludes that sender from delivery.

### Preference updates

- Authenticated account settings mutation: update only the current user's `bookingRepliesEnabled` flag.
- Existing event-type update contract: update `EventType.bookingRepliesEnabled` only after the existing owner/team permission check.
- The effective flag is false whenever instance inbound-domain configuration is absent.

### Operator status view

- Admin-only server-rendered page under settings admin routes; no public API is introduced.
- Shows provider, inbound domain, setup guidance, and no more than 50 most recent non-expired inbound status rows.
- Never returns provider signing secrets, HMAC keys, raw message bodies, attachment data, or full reply tokens.

## Outbound booking email behavior

When effective reply settings are enabled, all booking emails use the same derived booking reply address in `Reply-To`, preserve the instance's configured outgoing `From`, and include the booking UID/number in the subject. Relayed emails use the same address and subject identity so a subsequent reply resolves to the same conversation. Exact user-visible copy is localized through `packages/i18n/locales/en/common.json` and related email templates.
