# Research: Email-In Channel Posting

## Existing Zulip behavior

- Operational guidance for the current inbound gateway is in `docs/production/email-gateway.md`. Zulip supports local SMTP delivery and polling an IMAP mailbox. Inbound volume is currently rate-limited per realm.
- `zerver/lib/email_mirror.py` routes channel-address messages and notification replies. It already parses text and HTML alternatives, strips quoted replies, uploads named attachments, and sends channel messages through `internal_send_stream_message` with `email_gateway=True`.
- `zerver/lib/email_mirror_helpers.py` encodes and decodes gateway addresses and creates the current sender-specific channel route token.
- `ChannelEmailAddress` in `zerver/models/streams.py` stores the realm, channel, creator, configured sender, random 32-character token, and deactivation state. The current route is keyed by `(channel, creator, sender)`.
- `MissedMessageEmailAddress` in `zerver/models/scheduled_jobs.py` maps a random token to a notification recipient and original message. `process_missed_message` already restores the original channel and topic for replies.
- `zerver/views/streams.py:get_stream_email_address` exposes the current address after channel visibility and send-permission checks. The existing OpenAPI operation is `GET /streams/{stream_id}/email_address`. Channel settings use this API from `web/src/stream_edit.ts` and `web/templates/stream_settings/`.
- The current gateway does **not** authenticate a channel post's visible `From` against a Zulip account. It uses the address's configured sender. For notification replies, the reply token chooses the owner; the current code does not compare the inbound sender to that owner's verified email. Failures are mostly logged, and no persistent delivery outcome or raw-message retention model exists.
- Current email delivery does not fetch remote images, so the safe default of omitting remote images is already in place. Current image-proxy behavior is not a reason to fetch arbitrary email-provided URLs.

## Decisions

### Decision: Extend the existing email gateway and message pipeline

**Rationale**: The repository already has SMTP/IMAP ingestion, recipient parsing, MIME conversion, attachment uploads, reply references, and message/permission actions. Reusing these keeps ACL decisions and message semantics aligned with normal Zulip posts.

**Alternatives considered**: Add a standalone inbound mail service or use an incoming webhook bot. A new service would duplicate delivery and retry logic; a bot would post as a bot and would not satisfy sender attribution or ordinary user-specific permissions.

### Decision: Add a canonical per-channel route while retaining legacy sender-specific routes

**Rationale**: The new address belongs to one channel, as specified, and identity comes from the authenticated sender. Existing stored addresses may already be shared, so the migration should continue resolving those legacy tokens. All accepted mail, including mail to legacy routes, must pass the new sender-authentication check; a legacy route's configured sender is not identity proof. For bot-backed legacy routes, use the route creator as the effective human sender only when the authenticated address matches that creator. A conditional unique constraint can enforce one new route per channel.

**Alternatives considered**: Rewrite `ChannelEmailAddress` in place and invalidate every current address, or introduce a completely separate route table. Invalidating existing addresses is disruptive; a second table duplicates token lifecycle and routing data. A nullable sender on the existing model plus a partial unique constraint provides a bounded compatibility path. Continuing to post to legacy sender addresses without sender authentication was rejected because it would preserve impersonation behavior.

### Decision: Require trusted ingress authentication and exact account-address matching

**Rationale**: `From` is user-controlled and cannot establish identity. Processed mail must carry an authentication result from a configured trusted inbound MTA; strip or ignore externally supplied `Authentication-Results`, require a trusted `authserv-id` and aligned DMARC pass, then match the canonical `From` address to exactly one active account's verified address in the addressed realm. Apply the same account check to reply-token mail.

**Alternatives considered**: Trust the visible `From` (rejected because it permits impersonation); trust only the channel or reply token (rejected because the token is not proof that the sender is its intended user); accept any configured sender domain (rejected because domain-only allowlisting cannot identify an account).

**Constraint**: DMARC authenticates an aligned sending domain, not the mailbox local part. Exact account-address matching prevents cross-address attribution, but it does not cryptographically prove that a particular mailbox owner sent the message if their domain's outbound systems sign arbitrary local parts. The plan treats trusted DMARC-aligned ingress as the practical email authentication boundary and requires this assumption to be explicitly accepted in security review. Deployments that cannot provide trusted authentication results must keep email-in disabled. Do not claim mailbox-level proof beyond this boundary.

