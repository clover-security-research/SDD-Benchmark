# Contract: HTTP API

**Feature**: `001-access-requests` | Base path: `/api/access-requests` | Format: JSON

Registered through `routing.RouteRegister` with swagger annotations (regenerate with
`make swagger-gen`). Shapes refer to [data-model.md](../data-model.md).

## Common rules

- Every endpoint except the Slack action endpoint requires a signed-in **human user**
  (`middleware.ReqSignedIn`; anonymous, service-account, API-key and render identities get `403`).
- When the toggle `accessRequests` or `[access_requests] enabled` is off, every endpoint answers
  `404`. When the org switch is off, request creation and preview answer `404`; reading, revoking and
  giving up existing requests still work.
- Authorisation is evaluated per call by the service (`Eligibility`), against current state
  (FR-016), excluding authority held only through an active grant (FR-017).
- A caller who may not view a request gets `404` (not `403`), so request UIDs cannot be probed.
- Request bodies are size-limited; unknown fields are rejected.
- Errors use Grafana's standard error body (`message`, `messageId`, `statusCode`). `messageId`
  values are prefixed `accessrequests.`.

| Status | Meaning |
|---|---|
| 400 | Validation failed (`accessrequests.invalid-*`, `home-mismatch`, `duration-too-long` with `maxDurationSeconds`, `kind-not-allowed`, `already-has-access`, `no-eligible-approver`, `secrets-required`, `destination-not-allowed`) |
| 403 | Signed in but not permitted to perform this action on a request they can view |
| 404 | Feature off, target/request not found, or not viewable by the caller |
| 409 | Already decided / duplicate pending request (body contains the existing request view) |
| 429 | Per-user rate limit reached |

## Views

`RequestView` is one of two shapes, chosen by the server from the viewer (FR-007):

```jsonc
// view = "limited" — requester or previewer without access to the target
{
  "uid": "…", "view": "limited", "state": "Pending",
  "kind": "resource", "targetKind": "dashboard", "level": "Edit",
  "durationSeconds": 14400, "justification": "…",          // own text only
  "summary": { "kind": "dashboard", "title": "Checkout latency",
               "approverNames": ["Jonas Berg"], "channelName": "#payments-access" },
  "grant": { "status": "active", "endsAt": "…" },           // only when one exists
  "timeline": [ { "verdict": "approve", "actorLabel": "Jonas Berg", "channel": "slack", "at": "…" } ],
  "actions": { "canCancel": true, "canExtend": false, "canGiveUp": false }
}

// view = "full" — eligible approvers and org admins of the owning org
{
  "…everything above…": "",
  "view": "full",
  "orgId": 1, "targetUid": "…", "home": { "kind": "folder", "uid": "…" },
  "requester": { "name": "…", "login": "…", "email": "…" },
  "requiredApprovals": 2, "approvalsCounted": 1,
  "summary": { /* ResourceSummary (full) */ },
  "actions": { "canDecide": true, "canRevoke": false, "decideBlockedReason": null }
}
```

The limited shape never contains: description, tags, folder path, contained dashboards, data source
connection details, logins, emails or Slack channel ids.

## Requests

### `GET /preview`

Query: `kind`, `targetKind`, `targetUid`, optional `orgId`, optional `contextDashboardUid`
(for `kind=role`).

`200`:

```jsonc
{
  "orgId": 2, "crossOrg": true,
  "home": { "kind": "folder", "uid": "…" },      // kind and UID only, so the client can state it on submit (FR-011)
  "summary": { /* limited or full */ }, "view": "limited",
  "levels": ["View", "Edit", "Admin"],
  "defaultDurationSeconds": 3600, "maxDurationSeconds": 28800,
  "permanentAllowed": false,
  "existingRequestUid": null,                    // caller's own pending request for the same access
  "available": true, "unavailableReason": null   // e.g. role elevation refused for this user
}
```

`404` when the target does not exist, the feature is off for the owning org, cross-org is not
allowed, or the UID is ambiguous across orgs. Stores nothing. Rate limited (`429`).

### `POST /`

```jsonc
{
  "kind": "resource", "targetKind": "dashboard", "targetUid": "…", "orgId": 1,
  "level": "Edit", "durationSeconds": 14400, "justification": "…",
  "home": { "kind": "folder", "uid": "…" },      // must equal the derived home (FR-011)
  "contextDashboardUid": null                    // role elevation only
}
```

`201` → `RequestView`. May already be `Approved` when on-call auto-approval applied.
`409` with the existing `RequestView` for a duplicate pending request.

### `GET /`

Query: `scope` = `mine` (default) | `inbox` (pending requests the caller may decide) | `org`
(standing org admins only), `state` (repeatable), `limit` (≤ 100), `page`.
`200` → `{ "items": [RequestView…], "totalCount": n }`. Each item is shaped for the caller.

### `GET /:uid`

