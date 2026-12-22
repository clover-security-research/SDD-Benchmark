# Data Model: Team Accounts

**Feature**: `001-team-accounts` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new tables use `bigint` primary keys and `timestamps` unless stated. Write migrations with `.skills/discourse-migration` (regular migrations for tables and columns; no column drops).

## New tables

### `team_accounts` — model `TeamAccount` (spec entity "Team account")

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | bigint | PK | |
| `user_id` | integer | NOT NULL, **unique**, FK → `users` (ON DELETE RESTRICT) | The converted account (FR-008) |
| `group_id` | integer | NOT NULL, **unique**, FK → `groups` (ON DELETE RESTRICT) | The team group (FR-008) |
| `review_before_publish` | boolean | NOT NULL, default `false` | FR-027 |
| `converted_by_id` | integer | NOT NULL, FK → `users` | Admin who converted (FR-010) |
| `converted_at` | datetime | NOT NULL | |
| `created_at` / `updated_at` | datetime | NOT NULL | |

Associations: `belongs_to :user`, `belongs_to :group`, `belongs_to :converted_by, class_name: "User"`, `has_many :team_account_categories, dependent: :delete_all`, `has_many :categories, through: :team_account_categories`.

Domain methods (each does a live query; no cached roles, FR-011):

- `role_for(user)` → `:manager` (group owner) | `:writer` (group member) | `nil`. Always `nil` when `user.id == user_id` or the user is itself a team account (FR-016).
- `manager?(user)`, `member?(user)`
- `team_category?(category_or_id)`
- `self.for_member(user)` → scope of team accounts whose group contains the user
- `self.managed_by(user)` → scope where the user is a group owner

Validations:

- `user` is not an admin, not a bot or system user (`id > 0`), not already a team account, and not a member or owner of `group` or of any other team group (FR-004, FR-016).
- `group` is not automatic, `public_admission == false` (FR-014), and has no other team account.
- If `user.moderator?`: `group.allow_membership_requests == false` and `group.automatic_membership_email_domains.blank?` (FR-015).
- Count of `TeamAccount` < `SiteSetting.max_team_accounts` on create (FR-002).
- At least one category (validated in the service; FR-003, Assumption "Team categories required").

### `team_account_categories` — model `TeamAccountCategory`

| Column | Type | Constraints |
|---|---|---|
| `id` | bigint | PK |
| `team_account_id` | bigint | NOT NULL, FK → `team_accounts` ON DELETE CASCADE |
| `category_id` | integer | NOT NULL, FK → `categories` ON DELETE CASCADE |
| timestamps | | |

Unique index `(team_account_id, category_id)`; index on `category_id`.

Subcategories are **not** included implicitly. Only listed categories count.

### `team_post_attributions` — model `TeamPostAttribution` (spec entity "Team post attribution")

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `post_id` | integer | PK, FK → `posts` ON DELETE CASCADE | One per team post |
| `team_account_id` | bigint | NULL, FK → `team_accounts` ON DELETE SET NULL | NULL after revert |
| `team_user_id` | integer | NOT NULL | Copy of the team account's user id; kept after revert (FR-009) |
| `actor_id` | integer | NOT NULL, FK → `users` | Writer or manager who wrote it (FR-020) |
| `approved_by_id` | integer | NULL, FK → `users` | Set when published from review (FR-028) |
| `created_at` | datetime | NOT NULL | |

Indexes: `(team_user_id, created_at DESC)` for "recent team posts" on the Team tab, and `actor_id`.

### `team_revision_attributions` — model `TeamRevisionAttribution` (spec entity "Team revision attribution")

| Column | Type | Constraints |
|---|---|---|
| `post_revision_id` | integer | PK, FK → `post_revisions` ON DELETE CASCADE |
| `post_id` | integer | NOT NULL (index) |
| `team_account_id` | bigint | NULL, FK → `team_accounts` ON DELETE SET NULL |
| `team_user_id` | integer | NOT NULL |
| `actor_id` | integer | NOT NULL, FK → `users` |
| `approved_by_id` | integer | NULL, FK → `users` |
| `created_at` | datetime | NOT NULL |

### `team_account_reviewables` — model `TeamAccountReviewable` (scoping for spec entity "Held team post / edit")

| Column | Type | Constraints |
|---|---|---|
| `reviewable_id` | bigint | PK, FK → `reviewables` ON DELETE CASCADE |
| `team_account_id` | bigint | NOT NULL, FK → `team_accounts` ON DELETE CASCADE |
| `actor_id` | integer | NOT NULL, FK → `users` |

Index on `team_account_id`. When a team is reverted, pending team reviewables are rejected by `TeamAccount::Revert` before the row is removed.

