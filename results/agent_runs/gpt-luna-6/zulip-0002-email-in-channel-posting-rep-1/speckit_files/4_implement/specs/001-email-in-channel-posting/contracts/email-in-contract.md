# Email-In External Contract

## Gateway addresses

The configured gateway host accepts:

- Channel posts: `channel+<channel_id>+<unguessable_token>@<gateway_host>`.
- Replies: `reply+<reply_token>@<gateway_host>`.

The channel token resolves to one channel in one realm and is revocable. It does not grant posting permission. Legacy sender-specific Zulip addresses remain routable during migration, but they also require the new trusted sender-authentication check. For a legacy bot-backed route, the authenticated sender must match the route creator; the configured bot or user on the route is never accepted as proof by itself.

The receiving MTA must provide trusted authentication metadata and a stable delivery identifier. The MTA must strip sender-supplied authentication-result headers before adding its own trusted result. Zulip accepts only the configured trusted `authserv-id`, a DMARC-aligned pass, and an exact match between the canonical `From` address and one active account's verified email in the addressed realm. The same identity check applies to replies. A deployment unable to supply this trusted metadata keeps email-in disabled.

## Routing and delivery behavior

1. Reject mail when the global feature is disabled, the recipient route is invalid/revoked, or the realm/channel is not enabled.
2. Resolve the route realm, then authenticate the sender using only the configured trusted MTA result. Never trust `From`, `Reply-To`, or a sender-supplied `Authentication-Results` header alone.
3. Require exactly one active, eligible account in the route realm whose verified email matches the authenticated sender address.
4. For a new channel post, require current channel access and posting permission. For a reply, require that the reply reference belongs to the resolved account, the original channel remains available, and current posting permission still allows delivery.
5. Parse one readable body from text/HTML alternatives; preserve supported attachments using Zulip's upload limits. Do not fetch remote images unless their hostname is explicitly allowlisted. Approved-host fetches must enforce timeout, size, DNS/IP and redirect checks against SSRF.
6. For a new post, use a usable subject as the topic. An empty or unusable subject uses Zulip's empty topic because the product has no per-channel default-topic field. For replies, always use the topic of the referenced message.
7. Use the trusted delivery identifier for retries. One accepted delivery identifier may create at most one Zulip message.
8. Catch-all routing applies only to unmatched channel recipients at the configured gateway host. It uses the authenticated account and requires that account to pass ordinary authorization for the review channel.

## Failure feedback

- For a trusted authenticated sender, return or send a delivery error to the authenticated address with the known destination and a bounded, safely rendered content excerpt where appropriate.
- For an untrusted, unauthenticated, ambiguous, or mismatched sender, do not send content or a bounce to the supplied return address. Record the outcome for admin review.
- Oversized or unsupported MIME content is rejected before message creation; no partial Zulip post is created.
- The inbound delivery rate limit yields a concrete rejected/deferred outcome. It must not silently discard accepted mail.

## HTTP API contract

### Existing channel address endpoint

`GET /streams/{stream_id}/email_address` remains the address discovery operation. A successful response contains `email` with the canonical channel address when the global, realm, and channel switches are enabled and the caller is authorized to view the channel's settings. Private-channel addresses are never returned to non-members. An empty `email` is returned when the gateway or route is disabled, matching the existing behavior when the server has no gateway pattern. The channel address itself does not bypass sender authentication or posting ACLs.

For compatibility, an explicit existing `sender_id` request continues to resolve the corresponding legacy sender-specific address where supported. New clients use the canonical channel address without `sender_id`.

### Existing channel update endpoint

`PATCH /streams/{stream_id}` gains `email_in_enabled`. Only users authorized to administer the channel may change it. It does not alter the channel's `can_send_message_group` policy. OpenAPI and the double-entry API changelog must document this parameter.

### Realm administrator settings and activity

The existing realm settings API gains `email_in_enabled`, `email_in_catch_all_channel_id`, and `email_in_allowed_remote_image_hosts`; only organization administrators may change them. The host, trusted MTA configuration, global switch, and design-partner pilot allowlist remain server-operator settings.

Add administrator-only `GET /realm/email_in_activity` with cursor pagination and optional time-range and outcome filters. Each entry exposes received time, authenticated sender when known, resolved channel when known, outcome, reason category, and catch-all status. It must not expose raw MIME or reply/channel tokens in ordinary event payloads. Any API addition is documented in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/`.
