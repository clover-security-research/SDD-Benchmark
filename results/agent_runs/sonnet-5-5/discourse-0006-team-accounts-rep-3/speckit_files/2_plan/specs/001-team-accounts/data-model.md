# Data Model: Team Accounts

Migrations follow `.skills/discourse-migration`. Foreign keys are indexed and `NOT NULL` where noted.

## TeamAccount (`team_accounts`)
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| user_id | bigint, unique, NOT NULL | The converted account (FR-005: one team group per account) |
| group_id | bigint, unique, NOT NULL | The team group (FR-005: a group backs at most one team) |
| review_before_publish | boolean, default false, NOT NULL | FR-021 |
| converted_by_id | bigint, NOT NULL | Admin who converted |
| converted_at | datetime, NOT NULL | |
| created_at, updated_at | datetime | |

- **Validations**: user is not admin, not already a team, not anonymous, not a bot; group is not automatic (`everyone`, `staff` and so on); site count ≤ `max_team_accounts`; D1 group-setting safeguards when the user is staff.
- **Relationships**: `belongs_to :user, :group`; `has_many :team_account_categories`, `:team_post_authors`, `:team_account_sessions`.
- **Roles (derived, never stored)**: writer = member of `group`; manager = owner of `group` (wins when both). The suspended or silenced actor check is in the Guardian.
- **Deletion**: blocked for `Group` and `User` destroy while the row exists (`before_destroy` guards).

## TeamAccountCategory (`team_account_categories`)
`team_account_id`, `category_id`; unique on both; `NOT NULL`. Team categories apply to the category itself (subcategories are not inherited, an explicit choice in the form).

## TeamPostAuthor (`team_post_authors`)
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| post_id | bigint, NOT NULL, indexed | Team post |
| team_account_id | bigint, NOT NULL | |
| writer_id | bigint, NOT NULL | Real author; kept after the writer is removed (US5-7) |
| post_revision_id | bigint, nullable | Set when the row records an edit; NULL means original authorship (FR-020) |
| created_at | datetime | |

Index `(post_id, post_revision_id)`. Never exposed except under `can_see_team_post_author?` (FR-033).

## TeamAccountSession (`team_account_sessions`)
`id`, `user_auth_token_id` (unique, NOT NULL, `ON DELETE CASCADE`), `team_account_id`, `manager_id`, `user_api_key_id` (nullable; app connections created via a switch), `created_at`. Used for the Sessions list ("signed in by X via Switch", FR-028) and for ending sessions (FR-029).

## ReviewableTeamPost (STI on `reviewables`)
- `type = "ReviewableTeamPost"`, `target` = Post (for edits) or nil for a new post.
- `target_created_by_id` = real writer; `reviewable_by_group_id` = the team group; `category_id` of the topic.
- `payload` JSON: `kind` (`post` or `edit`), `team_account_id`, `raw`, `topic_id`, `reply_to_post_number`, `post_options` (for `post`); `raw`, `edit_reason` (for `edit`).
- **State transitions**: `pending` → `approved` (publishes as the team at approval time) or `rejected` (never published, writer informed); `pending` → `ignored` is not offered. Approval on a closed or deleted topic fails and the item stays `pending` with an error.
- **Visibility**: team managers and staff only (FR-022).

## Changes to existing models
- `User`: `team_account` association, helpers `team_account?`, `team_writer_of?(team)`, `team_manager_of?(team)`.
- `Group`: `has_one :team_account`, with destroy guard and D1 validation.
- `UserHistory` / `StaffActionLogger`: new action types (see research R10).
- No change to `posts`: the author is the team `user_id`; the writer is in `team_post_authors`.
