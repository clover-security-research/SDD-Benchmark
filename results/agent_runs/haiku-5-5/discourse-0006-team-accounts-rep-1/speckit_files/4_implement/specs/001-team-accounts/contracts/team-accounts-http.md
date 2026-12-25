# Contract: Team Accounts HTTP and API surface

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

This contract covers the new endpoints and the changed behaviour of existing endpoints. Discourse's JSON API is the standard Rails `*.json` surface; this feature adds no JSON:API Kit resources (see research §14).

Conventions (CLAUDE.md): `201` when creating, `200` with a body when the client needs confirmation data, `204` for successful actions with no data. All state-changing routes are `POST`, `PUT` or `DELETE`. Every endpoint is gated by `Guardian` rules and returns `403` for unauthorised callers and `404` for team accounts that are not visible to the caller.

When `team_accounts_enabled` is off, every endpoint in this contract returns `404`, and no team UI or team option is offered.

## Admin

### Convert an account to a team account

`POST /admin/team-accounts.json` (admin only)

Request:
```json
{ "user_id": 123, "group_id": 45, "category_ids": [7, 9] }
```

- `201 Created` with `{ "team_account": { "id", "user_id", "group_id", "category_ids", "review_before_publish" } }`
- `422` when: the account is already a team account; the group already backs a team; the site is at `team_accounts_max_count`; the group is not a valid team group (FR-005, FR-007).

Side effects (service `TeamAccounts::Convert`): clears password and second factors, replaces email, ends all sessions, writes a `StaffActionLogger` entry (SC-008).

### Revert a team account

`DELETE /admin/team-accounts/:id.json` (admin only)

- `200 OK` with `{ "password_reset_required": true }` so the admin UI prompts for a new email address and sends a reset (FR-006).
- `422` when the account is not a team account.

Side effects (service `TeamAccounts::Revert`): removes the `team_accounts` row; the database cascade removes its categories, its switch rows and its attribution rows (`team_post_attributions`), so posts keep their author but no longer record the team (tasks.md Notes, decision 3); a `StaffActionLogger` entry is written.

## Team settings (managers and staff)

### Read the team

`GET /team-accounts/:id.json`

Returns the team account summary for managers and staff only (FR-041). Writers and community members receive `403`.

```json
{
  "team_account": {
    "id": 1,
    "user": { "id": 1, "username": "Support" },
    "group": { "id": 45, "name": "support-team", "incoming_email": "support@example.com" },
    "category_ids": [7, 9],
    "review_before_publish": true,
    "writers": [{ "id": 2, "username": "alice", "manager": false }],
    "managers": [{ "id": 3, "username": "bob", "manager": true }],
    "recent_posts": [
      { "post_id": 101, "topic_id": 55, "created_at": "...", "writer": { "id": 2, "username": "alice" } }
    ]
  }
}
```

- `writers`, `managers` and `recent_posts[].writer` are included only for managers and staff (FR-041). A team group whose member list is private is shown with those fields omitted for non-members (US8 scenario 4).

### Update the team's settings

`PUT /team-accounts/:id.json` (managers and staff)

Request:
```json
{ "category_ids": [7, 9], "review_before_publish": true }
```

- `200 OK` with the updated team account.
- `403` for writers and non-members (FR-012).
- Changes to `review_before_publish` are logged with `StaffActionLogger` (SC-008). Turning it off does not change queued posts (FR-030).

Membership is not changed here. Writers and managers are added and removed through the existing group membership endpoints for the team group (FR-010, FR-012), which already log via `GroupActionLogger` (FR-013).

## Switching

### Switch the browser into the team account

`POST /team-accounts/:id/switch.json` (managers only)

- `200 OK` with `{ "current_user": { "id", "username", "team_account": { "id", "username" } } }`.
- `403` for writers, members who are not managers, and anyone when the team has no group.
- Creates or updates the `team_account_switches` row for the current login (FR-031).

### Switch back

`POST /team-accounts/switch-back.json`

- `200 OK` with the manager's own `current_user`. Removes the switch row (FR-033).
- `204 No Content` is not used because the client needs the restored user to update the page.

### Switched-session banner data

The current user payload (`/session/current.json` and the preloaded current user) includes `team_account_switch: { team_account: { id, username }, master_user_id }` only while the session is switched. The banner text is "You are working as [team] — Switch back" (FR-033).

## Posting as the team

### Create a topic or reply as the team

`POST /posts.json` (existing endpoint, new optional parameter)

Additional request parameter:
- `team_account_id` (integer, optional): acts as the team account for this request. The caller must be a writer or manager of that team (FR-043). Without it, behaviour is unchanged.

Responses:
- `201 Created` with the post. `post.user` is the team account. `post.team_written_by` is included only for managers and staff (FR-040).
- `201 Created` with a queued-post response when review before publish is on and the caller is a writer (FR-025). The response indicates the post is pending review; it does not include the post body to the community.
- `403` when the caller is not a writer or manager of that team, or the team has no group.
- `422` with the team account's own refusal messages when the team account is limited or cannot post in the topic (edge cases). A writer removed from the team mid-compose gets `403` with the message that they are no longer on the team, and no post is created.

Rate limits and slow mode are those of the team account (FR-017).

### Edit a team post

`PUT /posts/:id.json` (existing endpoint, unchanged request shape)

- The Guardian now allows the edit for a writer or manager of the post's team, evaluated with the team account's edit rules (FR-020, FR-021).
- Edits by a writer publish immediately and are never queued (FR-029). A small edit inside the grace period is folded into the post without a new revision.
- Revision history records the writer as editor (FR-022).
- `409` on concurrent edits follows the existing edit-conflict behaviour (edge case).

### Read the raw text for editing

`GET /posts/:id.json` (existing endpoint)

- The `raw` field of a team post is returned only to writers and managers of that team (FR-023). Others receive the post with raw omitted, as they do for any restricted post.

## Notifications

### List team notifications

`GET /notifications.json?team_account_id=:id`

- Returns the team account's notifications using the existing notification shape (title, excerpt) (FR-036).
- Callers who are not writers or managers of the team receive an empty list, not an error (US7 scenario 3).

### Mark team notifications read

`PUT /notifications/mark-read.json` with `team_account_id` (existing endpoint, new optional parameter)

- Marks the team account's notifications read for the team account and so for every team member's Team tab (FR-037).
- `204 No Content`.

### Badge count

The existing unread count returned with personal notifications includes team notifications for teams the caller belongs to (FR-038).

## Webhooks and API consumers

- Team post payloads include the writer only when the consumer's API key has the scope for team writer data (FR-042).
- The writer is included in API post data only for callers who may see the "written by" line (FR-042).

## Errors and messages

All user-facing messages are added to `config/locales/server.en.yml` with `team_accounts.*` keys and placeholders, not split strings. Messages include: limit reached, group already backs a team, no longer on the team, team account cannot post here, approval refused (topic closed or lost permission).
