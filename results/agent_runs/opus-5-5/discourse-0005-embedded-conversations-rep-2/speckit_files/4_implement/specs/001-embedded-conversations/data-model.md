# Data Model: Embedded Conversations

**Feature**: `001-embedded-conversations` | **Date**: 2026-12-12 | **Research**: [research.md](./research.md)

Migrations follow the `discourse-migration` skill. Use `db/migrate` for additive schema and `db/post_migrate` for backfills and anything that depends on new code. All new columns are nullable or have defaults, so existing hosts keep working unchanged (FR-041).

## 1. `embeddable_hosts` (existing, extended)

| Column | Type | Null / default | Who can write | Notes |
|---|---|---|---|---|
| `team_group_id` | integer FK → `groups.id` | null | Admin | FR-023. At most one team per host. The same group can be the team of many hosts |
| `commenting_enabled` | boolean | not null, `false` | Admin, team | FR-011, FR-015 |
| `sign_in_url` | string(1000) | null | Admin, team | Absolute `http`/`https` URL (FR-030) |
| `feed_url` | string(1000) | null | Admin, team | `http`/`https`; hostname (and port, if any) equal to the host's (FR-030) |
| `reader_public_key` | text | null | System (key action) | PEM, P-256 public key (R-1) |
| `reader_key_id` | string(32) | null | System | Random `kid` |
| `reader_key_created_at` | datetime | null | System | |
| `previous_reader_public_key` | text | null | System | Valid until `previous_reader_key_expires_at` |
| `previous_reader_key_id` | string(32) | null | System | |
| `previous_reader_key_expires_at` | datetime | null | System | `rotation time + 1.hour` (FR-028) |
| `reader_session_generation` | integer | not null, `0` | Admin, team ("End all reader sessions") | Sessions with an older generation are refused (R-3) |
| `intranet` | boolean | not null, `false` | **Admin only** | FR-035. Read-only for the team |
| `intranet_allowed_ranges` | text | null | **Admin only** | Newline-separated CIDRs inside private ranges, excluding never-allowed ranges (R-16) |
| `feed_last_checked_at` | datetime | null | System (poller) | FR-034 |
| `feed_last_status` | integer | null | System | HTTP status, or null on network error |
| `feed_last_error` | string(100) | null | System | Error key, translated in the UI (e.g. `too_large`, `invalid_format`, `disallowed_ip`, `timeout`, `http_error`, `wrong_host`) |
| `feed_last_entry_count` | integer | null | System | Entries in the response |
| `feed_last_imported_count` | integer | null | System | New topics created on the last check |
| `feed_last_excerpt` | text | null | System | First 2,000 characters, valid UTF-8, shown escaped |

`category_id` already exists. It is now also writable by the team, limited to approved categories.

**Indexes**: `index_embeddable_hosts_on_team_group_id`. A partial index `WHERE feed_url IS NOT NULL` on `feed_last_checked_at` for the scheduler.

**Validations** (model):
- `sign_in_url`: `UrlHelper`-parseable, scheme in `http`/`https`, host present.
- `feed_url`: as above, plus `URI(feed_url).host.downcase == host_without_port`, and the port must match when the host has one.
- `intranet_allowed_ranges`: present if `intranet`. Each line is an `IPAddr`, a subset of `FinalDestination::SSRFDetector::PRIVATE_IP_RANGES`, and has no overlap with `NEVER_ALLOWED_RANGES`. At most 20 entries.
- `team_group_id`: the group must exist and must not be an automatic group (`Group::AUTO_GROUPS`, e.g. `everyone`, `trust_level_0`). **(planning decision)** This stops a team from accidentally being "all users".
- `category_id` changed by a non-admin: must be in `approved_category_ids` (enforced in the service, not the model, because admins are exempt).

**Associations**: `belongs_to :team_group, class_name: "Group", optional: true`; `has_many :embeddable_host_approved_categories, dependent: :delete_all`; `has_many :approved_categories, through: …`; `has_many :embed_reader_links, dependent: :delete_all`; `has_many :topic_embeds` (nullify).

**Lifecycle hooks**:
- `after_destroy`: run moderation sync for the old `(team_group_id, category_id)` (FR-032). Reader links are removed by `dependent`, and sessions die with the host because the host id no longer resolves.
- After saving changes to `team_group_id` or `category_id`, the moderation sync runs inside the service transaction (not a model callback), so that it can be logged and tested.

**Serializers**:
- `EmbeddableHostSerializer` (admin) adds the new fields except key material: only `has_reader_key`, `reader_key_id`, `reader_key_created_at` and `previous_reader_key_expires_at`, plus `team_group` (`{id, name}`), `approved_category_ids`, `intranet` and `intranet_allowed_ranges`.
- `EmbeddingHostTeamSerializer` (team) contains the same fields plus feed status and activity. It has `intranet` and `intranet_allowed_ranges` read-only, and never `team` membership details beyond the group name.
- The frontend `Fields` interfaces for the admin `embeddable-host` model and the new team host model are updated in the same change (CLAUDE.md "Model types follow the server").

## 2. `embeddable_host_approved_categories` (new)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `embeddable_host_id` | integer FK, not null | `on_delete: :cascade` |
| `category_id` | integer FK, not null | `on_delete: :cascade` |
| timestamps | | |

Unique index on `(embeddable_host_id, category_id)`. Written by admins only (FR-026). When an approved category is removed while it is the host's current category, the host keeps that category (an admin can change it). The team can't pick it again.

