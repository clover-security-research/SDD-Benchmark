# Data Model: Email-In Channel Posting

This design extends Zulip's existing `Stream`, `Realm`, `MissedMessageEmailAddress`, and message/attachment records. New names below describe the logical model; implementation should follow current model placement and migration conventions.

## Realm Email-In Configuration

Organization-level configuration associated with `Realm`.

| Field | Type | Rules |
|---|---|---|
| `email_in_enabled` | Boolean | Default false. When false, new channel-address and reply routes for the feature are rejected. |
| `email_in_default_channel` | Nullable FK to `Stream` | Must be in the same realm and active. Each sender must independently pass current send permission for the catch-all channel at delivery time. `#email` is the initial selection when that channel already exists; otherwise an administrator selects a channel. |
| `email_in_trusted_image_hosts` | Normalized host allowlist | Hostnames only; organization administrators manage it. An empty allowlist means no remote image fetch. Validate values and enforce SSRF-safe fetching regardless of allowlisting. |
| `email_gateway_host` / host mapping | Hostname resolved from trusted gateway configuration | Maps the recipient domain to exactly one realm. Must not be inferred from an unverified message header. Required to route arbitrary unmatched local-parts to a realm catch-all. |

Realm-level transitions:

- Disabled → enabled only after the trusted ingress is configured and the admin confirms the catch-all/trusted-host settings.
- Enabled → disabled stops processing feature addresses and notification replies for that realm. Existing tokens remain stored but unusable; re-enabling does not rotate them automatically.
- Changing the catch-all affects only subsequently received unmatched addresses; it does not alter messages already posted.

## Channel Inbound Address

One logical record per channel, proposed as a one-to-one `ChannelInboundEmailAddress` related to `Stream`. This is separate from the existing `ChannelEmailAddress`, which represents legacy addresses with a selected fixed sender.

| Field | Type | Rules |
|---|---|---|
| `channel` | One-to-one FK to `Stream` | Channel belongs to one realm and supplies realm context. Deleted with the channel. |
| `token` | Unique high-entropy secret | Random, unguessable, and rotatable by an authorized channel administrator. It is routing data, not authorization. Never log or expose the address to users without channel send permission. |
| `enabled` | Boolean | Default false. Both this flag and `Realm.email_in_enabled` must be true to accept a direct post. |
| `created_at` | Timestamp | Set when the address is provisioned. |
| `updated_at` | Timestamp | Updated when channel state or token changes. |

The recipient is `channel+<channel_id>+<token>@<realm_gateway_host>`. Address lookup must verify the channel ID, token, host-to-realm association, active channel, organization gate, and channel-level enabled state. A recognized disabled address is rejected and never falls through to catch-all. The address itself does not make a user a member or grant permission.

## Authenticated Sender Identity

No separate account row is introduced. The ingress provides a trusted authentication result and the asserted email address; Zulip resolves it to a `UserProfile` by exact, case-insensitive `delivery_email` within the realm.

Validation rules:

- The identity assertion must come from the configured trusted gateway and represent an aligned DMARC pass (aligned SPF or DKIM) under the chosen gateway policy. Reject missing, failed, or untrusted assertions.
- Match exactly one active eligible user in the destination realm. Zero or multiple matches are rejected.
- Never derive sender identity from the envelope sender or an untrusted `From` header alone.
- Immediately before sending, apply `access_stream_for_send_message` and the normal Zulip message validation. Private-channel membership and posting rules remain authoritative.
- On a reply, the resolved user must be the same user stored in reply context.

## Reply Context

Use existing `MissedMessageEmailAddress` in `zerver/models/scheduled_jobs.py`.

| Existing field | Role in this feature |
|---|---|
| `email_token` | High-entropy reply token represented in `reply+<reply_token>@<realm_gateway_host>`. Keep old token decoding during migration. |
| `user_profile` | Intended replying account; must match the trusted ingress identity. |
| `message` | Original message. Its current channel and topic are reloaded at delivery time. |
| `timestamp`, `times_used` | Existing operational metadata; may support diagnostics but do not override permission checks. |

The token remains valid for old notifications while the referenced message, user, channel, and permissions remain valid. Disabling email-in at realm or channel level revokes email replies to that channel. Deleting the original message or channel invalidates the context through existing foreign-key behavior. A failed or mismatched reply creates no message.

## Inbound Delivery Record

Add a durable metadata-only record, proposed as `EmailGatewayDelivery`, to satisfy audit and idempotency requirements.

| Field | Type | Rules |
|---|---|---|
| `delivery_key` | Unique digest/string | Provider delivery ID when trusted; otherwise a stable digest over normalized Message-ID, target recipient, verified sender, and message bytes. Protect with a DB uniqueness constraint. |
| `realm` | FK to `Realm` | Realm selected from trusted gateway host. |
| `sender_email` | Email string, nullable | Trusted asserted identity if available; omit or redact when unsafe. |
| `sender` | Nullable FK to `UserProfile` | Resolved unique account, when available. |
| `channel` | Nullable FK to `Stream` | Resolved direct or catch-all target, when available. |
| `outcome` | Enum/string | `posted`, `rejected`, `bounced`, or `catch_all_posted`; store the terminal outcome and safe error code. |
| `duplicate_count` | Integer | Number of repeated delivery attempts observed for this idempotency key; increment instead of posting again. |
| `message` | Nullable FK to `Message` | Created message when posted; no body copy in the audit row. |
| `received_at` | Timestamp | Ingress receive time. |
| `is_catch_all` | Boolean | Explicitly marks catch-all routing. |

Delivery processing is idempotent: a unique delivery key is claimed before posting, and concurrent/retried work cannot create a second message. Persist sender, target, outcome, and time for authorized operational administrators. Do not persist raw MIME or quoted content in this table.

## Raw Inbound Email

Store the received RFC 5322 message separately from the durable audit row for troubleshooting, with access limited to authorized operational administrators. Include a foreign key to the delivery record, raw MIME bytes, receive time, and `expires_at`. Enforce a maximum seven-day retention period and delete the raw payload automatically at expiry; a shorter organization-specific retention period may be supported, but no setting may extend the maximum without a separate explicit policy decision. Never expose raw messages to ordinary channel participants or include them in logs.

## Email Content Items

Do not create a parallel file model. Named attachments and inline images are validated and stored using existing `Attachment`, `ImageAttachment`, `upload_message_attachment`, and message Markdown processing. Map MIME `Content-ID` references to uploaded image URLs while building the message. Remote image fetch results become normal uploaded image attachments only after realm allowlist, URL, DNS/IP, redirect, size, timeout, and image-format checks.

Optional content failure behavior:

- Unsupported attachment or inaccessible/untrusted remote image: omit that item and continue with valid text, unless the entire message exceeds a hard configured limit.
- Oversized message or attachment: reject before message creation; no partial channel message or orphaned upload.
- Malformed MIME with no readable text body: reject and send a bounded error only when the sender is safely authenticated.

