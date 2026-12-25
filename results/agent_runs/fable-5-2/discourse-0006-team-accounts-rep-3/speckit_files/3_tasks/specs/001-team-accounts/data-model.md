# Data Model: Team Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Column types follow the repository's conventions (integer/bigint keys as on the referenced tables, `timestamps null: false`). Exact migration code is written during implementation with the `discourse-migration` skill; this document fixes names, constraints and rules.

## Overview

```text
users ──1:0..1── team_accounts ──0..1:1── groups
                     │
                     └──1:N── team_account_categories ──N:1── categories

posts ──1:0..1── team_post_attributions        (writer, team, approver)
posts ──1:N───── team_post_edit_attributions   (editor per revision)

user_auth_tokens.team_switch_user_id   → users (the team account a manager is working as)
user_api_keys.team_manager_user_id     → users (the manager who connected the app)
reviewables (type = ReviewableTeamPost) created_by = writer, target_created_by = team account
web_hooks.include_team_writer          (admin entitlement, FR-051)
```

## New tables

### `team_accounts`

The spec's **Team account**. One row while the account is a team account; deleted on revert.

| Column | Type | Null | Default | Notes |
|--------|------|------|---------|-------|
| `id` | bigint PK | no | | |
| `user_id` | integer | no | | The converted account. |
| `group_id` | integer | no | | The team group. |
| `review_before_publish` | boolean | no | `false` | FR-031. |
| `converted_by_id` | integer | no | | Admin who converted (kept for the record even if that admin is later deleted). |
| `created_at`, `updated_at` | datetime | no | | `created_at` is the conversion time. |

Indexes: unique on `user_id`; unique on `group_id` (FR-007).

Associations: `belongs_to :user`, `belongs_to :group`, `belongs_to :converted_by, class_name: "User"`, `has_many :team_account_categories, dependent: :delete_all`, `has_many :categories, through:`. On the other side: `User has_one :team_account`, `Group has_one :team_account`.

Validation (model level, in addition to the service policies in `contracts/services-and-permissions.md`):

- `user` is not an admin, bot/system user, staged user or anonymous-mode shadow (FR-006).
- `group` is not automatic and has `public_admission = false` (FR-007, FR-017).
- Count of rows ≤ `SiteSetting.max_team_accounts` on create (FR-009); checked under an advisory lock in the service so two concurrent conversions cannot both pass.

