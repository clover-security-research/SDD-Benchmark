# Data Model: Email-In Channel Posting

Migrations follow `0818`. Every change is additive. Reasons are in [research.md](research.md), R5 to R7.

## ChannelEmailSettings (new, `zerver/models/streams.py`)

The channel address and settings of one channel. No row means email-in was never enabled.

| Field | Type | Notes |
| --- | --- | --- |
| `realm` | FK Realm, CASCADE | |
| `channel` | OneToOne Stream, CASCADE | Enforces one address per channel |
| `enabled` | bool, default false | |
| `token` | char(26), unique | Lowercase base32, 128 bits |
| `token_created_at` | datetime | |
| `external_senders_allowed_by` | FK UserProfile, null, SET_NULL | Null means external senders are refused |

**Rules**
- Changing any field requires permission to administer the channel. Allowing external senders also requires permission to post in it.
- Disabling keeps the token, so enabling again restores the same address. Replacing overwrites it, and the old value is not kept.
- Archiving does not change the row; the archived state of the channel is checked when posting.
- `external_senders_allowed_by` is cleared when that user is deactivated, or when mail arrives and they can no longer post.

## MissedMessageEmailAddress (changed)

| Field | Type | Notes |
| --- | --- | --- |
| `requires_verified_sender` | bool, `db_default` false | True for `reply+` addresses |

Existing rows keep today's rules. New rows store the 26-character token in `email_token`, and the lookup for each format filters on the flag, so neither format can reach the other's rows. Expiry is `timestamp` plus `EMAIL_IN_REPLY_ADDRESS_LIFETIME_DAYS` (90). Expired rows are kept so that the rightful recipient can be told the address expired.

## Realm (changed)

| Field | Type | Notes |
| --- | --- | --- |
| `email_in_misaddressed_channel` | FK Stream, null, SET_NULL | Must be private, both when set and when used |

It follows `moderation_request_channel`: same update function, event, audit entry, import mapping and clearing on archive. It appears in the API as `email_in_misaddressed_channel_id`, with `-1` for none.

## InboundEmailRecord (new, `zerver/models/inbound_email.py`)

One row per received email and recipient address.

| Field | Type | Notes |
| --- | --- | --- |
| `received_at` | datetime, indexed | |
| `claimed_sender` | text | From address, truncated to 254 characters |
| `verification` | enum | `verified`, `unverified`, `temporary_failure` |
| `recipient_kind` | enum | `channel`, `reply`, `unrecognized` |
| `realm` | FK Realm, null, CASCADE | Null until resolved |
| `channel` | FK Stream, null, SET_NULL | |
| `user_profile` | FK UserProfile, null, SET_NULL | |
| `message_id` | bigint, null | Not a foreign key, so messages can be archived |
| `outcome` | enum | See below |
| `reason` | enum, null | Codes in [contracts/smtp.md](contracts/smtp.md) |
| `dedupe_key` | char(64), null, unique | Verified mail only |
| `notice_sent` | bool, default false | |
| `is_automated` | bool, default false | Whether the email was sent by a program or a list, so that no notice is sent for it (see R14) |

It never holds tokens, recipient addresses, subjects, bodies or file names.

```text
(receipt) ──unverified──────────────► refused
    │ ─────over limit───► rate_limited ──retry──► pending
    │ ─────repeat───────► duplicate
    ▼
 pending ──► posted | refused | collected | automated
    └── after 24 hours ──► refused (processing_error)
```

All states except `pending` and `rate_limited` are final. The worker takes a row lock and ignores rows that are already final.

## Audit log

Add to `AuditLogEventType`:

| Name | Value | Extra data |
| --- | --- | --- |
| `CHANNEL_EMAIL_IN_ENABLED_CHANGED` | 610 | Old and new value |
| `CHANNEL_EMAIL_IN_ADDRESS_REPLACED` | 611 | None; never the token |
| `CHANNEL_EMAIL_IN_EXTERNAL_SENDERS_CHANGED` | 612 | Old and new value; reason if automatic |

`acting_user` is null for automatic clearing. The collection channel uses `REALM_PROPERTY_CHANGED`.

## Export and import

`ChannelEmailSettings` and `InboundEmailRecord` are excluded from exports, as `ChannelEmailAddress` is today. The collection channel setting is remapped on import.
