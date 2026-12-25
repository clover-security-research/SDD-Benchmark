# Data Model: Team Accounts

All tables additive (see `discourse-migration` skill). Naming is provisional pending implementation.

## `team_accounts`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| user_id | bigint NOT NULL | the team account; **unique** index; FK to `users` (restrict) |
| group_id | bigint NOT NULL | the team group; **unique** index (FR-006); FK to `groups` (restrict, FR-012) |
| category_ids | integer[] NOT NULL default `{}` | team categories; GIN index for "which teams cover category X" |
| review_before_publish | boolean NOT NULL default false | |
| converted_by_id | bigint NOT NULL | admin who converted |
| original_email | — | **not stored** (credentials/email intentionally discarded) |
| created_at / updated_at | timestamps | |

Validations: user not admin, not already a team, group not `automatic`, group not `public_admission`, team count ≤ `max_team_accounts`, categories exist, email replacement not already used by another user (FR spec edge case).
Model: `belongs_to :user`, `belongs_to :group`; `User has_one :team_account`; `Group has_one :team_account`.

Derived roles (never stored): writer = `group_users` member (excluding the team user itself); manager = `group_users.owner = true` (same exclusion).

State: `ordinary → team → ordinary` (revert deletes the row; user keeps no password).

## `team_post_attributions`

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| post_id | bigint NOT NULL | index |
| post_revision_id | bigint NULL | set when the edit created a revision |
| team_account_id | bigint NOT NULL | |
| user_id | bigint NOT NULL | real writer/editor; FK to `users` (kept on anonymize, FR-053) |
| kind | smallint NOT NULL | 0 create, 1 edit, 2 approved |
| created_at | timestamp | |

Indexes: `(post_id, created_at)`, `(team_account_id, created_at)` for "recent team posts" and metrics. Visible only through `can_see_team_writer?`.

## `reviewables` (existing) — new type `ReviewableTeamPost`

Uses existing columns: `target` = post (edits) or null (new), `target_created_by_id` = team user, `created_by_id` = writer, `category_id`, `topic_id`, `payload` JSON (`kind`: `create|edit`, `raw`, `title`, `reply_to_post_number`, `category`, `tags`, `edit_reason`, `team_account_id`). Statuses: pending → approved | rejected | deleted.

## `user_auth_tokens` (existing) — new column

`team_user_id bigint NULL` (index): switched session; the manager is the token's `user_id`. Cleared when the manager loses the right.

## `user_api_keys` (existing) — new column

`switched_by_user_id bigint NULL` (index): app connection to the team account created through a switch.

## `web_hooks` (existing) — new column

`include_team_writer boolean NOT NULL default false`.

## `groups` (existing)

No new columns. Guard: `public_admission` cannot be true while a team account exists.

## Relationships

```
User (team) 1—1 TeamAccount 1—1 Group —* GroupUser(owner?) —1 User (writer/manager)
TeamAccount 1—* TeamPostAttribution —1 Post, —? PostRevision, —1 User(writer)
TeamAccount 1—* ReviewableTeamPost (via payload.team_account_id)
UserAuthToken(user=manager, team_user_id=team) — switched session
```
