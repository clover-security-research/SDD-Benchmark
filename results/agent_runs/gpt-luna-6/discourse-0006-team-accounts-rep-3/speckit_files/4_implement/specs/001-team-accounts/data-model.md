# Data Model: Team Accounts

## Existing Entities

### User

The existing account remains the team identity and public post author. Add or derive a persistent team-account association used to block direct authentication. Preserve its ID, username, profile, staff/trust state, badges, memberships, and existing posts. Conversion clears authentication credentials and revokes existing sessions; reversion removes team configuration but does not recreate credentials.

### Group and GroupUser

The linked group is the sole source of team membership and roles:

- A current group member is a writer.
- A current group owner is a manager.
- Group visibility, member-list visibility, requests, free join/leave, and automatic membership continue to use existing group fields and behavior.
- Each group may be linked to at most one team account.

### Post and PostRevision

`Post.user_id` remains the team user for team posts. Existing post revisions retain their individual editor in `PostRevision.user_id`. Team post creation and edit operations also create private attribution events described below. Existing posts and revisions are not rewritten.

### Notification

Notifications remain owned by the team `User`. The existing notification read state is shared by all team members. Feed access and mark-read operations are restricted to current writers/managers and re-evaluated for each request.

### ReviewableQueuedPost

Writer-created team posts awaiting approval use the existing queued-post reviewable. Its team account and writer context must persist until approval or rejection. Approval creates a post authored by the team, stores the writer attribution, and uses approval time as publication time. Rejection does not publish a post.

## New or Extended Entities

### TeamAccount

One row represents the team configuration for a converted `User`.

| Field | Type / constraint | Meaning |
|---|---|---|
| `id` | primary key | Team configuration identity |
| `user_id` | required FK, unique | Existing account that is the public team identity |
| `group_id` | required FK, unique | Existing group that determines membership and role |
| `review_required` | boolean, default false | Whether new writer-created team posts await review |
| `created_by_id` | FK to User | Admin who converted the account |
| timestamps | required | Creation and update audit timestamps |

The site-wide enablement setting uses the existing site-settings system, defaults off during beta and on at general availability, and the site-wide maximum setting defaults to 10. These are not per-team columns. The team association is also the authoritative marker for direct-login denial; setting the site feature off does not remove it.

**Validation and integrity**:

- One team configuration per user and one per group, backed by unique database indexes.
- Creation requires the feature to be enabled, the maximum not to be reached, and an eligible unlinked account and group.
- Count and uniqueness checks must be safe under concurrent conversions.
- Reversion is admin-only and removes configuration without restoring prior credentials.

### TeamAccountCategory

Join record connecting a team configuration to a category where new team posts may be started.

| Field | Type / constraint | Meaning |
|---|---|---|
| `team_account_id` | required FK | Team configuration |
| `category_id` | required FK | Category where the team can be selected for new posts |

Use a unique composite index on `(team_account_id, category_id)`. Category membership governs new topics and replies only; editing existing team-authored posts does not require the post to remain in one of these categories.

### TeamPostAttribution

Append-only internal record connecting each team post action to its individual actor.

| Field | Type / constraint | Meaning |
|---|---|---|
| `id` | primary key | Attribution event identity |
| `team_account_id` | required FK | Team identity used for the post |
| `post_id` | required FK | Public post authored by the team user |
| `actor_user_id` | required FK | Writer or manager who created or edited the post |
| `event_type` | required enum: `created`, `edited` | Post action represented |
| `post_revision_id` | nullable FK | Revision for an edit; null for initial creation |
| `created_at` | required timestamp | Time the team action was accepted/published |

Create one `created` event for each published team post and one `edited` event for each accepted edit. For queued posts, create the initial attribution on approval and record approval time as its event time. Ensure duplicate retries do not create duplicate attribution events. This data is private: serializers, webhooks, and event consumers may expose it only if the viewer can see the linked group's members.

### TeamAccountSession Context

Represent switching in the existing authenticated session/token context rather than a separate user credential. The context records both the manager who authenticated and the team user resolved as the working account, and supports returning to the manager. Session history must identify the manager. The manager remains the session owner for standard expiry and remember-me behavior; every switch request revalidates current ownership.

### Staff action history

Use existing staff action history for conversion, reversion, and review-setting changes. Store the acting staff user, target team user, action kind, and relevant group/category/review details. Existing group history remains responsible for membership and owner changes.

## State Transitions

### Team account lifecycle

```text
Normal user --admin converts--> Team account (direct login blocked, sessions revoked)
Team account --admin reverts--> Normal user (no password or old credentials restored)
```

Feature disablement hides team operations but does not transition converted users back to normal users.

### Team post lifecycle

```text
Writer + review off  --submit--> Published as team + created attribution
Manager               --submit--> Published as team + created attribution
Writer + review on   --submit--> Existing queued-post reviewable
Queued post           --approve-> Published as team at approval time + attribution
Queued post           --reject--> Not published
Published team post   --edit----> Normal edit/revision flow + editor attribution
```

Edits to published posts do not enter the review queue, including edits within the edit grace period.
