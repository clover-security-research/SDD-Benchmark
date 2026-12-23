# Inbound Email Contract

## Gateway and Identity Boundary

The inbound gateway accepts messages only for configured Zulip gateway hosts. The host is mapped by trusted deployment configuration to one realm before looking up a recipient or selecting a catch-all channel.

For this feature, the gateway must supply trusted sender metadata only after aligned DMARC authentication succeeds (aligned SPF or DKIM). It must strip or overwrite any sender-authentication metadata present on the original message. Zulip trusts the assertion only from the configured gateway boundary; sender-controlled `Authentication-Results`, `From`, and envelope `MAIL FROM` values are not proof of identity. If the gateway cannot establish this assertion, the message cannot create a channel post or reply.

The asserted email address is resolved case-insensitively against active, eligible `UserProfile.delivery_email` values within the resolved realm. Exactly one account must match. A missing, ambiguous, inactive, cross-realm, or otherwise ineligible identity is rejected. The authenticated sender must then pass the current channel posting rules.

## Recipient Addresses

| Purpose | Address form | Resolution |
|---|---|---|
| Direct channel post | `channel+<channel_id>+<channel_token>@<realm_gateway_host>` | Identify the channel and route secret. Verify host-to-realm mapping, token, organization and channel enablement, active channel, unique sender, and current send permission. |
| Notification reply | `reply+<reply_token>@<realm_gateway_host>` | Resolve existing reply context to the intended user and original message. Require trusted sender identity to match that user, then re-check current channel access. |
| Unmatched recipient | Any otherwise unrecognized local-part on a configured realm gateway host | Route to that realm's configured default catch-all channel only after sender authentication and permission checks. If unset or inaccessible, reject. |

Tokens are unguessable routing capabilities, not channel membership or posting authorization. A known but disabled or revoked channel address is rejected and is never treated as unmatched. Legacy reply and channel-address forms may be accepted during migration, but they must not bypass authenticated identity checks when the feature is enabled.

## Message Interpretation

- Decode standard MIME using the existing Zulip email-mirror parser.
- Prefer readable plain text where available; otherwise convert supported HTML to Zulip Markdown.
- Strip repeated `Re:`/`Fwd:` subject prefixes and invalid topic characters. Use topic `Email` when no usable subject remains. Replies use the current topic of the referenced message.
- Preserve supported attachments and CID inline images through normal Zulip uploads. Fetch remote images only when the normalized host is explicitly trusted by the organization and the fetch passes SSRF and resource limits.
- If message or upload limits are exceeded, reject the message without creating a channel post. Optional unsupported or inaccessible images may be omitted while readable text is posted.
- Enforce a configurable per-sender rate limit after identity resolution. Repeated delivery of one inbound email must not create a second message.

## Failure and Bounce Behavior

Send a useful error only when the sender identity is authenticated and safe to reply to. Address the error to the trusted asserted identity, quote no more than the applicable message limit, and identify a resolved target when safe. Do not bounce an unauthenticated message, a message with unsafe sender address, a bounce, or an automated reply. Prevent error-loop generation and redact routing tokens from logs.

Every delivery attempt has an audit outcome with sender identity/account when available, resolved channel when available, result, and receive time. Audit records do not store message content. Raw MIME may be stored separately for troubleshooting with access limited to operational administrators and automatic deletion within seven days. The implementation may use trusted provider delivery IDs; otherwise it must derive a stable idempotency key and enforce uniqueness in PostgreSQL.

