# Data Model: Embedded Conversations

## `embeddable_hosts` (existing table, new columns)

| Column | Type | Notes |
|---|---|---|
| `team_group_id` | integer, null, FK `groups` (index) | At most one team per host; a group may serve many hosts. `ON DELETE` handled in the model (nullify, then sync grants). |
| `signing_key_ciphertext` | text, null | Encrypted current key (R3). Never serialized. |
| `previous_signing_key_ciphertext` | text, null | Old key, valid until `previous_key_expires_at`. |
| `previous_key_expires_at` | datetime, null | Set to now + 1 h on rotation. |
| `signing_key_rotated_at` | datetime, null | Shown to the team (not the key). |
| `commenting_enabled` | boolean, default false, not null | FR-026: off until enabled. |
| `sign_in_url` | string, null | Validated `https` URL (http allowed only in development). |
| `feed_url` | string, null | Validated `http(s)` URL; host must match the embeddable host (the feed URL may be on the host's own domain only). |
| `intranet` | boolean, default false, not null | Admin-only (FR-024). |
| `feed_checked_at` | datetime, null | |
| `feed_status` | string, null | `ok`, `http_<code>`, `unparseable`, `too_large`, `blocked`, `timeout`. |
| `feed_entry_count` | integer, null | Entries parsed in the last check. |
| `feed_response_excerpt` | text, null | First 2,000 chars, plain text (stripped of control characters). |

Existing columns are unchanged: `host`, `allowed_paths`, `class_name`, `category_id`, `user_id`.

Validations:

- `sign_in_url` and `feed_url` are parsed URIs with an allowed scheme.
- `feed_url` host must equal `host` (so the team cannot point the server at arbitrary sites).
- Excerpt length is capped at 2,000.
- `team_group_id` must reference an existing group.

Callbacks: `after_commit` on team, category or destroy enqueues `Jobs::EmbedSyncModerationGrants`.

## `embeddable_host_reader_links` (new)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `embeddable_host_id` | integer, not null, FK (cascade) | |
| `reader_id` | string(255), not null | The host's reader id (`sub`). |
| `user_id` | integer, not null, FK `users` | |
| `avatar_url_digest` | string, null | SHA1 of last applied avatar address. |
| `last_signed_in_at` | datetime, not null | For FR-042. |
| `created_at`, `updated_at` | datetime | |

Indexes: UNIQUE `(embeddable_host_id, reader_id)`; UNIQUE `(embeddable_host_id, user_id)` (refuse merge, spec edge case); index `user_id`.

State: absent → linked (by existing verified email or newly created user). A link is never re-pointed by the proof. It is removed only when the user or host is deleted (a deleted user is anonymized, so the link row is cascaded away).

## `embeddable_host_managed_moderation_grants` (new)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `category_id` | integer, not null | |
| `group_id` | integer, not null | |
| `created_at` | datetime | |

UNIQUE `(category_id, group_id)`. A row means "this feature created the matching `category_moderation_groups` row". Admin-made grants are never recorded here and are never removed by the sync.

## `topic_embeds` (existing)

No schema change. A topic is commentable from a host if a `TopicEmbed` exists whose `embed_url` resolves to that host via `EmbeddableHost.record_for_url`. Feed imports always create these rows.

Optional index for reporting: `posts (topic_id, user_id, created_at)` already exists. Verify with `explain`.

## `user_histories` (existing)

New action types added to `UserHistory.actions` and `staff_actions` lists:

| Action | Details |
|---|---|
| `embed_host_team_change` | old and new group names |
| `embed_host_key_rotate` | host only (no key material) |
| `embed_host_settings_change` | changed field names |
| `embed_host_commenters_export` | host, period |

## Site settings (new)

| Setting | Type | Default |
|---|---|---|
| `embed_conversations_enabled` | bool | false |
| `embed_proof_max_age_hours` | int, 1–168 | 24 |
| `embed_feed_poll_minutes` | int, min 5 | 15 |
| `embed_comment_box_min_trust_level` | enum 0–4 | 0 |

## Transient / non-persistent

- **Reader proof**: JWT claims (contracts/reader-proof.md). Not stored.
- **Embed session token**: signed, stateless. Claims: `host_id`, `user_id`, `exp`. Re-validated on use (user still non-staff, active, not suspended).
- **Continue nonce**: Redis key, 60 s TTL, single use.
- **Report cache**: Redis, 5 min.
