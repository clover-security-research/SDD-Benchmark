# Phase 1 Data Model: Team Accounts

**Feature**: `001-team-accounts` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All tables are new except the one added column. Migrations are generated with `bin/rails g migration` and follow `.skills/discourse-migration` (pre-deploy, additive only; no application code in migrations; no rows inserted). Column types follow current core conventions (`bigint` ids, `timestamps null: false`).

## Entity overview

```text
users (team account) 1 ── 1 team_accounts 1 ── 1 groups (team group)
                                   │
                                   ├── * team_account_categories * ── 1 categories
                                   │
users (manager) 1 ── * team_account_switches * ── 1 users (team account)
user_auth_tokens.team_account_user_id ──> users (team account)        [live switch state]
user_api_keys 1 ── 0..1 team_app_connections * ── 1 users (manager)

posts 1 ── 0..1 team_post_authorships * ── 0..1 users (writer)
post_revisions 1 ── 0..1 team_post_revision_authorships * ── 0..1 users (writer)

reviewables (type ReviewableTeamPost | ReviewableTeamPostEdit)        [held items; existing table]
```

Roles are **not** stored. Manager = `group_users.owner = true` on the team group; writer = any other `group_users` row on it (FR-013).

---

## 1. `team_accounts` — Team account

Exists only between conversion and reversion. Its existence is what locks direct sign-in.

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `id` | bigint | no | | |
| `user_id` | bigint | no | | the converted account; FK → `users` |
| `group_id` | bigint | no | | the team group; FK → `groups` |
| `review_before_publish` | boolean | no | `false` | |
| `converted_by_id` | bigint | no | | admin who converted; FK → `users` |
| `created_at`, `updated_at` | datetime | no | | `created_at` is the conversion time |

**Indexes**: unique `(user_id)`; unique `(group_id)`.

**Foreign keys**: `user_id` and `group_id` use `ON DELETE RESTRICT` — a database-level backstop for FR-012.

**Validation rules** (model + conversion service policies):

- `user`: not admin; `id > 0`; not staged; not an anonymous-mode shadow; not already a team account (FR-003).
- `group`: `automatic = false`; not already backing a team (FR-004).
- If `user.moderator`: group has `public_admission = false` and blank `automatic_membership_email_domains` (FR-009).
- Count of rows `< SiteSetting.max_team_accounts` at creation only (existing rows are never invalidated by lowering the limit).
- `converted_by` is an admin and is not `user`.

**Associations**: `belongs_to :user`, `:group`, `:converted_by`; `has_many :team_account_categories`, `has_many :categories, through:`.
On `User`: `has_one :team_account` and `team_account?`. On `Group`: `has_one :team_account`.

**Lifecycle**

```text
normal account ──Convert──> team account ──Revert──> normal account (no password, placeholder email)
                                                         └──Recover──> normal account (admin-supplied email, reset sent)
```

- **Convert**: row created; credentials removed; email replaced (research R5).
- **Revert**: row and its categories deleted; switches closed; connections revoked; pending held items rejected. Authorship rows stay.
- The feature setting does not affect the row.

**Guards added to existing models because of this entity**

| Model | Guard |
|---|---|
| `User` | `before_destroy` aborts while `team_account` exists; cannot be granted admin; not mergeable or anonymisable |
| `Group` | `before_destroy` aborts while `team_account` exists; validation forbids `public_admission` / `automatic_membership_email_domains` while backing a moderator team account; cannot become `automatic` |

## 2. `team_account_categories` — Team categories

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | |
| `team_account_id` | bigint | no | FK → `team_accounts`, `ON DELETE CASCADE` |
| `category_id` | bigint | no | FK → `categories`, `ON DELETE CASCADE` |
| `created_at`, `updated_at` | datetime | no | |

**Indexes**: unique `(team_account_id, category_id)`; `(category_id)`.

**Rules**: on save, the set is replaced by the submitted ids intersected with categories visible to the person saving (research R15). Subcategories are listed explicitly; no inheritance.

## 3. `user_auth_tokens.team_account_user_id` — Switched session (live state)

One added column on the existing table.

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `team_account_user_id` | bigint | yes | `NULL` | the team account this session is currently working as |

