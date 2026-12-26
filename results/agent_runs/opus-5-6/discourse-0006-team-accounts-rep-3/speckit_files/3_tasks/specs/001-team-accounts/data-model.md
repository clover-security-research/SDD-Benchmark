# Data Model: Team Accounts

**Spec**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

New tables use `bigint` keys and timestamps unless noted. User references have no foreign keys, matching core. Generate migrations with `bin/rails g migration` and follow `.skills/discourse-migration`.

## TeamAccount (`team_accounts`)

| Column | Type | Notes |
|---|---|---|
| `user_id` | integer, not null | The shared account |
| `group_id` | integer, not null | The team group |
| `review_before_publish` | boolean, not null, default `false` | FR-029 |
| `converted_by_id` | integer, not null | |
| `reverted_at`, `reverted_by_id` | datetime, integer, null | Row is kept after revert |

**Indexes**: unique `user_id` where `reverted_at IS NULL`; unique `group_id` where `reverted_at IS NULL`.

**Validation (on conversion)**

- User: human, active, not admin, staged, suspended, an anonymous shadow or already a team account (FR-003).
- Group: not automatic, `public_admission` off, no other active team account (FR-007, FR-015).
- Active count is below `max_team_accounts`. Checked only on create (FR-057).

**States**: `active` → `reverted` (final). Converting again creates a new row.

## TeamAccountCategory (`team_account_categories`)

`team_account_id`, `category_id`; unique together. Rows are removed when the category is deleted. A category the team account can no longer read is ignored at evaluation time, not deleted.

## Team role (derived, never stored)

| Role | Rule |
|---|---|
| Manager | `group_users.owner = true` and eligible |
| Writer | member, not owner, and eligible |
| None | everyone else |

Eligibility is defined once, in [research R10](./research.md#r10-one-eligibility-rule).

## TeamAccountContribution (`team_account_contributions`)

Attribution. Restricted: never serialize without `can_see_team_attribution?`.

| Column | Type | Notes |
|---|---|---|
| `team_account_id` | bigint, not null | |
| `user_id` | integer, null | The person. Null only for `automated` |
| `post_id` | bigint, null | Null while held by site moderation |
| `post_revision_id` | bigint, null | Null for creation and for edits that made no revision |
| `kind` | integer enum | `create`, `edit` |
| `source` | integer enum | `own_account`, `switched_session`, `approved`, `automated` |
| `approved_by_id` | integer, null | FR-035 |
| `team_account_submission_id`, `team_account_session_id`, `reviewable_id` | bigint, null | |

**Indexes**: `(post_id, id)`; `(team_account_id, created_at)`; `user_id`; `reviewable_id` where not null.

**Rules**: Append-only, except completing `post_id` after site moderation, and user merges. Written in the same transaction as the post or edit. No row means the post predates conversion and shows no writer (FR-054).

## TeamAccountSubmission (`team_account_submissions`)

| Column | Type | Notes |
|---|---|---|
| `team_account_id` | bigint, not null | |
| `writer_id` | integer, not null | |
| `action` | integer enum | `new_topic`, `reply`, `edit` |
| `topic_id`, `post_id` | integer / bigint, null | Destination |
| `category_id` | integer, null | New topic destination, or proposed category for an edit |
| `reply_to_post_number` | integer, null | |
| `raw` | text, null | |
| `title` | string, null | |
| `tag_names` | string array, null | Null means unchanged |
| `options` | jsonb, not null, default `{}` | `locale`, `edit_reason`, `image_sizes` |
| `base` | jsonb, not null, default `{}` | Edits: published `raw`, `title`, `category_id`, `tag_names` at submission |
| `published_post_id` | bigint, null | Set on approval |
| `decided_by_id`, `decided_at` | integer, datetime, null | |

**Rules**: Content is immutable. Status lives only on the reviewable. Uploads are kept through `upload_references`.

**Validation**: `raw` and title pass the normal post and topic validators at submission. `edit` requires `post_id` and at least one change.

## ReviewableTeamSubmission (STI on `reviewables`)

| Field | Value |
|---|---|
| `target` | the submission (1:1) |
| `created_by` | system user, so generic serializers cannot expose the writer |
| `target_created_by` | the team account |
| `topic_id`, `category_id` | destination |
| `reviewable_by_moderator` | `true` |

```text
pending ──approve──▶ approved   (published in the same transaction)
   │  ╲─conflict or lost permission─▶ stays pending, approver told why
   └──reject───▶ rejected       (also: account reverted)
```

Turning review off, a writer leaving, or turning the feature off does not change status. Approval is refused while the feature is off or the team account is suspended or silenced.

## TeamAccountSession (`team_account_sessions`)

| Column | Type | Notes |
|---|---|---|
| `team_account_id` | bigint, not null | |
| `manager_id` | integer, not null | |
| `kind` | integer enum | `browser`, `app` |
| `client_ip`, `user_agent` | inet, string, null | |
| `ended_at` | datetime, null | |
| `end_reason` | integer enum, null | `switched_back`, `role_lost`, `signed_out`, `credentials_reset`, `suspended`, `reverted`, `feature_disabled`, `expired`, `disconnected` |

**Indexes**: `(team_account_id)` and `(manager_id)`, each where `ended_at IS NULL`.

```text
live ──(any end reason)──▶ ended   (never reopened; row kept for audit)
```

A session is usable only if `ended_at` is null **and** the policy passes on this request.

## TeamAccountExclusion (`team_account_exclusions`)

`team_account_id`, `user_id`, `removed_by_id`; unique `(team_account_id, user_id)`. Blocks automatic membership only (FR-017). Deleted by an explicit addition.

## Changes to existing tables

| Table | Column | Purpose |
|---|---|---|
| `user_auth_tokens` | `team_account_session_id` bigint, null, partial index | Token is currently switched |
| `user_api_keys` | `team_account_session_id` bigint, null, partial index | App connection to the team |
| `user_histories`, `group_histories` | `team_account_session_id` bigint, null | Names the real person (FR-059) |
| `web_hooks` | `include_team_attribution` boolean, not null, default `false` | FR-053 |

All are additive with constant or null defaults, so they are safe before deployment. Create the partial indexes concurrently.

New enum values (check the next free number when implementing): `Notification.types[:team_account_submission_reviewed]` (46 is free today), `UserHistory` actions from 141, and one `SkippedEmailLog` reason.

## Invariants

1. No row in any credential table is owned by an active team account.
2. An active team account is never an admin.
3. `posts.user_id`, `last_editor_id` and `post_revisions.user_id` never hold the writer for work done as the team.
4. Every post or edit made as an active team account has a contribution row.
5. With review on, no writer submission changes public content without an approved reviewable.
6. An ended session never becomes usable again.

## Lifecycle effects on other records

| Event | Effect |
|---|---|
| Person merged | Rewrite `user_id`, `writer_id`, `manager_id`, `approved_by_id`, `decided_by_id`, `removed_by_id` |
| Person deleted | Ids kept, shown as "deleted user"; sessions ended |
| Person renamed | Nothing; ids are used |
| Post moved to a new record | Copy contributions |
| Team group deleted, or made automatic or freely joinable | Refused |
| Team account deleted, anonymised or merged | Refused until reverted |
| Reverted | Sessions ended, pending submissions rejected, contributions visible to staff only |
