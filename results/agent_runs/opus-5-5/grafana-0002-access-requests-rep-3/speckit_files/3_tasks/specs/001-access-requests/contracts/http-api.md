# Contract: Access Requests HTTP API

**Feature**: `001-access-requests` | Base path: `/api/access-requests` | Format: JSON | Data types: [data-model.md](../data-model.md)

**Common rules**
- All routes except the Slack callback ([slack-interactions.md](./slack-interactions.md)) require a signed-in, non-anonymous user (session cookie, service account token or API key). Service accounts may read and create through the API (FR-008) but are never approvers through Slack.
- Every route returns `404 accessrequests.disabled` when the feature toggle `iam.accessRequests` or `[access_requests] enabled` is off, or when the org switch is off (except `GET/PUT /settings` for org admins).
- The org is the caller's current org (`X-Grafana-Org-Id` / session), except where `orgId` is given for cross-org requests.
- Errors use Grafana's `errutil` shape: `{ "message": "...", "messageId": "accessrequests.<reason>", "statusCode": n }`.
- Times are RFC 3339 UTC. Durations are integer seconds.
- Every route is documented with swagger annotations (`make swagger-gen`) under the `access_requests` tag.

| messageId | Status | When |
|-----------|--------|------|
| `accessrequests.disabled` | 404 | Feature off |
| `accessrequests.notFound` | 404 | Unknown UID, *or* the caller is not requester, approver or org admin (FR-041) |
| `accessrequests.invalidKind` / `invalidLevel` | 400 | Bad combination, Server Admin, `Viewer`/`None` role |
| `accessrequests.kindNotAllowed` | 400 | Not in the policy's `allowedKinds`, or elevation disabled (FR-014) |
| `accessrequests.kindUnsupported` | 400 | Data source request on a build without user DS permissions |
| `accessrequests.homeMismatch` | 400 | Client home ≠ derived home (FR-010) |
| `accessrequests.durationTooLong` | 400 | Message contains the maximum, e.g. "Maximum allowed duration is 4h" (US1-6) |
| `accessrequests.permanentNotAllowed` | 400 | FR-022 |
| `accessrequests.alreadyGranted` | 409 | Requester already holds the level (US1-7) |
| `accessrequests.duplicate` | 409 | Body includes `existingUid` (FR-007) |
| `accessrequests.noApprover` | 400 | No approver besides requester (FR-013) |
| `accessrequests.alreadyDecided` | 409 | Body includes `state`, `decidedBy` (display name) (US2-7) |
| `accessrequests.notApprover` | 403 | FR-017. Returned only to callers who can already see the request |
| `accessrequests.policyForbidden` | 403 | FR-033 |
| `accessrequests.policyInvalid` | 400 | e.g. `maxDuration` > instance max (US4-2), invalid JMESPath, non-HTTPS URL |

---

## Requests

### `GET /preview`
Shows what the request page needs before submission (FR-003, FR-005).
Query: `kind`, `targetType`, `targetUid`, optional `orgId` (cross-org, only when `allow_cross_org_requests=true`).
`200`:
```json
{ "kind": "resource_access", "targetType": "dashboard", "targetUid": "d1",
  "title": "Payments overview", "folderPath": ["Prod", "Payments"],
  "requestableLevels": ["View", "Edit"], "durationDefaultSeconds": 3600, "durationMaxSeconds": 14400,
  "allowPermanent": false, "approverNames": ["Ana Ruiz", "Payments admins"],
  "alreadyHeld": false, "existingPendingUid": null, "crossOrg": false }
```
For another org, existing and missing UIDs return the **same** shape and status, with `title` = `"Dashboard in <org name>"`, `folderPath: []` and `approverNames: []`. No existence signal is given (FR-005). `alreadyHeld: true` makes the UI redirect to the item.

### `POST /`
Create a request (FR-008). Body:
```json
{ "kind": "resource_access", "targetType": "dashboard", "targetUid": "d1", "level": "View",
  "durationSeconds": 3600, "permanent": false, "justification": "Investigating INC-42",
  "home": { "type": "folder", "uid": "f-payments" },
  "orgId": 3,
  "context": { "dashboardUid": "d9" },
  "extendsGrantUid": null }
```
- `home` is optional and is checked against the derived home if present.
- `orgId` is used only for cross-org requests.
- `context` is used only for `role_elevation`.
- `extendsGrantUid` must belong to the caller and match kind, target and level (FR-024).

`201` → `RequestView` (see below). If on-call auto-approval applies, `state` is already `approved` (SC-001: within 10 s, because the lookup is synchronous with a 5 s timeout). Otherwise the request is pending and approvers are notified asynchronously.

### `GET /`
List requests visible to the caller.
Query: `view=mine|to_decide|all` (`all` = org admins only), `state` (repeatable), `kind`, `page`, `perpage` (≤ 100).
`200`: `{ "totalCount": 12, "requests": [RequestListItem] }`, where `RequestListItem` = `uid, orgId, kind, targetType, targetUid, title, level, state, requester{id,name,login,avatarUrl}, durationSeconds, permanent, created, endsAt?`.
`mine` lists across orgs by requester. `to_decide` lists pending requests in the current org where the caller passes FR-017.

