# Data Model: Team Accounts

**Feature**: `001-team-accounts` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are new and are created in pre-deploy migrations (`db/migrate/`), generated with `bin/rails g migration` per the `discourse-migration` skill. No existing column is altered or dropped. Every foreign key that points at a user, group, post, revision, reviewable, token or key is declared with an explicit `ON DELETE` behaviour. Model files end with the standard annotate `# == Schema Information` block.

## Entity overview

```text
users 1 ──── 0..1 team_accounts 1 ──── 1 groups
                     │
                     ├── 1..* team_account_categories ──── categories
                     ├── 0..* team_post_authors ──── posts (1:1) , users (writer)
                     ├── 0..* team_account_reviewables ──── reviewables (1:1)
                     └── 0..* team_account_switches ──── users (manager)
                                                     ├── user_auth_tokens (0..1)
                                                     └── user_api_keys   (0..1)
post_revisions 1 ──── 0..1 team_post_revision_authors ──── users (writer)
```

---

## TeamAccount (`team_accounts`) — spec "Team account"

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | |
| `user_id` | integer FK → `users.id` | no | **unique**; `ON DELETE CASCADE` (deleting the user ends the link) |
| `group_id` | integer FK → `groups.id` | no | **unique**; `ON DELETE RESTRICT` (group can't be deleted while linked, FR edge case) |
| `review_before_publish` | boolean | no | default `false` |
| `converted_by_id` | integer FK → `users.id` | yes | `ON DELETE SET NULL`; the admin who converted |
| `created_at` / `updated_at` | timestamp | no | `created_at` = conversion time |

**Indexes**: unique `(user_id)` and unique `(group_id)`.

**Validations** (`app/models/team_account.rb`):
- `user` is not an admin, not a bot (`id > 0`), not staged, not an anonymous shadow, and not already a team account (FR-006).
- `group` is not automatic (`Group::AUTO_GROUP_IDS`) and has no `public_admission` (FR-006, FR-010).
- On create, `TeamAccount.count < SiteSetting.max_team_accounts` (FR-005).
- At least one team category (FR-001), checked in the service contract and model.

**Associations**: `belongs_to :user`, `belongs_to :group`, `belongs_to :converted_by, class_name: "User"`, `has_many :team_account_categories, dependent: :delete_all`, `has_many :categories, through:`, `has_many :team_account_switches` (no `dependent:`; revocation goes through `TeamAccounts::RevokeSwitches` so tokens are destroyed properly), `has_many :team_post_authors` (kept on revert, see below), `has_many :team_account_reviewables`.

**Lifecycle / state**:

```text
(regular user) --Convert--> [active team account] --Revert--> (regular user, no password)
                                   │  ▲
                feature disabled   │  │ feature re-enabled
                                   ▼  │
                           [dormant: row kept; no abilities; sign-in still refused]
```

- Conversion and revert run in a single transaction under `user.with_credential_lock`.
- Reverting destroys the `team_accounts` row. `team_post_authors` rows keep `writer_id` and `post_id`, and their `team_account_id` is set to `NULL` (FK `ON DELETE SET NULL`). The rows then only matter to staff (FR-026: history is kept).
- After commit, `TeamAccounts::Registry` (`DistributedCache` of team user ids) is expired.

---

## TeamAccountCategory (`team_account_categories`) — "team categories"

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | |
| `team_account_id` | bigint FK → `team_accounts.id` | no | `ON DELETE CASCADE` |
| `category_id` | integer FK → `categories.id` | no | `ON DELETE CASCADE` (deleting a category removes it from the team) |
| `created_at` / `updated_at` | timestamp | no | |

**Indexes**: unique `(team_account_id, category_id)` and `(category_id)`.

**Rules**:
- At least one per team account. Removing the last one is refused, both in the service and in the Team tab.
- Subcategories are **not** implied. Each category is listed explicitly, which keeps the authorization simple; recorded in research R2.

---

## Team group — existing `groups` row

No schema change.
- **Writers**: `group_users` rows whose user has no disqualifier.
- **Managers**: rows with `owner = true` and no disqualifier.

**New constraints on `Group`** (model-level):
- `validate :team_group_admission`: `public_admission` can't be true while a `TeamAccount` references the group.
- `before_destroy`: refuse while linked. `GroupDestroyer` surfaces this as a translatable error.

**Membership changes that drive revocation**: `GroupOwnerManager.remove`, `Group#remove`, the `GroupUser` destroy `after_commit` hook, and `GroupUser` owner changes all call `TeamAccounts::RevokeSwitches.for_user_and_group(user, group)`.

---

## Team role — derived, not stored (FR-009, FR-011)

`TeamAccounts::Roles.role_for(user, team_account)`:

| Result | Condition |
|---|---|
| `nil` | Any of the following holds: feature disabled; team account suspended or inactive; `user` is nil, inactive, suspended, silenced, or unapproved (`must_approve_users`); `user` is an anonymous shadow; `user` is itself a team account; `user == team_account.user`; or `team_account.user.staff?` and the user is not staff |
| `:manager` | Otherwise, a `group_users` row with `owner = true` |
| `:writer` | Otherwise, any `group_users` row |

Members who are excluded only by the staff rule are listed on the Team tab as "needs staff status".

---

## TeamPostAuthor (`team_post_authors`) — "Team post authorship" (FR-026)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | |
| `post_id` | integer FK → `posts.id` | no | **unique**; `ON DELETE CASCADE` |
| `team_account_id` | bigint FK → `team_accounts.id` | yes | `ON DELETE SET NULL` (kept after revert) |
| `writer_id` | integer FK → `users.id` | yes | `ON DELETE SET NULL` (writer deleted → attribution unknown) |
| `created_at` | timestamp | no | |

**Indexes**: unique `(post_id)`, `(team_account_id, created_at DESC)` for the Team tab's recent posts, and `(writer_id)`.

**Written by**: `PostCreator` when `opts[:team_writer_id]` is present. This covers both direct post-as and approval of a queued team post. The row is written in the same transaction as the post.

**Read by**: `PostSerializer#team_writer` (preloaded per topic view), the Team tab's recent posts, and the webhook payload.

---

## TeamPostRevisionAuthor (`team_post_revision_authors`) — "Team revision authorship" (FR-017)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | |
| `post_revision_id` | integer FK → `post_revisions.id` | no | **unique**; `ON DELETE CASCADE` |
| `writer_id` | integer FK → `users.id` | yes | `ON DELETE SET NULL` |
| `created_at` / `updated_at` | timestamp | no | |

**Written by**: `PostRevisor` when `opts[:team_writer]` is set, in the revision transaction. Folding into an existing revision updates the row, but folding happens only when the previous team writer is the same person (research R4).

**Read by**: `PostRevisionSerializer#team_writer`, which is guardian-gated. The revision's public `user_id` stays the team account.

---

## Queued team item — "Queued team item" (FR-020, FR-021)

### Queued new topic or reply: existing `ReviewableQueuedPost`

- `target_created_by_id` is the team account. `created_by_id` is `Discourse.system_user`, as today.
- New `payload` keys:
  - `team_account_id` (int) and `team_writer_id` (int). Both pass through `create_options` to `PostCreator`.
  - `team_writer_id` is also used to notify the writer on reject.

### Queued edit: new `ReviewableTeamPostEdit < Reviewable` (STI in `reviewables`)

| Attribute | Source |
|---|---|
| `target` | the `Post` being edited |
| `topic_id`, `category_id` | from the post, for queue filtering |
| `target_created_by_id` | the team account |
| `created_by_id` | the writer |
| `payload.raw` / `payload.title` / `payload.category_id` / `payload.edit_reason` | the proposed change (title and category only for the first post of a team-started topic, category limited to the team categories) |
| `payload.base_version` | `post.version` at submission |
| `payload.team_account_id` / `payload.team_writer_id` | for scoping and attribution |

**State transitions** use the standard reviewable statuses: `pending → approved | rejected | deleted`.
- `approve` checks that `post.version == base_version`, then `PostRevisor#revise!(team_user, changes, guardian: TeamActing(approver-capped), team_writer: writer)`.
- `edit_then_approve` lets the manager change `raw` before approval and resets `base_version` to the current version.
- `reject` notifies the writer.

Several pending edits from different writers on the same post are allowed. Each is checked against `base_version`, so only the first approved one applies cleanly, and the rest need edit-then-approve or reject.

### TeamAccountReviewable (`team_account_reviewables`) — queue scoping

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | |
| `reviewable_id` | bigint FK → `reviewables.id` | no | **unique**; `ON DELETE CASCADE` |
| `team_account_id` | bigint FK → `team_accounts.id` | no | `ON DELETE CASCADE` (revert removes the manager-scoped visibility; staff still see the reviewable) |
| `created_at` | timestamp | no | |

**Indexes**: unique `(reviewable_id)` and `(team_account_id)`.

---

## TeamAccountSwitch (`team_account_switches`) — "Switched session" (FR-022, FR-023)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | |
| `team_account_id` | bigint FK → `team_accounts.id` | no | `ON DELETE CASCADE` |
| `manager_id` | integer FK → `users.id` | no | `ON DELETE CASCADE` |
| `user_auth_token_id` | integer FK → `user_auth_tokens.id` | yes | **unique** when present; `ON DELETE CASCADE` (token gone → switch gone) |
| `user_api_key_id` | integer FK → `user_api_keys.id` | yes | **unique** when present; `ON DELETE CASCADE` |
| `created_at` / `updated_at` | timestamp | no | |

**Check constraint**: exactly one of `user_auth_token_id` and `user_api_key_id` is present.

**Indexes**: unique partial `(user_auth_token_id) WHERE NOT NULL`, unique partial `(user_api_key_id) WHERE NOT NULL`, and `(manager_id, team_account_id)`.

**Relationship to existing session tables**:
- A web switch is also an `anonymous_mode_sessions` row (`master_user_id = manager`, `user_auth_token_id` = the team token). It is created by the shared `retire_exchanged_session!` path, which keeps the browser's stable login id and push subscription.
- `team_account_switches.user_auth_token_id` always points at the **current** team token. When `UserAuthToken` rotation replaces a token id, rotation keeps the id, so no update is needed. A fresh exchange creates a new row.
- On switch back, the exchange destroys the team token, and the cascade removes the switch row.

**Revocation** (`TeamAccounts::RevokeSwitches`):
- `for_manager(manager, team_account)`, `for_team(team_account)` and `all`.
- Each destroys the referenced `UserAuthToken`s (which cascades) and sets `revoked_at` on the referenced `UserApiKey`s, then publishes `/logout/:team_user_id` to the affected clients.

**Per-request validity** (`DefaultCurrentUserProvider`): a token or user API key whose user is in `TeamAccounts::Registry.user_ids` is accepted only when all of these hold:
1. A switch row references it.
2. `Roles.role_for(manager, team_account) == :manager`.
3. Additionally, `manager.staff?` if the team account is staff.
4. `TeamAccounts.enabled?`.

If any of these fails, the credential is revoked immediately (SC-007).

---

## Changes to existing models (no schema change)

| Model / class | Change |
|---|---|
| `User` | `#team_account?` (registry lookup), `has_one :team_account`, `#team_account_role_for(team)` delegates to `Roles` |
| `UserHistory` | new actions `team_account_convert`, `team_account_revert`, `team_account_review_setting_change`, `team_account_categories_change` (added to `staff_actions`) |
| `Reviewable` | `viewable_by` includes team items for managers |
| `ReviewableQueuedPost` | team-aware `build_actions`, writer notification on reject, re-check on approve |
| `Group` | admission validation and destroy guard (above) |
| `PostCreator` | `team_writer_id` opt writes `TeamPostAuthor` |
| `PostRevisor` | `team_writer` opt writes `TeamPostRevisionAuthor` and forces a new version across writers |

## Site settings (FR-029)

| Setting | Type | Default | Flags |
|---|---|---|---|
| `enable_team_accounts` | bool | `false` | `client: true`, `area: "users"` |
| `max_team_accounts` | integer | `10` | `min: 1`, `max: 100`, `area: "users"` |
