# Contract: REST API

Base path `/api/access-requests`. JSON in and out. Handlers carry swagger annotations, so `make swagger-gen` produces the client types.

**Common rules**

- Every endpoint except the Slack one needs a signed-in human user (`ReqSignedInNoAnonymous` plus an identity type check). Service accounts, API keys, anonymous and public-dashboard sessions get `403`.
- If the toggle or instance setting is off, all endpoints return `404`. Ending grants doesn't depend on the API.
- `orgId` names the request's org and defaults to the current one. Handlers never switch the user's org.
- A request the caller may not see returns the same `404` as one that doesn't exist.
- Errors use `errutil` message IDs, listed with each endpoint. Everywhere: `404 accessrequests.not-found`, `403 accessrequests.users-only` (not a person), and `403 accessrequests.forbidden` (may not manage this policy or these settings; the same answer when the home doesn't exist).
- Data that goes with an error is under `extra`: `targetUrl`, `uid` or `outcome`.

## Requesting

### GET /target?kind=&uid=&orgId=

Options for the request page. Echoes the input and **never looks up the target**, org or policy.

```json
{
  "kind": "dashboard", "uid": "abc", "orgId": 1,
  "levels": ["View", "Edit", "Admin"],
  "durations": [3600, 14400, 28800], "maxDuration": 28800
}
```

The durations come from the instance maximum only. `400` for an unknown kind, `429` over the page limit.

### POST /

```json
{
  "orgId": 1,
  "kind": "resource",
  "target": { "kind": "dashboard", "uid": "abc" },
  "level": "View",
  "duration": "default",
  "justification": "Checking the payments error rate",
  "originDashboardUid": null,
  "home": null
}
```

- `kind`: `resource`, `team` or `elevation`. Elevation uses target `{ "kind": "org" }` and level `Editor` or `Admin`.
- `duration`: `"default"`, `"permanent"`, or seconds.
- `home`: optional. If sent and different from the derived home, `400 accessrequests.home-mismatch`.

`201` returns the [requester view](#views). It may already be `approved` by on-call.

| Status | Message ID | When |
|---|---|---|
| 400 | `accessrequests.invalid` | Shape, level, justification length |
| 400 | `accessrequests.duration-not-allowed` | Only when the caller can read the target |
| 403 | `accessrequests.cannot-request` | One generic answer: target missing, org missing or feature off there, cross-org off, kind not allowed, elevation off, or a policy limit the caller may not know about. The reason is logged |
| 409 | `accessrequests.already-has-access` | Includes the target URL |
| 409 | `accessrequests.already-pending` | Includes the existing request UID |
| 429 | `accessrequests.limit` | 20 pending or 30 per hour |

A duration of less than five minutes, or `permanent` for anything but a team, is `accessrequests.invalid`. `"default"` is the policy's default duration. For a team whose policy allows permanent membership it means permanent, except in an extension.

### GET /?scope=&state=&page=&perpage=&orgId=

`scope=mine` (default, across orgs), `inbox` (requests the caller can decide), or `org` (org admins). Returns `{ "items": [], "page": 1, "perPage": 50, "totalCount": 0 }`.

### GET /:uid

Returns the requester or approver view.

### POST /:uid/cancel

Requester only, while pending. `409 accessrequests.not-pending` otherwise.

### POST /:uid/extend

Requester only, while the grant is active. Body `{ "duration": "default", "justification": "…" }`. Creates a new linked request; same errors as `POST /`, and `409 accessrequests.grant-not-active` once the access has ended.

## Deciding

### POST /:uid/decisions

`{ "outcome": "approve" | "deny", "via": "email" }` (`via` optional). Returns the approver view.

| Status | Message ID | When |
|---|---|---|
| 403 | `accessrequests.own-request` | The requester, whatever their role |
| 403 | `accessrequests.not-eligible` | Can see the request but no longer decide it |
| 409 | `accessrequests.already-decided` | Includes the outcome |
| 409 | `accessrequests.policy-changed` | The request no longer fits the current policy; it stays pending |

There is no GET that decides.

### POST /:uid/revoke

Eligible approver (not the requester) or org admin. Body `{ "reason": "…" }`, optional.

### POST /:uid/retry

Org admin other than the requester, when the grant is `failed`. Repeats the eligibility and policy checks.

## Views

**Requester view**: `uid`, `orgId`, `kind`, `target` (kind and UID only), `level`, `duration`, `justification`, `state`, `created`, `expiresAt`, `grant` (`startsAt`, `endsAt`, `canExtend`), `timeline`, `channels` (such as `["in-app","email","slack"]`), `approvers` (display names, only if the requester is a member of the org), `nobodyCanApprove`. `targetUrl` is added once granted.

In the requester's timeline, decision makers appear by display name if the requester is a member, otherwise as "An approver". Failure details, on-call checks and delivery failures are omitted. Both views have `viewerIsRequester`, `isExtension` and `stateReason`.

**Approver view** adds: `requester` (ID, name, login, email), `home`, `summary`, `approversRequired`, `decisions`, `notified` (people, contact point name, delivery state), `grant.lastError`, `canDecide`, `canRevoke`, `canRetry`.

**summary** by kind:

- All: `kind`, `title`, `folderPath`, `description`, `tags`, `admins`
- Folder: `dashboardCount`, `dashboardTitles` (directly inside)
- Data source: `type`, `url` with user info and query string removed, `database`, `user`. Never `secureJsonData` or `jsonData`

The stored summary is shown if the target was deleted. Every other time it is rebuilt from the live target.

## Policies

Path `/policies/:homeKind/:homeUid` with `homeKind` one of `folder`, `team`, `datasource`, `org` (UID `default`). Needs **standing** Admin on the home, or org admin; org policy needs org admin.

- `GET`: `{ "own": Policy | null, "effective": Policy, "inheritedFrom": "folder-uid" | null }`. `inheritedTitle` is left out for a viewer without access to the ancestor. `inheritedFrom` is null when the org policy applies. `canDelegate` says whether the viewer may change delegation.
- `PUT`: create or replace, with `version`. `409 accessrequests.version-conflict`.
- `DELETE`: return to the inherited policy. Not for `org`.

```json
{
  "version": 3,
  "approvers": [{ "type": "user", "uid": "u1" }, { "type": "team", "uid": "t1" }],
  "requiredApprovals": 2,
  "defaultDuration": 14400,
  "maxDuration": 28800,
  "allowPermanent": false,
  "allowedKinds": ["resource"],
  "contactPoint": { "receiverUid": "r1", "integrationUid": "i1", "status": "ok", "buttons": true },
  "onCall": {
    "type": "custom",
    "schedules": [],
    "region": null,
    "url": "https://rota.example.com/now",
    "headers": [{ "name": "Authorization", "isSet": true }]
  },
  "elevation": { "delegated": false, "suspended": false }
}
```

- `status` is `ok`, `changed` (needs confirmation) or `missing`. `status`, `buttons`, `isSet` and `suspended` are read-only.
- Secrets are write-only: send `apiKey` or a header `value` to set it, omit to keep it. Changing a custom URL's scheme, host, port or path drops stored header values, and the save is refused until they are entered again.
- A custom URL that isn't allowed: `400 accessrequests.destination-not-allowed`, no call made.
- The contact point must be readable by the caller through the alerting receiver service.
- `elevation.delegated` is accepted only from an org admin and needs named approvers. A change to approvers, required approvals, contact point or on-call source by anyone else sets `suspended`.

### POST /policies/:homeKind/:homeUid/confirm

`{ "contactPoint": true, "elevation": true }`. Confirms the current contact point, or lifts a suspension. Org admin only for elevation, and for the contact point when elevation is delegated.

### POST /policies/:homeKind/:homeUid/test-on-call

Body is an `onCall` object; omitted secrets use stored ones **only if the destination is unchanged**. Returns `{ "status": 200, "body": "…", "truncated": false, "emails": [] }`. The body is capped at 64 KB, with any configured secret value replaced. Same destination rules as real lookups. `429` over 10 per minute.

### GET /contact-points

Slack integrations the caller may use: `receiverUid`, `integrationUid`, `name`, `buttons`, `buttonsUnavailableReason` (`no-signing-secret`, `no-token`, `custom-endpoint`).

## Settings and notifications

- `GET /settings`, `PUT /settings`: `{ "enabled": true, "elevationEnabled": true }`. Org admin. Turning the feature off cancels pending requests in the same transaction.
- `GET /notifications?unread=true`: `{ "items": [], "unreadCount": 2 }`. Own notifications only.
- `POST /notifications/read`: `{ "ids": [1, 2] }` or `{ "all": true }`.
- `GET /my-grants`: the caller's active grants in the current org, used for the notices under FR-027.

## Changes to existing endpoints

- User-facing success messages for permission, member, role, invitation, service account and token writes say when the new access will end, if the caller is relying on a grant.
- The same endpoints return `403 accesscontrol.grant-not-delegable` when a change can't be tied to a grant.
- Frontend settings gain `accessRequests: { "enabled": bool, "elevationEnabled": bool, "crossOrg": bool, "available": bool }`, evaluated for the current org.

- `GET /org/users` lists the permanent role of people whose role is raised for a while.
- `POST` or `PUT` of a team member who is one only through a grant makes the membership permanent.
- `/apis` writes of the IAM group are refused for callers who rely on a grant (`status` and read-only `connect` excepted).