### Decision: Reuse notification reply references and validate the current sender

**Rationale**: `MissedMessageEmailAddress` already binds a reply token to a user and original message. Reuse its context lookup, but require the authenticated address to match the current verified address of the referenced active account and re-check channel posting permissions at delivery. The original message supplies the topic, including for old notifications.

**Alternatives considered**: Encode the channel/message/user directly into an unsigned address (rejected because it would be forgeable); issue a second reply-reference format (rejected because the existing table and delivery code already provide the required binding).

### Decision: Send accepted posts through Zulip message actions

**Rationale**: `internal_send_stream_message` and `access_stream_for_send_message` enforce Zulip's established validation, send policy, notification, event, and attachment-owner semantics. Check the channel's current visibility, archive/enablement state, membership, account status, and posting policy immediately before sending.

**Alternatives considered**: Write `Message` and recipient rows directly (rejected because it would bypass central message behavior and access checks); post as the Email gateway bot (rejected because it violates user attribution).

### Decision: Reuse MIME extraction and upload code; fetch remote images only from an explicit allowlist

**Rationale**: The existing parser already chooses a single text or HTML alternative and converts HTML to Zulip Markdown. The existing upload helper enforces Zulip's file limits. Continue omitting remote images by default; for administrator-approved hosts, fetch using a bounded, timeout-limited implementation that rejects private/loopback/link-local addresses and revalidates redirects and DNS results to prevent SSRF.

**Alternatives considered**: Retrieve every remote image (rejected because arbitrary email URLs create SSRF and tracking risks); continue omitting all remote images (safe but does not satisfy the approved-host requirement); add images as untrusted hotlinks (rejected because recipients may load them outside Zulip).

### Decision: Keep rollout and policy controls split by scope

**Rationale**: A server-wide setting controls whether the gateway feature is available and supplies the gateway host and trusted ingress settings. An allowlist of pilot realms supports design-partner rollout. Realm settings enable the feature and select a review channel; channel settings independently enable or disable a channel route. Existing channel posting ACLs remain authoritative.

**Alternatives considered**: Use only a server-wide switch (cannot pilot selected organizations or disable one channel); use only realm settings (cannot prevent feature use on a server whose ingress is not configured); let an inbound address grant posting permission (contradicts current channel policies).

### Decision: Record outcomes and raw content separately

**Rationale**: A delivery audit record supports admin review of sender, destination, outcome, and time without retaining message bodies indefinitely. Put raw MIME in a separate associated record with a received-time expiry and scheduled deletion at seven days; bound its total size before persistence. Store only a short reason code in the outcome record, never the body or authentication headers.

**Alternatives considered**: Log outcomes only (not reviewable and can leak personal data); retain raw MIME indefinitely in logs or the outcome table (violates the retention requirement and complicates cleanup); retain no troubleshooting content (does not follow the spec's stated seven-day retention assumption).

### Decision: Make retries idempotent using the trusted ingress delivery identifier

**Rationale**: Generate or receive one stable delivery UUID at trusted ingress, persist it with the delivery state, and enforce uniqueness. Retrying asynchronous processing for the same accepted SMTP message then cannot create a second Zulip message. Keep the delivery state and post operation coordinated transactionally; do not use a user-controlled `Message-ID` as the sole identity.

**Alternatives considered**: Trust the `Message-ID` header (sender-controlled and sometimes absent or reused); hash the full MIME content (would collapse two intentional identical emails); rely on the SMTP server never retrying work (does not protect worker retries).

### Decision: Interpret an unusable new-post subject as Zulip's empty topic

**Rationale**: Zulip has no per-channel default-topic field. Use the ordinary empty topic rather than adding a new channel setting or inventing a translated topic label. Replies always use the referenced message's topic.

**Alternatives considered**: Add a per-channel default-topic field (scope expansion without an existing product concept); use the current legacy label `Email with no subject` (not a channel setting and inconsistent with the spec's default-topic intent).

## Implementation guardrails

The trusted ingress adapter in `zerver/lib/email_mirror_server.py` and `zerver/management/commands/email_mirror.py` must preserve the MTA's trusted authentication result and assign one delivery UUID that remains stable across internal retries. This is a required interface, not a fallback to sender-controlled headers. Keep the global switch disabled when the configured MTA cannot provide the metadata. Preserve legacy route tokens during migration, while enforcing sender authentication on those routes too.
