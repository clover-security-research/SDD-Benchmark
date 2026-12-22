# Phase 1 Data Model: Team Accounts

**Feature**: `001-team-accounts` | **Research**: [research.md](./research.md)

All schema changes are additive pre-deploy migrations in `db/migrate/`, generated with `bin/rails g migration` per `.skills/discourse-migration`. No application rows are inserted by migrations, and no existing column is dropped or renamed.

## Entity overview

```text
users 1 ──── 0..1 team_accounts 1 ──── 1 groups
                     │
                     ├── * team_account_categories ── 1 categories
                     ├── * team_account_posts ────── 1 posts      (writer_id → users)
                     └── * team_account_post_revisions ── 1 posts (editor_id → users)

user_auth_tokens.switched_by_user_id ──► users   (switched session; manager)
user_api_keys.switched_by_user_id    ──► users   (app connection opened by switching)
reviewables (ReviewableQueuedPost).payload.team_writer_id / team_account_id
user_histories.action ∈ {team_account_convert, team_account_revert,
                         team_account_review_changed, team_account_categories_changed}
```

---

## 1. `team_accounts` (new) — *Team account* (spec Key Entities)

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | bigint | PK | |
| `user_id` | integer | NOT NULL, UNIQUE, FK → `users.id` ON DELETE CASCADE | The converted account |
| `group_id` | integer | NOT NULL, UNIQUE, FK → `groups.id` ON DELETE RESTRICT | Team group; deletion is blocked (FR-005, edge case "Team group deleted") |
| `review_before_publish` | boolean | NOT NULL, default `false` | FR-025 |
| `converted_by_id` | integer | NULL, FK → `users.id` ON DELETE SET NULL | Admin who converted it (FR-008) |
| `created_at`, `updated_at` | timestamp | NOT NULL | |

**Model**: `app/models/team_account.rb`
- `belongs_to :user`, `belongs_to :group`, `belongs_to :converted_by, class_name: "User"`
- `has_many :team_account_categories, dependent: :delete_all`, `has_many :categories, through: :team_account_categories`
- `scope :for_category(category_id)`
- `#team_category?(category_id)`: in-memory check on preloaded ids
- `#role_for(user)`: returns `:manager`, `:writer` or `nil` (R3). It does one `group_users` lookup and returns `nil` if the user is the team user, a team account, an anonymous shadow, staged, inactive, suspended or silenced.

**`User` additions** (`app/models/user.rb`):
- `has_one :team_account, dependent: :destroy`. Deleting a team user removes the link; history tables keep their rows with `SET NULL`.
- `#team_account?`: `team_account.present?`, memoized.
- `#team_memberships`: `TeamAccount.joins(:group => :group_users).where(group_users: { user_id: id })`, used by `CurrentUserSerializer`.

**`Group` additions**:
- `has_one :team_account`
- `before_destroy` aborts with `groups.errors.backs_team_account` while a team account is linked
- `validate :team_account_membership_rules`: `public_admission` must be false while linked. `automatic_membership_email_domains` must be blank if the team user is a moderator (FR-010).
- `Group#automatic` groups may never be team groups. Validated in Convert.

**Validation rules**
- The user is not admin, not `Discourse.system_user`, not `bot?`, not an anonymous shadow, not already a team account and not a member of `group` (FR-004).
- At least one category (FR-001).
- `TeamAccount.count < SiteSetting.max_team_accounts` on create (FR-005).

**State transitions**

```text
(regular user) ──Convert──► (team account) ──Revert──► (regular user, no password)
                                 │
                                 ├─ review_before_publish: off ⇄ on   (logged, FR-025)
                                 └─ categories updated                 (logged)
```

---

## 2. `team_account_categories` (new)

| Column | Type | Constraints |
|---|---|---|
| `id` | bigint | PK |
| `team_account_id` | bigint | NOT NULL, FK → `team_accounts.id` ON DELETE CASCADE |
| `category_id` | integer | NOT NULL, FK → `categories.id` ON DELETE CASCADE |
| `created_at`, `updated_at` | timestamp | |

Index: UNIQUE `(team_account_id, category_id)`; index `(category_id)`.

Only the listed categories count as team categories; subcategories are not included automatically. Admins choose them explicitly, as the spec's edge case requires.

---

## 3. `team_account_posts` (new): *Team post authorship*

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | bigint | PK | |
| `post_id` | integer | NOT NULL, UNIQUE, FK → `posts.id` ON DELETE CASCADE | |
| `team_account_id` | bigint | NULL, FK → `team_accounts.id` ON DELETE SET NULL | Kept after revert for history |
| `team_user_id` | integer | NOT NULL | Denormalized author at publish time (for history after revert) |
| `writer_id` | integer | NULL, FK → `users.id` ON DELETE SET NULL | FR-019 |
| `approved_by_id` | integer | NULL, FK → `users.id` ON DELETE SET NULL | Set when it came from the review queue (FR-027) |
| `created_at` | timestamp | NOT NULL | |

Indexes: UNIQUE `(post_id)`; `(team_account_id, created_at DESC)` for the Team tab's "recent team posts"; `(writer_id)`.

