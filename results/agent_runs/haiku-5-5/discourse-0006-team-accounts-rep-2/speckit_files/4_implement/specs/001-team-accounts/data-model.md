# Data Model: Team Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities come from the spec's Key Entities section. Where an entity reuses existing storage, the reuse is stated. No JSON:API Kit change is involved.

## Entities

### Team Account (`team_accounts`, new)

A site user converted to act for a team. Identity and history live on the existing `users` row.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | PK |
| `user_id` | integer | no | FK `users.id`, unique. The converted account. |
| `group_id` | integer | no | FK `groups.id`, unique. The team group (writers are members, managers are owners). |
| `review_before_publish` | boolean | no | default `false` |
| `created_at`, `updated_at` | timestamp | no | |

**Relationships**
- `belongs_to :user`, `belongs_to :group`
- `has_many :team_account_categories, dependent: :destroy`
- `has_many :categories, through: :team_account_categories`

**Validation rules**
- One team account per user and per group (unique indexes plus model validation with a readable error).
- The group must not already back another team account (FR-005; spec Scenario 4).
- Site-wide count must not exceed `max_team_accounts` (FR-042), checked under lock in the conversion service.
- The user must be a human account: not staff-only system users, not an anonymous shadow (`User#anonymous_shadow?`), not `Discourse.system_user`.

**State**: Two states, `converted` (row exists) and `reverted` (row deleted, user is a normal account again). There is no soft-delete. Revert is recorded in `UserHistory`, not by keeping the row.

### Team Account Category (`team_account_categories`, new)

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | PK |
| `team_account_id` | bigint | no | FK `team_accounts.id` ON DELETE CASCADE |
| `category_id` | integer | no | FK `categories.id` |
| `created_at` | timestamp | no | |

Unique `(team_account_id, category_id)`. Changes by managers and staff are recorded in `UserHistory` as part of the settings update when the set changes.

**Validation rules**
- The category must not be a restricted category the team account itself cannot see (the team account must be able to post there, or the setting is refused with a clear error). Checked through `Guardian.new(team_user).can_create_topic_on_category?`.

### Team Post Authorship (`team_post_authorships`, new)

The link between a team post and the writer who created it (FR-034).

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint | no | PK |
| `post_id` | integer | no | FK `posts.id` ON DELETE CASCADE, unique |
| `team_account_id` | bigint | no | FK `team_accounts.id` |
| `writer_user_id` | integer | no | FK `users.id`. The writer who created the post. Kept after the writer leaves the team (spec Scenario 4). |
| `created_at` | timestamp | no | |

Indexes: unique on `post_id`; index on `(team_account_id, created_at)` for the Team tab's recent posts; index on `writer_user_id` for "posts by this writer" in the audit.

**Edits**: the writer of each edit is recorded in the existing `post_revisions.user_id` (FR-017). No new edit table is needed. `posts.last_editor_id` is set to the team account for team posts (research R-14).

**Validation rules**
- `writer_user_id` must be the team's member at creation time (checked in the service; not a DB constraint, because membership can change later).

### Held Team Post (reuses `reviewables`, no new table)

A team post waiting for review is a `ReviewableQueuedPost` (`app/models/reviewable_queued_post.rb`).

| Reviewable field | Value for a held team post |
|---|---|
| `type` | `ReviewableQueuedPost` |
| `target_created_by_id` | the team account's `user_id` |
| `payload` | `raw`, topic and post options, and `team_writer_id` |
| `category_id` | the target category |
| `topic_id` | set when the post is a reply |
| `status` | `pending` until approved, rejected or otherwise decided |

**Visibility**: managers (owners of the team group) and staff see it, through the team branch of `Reviewable.list_for` (research R-8). Writers do not.

**State transitions**

```text
pending --approve_post--> approved (post created as team account; authorship recorded; status approved)
pending --reject_post-->  rejected (no post; writer notified)
pending --(review turned off)--> pending (unchanged; FR-023)
```

Only managers and staff can take the approve and reject actions.

### Switched Session (reuses `anonymous_mode_sessions` and `user_auth_tokens`)

A browser login that is currently acting as a team account on behalf of a manager (FR-024 to FR-028).

