# Data Model: Embedded Conversations

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md) | **Plan**: [plan.md](./plan.md)

Entities come from the spec's Key Entities section. Decisions referenced (D#) are in research.md.

## Changes to existing tables

### `embeddable_hosts` (existing; `app/models/embeddable_host.rb`)

Existing columns are kept: `host`, `allowed_paths`, `class_name` (deprecated), `category_id`, `user_id` (author for imported topics), timestamps.

New columns (one migration, `db/migrate/<timestamp>_add_conversation_fields_to_embeddable_hosts.rb`):

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `team_group_id` | integer | yes | null | FK to `groups`, `ON DELETE SET NULL`. One team per host (FR-019). |
| `comments_enabled` | boolean | no | false | Turned on by team or admin (FR-038). |
| `signin_url` | string | yes | null | Target of "Sign in to comment" (FR-006). Must be an absolute `https://` URL or same-host path. |
| `signin_key_ciphertext` | text | yes | null | Current sign-in key, encrypted (D3). Never serialised. |
| `previous_signin_key_ciphertext` | text | yes | null | Previous key during rotation window (FR-021). |
| `previous_signin_key_expires_at` | datetime | yes | null | `rotated_at + 1 hour`. Previous key is refused after this (Edge Cases). |
| `feed_url` | string | yes | null | RSS, Atom or sitemap address (FR-029). |
| `feed_next_check_at` | datetime | yes | null | Scheduling key for the poller (D12). Indexed. |
| `feed_last_checked_at` | datetime | yes | null | FR-030. |
| `feed_last_status` | integer | yes | null | HTTP status of the last check, null on transport failure (FR-030). |
| `feed_last_entry_count` | integer | yes | null | Entries found in the last check (FR-030). |
| `feed_last_excerpt` | text | yes | null | First 2,000 characters of the response (FR-030). Truncated in Ruby, enforced by validation. |
| `feed_last_error` | string | yes | null | Human-readable failure, e.g. timeout or disallowed redirect (Edge Cases). |
| `intranet` | boolean | no | false | Allowed only when `embed_intranet_hosts_enabled` (FR-026). |

Indexes:
- `index_embeddable_hosts_on_feed_next_check_at` on `feed_next_check_at` (partial: `WHERE feed_url IS NOT NULL`).
- `index_embeddable_hosts_on_team_group_id` on `team_group_id`.

Validations (model):
- `feed_url`: `FinalDestination`-safe scheme (`http` or `https`) and length limit; full address checks happen at fetch time as well (FR-031).
- `signin_url`: must parse as an absolute `https` URL, or as a path on the host.
- `intranet`: rejected when `embed_intranet_hosts_enabled` is off (FR-026).
- `feed_last_excerpt`: at most 2,000 characters.

Lifecycle:
- After save or destroy: `EmbeddableHosts::SyncModerationRights` (D11).
- After destroy: session records for this host are not deleted; they expire by token (Edge Cases).

## New tables

### `embed_reader_links` (Host reader link)

Association between a reader's identifier on one host and one forum account (D8).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigserial | no | Primary key. |
| `embeddable_host_id` | integer | no | FK to `embeddable_hosts`, `ON DELETE CASCADE`. |
| `user_id` | integer | no | FK to `users`, `ON DELETE CASCADE`. The linked forum account. |
| `reader_subject` | string(255) | no | The token's `sub` (the reader's identifier on the host). |
| `last_avatar_url` | string(2048) | yes | Last avatar address applied (FR-005). |
| `last_seen_at` | datetime | yes | Updated on token use, rate-limited. |
| `created_at`, `updated_at` | datetime | no | |

Indexes:
- Unique on `(embeddable_host_id, reader_subject)` (spec: "Unique per host and reader identifier").
- On `(user_id)`.

Invariants:
- Never updated by email or name changes on the host (FR-004). Only `last_avatar_url` and `last_seen_at` change after creation.
- Multiple hosts may link the same `user_id` (Edge Cases).

### `embeddable_host_moderation_grants` (Moderation rights ownership)