**Index**: partial `(team_account_user_id) WHERE team_account_user_id IS NOT NULL` — for the team's session list and bulk clearing.

**No foreign key** (matches `impersonated_user_id`; avoids locking `users` on the hot token table). Stale values are harmless: the per-request check requires a `team_accounts` row.

**State**

```text
NULL ──Switch (manager, checks pass)──> team account user id
team account user id ──Switch back / any per-request check fails / revert / feature off──> NULL
```

The token's `user_id` never changes. A switched session is valid only while the per-request check in research R4 passes; on failure the request proceeds as the token's own user and the column is cleared.

Mutually exclusive with `impersonated_user_id`.

## 4. `team_account_switches` — Switch record

Append-only, durable (FR-033). Never deleted on reversion.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | |
| `manager_id` | bigint | no | who switched; FK → `users`, `ON DELETE CASCADE` |
| `team_account_user_id` | bigint | no | into which account; no FK to `team_accounts` (outlives it) |
| `user_auth_token_id` | bigint | yes | the session; no FK (tokens rotate away and are destroyed) |
| `client_ip` | inet | yes | |
| `user_agent` | string | yes | |
| `started_at` | datetime | no | |
| `ended_at` | datetime | yes | `NULL` while the switch is open |
| `end_reason` | integer | yes | enum: `switched_back`, `role_lost`, `manager_standing`, `session_ended`, `reverted`, `feature_disabled`, `team_account_unavailable` |

**Indexes**: `(team_account_user_id, started_at)`; `(manager_id, started_at)`; partial `(user_auth_token_id) WHERE ended_at IS NULL`.

**Rules**: one open record per token. Closing is best-effort bookkeeping; authority over whether a session is switched is the token column plus the per-request check.

## 5. `team_app_connections` — Team app connection

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | |
| `user_api_key_id` | bigint | no | FK → `user_api_keys`, `ON DELETE CASCADE` |
| `manager_id` | bigint | no | who created it; FK → `users`, `ON DELETE CASCADE` |
| `team_account_user_id` | bigint | no | |
| `created_at`, `updated_at` | datetime | no | |

**Indexes**: unique `(user_api_key_id)`; `(team_account_user_id)`; `(manager_id)`.

**Rules**

- The referenced key's `user_id` equals `team_account_user_id`.
- Key scopes ⊆ `{push, notifications, session_info}`.
- A user API key owned by a team account with **no** connection row is never valid.
- Valid only while `manager` passes the switch check for that team (research R4, R12). On failure at use or at push time the key is revoked.

## 6. `team_post_authorships` — Team post authorship

One row per post or message published under a team account's name. Kept after reversion and after the writer leaves.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | |
| `post_id` | bigint | no | FK → `posts`, `ON DELETE CASCADE` |
| `team_account_user_id` | bigint | no | the team account that is the post's author |
| `writer_id` | bigint | yes | the person; FK → `users`, `ON DELETE SET NULL`; `NULL` = writer removed or platform-generated |
| `source` | integer | no | enum: `acting` (0), `switched` (1), `approved` (2), `impersonated` (3), `system` (4) |
| `approved_by_id` | bigint | yes | set when `source = approved` and approval was a team review; FK → `users`, `ON DELETE SET NULL` |
| `created_at`, `updated_at` | datetime | no | |

**Indexes**: unique `(post_id)`; `(team_account_user_id, created_at)` — Team tab recent posts and weekly counts; `(writer_id)`.

**Rules**

- Written in the same transaction as the post.
- `writer_id` is never the team account and never another team account.
- Soft-deleted posts keep their row (`posts` rows are not removed by trashing).
- Read access: current managers of `team_account_user_id`'s team and site staff; the writer for their own rows (as a boolean only). After reversion: staff only.
- `UserAnonymizer` sets `writer_id` to `NULL` for the anonymised user.

## 7. `team_post_revision_authorships` — Team post revision authorship

One row per `post_revisions` row whose public editor is a team account.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | |
| `post_revision_id` | bigint | no | FK → `post_revisions`, `ON DELETE CASCADE` |
| `post_id` | bigint | no | denormalised for lookup |
| `team_account_user_id` | bigint | no | |
| `writer_id` | bigint | yes | FK → `users`, `ON DELETE SET NULL` |
| `source` | integer | no | same enum as above |
| `created_at`, `updated_at` | datetime | no | |

