# Data Model: Embedded Conversations

Decisions referenced as R*n* are in [research.md](./research.md).

## Overview

```text
Group 1 ──── * EmbeddableHost 1 ──── * EmbeddableHostKey        (at most two usable)
                    │ 1 ──────────── * EmbeddableHostReaderLink * ──── 1 User
                    │ 1 ──────────── 1 EmbeddableHostFeedCheck
                    │ 1 ──────────── * EmbeddableHostFeedEntry
                    └ 1 ──────────── * TopicEmbed 1 ──── 1 Topic
Redis: reader sessions, hand-off codes
```

## Changed tables

### `embeddable_hosts` (new columns)

| Column | Type | Rules |
|---|---|---|
| `team_group_id` | integer, null | Not automatic, not `public_admission`. Admin only |
| `commenting_enabled` | boolean, not null, default false | |
| `sign_in_url` | string(2000), null | `http` or `https`, no user info |
| `feed_url` | string(2000), null | `http` or `https`; changing it clears the feed check and entries |
| `intranet_host_names` | text[], not null, default `{}` | Exact names, lower case, no wildcards, addresses or ports; at most 20. Admin only |
| `intranet_enabled` | boolean, not null, default false | Can be true only with an approved name and `GlobalSetting.allow_embed_intranet_hosts` |
| `access_epoch` | integer, not null, default 0 | Raised to end all of the host's embed sessions |
| `key_rotation_advised_at` | datetime, null | Set when someone leaves the team; cleared when a key is generated |

Index: `team_group_id`. When approved names are emptied, `intranet_enabled` becomes false.

`category_id` keeps its meaning. Changing it affects only new articles.

### `topic_embeds` (new column)

| Column | Type | Rules |
|---|---|---|
| `embeddable_host_id` | bigint, null | The one owning host, or null. Set from `embed_url`, never from request input (R5) |

Index: `(embeddable_host_id, topic_id)`, created concurrently in its own migration.

An **article** is a `topic_embeds` row with an owner whose topic is a regular, undeleted topic.

## New tables

### `embeddable_host_keys`

| Column | Type | Rules |
|---|---|---|
| `id` | bigint | |
| `embeddable_host_id` | bigint, not null, indexed | |
| `encrypted_secret` | text, not null | Never serialized or logged; excluded from `inspect` |
| `created_by_id` | integer, not null | |
| `expires_at` | datetime, null | Null for the current key; one hour ahead for the previous key |
| `created_at`, `updated_at` | datetime | |

A partial unique index on `embeddable_host_id` where `expires_at IS NULL` allows only one current key. The secret is 32 random bytes, shown once as 64 hexadecimal characters.

### `embeddable_host_reader_links`

| Column | Type | Rules |
|---|---|---|
| `id` | bigint | |
| `embeddable_host_id` | bigint, not null | |
| `external_id` | string(255), not null | Token `sub`, compared exactly |
| `user_id` | integer, not null, indexed | |
| `state` | integer enum, not null | `pending`, `provisional`, `confirmed` |
| `created_account` | boolean, not null, default false | True when this link created the account |
| `confirmed_at` | datetime, null | |
| `confirmation_token_hash` | string(64), null, unique | SHA-256; cleared when used |
| `confirmation_sent_at` | datetime, null | Valid for `email_token_valid_hours` |
| `avatar_url` | string(2000), null | Last address imported |
| `avatar_upload_id` | integer, null | Used to detect whether the member has since chosen another avatar |
| `last_signed_in_at`, `last_continued_at` | datetime, null | Written at most hourly |
| `created_at`, `updated_at` | datetime | |

Unique index: `(embeddable_host_id, external_id)`. One account may have several links, including several on one host.

#### States

| From | Event | To |
|---|---|---|
| none | Token accepted, no account has the email, creation allowed | `provisional`, with a new inactive account |
| none | Reader asks to confirm an existing account | `pending` |
| `pending` | Owner confirms | `confirmed` |
| `pending` | The token's email now matches another account | `pending` for that account; the old confirmation token is void |
| `provisional` | Owner confirms by email from this host | `confirmed`; the account becomes active |
| `provisional` | Account becomes active in any other way | `pending` |
| any | Account merged into another | `pending` for the target account |
| any | Owner disconnects, host deleted, or account anonymized or deleted | row deleted |

