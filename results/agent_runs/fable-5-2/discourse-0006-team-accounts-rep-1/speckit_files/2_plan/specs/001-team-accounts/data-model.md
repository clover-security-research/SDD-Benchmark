# Phase 1 Data Model: Team Accounts

**Feature**: `001-team-accounts` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All migrations are generated with `bin/rails g migration …` (pre-deploy, additive only) following `.skills/discourse-migration`. No column or table is dropped or renamed.

## Overview

```text
users ──1:0..1── team_accounts ──1:1── groups
                      │
                      ├──< team_account_categories >── categories
                      │
users(writer) ──< team_post_attributions >── posts
                      │                         │
                      └── reviewables (ReviewableTeamPost / ReviewableQueuedPost)

users(manager) ──< team_account_sessions >── user_auth_tokens | user_api_keys
```

---

## New tables

### `team_accounts` (spec entity: Team account)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | |
| `user_id` | integer | no | The converted account. Unique |
| `group_id` | integer | no | The team group. Unique |
| `review_before_publish` | boolean | no | Default `false` |
| `converted_by_id` | integer | no | Admin who converted |
| `created_at`, `updated_at` | datetime | no | `created_at` is the conversion time |

- **Indexes**: unique on `user_id`; unique on `group_id` (FR-004).
- **Foreign keys**: `user_id → users`, `group_id → groups`, both without cascade. Deleting either is refused or preceded by explicit link removal (research R17).
- **Validations**:
  - user is eligible (FR-003): not admin, not system/bot, not an anonymous-mode shadow, not staged, active, not suspended, not already a team account, not the converting admin.
  - group is not automatic and backs no other team account (FR-004).
  - if the user is a moderator, the group has no open joining, email-domain or identity-provider membership (FR-006).
  - site count is below `max_team_accounts` (FR-010), checked under a mutex.
- **Lifecycle**:

```text
(normal account) ──convert──▶ team account ──revert──▶ (normal account, no credentials, inactive)
                                   │
                                   └──admin deletes/anonymises account──▶ link removed
```

### `team_account_categories` (spec entity: Team categories)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | |
| `team_account_id` | bigint | no | |
| `category_id` | integer | no | |
| `created_at` | datetime | no | |

- **Indexes**: unique on (`team_account_id`, `category_id`); index on `category_id`.
- **Foreign keys**: both with `ON DELETE CASCADE` (a deleted category drops out).
- **Validation on change** (FR-052): the person making the change must be able to see each added category as themselves. Changes are logged (FR-012).

### `team_post_attributions` (spec entity: Team post attribution)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | |
| `post_id` | integer | yes | Null only while the content is queued |
| `reviewable_id` | bigint | yes | Set when the content went through the review queue |
| `team_account_user_id` | integer | no | The account, by user id, so the record survives revert |
| `user_id` | integer | yes | The person. Null when the account was removed, or for `via = system` |
| `action` | integer | no | `1` create, `2` edit |
| `via` | integer | no | `1` posted as team, `2` switched session, `3` app connection, `4` admin impersonation, `5` system |
| `post_version` | integer | yes | `posts.version` after the change |
| `post_revision_number` | integer | yes | Public revision number, null for grace-period edits |
| `created_at` | datetime | no | When it was written (submission time for queued content) |

- **Indexes**: (`post_id`, `created_at`); `user_id`; (`team_account_user_id`, `created_at`); `reviewable_id`.
- **No cascading foreign keys** (FR-046): rows are kept when the writer leaves, when the account is reverted and when the writer is destroyed (`user_id` set to null by `UserDestroyer`; re-pointed by `UserMerger`). Rows are removed only when the post is permanently deleted.
- **Rule**: at least one of `post_id` and `reviewable_id` is present (check constraint).
- **Never serialized** except through `Guardian#can_see_team_post_writer?` (research R9).