**Indexes**: unique `(post_revision_id)`; `(post_id, id)` — "latest writer for this post".

**Rules**

- A change by a different person than the latest recorded writer always produces a revision and therefore a row (FR-023). Consecutive edits by the same person within the grace period fold into the existing state and create no new row.
- "Latest recorded writer of a post" = `writer_id` of the newest row here for the post, else the post's `team_post_authorships.writer_id`.
- `post_revisions` rows destroyed by the revisor (an edit that folds back to nothing) remove their row by cascade.
- Same read access as §6.

## 8. Held team item — `reviewables` rows (existing table, two new types)

No schema change.

### `ReviewableTeamPost` (new topic or reply)

| Column | Value |
|---|---|
| `type` | `ReviewableTeamPost` |
| `created_by_id` | the writer |
| `target_created_by_id` | the team account |
| `target_type` / `target_id` | `NULL` until approved, then the published `Post` |
| `topic_id` | the topic for a reply; `NULL` for a new topic until approved |
| `category_id` | the team category |
| `reviewable_by_moderator` | `true` |
| `payload` | `team_account_id`, `raw`, `title`, `tags`, `reply_to_post_number`, `locale`, composer timing fields, plugin post parameters |

### `ReviewableTeamPostEdit` (edit to a published team post)

| Column | Value |
|---|---|
| `type` | `ReviewableTeamPostEdit` |
| `created_by_id` | the writer |
| `target_created_by_id` | the team account |
| `target_type` / `target_id` | always `NULL` (unique index on `(type, target_id)` would otherwise allow one edit per post) |
| `topic_id`, `category_id` | the post's topic and its current category |
| `payload` | `team_account_id`, `post_id`, `base_version`, and any of `raw`, `title`, `category_id`, `tags`, `edit_reason` |

### States and transitions (both types)

```text
pending ──approve (manager of that team, or staff)──> approved   → published as the team, dated now,
                                                                   authorship source = approved
pending ──reject (manager of that team, or staff)───> rejected   → nothing published; writer informed
pending ──team reverted────────────────────────────> rejected   → reason "team reverted"; writer informed
```

- `approve` on an edit is unavailable when `post.version != base_version` or the post is gone.
- `approve` is unavailable when the team no longer exists.
- Turning review off does not move any item.
- The writer leaving the team does not move any item.

**Visibility**: site staff and current managers of the payload's team. Not category group moderators. Not the writer (who has a separate own-items view: status and own text only).

---

## Site settings

| Name | Type | Default | Client | Purpose |
|---|---|---|---|---|
| `enable_team_accounts` | bool | `false` | yes | master switch (FR-011) |
| `max_team_accounts` | integer, `min: 0` | `10` | no | conversion limit (FR-011) |
| `team_account_writer_posts_per_minute` | integer, hidden | `3` | no | per-person bound (FR-020) |
| `team_account_writer_posts_per_day` | integer, hidden | `100` | no | per-person bound |
| `team_account_writer_edits_per_day` | integer, hidden | `100` | no | per-person bound |

## Staff action log entries (`UserHistory.actions`)

| Action | Id | Target | Visible to moderators |
|---|---|---|---|
| `convert_to_team_account` | 141 | the account; details: group, categories | no |
| `revert_team_account` | 142 | the account | no |
| `recover_team_account` | 143 | the account (new address not stored in details) | no |
| `change_team_account_review_setting` | 144 | the account; previous/new value | yes |
| `change_team_account_categories` | 145 | the account; previous/new category ids | yes |

Ids are the next free values at planning time; re-check `UserHistory.actions` when implementing.

## Data that deliberately does not change

| Record | Why it matters |
|---|---|
| `posts.user_id`, `posts.last_editor_id`, `post_revisions.user_id` | always the team account for team posts — public surfaces read these |
| `user_actions`, `user_stats`, `topic_users` of the writer | never written for team posts (FR-039, US7-6) |
| `group_users`, `group_histories` | sole source of roles and of membership history (FR-013, FR-041) |
| `user_auth_tokens.user_id` | a switched token still belongs to the manager |
| the team account's `users` row, badges, title, flair, trust level, group memberships, `moderator` | preserved by conversion (FR-002) |
