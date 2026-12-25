# Data Model: Embedded Conversations

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All schema changes are additive and go in `db/migrate/` (pre-deploy). Load `.skills/discourse-migration` before writing them and generate each with `bin/rails g migration`. No migration inserts rows or calls application code.

## Overview

```text
groups ──────────────┐ team_group_id (0..1)
                     │
categories ──┬───────┤ category_id (existing, admin-set)
             ├───────┤ team_category_id (0..1, team-chosen)
             │       │
             │   embeddable_hosts ──┬── embeddable_host_categories ── categories   (available categories)
             │                      ├── embeddable_host_sign_in_keys                (current + previous)
             │                      ├── embeddable_host_feed_checks                 (0..1, last result)
             │                      ├── embed_reader_links ── users
             │                      └── topic_embeds (embeddable_host_id) ── topics ── posts
```

Short-lived state (embed sessions, hand-over nonces, confirmation tickets) is kept in Redis, not in tables; see [Ephemeral state](#ephemeral-state).

## Changed tables

### `embeddable_hosts` (existing)

New columns:

| Column | Type | Null | Default | Set by | Notes |
|---|---|---|---|---|---|
| `team_group_id` | integer | yes | — | admin | The host team. Index. |
| `team_category_id` | integer | yes | — | team or admin | Category for new articles, chosen from the available categories. |
| `commenting_enabled` | boolean | no | `false` | team or admin | FR-002: off for every host until turned on. |
| `sign_in_url` | string(2000) | yes | — | team or admin | Where **Sign in to comment** leads. |
| `feed_url` | string(2000) | yes | — | team or admin | Article feed. |
| `feed_next_check_at` | datetime | yes | — | system | When the feed is next due. Partial index where `feed_url IS NOT NULL`. |
| `intranet` | boolean | no | `false` | admin | Honoured only when the operator permits intranet hosts. |
| `reader_session_epoch` | integer | no | `0` | system | Incremented by key revocation; ends all of the host's embed sessions. |

Existing columns keep their meaning. `category_id` stays the admin-set default category and `host` stays admin-only.

Associations added: `belongs_to :team_group` (class `Group`, optional), `belongs_to :team_category` (class `Category`, optional), `has_many :available_categories` (through `embeddable_host_categories`), `has_many :sign_in_keys`, `has_one :feed_check`, `has_many :reader_links`, `has_many :topic_embeds` — each with the dependent behaviour listed under [Lifecycle](#lifecycle).

Validation:

- `team_group_id`: the group exists and is not automatic (FR-030).
- `team_category_id`: blank, or one of the host's available categories. The acting member's right to create topics there is checked in the service, not the model.
- `sign_in_url`: http or https, has a host, no user-info part, at most 2,000 characters.
- `feed_url`: http or https, no user-info part, host and port equal to `host` (case-insensitive), and `host` is a hostname on a standard port (research R14).
- `intranet`: may be true only when `GlobalSetting.allow_embedded_intranet_hosts` is true.

Derived:

- `effective_category_id`: `team_category_id` if it is still among the available categories and the category exists; otherwise `category_id`.
- `team_category_valid?`: false when `team_category_id` is set but no longer available; shown to the team on the host page.

Note: the model clears the frame-ancestor cache after every save. System-written fields (`feed_next_check_at`, `reader_session_epoch`) are written with `update_columns` so that routine writes do not clear it.

### `topic_embeds` (existing)

| Column | Type | Null | Notes |
|---|---|---|---|
| `embeddable_host_id` | integer | yes | The host whose article this topic is. Index. |

- Set by a `before_validation` callback from `EmbeddableHost.record_for_url(embed_url)` when blank.
- Existing rows are filled by a batched background job, and lazily when a row with a blank value is loaded for an embed.
- **Article topic** is defined as: a topic with a non-deleted `topic_embeds` row whose `embeddable_host_id` is set. Every scope check in this feature uses this definition and nothing else.

### `user_histories` (existing; enum values only)

New action types (research R20): `embeddable_host_team_change`, `embeddable_host_sign_in_key_generate`, `embeddable_host_sign_in_key_rotate`, `embeddable_host_sign_in_key_revoke`, `embeddable_host_settings_change`, `embeddable_host_commenter_list_download`. Each records the acting user and `context: "host: <host>"`. No key value is ever written.

## New tables

### `embeddable_host_categories`

The categories an admin made available to a host's team (FR-031).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | |
| `embeddable_host_id` | integer | no | |
| `category_id` | integer | no | |
| `created_at`, `updated_at` | datetime | no | |

Unique index on (`embeddable_host_id`, `category_id`); index on `category_id`.

### `embeddable_host_sign_in_keys`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | |
| `embeddable_host_id` | integer | no | Index. |
| `encrypted_secret` | text | no | AES-256-GCM ciphertext of the signing secret (research R5). |
| `secret_prefix` | string(4) | no | First characters, for display only. |
| `created_by_id` | integer | no | The member or admin who generated it. |
| `expires_at` | datetime | yes | Null for the current key; set to one hour ahead when the key is rotated out. |
| `created_at`, `updated_at` | datetime | no | |

Rules:

- At most one row per host with `expires_at IS NULL` (partial unique index).
- The secret is available in memory only on the instance that generated it, for the response that shows it once.
- `usable` scope: `expires_at IS NULL OR expires_at > now`. Rows past their expiry are deleted by the feed scheduler's tick.
- `encrypted_secret` is never part of any serializer, log line, export or `saved_changes` output.

State transitions:

```text
(none) ──generate──▶ current
current ──rotate──▶ previous (expires in 1 hour) + new current
previous ──1 hour──▶ deleted
current / previous ──revoke──▶ deleted, and host.reader_session_epoch += 1
```

### `embeddable_host_feed_checks`

One row per host, replaced at every check (FR-046).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | |
| `embeddable_host_id` | integer | no | Unique index. |
| `checked_at` | datetime | no | |
| `outcome` | integer | no | Enum: `ok`, `http_error`, `address_refused`, `too_large`, `timeout`, `unrecognised_format`, `fetch_failed`. |
| `http_status` | integer | yes | |
| `entry_count` | integer | no | Entries found in the feed. Default 0. |
| `imported_count` | integer | no | Topics created in this check. Default 0. |
| `updated_count` | integer | no | Topics updated in this check. Default 0. |
| `response_excerpt` | text | yes | First 2,000 characters. Null whenever the outcome is `address_refused`. |
| `created_at`, `updated_at` | datetime | no | |

### `embed_reader_links`

The remembered association between a host's reader and a forum account (spec: "Reader link").

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | bigint | no | | |
| `embeddable_host_id` | integer | no | | |
| `external_reader_id` | string(255) | no | | The token's `sub`. |
| `user_id` | integer | no | | Index. |
| `status` | integer | no | `0` | Enum: `pending` (0), `confirmed` (1). |
| `provisioned` | boolean | no | `false` | True when the account was created by reader sign-in through this link. |
| `avatar_url` | string(2000) | yes | | Last avatar address applied (provisioned links only). |
| `confirmed_at` | datetime | yes | | |
| `pending_expires_at` | datetime | yes | | Set for pending links; 24 hours ahead. |
| `last_seen_at` | datetime | yes | | Updated at most once a day at session creation. |
| `last_handover_at` | datetime | yes | | Updated at most once a day at hand-over. |
| `created_at`, `updated_at` | datetime | no | | |

Indexes: unique on (`embeddable_host_id`, `external_reader_id`) (FR-010: one account per reader per host); (`embeddable_host_id`, `last_seen_at`) for reporting; `user_id`.

No email address is stored: a link points at an account and the token's email is used only at the moment of matching.

Validation: `external_reader_id` present, at most 255 characters, no control characters.

State transitions:

```text
first accepted token, email matches no account
    └─▶ account created ─▶ confirmed (provisioned = true)

first accepted token, email matches an existing account
    └─▶ pending (expires in 24 h)
            ├─ owner confirms in a fresh forum session ─▶ confirmed
            ├─ token presented again after expiry ─▶ pending (expiry renewed)
            └─ never confirmed ─▶ deleted after expiry by the clean-up tick

confirmed (provisioned = true)
    └─ owner verifies the address with the forum ─▶ pending (provisioned = false)

any state
    ├─ member removes the link in preferences, or admin removes it ─▶ deleted
    └─ host deleted, account deleted or anonymised ─▶ deleted
```

Only a `confirmed` link lets a session act as the account. A pending link grants nothing.

## Lifecycle

| Event | Effect |
|---|---|
| Host deleted | `sign_in_keys`, `feed_check`, `reader_links`, `embeddable_host_categories`: deleted. `topic_embeds.embeddable_host_id`: set to null. Sessions fail on their next request because the host is gone. Accounts and comments remain. |
| Team group deleted | `embeddable_hosts.team_group_id` set to null (`dependent: :nullify` on `Group`). |
| Category deleted | `embeddable_host_categories` rows deleted; a `team_category_id` pointing at it stops being valid and the effective category falls back. |
| User deleted | `embed_reader_links` deleted (`dependent: :delete_all` on `User`). |
| Users merged | `embed_reader_links` moved to the surviving account with an explicit `update_user_id` line in `UserMerger`; no uniqueness conflict is possible because the unique key does not include `user_id`. |
| User anonymised | `embed_reader_links` deleted with an explicit line in `UserAnonymizer`. |
| Key revoked | Keys deleted; `reader_session_epoch` incremented. |

## Ephemeral state

Kept in Redis, per site. Only a SHA-256 of each secret value is used as the key.

| Item | Value | Lifetime | Single use |
|---|---|---|---|
| Embed session | host id, reader link id, host session epoch | Until the token's `exp` (at most the configured maximum) | No |
| Hand-over nonce | user id, topic id, host id, reader link id | 60 seconds | Yes, consumed with `GETDEL` |
| Link confirmation ticket | reader link id | 10 minutes | Yes, consumed on confirmation |

A session is honoured only if, at the time of each request, the host exists, its `reader_session_epoch` equals the stored one, the link exists and is confirmed, and the account is in good standing.

## Settings

Site settings (`config/site_settings.yml`, section `embedding`, with descriptions in `config/locales/server.en.yml`):

| Name | Type | Default | Bounds | Client |
|---|---|---|---|---|
| `embedded_conversations_enabled` | boolean | `false` | — | yes |
| `embedded_conversations_max_reader_token_lifetime_hours` | integer | 24 | 1–168 | no |
| `embedded_conversations_feed_polling_interval_mins` | integer | 15 | 5–1440 | no |
| `embedded_conversations_min_trust_level` | trust-level enum | 0 | 0–4 | no |

The three dependent settings declare `depends_on: embedded_conversations_enabled`.

Global setting (`config/global_settings.yml`): `allow_embedded_intranet_hosts`, default `false`.

## Serialized shapes

The same change must update the server serializer and the client types (`.skills/discourse-writing-typescript`, "Model types follow the server").

| Payload | Added | Client type to update |
|---|---|---|
| Current user | `can_manage_embedding_hosts` (present and `true` only when applicable) | `UserFields` in `frontend/discourse/app/models/user.ts` and `frontend/discourse/type-tests/models/user-test.ts` |
| Admin embeddable host | `team_group_id`, `available_category_ids`, `intranet`, `commenting_enabled`, `sign_in_url`, `feed_url`, `team_category_id` | `EmbeddableHost` in `frontend/discourse/admin/models/embedding.ts` |
| Admin embedding | `intranet_hosts_permitted` | `EmbeddingFields` in the same file |
| Host page | See [contracts/host-page-api.md](./contracts/host-page-api.md) | Local types beside the host page components |
