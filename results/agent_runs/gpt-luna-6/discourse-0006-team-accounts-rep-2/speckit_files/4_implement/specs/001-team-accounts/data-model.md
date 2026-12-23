# Data Model: Team Accounts

## New Entities

### TeamAccount

Represents the team configuration attached to an existing Discourse user.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint primary key | Standard Discourse primary key |
| `user_id` | bigint, required FK to `users` | Unique; this existing user is the public team identity |
| `group_id` | bigint, required FK to `groups` | Unique; exactly one group backs one team account |
| `review_before_publish` | boolean, required | Defaults false |
| `created_at`, `updated_at` | timestamps | Standard timestamps |

**Relationships**: belongs to one `User` and one `Group`; has many team categories and attributed posts. The site-wide feature setting and maximum are not per-record fields.

**Validation and invariants**:

- Conversion requires the feature to be enabled and the current team-account count to be below the configured maximum.
- A user and group may each have no more than one `TeamAccount`; enforce with unique database indexes and model validation for useful errors.
- Team account operations require the associated group to exist. Group deletion must be blocked or handled through an explicit administrative revert; it must not silently orphan the team identity.
- Disabling the feature does not delete this record or its associations.

### TeamAccountCategory

Join record specifying the categories where the team identity is offered as a composer author choice.

| Field | Type | Rules |
|---|---|---|
| `team_account_id` | bigint, required FK to `team_accounts` | Required |
| `category_id` | bigint, required FK to `categories` | Required |
| `created_at` | timestamp | Standard creation timestamp |

Use a unique composite index on (`team_account_id`, `category_id`) and an index on `category_id`. Category IDs must reference existing, selectable categories. This configuration is separate from a group's notification category defaults and does not grant category access by itself.

### TeamPostAttribution

Durable record of the person who initially submitted a post under a team identity.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint primary key | Standard Discourse primary key |
| `post_id` | bigint, required FK to `posts` | Unique; one initial team writer per post |
| `team_account_id` | bigint, required FK to `team_accounts` | Required |
| `writer_user_id` | bigint, required FK to `users` | Person whose current group role authorized submission |
| `created_at` | timestamp | Submission time |

The referenced post's `user_id` remains the team user's ID. Subsequent editor identities remain in `PostRevision.user_id` and `Post.last_editor_id`. Attribution visibility is evaluated at read time against the associated group's current member visibility; do not persist a visibility snapshot that can go stale after group settings change.

**Lifecycle**: Create attribution when the post is published and retain it when the initial writer later leaves the group. While a post is pending or rejected, its `ReviewableQueuedPost` payload retains `team_account_id` and `writer_user_id`; on approval, transfer those values to this row in the publish transaction. Apply existing post deletion/retention behavior to the attribution row.

### TeamAccountSession

Links a switched team session to the manager who initiated it and preserves history independently of the current authentication token.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint primary key | Standard Discourse primary key |
| `manager_user_id` | bigint, required FK to `users` | Owner who started the switch |
| `team_account_id` | bigint, required FK to `team_accounts` | Team identity active in the session |
| `user_auth_token_id` | bigint, nullable FK to `user_auth_tokens` | Active token/session linkage; nullable after token revocation or expiry |
| `started_at` | timestamp, required | Switch start |
| `ended_at` | timestamp, nullable | Set on switch-back, logout, expiry, or revocation |

Index active lookups by manager/team and token. Session behavior follows ordinary Discourse lifetime/persistence. Requests made while switched must resolve the manager link and re-check current owner membership; a missing, ended, expired, or unauthorized link is refused. Retained rows provide session history after a token is revoked.

## Existing Entities Used

### User, Group, GroupUser

- `User` remains the author's identity and owns posts and notifications.
- `Group` remains the sole source for membership and team settings visibility.
- `GroupUser.owner` determines manager access; other current members are writers.
- No mirrored team membership entity is added.

### Post, PostRevision, ReviewableQueuedPost

- `Post.user_id` stores the team user as public author.
- `TeamPostAttribution` records the initial writer after publication; `ReviewableQueuedPost` payload retains the team and writer identities while pending/rejected; `PostRevision.user_id`/`Post.last_editor_id` identify editors.
- Existing `ReviewableQueuedPost` records carry the team author and writer context until approval/rejection. Approval creates the post as the team user and carries attribution forward.
- Edits to published team posts use the existing revision path and are not submitted as new reviewables.

### Notification

- `Notification.user_id` identifies the team account as recipient. Writers/managers access this feed via a team-authorized endpoint and use the same `read` state.
- Unread counts are calculated from the team user's unread notification rows, scoped to the current team membership.

## State Transitions

```text
Normal user --admin converts (enabled, under cap, unique group)--> Team user
Team user --admin reverts--> Normal passwordless user with assigned recovery email
Team user --site feature disabled--> Persisted but unavailable for team actions
Manager personal session --owner starts switch--> Active team session linked to manager
Active team session --switch back/logout/expiry/revocation--> Manager personal session or signed-out state
Writer submission --review disabled OR manager author--> Published team post
Writer submission --review enabled--> Pending team review --manager/staff approves--> Published team post
Pending team review --manager/staff rejects--> Rejected reviewable with attribution retained
```

All transitions that alter account configuration, review settings, or session mode must be authorized server-side and written to the applicable staff/group activity history.
