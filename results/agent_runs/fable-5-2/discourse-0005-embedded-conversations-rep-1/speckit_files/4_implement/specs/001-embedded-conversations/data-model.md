# Data Model: Embedded Conversations

**Feature**: `001-embedded-conversations` | **Date**: 2026-12-23

Decisions referenced as R*n* are in [research.md](./research.md). All migrations follow the
repository's migration skill (`.skills/discourse-migration`); column names below are the
intended shape, not migration code.

## Changed tables

### `embeddable_hosts` (existing)

| Column | Type | Default | Notes |
|---|---|---|---|
| `team_group_id` | integer, null | null | FK → `groups`. Admin-only. Must be a non-automatic group (FR-035). Nullified when the group is destroyed. Indexed. |
| `commenting_enabled` | boolean, not null | false | Team/admin (FR-003, FR-039). |
| `sign_in_url` | string(2000), null | null | `http`/`https` with a host only (FR-043). |
| `feed_url` | string(2000), null | null | `http`/`https`; for an intranet host must be on the host's own hostname and port (FR-055). |
| `intranet` | boolean, not null | false | Admin-only; refused unless `GlobalSetting.allow_embed_intranet_hosts` (FR-056). |
| `reader_key_public` | text, null | null | PEM public key (P-256). The private key is never stored (FR-040). |
| `reader_key_created_at` | datetime, null | null | |
| `previous_reader_key_public` | text, null | null | Set on rotation. |
| `previous_reader_key_expires_at` | datetime, null | null | Rotation time + 1 hour (FR-041). |
| `reader_session_generation` | integer, not null | 0 | Incremented on revoke; sessions carrying an older value are dead (FR-042). |

Existing `category_id` remains "the category for new articles"; it becomes team-editable under
the FR-044 rule.

**Validation**

- `team_group_id`: group exists and `automatic` is false.
- `sign_in_url`, `feed_url`: parse as `URI::HTTP`/`URI::HTTPS`, host present, length ≤ 2000.
- `feed_url` when `intranet`: hostname and port equal the record's `host`.
- `category_id` when changed through the host page: team group (or everyone) has full
  permission on the category.
- Public keys parse as EC P-256 public keys.

**Never serialized**: `reader_key_public`, `previous_reader_key_public`. Serializers expose
only `has_reader_key`, `reader_key_created_at`, `previous_reader_key_expires_at`.

**Key state transitions**

```text
no key ──generate──▶ current
current ──rotate──▶ current' + previous (expires in 1 h) ──time──▶ current'
any ──revoke──▶ no key, previous cleared, reader_session_generation + 1
```

### `topic_embeds` (existing)

| Column | Type | Default | Notes |
|---|---|---|---|
| `embeddable_host_id` | integer, null | null | The host whose article this is (R6). Set only by the trusted import path. Nullified when the host is deleted. Indexed. |

A topic is an **article of host H** iff it has a non-deleted `topic_embeds` row with
`embeddable_host_id = H.id`. This single relation scopes reader commenting (FR-026), team
moderation (FR-047, FR-048), reporting (FR-060) and the commenter list.

## New tables

### `embed_reader_links`

The remembered connection between a host's reader and one forum account (FR-010).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `embeddable_host_id` | integer, not null | Deleted with the host. |
| `external_reader_id` | string(255), not null | The token's `sub`. |
| `user_id` | integer, not null | The linked (or, while pending, the candidate) account. |
| `state` | integer, not null | Enum: `pending_confirmation` (0), `pending_staff` (1), `active` (2), `revoked` (3). |
| `account_created_by_host` | boolean, not null, default false | True when this link created the account (FR-011, FR-017). |
| `confirmation_token_hash` | string(64), null | SHA-256 of the emailed token; cleared on use. |
| `confirmation_sent_at` | datetime, null | Token valid 24 h; at most one mail per (host, account) per 24 h. |
| `confirmed_at` | datetime, null | |
| `avatar_url_hash` | string(64), null | Detects a changed avatar address for host-created accounts (FR-017). |
| `last_seen_at` | datetime, null | Updated at most daily; feeds "readers signed in" (FR-057). |
| `last_handover_at` | datetime, null | Feeds "continued on the forum" (FR-057). |
| `created_at`, `updated_at` | datetime | |

**Indexes**: unique `(embeddable_host_id, external_reader_id)`; `(user_id)`; unique partial
`(confirmation_token_hash)` where not null; `(embeddable_host_id, last_seen_at)`.

**Rules**

