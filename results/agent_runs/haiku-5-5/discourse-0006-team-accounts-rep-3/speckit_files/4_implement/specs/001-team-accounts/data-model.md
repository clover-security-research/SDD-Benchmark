# Data Model: Team Accounts

**Feature**: `001-team-accounts` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Names follow the spec's Key Entities. Table and column names are the proposed Rails ones. Existing tables are listed only where the feature adds to them.

## 1. Team account (`team_accounts`) — new

The link between an existing community account and its team group. The account's own row (`users`) is the identity and is unchanged by conversion (FR-002).

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | bigint | no | |
| `user_id` | integer | no | The team account (`users.id`). Unique. FK to `users`. |
| `group_id` | integer | no | The team group (`groups.id`). Unique (FR-005: one group backs at most one team account). FK to `groups`. |
| `review_before_publish` | boolean | no | Default `false`. Changed by managers (FR-024). |
| `converted_by_id` | integer | no | The admin who converted the account (Key Entity: "who converted it and when"). FK to `users`. |
| `created_at`, `updated_at` | timestamp | no | `created_at` is the conversion time. |

**Indexes**: unique on `user_id`; unique on `group_id`.

**Validations**
- `user` must not be an admin account (D5).
- `user` must not already have a team row; `group` must not already have one (uniqueness indexes plus a model validation for a clear message).
- `group` must not be `automatic` or a built-in group. **Confirm**: the spec does not forbid built-in groups; the plan rejects them to keep "team group" meaning one admin-created group.

**Associations**
- `belongs_to :user`, `belongs_to :group`, `belongs_to :converted_by, class_name: "User"`.
- `has_many :team_account_categories, dependent: :destroy`; `has_many :categories, through: :team_account_categories`.
- `has_many :team_post_attributions, dependent: :restrict_with_error` (posts are kept, so the row is not deleted with the team; see revert).

**Derived behaviour (no columns)**
- Writers = members of `group`. Managers = owners of `group` (`group_users.owner`). A person who is both is a manager (edge case).
- Team account "linked" check: `User#team_account?` is true when a `team_accounts` row exists for the user.

## 2. Team category link (`team_account_categories`) — new

Lists the categories where writers may choose the team as author (FR-013). It grants no permission (D9).

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | bigint | no | |
| `team_account_id` | bigint | no | FK to `team_accounts`, `ON DELETE CASCADE`. |
| `category_id` | integer | no | FK to `categories`. |
| `created_at`, `updated_at` | timestamp | no | |

**Indexes**: unique on (`team_account_id`, `category_id`); index on `category_id` (for "is this category a team category" lookups on topic creation and reply).

**Rules**
- A category may be listed for more than one team. **Confirm**: the spec does not forbid it. Allowed here, since two teams can both answer in one category.
- Removing a category from the team does not change existing posts (edge case). The post keeps its attribution and stays editable by the team (FR-023).

## 3. Team post attribution (`team_post_attributions`) — new

Key Entity "Team post attribution". One row per post published as a team account (FR-018).

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | bigint | no | |
| `post_id` | integer | no | Unique. FK to `posts`, `ON DELETE CASCADE`. |
| `team_account_id` | bigint | no | FK to `team_accounts`. Used to find the team for edit rules and the team tab. |
| `writer_user_id` | integer | no | The person who wrote it (FR-018). FK to `users`. |
| `created_at`, `updated_at` | timestamp | no | |

**Indexes**: unique on `post_id`; index on (`team_account_id`, `created_at`) for the team tab's recent posts; index on `writer_user_id` for "posts by this writer" (managers' roster view).

**Rules**
- The post's `user_id` is the team account. The attribution row is the only record of the writer for posts (`acting_user` is not used for this, see research D6).
- A row is written in the same transaction as the post. Team posts created by a merge or import are not in scope.
- A post that is later hidden or deleted keeps the row until the post is removed.

## 4. Queued team post — existing `reviewables`, extended use

Key Entity "Queued team post". No new table (D7). A `ReviewableQueuedPost` row is used.

| Field | Value for a team post |
|-------|------------------------|
| `type` | `ReviewableQueuedPost` |
| `status` | `pending` until decided; then `approved`, `rejected` or `ignored` (existing Reviewable states). |
| `created_by_id` | The writer who submitted it (FR-028). |
| `target_created_by_id` | The team account (so approval publishes as the team, FR-027). |
| `payload` | Raw post content and the topic data the composer sent, as for any queued post. |
| `topic_id` | Set for replies; the target topic. |
| `version` | Existing optimistic version. A second decision is refused (FR-029). |

