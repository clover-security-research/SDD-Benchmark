# Research: Email-In Channel Posting

## Existing Zulip Email Gateway

**Decision**: Extend the existing `email_mirror` receive/queue/worker pipeline and reuse its MIME parsing, subject normalization, attachment upload, and message-send actions. Implement authenticated channel addresses as a distinct channel-level route and preserve legacy address decoding during migration, while ensuring no route can post as a fixed sender when the authenticated feature is active.

**Rationale**: `email_server` starts the `aiosmtpd` server in `zerver/management/commands/email_server.py`; `ZulipMessageHandler` in `zerver/lib/email_mirror_server.py` validates recipients and enqueues the raw message. The worker reaches `process_message`, `process_stream_message`, `process_missed_message`, and `construct_zulip_body` in `zerver/lib/email_mirror.py`. Existing posting uses `internal_send_stream_message` or message-send actions. `ChannelEmailAddress` in `zerver/models/streams.py` currently represents address rows keyed by channel, creator, and fixed sender; changing it in place would entangle the new one-address-per-channel semantics with existing sender-selection options. `MissedMessageEmailAddress` in `zerver/models/scheduled_jobs.py` already binds a reply token to a user and message.

**Alternatives considered**:

- Replace the whole email gateway: rejected because it would duplicate a working queue, MIME, rate-limit, and file-upload path.
- Reuse `ChannelEmailAddress` unchanged: rejected because it stores a chosen posting user and supports multiple addresses/options per channel, while the new route must resolve the authenticated sender and have one stable channel address.
- Continue posting as the selected sender for existing tokens after an organization enables this feature: rejected because it leaves an impersonation path around the new identity check. Legacy compatibility must not bypass the trust boundary.

## Sender Authentication

**Decision**: Treat authenticated sender identity as trusted metadata asserted by the configured inbound mail ingress after its authentication policy succeeds. The ingress must remove or overwrite any sender-authentication headers supplied by the original email, and Zulip must accept the assertion only from the configured trusted boundary. Map the asserted address against `UserProfile.delivery_email` in the resolved realm, require exactly one active eligible account, then apply current channel permissions. Reject direct posts if the assertion is absent or invalid. Require the same verified account to match the user bound to a reply token.

**Rationale**: The current SMTP server receives ordinary internet mail and the IMAP poller reads raw message bytes; neither authenticates the mailbox represented by `From`. `process_stream_message` currently posts as `ChannelEmailAddress.sender`; `process_missed_message` trusts the reply token's `user_profile` and does not compare it to the incoming `From`. A raw `From` match is spoofable, while a reply token alone is a bearer capability. The existing identity lookup helper `get_users_by_delivery_email` and permission helper `access_stream_for_send_message` provide the account and channel checks once a trusted assertion exists.

The feature therefore requires a trusted ingress contract. The plan's default policy is to accept a sender only when the configured trusted ingress reports an aligned DMARC pass (aligned SPF or DKIM); missing, failed, or untrusted results are rejected. This establishes that the sender domain authorized the message, not that an individual mailbox login was used. Do not trust an `Authentication-Results` or custom header that can pass through unchanged from an arbitrary sender. This assurance boundary is explicit in the inbound contract and must be presented as an ingress prerequisite to self-hosted operators.

**Alternatives considered**:

- Trust the RFC `From` header or compare it to an account email: rejected as spoofable.
- Treat the reply token as sufficient identity proof: rejected because tokens can be forwarded or stolen and cannot authenticate direct posts.
- Implement SPF/DKIM/DMARC inside the Zulip SMTP worker: rejected for the initial design because it duplicates mail-provider policy, DNS resolution, and reputation handling; use a trusted ingress adapter and make its assurance explicit.
- Accept unauthenticated mail but post as the gateway bot: rejected because FR-004 requires attribution to the eligible person.

## Channel Address, Settings, and Realm Resolution

**Decision**: Add a one-to-one channel inbound-address record with an opaque high-entropy token and enabled state. Add organization-level enablement, a configured catch-all channel, and a normalized trusted remote-image host allowlist. Require the receiving host to map to exactly one realm so unmatched recipients can be routed to the correct organization's catch-all. The channel address remains a routing capability only; every post is checked against current access rules.

For organizations enabling email-in, use an existing `#email` channel as the initial catch-all when present; otherwise leave catch-all unset and return a useful error until an administrator configures one. Do not create a channel implicitly.

**Rationale**: Current channel addresses are generated by `get_stream_email_address` in `zerver/views/streams.py`; frontend address UI is in `web/src/stream_edit.ts`; the current API is `/streams/{stream_id}/email_address` in `zerver/openapi/zulip.yaml`. Realm and channel setting APIs already exist. The existing `EMAIL_GATEWAY_PATTERN` is deployment-wide, so a valid unmatched local-part on a shared host does not identify which realm's default channel to use. Mapping the receiving host to a realm resolves that ambiguity without guessing or leaking mail across organizations.

