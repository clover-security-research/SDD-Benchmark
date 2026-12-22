# Phase 1 Data Model: Email-In Channel Posting

Design decisions are in [research.md](research.md). Paths are relative
to the repository root.

## Summary of schema changes

| Model | Change | Migration |
|-------|--------|-----------|
| `Stream` (`zerver/models/streams.py`) | Add `email_in_enabled`, `email_in_unverified_sender_policy` | New (`db_default`, no table rewrite) |
| `Realm` (`zerver/models/realms.py`) | Add `email_in_sender_attribution_enabled`, `email_in_catch_all_channel` | New |
| `ChannelEmailAddress` | No schema change. Token regeneration added. | — |
| `MissedMessageEmailAddress` | No schema change. New token format, expiry, revocation. | — |
| `AuditLogEventType` (`zerver/models/realm_audit_logs.py`) | Add `CHANNEL_EMAIL_ADDRESS_REGENERATED = 610`, `USER_EMAIL_REPLY_ADDRESSES_REVOKED = 136` (the next free values in each block) | None (`PositiveSmallIntegerField`) |
| Inbound email event | Structured log record, **not** a table (research R11) | — |

---

## Channel inbound address: `ChannelEmailAddress` (existing)

| Field | Type | Notes |
|-------|------|-------|
| `realm` | FK Realm | Owning realm. Attribution is matched only here (FR-013). |
| `channel` | FK Stream | Must equal `<channel_id>` in the new address format (FR-005). |
| `creator` | FK UserProfile, nullable | The user who generated the address. Can regenerate it (FR-007). |
| `sender` | FK UserProfile | **Fallback sender**: the Email Gateway bot, the creator, or a bot the creator owns (FR-014). |
| `email_token` | char(32), unique | `secrets.token_hex(16)` = 128 bits (FR-004). Replaced on regeneration. |
| `date_created` | datetime | |
| `deactivated` | bool | Set when the channel is archived, cleared when it is unarchived (existing). |

**Validation and resolution**:
- New format: `channel+<channel_id>+<token>`. Resolves only when the
  token *and* the channel id match the same row (FR-005).
- Legacy format: `[<slug>.]<token>[.flags]`. Resolves by token alone
  (FR-003).
- A resolved row is *accepting mail* only when all of these hold:
  - `deactivated` is false;
  - `channel.deactivated` is false;
  - `channel.email_in_enabled` is true, or `EMAIL_IN_ENABLED` is off.

  If any check fails, the outcome is `address_not_accepting_mail`, and
  the mail is **not** routed to catch-all (FR-036).

**Unverified-sender policy**: There is no per-row field. It is read from
`channel.email_in_unverified_sender_policy` (R4).

**State transitions**:

```text
(none) --get_channel_email_token--> active
active --regenerate (creator: own rows; channel admin: all rows)--> active with new token, old token dead
active --channel archived--> deactivated --channel unarchived--> active
active --channel.email_in_enabled=false--> active, but not accepting mail
```

## Reply token: `MissedMessageEmailAddress` (existing)

| Field | Type | Notes |
|-------|------|-------|
| `message` | FK Message, CASCADE | The referenced message. Deleting the message deletes the token. |
| `user_profile` | FK UserProfile | The only user the reply can post as (FR-020). |
| `email_token` | char(34), unique | Legacy: `mm` + 32 hex. New: 32 hex, sent as `reply+<hex>` (FR-009). |
| `timestamp` | datetime, indexed | Issue time. Expiry = `timestamp + EMAIL_GATEWAY_REPLY_TOKEN_EXPIRY_DAYS` (FR-023). |
| `times_used` | int | Existing counter. |

**Usability checks** (run at processing time, in this order):
1. The token exists (otherwise `conversation_unavailable`).
2. The token has not expired (otherwise `conversation_unavailable`, with
   a link to the conversation).
3. `user_profile.is_active` (otherwise nothing is posted, and no bounce,
   because there is no active owner).
4. If the sender is verified, `From` equals `user_profile.delivery_email`,
   case-insensitively (otherwise `sender_mismatch`, and no post) (FR-022).
5. Channel messages only: `has_message_access(user, message)` and the
   posting permission check in `check_send_message` pass (otherwise
   `permission_denied`) (FR-021).

**State transitions**:

```text
issued --used--> issued (times_used++)
issued --expiry passes--> expired --daily cleanup--> deleted
issued --user revokes all / message deleted--> deleted
```

## Channel email-in settings: new `Stream` fields