### `GET /{uid}`
`200` → `RequestView`:
```json
{ "uid": "ar-1", "orgId": 1, "kind": "resource_access", "targetType": "dashboard", "targetUid": "d1",
  "title": "Payments overview", "folderPath": ["Prod","Payments"], "level": "View",
  "home": { "type": "folder", "uid": "f-payments", "title": "Payments" },
  "state": "pending", "requiredApprovals": 2, "approvalsCount": 1,
  "requester": { "id": 7, "name": "Sam Lee", "login": "sam" },
  "justification": "Investigating INC-42", "durationSeconds": 3600, "permanent": false,
  "approvers": [ { "name": "Ana Ruiz" }, { "name": "Payments admins", "type": "team" } ],
  "summary": { "...": "approver/org-admin only (FR-004); omitted for requesters" },
  "context": { "dashboardUid": "d9", "dashboardTitle": "…", "folderTitle": "…" },
  "grant": { "uid": "g-1", "state": "active", "startsAt": "…", "endsAt": "…" },
  "decisions": [ { "actor": { "name": "Ana Ruiz" }, "decision": "approve", "channel": "slack", "comment": null, "created": "…" } ],
  "timeline": [ { "type": "created", "actor": { "name": "Sam Lee" }, "channel": "web", "created": "…", "data": {} } ],
  "viewer": { "isRequester": true, "canDecide": false, "canRevoke": false, "canCancel": true, "canExtend": false },
  "extendsGrantUid": null, "crossOrg": false, "created": "…", "updated": "…" }
```
Approvers never include emails (FR-041). Requesters may read their own cross-org request without org membership. Opening this page never records a decision (FR-015).

### `POST /{uid}/approve` · `POST /{uid}/deny`
Body: `{ "comment": "optional, ≤1024", "channel": "web|email_link" }` (`email_link` only labels the channel).
`200` → `RequestView`. Errors: `notApprover`, `alreadyDecided`. A repeated call by the same actor is idempotent (returns the current view).

### `POST /{uid}/cancel`
Requester only, pending only. `200` → `RequestView` (`cancelled`). The Slack message is updated (FR-007, Edge Case).

### `POST /{uid}/revoke`
FR-023. Caller must pass FR-017 for the request, or be an org admin. The grant must be `active`. Revert runs synchronously. `200` → `RequestView` (`revoked`).

### `POST /{uid}/extend`
Shortcut used by the reminder's **Extend** action. Creates a new request with the same kind, target and level and `extendsGrantUid` set. Body: `{ "durationSeconds": 3600, "justification": "…" }`. `201` → `RequestView`.

---

## In-app notifications (research R12)

### `GET /notifications`
Query: `unread=true|false`, `limit` (≤ 50). `200`: `{ "unreadCount": 3, "pendingToDecide": 2, "items": [ { "id": 1, "type": "decided", "requestUid": "ar-1", "title": "…", "state": "approved", "created": "…", "readAt": null } ] }`

### `POST /notifications/read`
Body: `{ "ids": [1,2] }` or `{ "all": true }`. `204`.

---

## Approval policies (FR-032 – FR-035)

### `GET /policies/{homeType}/{homeUid}`
`homeType` ∈ `folder|team|datasource|org` (`homeUid` = `-` for org). Caller needs Admin on the home or org admin (FR-033).
`200`:
```json
{ "uid": "p-1", "home": { "type": "folder", "uid": "f-prod", "title": "Prod" },
  "inherited": false, "inheritedFrom": null,
  "approvers": [ { "type": "team", "uid": "t-sre", "name": "SRE" } ],
  "requiredApprovals": 2, "defaultDurationSeconds": 3600, "maxDurationSeconds": 14400,
  "allowedKinds": ["resource_access"], "allowedLevels": ["View","Edit"], "allowPermanentMembership": false,
  "contactPoint": { "uid": "cp-1", "name": "#prod-access", "interactive": true },
  "oncall": { "type": "pagerduty", "scheduleIds": ["P1"], "secureFieldsConfigured": ["apiKey"] },
  "instanceMaxDurationSeconds": 28800 }
```
When there is no own policy: `inherited: true` with `inheritedFrom` (folder or org default), the effective values, and `uid: null`. `contactPoint.interactive` is true when the contact point has a bot token and a signing secret (Slack buttons available). The contact point's channel ID and secrets are never returned.

### `PUT /policies/{homeType}/{homeUid}`
Body: the same fields as the GET response (without `uid`, `home`, `inherited*` or `instance*`). Secure values go in `oncall.secure: { "apiKey": "…", "headers": { "X-Api-Key": "…" } }`. They are write-only: omitting them keeps the stored values, and `null` clears them. `200` → policy. Errors: `policyForbidden`, `policyInvalid`.

### `DELETE /policies/{homeType}/{homeUid}`
Removes the own policy, so the home falls back to inheritance. `204`. The org default cannot be deleted; PUT the defaults instead.

### `POST /policies/{homeType}/{homeUid}/oncall/test`
Body: optional unsaved `oncall` (+ `secure`). If omitted, the stored config is used. Same authorization as PUT.
`200`: `{ "ok": true, "httpStatus": 200, "emails": ["a@x.io","b@x.io"], "error": null }`
On failure: `{ "ok": false, "httpStatus": 503, "emails": [], "error": "bad_status" }`. `error` ∈ `timeout|blocked_destination|non_https|bad_status|bad_path|too_large|auth_failed|network`. Never includes the response body or headers (FR-030).

---

## Org settings (FR-034)

### `GET /settings` · `PUT /settings`
Org admin only. `{ "enabled": true, "roleElevationEnabled": true }`. GET also returns read-only instance values: `{ "instance": { "maxGrantDurationSeconds": 28800, "sweepIntervalSeconds": 60, "allowCrossOrgRequests": false, "oncallCacheTtlSeconds": 30 } }`.

---

## Frontend settings exposure

`pkg/api/frontendsettings` adds `accessRequests: { enabled: bool, roleElevationEnabled: bool, crossOrgEnabled: bool }` for the current user and org. The UI uses it to decide whether to show entry points (FR-002, US3-5). The server still checks everything itself.
