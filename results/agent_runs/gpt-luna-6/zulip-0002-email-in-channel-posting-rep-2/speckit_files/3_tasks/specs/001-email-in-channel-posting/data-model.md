# Data Model: Email-In Channel Posting

## Realm email-in configuration

Extends `Realm` with organization-wide email-in controls.

| Field | Type | Rules |
|---|---|---|
| `email_in_enabled` | Boolean | Default false. When false, channel addresses and reply addresses cannot create messages. The server's existing `EMAIL_GATEWAY_PATTERN` must also be configured. |
| `email_in_catchall_channel` | Nullable FK to `Stream` | Must belong to the same realm, be active, and be eligible for email-in. Nullable means no catch-all. |
| `email_in_remote_image_hosts` | JSON/list of hostnames | Empty by default. Only exact administrator-approved hosts are eligible for remote image retrieval. |

Changing realm-wide email-in, catch-all, or remote-image settings is administrator-only and recorded as a configuration audit action.

## Channel email-in setting

Add `Stream.email_in_enabled`, a Boolean defaulting to false. Only users with channel-management permission can change it. A channel address remains stored when disabled, but no new post or reply is accepted until both realm and channel controls are enabled.

## `ChannelInboundAddress`

New channel-owned route record, distinct from legacy `ChannelEmailAddress`.

| Field | Type | Rules |
|---|---|---|
| `realm` | Nullable FK to `Realm` plus immutable realm ID snapshot | Must match the channel's realm while active. Snapshot preserves stale-route recognition if the realm is later deleted. |
| `channel` | Nullable FK to `Stream` with `SET_NULL`, plus immutable channel ID snapshot | Must match the realm while active. Snapshot and token tombstone survive channel deletion. |
| `token` | Random secret | Non-guessable, unique, and never reused after rotation. |
| `created_by` | Nullable FK to `UserProfile` | Must have permission to manage email-in for the channel when created; may be null if the account is later deleted. |
| `created_at` | Timestamp | Set on creation. |
| `revoked_at` | Nullable timestamp | Non-null disables the route. Rotating creates a new row/token and makes the old route a retained tombstone. |

The rendered route is `channel+<channel_id>+<token>@<gateway_host>`. Historical rows are retained as token tombstones; a conditional unique constraint permits only one non-revoked row per channel. Deactivation/deletion revokes the row before nulling its channel/realm foreign keys. A route is accepted only if the realm and channel are enabled, active, same-realm, and the token matches the current row. Stale tokens and IDs found in tombstones are not catch-all candidates.

## `ChannelExternalParticipant`

Represents an outside collaborator without a Zulip account.

| Field | Type | Rules |
|---|---|---|
| `realm` | FK to `Realm` | Must match the channel's realm. |
| `channel` | FK to `Stream` | Defines the entire access scope. |
| `email` | Email address | Normalized for comparison; unique per active channel authorization. |
| `display_name` | String | Optional manager-provided name, escaped for display. |
| `email_confirmed_at` | Nullable timestamp | Must be set after one-time confirmation of address control before inbound messages or outbound notifications are enabled. |
| `verification_token_hash` | Nullable string | Hashed one-time confirmation token; cleared after use or expiry. |
| `verification_expires_at` | Nullable timestamp | Confirmation expires 72 hours after issuance. |
| `authorized_by` | FK to `UserProfile` | Must be an authorized channel manager. |
| `authorized_at` | Timestamp | Set at authorization time. |
| `revoked_at` | Nullable timestamp | Revocation immediately invalidates inbound messages and outstanding reply tokens. |
| `email_notifications_enabled` | Boolean | Default false; if true, channel messages selected by the channel notification policy may be emailed with a participant-bound reply address. |

The record does not create a `UserProfile`, login, realm subscription, or permission to read channel history. It authorizes only email delivery to the associated channel. Every email delivery rechecks active status and current channel policy.

## External sender attribution on messages

Extend the message representation with a nullable `external_sender` FK to `ChannelExternalParticipant`.

- Existing messages and messages from Zulip accounts keep the existing `Message.sender` behavior.
- For an external post, `Message.sender` remains the realm's email-gateway service user for internal compatibility, and `external_sender` is the authoritative sender shown to clients and bound to reply notifications.
- API responses include an optional `external_sender` object with stable participant ID and escaped display name. Existing `sender_id` semantics remain unchanged for existing messages and clients; updated clients render the external sender object when present.
- The relation must point to a non-revoked participant authorized for the message's channel. No external participant is exposed as a normal Zulip user or mention target.

## `ChannelEmailReplyAddress`

New model for channel notification replies; direct-message replies continue to use `MissedMessageEmailAddress`.

| Field | Type | Rules |
|---|---|---|
| `message` | FK to `Message` | Must be a channel message and remain available for reply routing. |
| `user_profile` | Nullable FK to `UserProfile` | One of this and `external_participant` must be set. For members, must be in the message's realm and current send access is rechecked. |
| `external_participant` | Nullable FK to channel external participant | One of this and `user_profile` must be set. Participant's channel must match the message channel and authorization must remain active. |
| `token` | Random secret | Unique, high entropy, and used in `reply+<reply_token>@<gateway_host>`. |
| `created_at` | Timestamp | Recorded at token creation. |
| `revoked_at` | Nullable timestamp | Revokes a reply route explicitly. |

The database enforces exactly one participant identity. There is no short fixed expiry; delivery is allowed only while the referenced message exists, token is not revoked, sender authentication matches the bound identity, and current channel permission remains valid.

## `InboundEmailDeliveryAudit`

Dedicated metadata-only model for operational review.

| Field | Type | Rules |
|---|---|---|
| `received_at` | Timestamp | Indexed; set by the gateway worker. |
| `sender_email` | Email address | Normalized address observed after trusted ingress processing. |
| `resolved_user` | Nullable FK to `UserProfile` | Set only for uniquely resolved account identities. |
| `external_participant` | Nullable FK to channel external participant | Set only when the external participant is uniquely resolved. |
| `channel` | Nullable FK to `Stream` | Set when a destination is resolved. |
| `outcome` | Enum | Accepted, catch-all accepted, rejected, or bounced, including recipient-stage SMTP rejections. |
| `reason_code` | Nullable enum/string | Bounded code for route, authentication, permission, rate, content, or size failures; no raw exception or message body. |
| `transport_id` | Nullable unique string | Gateway-generated per-recipient identifier for idempotent processing and support correlation. |

Audit records never contain raw MIME, body excerpts, attachments, authentication headers, or address tokens. Only realm administrators can query them. Raw messages are not retained; if later operational work adds raw retention, it must have access controls and automatic deletion within seven days.

## Existing entities reused

- `Realm` and `Stream` provide ownership and current email-in controls.
- `ChannelEmailAddress` remains the legacy fixed-sender address type and continues to route through its current path.
- `MissedMessageEmailAddress` remains the direct-message reply-address type.
- `Message`, the standard message actions, existing upload storage, and existing email-notification delivery remain the message and media foundations.
