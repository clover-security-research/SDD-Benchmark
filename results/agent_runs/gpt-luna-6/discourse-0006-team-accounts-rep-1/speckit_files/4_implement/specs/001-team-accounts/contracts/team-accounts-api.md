# Team Accounts API Contract

This contract extends Discourse's authenticated JSON API. All mutations require the normal CSRF/API authentication protections and current server-side authorization. JSON response envelopes follow the existing serializers and `success_json`/`render_json_error` conventions. The endpoint paths below are proposed core routes for implementation; they are not a new JSON:API Kit surface.

## Site configuration

Use existing admin site-setting APIs for:

- `team_accounts_enabled` (boolean; beta default `false`, general-availability default `true`)
- `max_team_accounts` (integer; initial default `10`)

Changing either setting does not silently convert or revert existing users. Conversion fails atomically when disabled or when the configured maximum is reached.

## Convert and revert (staff only)

### `POST /admin/users/{user_id}/team-account.json`

Request:

```json
{
  "team_account": {
    "group_id": 42,
    "category_ids": [3, 8]
  }
}
```

Success returns the team association and selected category IDs. The operation preserves the existing user ID/public identity, sets the designated email, removes direct credentials, revokes sessions, and records the acting staff user. Direct authentication as a team user is rejected across password, email-link, external-provider, SSO, and API-key paths. Reject with `403` for non-staff, `422` for disabled/over-limit/ineligible/duplicate associations, and leave all state unchanged on failure.

### `DELETE /admin/users/{user_id}/team-account.json`

Staff-only. Removes the team association and categories, ends switched sessions, leaves the account without a password, and records the reversion. It does not assign a new email or create a password; staff use the ordinary email update and password-reset flow afterward.

## Team configuration

### `GET /g/{group_name}.json`

When the group is connected to a team account, the group serializer includes a `team_account` object for users allowed to see the relevant group information. It contains the team user identity, `category_ids`, and `review_before_publish`. Contributor information remains hidden unless `can_see_group_members?` passes.

### `PUT /groups/{group_name}/team-account.json`

Request:

```json
{
  "team_account": {
    "category_ids": [3, 8],
    "review_before_publish": true
  }
}
```

Authorized group managers or staff may update these fields. Group ownership/membership administration continues through existing group endpoints. Reject categories the team cannot use or IDs outside the permitted input schema; persist the setting change and staff/group audit record.

## Team authoring

### `POST /posts.json`

Existing post request fields remain unchanged. Add optional `team_account_id`:

```json
{
  "raw": "A team-authored post",
  "category": 3,
  "team_account_id": 17
}
```

The server derives the human actor from the authenticated session (including the initiating manager for a switched session) and verifies current membership, configured category, account state, and team permissions. It ignores/rejects unknown or unauthorized team IDs. Public post/topic author is the team user. The response includes contributor attribution only when the viewer may see the group's member list.

With a team review policy enabled, a writer's new topic/reply follows the existing reviewable queue and is absent from public post listings until approval. Manager/staff submissions publish directly. Edits to published team posts use the existing `PUT /posts/{post_id}.json` endpoint and normal team edit rules; no category eligibility is required after a move.

The existing review queue endpoints are reused. A reviewable response identifies the team identity and provides submitter attribution only to authorized group-member viewers and reviewers. Approval publishes as the team and preserves the original submitter; rejection publishes nothing.

## Switch into and back from a team account

### `POST /team-accounts/{team_account_id}/session.json`

Starts a typed team session for a current group owner. Success updates the authenticated session's effective user to the team and returns the active account identity plus a return action. The initiating manager remains recorded in the session and its history. Staff who are not group owners do not receive an exception to this role check.

### `DELETE /team-accounts/session.json`

Ends the switched identity and resumes the manager's own account. The operation is idempotent when no team switch is active. The response identifies the resumed account. Normal session expiry, remembered-session, token rotation, and revocation semantics apply.

## Notifications

### `GET /notifications.json`, `GET /notifications.json?recent=true`, `GET /notifications/totals.json`

For a personal session, return the personal feed plus notifications belonging to team accounts for which the user is currently a writer or manager. Preserve existing pagination, filters, serializer shape, and combined unread-count semantics. Team notification rows carry their team source identity so a client can distinguish their origin without exposing a contributor.

### `PUT /notifications/mark-read.json`

A notification ID may refer to the member's own notification or a notification owned by an accessible team account. Reading a team notification updates its canonical read state for the team. Reject IDs outside these scopes. If the group has a configured incoming email, send team notification email there; otherwise do not redirect it to any writer's personal email.

## Group Team area and activity

Existing `GET /g/{group_name}/posts.json` remains permission-gated. For a connected team group, include team-authored recent posts and contributor identity only for viewers allowed to see group members. `GET /g/{group_name}.json` exposes team categories/review configuration under the same group visibility rules. External integrations use these same routes and must receive identical authorization and field visibility.

## Error and authorization behavior

- `401`: unauthenticated operation.
- `403`: authenticated user lacks current staff/group role or requested visibility.
- `404`: unknown/inaccessible account, group, or post according to existing Discourse concealment behavior.
- `422`: invalid state transition, disabled feature/limit, invalid category, or validation failure.

Every mutation rechecks group membership/ownership and team-account association at request time; cached frontend role/category data is advisory only.