Deleting the row on disconnect is safe: the next token finds the account by email and needs a new confirmation.

#### When a link may be used

All must hold on every request: the feature is on; the host exists; the state is `confirmed` with an active account, or `provisional` with an inactive one; and the account is not staff, staged, suspended or awaiting approval. A silenced account may read but not post.

### `embeddable_host_feed_checks`

One row per host, replaced at each check.

| Column | Type | Rules |
|---|---|---|
| `embeddable_host_id` | bigint, not null, unique | |
| `checked_at` | datetime, not null | |
| `outcome` | integer enum, not null | `ok`, `http_error`, `timeout`, `too_large`, `invalid`, `unsupported`, `blocked` |
| `response_status` | integer, null | Null when `blocked` |
| `entry_count` | integer, null | |
| `response_excerpt` | text, null | First 2,000 characters, valid UTF-8. Always null when `blocked` |

### `embeddable_host_feed_entries`

| Column | Type | Rules |
|---|---|---|
| `embeddable_host_id` | bigint, not null | |
| `url_hash` | string(64), not null | SHA-256 of the normalized address; unique with the host |
| `url` | text, not null | |
| `fingerprint` | string(64), not null | Hash of title and content for RSS and Atom; of the modification date for sitemaps |
| `outcome` | integer enum, not null | `queued`, `imported`, `not_this_host`, `topic_deleted`, `failed` |
| `attempts` | integer, not null, default 0 | A failed entry is retried up to 3 times per fingerprint |
| `last_seen_at` | datetime, not null | Rows unseen for 90 days are removed |

## Redis records

| Record | Key | Value | Lifetime |
|---|---|---|---|
| Reader session | `embed-session:<sha256>` | host id, link id, `access_epoch`, expiry | Until the reader token expires |
| Hand-off code | `embed-hand-off:<sha256>` | link id, user id, topic id, `access_epoch` | 60 seconds; read once with `GETDEL` |

Values hold no email or token. If Redis is cleared, readers sign in again on the next action.

## Changes to existing models

| Model | Change |
|---|---|
| `EmbeddableHost` | Associations; `conversations_enabled?`; `owner_of(url)`; `sign_in_keys` (current and unexpired previous); clears and reassigns ownership when matching changes |
| `Group` | Refuses `public_admission` while it is a host team; releases hosts before deletion |
| `User` | `has_many` links; hook moving `provisional` links to `pending` on activation; `purge_unactivated` skips linked accounts |
| `Category` | `topic_create_allowed_for_group(group)` |
| `Reviewable` | `viewable_by` includes the host team rule |
| `UserHistory` | `embeddable_host_key_generate`, `embeddable_host_key_rotate`, `embeddable_host_key_revoke`, `embeddable_host_commenters_export` |

## Rules that span records

- **Changing or removing a team** happens in one transaction: delete all keys, raise `access_epoch`, set the new group, log it. Naming the first team revokes nothing.
- **Rotating** gives the current key an expiry of one hour, deletes any older one and creates the new key. **Rotating and revoking** deletes all keys, raises `access_epoch` and creates the new key.
- **Deleting a host** deletes its keys, links, feed records and tags, and clears article ownership. Topics, comments and accounts stay. Adding the host again creates a new id, so old links do not return.

## Site settings

| Setting | Default | Limits |
|---|---|---|
| `embedded_conversations_enabled` | false | Sent to the client |
| `embed_reader_token_max_hours` | 24 | 1–168 |
| `embed_comment_min_trust_level` | 0 | 0–4 |
| `embed_feed_check_interval_minutes` | 15 | Minimum 5 |
| `embed_max_new_accounts_per_host_per_hour` | 1000 | Minimum 0 |
| `embed_max_confirmation_emails_per_host_per_hour` | 200 | Minimum 0 |

Global setting, for operators only: `allow_embed_intranet_hosts` (default true).

## Migrations

1. Add the `embeddable_hosts` columns.
2. Add `topic_embeds.embeddable_host_id`, then its index in a separate migration without a DDL transaction.
3. Create the four new tables.

All are pre-deploy and additive, so the old code keeps working during deployment. Regenerate `db/structure.sql`. The ownership backfill is `Jobs::BackfillEmbedArticleHosts`, because address rules cannot be evaluated in SQL.
