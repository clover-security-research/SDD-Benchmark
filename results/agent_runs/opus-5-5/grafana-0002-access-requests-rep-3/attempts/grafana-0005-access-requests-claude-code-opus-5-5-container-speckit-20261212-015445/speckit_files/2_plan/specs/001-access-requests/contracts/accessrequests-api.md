# Contract: `accessrequests.grafana.app/v0alpha1` HTTP API

Base path: `/apis/accessrequests.grafana.app/v0alpha1/namespaces/{namespace}`. All routes require a
signed-in session or a token (standard Grafana authn), except the Slack callback (see
[slack-interactivity.md](./slack-interactivity.md)). Every route returns **404** when the
`accessRequests` toggle is off. When the instance `enabled` or org `enabled` setting is off, request
routes return `403 {"messageId":"accessrequests.disabled"}`. Entities: [data-model.md](../data-model.md).

Errors use Grafana's `errutil` shape: `{ "message": string, "messageId": string, "statusCode": int }`.
Message IDs are stable and the frontend relies on them.

## Custom routes (declared in `apps/accessrequests/kinds/manifest.cue`, `routes.namespaced`)

### `GET /preview`

Builds the request card for the request page (FR-002, FR-003, FR-013, FR-017). Needs no access to the
target. Rate-limited (FR-041).

Query: `targetKind` (`dashboard|folder|datasource|team|org`), `targetUID`, optional `contextDashboardUID`
(elevation).

`200`:
```json
{
  "target": { "kind": "dashboard", "uid": "abc", "title": "Settlement latency",
              "folderPath": ["Payments", "restricted folder"], "orgName": "Main Org." },
  "home": { "kind": "folder", "uid": "f1" },
  "crossOrg": false,
  "levels": ["View", "Edit", "Admin"],
  "roles": ["Editor"],
  "currentAccess": "None",
  "alreadyHasAccess": false,
  "existingPendingRequest": null,
  "duration": { "default": "1h", "max": "4h", "allowPermanent": false },
  "approvers": [{ "displayName": "Jonas Berg" }],
  "approverTeams": [{ "name": "payments-admins" }],
  "notificationChannel": { "name": "payments-slack" },
  "warnings": ["adminElevationSideEffects"]
}
```
- For `crossOrg: true` only `target.kind`, `target.title` and `target.orgName` are filled (FR-013).
- **Never** contains emails, logins, data source URL/database/user or secure fields.
- `404 accessrequests.notFound`: target doesn't exist in this org, or is in an unreachable org (cross-org
  off or opted out), or kind not supported in this build (research R5). Identical body in all cases
  (FR-017).
- `429 accessrequests.rateLimited`.

### `POST /requests`

Creates a request (FR-004, FR-005, FR-016, FR-022, FR-041).

Body:
```json
{
  "kind": "resource",
  "target": { "kind": "dashboard", "uid": "abc" },
  "level": "Edit",
  "role": null,
  "home": { "kind": "folder", "uid": "f1" },
  "context": { "dashboardUID": null },
  "duration": "2h",
  "justification": "Fixing alert threshold during INC-1234",
  "extends": null
}
```
`home` is optional. If present it must equal the server-derived home.

