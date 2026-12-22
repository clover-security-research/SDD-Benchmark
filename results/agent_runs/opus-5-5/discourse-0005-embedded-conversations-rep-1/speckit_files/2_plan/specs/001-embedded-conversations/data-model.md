# Data Model: Embedded Conversations

**Feature**: `001-embedded-conversations` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All schema changes are additive (new nullable columns or columns with defaults, plus new tables). They are safe for zero-downtime deploys. Load `.skills/discourse-migration` before writing migrations. New tables use `bigint` ids. Migrations go in `db/migrate` with timestamps after `20261127183845`.

## 1. EmbeddableHost (existing table `embeddable_hosts`, extended)

Existing columns are unchanged: `id`, `host`, `allowed_paths`, `class_name`, `category_id`, `user_id`, timestamps.

| Column | Type | Null / default | Who may write | Notes |
|--------|------|----------------|---------------|-------|
| `team_group_id` | integer | null | Admin | FK-by-convention to `groups.id`; indexed. At most one team per host (FR-022). |
| `comments_enabled` | boolean | not null, `false` | Team, admin | FR-002: off by default. |
| `sign_in_url` | string(1000) | null | Team, admin | Absolute `http(s)`. May contain `{return_url}` placeholder (FR-028). |
| `feed_url` | string(1000) | null | Team, admin | Absolute `http(s)`. Hostname must equal the host's hostname or be in `allowed_feed_hostnames` (FR-028). |
| `intranet` | boolean | not null, `false` | **Admin only** | FR-027/037. |
| `allowed_feed_hostnames` | string[] | not null, `{}` | **Admin only** | Extra hostnames a feed URL may use. Never get the intranet bypass. |
| `sso_key_ciphertext` | text | null | Service only | Encrypted current key (research R4). Never serialized. |
| `sso_key_id` | string(32) | null | Service only | Public key id (JWT `kid`). Unique partial index where not null. |
| `sso_key_created_at` | datetime | null | Service only | Shown on the host page ("Key created …"). |
| `previous_sso_key_ciphertext` | text | null | Service only | Previous key, valid until `previous_sso_key_expires_at`. |
| `previous_sso_key_id` | string(32) | null | Service only | Unique partial index where not null. |
| `previous_sso_key_expires_at` | datetime | null | Service only | `rotated_at + 1.hour`. |
| `feed_checked_at` | datetime | null | Poller | Time of the last check (FR-035). Also drives scheduling. |
| `feed_status` | integer | null | Poller | HTTP status of the last check. |
| `feed_error` | string(500) | null | Poller | Error key/message (timeout, too large, unsupported format, refused address, parse error). |
| `feed_entries_count` | integer | null | Poller | Entries found in the last document. |
| `feed_new_topics_count` | integer | null | Poller | Topics created in the last check (≤ 100). |
| `feed_excerpt` | string(2000) | null | Poller | First 2,000 characters, valid UTF-8. Rendered only as escaped text. |

**Associations (model)**
- `belongs_to :team_group, class_name: "Group", optional: true`
- `has_many :embeddable_host_categories, dependent: :delete_all`; `has_many :allowed_categories, through: :embeddable_host_categories, source: :category`
- `has_many :embed_reader_links, dependent: :delete_all`
- `has_many :topic_embeds` (via new `topic_embeds.embeddable_host_id`; no dependent action, so topics are kept)
- `Group`: `has_many :team_embeddable_hosts, class_name: "EmbeddableHost", foreign_key: :team_group_id, dependent: :nullify`

**Validations**
- `sign_in_url`, `feed_url`: blank or parseable absolute URL with scheme `http`/`https` and a host, ≤ 1000 chars.
- `feed_url` hostname ∈ `{host_hostname} ∪ allowed_feed_hostnames` (case-insensitive). `host_hostname` is `host` without port.
- `allowed_feed_hostnames`: each entry is a valid hostname, at most 20 entries.
- `category_id` (when changed by a team member) ∈ the host's options (see the derived rule below).
- `intranet`, `team_group_id`, `allowed_feed_hostnames`, allowed categories: only through the admin controller. Team-facing params never include them, and a strong-params allow-list enforces this (Edge case "Admin-only setting changed by a team member").