**Rules**
- Created only when `team_accounts.review_before_publish` is true and the writer is not a manager (FR-025, FR-026).
- Not visible to readers while pending: a queued post is not published, so the post is not in the topic (FR-025, SC-003).
- Penalty actions (silence, suspend) are not offered for items whose `target_created_by` is a team account (D7).
- Reject notifies `created_by` (the writer), not the team (FR-028).
- Turning review off does not change pending items (FR-031).
- Reversion rejects all pending items for the team, notifying writers (edge case).

**State transitions (pending only)**

```text
pending --approve (manager | staff)--> approved   (post published as team at approval time, FR-027)
pending --reject  (manager | staff)--> rejected   (writer notified, FR-028)
pending --second decision-----------> refused    (InvalidAction / version conflict, FR-029)
pending --team reverted-------------> rejected   (writers notified; edge case)
```

## 5. Switched session (`user_auth_tokens`) — existing table, new column

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `switched_user_id` | integer | yes | The team account this browser is working as. `NULL` for an ordinary session. FK to `users`. |

**Indexes**: partial index on `switched_user_id` where not null (like the existing impersonation index).

**Meaning**
- `user_id` is the manager who started the session (FR-036: the session list shows the starter).
- `switched_user_id` is the team account. `UserAuthToken#user` returns the team account when the pointer is set and the manager is still a live manager of that team. Otherwise it returns the manager (FR-037).
- Lifetime, remember-me, session-count limit and last-seen behaviour are the token's normal ones (FR-035). `impersonation_expires_at` and `impersonated_user_id` are not used (research D4).

**State transitions**

```text
ordinary --switch (manager)----------> switched
switched --switch back------------------> ordinary     (pointer cleared)
switched --manager no longer owner-----> ordinary     (checked per request; FR-037)
switched --team reverted----------------> ordinary     (pointer cleared for all tokens of the team)
switched --token expired / revoked-----> gone         (normal session rules)
switched --switch to another team------> ordinary, then switched to the new team (edge case)
```

## 6. Team account changes to existing tables

| Table | Change | Reason |
|-------|--------|--------|
| `users` | No schema change. The team account's password row, second factors and sessions are removed on conversion, and its email is replaced (FR-003). | Identity kept (FR-002). |
| `user_passwords`, `user_second_factors`, `user_security_keys`, `user_auth_tokens` (own sessions) | Rows for the team account are removed on conversion (FR-003). | No sign-in by password or second factor. |
| `user_emails` | The primary address is replaced with the group's `incoming_email`, or a no-reply placeholder if none is set (FR-003). | Team email routing (FR-041). |
| `user_associated_accounts` | Not deleted. Refused at the login gate (D3). | Revert restores them. |
| `groups` | No schema change. Team group is a normal group. | FR-009, FR-010. |
| `group_users` | No schema change. `owner` = manager (existing). | FR-009. |
| `site_settings` | `enable_team_accounts` (upcoming change, beta); `team_accounts_max_count` (default 10). | FR-045, FR-008. |
| `user_histories` | New action keys in the existing enum (no migration). | FR-046. |

## 7. Relationships (summary)

```text
users (team account) 1 ── 0..1 team_accounts ── 1 groups (team group)
team_accounts 1 ── * team_account_categories * ── 1 categories
team_accounts 1 ── * team_post_attributions * ── 1 posts ── 1 users (writer via writer_user_id)
team_accounts 1 ── * reviewables (ReviewableQueuedPost, target_created_by = team)
user_auth_tokens (user_id = manager, switched_user_id = team account)
```

## 8. Migrations

Four additive migrations, each following `.skills/discourse-migration`:

1. Create `team_accounts` with its unique indexes and foreign keys.
2. Create `team_account_categories` with its unique and category indexes.
3. Create `team_post_attributions` with its unique and team/created indexes.
4. Add `switched_user_id` to `user_auth_tokens` with a partial index.

No data backfill, since no team accounts exist before the feature. Each migration is safe on a large table: the token column is added without a default, and the index is created concurrently where Discourse's migration rules require it.

## 9. Validation summary (from the spec)

| Rule | Where enforced | Source |
|------|----------------|--------|
| One team account per group, one group per team account | DB unique indexes + model validation | FR-005 |
| Cap on team accounts | Service, under advisory lock | FR-008 |
| Writers = group members; managers = owners | Guardian, checked per request | FR-009, FR-011, SC-006 |
| Team account cannot sign in | Login gate (`User#team_account?`) | FR-004 |
| Only managers can switch | Guardian (`can_switch_to_team?`) | FR-032 |
| Only writers/managers can post or edit as team | Guardian + service | FR-012, FR-019 |
| Author choice only in team categories | Service (`TeamAccounts::ResolveAuthor`) | FR-013 |
| Queued posts not visible until approved | Queue + visibility rules | FR-025, SC-003 |
| First decision wins | `Reviewable` version + pending-only actions | FR-029 |
| Writer hidden from community | Serializer guardian check | FR-042 |