Derived, not stored (the spec's **Team role**):

- `role_for(user)` → `:manager` | `:writer` | `nil` from `group_users.owner`, after eligibility (research R3).
- `writers` / `managers` scopes for the Team tab; `ineligible_members` with a reason (FR-014).
- `without_managers?` for the warning in the Team tab and admin page.

### `team_account_categories`

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | bigint PK | no | |
| `team_account_id` | bigint | no | |
| `category_id` | integer | no | |
| `created_at`, `updated_at` | datetime | no | |

Indexes: unique on `(team_account_id, category_id)`; index on `category_id`.

Rules: controls only where the author picker is offered (FR-053). Never consulted by any permission check. Rows for a deleted category are removed with the category.

### `team_post_attributions`

The spec's **Team post attribution** for creation. Written by `PostCreator` in the post's transaction (research R11). Never deleted on revert.

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | bigint PK | no | |
| `post_id` | integer | no | |
| `team_user_id` | integer | no | The team account's user id at the time of writing. Kept as a plain id so it survives revert and ownership changes. |
| `writer_user_id` | integer | yes | The person. Nullified only if that user is later deleted. |
| `approved_by_user_id` | integer | yes | Manager or staff member who approved, when the post came from the queue. |
| `via` | integer (enum) | no | `1` post-as-team, `2` approved from queue, `3` switched session, `4` team app connection. |
| `created_at`, `updated_at` | datetime | no | |

Indexes: unique on `post_id`; `(team_user_id, created_at)` for the Team tab's recent posts and the reports; `writer_user_id`.

Rules:

- Readable only through `Guardian#can_see_team_post_writer?` (staff, or a current role on the team identified by `team_user_id`). After revert there is no team, so only staff qualify (US9 scenario 3).
- Not included in the writer's own profile, activity, counts or data export (FR-050); it is not joined from any user-scoped query.
- Deleting the post deletes the row only on permanent deletion.

### `team_post_edit_attributions`

Attribution for edits. Written by `PostRevisor` when the editor is a team account; such an edit always creates a revision (FR-030).

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | bigint PK | no | |
| `post_id` | integer | no | |
| `revision_number` | integer | no | `post_revisions.number` of the revision this edit created. |
| `team_user_id` | integer | no | |
| `editor_user_id` | integer | yes | The person. |
| `via` | integer (enum) | no | `1` edit-as-team, `3` switched session, `4` team app connection. |
| `created_at`, `updated_at` | datetime | no | |

Indexes: unique on `(post_id, revision_number)`; `editor_user_id`.

Rules: same visibility as `team_post_attributions`. Keyed by revision number, not `post_revisions.id`, so the record survives if staff permanently delete revision bodies. "What changed" is the existing `post_revisions.modifications`.

## Changes to existing tables

### `user_auth_tokens` — the spec's **Switched session**

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `team_switch_user_id` | integer | yes | Team account this session is working as. |
| `team_switched_at` | datetime | yes | For the sessions list and the switch log. |

Index: partial on `team_switch_user_id WHERE team_switch_user_id IS NOT NULL` (sessions list of a team account, bulk clearing on revert).

Invariants:

- `user_id` is always a person. No row has `user_id` = a team account (`UserAuthToken.generate!` and `log_on_user` refuse).
- `team_switch_user_id` and `impersonated_user_id` are never both set.
- Resolution happens in `UserAuthToken#user` on every request; an invalid pointer is cleared (research R4).

State transitions:

```text
own session ──switch (eligible manager, 2FA rule met)──▶ switched
switched ──switch back──────────────────────────────────▶ own session
switched ──role lost / manager suspended, silenced or deactivated /
           team reverted / feature off (found on next request)──▶ own session, request refused
switched ──manager logs out, logs out everywhere, or admin ends
           the manager's sessions──────────────────────────────▶ token destroyed
```

### `user_api_keys` — the spec's **Team app connection**

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `team_manager_user_id` | integer | yes | Manager who authorised the key while switched. |

Index: partial on `team_manager_user_id WHERE team_manager_user_id IS NOT NULL`.

Invariants: a key whose `user_id` is a team account must have `team_manager_user_id` and only allowlisted scopes (research R5); a key with `team_manager_user_id` must belong to a team account. Checked on create and on every use; a key that fails is revoked.

### `web_hooks`

| Column | Type | Null | Default | Notes |
|--------|------|------|---------|-------|
| `include_team_writer` | boolean | no | `false` | Admin entitlement to receive the writer in post events (FR-051). |

### `reviewables` — the spec's **Queued team post**

No schema change. New STI type `ReviewableTeamPost < ReviewableQueuedPost`:

| Field | Value |
|-------|-------|
| `type` | `ReviewableTeamPost` |
| `created_by_id` | The person who submitted. |
| `target_created_by_id` | The team account. |
| `topic_id` / `category_id` | Destination, fixed at submission. |
| `payload` | `raw`, `title`, `tags`, `reply_to_post_number`, timings; `team_review_only: true` only when the team's review setting is the sole reason for queueing. |
| `reviewable_by_moderator` | `true`. |

State transitions (existing reviewable statuses):

```text
pending ──approve (staff; or current manager when team_review_only), re-checks pass──▶ approved  → post created as team, attribution written
pending ──approve, re-checks fail──▶ pending (approver sees the reason; nothing published)
pending ──reject──▶ rejected → writer informed
pending ──team reverted──▶ rejected (reason: team reverted) → writer informed
```

Turning `review_before_publish` off does not change pending items. A writer leaving the team does not change pending items; the serializer marks them `writer_left_team`.

### `user_histories`

No schema change. New `UserHistory.actions` values (next free ids after `approve_account_review: 140`), all added to `staff_actions`:

| Action | acting_user | target_user | details |
|--------|-------------|-------------|---------|
| `convert_to_team_account` | admin | team account | group, categories |
| `revert_team_account` | admin | former team account | group, rejected queue count |
| `change_team_account_settings` | manager or staff | team account | previous and new review flag / categories |
| `team_account_switch` | manager | team account | |
| `team_account_switch_back` | manager | team account | |
| `team_account_switch_ended` | system | team account | manager, reason |

### `user_emails`

No schema change. For a team account (and after revert until an admin assigns an address) the only row is the placeholder `team-account-<user id>@team-account.invalid` (research R7). `User#team_placeholder_email?` identifies it.

## Entities with no storage

- **Team role**: computed (see `team_accounts`).
- **Team notification view**: a query — `Notification::Feed` for the team account, narrowed by the viewer's guardian and, for writers, to topic notifications outside personal messages (research R15). Read state is the team account's own `notifications.read`.

## Site settings

| Setting | Type | Default | Client | Notes |
|---------|------|---------|--------|-------|
| `enable_team_accounts` | boolean | `false` | yes | FR-054. Off: all team actions refused; team accounts still cannot sign in. |
| `max_team_accounts` | integer | `10` | no | FR-009, min `0`. |

## What conversion and revert change

| Data | Convert (FR-002 to FR-004) | Revert (FR-010) |
|------|---------------------------|-----------------|
| `users` row (id, username, name, avatar, title, flair, trust level, moderator flag), badges, group memberships, posts | unchanged | unchanged |
| Password, second factors, backup codes, security keys, passkeys | deleted | none exist |
| Associated accounts, single sign-on record | deleted | none exist |
| User API keys, user-bound admin API keys, MCP authorisations | revoked | team app connections revoked |
| Email tokens, email-change requests, secondary emails | deleted / expired | none exist |
| `user_auth_tokens` owned by the account, push subscriptions | deleted | none exist |
| Primary email | replaced by placeholder | placeholder kept |
| `team_accounts` + categories | created | deleted |
| Switch pointers on managers' tokens | n/a | cleared |
| Pending `ReviewableTeamPost` | n/a | rejected, writers informed |
| Attribution tables | n/a | kept |