| Field | Type | Default | Who edits | Notes |
|-------|------|---------|-----------|-------|
| `email_in_enabled` | `BooleanField(db_default=True)` | `True` | `can_administer_channel_group` | Defaults to on, so existing addresses keep working (FR-002, FR-003). |
| `email_in_unverified_sender_policy` | `PositiveSmallIntegerField(db_default=1)` | `1` | `can_administer_channel_group` | Enum `EmailInUnverifiedSenderPolicyEnum`: `post_as_fallback_sender = 1`, `reject = 2` (FR-014). |

Both are added to `Stream.API_FIELDS`, `Stream.property_types` and the
`stream`/`update` event schema. Changes write `CHANNEL_PROPERTY_CHANGED`
(FR-039). Both are ignored when `EMAIL_IN_ENABLED` is off.

## Realm email-in settings: new `Realm` fields

| Field | Type | Default | Who edits | Notes |
|-------|------|---------|-----------|-------|
| `email_in_sender_attribution_enabled` | `BooleanField(db_default=True)` | `True` | realm admins | When off, every channel email follows FR-014 (FR-012). |
| `email_in_catch_all_channel` | `ForeignKey(Stream, null=True, on_delete=SET_NULL, related_name="+")` | `NULL` (disabled) | realm admins | Must be `invite_only` and not `is_web_public`. Cleared automatically when the channel is archived or made public (FR-033, FR-034). |

Both are exposed in `realm` register data (`realm_email_in_sender_attribution_enabled`,
`realm_email_in_catch_all_channel_id`) and in `realm`/`update_dict`
events. Changes write `REALM_PROPERTY_CHANGED`.

Reply-token expiry is a **server** setting, not a realm field (see
research R6 for why).

## Server settings (new, `zproject/default_settings.py`)

| Setting | Default | Purpose |
|---------|---------|---------|
| `EMAIL_IN_ENABLED` | `False` | Master switch (FR-001). |
| `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS` | `[]` | Trusted `Authentication-Results` sources (FR-011). |
| `EMAIL_GATEWAY_REPLY_TOKEN_EXPIRY_DAYS` | `90` | FR-023. |
| `EMAIL_GATEWAY_MAX_MESSAGE_BYTES` | `25 * 1024 * 1024` | SMTP `data_size_limit`, and the "too large" bounce threshold. |
| `EMAIL_GATEWAY_REMOTE_IMAGE_LIMITS` | `{max_images: 10, max_bytes_per_image: 10 MiB, max_total_bytes: 25 MiB, total_timeout_seconds: 30}` | FR-029. |
| Rate-limit rules (computed settings) | see research R10 | FR-037. |

## Transient (in-memory) types: `zerver/lib/email_mirror*.py`

- `SenderVerification` (dataclass) has these fields:
  - `verified: bool`
  - `source: Literal["builtin", "trusted_header", "none"]`
  - `from_address: str | None`, the single parsed `From` addr-spec
  - `detail: str`, used for logs only
- `InboundRoute` is one of:
  - `ChannelRoute(address: ChannelEmailAddress, options)`
  - `ReplyRoute(mm_address)`
  - `CatchAllRoute(realm, original_to)`
  - `Unroutable(reason)`
- `InboundOutcome` (enum) has these values:
  - `posted_attributed`, `posted_fallback`, `posted_catch_all`
  - `rejected_unverified_sender`, `permission_denied`,
    `address_not_accepting_mail`, `conversation_unavailable`
  - `sender_mismatch`, `too_large`, `malformed`, `rate_limited`, `dropped`
- `BounceReason` (enum, the user-visible subset) has these values:
  - `permission_denied`
  - `too_large`
  - `malformed`
  - `address_not_accepting_mail`
  - `conversation_unavailable`

## Inbound email event (log record)

There is one line per processed email in `/var/log/zulip/email_mirror.log`
(FR-038). It contains:

- `outcome`
- `route`
- `verified` and its `source`
- `claimed_from`, with the local part redacted
- `user_id`
- `realm`
- `channel_id`
- `bounce` (`sent` or `suppressed:<reason>`)

Gateway tokens are redacted with `redact_email_address`. The timestamp
comes from the log formatter.

## Queue event: `email_mirror` (extended)

```json
{
  "rcpt_to": "channel+12+<token>@gateway.example.com",
  "msg_base64": "...",
  "peer_ip": "203.0.113.5",
  "helo": "mail.example.com",
  "mail_from": "priya@example.com"
}
```

`peer_ip`, `helo` and `mail_from` are new and optional. They are present
only when the event comes from the built-in SMTP server, and the worker
uses them only for the built-in SPF check. Events from an older server
version, without these fields, are still processed, with built-in SPF
unavailable.

## Queue event: `deferred_work` type `email_mirror_fetch_remote_images` (new)

```json
{"type": "email_mirror_fetch_remote_images", "message_id": 123, "user_id": 45, "urls": ["https://cdn.example.com/a.png"]}
```
