# Team Accounts API Contract

This contract records the implemented routes and authorization behavior for web clients, mobile clients, REST clients, and supported integrations.

## Authorization

- Conversion and reversion require site-admin authorization.
- Current members of the linked group may write as the team. Current group owners may also update team configuration and switch into the team account. Staff may update configuration and review queued team posts.
- Every request rechecks the current group membership or ownership. A supplied team account ID or actor ID never proves authorization.
- Team writer attribution and the Team page roster, categories, and review setting are included only for viewers who can see the linked group's members. Public post authorship remains the team user.
- A converted account is denied direct authentication even when team accounts are disabled. Switching uses the authenticated manager's existing token and does not create a separate credential.

## Lifecycle and Configuration

### Convert

`POST /admin/team-accounts`

```json
{
  "username": "team_writer",
  "group_id": 52,
  "category_ids": [7, 11]
}
```

The referenced group must already exist. Conversion preserves the user and their existing public identity, posts, memberships, and community roles. It removes sign-in credentials and sessions, replaces the email with the group's incoming address or the configured no-reply address, and records staff history. Success returns `201 Created` with a `team_account` object. Invalid account/group/category selection or a disabled feature returns `422`; duplicate linking or a reached site maximum returns `409`.

### List and revert

- `GET /admin/team-accounts` returns configured team accounts to site admins.
- `DELETE /admin/team-accounts/:id` reverts an account and returns `204 No Content`. The user and posts remain; old credentials are not restored.

### Update team configuration

`PATCH /team-accounts/:id`

```json
{
  "category_ids": [7, 11],
  "review_required": true
}
```

Category IDs and `review_required` are independently optional. A current group owner or staff member may update them. Review-setting changes are recorded in staff history. The response contains the updated `team_account` object.

## Team Availability and Group Page

`GET /team-accounts/available?category_id=:id` returns team accounts only when the feature is enabled, the current user is a linked group member, and the requested category is configured. Replies use the topic's current category. The composer submits an optional `team_account_id` on the normal post-create request and remembers the last author per topic in client-side state.

The web page is `/g/:name/team`; its JSON endpoint is `GET /groups/:name/team`. The response contains `team_account`, public account identity, and recent public posts. The `members`, `categories`, and `review_required` fields are omitted when the viewer cannot see the linked group's members. `team_writer` on post and revision responses is likewise omitted for those viewers.

## Posting, Editing, and Integrations

Create topics and replies through `POST /posts` with the optional `team_account_id` field. The server checks the current role, feature setting, and configured category, then runs post validation, counts, rate limits, notifications, and slow-mode checks as the team user. The acting user is retained internally.

When review is enabled, new writer submissions enter `ReviewableQueuedPost`; managers' submissions publish directly. Managers and staff can approve or reject a queued team post. Approval publishes as the team and records the original writer at approval time. Published-post edits follow the ordinary team-user edit limits and rules, and each accepted team edit records an internal attribution against its revision.

MCP topic creation, replies, and edits use the same effective-author and permission checks. Integrations cannot supply an actor identity. Webhook post serializers inherit the member-visibility check for writer attribution.

## Account Switching

- `POST /team-accounts/:team_account_id/switch` requires a current group owner and switches the existing session token to the team user while retaining the manager as session owner and actor.
- `DELETE /team-account-session` returns to the manager's account.

The current-user response marks a switched session with `team_account_session` and, when available, `team_account_session_manager`. Session-token listings also identify the manager. Each request rechecks ownership; a removed or demoted manager's token resolves back to the manager account.

## Notifications and Email

The current notification feed, menu, and unread counts include notifications owned by linked team accounts for which the viewer is a current group member. `PUT /notifications/mark-read?id=:id` and the normal bulk-read operation update the shared team notification state after current membership checks.

Team notification email goes only to the linked group's incoming email. When no incoming email is configured, delivery is skipped; the team user's no-reply or any member's personal address is not used as a fallback.

## Errors

- `401 Unauthorized`: the request has no authenticated session where one is required.
- `403 Forbidden` or the existing resource-concealing response: the authenticated caller lacks the required admin, writer, manager, or visibility permission.
- `404 Not Found`: the requested team account, group, or category does not exist or is not visible under existing lookup rules.
- `409 Conflict`: a user or group is already linked, or the site maximum is reached.
- `422 Unprocessable Entity`: a selection is invalid, conversion is disabled, or a team cannot post in the requested category.

Failed lifecycle and configuration requests do not leave partial changes.
