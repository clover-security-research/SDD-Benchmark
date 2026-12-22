# Research — Email-In Channel Posting

## Delivery and mailbox proof

**Decision.** Extend the local SMTP ingress in `zerver/lib/email_mirror_server.py` and the `email_mirror` worker. Require a trusted, authenticated submission or provider connector that attests the exact mailbox and binds its assertion to the envelope recipient and delivery. Pilot with mailbox-bound authenticated submission or an enterprise connector that verifies its mailbox binding. Enable a deployment only after verifying this capability. Resolve the realm from the validated recipient before using the realm-scoped delivery email lookup.

**Rationale.** The current queue carries recipient and MIME data. Its recipient is useful for routing, but it supplies no independently verified mailbox. The IMAP poller's header-derived routing cannot establish this contract on its own.

**Alternatives considered.** Header From, envelope From, and domain authentication alone lack exact mailbox proof. IMAP can support the new flow once it provides the same trusted envelope and mailbox metadata. Keep existing IMAP and configured integrations on their current path.

## Addresses and permissions

**Decision.** Add a channel-specific route and a separate durable notification reply route. Generate a fresh opaque reply reference per outbound notification, binding it to the existing notification anchor and intended user. Read access to the anchor and the normal channel send checks both apply at publication. Resolve current channel and topic from the anchor message, including moves. Use Zulip's canonical empty topic for an empty subject, subject to topic policy.

**Rationale.** Existing `ChannelEmailAddress` records bind a configured posting identity. `MissedMessageEmailAddress` has different lifetime and trust semantics, and it also serves DMs. Existing send checks handle channel visibility, posting groups, topic creation and other message rules. Notification generation already selects the first message of the notification group as its anchor.

**Alternatives considered.** A sender-bound channel address would impede sharing an address among authorized senders. A stored topic or channel snapshot would become stale. A short TTL would prevent otherwise valid replies to older notifications.

## Formatting and files

**Decision.** Reuse safe pieces of MIME and quote handling in `zerver/lib/email_mirror.py`. Parse a bounded MIME tree, select a body, resolve supported CIDs within the selected multipart context, and convert sanitized HTML or text to Markdown. Route files through normal attachment storage, claims and thumbnailing. Preflight decoded sizes, upload quotas and final content under shared in-app rules. Stage files privately and make claims and post visibility effective at commit.

**Rationale.** Legacy body construction truncates content and uploads eagerly. The ordinary upload helper opens a durable transaction, so extract only the shared primitives needed for private staging and transactional metadata. Object storage writes need explicit cleanup on failure.

**Alternatives considered.** Eagerly publishing upload links exposes files on failed sends. A separate file-serving layer would duplicate authorization and preview behavior.

## Approved remote images

**Decision.** Use a separate queue stage with isolated egress and exact administrator-approved HTTPS origins. Require a corporate source to expose an isolated origin reachable without credentials. Apply bounded bytes, decoded pixels, time, concurrency and image count, validate the connected destination and detected image type, and disallow redirects. Replace pending references with local upload references or visible inert placeholders before publication. Use ordinary thumbnail jobs after publication.

**Rationale.** The SMTP accept path must remain independent of retrieval and thumbnail latency. This isolates image errors and prevents client requests to the source host. Remove original image URLs from published markup and preview candidates.

**Alternatives considered.** Browser hotlinks disclose readers to the source. A general-purpose fetcher would broaden network access. Posting after a bounded preparation stage avoids later message edits that could overwrite user changes or act on a moved or deleted message.

## Recovery and lifecycle

**Decision.** Persist a trusted ingress delivery ID per envelope recipient and enqueue only its database identifier. Use a recoverable stage lease, unique delivery key and atomic final send plus outcome. Persist work and feedback intents before dispatch, and use replay-safe job processing. Retry transient failures within the seven-day raw retention window. Treat repeated worker events for missing records as no-ops. Host-to-realm catch-all mapping is deployment configuration, paired with a nullable private channel selection in realm settings.

**Rationale.** Queue retries and crashes must preserve posting identity and avoid duplicate messages. RFC Message-ID can repeat and is sender-controlled. A shared gateway host cannot safely pick a default realm. Raw MIME and audit history have different access and retention needs.

**Alternatives considered.** An in-memory dedup cache can lose state and cannot commit with the message. A token or mailbox domain does not qualify an unknown ordinary recipient for catch-all routing.

## Settings and rollout

**Decision.** Add an on-demand manager-only address read and a separate switch in channel settings. Expose only authorized, non-secret settings state through normal API and event paths. Use a private active email-enabled channel as the initial definition of a restricted catch-all. Use default-off deployment and channel switches and a Cloud pilot realm allowlist. Roll out to three partners in Q1 2027, then make the opt-in deployment configuration available in Zulip Server 15.0.

**Rationale.** Existing channel settings and clipboard behavior provide a familiar workflow. An address may reveal private destination information even though sharing it does not authorize posting. A per-realm rollout controls availability on shared Cloud deployments.

**Alternatives considered.** Returning addresses in bulk channel state unnecessarily distributes tokens. Enabling channels by migration would bypass administrator choice.

## Checkout references

- `zerver/lib/email_mirror.py`, `zerver/lib/email_notifications.py`, `zerver/worker/email_mirror.py`
- `zerver/lib/message.py`, `zerver/lib/streams.py`, `zerver/actions/message_send.py`, `zerver/lib/upload/__init__.py`
- `docs/production/email-gateway.md`, `docs/subsystems/thumbnailing.md`, `starlight_help/src/content/docs/message-a-channel-by-email.mdx`
- Upstream's related legacy sender-selection report concerns the existing address configuration. [Zulip issue #37659](https://github.com/zulip/zulip/issues/37659)