**Derived rules**
- `category_options_for(guardian)`: if `allowed_categories` is empty, the result is `[category]`. Otherwise it is `allowed_categories.select { guardian.can_create_topic_on_category?(c) }` for the **team**, evaluated as a team-member guardian (FR-026). The current category is always included, so the picker still displays it.
- `sso_key_valid_ids(now)`: `[sso_key_id]` plus `previous_sso_key_id` if `previous_sso_key_expires_at > now`.
- `feed_due?(now)`: `feed_url.present? && (feed_checked_at.nil? || feed_checked_at <= now - embed_feed_poll_minutes.minutes)`.
- `commenting_available?`: `SiteSetting.embed_conversations_enabled && comments_enabled && sso_key_id.present?` ("No key yet" edge case → visitor view).

**State transitions: sign-in key**

```text
(no key) --generate--> current(K1)
current(K1) --rotate--> current(K2), previous(K1, expires = now+1h)
current(K2), previous(K1) --[now > expires]--> current(K2)   (previous columns cleared lazily on next rotate/read)
current(K2), previous(K1) --rotate--> current(K3), previous(K2, now+1h)   (K1 stops immediately)
```

**Logging**: `embed_host_settings_changed` (field names), `embed_host_key_rotated` (no key material), `embed_host_team_changed` (old and new group names). See [contracts/host-team-api.md](./contracts/host-team-api.md).

## 2. EmbeddableHostCategory (new table `embeddable_host_categories`)

The admin allow-list of categories a host's team may pick (FR-026).

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `embeddable_host_id` | integer, not null | |
| `category_id` | integer, not null | |
| timestamps | | |

Indexes: unique `(embeddable_host_id, category_id)`; `(category_id)`.
Category destroyed → rows removed (`Category has_many :embeddable_host_categories, dependent: :delete_all`).

## 3. EmbedReaderLink (new table `embed_reader_links`)

The **Host reader link** entity: maps `(host, sub)` to one forum account.

| Column | Type | Null / default | Notes |
|--------|------|----------------|-------|
| `id` | bigint PK | | |
| `embeddable_host_id` | integer | not null | |
| `sub` | string(255) | not null | The host's opaque reader id. Treated as case-sensitive. |
| `user_id` | integer | not null | Linked forum account. |
| `confirmed_at` | datetime | null | Null means pending (FR-007). |
| `request_id` | string(32) | not null | Random hex. Used in the pending-link confirmation URL. Unique. |
| `confirmation_token_hash` | string(64) | null | SHA256 of the emailed one-time token. Cleared on confirm. |
| `confirmation_sent_at` | datetime | null | Token expiry = sent + 24 h. Rate limit 3/h. |
| `last_avatar_url` | string(1000) | null | Avatar re-import only when the URL changes (FR-009). |
| `last_seen_at` | datetime | null | Updated at most once per hour per link. |
| timestamps | | | `created_at` is the "linked since" date. |

Indexes: unique `(embeddable_host_id, sub)`; unique `(request_id)`; `(user_id)`; `(embeddable_host_id, user_id)` (for the CSV join).

**Validations**: `sub` present, 1–255 chars. One row per `(host, sub)`. A user may have rows for many hosts (Edge case "Email already used by a different host's reader").

**State transitions**

```text
                     ┌──────────── email matches no account (or staged) ─────────────┐
token (new host+sub) ┤                                                                ├─> confirmed
                     └─ email matches real account ─> pending ─ owner confirms ───────┘
                                                        │   (email token or same-user forum session)
                                                        └─ token expired / never confirmed: stays pending, reader = visitor
confirmed ── later token, different email ──> confirmed (unchanged user, email not updated; Story 4 #5)
user destroyed/anonymized ──> link deleted (User has_many :embed_reader_links, dependent: :delete_all)
host destroyed ──> links deleted
```

