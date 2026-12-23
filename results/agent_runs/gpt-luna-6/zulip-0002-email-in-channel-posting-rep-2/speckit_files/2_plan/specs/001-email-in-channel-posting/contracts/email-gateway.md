# Email Gateway Contract

This contract defines the external mail behavior and the planned Zulip-facing API changes for Email-In Channel Posting.

## Address formats

| Purpose | Format | Binding |
|---|---|---|
| New channel post | `channel+<channel_id>+<token>@<gateway_host>` | One current channel route, realm enablement, channel enablement, trusted sender identity, and current posting authorization. |
| Channel notification reply | `reply+<reply_token>@<gateway_host>` | One message/topic and one verified Zulip user or confirmed channel-scoped external participant. |
| Legacy channel post | Existing `EMAIL_GATEWAY_PATTERN` token address | Remains routable. When configured for a human user, authenticated sender must match that user's confirmed address. Existing bot/service integrations retain their configured service identity and do not claim the sender's personal identity. |
| Legacy direct-message notification reply | Existing `MissedMessageEmailAddress` route | Continues to use the existing direct-message reply behavior. |

Channel IDs and tokens are parsed as structured route data. A route token is secret and cannot be exposed in logs or audit records. Tokens are revocable and never reassigned. A known stale/revoked channel address is rejected and cannot be delivered to catch-all.

## Inbound identity and authorization

1. The gateway accepts only mail for its configured host and route pattern.
2. Identity resolution requires trusted authentication results from configured ingress. The gateway ignores sender-supplied authentication-result headers unless a trusted ingress strips and replaces them.
3. The authenticated address must match exactly one verified `delivery_email` for a member account in the target realm, or exactly one active, confirmed external participant authorized for the target channel.
4. Ambiguous, unconfirmed, missing, or failing identity results never create a post. `From` is display data and is not authentication.
5. Current account status, channel membership/permission, realm/channel feature gates, route status, and rate limits are checked at delivery time. Old channel-notification reply tokens are also checked against their bound user's authenticated address.
6. External participants are channel-scoped identities. They receive no Zulip login, subscriptions, API access, or channel-history access. Their messages are rendered using the explicit external sender object.

## Email body and media

- Plain-text and supported HTML MIME parts are converted using Zulip's email conversion path.
- Subject normalization follows current email-to-topic behavior; replies use the referenced message's topic.
- Attachments use Zulip's existing upload limits and types.
- Remote images are fetched only from realm-approved hosts and must pass destination, redirect, byte, and timeout checks. Failure to fetch an image does not discard valid text.
- A processing failure cannot leave a partial message or orphan attachment presented as a successful delivery.
- Error messages may include only bounded safe text and resolved target information, and only when the sender identity is verified. No attachment or untrusted HTML is included in a bounce.

## Delivery outcomes and catch-all

- Accepted channel post: one Zulip message under the resolved identity.
- Accepted reply: one message in the referenced message's topic under the bound identity.
- Catch-all: an otherwise eligible unknown destination on the gateway host may be delivered to an enabled, active realm catch-all channel. The resulting message is visibly identified as catch-all mail. The SMTP handler may queue such a route only when catch-all is configured; it must not bypass final worker checks.
- Rejected: invalid/stale route, disabled feature, failed sender authentication, ambiguous identity, denied current permission, rate limit, unsupported size/type, or unsafe content. Rejection never changes the intended destination. Retained route tombstones identify addresses invalidated by rotation or channel deletion; those never reach catch-all.
- If the sender is not verified, do not send a content-bearing bounce or disclose channel details.
- Preserve the current realm-level limiter and apply an additional per-sender-address limit.

## Delivery audit and retention

Each accepted post, catch-all delivery, rejection, and bounce creates a restricted audit entry with sender address, resolved identity when available, target channel when available, bounded outcome/reason code, transport identifier when available, and receive time. Only realm administrators can access audit queries. Neither audit records nor normal logs store raw content, attachments, authentication headers, or route secrets. Raw inbound mail is not retained; any future raw retention must be access-restricted and automatically deleted within seven days.

## Planned Zulip API surface

- Preserve `GET /streams/{stream_id}/email_address` for legacy fixed-sender integrations.
- Add `GET` and `PATCH /streams/{stream_id}/inbound_email_address` to view, enable/disable, and rotate the current channel-owned address.
- Add `GET` and `POST /streams/{stream_id}/email_participants` to list and authorize channel-scoped external participants; add `DELETE /streams/{stream_id}/email_participants/{participant_id}` to revoke an authorization. Confirmation is completed through a one-time email confirmation link valid for 72 hours.
- Add `GET` and `PATCH /realm/email_in_settings` for the realm-wide gate, catch-all channel, and approved image hosts; add `GET /realm/email_in_audit` for restricted delivery-audit queries.
- Extend message response schemas with an optional `external_sender` object containing a stable external participant ID and display name. Existing `sender_id` behavior for regular Zulip senders remains unchanged.
- Document all API additions and response changes in `zerver/openapi/zulip.yaml` and the matching API changelog entry, with typed endpoint request/response fields, permissions, and feature levels.