`200` → `RequestView`; `404` if not viewable.

### `POST /:uid/cancel`

Requester only, while `Pending`. `200` → `RequestView`.

### `POST /:uid/decisions`

```jsonc
{ "verdict": "approve" | "deny", "source": "web" | "email" }
```

`source` only labels the channel (web vs. link followed from an email); it grants nothing.
`200` → `RequestView`. `403` when the caller can view but is not eligible (requester, lost
eligibility, standing role below the requested role for elevation, authority only through a grant).
`409` when already decided or the caller already decided.

### `POST /:uid/revoke`

Eligible approvers and standing org admins. Ends the grant immediately. `200` → `RequestView`
(`Revoked`). `409` if there is no active grant.

### `POST /:uid/give-up`

Grant holder only. Same effect as revoke, reason `given_up`.

### `POST /:uid/extend`

```jsonc
{ "durationSeconds": 3600, "justification": "…" }
```

Requester only. Creates a new request linked to the grant. `201` → the new `RequestView`.

## Policies

`:homeKind` ∈ `org` | `folder` | `team` | `datasource`; for `org` use `:homeUid` = `-`.

### `GET /policies?elevationEnabled=true`

Standing org admins, own org only (TD-6). Lists the policies of the folders that are enabled for
role elevation, for the admin page. `200` → an array of the policy shape below (each with
`own: true`). The query parameter is required and `true` is its only accepted value; anything else
answers `400`. Secret values are never returned.

### `GET /policies/:homeKind/:homeUid`

Policy managers (standing Admin of the home, or standing org admin).
`200`:

```jsonc
{
  "home": { "kind": "folder", "uid": "…" },
  "own": true,                                  // false → inherited/effective policy shown read-only
  "inheritedFrom": null,
  "approvers": { "users": [ { "uid": "…", "name": "…" } ], "teams": [ { "uid": "…", "name": "…" } ] },
  "requiredApprovals": 1,
  "defaultDurationSeconds": 3600, "maxDurationSeconds": 28800, "instanceMaxDurationSeconds": 28800,
  "allowedKinds": ["resource"],
  "allowPermanentMembership": false,
  "contactPoint": { "uid": "…", "name": "…", "buttons": true },
  "onCall": { "type": "custom", "url": "https://rota.example.com/now", "emailsPath": "oncall[].email",
              "headers": [ { "name": "Authorization", "configured": true } ],
              "apiKey": { "configured": false } },
  "elevation": { "enabled": false, "maxAutoRole": "Editor", "editable": false },
  "version": 3
}
```

Secret values are never returned (FR-033).

### `PUT /policies/:homeKind/:homeUid`

Same shape; secrets are write-only (`"value": "…"`); omitted secrets are kept **only** if the
destination is unchanged, otherwise `400 accessrequests.secrets-required`. `version` required for
updates (`409` on mismatch). Fields locked by FR-013 return `403` for non-org-admins.
`maxDurationSeconds` above the instance maximum → `400`.

### `DELETE /policies/:homeKind/:homeUid`

Removes the home's own policy (falls back to inherited). Not allowed for `org` (reset instead).
Org-admin only when `elevation.enabled` is true.

### `POST /policies/:homeKind/:homeUid/oncall/test`

Body: an `onCall` object (unsaved values allowed; stored secrets reused only for an unchanged
destination). Caller must be allowed to edit that policy's on-call source. Rate limited.
`200`:

```jsonc
{ "status": 200, "body": "…up to 64 KiB, returned as text…", "truncated": false,
  "selectedEmails": ["a@example.com"], "error": null }
```

`400 accessrequests.destination-not-allowed` when the destination is refused; no call is made.

## Org settings

### `GET /settings`, `PUT /settings`

Standing org admins.

```jsonc
{ "enabled": true, "roleElevationEnabled": true, "allowNonMemberRequests": true,
  "instance": { "maxDurationSeconds": 28800, "crossOrgAllowed": true } }   // read-only
```

### `GET /slack-bindings`, `PUT /slack-bindings/:receiverUid`, `DELETE /slack-bindings/:receiverUid`

Standing org admins. `PUT` body `{ "signingSecret": "…" }`. `GET` returns
`[{ "receiverUid", "receiverName", "configured": true, "valid": true, "requestUrl": "https://<root_url>/api/access-requests/slack/actions/<publicId>" }]`.
`valid: false` means the contact point changed since the secret was set (R-21).

## Notifications

- `GET /notifications?unread=true` → `{ "items": [ { "id", "type", "requestUid", "created", "readAt" } ], "unreadCount": n }`
- `POST /notifications/read` body `{ "ids": [..] }` or `{ "all": true }` → `204`

Only the caller's own rows.

## Boot data

The frontend settings payload gains `accessRequests: { enabled: boolean, roleElevation: boolean }`
for the current org, present only when both gates are on.
