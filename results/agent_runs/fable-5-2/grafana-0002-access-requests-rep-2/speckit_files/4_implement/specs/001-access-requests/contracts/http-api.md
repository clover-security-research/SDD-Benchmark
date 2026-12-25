# Contract: HTTP API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

All routes are under `/api/access-requests` and are registered by `pkg/services/accessrequests`. Each handler carries a `// swagger:route` annotation; the frontend client is generated from the resulting OpenAPI document.

## Rules that apply to every route

| Rule | Detail |
|------|--------|
| Authentication | A signed-in user (not anonymous, not a service account), except the Slack route in [slack-interactivity.md](./slack-interactivity.md) |
| Availability | If `[access_requests] enabled` is off the routes are not registered. If the flag `grafana.accessRequests` is off for the caller, or the org's switch is off, every route answers the uniform 404 — except `revoke`, which keeps working for org admins so grants can be ended early while the feature is off |
| Readiness | Until the first sweep after start has finished, routes that create or decide return 503 `accessrequests.notReady` |
| Acting user | Always the session's user. No body field or parameter names the requester or the decider |
| Uniform 404 | Status 404, body `{"messageId":"accessrequests.notFound","message":"Not found"}`. Used for: unknown request; request the caller may not view; target that does not exist, is not requestable or is in an org where the feature is off. The cases are not distinguishable |
| Org | The caller's current org, except where the owning org is given for a cross-org target: `ownerOrgId` in the query of `GET /target` and `GET /requests/{uid}`, `orgId` in the body of `POST /requests`. The query parameter is not called `orgId` because Grafana's org-switching middleware and authentication read that name on every route and answer a non-member with a generic 404 before this API is reached (found by `TestIntegrationAccessRequestsCrossOrg`) |
| Text | Justification and all resource-derived strings are returned as plain strings and must be rendered as text |
| Secrets | Never returned. Policies report `secureFields: {"<name>": true}` |

### Error identifiers

| Status | `messageId` | When |
|--------|-------------|------|
| 400 | `accessrequests.invalid` | Validation failure; `message` says which rule |
| 400 | `accessrequests.durationTooLong` | Includes the maximum in `data.maxDurationSeconds` |
| 400 | `accessrequests.unnecessary` | Level or role not above current access |
| 400 | `accessrequests.homeMismatch` | Caller-supplied home differs from the computed one |
| 400 | `accessrequests.endpointNotAllowed` | On-call endpoint outside the operator's rules |
| 403 | `accessrequests.notAllowed` | Caller may view the request or home but not perform this action (own request, lost authority, not a policy manager) |
| 404 | `accessrequests.notFound` | Uniform 404 |
| 409 | `accessrequests.duplicate` | Same request already pending; `data.uid` is the existing one |
| 409 | `accessrequests.stateChanged` | Request is no longer in the state the action needs; `data.state` is the current one |
| 429 | `accessrequests.limited` | Pending limit, hourly limit, probe limit or test-source limit |
| 503 | `accessrequests.notReady` | See Readiness |

## Target probe

### `GET /target`

Query: `kind` (`dashboard` \| `folder` \| `datasource` \| `team`), `uid`, optional `ownerOrgId`.

Answers whether the caller can make a request for this target. Called by the existing not-found and error states before they render.

200:

```json
{
  "kind": "dashboard",
  "uid": "ab12cd",
  "org": { "id": 2, "name": "Payments" },
  "requestKind": "resource",
  "levels": ["View", "Edit", "Admin"],
  "currentLevel": "",
  "defaultDurationSeconds": 3600,
  "maxDurationSeconds": 14400,
  "permanentAllowed": false,
  "pendingRequestUid": ""
}
```

- `org` is present only when the target is in an org other than the caller's current one.
- `levels` contains only levels above the caller's current effective access. `currentLevel` reflects only what the caller already holds.
- Nothing else about the target is returned: no title, path, type, owners or policy approvers (FR-003).
- Uniform 404 in every other case (FR-005), including a `uid` that exists in more than one other org when no `ownerOrgId` is given.
- 429 when the per-user probe limit is exceeded.

### `GET /elevation`

Query: optional `dashboardUid`.

200: `{ "roles": ["Editor","Admin"], "currentRole": "Viewer", "defaultDurationSeconds": …, "maxDurationSeconds": …, "pendingRequestUid": "" }`. Uniform 404 when elevation is off for the org, the caller's role is managed by an identity provider, or no higher role exists.

## Requests

### `POST /requests`