### `team_account_sessions` (spec entity: Switched session)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | |
| `team_account_user_id` | integer | no | |
| `user_id` | integer | no | The manager |
| `kind` | integer | no | `1` browser, `2` app connection |
| `user_auth_token_id` | integer | yes | Browser sessions; nulled when the token is destroyed |
| `user_api_key_id` | integer | yes | App connections |
| `client_ip` | inet | yes | |
| `user_agent` | text | yes | |
| `started_at` | datetime | no | |
| `ended_at` | datetime | yes | Null while active |
| `end_reason` | integer | yes | `1` switched back, `2` role lost, `3` standing (suspended, deactivated, silenced, FR-036), `4` signed out, `5` reverted, `6` feature off, `7` ended by admin or manager |

- **Indexes**: (`team_account_user_id`, `ended_at`); `user_id`; `user_auth_token_id`; `user_api_key_id`.
- **State**: `active → ended` once; never reopened. A new switch creates a new row.

---

## Changes to existing tables

| Table | Change | Purpose |
|---|---|---|
| `user_auth_tokens` | add `team_account_user_id integer NULL`, `team_switched_at datetime NULL` | Delegated switch on the manager's own token (research R4) |
| `user_api_keys` | add `acting_user_id integer NULL`, index | Manager behind a team app connection (FR-042) |
| `web_hooks` | add `include_team_post_writer boolean NOT NULL DEFAULT false` | FR-047 opt-in |
| `reviewables` | none; new STI type `ReviewableTeamPost` | Queued team content |
| `user_histories` | none; four new action ids | FR-012 |
| `site_settings` | none; four new settings (research R15) | FR-010, FR-022 |

`ReviewableTeamPost` uses existing columns:

| Column | Use |
|---|---|
| `created_by_id` | The writer |
| `target_created_by_id` | The team account |
| `topic_id`, `category_id` | Destination |
| `reviewable_by_moderator` | `true` |
| `payload` | `kind` (`topic`, `reply`, `edit`), `raw`, `title`, `tags`, `reply_to_post_number`; for edits also `post_id`, `base_version`, `edit_reason` |
| `target_type`, `target_id` | Left empty (the unique index on type and target would otherwise allow only one edit per post, ever) |
| `status` | `pending → approved` or `pending → rejected` |

---

## Derived concepts (no storage)

### Role (spec: Writers and Managers)

| Role | Derivation, evaluated per action |
|---|---|
| Writer | Row in `group_users` for the team group |
| Manager | Same row with `owner = true` |
| None | No row, or the person fails a standing check: inactive, unapproved, suspended, silenced, is a team account, is an anonymous-mode shadow |

A manager **may switch** when additionally: the feature is on; the team account is active and not suspended; and, if the team account is a moderator, the manager is staff (FR-036).

### Team group (spec entity)

An ordinary `groups` row referenced by `team_accounts.group_id`. Shared mailbox: `email_username` when group SMTP is enabled, otherwise the first address in `incoming_email` (research R13).

### Team notification (spec entity)

An ordinary `notifications` row whose `user_id` is the team account. Visibility to team members is computed per viewer (research R12).

---

## Invariants

1. A user with a `team_accounts` row has no password, second factor, security key, associated account, single sign-on record, email token, own auth token, API key, or user API key without `acting_user_id`; and exactly one email address, the placeholder (FR-007, FR-008, FR-009).
2. A team account is never an admin (FR-003, FR-017).
3. A team account is never a member of a group that backs a team account (FR-018).
4. A group backing a moderator team account has no automatic way of joining (FR-006, FR-017).
5. Every post whose author is a team account, created or edited after conversion, has an attribution row for that change (FR-043).
6. `posts.user_id`, `posts.last_editor_id` and `post_revisions.user_id` never hold the writer for a change made for the team (FR-045).
7. The number of `team_accounts` rows never exceeds `max_team_accounts` at the time of conversion (FR-010).
8. `user_auth_tokens.team_account_user_id` is honoured only while the switch policy passes for the token's owner; it is never the basis of identity on its own (FR-040).

## Volumes

- `team_accounts`: at most the site limit (default 10).
- Team size: tens to low hundreds of people per group (the spec mentions teams of up to 140).
- `team_post_attributions`: one row per team post and per team edit; grows with posting volume only.
- `team_account_sessions`: one row per switch; can be pruned by a scheduled job after the same retention as staff action logs (not required for the first release).