Written in the same transaction as post creation, through a `PostCreator` `after_create` hook receiving `opts[:team_writer]`. For queued posts it is written in `ReviewableQueuedPost#perform_approve_post`.

---

## 4. `team_account_post_revisions` (new): *Team revision attribution*

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | bigint | PK | |
| `post_id` | integer | NOT NULL, FK → `posts.id` ON DELETE CASCADE | |
| `revision_number` | integer | NOT NULL | Equals `post_revisions.number` |
| `editor_id` | integer | NULL, FK → `users.id` ON DELETE SET NULL | Real editor (FR-023) |
| `created_at` | timestamp | NOT NULL | |

Index: UNIQUE `(post_id, revision_number)`.

**Real editor of a post's current version**: the `editor_id` of the row with `revision_number = post.version`, else (version 1) `team_account_posts.writer_id`, else `post.last_editor_id`. `PostRevisor#edited_by_another_user?` compares this to `team_editor` (R7). If an `update_revision` collapses a revision to empty and destroys it, the matching row is deleted too.

---

## 5. `user_auth_tokens.switched_by_user_id` (new column): *Switched session*

| Column | Type | Constraints |
|---|---|---|
| `switched_by_user_id` | integer | NULL, FK → `users.id` ON DELETE CASCADE |

Partial index: `(switched_by_user_id) WHERE switched_by_user_id IS NOT NULL`.

- Set only by `log_on_user(team_user, team_switch: manager)`.
- `UserAuthToken#switched_by` (belongs_to). The admin session list (`/u/:username/preferences/security` and the admin user page) shows "Signed in by @manager via Switch" (US6-6).
- **Per-request invariant** (R10): if it is set, the manager must currently be an owner of the team group, not suspended, and must meet the staff/second-factor rule for staff team accounts. Otherwise the token is destroyed and `current_user` is `nil`.

The switched-back flow relies on the existing `anonymous_mode_sessions` row whose `master_user_id` is the manager. The exchange code is generalized so that `master_user` can be either the anonymous-mode master or the switching manager; `switched_by_user_id` tells them apart.

## 6. `user_api_keys.switched_by_user_id` (new column): *Switched app connection*

| Column | Type | Constraints |
|---|---|---|
| `switched_by_user_id` | integer | NULL, FK → `users.id` ON DELETE CASCADE |

Partial index as above. Same per-request invariant. Revoked (`revoked_at = now`) by `TeamAccounts::RevokeAccess`.

---

## 7. `ReviewableQueuedPost`: *Queued team post* (no schema change)

Payload additions (JSON):
- `team_account_id`: integer
- `team_writer_id`: integer

Field use:
- `target_created_by_id` is the team user, because the post is created as the team on approval.
- `reviewable_by_group_id` is the team group, with visibility narrowed to owners of that group (R9).
- `reviewable_by_moderator` stays `true`, so staff can act.

Rules:
- `perform_approve_post` refuses if `performed_by.id == payload["team_writer_id"]`, raising `Discourse::InvalidAccess` with `reviewables.team_account.cannot_approve_own`.
- On approval, creates the post as the team user and inserts `team_account_posts(writer_id: payload team_writer_id, approved_by_id: performed_by)`. Approval does not depend on the writer still being on the team (edge case).
- On rejection, notifies the writer (`payload team_writer_id`), not `target_created_by`.

---

## 8. `user_histories`: audit (new action enum values)

`UserHistory.actions` additions, appended at the next free integers:
- `team_account_convert`: `target_user_id` = team user, `details` = group name and category ids
- `team_account_revert`: `target_user_id` = team user
- `team_account_review_changed`: `previous_value`/`new_value` hold the setting
- `team_account_categories_changed`: `previous_value`/`new_value` hold the category ids

Added to `UserHistory.staff_actions`.

---

## 9. Serialized views (derived, not stored)

| Serializer | Field | Visible to |
|---|---|---|
| `CurrentUserSerializer` | `team_accounts: [{id, user_id, username, avatar_template, role, category_ids, review_before_publish, unread_notifications}]` | The current user (only teams they belong to). Omitted when the feature is disabled. |
| `CurrentUserSerializer` | `switched_from: {id, username, avatar_template}` | Present only when the session token has `switched_by_user_id` |
| `PostSerializer` | `team_writer: {id, username, avatar_template}` | Staff, or writer/manager of that team (FR-038) |
| `PostSerializer` | `can_edit_as_team: team_account_id` | Writer/manager, per R6 predicate |
| `WebHookPostSerializer` | `team_writer: {id, username}` | Webhook payloads (FR-040) |
| `ReviewableQueuedPostSerializer` | `team_writer` | Reviewers who can see the reviewable (managers/staff) |
| `UserAuthTokenSerializer` | `switched_by: {id, username}` | The token owner (team session list) and admins |
| `TeamAccountSerializer` | see [contracts/team-accounts-api.md](./contracts/team-accounts-api.md) | Writers, managers and staff |

Explicitly **not** carrying attribution:
- `PostRevisionSerializer`
- `SearchPostSerializer` / `GroupedSearchResultSerializer`
- RSS/Atom feeds
- `UserActionSerializer`
- User export (`Jobs::ExportUserArchive`)
- `PostSerializer` for any viewer who fails the visibility check

SC-008 is verified across these surfaces.
