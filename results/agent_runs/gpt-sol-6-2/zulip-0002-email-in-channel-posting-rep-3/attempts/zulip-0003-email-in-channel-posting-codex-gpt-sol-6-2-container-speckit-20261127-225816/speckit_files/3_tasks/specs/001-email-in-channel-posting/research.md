# Research: Email-In Channel Posting

## Ingress, sender identity, and routing

**Decision.** Add an isolated verified ingress branch to the existing gateway and email mirror queue. Require an authenticated, operator-managed mail relay to deliver a stable delivery ID, original envelope recipient, verified mailbox identity assertion and independently verified return mailbox if available. The relay must establish mailbox-level authority through authenticated submission or an enterprise connector that enforces mailbox send-as permissions. Domain authentication can supplement this assertion but alone does not establish mailbox authority. Direct SMTP or polling may serve the new routes only with equivalent trusted metadata. Fail closed otherwise.

**Rationale.** The transport in `zerver/lib/email_mirror_server.py` and the legacy paths in `zerver/lib/email_mirror.py` provide ingress and MIME primitives. Neither a message header nor a channel credential establishes sender identity. A dedicated verified gateway host per participating realm allows unmatched mail to be assigned without consulting sender identity. Use envelope routing only, and treat the reserved channel and reply namespaces as explicit routes even when malformed.

**Alternatives considered.** Accepting From after token validation, domain authentication alone, and selecting a fallback realm from the sender were rejected because they do not establish mailbox authority or destination isolation.

## Message creation and notifications

**Decision.** Pass the resolved active account through the regular channel-send authorization and rendering pipeline in `zerver/actions/message_send.py`. Reuse its topic and content limits. Decode and trim new-message subjects, strip recognized mail prefixes, and use a translated email default topic when the result is blank. For a channel notification, bind a new opaque reply token to the intended recipient and the existing notification anchor message. Resolve that message and its current topic and channel at final send, checking message visibility and posting rights. Require source and destination channel enablement after a cross-channel move. Withhold a usable reply address when the feature is unavailable for a channel notification.

**Rationale.** `zerver/lib/email_notifications.py` already selects an anchor for missed-message batches. Its Reply-To can be configured at that point without changing batching, templates, recipient selection, or scheduling. Per-notification tokens avoid the existing missed-message token lifecycle on verified channel replies.

**Alternatives considered.** Reusing the legacy bot send and legacy reply tokens would not provide permission parity and durable recipient binding. Storing topics in reply records would break moved-topic replies. Related upstream work fixed sender selection in the existing integration. [Zulip issue #37659 and linked PR](https://github.com/zulip/zulip/issues/37659)

## MIME, files, and remote images

**Decision.** Select the MIME body independently of attachments. Translate supported HTML to Markdown using the existing conversion stack with a restrictive content policy. Resolve embedded image references within the selected MIME part and replace remote references with upload links or placeholders before Markdown rendering. Reuse standard upload quota, attachment ownership, claim and thumbnail behavior. Run remote image ingestion in a bounded worker using approved destinations, with isolated administrator-managed connectors for enterprise sites.

**Rationale.** `zerver/lib/email_mirror.py`, `zerver/lib/upload/` and `zerver/worker/thumbnail.py` are the starting points. Standard uploads preserve private-channel access and preview behavior. Retrieval isolation keeps inbound receipt responsive and protects unrelated resources.

**Alternatives considered.** Rendering raw HTML, leaving remote URLs in the post, and using a general-purpose link preview fetcher would bypass upload visibility or violate the required retrieval boundary.

## Persistence, retries, and feedback

**Decision.** Persist a delivery ledger with a unique trusted submission and recipient key. Use durable work records and transactionally finalize the normal message send with its delivery result. Stage uploads with bounded cleanup and reuse completed work on retry. Keep raw bytes in restricted storage for seven days by default. Use a verified return mailbox and generic reason codes for asynchronous feedback. Omit excerpts by default.

**Rationale.** Queue redelivery and worker failure require durable idempotency. Sender-supplied Message-ID is neither trustworthy nor reliably unique. Separating raw mail and durable outcomes permits independent retention. Generic feedback gives actionable failure categories without private channel disclosures.

**Alternatives considered.** Cache-only deduplication, identical-body deduplication, and returning original mail automatically would sacrifice durability, suppress legitimate submissions, or disclose content.
