# Contract: Access Requests REST API

**Base path**: `/api/access-requests` · **Registered by**: `pkg/services/accessrequests/api.go` via `routing.RouteRegister` · **Auth**: signed-in Grafana session or token for a `user` identity unless noted · **Availability**: all routes except the Slack actions endpoint return `404` when the `accessRequests` toggle or `[access_requests] enabled` is off, and `403 accessrequests.disabledForOrg` when the org disabled the feature (except reads of existing requests/grants, which stay available so grants can be revoked).

Conventions follow existing Grafana JSON APIs: camelCase fields, RFC 3339 timestamps, durations in seconds, errors as `{"message": "...", "messageId": "accessrequests.<code>", "statusCode": N}` built with `pkg/apimachinery/errutil`. Data model: [../data-model.md](../data-model.md).

## Common types

```jsonc
// Target
{ "kind": "dashboard" | "folder" | "datasource" | "team" | "org", "uid": "abc123" }

// RequestSummary (requester view; approver view adds fields per data-model "Resource Summary")
{
  "kind": "dashboard", "title": "Settlement latency", "folderPath": ["Payments", "Prod"],
  "approvers": [{ "displayName": "Jonas Berg" }],
  "notifiedChannels": ["in_app", "email", "slack"],
  // approver/org-admin only:
  "description": "…", "tags": ["payments"],
  "dashboardCount": 3, "dashboardTitles": ["…"],
  "datasource": { "type": "postgres", "name": "Payments DB", "urlHost": "db.internal:5432", "database": "payments" },
  "admins": [{ "login": "jberg", "email": "jonas@example.com", "name": "Jonas Berg" }]
}

// AccessRequest
{
  "uid": "ar_7Gx2", "orgId": 1, "kind": "resource" | "team" | "elevation",
  "target": Target, "level": "View",
  "home": { "kind": "folder", "uid": "f-prod" },            // visible to approvers/org admins only
  "context": { "kind": "folder", "uid": "f-prod" } | null,   // elevation only
  "requester": { "id": 42, "displayName": "Ines Duarte" },   // login/email only for approvers
  "justification": "Investigating INC-1234",                // plain text
  "durationSeconds": 7200 | null,
  "state": "pending" | "approved" | "denied" | "expired" | "revoked" | "cancelled",
  "requiredApprovals": 1, "approvalsSoFar": 0,
  "noApproverAvailable": false,
  "oncallStatus": "not_configured" | "matched" | "not_on_call" | "unavailable",
  "summary": RequestSummary,
  "grant": { "state": "active", "startAt": "…", "endAt": "…" | null, "overdue": false } | null,
  "extendsRequestUid": "ar_…" | null,
  "viewer": { "isRequester": true, "canDecide": false, "canRevoke": false, "canCancel": true, "canExtend": false },
  "created": "…", "updated": "…", "decidedAt": "…" | null
}

// TimelineEvent
{ "type": "approved", "actor": { "kind": "user" | "oncall" | "system", "displayName": "Jonas Berg" }, "channel": "slack", "data": {}, "created": "…" }
```

## Endpoints

### Preview (request page)

`GET /api/access-requests/preview?targetKind={kind}&targetUid={uid}[&orgId={id}][&contextDashboardUid={uid}]`

- Used by the request page before submission (FR-002, FR-003). Requires no access to the target.
- `200`:
  ```jsonc
  {
    "orgId": 2, "target": Target, "summary": RequestSummary /* requester view */,
    "alreadyHasAccess": false, "currentLevel": "View" | null,
    "pendingRequestUid": null, "activeGrantRequestUid": null,  // FR-006
    "availableLevels": ["View", "Edit", "Admin"],
    "durations": { "defaultSeconds": 3600, "maxSeconds": 14400, "allowPermanent": false },
    "kindAllowed": true, "kindUnavailableReason": null, "crossOrg": true
  }
  ```
- `404` (identical body for "no such UID", "other org without orgId", "cross-org disabled", "org doesn't exist") — no existence oracle beyond today's behaviour.
- `429` rate limited (FR-048).

### Create

`POST /api/access-requests/requests`

```jsonc
{
  "orgId": 2,                         // optional; defaults to current org; ≠ current only for kind=resource
  "kind": "resource" | "team" | "elevation",
  "target": { "kind": "dashboard", "uid": "abc123" },   // for elevation: { "kind": "org" }
  "level": "View",
  "durationSeconds": 7200,            // null → permanent (team only, if policy allows)
  "justification": "…",               // 1–500 chars
  "contextDashboardUid": "abc123",    // elevation only; only routing input a client controls (FR-011)
  "extendsRequestUid": "ar_…"         // optional, Extend flow (FR-029)
}
```

- Any client-supplied `home` field is ignored (FR-011).
- `201` → `AccessRequest` (state may already be `approved` when on-call auto-approval matched within the request, budget ≤ 5s lookup).
- `400 accessrequests.invalid` (bad combination/justification), `accessrequests.durationTooLong` (message names the maximum, Story 2.4), `accessrequests.kindNotAllowed`, `accessrequests.permanentNotAllowed` (Story 6.2, includes allowed durations), `accessrequests.elevationDisabled`, `accessrequests.kindUnavailable` (OSS data source).
- `409 accessrequests.duplicate` (body includes `existingRequestUid`) / `accessrequests.alreadyHasAccess` / `accessrequests.coveredByGrant` (body includes `grantRequestUid` → Extend).
- `403 accessrequests.identityNotAllowed` (service accounts, API keys, anonymous).
- `404` as Preview. `422 accessrequests.tooManyPending` (cap 20). `429` rate limited.

