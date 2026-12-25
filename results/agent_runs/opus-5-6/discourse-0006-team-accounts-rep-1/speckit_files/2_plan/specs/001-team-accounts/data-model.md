# Data Model: Team Accounts

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

## New tables

### `team_accounts`

One row per period during which an account is a team account. Reverted rows are kept, so attribution stays linked to the team it was made for. If the account is converted again, the new managers do not gain access to the old attribution.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | |
| `user_id` | integer, not null | The shared account |
| `group_id` | integer, not null | The team group |
| `review_required` | boolean, not null, default false | |
| `converted_by_id` | integer, not null | |
| `reverted_at` | datetime | Null means active |
| `reverted_by_id` | integer | |
| `created_at`, `updated_at` | datetime | `created_at` is the conversion time |

**Indexes**: unique on `user_id` where `reverted_at IS NULL`; unique on `group_id` where `reverted_at IS NULL`. These enforce FR-006 under concurrency.

**Scopes and methods**: `active`; `operational?` (active, feature on, account not suspended or silenced); `.active_user_ids` (cached, expired after commit).

### `team_account_categories`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | |
| `team_account_id` | bigint, not null | |
| `category_id` | integer, not null | Removed when the category is deleted |

**Indexes**: unique on (`team_account_id`, `category_id`); on `category_id`.

Subcategories are **not** included implicitly. Each category is chosen explicitly, so a new subcategory never widens access by itself.

### `team_account_attributions`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint | |
| `team_account_id` | bigint, not null | |
| `acting_user_id` | integer | Null after that person's account is deleted |
| `approved_by_id` | integer | Set when published from the queue |
| `post_id` | integer | Null while a submission is held |
| `post_version` | integer | Version after the action |
| `reviewable_id` | bigint | Held or queued item |
| `action` | integer, not null | `created: 0`, `edited: 1` |
| `mode` | integer, not null | `post_as: 0`, `switched: 1` |
| `created_at`, `updated_at` | datetime | |

**Indexes**: (`post_id`, `id`); (`team_account_id`, `created_at`); `acting_user_id`; unique on `reviewable_id` where not null.

**Rules**
- Written in the same transaction as the post, revision or reviewable.
- A held submission creates the row with no `post_id`. Approval fills in `post_id`, `post_version` and `approved_by_id`.
- A grace-period edit adds its own row even when no revision is created.
- Only `TeamAccount::AttributionVisibility` may read rows for display.
- Rows are deleted with permanently deleted posts and copied when a post is moved into a new row.

## Changed tables

All new columns are nullable or have a constant default, so they are safe pre-deploy migrations.

| Table | Change | Purpose |
|---|---|---|
| `user_auth_tokens` | `team_account_id` bigint, partial index where not null | Switched session |
| `user_api_keys` | `acting_user_id` integer, `team_account_id` bigint, partial indexes | Mobile connection bound to a manager |
| `web_hooks` | `include_team_attribution` boolean, not null, default false | Opt-in (FR-060) |
| `user_histories` | `acting_as_user_id` integer | Staff action taken in a switched session |
| `drafts` | `acting_user_id` integer | Private drafts in switched sessions |
| `draft_sequences` | `acting_user_id` integer | Same |

**Draft uniqueness**: keep the existing unique index on (`user_id`, `draft_key`) for ordinary drafts by making it partial (`acting_user_id IS NULL`), and add a unique index on (`user_id`, `acting_user_id`, `draft_key`) where it is not null.

This needs care, because `Draft.set` and `DraftSequence.next!` use `ON CONFLICT (user_id, draft_key)`, which does not match a partial index. Old code still runs during a deploy, so:

1. Pre-deploy: add the columns and the new partial unique indexes concurrently, keeping the old index. The new code names the matching conflict predicate.
2. Post-deploy: drop the old full unique indexes.
3. Between those steps two managers could collide on one key, so `team_accounts_enabled` stays off until post-deploy migrations have run. It is off by default.

## Changed enumerations

| Where | Added |
|---|---|
| `Reviewable.types` | `ReviewableTeamSubmission` |
| `Notification.types` | `team_submission_approved`, `team_submission_rejected` (next free ids) |
| `UserHistory.actions` and `staff_actions` | `convert_team_account`, `revert_team_account`, `change_team_account_review`, `change_team_account_categories` |
| `GroupHistory.actions` | `switch_to_team_account`, `switch_back_from_team_account` |

## Site settings

| Setting | Default | Notes |
|---|---|---|
| `team_accounts_enabled` | false | `client: true`. Turning it off ends switched sessions; accounts stay locked |
| `max_team_accounts` | 10 | `min: 0`. Checked at conversion only, under a mutex |

## `ReviewableTeamSubmission`

Standard `reviewables` row. No new columns.

| Field | Value |
|---|---|
| `created_by` | System user. The writer is in `team_account_attributions` |
| `target_created_by` | The team account |
| `target` | Empty until a new topic or reply is published; always empty for edits |
| `topic_id`, `category_id` | Topic and category concerned |
| `reviewable_by_moderator` | true |
| `payload` | See below |

```text
kind        "topic" | "reply" | "edit"
raw, title, category_id, tags, reply_to_post_number, locale, edit_reason
post_id     edits only
base        edits only: { raw, title, category_id, tags, version }
```

For a reply, "changed since submission" means the topic was closed, moved or deleted, or the post replied to was deleted. The state at submission is stored under `base` in the same way.

### States

```text
            approve (publishes)
 pending ─────────────────────────▶ approved
    │ ├─── reject ────────────────▶ rejected
    │ ├─── withdraw (writer) ─────▶ deleted
    │ └─── team reverted ─────────▶ ignored
    └─ stays pending when: the writer leaves, review is turned off,
       the feature is turned off, or an approval attempt fails
```

## Roles

Always computed from current data; never stored.

| Term | Definition |
|---|---|
| **Eligible person** | Real, active, not staged, not suspended or silenced, not anonymous-mode, not a team account, approved if the site requires it, and holding a second factor if the site requires one of them |
| **Writer** | Eligible person with a `group_users` row in the team group |
| **Manager** | Eligible person whose row has `owner: true` |
| **Operational team** | Active row, feature on, team account not suspended or silenced |

## Conversion rules

**Account must not be**: an admin, the system user or a bot, an anonymous shadow, staged, suspended, inactive, already a team account, or the converting admin.

**Group must not be**: automatic, already backing a team, open to free joining, or using email-domain joining while the account is a moderator.

**Also**: active teams must be fewer than `max_team_accounts`; there must be at least one team category; and the confirmed preview must still be current (see [the API contract](./contracts/http-api.md#conversion)).

**Primary email** becomes the group's first incoming address, or `<random>@team-account.invalid` when there is none or another user has it. It is kept in step when the group's incoming address changes.

## Reversion

In one transaction: set `reverted_at`; end switched sessions and app keys; mark pending submissions ignored; replace the primary email with a placeholder; deactivate the account. Then start an email change to the supplied address, whose confirmation activates the account and allows a password to be set.
