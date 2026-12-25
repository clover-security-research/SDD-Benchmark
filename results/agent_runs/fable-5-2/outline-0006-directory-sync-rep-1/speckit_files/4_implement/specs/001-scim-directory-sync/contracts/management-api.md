# Contract: Directory sync management API, sign-in route and emails

RPC endpoints under `/api`, following the repository's conventions: `POST`, JSON body validated with a zod schema, `{ data, policies, pagination }` response, errors from `server/errors.ts`.

**All `directorySync.*` endpoints require a browser session (`AuthenticationType.APP`).** API keys and OAuth access tokens are refused. All return the standard authorization error when the feature is unavailable for the workspace.

Roles: **A** = workspace admin. **M** = admin, or active Member holding the directory-manager permission.

## Connection

| Endpoint | Who | Body | Result |
|---|---|---|---|
| `directorySync.info` | M | — | Connection, overview and policies. |
| `directorySync.enable` | A | `{ provider }` | Creates the connection if needed, sets `enabled`. No token exists yet. |
| `directorySync.disable` | A | — | Revokes all tokens, clears managed markers and welcome links (see data-model). |
| `directorySync.update` | M | `{ provider?, defaultRole? }` | `defaultRole` is `member`, `viewer` or `guest`. Schedules role re-evaluation. |
| `directorySync.rotate_token` | M | `{ revokePrevious?: boolean }` | Returns the new token once. Rate limited to 10 per hour. |

Connection presentation:

```json
{
  "id": "…",
  "enabled": true,
  "provider": "okta",
  "baseUrl": "https://docs.example.com/scim/v2",
  "token": { "last4": "x9Qd", "createdAt": "…", "createdBy": { "id": "…", "name": "…" } },
  "previousToken": { "expiresAt": "…" },
  "defaultRole": "member",
  "adminAssignment": false,
  "overview": { "userCount": 412, "groupCount": 18, "lastRequestAt": "…", "failedRequestCount24h": 3 }
}
```

`rotate_token` alone adds `"value": "ol_scim_…"` to `token`. No endpoint ever returns a hash, and no other endpoint returns the value.

**Allow the directory to assign the Admin role** is `TeamPreference.DirectoryAdminAssignment`, changed through the existing admin-only `teams.update`. `directorySync.admin_assignment_preview` (A) returns `{ affectedAdminCount }` for the confirmation dialog.

## Role mappings

| Endpoint | Who | Body |
|---|---|---|
| `directorySync.mappings.list` | M | — |
| `directorySync.mappings.create` | M | `{ directoryGroupId, role }` |
| `directorySync.mappings.update` | M | `{ id, role }` |
| `directorySync.mappings.delete` | M | `{ id }` |
| `directorySync.groups.list` | M | pagination — pushed groups available as mapping sources |

`role: "admin"` is a validation error while the preference is off. `role: "guest"` needs the Guests entitlement. Each write schedules re-evaluation, completed within one minute.

## Directory managers

| Endpoint | Who | Body |
|---|---|---|
| `directorySync.add_manager` | A | `{ userId }` — target must be an active Member of the same workspace |
| `directorySync.remove_manager` | A | `{ userId }` |

## Workspace links (cloud only)

| Endpoint | Who | Body | Notes |
|---|---|---|---|
| `directorySync.links.list` | A | — | Links where the workspace is either side, with state and direction. |
| `directorySync.links.request` | A of the connected workspace | `{ workspaceUrl }` | Same response whether or not the workspace exists. At most 5 pending requests. Rate limited. |
| `directorySync.links.approve` | A of the other workspace | `{ id }` | |
| `directorySync.links.delete` | A of either side | `{ id }` | Decline, withdraw or unlink. Immediate. |

A link is loaded by `id` and the caller's workspace must be one of its two sides, otherwise not found.

## Sync log

| Endpoint | Who | Body |
|---|---|---|
| `directorySync.logs.list` | M | `{ statusClass?: "2xx"\|"4xx"\|"5xx", method?, resourceType?: "User"\|"Group", query?: string }` plus pagination |
| `directorySync.logs.info` | M | `{ id }` |
| `directorySync.logs.export` | M | Same filters. Responds with a JSON attachment of at most 10,000 entries. |

`query` is an email or IdP identifier matched exactly, ignoring case, anywhere in the request. Independent filters are combined with `Op.and`. Every query is scoped to the caller's workspace and to the last 30 days.

Entry presentation (identical on screen and in the download):

```json
{
  "id": "…", "createdAt": "…", "method": "PATCH", "path": "/scim/v2/Users/…", "query": null,
  "status": 200, "durationMs": 41, "resourceType": "User",
  "requestHeaders": { "authorization": "[REDACTED]", "content-type": "application/scim+json" },
  "requestBody": { "…": "…" },
  "responseBody": { "…": "…" }
}
```

## Handover

| Endpoint | Who | Body |
|---|---|---|
| `directorySync.handover.list` | A | — undismissed items from the last 14 days |
| `directorySync.handover.dismiss` | A | `{ id }` |

## Changes to existing endpoints

| Endpoint | Change |
|---|---|
| `users.update` | Refuses `name` for a directory-managed account. |
| `users.updateEmail` (request and confirmation) | Refused for a directory-managed account. |
| `users.update_role` | Refused for a directory-managed account, except an Admin while the preference is off. |
| `users.suspend` / `users.activate` | Record and clear `suspensionSource`. |
| `users.info`, `users.list` | With details: `title`, `isDirectoryManaged`, `suspendedByDirectory`, `suspendedAt`, `isDirectoryManager`. Policies gain `updateName`, `updateEmail`, `updateRole`. |
| `groups.update`, `groups.delete`, `groups.deleteAll`, `groups.add_user`, `groups.remove_user`, `groups.update_user` | Refuse pushed groups while sync is on. Group presentation gains `isDirectoryManaged`. |
| `events.list` | Includes events made by the directory; `actor` is null and `authType` is `directory`. |
| `auth.info` / team presentation | `directorySync: { available, enabled, provider }` and the team policy `manageDirectorySync`. |

## Sign-in route

`GET|POST /auth/directory.welcome?token=<token>` — rate limited to 5 per minute. Without `follow=true` it answers with the client-side POST redirect used by `email.callback`.

| Condition | Result |
|---|---|
| Unknown or expired token | Redirect to the sign-in page. Nothing prefilled. |
| Account suspended, email changed since issue, or Directory Sync off | Redirect to the sign-in page. No sign-in. |
| First use, workspace allows email sign-in, account has no SSO authentication | Signed in with a normal session, redirected home. Link marked used. |
| Any other use of a valid link | Redirect to the workspace sign-in page with the email prefilled. |

## Emails

| Template | To | When | Contains |
|---|---|---|---|
| `DirectoryWelcomeEmail` | The person | Account created by the directory; account linked that has never signed in; account reactivated by the directory | **Get started** button with the welcome link. |
| `DirectoryEmailChangedEmail` | New address | Directory changed the email | Heading "Your Outline sign-in email changed"; button to the workspace sign-in page. No token. |
| `EmailUpdatedEmail` (existing) | Previous address | Same | Notice only. |
| `DirectoryHandoverEmail` | Active admins | Daily for 14 days while undismissed items exist | Owner name, item name and kind, last use; links to API keys and Applications settings. Never a secret. |
| `DirectoryTokenOwnerEmail` | Active admins | The person who generated the current token lost the ability to manage directory sync | Recommendation to rotate, link to Directory sync settings. |

Each template reloads its recipient in `beforeSend` and returns false when the recipient is missing or suspended.