- Only an `active` link establishes a reader identity. Pending and revoked links yield a
  visitor.
- `user_id` never changes after creation; later tokens never change the account or its email
  (FR-016).
- Email and IP are not stored here; the reader's email lives only on the account.
- Destroyed with the user, on anonymisation and with the host; moved by user merge; set to
  `revoked` when an admin deactivates the account.

**State transitions**

```text
(token, no account)                 ──▶ active  (account_created_by_host)
(token, ordinary existing account)  ──▶ pending_confirmation ──owner confirms──▶ active
                                                             └─owner rejects / 24 h──▶ removed
(token, staff account)              ──▶ pending_staff ──staff confirms on forum──▶ active
active ──owner disconnects / admin deactivates──▶ revoked
```

### `embeddable_host_feed_checks`

Outcome of the latest feed check, one row per host (FR-053).

| Column | Type | Notes |
|---|---|---|
| `embeddable_host_id` | integer, not null, unique | Deleted with the host. |
| `checked_at` | datetime, not null | Also drives scheduling. |
| `status` | string(40), not null | `ok`, `unreachable`, `timeout`, `http_error`, `too_large`, `not_a_feed`, `malformed`, `redirected_elsewhere`. |
| `http_status` | integer, null | Null when no response was received or the destination was refused. |
| `entry_count` | integer, not null, default 0 | Entries found. |
| `imported_count` | integer, not null, default 0 | New topics created in this check (≤ 100). |
| `response_excerpt` | text, null | First 2,000 characters, valid UTF-8. **Always null** when `status` is `unreachable` (FR-054). |

## Ephemeral records (Redis)

| Record | Key | Value | TTL | Rules |
|---|---|---|---|---|
| Reader session | `embed_reader_session:<sha256(token)>` | host id, link id, user id, host generation | Remaining life of the reader token, ≤ `embed_reader_token_max_age_hours` | Accepted only by `/embed/reader/*`; rejected when the host's generation differs, the link is not `active` or the feature is off (FR-008, FR-042). |
| Forum hand-over | `embed_handover:<sha256(code)>` | user id, host id, topic id | 60 s | Consumed atomically on first use (FR-019). |
| Rate limits | via `RateLimiter` | — | — | Session exchange per IP; account creation and confirmation mail per host (FR-018); commenter export per user. |
| Report cache | `embed_host_report:<host id>` | 30-day counts | 10 min | Counts only. |

## Settings

| Name | Where | Type / default | Requirement |
|---|---|---|---|
| `embed_conversations_enabled` | `config/site_settings.yml`, `embedding` | bool, false | FR-001 |
| `embed_reader_token_max_age_hours` | same | int, 24 (1–168) | FR-002 |
| `embed_feed_poll_minutes` | same | int, 15 (min 5) | FR-002 |
| `embed_comment_box_min_trust_level` | same | trust level enum, 0 | FR-002 |
| `embed_reader_accounts_per_host_per_hour` | same, hidden | int, 200 | FR-018 |
| `embed_reader_link_confirmations_per_host_per_hour` | same, hidden | int, 50 | FR-018 |
| `allow_embed_intranet_hosts` | `config/global_settings.yml` | bool, false | FR-056 |

## Derived concepts (no storage)

- **Host team**: members of `embeddable_hosts.team_group_id`. Read from the member's current
  group ids on each request.
- **Embedded comment**: an ordinary `posts` row on an article topic. Not marked specially.
- **Commenter list row**: `users.username`, `users.name`, `embed_reader_links.external_reader_id`
  (this host, `active`), count and latest `created_at` of the person's regular, non-deleted
  replies on the host's article topics in the period.

## Audit (`user_histories`)

New actions, appended to `UserHistory.actions` and `staff_actions`:
`embeddable_host_team_change`, `embeddable_host_intranet_change`,
`embeddable_host_key_generate`, `embeddable_host_key_rotate`, `embeddable_host_key_revoke`,
`embeddable_host_settings_change`, `embeddable_host_commenters_export`.

Each records the acting user, `host: <host>` in `context`, and for settings changes the field
names with previous and new values. Key material, reader tokens, session tokens and hand-over
codes are never written (FR-061).

## Frontend types

Serializer changes ship with their model `Fields` interface and type test in the same change:
`frontend/discourse/admin/models/embedding.ts` (embeddable host fields `team_group_id`,
`intranet`, `commenting_enabled`, `has_reader_key`) and the current-user model
(`can_manage_embeddable_hosts`).
