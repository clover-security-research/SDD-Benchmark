# Mail Gateway Contract

## Inbound delivery

| Recipient | Resolution |
| --- | --- |
| `channel+<channel_id>+<token>@<gateway_host>` | Match the canonical token to that channel on a configured gateway host. The channel determines the realm. |
| `reply+<reply_token>@<gateway_host>` | Match a reply route, require its intended account, and resolve the referenced channel message's current channel and topic. |
| Existing configured gateway address | Use the existing route and rules. |
| Otherwise-unmatched ordinary recipient | Use the eligible private catch-all on a host mapped to exactly one realm, if configured. |

Reserve the new prefixes before legacy and catch-all resolution. Any malformed, invalid, denied, disabled or archived channel or reply destination terminates that route. Classify ambiguous routing as failure. A gateway host must be configured to accept the canonical local parts independently of any legacy pattern.

The trusted ingress contract supplies a stable ID per recipient delivery, actual envelope recipient, receipt time, bounded RFC email bytes and integrity-protected attestation of the exact mailbox. The proof binds to the delivery, and may separately attest a return recipient and authority to receive feedback. Authenticate the connector and reject untrusted assertions. A message must have exactly one valid From mailbox matching the attestation. Use existing delivery-email comparison semantics. Require an active account within the resolved realm and normal posting authorization. Rate-limit by verified mailbox before expensive work. Replays with the same trusted ID yield the prior terminal outcome without a second post.

## Publication and notification

Channel and catch-all posts use the normal subject-derived topic and empty-topic rules. Replies use the current anchor topic regardless of their subject. An eligible generated channel notification has its own Reply-To route for its recipient. Forwarding that address grants no rights. Older tokens remain eligible while their account, anchor and route meet current checks. Deployments and channels must be enabled at publication, and Cloud pilot realms must be eligible.

Accept supported text or sanitized HTML plus supported attachments and embedded images under normal upload and message limits. Approved remote images become local uploads after bounded retrieval. Failed or unapproved image elements appear as visible inert placeholders. Published content and preview jobs omit the original image source. Oversized submissions fail before visible publication or file exposure.

## Failure feedback

Use a generic safe SMTP rejection when possible and no verified return recipient is available. Once accepted, send feedback only when a verified return recipient is independently authorized to receive it. Suppress automated loops, delivery failures and replies to auto-generated mail. When safe, report a support reference and unknown destination, denied posting, oversized submission or malformed email category with a corrective action. Include a destination name only when its disclosure is authorized. Omit original content, attachments and routing secrets. When safe feedback is unavailable, record the outcome privately.
