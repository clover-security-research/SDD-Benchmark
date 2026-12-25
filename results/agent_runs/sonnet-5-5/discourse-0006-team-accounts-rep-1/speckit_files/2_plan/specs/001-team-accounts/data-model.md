# Data Model: Team Accounts

## team_accounts
| Column | Type | Notes |
|---|---|---|
| id | pk | |
| user_id | bigint, not null, **unique** | the team account (FR-005) |
| group_id | bigint, not null, **unique** | team group, one team per group |
| converted_by_id | bigint, not null | admin |
| review_before_publish | boolean, default false | FR-019 |
| created_at / updated_at | timestamps | |

Validations: user not admin, not anonymous/bot/system, not already a team; group not automatic; count < `max_team_accounts`. Cannot delete group or user while a row exists (FR edge cases).

## team_account_categories
`team_account_id`, `category_id`, unique pair, index on `category_id`. Categories deleted ⇒ row removed.

## team_post_authors
`post_id` (unique), `writer_id`, `team_account_id`, `created_at`. Index on `[team_account_id, created_at]` for the Team tab's recent posts. Deleted with the post; writer deletion keeps row with anonymised reference handled by existing user destroyer.

## user_auth_tokens (altered)
`switched_by_user_id` bigint nullable, indexed. Present only on switched sessions.

## Reviewable queued post (existing)
Payload gains `team_account_id`, `writer_id`.

## Derived (not stored)
- Writer: `group_users` member of team group. Manager: `group_users.owner = true`. Staff rules unchanged.

## State transitions
Normal ⟶ **Convert** ⟶ Team ⟶ **Revert** ⟶ Normal (no password). Convert: strip credentials, replace email, kill sessions. Revert: end all switched sessions, delete `team_accounts` row (history rows kept, categories removed). Review flag toggles do not affect queued items.