```json
{
  "kind": "resource",
  "target": { "kind": "dashboard", "uid": "ab12cd" },
  "orgId": 2,
  "level": "Edit",
  "durationSeconds": 3600,
  "permanent": false,
  "justification": "Investigating incident 4411",
  "extendsGrant": "",
  "context": { "dashboardUid": "" },
  "home": null
}
```

- `orgId` only for cross-org resource requests. `context.dashboardUid` only for `kind: elevation`. `home` is optional and only checked.
- 201 with the requester view (below). If the on-call check approves it, the response already shows `state: "Approved"`.
- Errors: 400 (`invalid`, `durationTooLong`, `unnecessary`, `homeMismatch`), 404 uniform, 409 `duplicate`, 429 `limited`.
- Effects: request stored; approvers resolved without the requester; on-call check; in-app, email and Slack announcements.

### `GET /requests`

Query: `scope` = `mine` (default) \| `to_decide` \| `org`; `state` (repeatable); `grants` = `active` to list only requests with an active grant; `limit` ≤ 100; `continue`.

- `mine`: requests the caller made, in any org.
- `to_decide`: pending requests in the current org that the caller may decide right now.
- `org`: every request in the current org; org admins only, otherwise 403.
- 200: `{ "items": [ <view> ], "continue": "" }`. Each item is the requester view or the approver view according to the caller's relationship to that request.

### `GET /requests/{uid}`

Query: optional `ownerOrgId`, for a requester reading a request stored in another org.

200 with one of two shapes, chosen by the server. Uniform 404 for anyone who is not the requester, entitled to decide, or an org admin of the request's org.

Requester view:

```json
{
  "view": "requester",
  "uid": "ar-9f3c…-0",
  "kind": "resource",
  "target": { "kind": "dashboard", "uid": "ab12cd" },
  "org": { "id": 2, "name": "Payments" },
  "level": "Edit",
  "durationSeconds": 3600,
  "justification": "Investigating incident 4411",
  "state": "Pending",
  "stateReason": "",
  "asked": { "count": 3, "users": ["Jonas Berg"], "teams": ["Payments leads"] },
  "cannotBeFullyApproved": false,
  "grant": null,
  "timeline": [ { "at": "…", "event": "created" } ],
  "createdAt": "…"
}
```

- `asked.users` and `asked.teams` are present only if the requester is a member of the owning org; they hold display names only. No emails, logins or channel identifiers (FR-004).
- `timeline` entries in this view carry the event and time; a decider's display name is included for members of the org.
- `grant`, once approved: `{ "phase": "Active", "startsAt": "…", "expiresAt": "…", "ending": false, "targetUrl": "/d/ab12cd" }`.

Approver view: everything above with `"view": "approver"`, plus

```json
{
  "requester": { "uid": "…", "displayName": "Ines Moreau", "login": "ines" },
  "targetSummary": { "title": "…", "folderPath": "…", "description": "…", "tags": [], "adminHolders": [] },
  "home": { "kind": "folder", "uid": "pay", "title": "Payments" },
  "policy": { "home": { "kind": "folder", "uid": "pay" }, "requiredApprovals": 2, "maxDurationSeconds": 14400 },
  "decisions": [ { "verdict": "approve", "by": { "displayName": "Jonas Berg" }, "channel": "web", "at": "…" } ],
  "lastingChangesWarning": true,
  "canDecide": true,
  "canRevoke": false,
  "grant": { "phase": "Active", "expiresAt": "…", "outcome": "", "overdue": false }
}
```

- `lastingChangesWarning` is true for Admin-level and elevation requests (FR-018).
- `canDecide` is false for the requester even if they are an org admin (FR-012).
- An on-call approval appears as `by: { "displayName": "On-call schedule" }`, `channel: "oncall"`.

Opening a request as its requester marks its outcome as seen.

### `POST /requests/{uid}/approve` and `POST /requests/{uid}/deny`

Body: `{ "via": "web" | "email_link" }` (optional, default `web`; records how the approver reached the page).

- 200 with the approver view after the decision.
- 403 `notAllowed` if the caller is the requester, is not entitled to decide at this moment, or has already decided this request.
- 409 `stateChanged` if the request is not pending.
- A deciding approval applies the grant before the response is sent. If the re-check before apply fails, the response shows `state: "Cancelled"` with the reason.
- `GET` on these paths is not routed: opening a link never decides (FR-016).

### `POST /requests/{uid}/cancel`

Requester only, pending only. 200 requester view; 403; 409.

### `POST /requests/{uid}/revoke`

