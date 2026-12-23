# Data Model: Team Accounts

## TeamAccount

Represents the conversion of an existing `User` into the public identity managed by one `Group`.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `user_id` | bigint | Required; unique foreign key to `users.id`; the public team identity |
| `group_id` | bigint | Required; unique foreign key to `groups.id`; the source of writers and managers |
| `review_before_publish` | boolean | Required, default `false` |
| `created_by_id` | bigint | Required foreign key to the converting staff user; retained for audit context |
| `created_at`, `updated_at` | timestamp | Standard timestamps |

The team relationship exists only while this row exists. Reversion deletes the association and category rows but preserves the user and its content. A transactional conversion checks `team_accounts_enabled`, the configured site maximum, user/group eligibility, and uniqueness before changing credentials or creating the association.

## TeamAccountCategory

Associates a team account with categories where a new-post author choice may be offered.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `team_account_id` | bigint | Required foreign key to `team_accounts.id` |
| `category_id` | bigint | Required foreign key to `categories.id` |
| `created_at` | timestamp | Standard creation timestamp |

Enforce a unique index on `(team_account_id, category_id)`. Category membership controls the picker and new team-authored post eligibility; it does not revoke edit access to an existing team post moved elsewhere.

## TeamPostAttribution

Stores the initial contributor independently of the public `Post.user_id`.

| Field | Type | Rules |
|---|---|---|
| `id` | bigint | Primary key |
| `post_id` | bigint | Required, unique foreign key to `posts.id` |
| `contributor_user_id` | bigint | Required foreign key to `users.id` |
| `created_at` | timestamp | Creation timestamp |

Create this record when the team post is published, including when a manager approves a queued writer submission. The pending `ReviewableQueuedPost` must retain the submitting contributor until approval/rejection. Existing `PostRevision.user_id` and `Post.last_editor_id` remain the source for later edit attribution; when a manager edits while switched into the team account, record the initiating manager as the revision editor.

## Existing records extended

### UserAuthToken

Add a nullable `team_account_id` foreign key to `team_accounts` for a manager's switched session. The token's existing `user_id` remains the initiating manager and the association resolves the effective team user. Authorization must verify the manager is still a group owner on each request. Session lists for the team account resolve active tokens by target and show the initiating manager identity. Existing expiration, rotation, and revocation remain in force.

### TopicUser

Add a nullable `last_team_account_id` field referencing `team_accounts.id`. Scope it to the member's topic record; clear or ignore it when the member loses access or the team relationship/category is no longer eligible. A missing value means author as the member.

### Notification and PostRevision

No new per-member notification copy is stored. The team user remains the notification owner and its read state is shared. `PostRevision.user_id` already records the editor and does not need a replacement attribution table.

## Relationships and role mapping

```text
TeamAccount 1 ── 1 User (public identity)
TeamAccount 1 ── 1 Group
TeamAccount 1 ── * TeamAccountCategory * ── 1 Category
TeamAccount 1 ── * TeamPostAttribution * ── 1 Post
TeamAccount 1 ── * UserAuthToken (switched session target)
GroupUser(owner: false) ── writer
GroupUser(owner: true)  ── manager
```

Role checks use current `GroupUser` state on every request. Group membership settings, automatic membership, requests, self-join/leave, and ownership changes continue to use the existing Group implementation.

## State transitions

- **Normal account → team account**: Staff validates eligibility and site limits; one transaction saves the group/category association, removes direct login credentials, assigns the group incoming or no-reply email, revokes sessions, and records conversion history. Authentication entry points also reject direct login while the team association exists.
- **Team account → normal account**: Staff removes the team association/configuration, leaves the account without a password and invalidates switched sessions; staff can then assign a new email and initiate the normal password reset flow.
- **Team post pending review → published**: An authorized manager/staff approval creates the post with `user_id` set to the team, then persists the submitter in `TeamPostAttribution`. Rejection does not create a public post/attribution record.
- **Team membership/ownership change**: Existing group membership records change; subsequent requests immediately resolve the new writer/manager role.
- **Team notification unread → read**: A current writer/manager reads the canonical notification owned by the team user; the same `read` state appears for every team member.