### Read

| Method & path | Description | Access |
|---|---|---|
| `GET /api/access-requests/requests/{uid}` | `AccessRequest` for the viewer | requester, eligible approvers, org admins (FR-046); others `404` |
| `GET /api/access-requests/requests/{uid}/timeline` | `TimelineEvent[]` | same |
| `GET /api/access-requests/requests?scope=mine\|decidable\|all&state=pending,approved&kind=&page=1&perpage=50` | `{ "requests": AccessRequest[], "totalCount": N }` (FR-047). `mine` spans all orgs the requester has requests in; `decidable` is current org; `all` requires org admin | per row |
| `GET /api/access-requests/notifications?unreadOnly=true` | in-app notifications for current user | self |
| `GET /api/access-requests/notifications/unread-count` | `{ "count": 3 }` | self |
| `POST /api/access-requests/notifications/read` | `{ "ids": [..] }` or `{ "all": true }` | self |

### Decide, cancel, revoke

| Method & path | Body | Result |
|---|---|---|
| `POST /api/access-requests/requests/{uid}/approve` | `{ "via": "web" \| "email" }` | `200 AccessRequest`; `409 accessrequests.alreadyDecided`; `403 accessrequests.notEligible` (incl. requester, FR-020) |
| `POST /api/access-requests/requests/{uid}/deny` | `{ "note": "…", "via": "web" \| "email" }` | as above |
| `POST /api/access-requests/requests/{uid}/cancel` | — | requester only, pending only (FR-005) |
| `POST /api/access-requests/requests/{uid}/revoke` | `{ "note": "…" }` | eligible approvers / org admins, active grant only (FR-028) |

All decision endpoints are `POST` (CSRF protected through the standard Grafana middleware). Following an email link is a `GET` page load and never decides (FR-018).

### Policies (FR-014–FR-017)

| Method & path | Description | Access |
|---|---|---|
| `GET /api/access-requests/policies/{ownerKind}/{ownerUid}` | own policy (or `404` + `inheritedFrom` info) | `accessrequests.policies:read` on owner |
| `GET /api/access-requests/policies/{ownerKind}/{ownerUid}/effective` | effective policy and where it comes from | same |
| `PUT /api/access-requests/policies/{ownerKind}/{ownerUid}` | upsert | `accessrequests.policies:write` on owner; elevation fields need `accessrequests.elevation:write` |
| `DELETE /api/access-requests/policies/{ownerKind}/{ownerUid}` | remove (inherit again) | same as PUT |
| `POST /api/access-requests/policies/{ownerKind}/{ownerUid}/oncall/test` | Test source (FR-034) | same as PUT (elevation source: org admin) |

`ownerKind` ∈ `folder`, `team`, `datasource`, `org` (org default: `ownerUid = "default"`).

Policy body:

```jsonc
{
  "approvers": { "userIds": [12], "teamIds": [3] },     // empty = Admins of the home
  "requiredApprovals": 1,
  "defaultDurationSeconds": 3600, "maxDurationSeconds": 14400,
  "allowedKinds": ["resource", "team"], "allowedLevels": ["View", "Edit"],
  "allowPermanentMembership": false,                     // teams only
  "contactPointUid": "cp-payments-slack" | null,
  "oncall": OnCallSource | null,
  "elevation": {                                         // org-admin-only (FR-015, FR-016)
    "enabledHere": true,
    "approvers": { "userIds": [], "teamIds": [7] },
    "requiredApprovals": 1,
    "oncall": OnCallSource | null,
    "allowAdminElevationByOnCall": false
  },
  "version": 3                                           // optimistic concurrency; 409 on mismatch
}
```

`OnCallSource` — see [oncall-sources.md](./oncall-sources.md). Secure values are write-only; responses carry `"secureFieldsSet": {"apiKey": true, "headers.Authorization": true}` and never the values (FR-035).

Test source response (`200` even if the remote failed):

```jsonc
{ "ok": false, "status": 403, "durationMs": 312, "error": "remote returned 403",
  "body": "…truncated to 64 KB, plain text…", "bodyTruncated": true,
  "emails": ["kemal@example.com"] }
```

`400 accessrequests.destinationNotAllowed` when the URL is refused by FR-033 (no request is made).

### Org settings (FR-050)

| Method & path | Access |
|---|---|
| `GET /api/access-requests/settings` → `{ "enabled": true, "elevationEnabled": true }` | `accessrequests.settings:read` (org admins) |
| `PUT /api/access-requests/settings` | `accessrequests.settings:write` (org admins) |

The org default policy is managed through `/policies/org/default`.

### Slack actions (FR-039–FR-043)

`POST /api/access-requests/slack/actions` — no Grafana session; always registered when the toggle is on (so in-flight Slack messages keep working while an org disables the feature, though decisions are then refused). Full contract: [slack-actions.md](./slack-actions.md).

## Frontend settings

`GET /api/frontend/settings` gains `accessRequests: { enabled, crossOrgRequests, datasourceRequestsSupported, maxGrantDurationSeconds }` (see [settings.md](./settings.md)).
