# Data Model: Email-In Channel Posting

**Feature**: `001-email-in-channel-posting` | **Date**: 2026-12-26

All models are Django models in the `zerver` app (PostgreSQL). Migration
numbers are assigned at implementation time; follow
`docs/subsystems/schema-migrations.md`. All new columns have defaults or are
nullable, so each migration is safe to deploy on its own.

## Changes to existing models

### `Stream` (`zerver/models/streams.py`)

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `email_in_enabled` | `BooleanField` | `False` | Per-channel switch (FR-041). |
| `email_in_allow_senders_without_accounts` | `BooleanField` | `False` | Opt-in for FR-012. Only meaningful when `email_in_enabled`. |

Both are ordinary channel properties: included in stream/subscription
objects, changed through `do_change_stream_property`-style actions by users in
`can_administer_channel_group`, announced by `stream` `update` events, and
recorded as `RealmAuditLog.CHANNEL_PROPERTY_CHANGED`.

### `Realm` (`zerver/models/realms.py`)

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `email_in_catch_all_channel` | `ForeignKey(Stream, null=True, on_delete=SET_NULL, related_name="+")` | `None` | Catch-all destination (FR-038). Follows the pattern of `moderation_request_channel`; exposed as `realm_email_in_catch_all_channel_id` (`-1` when unset). Cleared when the channel is archived. |

### `RealmAuditLog` event types (`zerver/models/realm_audit_logs.py`)

- `CHANNEL_EMAIL_IN_ADDRESS_REGENERATED` — `modified_stream`, `acting_user`;
  no token in `extra_data`.
- `USER_EMAIL_IN_REPLY_TOKENS_REVOKED` — `modified_user`, `acting_user`,
  `extra_data = {"reason": "requested" | "password_changed" | "email_changed" | "deactivated"}`.

### Unchanged

`ChannelEmailAddress` and `MissedMessageEmailAddress` are not modified
(FR-006, FR-024).

## New models

New file `zerver/models/email_in.py`, re-exported from
`zerver/models/__init__.py`.

### `ChannelEmailInAddress` — "Channel inbound address"

| Field | Type | Notes |
| --- | --- | --- |
| `realm` | `ForeignKey(Realm, CASCADE)` | |
| `channel` | `OneToOneField(Stream, CASCADE)` | Exactly one current address per channel (FR-001). |
| `token` | `CharField(max_length=32, unique=True)` | `secrets.token_hex(16)`. Compared with `hmac.compare_digest`. |
| `issued_by` | `ForeignKey(UserProfile, null=True, SET_NULL, related_name="+")` | Who enabled or last regenerated. |
| `date_issued` | `DateTimeField(default=timezone_now)` | |

- Created when email-in is first enabled for the channel.
- Regeneration overwrites `token`, `issued_by`, `date_issued` in one update;
  the old token then matches nothing (FR-004).
- Disabling keeps the row; re-enabling restores the same address (US4
  independent test).
- Validity at use time additionally requires: `settings.EMAIL_IN_ENABLED`,
  `channel.email_in_enabled`, channel not archived, realm active.

### `EmailInReplyToken` — "Reply token"

| Field | Type | Notes |
| --- | --- | --- |
| `realm` | `ForeignKey(Realm, CASCADE)` | |
| `user_profile` | `ForeignKey(UserProfile, CASCADE)` | The identity a reply posts as. |
| `message` | `ForeignKey(Message, null=True, SET_NULL)` | Target conversation is this message's *current* channel and topic (FR-019). |
| `token_hash` | `CharField(max_length=64, unique=True)` | SHA-256 hex of the 40-hex token. The token itself is not stored (FR-018). |
| `date_issued` | `DateTimeField(default=timezone_now)` | |
| `expires_at` | `DateTimeField(db_index=True)` | `date_issued + EMAIL_IN_REPLY_TOKEN_VALIDITY_DAYS`. |
| `times_used` | `PositiveIntegerField(default=0)` | Incremented atomically with `F()` under row lock. |
| `revoked_at` | `DateTimeField(null=True)` | |

Index: (`user_profile`, `revoked_at`) for bulk revocation.

State:

```text
            issue
              │
              ▼
          ┌────────┐  use (times_used += 1, re-check user + permissions)
          │ active │◄──┐
          └─┬─┬─┬──┘───┘
 now ≥ expires_at │ │ times_used ≥ max        revoke (self / admin / password /
            │     │ └──────────────┐           email change / deactivation)
            ▼     ▼                ▼
        expired  exhausted       revoked        → all refused; rows deleted by
                                                  the daily cleanup job after
                                                  expires_at
```

