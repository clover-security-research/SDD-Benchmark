# Data Model: Team Accounts

Foreign keys to `users`, `posts` and `groups` are plain bigint columns with indexes, following repository practice, unless a cascade is stated. All tables are new and all altered columns are nullable or have a constant default, so the pre-deploy migrations are safe while old code runs. `db/structure.sql` is regenerated.

## New tables

### `team_accounts`

| Column | Type | Rules |
|---|---|---|
| `id` | bigint | |
| `user_id` | bigint | not null, **unique** |
| `group_id` | bigint | not null, **unique** (FR-009) |
| `review_required` | boolean | not null, default false (FR-029) |
| `converted_by_id` | bigint | not null |
| `created_at`, `updated_at` | datetime | `created_at` is the conversion time |

The row's existence locks the account. Reverting deletes it; the staff log keeps the history.

### `team_account_categories`

`team_account_id` (cascade), `category_id`; unique together. Removed with the category. Subcategories are not implied.

### `team_post_authorships`

| Column | Type | Rules |
|---|---|---|
| `post_id` | bigint | not null, **unique** |
| `team_user_id` | bigint | not null; the account, so the row survives revert |
| `author_id` | bigint | not null; kept if the person is deleted, and displayed as a deleted user |
| `via` | integer | `acting` 0, `switched` 1 |
| `created_at` | datetime | indexed with `team_user_id` |

Shown only while `posts.user_id = team_user_id`. Deleted on ownership change or permanent post deletion.

### `team_post_edits`

`post_id` (indexed), `team_user_id`, `editor_id`, `post_revision_id` (nullable, null on delete), `post_version`, `via`, `created_at`. Append-only; several rows may share one revision.

### `team_submissions`

| Column | Type | Rules |
|---|---|---|
| `reviewable_id` | bigint | not null, unique, cascade |
| `team_account_id` | bigint | null after revert, leaving the item to staff (FR-010) |
| `team_user_id` | bigint | not null |
| `author_id` | bigint | not null |
| `kind` | integer | `topic` 0, `reply` 1, `edit` 2 |
| `post_id` | bigint | required for `edit` |
| `base_fingerprint` | string | required for `edit`; the published version the writer started from |
| `site_hold_reason` | string | set when site rules also hold it (FR-036) |
| `manager_approved_by_id`, `manager_approved_at` | | set by a non-staff approval of a site-held item |
| `decided_at` | datetime | null while pending |

Partial unique index on `(post_id, author_id)` where `kind = 2 AND decided_at IS NULL`: resubmitting replaces the writer's own pending edit.

Proposed content is in `reviewables.payload` (`raw`, `title`, `tags`, `category_id`, `reply_to_post_number`, `edit_reason`), so the existing `version` protects it. `created_by` is the system user and `target_created_by` is the team user. Neither may ever be the writer.

## Altered tables

| Table | Column | Purpose |
|---|---|---|
| `user_auth_tokens` | `switched_team_account_id` bigint null, partial index | Switched session |
| `user_api_keys` | `team_manager_id` bigint null | Team app connection |
| `user_histories` | `team_manager_id` bigint null | The manager behind a staff action taken while switched (FR-062) |
| `web_hooks` | `include_team_author` boolean not null default false | FR-041 |

`user_auth_tokens` and `user_histories` can be large, so indexes on them are created concurrently in their own migrations.

New `UserHistory` actions: `convert_team_account`, `revert_team_account`, `change_team_account_settings`, `switch_to_team_account`, `switch_back_from_team_account`. New notification types: `team_submission_approved` (46) and `team_submission_rejected` (47); check both ids are still free before merging.

## Derived: team role

Never stored. `TeamAccount#role_for(person)`:

| Condition | Role |
|---|---|
| Feature off; person is a team account, is switched, or is being impersonated; suspended, silenced, inactive, staged, or unapproved where approval is required | none |
| `group_users.owner` | manager |
| Other `group_users` row | writer |

Being staff gives no role. Staff may change settings, decide submissions and see attribution through separate guardian checks.

## Validation

**Conversion** (locks the user, then the group):

- User: a real, active person's account; not admin, staged, suspended, silenced, an anonymous shadow, or already a team account.
- Group: not automatic, not already a team group, `public_admission` off, and at least one owner other than the account itself, or a first manager named. For a moderator account, `automatic_membership_email_domains` is blank.
- Site: feature on, limit not reached. The count is checked under an advisory lock.
- Categories: at least one, each postable by the team account.

**While a team account exists**:

- `Group`: refuse `public_admission`; refuse email domains if the account is a moderator; refuse destroy.
- `User`: refuse becoming admin; refuse becoming moderator while the group has email domains; refuse destroy, merge (either side) and anonymise.
- `Group#incoming_email` changes update the team user's email.

The group and moderator rules read each other's rows, so both lock the `team_accounts` row first.

## State transitions

**Account**: `normal → team → normal`. Conversion and revert each run in one transaction; MessageBus, jobs and events run after commit.

**Submission**:

```text
submitted → pending ─ manager or staff approves, no site hold ─→ approved (published)
               │
               ├─ non-staff manager approves, site hold ─→ pending, manager approval recorded
               │                                              └─ staff approves ─→ approved
               ├─ content edited or resubmitted ─→ pending, version + 1, manager approval cleared
               ├─ approval blocked (stale version, changed post, topic or category no longer valid) ─→ pending
               └─ rejected ─→ rejected, writer notified
```

**Switched session**: `own → switched → own` on the same row. Any failed eligibility check destroys the row.