| Status | messageId | When |
|---|---|---|
| 201 | — | `RequesterRequestView` (below). If on-call auto-approved, `state` is already `approved` |
| 400 | `accessrequests.invalidJustification`, `accessrequests.invalidLevel`, `accessrequests.roleNotHigher` | validation |
| 400 | `accessrequests.durationExceedsMax` | body includes `{"max":"4h"}` (Story 1 #6) |
| 400 | `accessrequests.homeMismatch` | FR-016 |
| 403 | `accessrequests.kindNotAllowed`, `accessrequests.elevationDisabled`, `accessrequests.crossOrgKindNotAllowed` | FR-005, Story 4 #6, Story 6 #4 |
| 404 | `accessrequests.notFound` | as preview |
| 409 | `accessrequests.alreadyHasAccess` | FR-005 |
| 409 | `accessrequests.duplicatePending` | body `{"name":"ar-…"}` |
| 429 | `accessrequests.rateLimited`, `accessrequests.tooManyPending` | FR-041 |

### `GET /requests`

Lists requests visible to the caller (FR-040). Query: `view=mine|awaiting|all` (`all` is org admins
only), `state=` (repeatable), `limit` (default 50, max 200), `continue`. Response:
`{ "items": [RequesterRequestView | ApproverRequestView], "metadata": {"continue": "…"} }`. `awaiting`
returns pending requests where the caller passes the current decider check.

### `GET /requests/count`

`{ "awaiting": int }` for the nav badge. Cheap. Cached per user for 15 s.

### `GET /requests/{name}`

Returns `RequesterRequestView` to the requester, `ApproverRequestView` to resolved deciders/org admins,
and **404 `accessrequests.notFound`** to anyone else (FR-015).

`RequesterRequestView`:
```json
{
  "name": "ar-7f3k", "kind": "resource",
  "target": { "kind": "dashboard", "uid": "abc", "title": "…", "folderPath": ["…"] },
  "level": "Edit", "role": null, "duration": "2h", "justification": "…",
  "state": "pending",
  "approvers": [{ "displayName": "…" }], "requiredApprovals": 1, "approvalsSoFar": 0,
  "grant": { "startTime": "…", "endTime": "…", "state": "active" },
  "timeline": [{ "time": "…", "type": "created", "actor": "Ines", "channel": "web" }],
  "canCancel": true, "canRevoke": false, "canExtend": false
}
```
`ApproverRequestView` = `RequesterRequestView` + `requester {displayName, login, email, basicRole}`,
`summary` (captured, data-model §1.1), `current` (live target summary or `{"deleted":true}`),
`decisions[]`, `canDecide`, `warnings[]`. Requester email and login are shown to approvers because they
need them to judge the request. Approver emails are never included.

### `POST /requests/{name}/decide`

Body `{ "decision": "approve" | "deny", "comment": "…", "source": "web" | "email" }`. `source=email`
records the channel `email-link`.
- `200` updated `ApproverRequestView`.
- `404 accessrequests.notFound`: not visible.
- `403 accessrequests.notApprover`: visible to the caller (e.g. requester) but not entitled (FR-008,
  FR-010).
- `409 accessrequests.notPending`: FR-012.

### `POST /requests/{name}/cancel`

Requester only, `pending` only → `cancelled`. `409 accessrequests.notPending`.

### `POST /requests/{name}/revoke`

Requester (own grant), resolved deciders or org admins. Request `approved` with an active grant →
revert now → `revoked` (Story 8 #3, #4). Body `{ "comment": "…" }`.

### `POST /requests/{name}/extend`

Requester only, active grant. Creates a new request with `extends` = that grant and the given
`{ "duration": "1h", "justification": "…" }`. Same response and errors as `POST /requests`.
On-call auto-approval applies under the same rules.

### `POST /policies/{name}/test-oncall`

Policy admins (research R6). Body: optional unsaved `onCall` object (secure values inline or
referenced). `200 { "ok": bool, "httpStatus": int|null, "emails": [string], "error": string|null }`.
Never returns the response body (FR-025). Same SSRF rules as live lookups.

## Kinds via generic CRUD

| Resource | Verbs (users) | Authorization |
|---|---|---|
| `accesspolicies` | get, list, create, update, delete | Admin of the home (research R6) or org admin. `list` filtered to visible homes. `onCall.type` restricted (FR-033). `maxDuration` validated against instance max. `secure` never returned |
| `accessrequestsettings` | get (all org members), update/create (org admins) | `accessrequests.settings:write` |
| `accessrequests`, `accessgrants` | none (service identity only) | denied (403) for users. Use the custom routes |

Validation of `AccessPolicy` runs in the app's validating admission (`apps/accessrequests/pkg/app/validate.go`),
following `apps/shorturl/pkg/app/validate.go`.

## RBAC additions

| Action | Scope | Granted to |
|---|---|---|
| `accessrequests:admin` | `accessrequests:*` | fixed role `fixed:accessrequests:admin` → basic role **Admin** |
| `accessrequests.settings:write` | — | same |

No new actions are added to folder, team or data source permission levels (research R6).