Records which `CategoryModerationGroup` rows this feature created, so they can be removed without touching manually configured moderators (D11).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigserial | no | |
| `embeddable_host_id` | integer | no | FK, `ON DELETE CASCADE`. |
| `category_moderation_group_id` | bigint | no | FK, `ON DELETE CASCADE`. |
| `created_at`, `updated_at` | datetime | no | |

Indexes:
- Unique on `(embeddable_host_id, category_moderation_group_id)`.
- On `(category_moderation_group_id)`.

Invariants:
- A `CategoryModerationGroup` is deleted only when no grant references it and it has at least one grant that was removed by the host (i.e. it was created by this feature).

## Records outside the database

### Embed reader session (D4)

Stored in Redis, key `embed-reader-session:<session_id>`, TTL = `token_exp - now`.

| Field | Notes |
|---|---|
| `session_id` | `SecureRandom.urlsafe_base64(32)`. Sent as `X-Embed-Reader-Session`. |
| `embeddable_host_id` | Host the token was issued for. Checked against the embed's host on each request (FR-002). |
| `user_id` | Linked forum account. |
| `token_exp` | Unix time. Session refused after this even if TTL is longer. |

Not a forum login; not stored in cookies or `UserAuthToken`.

### Continue handoff nonce (D9)

Stored in Redis, key `embed-continue:<nonce>`, TTL 60 seconds, deleted on first use.

| Field | Notes |
|---|---|
| `user_id`, `topic_id`, `embeddable_host_id` | Set from the embed session. |

### Comment idempotency record (D18)

Stored in Redis, key `embed-comment-idem:<user_id>:<key>`, TTL 60 seconds. Value is the created post id.

### Feed poll lock (D12)

Redis key `embed-feed-lock:<host_id>`, TTL 10 minutes, released when done.

## Existing records used as-is

- `topic_embeds` (`TopicEmbed`): one per imported article. `embed_url` is the host-matched URL key. Used for feed import and for "articles of this host" (D14).
- `topics`, `posts`: comments are ordinary posts. `posts.cooked` for Markdown output; `raw` for editing.
- `category_moderation_groups` (`CategoryModerationGroup`): the existing moderation grant (D11).
- `user_history` (`UserHistory`): staff action log. New action types are added as `UserHistory.actions` entries (`embeddable_host_team_change`, `embeddable_host_key_generate`, `embeddable_host_key_rotate`, `embeddable_host_settings_change`, `embed_commenter_export`). Secret values are not logged (FR-041).

## Relationships

```text
EmbeddableHost 1 ── 0..1 Group (team_group_id)
EmbeddableHost 1 ── * EmbedReaderLink ── 1 User
EmbeddableHost 1 ── * EmbeddableHostModerationGrant ── 1 CategoryModerationGroup
EmbeddableHost 1 ── 1 Category (category_id, existing)
EmbeddableHost 1 ── * TopicEmbed (matched by host, existing)
```

## State transitions

### Sign-in key

```text
none ──generate──▶ current
current ──rotate──▶ current (new) + previous (old, expires in 1 hour)
previous ──(expires)──▶ none
current/previous ──host delete──▶ removed
```

### Feed check

```text
idle (next_check_at in future)
  ──due──▶ queued ──run──▶ ok | failed (status/error recorded)
  ──either──▶ idle (next_check_at = now + embed_feed_poll_minutes)
```

A failed check is retried at the next scheduled check (Edge Cases).

### Comment visibility (per load)

```text
topic visible to linked user  ─▶ full comments + comment box (if enabled and trust level met)
topic not visible              ─▶ count + teaser only (FR-016)
no valid session               ─▶ visitor view + "Sign in to comment" (FR-006)
```

## Validation rules from requirements

| Rule | Source |
|---|---|
| Token `exp - iat <= embed_reader_token_max_age_hours` | FR-002 |
| Token `iat <= now` | FR-002 |
| Token `host` equals embedded host | FR-002 |
| `embed_feed_poll_minutes >= 5` | FR-027 |
| `embed_reader_token_max_age_hours` between 1 and 168 | FR-002 |
| Feed size <= 5 MB, new entries <= 100 per check | FR-029 |
| Excerpt <= 2,000 characters | FR-030 |
| Previous key valid 1 hour after rotation | FR-021 |
| `intranet` only when `embed_intranet_hosts_enabled` | FR-026 |