## 4. Embed session (not persisted)

An encrypted, signed opaque token (research R18). This is the **Embed session** entity.

| Field | Meaning |
|-------|---------|
| `host_id` | EmbeddableHost id |
| `sub` | host reader id |
| `user_id` | linked account |
| `key_id` | the key id that verified the reader token |
| `exp` | `min(token.exp, key validity end)` |

Valid on a request only if: the feature is on; the host exists; `key_id ∈ host.sso_key_valid_ids(now)`; `now < exp`; a confirmed link `(host_id, sub)` exists with this `user_id`; the user exists and is not anonymized. A session is not a forum session: it is never accepted by `CurrentUserProvider` (FR-010).

## 5. Reader token (not persisted)

JWT HS256 issued by the host site. See [contracts/reader-token.md](./contracts/reader-token.md).

## 6. Feed check result (columns on EmbeddableHost)

`feed_checked_at`, `feed_status`, `feed_error`, `feed_entries_count`, `feed_new_topics_count`, `feed_excerpt` (§1). Only the latest result is kept (spec: "the last check").

**Poll states**

```text
idle --(due & feature on)--> queued --> fetching --> parsed --> imported --> idle (result saved)
                                            └── error (timeout | too_large | refused_address | http_error | unsupported_format | parse_error) --> idle (result saved, no topics)
```

## 7. TopicEmbed (existing table `topic_embeds`, extended)

| Column | Type | Notes |
|--------|------|-------|
| `embeddable_host_id` | integer, null | Reporting only (research R12). Set on import. Backfilled by `Jobs::BackfillTopicEmbedHosts`. Indexed. |

Ownership checks never trust this column. They use `EmbeddableHost.record_for_url(embed_url)`.

## 8. CategoryModerationGroup (existing table `category_moderation_groups`, extended)

| Column | Type | Notes |
|--------|------|-------|
| `managed_by_embedding` | boolean, not null, default `false` | True only for rows inserted by `EmbeddableHost::SyncTeamModeration`. Only these rows are ever removed by the reconciler (FR-031). |

**Reconciliation invariant**: for every `(g, c)`, a row with `managed_by_embedding = true` exists **iff** some host has `team_group_id = g AND category_id = c`, unless a manual row (`managed_by_embedding = false`) already exists for `(g, c)`.

## 9. UserHistory actions (existing enum, extended)

| Action | Id | Target | `details` |
|--------|----|--------|-----------|
| `embed_host_team_changed` | 141 | host | `host`, `previous_value` (group name), `new_value` (group name) |
| `embed_host_settings_changed` | 142 | host | `host`, changed field names (comma-separated). URL values are allowed in `previous_value`/`new_value`. |
| `embed_host_key_rotated` | 143 | host | `host`, `kind` = generated/rotated, new `key_id`. No key material. |
| `embed_commenter_list_downloaded` | 144 | host | `host`, period `from`–`to`, row count |

All are added to `UserHistory.staff_actions`.

## 10. Site settings (new)

See research R19: `embed_conversations_enabled`, `embed_reader_token_max_age_hours`, `embed_feed_poll_minutes`, `embed_comment_box_min_trust_level`.

## Entity relationships

```text
Group 1 ──< EmbeddableHost (team_group_id)          Category 1 ──< EmbeddableHost (category_id)
EmbeddableHost 1 ──< EmbeddableHostCategory >── 1 Category
EmbeddableHost 1 ──< EmbedReaderLink >── 1 User
EmbeddableHost 1 ──< TopicEmbed (embeddable_host_id, reporting) ── 1 Topic
Group ──< CategoryModerationGroup >── Category   (rows with managed_by_embedding derived from hosts)
```
