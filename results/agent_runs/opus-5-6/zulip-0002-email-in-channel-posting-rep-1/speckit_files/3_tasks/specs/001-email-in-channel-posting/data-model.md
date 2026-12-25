# Data Model: Email-In Channel Posting

One migration adds three tables and the columns below. New columns have database defaults or are nullable, so no table rewrite or backfill is needed. See `docs/subsystems/schema-migrations.md`.

## Changes to existing models

### `Stream`

| Field | Type | Default | Notes |
|---|---|---|---|
| `email_in_enabled` | Boolean | `False` | In `API_FIELDS` |
| `email_in_accept_external_senders` | Boolean | `False` | In `API_FIELDS` |

### `Realm`

| Field | Type | Default | Notes |
|---|---|---|---|
| `email_in_enabled` | Boolean | `False` | In `property_types` |
| `email_in_catch_all_channel` | FK to `Stream`, null, `SET_NULL` | null | In `MODERATION_OR_ANNOUNCEMENT_CHANNEL_SETTINGS`, so it is cleared on archiving. `import_realm.py` must remap it with `re_map_foreign_keys` |

### `AuditLogEventType`

Add `CHANNEL_INBOUND_EMAIL_ADDRESS_REPLACED = 610`. It records the acting user and channel, never a token.

Other setting changes use `CHANNEL_PROPERTY_CHANGED` and `REALM_PROPERTY_CHANGED`. Re-authorizing external senders without changing the value is recorded with property `email_in_external_senders_authorized_by`.

## New models (`zerver/models/email_in.py`)

All three are excluded from realm exports, like `ChannelEmailAddress`: they contain this server's addresses or temporary operational data. An import therefore resets both channel flags to `False`, since there is no address or authorizing user behind them.

### `ChannelInboundAddress`

The shared address of one channel. Created when email-in is first enabled, and kept when it is disabled so that re-enabling restores the same address.

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, CASCADE | |
| `channel` | OneToOne `Stream`, CASCADE | One address per channel |
| `token` | Char(26), unique | R3 format |
| `external_senders_authorized_by` | FK `UserProfile`, null, `SET_NULL` | Set exactly when external senders are turned on |
| `date_created` | DateTime | |
| `date_replaced` | DateTime, null | |

**Rules**
- Usable only if channel ID and token match this row, and the server, organization and channel switches are on.
- Replacing overwrites `token`, so the old address fails at once.
- External mail requires the option on and an authorizing user who is active and may currently post in the channel, including creating the topic if it is new.

### `ChannelReplyAddress`

The reply address in one channel notification email.

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, CASCADE | |
| `user_profile` | FK `UserProfile`, CASCADE | Notification recipient |
| `message` | FK `Message`, null, `SET_NULL` | Null means the original was deleted |
| `delivery_email` | Email | Recipient's address when issued |
| `token` | Char(26), unique | |
| `date_created` | DateTime | |
| `expires_at` | DateTime, indexed | `date_created` + `EMAIL_IN_REPLY_ADDRESS_LIFETIME_DAYS` |

**Rules**: See R9. There is no limit on uses before expiry.

### `InboundEmail`

One received email for one target: the log record, duplicate guard and temporary store.

| Field | Type | Notes |
|---|---|---|
| `received_at` | DateTime, indexed | |
| `source` | Small int | `smtp`, `imap` |
| `peer_ip` | IP address, null | |
| `claimed_sender` | Text, truncated to 320 | Address only, from `From` |
| `verified_sender` | Text, null | Normalized address |
| `verification_result` | Small int | `spf`, `dkim`, `failed`, `temporary_error`, `ambiguous_author`, `replay` |
| `target_kind` | Small int | `channel`, `reply`, `catch_all` |
| `target_digest` | Char(64) | SHA-256 of the target; never the address |
| `realm` | FK `Realm`, null, CASCADE | Null until resolved |
| `channel` | FK `Stream`, null, `SET_NULL` | |
| `user_profile` | FK `UserProfile`, null, `SET_NULL` | |
| `posted_message_id` | Integer, null | Plain integer; the message may be deleted later |
| `status` | Small int | See below |
| `reason` | Small int, null | Refusal reason from [contracts/smtp.md](./contracts/smtp.md) |
| `dedupe_key` | Char(64), null, unique | Set for verified mail only |
| `notice_key` | Char(64), null, unique | Digest of author and `Message-ID`; set when a notice is claimed |
| `notice_status` | Small int | `none`, `sent`, `suppressed_automatic`, `suppressed_limit`, `suppressed_duplicate` |
| `raw_content` | Binary, null | Verified mail only |
| `raw_content_delete_after` | DateTime, null, indexed | Set for `failed` |
| `processed_at` | DateTime, null | |

**States**

```text
(unverified) ──────────────► refused      final; no raw content
(verified, repeated) ──────► duplicate    final; dedupe_key null
(verified) ─► received ─┬──► posted       final; raw content cleared
                        ├──► caught       final; posted to the catch-all, raw content cleared
                        ├──► refused      final; raw content cleared
                        └──► failed ────► received   (operator retry, while content remains)
```

**Rules**
- The change from `received` to `posted` or `caught` happens in the transaction that creates the message, under a row lock.
- `raw_content` is non-null only for `received` and `failed`.
- Subjects, body text, attachment names and tokens are never stored outside `raw_content`.
- Rows are deleted after `EMAIL_IN_LOG_RETENTION_DAYS`. Raw content still held by then is deleted with the row.

A delivery notice is not stored as its own entity; `notice_key` and `notice_status` record it.

## Mapping to spec entities

| Spec entity | Implementation |
|---|---|
| Channel address | `ChannelInboundAddress` with the `Stream` flags |
| Reply address | `ChannelReplyAddress` |
| Inbound email, log record | `InboundEmail` |
| Delivery notice | Outgoing email, recorded on `InboundEmail` |
| Catch-all setting | `Realm.email_in_catch_all_channel` |
| Existing generated address | `ChannelEmailAddress`, unchanged |