## 3. `embed_reader_links` (new): "Reader link"

| Column | Type | Null / default | Notes |
|---|---|---|---|
| `id` | bigint PK | | |
| `embeddable_host_id` | integer FK | not null | `on_delete: :cascade` (edge case "host deleted") |
| `sub` | string(255) | not null | The host's reader id |
| `user_id` | integer FK | not null | `on_delete: :cascade` (edge case "account deleted") |
| `origin` | integer enum | not null | `created: 0`, `confirmed_code: 1`, `confirmed_sign_in: 2`, `same_team: 3` |
| `last_avatar_url` | string(1000) | null | For FR-007 change detection, used only when `origin == created` |
| `last_seen_at` | datetime | null | Updated at most once per hour per link |
| timestamps | | | |

**Indexes**: unique `(embeddable_host_id, sub)`; `(user_id)`; `(embeddable_host_id, user_id)` for reporting.

**Rules**:
- A link never points at a staff user. This is checked at creation and on every session resolution. A user promoted to staff after linking is refused, and the attempt is logged.
- Never re-pointed. A changed email in a later token does not move the link (edge case "same sub, different email").
- Removed when the user is anonymised (`UserAnonymizer` hook) or staged (lazy check on lookup).

## 4. `topic_embeds` (existing, extended)

| Column | Type | Notes |
|---|---|---|
| `embeddable_host_id` | integer FK, null | `on_delete: :nullify`. Set on import. Backfilled by `Jobs::BackfillTopicEmbedHosts` (post-migration enqueue) and lazily (R-8) |

Index `(embeddable_host_id, topic_id)`.

`TopicEmbed.import` / `import_remote` take a new `embeddable_host:` keyword. Existing callers that don't pass it get the host resolved from `embed_url`.

## 5. `category_moderation_groups` (existing, extended): "Host moderation grant"

| Column | Type | Notes |
|---|---|---|
| `embeddable_host_managed` | boolean not null default `false` | `true` only for rows that the host sync inserted (R-13) |

**Sync invariant** (`EmbedConversations::SyncHostModeration`):
`desired = { (h.category_id, h.team_group_id) | h ∈ hosts, h.team_group_id present }`
- Insert `desired − existing` with `embeddable_host_managed: true`.
- Delete `existing.where(embeddable_host_managed: true) − desired`.
- A row with `embeddable_host_managed: false` is never inserted over and never deleted (FR-032).

## 6. `email_login_codes` (existing, extended)

`purpose` enum gains `embed_reader_link: 3`. No schema change (integer column).

## 7. `user_histories` (existing, extended)

`UserHistory.actions` gains `embed_host_team_changed: 141`, `embed_host_key_rotated: 142`, `embed_host_settings_changed: 143`, `embed_commenter_list_downloaded: 144`, `embed_reader_staff_refused: 145`, `embed_host_reader_sessions_ended: 146`. All are in `staff_actions`.

## 8. Non-table entities

### Reader token (JWT, produced by the host). See [contracts/reader-token.md](./contracts/reader-token.md)

### Embed session (stateless, R-3)

`ActiveSupport::MessageVerifier` (purpose `embed_reader_session`, key from `GlobalSetting.safe_secret_key_base`) payload:

| Field | Meaning |
|---|---|
| `h` | `embeddable_host_id` |
| `g` | `reader_session_generation` at issue time |
| `l` | `embed_reader_links.id` (linked) or null |
| `u` | `user_id` of the linked user |
| `p` | `pending_user_id` (state `link_required`) or null |
| `s` | `sub` (needed to create the link on confirmation) |
| `exp` | `min(token.exp, issue + embed_reader_token_max_age_hours)` |

**States** (returned to the iframe):

```text
visitor ──valid token──▶ resolve
  resolve ─ link exists, user usable ────────────▶ linked
  resolve ─ no account with email ─ create ok ──▶ linked (origin=created)
  resolve ─ no account ─ sign-ups closed ───────▶ visitor (+ reason "registration_closed")
  resolve ─ non-staff account exists ───────────▶ link_required
  resolve ─ staff account / linked user staff ──▶ staff_refused (logged)
link_required ─ code verified / first-party confirm ─▶ linked (new session token)
linked ─ exp passed / generation bumped / link deleted ─▶ visitor
linked ─ user suspended/silenced/TL too low/not approved ─▶ linked_cannot_post (box hidden, reason shown)
```

### Continue handoff (Redis)

Key `embed_handoff:<sha256(token)>` → JSON `{user_id, topic_id, host_id}`, `EX 120`. Redeemed with `GETDEL` (single use). The token is 32 random bytes (urlsafe base64).

### Connect grant (Redis)

Key `embed_connect:<sha256(token)>` → `{host_id, sub, pending_user_id}`, `EX 600`. `GETDEL` on confirm.

### Feed check result

Stored in the `feed_last_*` columns on `embeddable_hosts` (Section 1). Only the latest result is kept (spec: "latest outcome").

## 9. Relationships overview

```text
Group (team) 1 ──< EmbeddableHost >── 1 Category (current)
EmbeddableHost 1 ──< EmbeddableHostApprovedCategory >── 1 Category
EmbeddableHost 1 ──< EmbedReaderLink >── 1 User
EmbeddableHost 1 ──< TopicEmbed >── 1 Topic
Category 1 ──< CategoryModerationGroup (embeddable_host_managed) >── 1 Group
```