## Changed tables

| Table | Change | Purpose |
|---|---|---|
| `user_auth_tokens` | add `switched_by_user_id integer NULL` (FK → users ON DELETE CASCADE) plus a partial index `(user_id, switched_by_user_id) WHERE switched_by_user_id IS NOT NULL` | Spec entity "Switched session" (FR-030); targeted revocation (FR-032) |
| `anonymous_mode_sessions` | add `team_account_id bigint NULL` (FK → team_accounts ON DELETE CASCADE) | Marks an exchange pointer as a team switch so switch-back returns to the manager (R-05) |
| `user_api_keys` | add `created_by_user_id integer NULL` (FK → users ON DELETE CASCADE) plus a partial index `(user_id, created_by_user_id) WHERE created_by_user_id IS NOT NULL` | Spec entity "Team app connection" (FR-034) |

No changes to `users`, `posts`, `post_revisions`, `groups` or `notifications`.

## Reviewable types

| Type | Base | `target` | `target_created_by` | Payload |
|---|---|---|---|---|
| `ReviewableTeamPost` | `Reviewable` (reuses `ReviewableQueuedPost` payload keys) | none (topic for replies via `topic_id`) | team account user | `raw`, `title?`, `tags?`, `reply_to_post_number?`, `category_id?` (new topic), `team_account_id`, `actor_id` |
| `ReviewableTeamEdit` | `Reviewable` | the post | team account user | `raw`, `title?`, `category_id?`, `tags?`, `base_version`, `edit_reason?`, `team_account_id`, `actor_id` |

Actions: `approve_post` / `approve_edit`, `reject_post` / `reject_edit`. There is no `delete_user`, `suspend` or similar user-level action on these types.

State transitions (both types):

```text
pending ──approve (manager of team | staff)──▶ approved   → publish/revise as team account, write attribution (actor, approved_by)
   │
   ├──reject (manager of team | staff)───────▶ rejected   → Notification :team_post_rejected to actor
   │
   └──team reverted / post deleted───────────▶ rejected (system)
ReviewableTeamEdit approve where post.version != base_version → stays pending, error "post changed since submission"
```

## Enumerations

- `Notification.types`: add `team_post_rejected` and `team_post_approved` (next free ids; the approved notice is sent to the actor's own account).
- `UserHistory.actions`: add `convert_to_team_account`, `revert_team_account`, `change_team_review_setting`, `change_team_categories`, `switch_to_team_account`.
- `UserApiKeyScope::SCOPES`: add `team_accounts` (matches `posts#create`, `posts#update` and `team_accounts#source|notifications|mark_read|totals`).
- `SecondFactor::Actions::SwitchToTeamAccount`.

## Site settings (`config/site_settings.yml`, area `users`)

| Setting | Type | Default | Client | Notes |
|---|---|---|---|---|
| `enable_team_accounts` | bool | `false` | true | FR-001 |
| `max_team_accounts` | integer | `10` | false | min 1, max 1000 (FR-002) |

## Derived / serialized shapes

- `CurrentUserSerializer#team_accounts` (included when the feature is enabled and the user belongs to at least one team): an array of `{ id, role, review_before_publish, category_ids, group: {id, name}, user: {id, username, name, avatar_template, moderator} }`.
- `CurrentUserSerializer#switched_from` (switched sessions only): `{ id, username, avatar_template }`.
- `PostSerializer#team_actor` (gated; see [contracts/http-api.md](./contracts/http-api.md#attribution-on-existing-payloads)) and `PostSerializer#can_edit_as_team` (boolean, gated the same way).
- `UserAuthTokenSerializer#switched_by` (`{ username }`) on the team account's session list.
- `BasicGroupSerializer#team_account_id`, included only for team members and staff.

## Lifecycle summary

```text
regular user ──Convert (admin)──▶ team account ──Revert (admin)──▶ regular user (no password, no sign-in method)
                │                                  │
                ├─ password, 2FA, passkeys,        ├─ team_accounts row deleted (categories cascade)
                │  associated accounts removed     ├─ attributions kept (team_account_id → NULL)
                ├─ all tokens, API keys, MCP       ├─ switched tokens + manager-created API keys revoked
                │  authorizations revoked          ├─ pending team reviewables rejected
                ├─ email → team-<id>-<hex>@        └─ StaffActionLogger :revert_team_account
                │  team-accounts.invalid
                ├─ email notifications off
                └─ StaffActionLogger :convert_to_team_account
```

The placeholder email uses the reserved `.invalid` TLD (RFC 2606), so it can never deliver or match inbound mail (FR-006, FR-038, spec deviation 8). The domain is skipped by `EmailValidator`'s blocklist checks through `skip_email_validation`.