Anyone entitled to decide the request, or an org admin; not the holder. The request must be approved with a grant not yet ended. 200 approver view with `state: "Revoked"` once the revert has run, or `grant.phase: "Reverting"` if it has to be retried.

### `POST /requests/{uid}/extend`

Holder only, grant active. Body: `{ "durationSeconds": 3600, "justification": "…" }`. Creates a new request with `extendsGrant` set and returns it as `POST /requests` does. It is subject to every rule of a new request.

### `GET /inbox/count`

200: `{ "toDecide": 2, "unseenOutcomes": 1 }`.

## Policies

`{homeKind}` is `folder`, `team`, `datasource` or `org`; `{homeUid}` is omitted for `org` (`/policies/org`).

Access (FR-033): holders of Admin on the home through ordinary access, and org admins; `org` only org admins. Others get 403 if they can see the home and the uniform 404 if they cannot.

### `GET /policies/{homeKind}/{homeUid}`

200:

```json
{
  "home": { "kind": "folder", "uid": "pay" },
  "own": true,
  "inheritedFrom": null,
  "approvers": { "users": [ { "uid": "…", "displayName": "…" } ], "teams": [] },
  "requiredApprovals": 2,
  "defaultDurationSeconds": 3600,
  "maxDurationSeconds": 7200,
  "instanceMaxDurationSeconds": 28800,
  "allowedKinds": ["resource"],
  "allowPermanentMembership": false,
  "contactPoint": { "uid": "…", "name": "payments-access", "buttons": true },
  "onCall": { "type": "pagerduty", "scheduleId": "P123", "url": "", "emailsPath": "", "headerNames": [] },
  "elevation": { "enabled": false, "enabledBy": null, "enabledAt": null },
  "secureFields": { "onCallToken": true },
  "status": { "contactPointError": null, "onCallError": null },
  "canEditElevation": false,
  "canEditApprovers": true,
  "version": "1182"
}
```

When the home has no policy of its own, `own` is false and the body shows the policy in force with `inheritedFrom`.

### `PUT /policies/{homeKind}/{homeUid}`

Body: the editable fields above, `version` (required when updating), and

```json
{ "secure": { "onCallToken": { "create": "…" } , "onCallHeader.X-Api-Key": { "remove": true } } }
```

- 200 with the saved policy.
- 400 `invalid`: maximum above the instance ceiling; default above maximum; unknown user or team; `elevation.enabled` without named approvers or an on-call source; more than 50 approvers.
- 400 `endpointNotAllowed`: custom on-call URL outside the operator's rules. No call is made.
- 403 `notAllowed`: caller is not a manager; caller is not an org admin and tries to change `elevation`, or to change approvers, on-call source or allowed kinds while `elevation.enabled`; caller may not read the chosen contact point.
- 409 `stateChanged`: `version` is stale.
- Changing `onCall.type` or `onCall.url` without sending the on-call secrets again removes the stored ones; the response's `secureFields` shows that.

### `DELETE /policies/{homeKind}/{homeUid}`

Removes the home's own policy so the inherited one applies. Not available for `org`. Same access rules as `PUT`, including the elevation rule.

### `POST /policies/{homeKind}/{homeUid}/test-oncall`

Body: an `onCall` object and optional `secure` values to test before saving. Stored secrets are used only if `type` and `url` equal the saved ones.

200:

```json
{ "ok": true, "status": 200, "emails": ["kemal@example.com"], "error": "", "responseSample": "{…}" }
```

- `responseSample` only for `custom`, at most 64 KiB.
- `error` is a fixed code (`timeout`, `not_allowed`, `bad_status`, `too_large`, `bad_path`, `unreachable`); never the raw transport error.
- 400 `endpointNotAllowed` without calling. 429 beyond 5 calls per minute per user and policy.

## Org settings

### `GET /settings` and `PUT /settings`

Org admins only.

```json
{
  "enabled": true,
  "elevationEnabled": true,
  "allowIncomingCrossOrg": true,
  "crossOrgAllowedByOperator": false,
  "slack": { "configured": true, "interactivityUrl": "https://grafana.example.com/api/access-requests/slack/actions/7c1f…" },
  "instance": { "maxGrantDurationSeconds": 28800 }
}
```

`PUT` accepts `enabled`, `elevationEnabled`, `allowIncomingCrossOrg` and `secure.slackSigningSecret` (`create` or `remove`). Setting `enabled` to false cancels the org's pending requests; active grants continue to their end.

## Changes to existing behaviour

None of the existing dashboard, folder, data source or team endpoints change their responses. The request page is shown by the frontend after the probe.
