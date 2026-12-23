# Team Accounts HTTP and Serialization Contract

This document defines the proposed server contract for web and mobile clients. Routes and field names are design-level proposals for implementation; preserve Discourse's existing authentication, CSRF, response, and serializer conventions when mapping them into controllers.

## Site Settings

| Setting | Type | Default | Behavior |
|---|---|---:|---|
| `team_accounts_enabled` | boolean | `false` during beta | Hides team controls and rejects team-account operations while disabled; does not delete configuration or content. Product rollout changes the default to enabled at general availability. |
| `max_team_accounts` | integer | `10` | Maximum team-account records per site. Server checks it transactionally during conversion. |

## Administrator Conversion and Reversion

### Convert an existing account

`POST /admin/users/{user_id}/team-account`

Request:

```json
{
  "group_id": 42,
  "category_ids": [3, 8]
}
```

The caller must be a site administrator. The operation is refused if the feature is disabled, the cap has been reached, the user is already a team account, or the group already backs another team account. It preserves the user's public identity and content, changes its email destination, removes direct-authentication credentials, and revokes existing sessions.

Success returns `201 Created` with the team configuration and user identity. Credentials, tokens, provider secrets, and session secrets are never included. Domain errors use the repository's standard JSON error format with a useful human-readable explanation.

### Revert a team account

`DELETE /admin/users/{user_id}/team-account`

Request:

```json
{
  "email": "community-recovery@example.org"
}
```

The caller must be a site administrator. Reversion removes team-only configuration, keeps the same user and its content, leaves it passwordless, and assigns the supplied recovery email through the normal email validation/change flow. Existing queued and published content remains associated with that user. Success returns `204 No Content`.

## Team Configuration and Account Switching

### Read/update team settings

`GET /team-accounts/{team_account_id}` and `PUT /team-accounts/{team_account_id}`

The team configuration can be read in the group Team area wherever the group's existing visibility rules permit that data. Only a current manager (group owner) or staff may change team categories and review-before-publish. Proposed update body:

```json
{
  "category_ids": [3, 8],
  "review_before_publish": true
}
```

Category IDs are validated together and replaced atomically. A successful update returns the saved team configuration. Review-setting changes create staff-visible audit history.

### Switch into and back from a team

`POST /team-accounts/{team_account_id}/session` starts a switched session for a current group owner. The response identifies the team account as the active user and indicates that a switch-back action is available. The server stores the initiating manager linkage and applies ordinary session lifetime and persistence rules.

`DELETE /team-account-session` ends the switched session and restores the linked manager's personal session, returning `200 OK` with the restored current-user/session representation. Both operations re-check the manager's current group-owner role. A removed owner or invalid/expired session cannot continue acting as the team.

Session history identifies both the manager and team identity. The team user cannot start a direct session through normal login or identity-provider flows.

## Posting, Editing, and Review

- Composer data exposes eligible team author choices only to current group members and only for configured categories. The server independently verifies team membership and category on submission.
- Submitting a team post sends the team identity as the effective author and retains the acting writer in private attribution data. Permissions, limits, post counts, notifications, and slow mode are evaluated for the team identity.
- Editing a published team post uses existing edit constraints for the team and stores the acting editor in revision history. It does not enter the new-post review queue.
- When review is enabled, writer-created content creates a pending reviewable visible to team managers and staff. Manager-created content publishes directly. Approval publishes as the team and carries original writer attribution forward; rejection does not publish content.
- A stale membership state is never accepted as authorization; every create, edit, review, settings, notification, and switch request checks current group roles.

## Shared Notifications

`GET /team-accounts/{team_account_id}/notifications` returns the team's notification list and unread count to current writers/managers. `PUT /team-accounts/{team_account_id}/notifications/{notification_id}/read` and the corresponding bulk mark-read operation update the team-owned notification record, so all team members observe the same read state.

The endpoint must not reveal team notifications to non-members. Notification emails are sent to the configured incoming email address stored on the team identity, falling back to `SiteSetting.notification_email` if none is configured.

## Attribution and Visibility

The following proposed field can be added to post and recent-group-post representations:

```json
{
  "team_attribution": {
    "writer": {
      "id": 17,
      "username": "writer_name",
      "name": "Writer Name"
    },
    "last_editor": {
      "id": 19,
      "username": "editor_name",
      "name": "Editor Name"
    }
  }
}
```

`team_attribution` is omitted for a viewer who cannot see the associated group's members. It is also omitted when the post is not authored by a team identity or the required attribution is unavailable. The public `user_id`/author remains the team user.

The group show response may include team categories, review setting, and recent team posts in a Team area, subject to the same group visibility rules as existing member and post data. The Team area must not grant membership visibility or access to private categories.

Webhook post/edit serialization follows the same conditional rule: include attribution only when the webhook delivery context has an authorized viewer scope for that group's members; when no such scope can be established, omit attribution. Existing webhook payload fields remain backward compatible.

## Error and Status Behavior

- `401` for unauthenticated operations that require a user session.
- `403` for authenticated users who lack the current group role or administrator permission.
- `404` where existing Discourse authorization conventions conceal resource existence.
- `422` for invalid categories, conflicting user/group links, invalid recovery email, disabled feature, or reached account limit.
- `201` for conversion, `200` with representation for reads/updates/switch-back, and `204` for successful reversion without a response body.

Use Discourse's existing API error envelope, CSRF checks, and status conventions when implementing these operations.
