# Data Model: Email-In Channel Posting

**Feature**: `001-email-in-channel-posting` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models live in the `zerver` app and follow existing conventions
(`zerver/models/*.py`, re-exported from `zerver/models/__init__.py`). Schema
changes are delivered as Django migrations starting at `0819_…` (latest on the
base commit is `0818_usersetting_web_right_click_opens_message_actions_menu`).
Per AGENTS.md "When to Pause and Discuss", the migrations below need maintainer
review before implementation.

## 1. `ChannelInboundEmailAddress` (new) — spec entity "Channel inbound address"

File: `zerver/models/streams.py` (next to `ChannelEmailAddress`).

| Field | Type | Notes |
|---|---|---|
| `id` | AutoField | |
| `realm` | FK `Realm`, CASCADE | Denormalized for realm-scoped queries/export. Must equal `channel.realm`. |
| `channel` | OneToOne `Stream`, CASCADE, `related_name="inbound_email_address"` | One address per channel. |
| `email_token` | CharField(64), unique, db_index | `secrets.token_hex(32)`. Never logged or audited. |
| `enabled` | BooleanField, default `False` | FR-002. |
| `accept_outside_senders` | BooleanField, default `False` | FR-014. Must be `False` when `channel.invite_only`. |
| `date_created` | DateTimeField, default now | |
| `date_token_rotated` | DateTimeField, null | Set on regenerate. |

**Validation rules**
- Created lazily by `get_or_create_channel_inbound_email_address(channel)` the
  first time a permitted user fetches the address.
- `accept_outside_senders=True` rejected (`JsonableError`) if
  `channel.invite_only`; cleared automatically by `do_change_stream_permission`
  when a channel becomes private.
- Routing requires `channel.id == <id in address>` **and**
  `compare_digest(email_token, <token in address>)` (FR-005).

**State transitions**

```text
(absent) --first GET by poster--> disabled
disabled --admin enables--> enabled
enabled  --admin disables--> disabled
any      --admin regenerates--> same state, new token (old token dead immediately)
any      --channel made private--> accept_outside_senders = False
any      --channel archived--> unchanged row; mail rejected (channel.deactivated)
```

Export/import: added to `zerver/lib/export.py` realm tables; **tokens are
regenerated on import** (as with other secrets) to avoid cross-server reuse.

## 2. `MissedMessageEmailAddress` (changed) — spec entity "Reply address"

File: `zerver/models/scheduled_jobs.py`.

| Change | Detail |
|---|---|
| `email_token` `max_length` 34 → 64 | New `reply+` tokens are 64 hex. Legacy `mm` tokens unchanged. |
| `__str__` | `reply+<token>` when the token is not `mm`-prefixed; legacy otherwise. |
| Expiry | Derived: `timestamp + EMAIL_IN_REPLY_ADDRESS_VALIDITY_DAYS` (90). No new column. Applies to new-format tokens only. |
| Index | Existing `timestamp` index supports cleanup query. |

**Lifecycle**: created by `create_missed_message_address` (new format only for
channel messages when `EMAIL_IN_ENABLED`); `times_used` incremented per
accepted reply; deleted on user deactivation (all formats, FR-022) and by the
daily cleanup when expired (new format only).

## 3. `InboundEmailRecord` (new) — spec entity "Inbound email record"

File: new `zerver/models/email_in.py`.

| Field | Type | Notes |
|---|---|---|
| `id` | BigAutoField | |
| `realm` | FK `Realm`, CASCADE, null | Null when the realm cannot be determined (dropped unrecognized mail). |
| `received_at` | DateTimeField, db_index | |
| `address_kind` | PositiveSmallIntegerField (enum) | `CHANNEL`, `REPLY`, `LEGACY_CHANNEL`, `LEGACY_REPLY`, `UNRECOGNIZED`. |
| `claimed_from` | CharField(254) | Parsed `From` addr-spec, or empty if unparseable. |
| `authentication_result` | PositiveSmallIntegerField (enum) | `PASS`, `FAIL`, `NONE` (no trusted header), `UNTRUSTED_RELAY`. |
| `resolved_user` | FK `UserProfile`, SET_NULL, null | Identity the post was attributed to, or the reply-token user. |
| `channel` | FK `Stream`, SET_NULL, null | Target channel if resolved. |
| `message` | FK `Message`, SET_NULL, null | Posted message, if any. |
| `outcome` | PositiveSmallIntegerField (enum) | `POSTED`, `POSTED_AS_GATEWAY`, `CAUGHT_ALL`, `REJECTED`, `DROPPED`, `DUPLICATE`. |
| `reason` | PositiveSmallIntegerField (enum), null | See reason enum below. |
| `bounce_sent` | BooleanField | |
| `message_id_hash` | CharField(64), blank | sha256 hex of normalized `Message-ID`; used for dedup. |
| `size_bytes` | PositiveIntegerField | |