`message IS NULL` (referenced message deleted) → refused with explanation.

### `EmailInLog` — "Inbound audit record" (also the duplicate guard)

| Field | Type | Notes |
| --- | --- | --- |
| `received_at` | `DateTimeField(default=timezone_now, db_index=True)` | |
| `realm` | `ForeignKey(Realm, null=True, CASCADE)` | Null when no realm could be resolved. |
| `recipient_redacted` | `CharField(max_length=320)` | Envelope recipient with token characters replaced (FR-046). |
| `target_kind` | `PositiveSmallIntegerField` choices: `CHANNEL`, `REPLY`, `CATCH_ALL`, `UNKNOWN` | |
| `channel` | `ForeignKey(Stream, null=True, SET_NULL)` | Resolved target, if any. |
| `claimed_sender` | `CharField(max_length=320)` | `From` address as claimed. |
| `verification_result` | `PositiveSmallIntegerField` choices: `VERIFIED_DKIM`, `VERIFIED_SPF`, `UNVERIFIED`, `NOT_EVALUATED` | |
| `resolved_user` | `ForeignKey(UserProfile, null=True, SET_NULL)` | |
| `outcome` | `PositiveSmallIntegerField` choices: `POSTED`, `POSTED_WITH_OMISSIONS`, `ROUTED_TO_CATCH_ALL`, `REFUSED_AT_SMTP`, `REFUSED`, `DROPPED`, `DUPLICATE` | Exactly one per row (SC-009). |
| `reason` | `CharField(max_length=64)` | Machine-readable code, e.g. `unknown_address`, `sender_unverified`, `permission_denied`, `rate_limited`, `reply_token_expired`, `no_content`, `automated_mail`. |
| `message` | `ForeignKey(Message, null=True, SET_NULL)` | The resulting post. |
| `failure_notice_sent` | `BooleanField(default=False)` | |
| `fingerprint` | `CharField(max_length=64, null=True)` | SHA-256 of `Message-ID` + claimed sender, or of the raw message. Null for SMTP-time refusals. |
| `size_bytes` | `PositiveIntegerField` | |

Constraint: unique (`target_kind`, `channel`/reply-token target id,
`fingerprint`) where `fingerprint IS NOT NULL` — enforces FR-015. Implemented
with a `dedup_key` char column holding `"<kind>:<target id>:<fingerprint>"`,
`unique=True, null=True`.

No message body, attachment content, or full token is ever written here.

### `EmailInRawMessage`

| Field | Type | Notes |
| --- | --- | --- |
| `log` | `OneToOneField(EmailInLog, CASCADE)` | |
| `realm` | `ForeignKey(Realm, null=True, CASCADE)` | So organization deletion removes it. |
| `content` | `BinaryField` | Raw RFC 5322 bytes. |
| `expires_at` | `DateTimeField(db_index=True)` | `received_at + EMAIL_IN_RAW_MESSAGE_RETENTION_DAYS`. |

Written only for outcomes other than `POSTED`, and only when retention days
> 0. No API or UI reads this table.

## Non-persistent types (`zerver/lib/email_in.py`)

- `SenderVerification` — dataclass carried in the queue event:
  `result`, `from_address`, `method`, `aligned_domain`.
- `SenderResolution` — `VerifiedMember(user)`, `SenderWithoutAccount(address,
  verified)`, `Unverifiable`.
- `EmailInTarget` — `ChannelTarget(address_row)`, `ReplyTarget(token_row)`,
  `CatchAllTarget(realm, channel)`.
- `EmailInRefusal(Exception)` — carries a `reason` code and whether the
  detail may be disclosed to the sender.

## Export, import, and deletion

- `zerver/lib/export.py`: `zerver_channelemailinaddress`,
  `zerver_emailinreplytoken`, `zerver_emailinlog`, and
  `zerver_emailinrawmessage` are added to the non-exported table list with a
  comment, like `zerver_channelemailaddress` (secrets and operational logs are
  not portable). The two `Stream` flags are exported with the stream; on
  import a channel with `email_in_enabled` gets a fresh address lazily.
- Realm deletion/scrubbing removes all four tables' rows through cascades.
- Daily cleanup (new management command run from cron) deletes expired
  `EmailInRawMessage`, expired `EmailInReplyToken`, and `EmailInLog` rows older
  than `EMAIL_IN_LOG_RETENTION_DAYS`.
