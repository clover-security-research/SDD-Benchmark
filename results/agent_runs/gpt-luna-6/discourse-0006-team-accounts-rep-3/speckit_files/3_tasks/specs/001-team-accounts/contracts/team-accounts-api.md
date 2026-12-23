# Team Accounts API Contract

This document describes the proposed shared server contract for web, mobile, REST clients, and supported integrations. Route names are design proposals; implementation may align them with adjacent Discourse route conventions while preserving the authorization and response semantics below.

## Authorization Rules

- Conversion and reversion require site-admin authorization.
- A current group member may post as the linked team in configured categories and edit any post authored by that team, subject to the team's ordinary post-edit limits and locked-post rules.
- A current group owner may additionally configure team categories/review behavior and switch into the team account.
- Staff may configure categories/review behavior and approve/reject queued team posts as allowed by existing review permissions.
- Every write re-derives membership/ownership from current group data. A client-supplied team ID, role, or attribution is never proof of access.
- Team writer identity, team roster, and recent-post writer data are returned only when the viewer may see the linked group's member list.
- Converted team users are denied all direct authentication flows, even if the site setting is disabled. Manager switching is an authenticated team action and retains the manager as the session actor.

## Lifecycle and Configuration

### Convert an account

`POST /admin/team-accounts`

Request:

```json
{
  "user_id": 314,
  "group_id": 52,
  "category_ids": [7, 11]
}
```

The group must exist before linking; an admin may create it through the ordinary group-management API/UI, retaining its selected membership and visibility settings. Conversion preserves the existing user identity/history, clears usable sign-in credentials, replaces the email with the group's incoming address or the configured no-reply address, revokes existing sessions, and records staff history.

Success returns `201 Created` with the team account's public identity, group, configured categories, and review setting. It does not return credentials. Disabled feature, exhausted limit, or already-linked account/group returns a validation/conflict error and leaves account/group state unchanged.

### Update team configuration

`PATCH /team-accounts/{team_account_id}`

Request fields are independently optional:

```json
{
  "category_ids": [7, 11],
  "review_required": true
}
```

Requires manager or staff authorization. Category and review changes take effect for subsequent submissions. A review-setting change is recorded in staff history. Returns the updated configuration visible to an authorized viewer.

### Revert a team account

`DELETE /admin/team-accounts/{team_account_id}`

Requires site-admin authorization. Removes the team association and preserves the user and posts. The account remains without a password and old social/SSO credentials are not restored. After a new email is set, an admin may send the ordinary password reset. Success returns `204 No Content`; the action is recorded in staff history.

## Team Availability and Group Page

The composer receives or requests team identities available to the current user for a category. A proposed read operation is:

`GET /team-accounts/available?category_id={id}`

It returns only teams for which the current user is a member/owner, the feature is enabled, and the category is configured. For topic replies, the server checks the topic's current category. UI remembering of the last selected author is client state scoped per topic; it is not authorization state.

The Team page is available under the linked group, proposed as `/groups/{group_name}/team`. It returns roster, writers/managers, categories, review setting, and recent team posts with writer identity only to a viewer allowed to see group members. Other viewers receive no private roster or attribution fields.

## Posting and Editing

Use the shared post APIs (`POST /posts` and the existing post update operation). Add an optional `team_account_id` field to a create request:

```json
{
  "topic_id": 901,
  "raw": "Our team response...",
  "team_account_id": 88
}
```

For a new topic, the same field is supplied with the normal category/topic creation fields. When omitted, the authenticated user remains the author. When present, the server verifies current writer/manager membership, configured category, feature enablement, and team posting eligibility. The post's public `user` is the team account; rate limits, permissions, count, slow mode, and notifications are evaluated as the team. The authenticated member is stored as the internal actor.

If writer review is enabled, a new writer submission returns the existing queued-post representation and remains unpublished. Managers' new submissions publish directly. Approval publishes as the team at approval time; rejection leaves it unpublished. Edits to published team posts use ordinary edit responses and are not queued. Editing is allowed outside currently configured team categories, subject to the team's normal edit eligibility.

Post and edit responses may include a team writer attribution object only when the response viewer is allowed to see group members. Public author identity always remains the team user. The same rules apply to serializer responses, revision history, webhook/event payloads, and MCP output. Integrations use the shared server authorization policy and cannot set an actor identity themselves.

## Account Switching

`POST /team-accounts/{team_account_id}/switch`

Requires a current group owner. It changes the resolved working account to the team user while retaining the authenticated manager as the session owner/actor. The response includes current-user/session metadata indicating the team identity and the manager-owned return action. Standard session expiry and remember-me behavior apply.

`DELETE /team-account-session`

Returns the manager to their own account and removes the team working context. A switched session history entry identifies the manager who initiated it. A removed/demoted manager cannot start another switch; existing request authorization rechecks membership.

## Team Notifications

The normal notification feed includes the team's notifications for each current writer/manager and contributes their unread count to the menu total. A mark-read operation changes the notification owned by the team account, so the read state is shared by current team members. Feed and mark-read access require current membership at request time.

Notification emails are sent to the linked group's configured incoming email address only. With no configured address, on-site feed entries still work and no personal address is substituted.

## Error Semantics

- `401 Unauthorized`: no authenticated user/session.
- `403 Forbidden` or the existing resource-concealing not-found response: authenticated caller lacks the required admin, writer, manager, or member-list visibility capability.
- `404 Not Found`: team/group/post does not exist or is not visible under existing resource lookup rules.
- `409 Conflict`: team account/group already linked or site maximum reached.
- `422 Unprocessable Entity`: invalid account/group/category selection, team ineligible to post, team unavailable in the requested category, or conversion disabled by site setting.

All error responses leave the requested lifecycle/configuration/post state unchanged.
