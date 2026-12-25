# Mail interfaces

## Address grammar and routing

Collection envelopes use `<collection-slug>-<10 random lowercase alphanumerics>[+<page>]@<inbound-domain>`. Store the assigned base address so a subsequent collection rename preserves routing. A page suffix accepts the existing ten-character, case-sensitive document URL ID alone or the full document slug. Preserve its case and resolve with Outline’s document lookup in the addressed workspace. Envelope recipient selects the route. MIME To/Cc and quoted headers cannot select a collection, thread or sender. An unresolved or unreadable page suffix produces the usual new-page receipt. The digest for deduplication includes the base and supplied suffix, so delivery to different recipients remains independent.

The thread envelope is `reply+<thread-token>@<inbound-domain>`. The same opaque token identifies the root comment for all recipients, including replies to child comments. It conveys no authorization. Use current account, document and commenting policy at mutation time. Clean the newest reply of quotes and signatures, post once, and reopen a resolved root atomically. If content is empty or the root was removed, complete without a replacement comment, thread or receipt.

## Provider HTTP intake

Proposed public routes are `POST /hooks/inbound-email/ses` and `POST /hooks/inbound-email/mailgun`. Only the configured provider and domain are active. Both adapters emit a common internal record with authoritative envelope recipient, established sender evidence, provider request/delivery identity, receipt time, MIME bytes or authorized retrieval descriptor and nullable diagnostic checks. Correlate processing by provider/request and message IDs. Distinguish a provider retry from a new message to another destination.

| Adapter | Accepted delivery | Source and retrieval contract |
| --- | --- | --- |
| Amazon SES via SNS | Signed SNS subscription confirmation or notification from a configured topic. Accept SES receipt payload with inline MIME up to 150 KB, or an S3 action identifying an approved bucket/key. | Verify SNS envelope and topic before accepting or confirming a subscription. Confirm by token through the configured regional SNS client. Select configured partition, account, region, endpoint and permitted storage prefix from operator configuration. |
| Mailgun stored message | Authenticated stored notification with timestamp, token, signature, provider message locator and envelope recipient. Accept retries up to 24 hours old, treating replay of an accepted delivery idempotently. | Validate the selected source and retrieve canonical MIME and routing/sender evidence from its authorized regional storage service or explicitly configured relay. Bind credentials to that specific origin and purpose. |

Cap envelope and MIME reads while streaming. Use private durable storage for staged bytes and a recoverable delivery record before acknowledging. A committed duplicate returns success without repeating side effects. Reply with a provider-successful 2xx for accepted deliveries, duplicates and durably classified policy drops. Return 4xx for malformed or unauthenticated requests and 5xx on transient failure before acceptance. After acceptance process asynchronously with an initial attempt plus three increasing retry delays. Record a terminal Failed outcome after exhaustion. An authenticated webhook alone does not establish that an arbitrary From header belongs to the sender. Require trusted provider/relay evidence binding the header mailbox to its established sender identity; fail closed when unavailable. Preserve provider-reported checks as diagnostics even for authenticated forwards with failed checks. Never use externally supplied URLs to select credentials or extend the operator’s permitted destinations.

## Outbound messages

| Event | Recipient, headers and content |
| --- | --- |
| Page filed | One transactional confirmation to the current registered email of the matched account after publication. Include title, canonical page link and omitted items. |
| Page appended | Same confirmation with the actual destination title/link. Quote only the immediately preceding paragraph captured by this append when present and still accessible at send time. |
| Eligible comment notification | Prepare `replyTo` at send time for new comments, replies, individual and group comment mentions. Use the stable root address while inbound email is enabled. Preserve existing Message-ID and References generation and subscriber notification preferences. |
| Ineligible workspace or disabled setting | Send ordinary comment notifications through the existing template behavior without an inbound reply address. Reject deliveries to previously issued tokens while disabled. |
| Unknown address, denied sender, empty reply or deleted thread | No confirmation. An accepted comment follows ordinary subscriber notifications; no separate filing receipt. |

Integrate with `server/emails/templates/BaseEmail.tsx`, the comment creation and mention templates, and the existing mailer’s optional `replyTo` override. Keep document mentions and resolution notices on their current delivery behavior. Load current recipient and permissions immediately before sending. Suppress sensitive receipt content if access was revoked.
