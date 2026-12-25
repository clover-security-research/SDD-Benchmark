# Inbound handoff and outbound messages

## Provider handoff

Hosted providers POST to the proposed path `/api/booking-replies/inbound/{provider}`, where the route segment is `postmark`, `mailgun` or `sendgrid`. Direct delivery uses a local pipe helper and a permission-restricted Unix socket. Each trusted adapter normalizes the provider's envelope into the same durable receipt. The adapter sets the actual source from its configured route. Keep envelope recipient, visible To and Cc, visible From, subject, Message-ID, In-Reply-To, References, automated-message markers, provider-reported authentication, plain/HTML parts, attachment count and delivery identifier when present. Ignore provider-specific addresses in Reply-To when classifying the author. Preserve the distinction between authentication reported by the trusted receiver and arbitrary client headers.

| Source | Operator setup and input |
| --- | --- |
| Postmark | Route inbound domain MX to the inbound stream, configure its HTTPS webhook and validate configured webhook credentials. Map JSON addresses, headers, text/HTML bodies and attachment metadata. |
| Mailgun | Configure domain MX and a receiving route forwarding to its HTTPS callback. Verify the Mailgun signature and timestamp against its configured signing key and handle duplicate delivery tokens idempotently. Decode form or multipart fields and message headers. |
| SendGrid Inbound Parse | Configure authenticated receiving domain/MX and Parse destination. Validate an operator-configured credential at the receiving HTTPS gateway before forwarding over a private upstream and decode multipart envelope, headers, bodies or raw MIME and attachment metadata. |
| Postfix or Exim | Configure a local transport/pipe for the inbound recipient domain. Accept raw RFC 5322 message and envelope recipients through an operator-restricted handoff. Restrict its operating-system identity or private connection to the MTA. The public web listener must not infer a trusted MTA from a caller-supplied header. |

Accept active trusted sources concurrently throughout migration. Reject unknown sources before creating work. Return HTTP 200 (local handoff success for the MTA) after durable enqueue or recognition of a duplicate. Unavailable persistence returns a transient delivery failure. Use bounded streaming input and discard attachment bytes during ingestion. Mailgun acceptance must finish in under ten seconds. After acceptance, process asynchronously with one initial attempt and three increasing backoff delays for transient errors. Record permanent failure once exhausted.

## Routing and disposition

1. Resolve a booking token in To/Cc or the inbound envelope. Without one, use the subject booking number; when absent, resolve the original via In-Reply-To/References. Index outgoing booking emails, individual relays and inbound entries. Several consistent references can identify one booking. Conflicting booking references, a supplied unknown token or unresolved routing fail closed.
2. Suppress automated mail (including Auto-Submitted other than “no”, X-Autoreply, vacation responses and delivery status reports) before replying. Count correlated bounce evidence for delivery health. For unresolved or disabled addresses send “This address no longer accepts replies” at most once per incoming message, without booking details.
3. Extract fresh plain text, converting HTML-only input to text, removing quoted history and signatures, then truncate at 10,000 characters. Count dropped attachments and append a separate localized omission notice with correct singular/plural. Ignore an empty body with zero attachments. An attachment-only message may carry the omission. Render all body text as untrusted text.
4. Apply the audience and command rules in [Conversation, booking actions and settings](conversation.md). A booking match resolves the slot only. For hidden-seat mail, use the recipient-specific parent mail reference to retain a private question's audience. If a host reply has lost its private-thread context, require explicit selection before broad delivery.
5. Reserve one of 50 relay allowances per distinct eligible booking message per UTC calendar day. Store the entry even if the limit is reached and privately notify the sender about the distribution limit once. Retries and individual deliveries reuse their message's reservation.

## Message format

| Message | Headers and body |
| --- | --- |
| Enabled booking email | Keep configured From. Set Reply-To to the booking's stable reply+token address at the inbound domain. End the subject with one booking number suffix, e.g. [#48213]. Apply to request, confirmation, reminder, reschedule and cancellation mail for organizers, attendees and guests. Lazily provision the same address for older bookings. |
| Relay | Use the author's display name followed by “via Cal.diy” at the configured From mailbox, the stable Reply-To and a separate To per permitted recipient except the sender. Use a recipient-specific Message-ID and retain private thread context for replies. Never place other recipients in Cc/Bcc. |
| Relay body | Clean text and attachment notice, followed by title, time, location, permitted recipient-specific booking/reschedule links and “In this conversation”. List visible names/addresses. Describe hidden participants only by role. Pending decision links require owner authority. |
| Disabled outbound or missing inbound domain | Follow the existing booking-mail transport, sender and reply behavior. |
| Failure explanation | Deliver privately. Include only details and actions allowed for the recipient, use generic text for outsiders, and suppress automated loops. |