Indexes: `(realm, -received_at)` for the admin listing; `(channel,
message_id_hash)` for dedup (FR-018).

Never stored: tokens, local part of the recipient address, subject, body,
attachment names (FR-041). The recipient address is stored only as
`address_kind` + `channel`.

**Reason enum** (`EmailInRejectionReason`), shared by audit and bounces:
`ADDRESS_NOT_RECOGNIZED`, `EMAIL_IN_DISABLED`, `PERMISSION_DENIED`,
`SENDER_NOT_VERIFIED`, `OVERSIZE`, `ATTACHMENTS_TOO_LARGE`, `MALFORMED`,
`REPLY_ADDRESS_EXPIRED`, `REPLY_FROM_MISMATCH`, `MESSAGE_DELETED`,
`USER_DEACTIVATED`, `CHANNEL_ARCHIVED`, `RATE_LIMITED`, `AUTOMATED_MAIL`,
`CATCH_ALL_INVALID`.

**Retention**: deleted after `EMAIL_IN_AUDIT_RETENTION_DAYS` (90) by
`manage.py delete_expired_email_in_data`. Excluded from realm export: it is
short-lived operational logging that references claimed external addresses;
the exclusion is listed in `zerver/lib/export.py`'s non-exported tables.

## 4. `Realm` (changed) — spec entity "Organization email-in settings"

File: `zerver/models/realms.py`.

| Field | Type | Notes |
|---|---|---|
| `email_in_catch_all_stream` | FK `Stream`, SET_NULL, null, `related_name="+"` | Null = catch-all off. Follows the `new_stream_announcements_stream` pattern; API name `email_in_catch_all_channel_id`. |

Validation (`is_valid_email_in_catch_all_channel`): see research §11. Change
via `do_set_realm_email_in_catch_all_channel` → `RealmAuditLog`
`REALM_PROPERTY_CHANGED` + `realm` `update` event (sent to admins only, as the
channel may be private).

## 5. `RealmAuditLog` event types (changed)

File: `zerver/models/realm_audit_logs.py` (`AuditLogEventType`).

| Constant | Value | `extra_data` |
|---|---|---|
| `CHANNEL_EMAIL_IN_SETTINGS_CHANGED` | 610 | `{"property": "enabled"|"accept_outside_senders", "old_value": bool, "new_value": bool}` |
| `CHANNEL_EMAIL_IN_ADDRESS_REGENERATED` | 611 | `{}` (no token values) |

`modified_stream` set to the channel; `acting_user` set (null for automatic
changes such as privacy-driven clearing).

## 6. Raw inbound message (spec entity) — not modeled

FR-043 is optional; deferred (research §14).

## Relationships

```text
Realm 1───* ChannelInboundEmailAddress *───1 Stream (one-to-one)
Realm 1───0..1 email_in_catch_all_stream ──> Stream
UserProfile 1───* MissedMessageEmailAddress *───1 Message
Realm 1───* InboundEmailRecord ──> (Stream?, UserProfile?, Message?)
```

## Server settings (not DB, `zproject/default_settings.py`)

| Setting | Default | Requirement |
|---|---|---|
| `EMAIL_IN_ENABLED` | `False` | FR-001 |
| `EMAIL_IN_TRUSTED_AUTHSERV_IDS` | `[]` | FR-009 |
| `EMAIL_IN_TRUSTED_RELAY_IPS` | `[]` | FR-009 |
| `EMAIL_IN_REPLY_ADDRESS_VALIDITY_DAYS` | `90` | FR-020 |
| `EMAIL_IN_REPLY_REQUIRE_AUTHENTICATION` | `True` | FR-020/D5 |
| `EMAIL_IN_MAX_MESSAGE_SIZE` | `25 * 1024 * 1024` | FR-038 |
| `EMAIL_IN_MAX_REMOTE_IMAGES` | `20` | FR-026 |
| `EMAIL_IN_REMOTE_IMAGE_TIMEOUT_SECONDS` | `10` | FR-026 |
| `EMAIL_IN_FETCH_REMOTE_IMAGES_WITHOUT_PROXY` | `False` | FR-025 |
| `EMAIL_IN_DEDUP_WINDOW_HOURS` | `24` | FR-018 |
| `EMAIL_IN_BOUNCE_QUOTE_MAX_CHARS` | `10000` | FR-031 |
| `EMAIL_IN_AUDIT_RETENTION_DAYS` | `90` | FR-040 |
| `RATE_LIMITING_EMAIL_IN_SENDER_RULES` | `[(3600, 30)]` | FR-037 |
| `RATE_LIMITING_EMAIL_IN_BOUNCE_RULES` | `[(3600, 5)]` | FR-032 |

All documented in `zproject/prod_settings_template.py` and
`docs/production/email-gateway.md`.