**Alternatives considered**:

- Guess the realm from a token or channel identifier that failed lookup: rejected because an unknown identifier contains no reliable realm association.
- Use one server-wide catch-all: rejected because FR-011 specifies an organization-configured target.
- Route a known channel ID with a bad token to catch-all: rejected because invalid/disabled known addresses must not bypass the addressed channel's state.
- Auto-create `#email`: rejected because implicit creation changes channel membership and posting policy; bind an existing channel or require explicit administrator selection.

## Reply Address and Topic Behavior

**Decision**: Extend the existing per-user/per-message `MissedMessageEmailAddress` reply context and notification generation to produce `reply+<token>@<gateway_host>` addresses. Keep legacy reply-token decoding during migration. Before posting a reply, verify the trusted sender identity equals the token's intended user, then re-check that user, message, channel, and current posting permission. For the new channel address flow, strip repeated reply/forward prefixes and use `Email` when no usable subject remains.

**Rationale**: The existing record already captures the sender and referenced message, and notification generation calls `create_missed_message_address` in `zerver/lib/email_mirror.py` from `zerver/lib/email_notifications.py`. Existing `strip_from_subject` normalizes prefixes and `process_stream_message` already checks topic policy, printable characters, and topic length. The current empty-subject fallback differs from the spec (`Email with no subject`); use the spec's `Email` value on the new feature path.

**Alternatives considered**:

- Create a second reply-context table: rejected because it duplicates the existing message/user/token relation.
- Let replies ignore current channel permissions because a notification was previously delivered: rejected because permission revocation and channel deletion must take effect immediately.
- Preserve the current empty-subject fallback in the new path: rejected because it would contradict the spec's explicit fallback topic.

## Message Content, Remote Images, Errors, and Idempotency

**Decision**: Reuse `extract_body`, current text/HTML conversion, and `upload_message_attachment`; extend content handling for inline CID images and approved remote hosts. Fetch only HTTP(S) URLs whose normalized host is explicitly allowed by the realm, with DNS/IP checks on every connection and redirect, bounded redirects, time, and bytes, and normal image validation/upload. Unsupported or inaccessible optional images are omitted while valid text proceeds. Enforce message/upload limits before creating the post. Persist delivery outcome metadata and a unique idempotency key separately from raw MIME. Retain raw MIME only in an access-restricted store with automatic expiry no later than seven days.

Generate error emails only after a trusted identity has been resolved, only to the asserted address, and only for messages that are not bounces or automated replies. Bound the quoted content by the message size limit and redact routing tokens from operational logs and errors.

**Rationale**: `extract_and_upload_attachments` in `zerver/lib/email_mirror.py` already uploads named attachments through `upload_message_attachment`. Existing code does not resolve CID inline content or fetch remote email images. Zulip's normal upload pipeline validates file and image content. Audit requirements call for searchable sender, account, target, outcome, and time; omitting body content from permanent audit storage limits exposure.

Use a provider delivery ID when trusted ingress supplies one; otherwise derive a stable digest from normalized Message-ID, recipient, verified sender, and message bytes. Scope the key to the gateway delivery target and protect insertion with a unique database constraint so concurrent retries cannot double-post.

**Alternatives considered**:

- Fetch every remote image: rejected due to SSRF, privacy, and untrusted-host risks.
- Fail the whole message when an optional image is unreachable: rejected because the spec allows valid text to post without optional images.
- Keep only log lines for delivery outcomes: rejected because FR-014 requires queryable audit records with resolved identities and targets.
- Store raw email in the durable audit row: rejected because operational metadata needs a longer retention period than the seven-day raw-content maximum. Use separate storage and access controls.
- Use Message-ID alone for de-duplication: rejected because it is sender-controlled and can legitimately repeat across recipients.

## Repository and User-Interface Patterns

**Decision**: Extend the existing channel-settings address modal and authenticated settings endpoints, and extend realm administration settings for organization enablement, catch-all selection, and trusted hosts. Update `zerver/openapi/zulip.yaml` and the matching `api_docs/unmerged.d/` entry for public API behavior. Update the existing help center article and production gateway guide; retain current backend tests in `zerver/tests/test_email_mirror.py` and add stream/settings and frontend coverage alongside them.

**Rationale**: These are the current extension points documented in `docs/subsystems/directory-structure.md`, `docs/production/email-gateway.md`, `starlight_help/src/content/docs/message-a-channel-by-email.mdx`, and the existing email-mirror tests. The existing UI already requests a generated channel address and provides a copy workflow.

**Alternatives considered**:

- Introduce a separate configuration service or new web framework: rejected because all required settings and processing already live in the Zulip Django app.
- Treat this as an API-only feature: rejected because administrators and channel members need discoverable enablement, sharing, and failure guidance in the web app and help center.

