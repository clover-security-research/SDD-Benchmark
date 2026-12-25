# Data Model: Email-In Channel Posting

Reasons for these choices are in [research.md](research.md). Names follow existing Zulip models.

## ChannelEmailInSettings (new, `zerver/models/streams.py`)

One row per channel, created when first needed. No row means that email-in is off.

| Field | Type | Notes |
| ----- | ---- | ----- |
| `channel` | `OneToOneField(Stream, CASCADE)` | |
| `realm` | `ForeignKey(Realm, CASCADE)` | Always equals `channel.realm` |
| `email_token` | `CharField(32)`, unique | `secrets.token_hex(16)`; never logged |
| `token_version` | `PositiveIntegerField`, default 1 | Incremented on replacement; lets a queued delivery detect it without storing the token |
| `enabled` | `BooleanField`, default `False` | FR-003 |
| `accept_outside_mail` | `BooleanField`, default `False` | FR-017 |
| `outside_mail_enabled_by` | `ForeignKey(UserProfile, null, SET_NULL)` | FR-019 |

**Rules**

- Changing any field requires permission to administer the channel. Turning on `accept_outside_mail` also requires being able to post there.
- Turning on `accept_outside_mail` sets `outside_mail_enabled_by` to the acting user, including when it was already on. Turning it off clears it.
- Outside mail is accepted only while `enabled`, `accept_outside_mail`, and "`outside_mail_enabled_by` is active and can post" all hold. The last is computed when needed, never stored. If the stored switch is on but the last part fails, the API reports `needs_reenabling`.
- Turning `enabled` off leaves the token and outside-mail choice in place. Archiving needs no change here: `channel.deactivated` is checked for each email.

## MissedMessageEmailAddress (existing, no schema change)

| `email_token` | Issued | Rules |
| ------------- | ------ | ----- |
| `mm` + 32 hex | Feature off, or direct messages | Exactly as today |
| `rt` + 32 hex | Feature on, channel messages | Verified sender must be `user_profile`; expires `EMAIL_IN_REPLY_ADDRESS_VALIDITY_DAYS` after `timestamp` |

`__str__` renders `rt` tokens as `reply+<token>`.

## Realm (existing, one new field)

`email_catch_all_channel`: `ForeignKey(Stream, null, SET_NULL)`, default null. Set only by organization administrators, only to an active private channel they can access, and only if the server has exactly one organization. Handled as `moderation_request_channel` is, including import remapping and being cleared when the channel is archived. At routing time the channel must still be private and active.

## InboundEmail (new, `zerver/models/email_in.py`)

Raw mail, stored only when at least one destination is queued. Operators only.

| Field | Type | Notes |
| ----- | ---- | ----- |
| `raw_message` | `BinaryField` | As received |
| `received_at` | `DateTimeField`, indexed | |

Deleted by `clean_up_email_in` once older than the retention period, or when all its deliveries finish if that period is 0. Never deleted while a delivery is pending.

## EmailInActivity (new, `zerver/models/email_in.py`)

One row per destination per received email. Operators only.

| Field | Type | Notes |
| ----- | ---- | ----- |
| `inbound_email` | `ForeignKey(InboundEmail, null, SET_NULL)` | Null if refused during delivery, or after cleanup |
| `received_at`, `completed_at` | `DateTimeField` | `received_at` is indexed |
| `destination_type` | small integer | `channel`, `reply`, `catch_all`, `unknown` |
| `realm` | `ForeignKey(Realm, null, CASCADE)` | Null if unresolved |
| `channel` | `ForeignKey(Stream, null, SET_NULL)` | Set only if the token matched |
| `token_version` | integer, null | Value at receipt |
| `reply_address` | `ForeignKey(MissedMessageEmailAddress, null, SET_NULL)` | |
| `intended_address` | `CharField`, blank | Catch-all only; token-like parts redacted |
| `sender_address` | `CharField(254)`, blank | Bare `From` address as claimed |
| `verification` | small integer | `verified`, `unverified`, `temperror` |
| `verification_detail` | `CharField` | For example `spf`, `dkim`, `spf-relay`, `dkim-recipient-unsigned` |
| `user_profile` | `ForeignKey(UserProfile, null, SET_NULL)` | Resolved user |
| `status` | small integer | See below |
| `reason` | small integer, null | See [failure reasons](contracts/email-processing.md#failure-reasons) |
| `message_id` | `BigIntegerField`, null | Resulting Zulip message; not a foreign key, so it survives deletion |
| `error_email` | small integer | `not_applicable`, `sent`, `rate_limited` |
| `dedupe_key` | `CharField(64)`, null, unique | Set only when posted |

No content, subject, or usable token is stored.

**Status**

```text
(received) ──> refused | dropped | deferred      decided during delivery
     │
     └──> pending ──> posted | refused | duplicate | failed
```

- `refused`: a rule rejected it. `dropped`: automated mail. `deferred`: the sending server was told to retry; that retry gets its own row. `failed`: an unexpected error or timeout, or pending for over an hour.
- Only `pending` rows change, under `select_for_update`, so a redelivered queue event does nothing.
- Setting `posted`, `message_id`, and `dedupe_key` happens in the same transaction as sending.

## RealmAuditLog (existing)

| Action | Event |
| ------ | ----- |
| Email-in or outside mail on or off | `CHANNEL_PROPERTY_CHANGED` with `property`, old, and new values |
| Address replaced | New `CHANNEL_EMAIL_IN_ADDRESS_REPLACED = 610`; no token recorded |
| Catch-all changed | `REALM_PROPERTY_CHANGED`, as for other channel-valued settings |

## Migrations

1. Create `ChannelEmailInSettings`.
2. Create `InboundEmail` and `EmailInActivity`.
3. Add `Realm.email_catch_all_channel` (nullable, no default backfill).

All are additive and safe to deploy while the server runs. The three new tables are listed as not exported in `zerver/lib/export.py`: tokens are credentials, addresses contain the server's host name, and activity is for operators only.
