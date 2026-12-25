# Data Model: Embedded Conversations

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

PostgreSQL for durable data, Redis for short-lived records. All schema changes are additive.

## Changed tables

### `embeddable_hosts` (existing)

| Column | Type | Default | Who may change | Notes |
|--------|------|---------|----------------|-------|
| `team_group_id` | integer, null | null | admin | References `groups`. Cleared when the group is deleted. At most one per host; a group may appear on many hosts. |
| `commenting_enabled` | boolean, not null | false | team, admin | FR-003: off for every host until switched on. |
| `sign_in_url` | string(2000), null | null | team, admin | `http`/`https` only, no credentials. |
| `feed_url` | string(2000), null | null | team, admin | `http`/`https`, host must equal this row's `host`. |
| `intranet_approved` | boolean, not null | false | admin | FR-048. |
| `session_epoch` | integer, not null | 0 | system | Incremented on key revocation; embed sessions carrying an older value are refused. |

Existing `category_id` becomes editable by the team within the allowed set (research R14).

Validation rules:

- `team_group_id`: the group must not be automatic and must have `public_admission` false (FR-032). Checked on save **and** each time team rights are evaluated.
- `feed_url`, `sign_in_url`: as above; `feed_url` is re-validated before each feed check because the host's domain can be changed by an admin.
- Changing `host` or `allowed_paths` enqueues re-resolution of `topic_embeds.embeddable_host_id` for affected rows.

New model scopes and methods: `EmbeddableHost.manageable_by(guardian)`, `#team_effective?`, `#team_member?(user)`, `#own_url?(url)`.

### `topic_embeds` (existing)

| Column | Type | Notes |
|--------|------|-------|
| `embeddable_host_id` | integer, null, indexed | The host this article belongs to. Set on import, resolved lazily, backfilled by job. Set to null when the host is deleted. |

This column is the definition of "article of a host" for commenting, moderation, review, feed updates and reports.

## New tables

### `embed_host_keys`

One or two rows per host.

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint | |
| `embeddable_host_id` | integer, not null | Rows are deleted with the host. |
| `encrypted_key` | text, not null | AES-256-GCM ciphertext (research R3). Never serialized or logged. |
| `status` | integer, not null | `current` (0) or `previous` (1). |
| `expires_at` | datetime, null | Set only for `previous`: rotation time + 1 hour. |
| `created_by_id` | integer, null | |
| `created_at` | datetime | Shown on the host page as "key generated at". |

Indexes: unique on (`embeddable_host_id`, `status`).

State transitions:

```text
(none) --generate--> current
current --rotate--> previous (expires in 1 h) + new current     [an older previous row is deleted]
previous --expiry or purge job--> deleted
current, previous --revoke--> deleted, session_epoch + 1        [a new key must be generated]
```

### `embed_reader_links`

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint | |
| `embeddable_host_id` | integer, not null | Rows are deleted with the host. |
| `external_id` | string(200), not null | The token's `sub`. |
| `user_id` | integer, not null | Rows are deleted with the user; repointed on merge. |
| `account_created` | boolean, not null, default false | True when the account was created from this link. Controls name and avatar updates (FR-015). |
| `confirmed_at` | datetime, null | Set at creation for new accounts; set by the owner for existing accounts (FR-012). |
| `confirmation_token_hash` | string, null | SHA-256 of the emailed token. Cleared on confirmation. |
| `confirmation_sent_at` | datetime, null | Limits re-sending to once per 24 hours. |
| `avatar_url` | string(2000), null | Last avatar address applied, for change detection. |
| `last_signed_in_at` | datetime, null | Updated at most once a day per link. Feeds FR-053 totals. |
| `last_handoff_at` | datetime, null | Feeds the "continued on the forum" share. |
| `created_at`, `updated_at` | datetime | |

Indexes: unique on (`embeddable_host_id`, `external_id`); index on `user_id`; index on `confirmation_token_hash`.

Rules:

- A link is never moved to another user and never changes the user's email (FR-014).
- An unconfirmed link gives no session.
- A link to a staff account is never created; an existing link whose user becomes staff stops working (checked per request).
- Unconfirmed links older than 30 days are removed by the purge job.

State transitions:

```text
(no link) --valid token, no account with that email--> confirmed (account_created = true)
(no link) --valid token, account exists-->            pending   (confirmation email sent)
pending   --owner confirms (email page or forum prefs)--> confirmed
pending   --owner declines, or 30 days pass-->        deleted
confirmed --user deleted or anonymised, host deleted--> deleted
confirmed --users merged-->                            repointed (or deleted on collision)
```

### `embed_feed_checks`

One row per host, overwritten on each check.

| Column | Type | Notes |
|--------|------|-------|
| `embeddable_host_id` | integer, not null, unique | Rows are deleted with the host. |
| `checked_at` | datetime, not null | |
| `status` | integer, not null | `ok`, `blocked`, `redirected_away`, `too_large`, `timeout`, `invalid_format`, `http_error`, `category_invalid`, `invalid_address` |
| `http_status` | integer, null | |
| `entry_count` | integer, not null, default 0 | Entries found. |
| `imported_count` | integer, not null, default 0 | Topics created or updated in this check. |
| `excerpt` | string(2000), null | Only when the response came from the host's own domain and was not blocked (FR-052). |

## Redis records

| Key | Value | TTL | Purpose |
|-----|-------|-----|---------|
| `embed_session:<sha256>` | host id, reader link id, user id, session epoch, expiry | remaining token life | Embed session (research R4) |
| `embed_handoff:<sha256>` | user id, host id, topic id | 3 minutes, single use | Hand-off code (R13) |
| `embed_handoff_finish:<sha256>` | user id, topic id | 60 seconds, single use | Second hand-off step |
| `embed_feed_last_enqueued:<host id>` | timestamp | 2 x poll interval | Avoids double enqueue |
| Rate limiter keys | — | — | Invalid tokens, account creation per host, confirmation emails, comment posts (existing limits), downloads |

## Non-persisted entities

- **Reader token**: verified and discarded. See [contracts/reader-token.md](./contracts/reader-token.md).
- **Reader context** (`EmbedConversations::ReaderContext`): built per request from the embed session; holds host, link, user and a fresh guardian.
- **Commenter list**: generated on demand; columns in [contracts/http-api.md](./contracts/http-api.md).

## Existing entities used unchanged

- **Group** as host team (membership through `group_users`; owners manage members as for any group).
- **Topic**, **Post** as article topic and embedded comment. No new columns.
- **Reviewable**, **ReviewableHistory**, **UserHistory** for moderation and audit. `UserHistory.actions` gains: `embed_host_team_change`, `embed_host_key_generate`, `embed_host_key_rotate`, `embed_host_key_revoke`, `embed_host_settings_change`, `embed_host_intranet_change`, `embed_host_commenter_export`.
- **EmailToken**: one unconfirmed signup token per token-created account (research R7).

## Settings

| Name | Type | Default | Limits |
|------|------|---------|--------|
| `embed_conversations_enabled` | boolean | false | |
| `embed_reader_token_max_age_hours` | integer | 24 | 1-168 |
| `embed_feed_poll_minutes` | integer | 15 | 5-1440 |
| `embed_comment_box_min_trust_level` | trust level | 0 | 0-4 |