| Storage | Field | Meaning for team switching |
|---|---|---|
| `anonymous_mode_sessions` | `id` | The stable login ID (the manager's first device ID). Unchanged by switching. |
| `anonymous_mode_sessions` | `master_user_id` | The manager who started the login (FR-028). |
| `anonymous_mode_sessions` | `user_auth_token_id` | The current token (successor) for the active persona. |
| `user_auth_tokens` | `user_id` | The team account while switched, the manager when not. |
| `retired_user_auth_tokens` | row per exchanged token | Used so an old cookie can still be answered (existing behaviour). |

**State**

```text
normal (manager) --switch in--> switched (team user; master = manager)
switched --switch back--> normal (manager)
switched --manager loses ownership (checked per request)--> normal (manager)  [automatic]
switched --team setting disabled--> normal (manager)  [automatic, per request]
switched --logout / device revoke--> ended (link row removed with the token)
```

A link row with `master_user_id = user_id` means the login is not switched. It is kept, not removed, when switching back, so the device ID stays stable.

**Rules**
- Only owners of the team group can switch in (FR-024, FR-041). Writers cannot.
- Lifetime is the same as any other session (FR-027). There is no per-login remember setting; the cookie lifetime follows the site session settings for every login (research R-5a).
- Revoking the switched login from the manager's device list (`UserAuthToken.revoke_device!`, `app/models/user_auth_token.rb:183`) ends it.

### Team User API Key Link (`team_user_api_key_links`)

Needed only for DiscourseHub switching (R-12, T090). `user_api_keys` has no column that can name a master, so the link cannot live on the key. Minted by `TeamAccounts::MintSwitchKey` through `POST /user-api-key/team-switch`.

| Field | Type | Meaning |
|---|---|---|
| `id` | bigint, PK | |
| `user_api_key_id` | integer, not null, unique, FK `user_api_keys` ON DELETE CASCADE | The team-scoped key minted for the switch |
| `master_user_id` | integer, not null, no FK | The manager whose key authorised the switch (FR-028) |
| `team_account_id` | bigint, not null, no FK | The team account the key switches into |
| `created_at` | datetime, not null | |

Indexes: unique on `user_api_key_id`; index on `master_user_id`; index on `team_account_id`.

No FK on `master_user_id` or `team_account_id`, unlike the other team tables. A missing manager or team must read as a lost switch, so the key is revoked. A cascade would delete the link and leave a team key that no longer has a check.

The per-request switch check (R-5) runs on every user API key lookup and in the credential re-check. `Auth::TeamSwitch.revoke_lost_api_key!` revokes the key when the feature is off, the manager is no longer an owner, or the team is gone (FR-029, SC-005).

### Team Writer / Manager (derived, no new table)

| Role | Derived from |
|---|---|
| Writer | `group_users` row for `team_accounts.group_id`, any `owner` value |
| Manager | `group_users` row for `team_accounts.group_id` with `owner = true` |
| Staff viewer | `User#staff?` |

Derived at check time. Changes take effect on the next request (FR-009). The per-request switch check and the posting, editing and review guardians all read this directly, with no cache across requests.

### Site settings (no table)

| Setting | Type | Default | Purpose |
|---|---|---|---|
| `enable_team_accounts` | bool | `false` | Gates every entry point and the per-request switch check (FR-042). |
| `max_team_accounts` | integer | `10` | Site-wide cap on team accounts (FR-042). |

Declared in `config/site_settings.yml` with i18n descriptions in `config/locales/server.en.yml`.

### Staff action log (no table; `UserHistory`)

New action types in `app/models/user_history.rb`:

| Action | Recorded when |
|---|---|
| `convert_team_account` | Admin converts an account (FR-043) |
| `revert_team_account` | Admin reverts an account (FR-043) |
| `update_team_account_review` | Review setting changes (FR-043, FR-018) |

Category changes are recorded under the same settings action with the change summary. Switching is not logged to staff history (it is in the sessions list, FR-028).

## Relationships

```text
users 1 ──── 0..1 team_accounts (user_id)
groups 1 ─── 0..1 team_accounts (group_id)
team_accounts 1 ──< team_account_categories >── 1 categories
team_accounts 1 ──< team_post_authorships >── 1 posts      (team_account_id; post_id unique)
team_post_authorships >── 1 users (writer_user_id)
reviewables (target_created_by_id) ──> team_accounts.user_id   (held team posts, no FK)
anonymous_mode_sessions (master_user_id = manager) ──> user_auth_tokens (team user while switched)
```

## Indexes

| Table | Index | Purpose |
|---|---|---|
| `team_accounts` | unique `user_id` | One team per account; lookup on every post for "is this user a team" |
| `team_accounts` | unique `group_id` | One team per group; lookup by group for the Team tab |
| `team_account_categories` | unique `(team_account_id, category_id)` | Category picker lookup |
| `team_account_categories` | index `category_id` | Picker by category |
| `team_post_authorships` | unique `post_id` | Attribution lookup for serializers (batch-preloaded) |
| `team_post_authorships` | index `(team_account_id, created_at)` | Team tab recent posts |
| `team_post_authorships` | index `writer_user_id` | Audit and writer lookups |

Existing indexes used: `anonymous_mode_sessions` (`user_auth_token_id` unique, `master_user_id`), `group_users` (group and owner), `reviewables` (`target_created_by_id`, `status`).

## Migration notes

- One migration creates the three new tables with the indexes above (`20261223120000_create_team_accounts.rb`). Migrations must load `.skills/discourse-migration` first (`CLAUDE.md`).
- A second migration creates `team_user_api_key_links` (`20261223130000_create_team_user_api_key_links.rb`). Its only FK is `user_api_key_id`, justified above.
- No backfill. Existing accounts become team accounts only through the admin action.
- Rollback drops only the new tables. `anonymous_mode_sessions` is not altered.
- Foreign keys on `posts` use `ON DELETE CASCADE` for authorships so post deletion (hard delete) does not fail. Soft-deleted posts keep the authorship row.
