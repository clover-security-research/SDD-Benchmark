# Data Model: Embedded Conversations

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)
**Date**: 2026-12-24

Entities from the spec's Key Entities section, mapped to storage. Existing
tables are extended; two tables are added. Migrations must follow
`.skills/discourse-migration`.

## Existing: `embeddable_hosts` (extended)

Current columns: `id`, `host`, `allowed_paths`, `class_name`, `category_id`
(not null), `user_id` (import author), `created_at`, `updated_at`.

New columns (all nullable or defaulted so existing hosts keep working, FR-024):

| Column | Type | Default / null | Purpose |
|---|---|---|---|
| `group_id` | integer, FK `groups` | null | Host team (FR-017). One group per host. |
| `comments_enabled` | boolean | `false`, not null | Commenting on/off (FR-019, FR-024). |
| `sign_in_url` | string | null | Host sign-in address (FR-006). |
| `feed_url` | string | null | Article feed (FR-029). |
| `feed_intranet` | boolean | `false`, not null | Intranet flag (FR-033). |
| `feed_next_check_at` | datetime | null | When the scheduler next checks this feed. |
| `feed_checked_at` | datetime | null | Last check time (FR-032). |
| `feed_http_status` | integer | null | Last HTTP status (FR-032). |
| `feed_entries_count` | integer | `0`, not null | Entries found last check (FR-032). |
| `feed_excerpt` | string(2000) | null | First 2,000 characters of the last response (FR-032). |
| `feed_error` | string | null | Size/parse error message (edge case, 5 MB). |

Indexes:

- `group_id` (lookups from the user's group membership to hosts).
- `category_id` already exists; the moderation scope joins through it.
- `feed_next_check_at` partial index where `feed_url IS NOT NULL` for the
  scheduler query.

Validation rules:

- `feed_url` must be an `http`/`https` URL and, unless `feed_intranet` is set,
  must pass `FinalDestination.new(url).validate_uri`.
- `feed_intranet` may only be changed by an admin (FR-019 covers team members, so
  this is a deliberate narrowing to be enforced in the service).
- `comments_enabled` cannot be true when `group_id` is null **and** no admin is
  making the change; enforced by the service, and it satisfies FR-024.
- `category_id` changes by team members are limited to categories the team's
  members can create topics in (FR-022); admins are not limited.

State: a host has two states that matter to readers: commenting on/off, and
"has a team". Both are read on every comment request, so they are not cached
beyond the existing host cache (`EmbeddableHost.host_cache`, cleared on save).

## New: `embeddable_host_keys`

Holds sign-in keys, including rotated-out keys that remain valid for 1 hour.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | |
| `embeddable_host_id` | integer, FK, `on_delete: cascade` | no | |
| `key_id` | string(32) | no | Public identifier, used as token `kid`. Unique. |
| `encrypted_secret` | string | no | `MessageEncryptor` output (research Decision 3). Never returned after creation. |
| `expires_at` | datetime | yes | Null for the current key; set to `now + 1 hour` on rotation (FR-021). |
| `created_at` | datetime | no | |

Indexes: unique on `key_id`; `(embeddable_host_id, expires_at)`.

Rules:

- A host has at most one key with `expires_at IS NULL` (the current key). Enforced
  by a partial unique index on `embeddable_host_id WHERE expires_at IS NULL`.
- A key is accepted when `expires_at IS NULL OR expires_at > now`.
- Rotation runs in a transaction: insert the new current key, set the previous
  current key's `expires_at` to `now + 1 hour`.
- Expired rows are removed by a daily cleanup job (added to the scheduled job
  list). Clean-up keeps only the rows the verifier needs.

## New: `embeddable_host_readers`

The host reader identity link (spec "Host Reader"; FR-004).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | |
| `embeddable_host_id` | integer, FK, `on_delete: cascade` | no | |
| `external_reader_id` | string(255) | no | The host's id for the reader (token `sub`). |
| `user_id` | integer, FK `users` | no | The one forum account (FR-004). |
| `last_seen_at` | datetime | no | Updated at most once per hour, to limit writes. |
| `avatar_url` | string(2048) | yes | Last avatar URL the token supplied. A changed value re-imports the avatar (FR-005). Added beyond the original table, see tasks.md "Decisions Taken Without Clarification" 2. |
| `created_at` | datetime | no | |

Indexes:

- Unique on `(embeddable_host_id, external_reader_id)` — one link per host
  reader (spec Key Entities).
- `user_id` — used by the commenter export and the "is linked" check.

Rules:

- The link is created on first valid use and never changed automatically
  (spec Edge Cases: no silent merge or move).
- Email is **not** stored here. The token's email is used only to find or create
  the account at link time, and is then discarded, which keeps the table free of
  contact data (FR-036).

## Existing (used, not changed): `users`, `user_emails`

- Account matching by email uses the existing lookup used by DiscourseConnect
  (`lib/discourse_connect_base.rb`). The new account is created through the same
  path, with the email treated as verified (FR-004, Assumptions).
- Username is suggested from the name by the existing username suggester.
- Avatar: taken from the token at creation and when the token supplies a changed
  URL (FR-005). Avatar download uses the existing avatar import path and must
  pass `FinalDestination` checks.

## Existing (used): `topics`, `posts`, `topic_embeds`, `categories`, `groups`, `group_users`

- Topics for articles are `TopicEmbed` rows (`topic_embeds`) with `embed_url`.
  No change.
- Comments are ordinary `posts` with `post_number > 1` in the article topic.
  No change; nested replies are not created (FR-013).
- Team membership is `group_users` through `group_id`. No new membership table
  (FR-023).

## Reporting queries (no new tables)

- Comments per article, last 30 days: posts joined to topic embeds for the host,
  `post_number > 1`, `deleted_at IS NULL`, `created_at >= now - 30 days`.
  Requires an index on `posts (topic_id, created_at)` if not already present;
  check in implementation with `explain`.
- Active commenters, last 30 days: distinct `user_id` from the same set, further
  restricted to users in `embeddable_host_readers` for the host. Uses
  `user_id` index on `embeddable_host_readers`.

## Relationships

```text
EmbeddableHost 1 ──< EmbeddableHostKey      (current + up to 1h-expired keys)
EmbeddableHost 1 ──< EmbeddableHostReader >── 1 User  (one forum account)
EmbeddableHost >── 1 Group   (host team, group_id)
EmbeddableHost >── 1 Category (existing category_id)
EmbeddableHost 1 ──< EmbeddableHostTag (existing)
TopicEmbed (existing) ── Topic ── Posts (comments)
```

## Settings (site settings, not tables)

Defined under `config/site_settings.yml` in a new `embedded_conversations`
group (see `contracts/` and `quickstart.md`):

- `embedded_conversations_enabled` — boolean, default `false`, client-exposed
  (FR-038).
- `embedded_conversations_token_max_age_hours` — integer, default 24, min 1,
  max 168 (FR-003, FR-039).
- `embedded_conversations_feed_interval_minutes` — integer, default 15, min 5
  (FR-029, FR-039).
- `embedded_conversations_comment_min_trust_level` — trust level, default 0
  (FR-039).

## State transitions

**Sign-in key**

```text
(none) --generate--> current --rotate--> previous (expires_at = now+1h) --time--> removed
```

**Feed status** (per host)

```text
idle --due--> checking --ok--> idle (entries_count, http_status 200, excerpt)
                      --error--> idle (http_status or feed_error, excerpt)
```

**Reader link**

```text
(none) --first valid token--> linked (user_id fixed)
linked --(no transition)--> linked   (email change on host does not re-link)
```
