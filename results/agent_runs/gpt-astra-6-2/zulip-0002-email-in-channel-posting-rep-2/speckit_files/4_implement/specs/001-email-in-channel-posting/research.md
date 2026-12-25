# Research for email-in channel posting

## Ingress and proof of sender

**Decision.** Feed new-mode mail into the existing RabbitMQ `email_mirror` worker through a trusted delivery adapter. Require an authenticated relay that enforces mailbox-level submit-as authorization for the specific From address. Bind its assertion to the accepted message, envelope sender, complete envelope recipient set and stable delivery identifier in the trusted event. Keep raw sender headers outside this trust boundary. Administrators must provision the relay and partner mailbox mappings before activation. Treat public SMTP or IMAP mail lacking this evidence as unverified. An authenticated ticket system may submit for its explicitly assigned service mailbox.

**Rationale.** `zerver/lib/email_mirror_server.py` validates at RCPT time and fans out individual recipient events. `zerver/worker/email_mirror.py` currently receives bytes and one recipient. This discards evidence needed to reject ambiguous submissions. On new-mode ingress preserve envelope context once, record oversize/malformed outcomes including verification evidence available from the relay, and keep unknown local parts on a configured host for classification. Preserve postmaster handling. Older queue events can still run their existing legacy path.

**Alternatives considered.** From, Return-Path, Message-ID, possession of a channel address, a domain-level authentication result or prior verification at account registration cannot establish which mailbox submitted this message. Header-only IMAP polling cannot supply the required envelope contract.

## Routing and posting

**Decision.** Configure unique canonical gateway hosts per participating realm. Classify reserved channel/reply prefixes strictly, even when malformed. Preserve known legacy handlers and reserve broken recognizable legacy routes from fallback. Use the catch-all only for an ordinary unknown local part on one identified host. Bind its default to the existing realm-local channel named `email` during configuration. Leave it unavailable when absent. Resolve the verified mailbox using realm-scoped delivery email and require one active eligible account. Send via `check_send_stream_message_by_id` with the actual sender and normal checks. An empty subject maps to the empty topic. Resolve the current referenced message on reply and require access to its present channel, topic and message. Recheck deployment/realm/channel gates at final posting. Preserve the notification's intended recipient binding even when mail has been forwarded.

**Rationale.** `ChannelEmailAddress` currently identifies a creator/sender pair. `get_user_by_delivery_email` in `zerver/models/users.py` uses realm and delivery address, including for accounts with masked display email. `check_message` in `zerver/actions/message_send.py` enforces posting, topic creation and empty-topic policy. `do_send_missedmessage_events_reply_in_zulip` already selects a specific message for its Reply-To. Preserve that selection and add a separate durable channel reply credential for enabled-mode notifications without changing batching or DM replies.

**Alternatives considered.** Reusing a fixed mirror sender would misattribute mail. Deriving the realm from From, redirecting disabled addresses or using notification subjects for replies could deliver content to an unintended audience.

## Reliable receipt, feedback and retention

**Decision.** Persist one receipt per trusted submission before acknowledging durable acceptance. Publish work by receipt ID, with reconciliation for missing queue publications and interrupted workers. Require stable identity across transport redelivery as well as worker retry, scoped to the adapter and realm/host. If the relay uses Internet Message-ID to recognize retransmission, namespace by verified sender and envelope target, and distinguish different payloads with a normalized original-content digest excluding relay-added trace headers. Apply an address-keyed Redis rate limit once per distinct submission in addition to existing gateway limits. Serialize finalization on the receipt, recheck current authorization/enablement, and commit the checked send, returned message ID and terminal disposition together. Use a retryable feedback outbox. Mark automated mail and null return paths ineligible for posting or feedback. Recheck disclosure authority before sending. Record an explicit suppression reason, including when proof is missing.

**Rationale.** The current worker logs and drops on timeout. A timeout before acknowledgement and concurrent deliveries must be recoverable without duplicate posts. `do_send_messages` uses a Django transaction and can participate in a surrounding worker transaction. `RateLimitedRealmMirror` already uses the rate limiter but has no per-mailbox key. Queue payloads, dead letters and worker logs must not become unbounded raw-mail stores. Purge restricted raw objects seven days from first receipt by default, including abandoned work, independently of retained outcome metadata.

**Alternatives considered.** A cache-only duplicate check can expire before retry. Logging the raw envelope and body would distribute private content and address tokens beyond the operator interface.

## MIME, uploads and previews

**Decision.** Traverse MIME alternatives/related parts as a tree. Select one readable body, convert supported HTML using existing conversion and quote stripping, and preserve CID positions when resolving related attachments. Validate decoded file sizes, total limits and quota before posting. Upload with the resolved sender through the standard attachment service. Track staged objects for cleanup if final posting fails. Separate remote image jobs from posting and use the ordinary upload/thumbnail pipeline. Configure an organization-owned source with an explicit channel-sharing policy and authorized object scope. For enterprise content use a restricted connector/export endpoint with a narrowly scoped credential held by the deployment. Allow only approved resources for the destination channel, enforce network egress and redirect policy at each request, and bound time, bytes and image dimensions. Never forward mail-supplied credentials. Publish a descriptive placeholder immediately and replace only the matching pending image when the message and permissions still allow it.

**Rationale.** `extract_body` already uses Talon and HTML-to-Markdown. `extract_and_upload_attachments` walks filename-bearing parts, which misses unnamed CID references and loses placement. The standard upload path associates files with messages and ordinary thumbnail metadata. Asynchronous work keeps an unavailable service outside the posting deadline.

**Alternatives considered.** Live external image links can leak reader activity. A hostname allowlist alone does not grant permission to share arbitrary private images from that host.

## Rollout evidence

**Decision.** Default the deployment switch and channel delivery off. Enable the realm configuration for three selected Cloud partners, monitor distinct eligible submissions from receipt to final post, and record failures, policy rejections, catch-all deliveries and duplicates separately. Compare stored outcomes against sampled sender/channel/topic IDs and in-app attachment behavior. Preserve existing address and DM dispatch outside the new mode. Disable newly issued channel/reply routes in place on rollback so stale addresses cannot fall through to the catch-all.

**Rationale.** Outcome reporting can assess SC-001 through SC-005 without retaining mail bodies or logging secret address components. The pilot can stop independently in one realm.

**Alternatives considered.** A global rollout cannot isolate partners. Counting only successful worker executions hides lost deliveries.
