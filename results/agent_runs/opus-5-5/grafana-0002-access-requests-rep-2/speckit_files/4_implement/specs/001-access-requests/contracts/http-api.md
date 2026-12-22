# Contract: Access Requests HTTP API

**Base path**: `/api/access-requests`. Handlers live in `pkg/services/accessrequest/api/` and are registered from `pkg/api/api.go`.

All endpoints except the Slack interaction endpoint ([slack.md](./slack.md)) require a signed-in user or a service-account token. When the feature is not effective (toggle off, `[access_requests] enabled=false`, or the org has it disabled), every endpoint returns `404` with the generic body below. Swagger annotations are required so that `make swagger-gen` publishes the endpoints and the frontend RTK Query client can be generated (FR-006).

Errors use Grafana's `errutil` structured errors: `{"message": "...", "messageId": "accessrequests.<id>", "statusCode": n}`.

| messageId | Status | Meaning |
|-----------|--------|---------|
| `accessrequests.notRequestable` | 404 | unknown target, target not requestable, feature off, cross-org disabled: **all indistinguishable** (FR-011) |
| `accessrequests.rateLimited` | 429 | per-user preview/create limit |
| `accessrequests.validation` | 400 | field errors (`details[]`) |
| `accessrequests.kindNotAllowed` | 403 | policy's `allowed_kinds` excludes kind (US2 AS6) |
| `accessrequests.elevationDisabled` | 403 | org disabled elevation (US3 AS5) |
| `accessrequests.durationTooLong` | 400 | over policy/instance max (FR-037) |
| `accessrequests.alreadyHasAccess` | 409 | requester already holds the level or more |
| `accessrequests.duplicatePending` | 409 | `{"existingUid": "..."}` (FR-015) |
| `accessrequests.tooManyPending` | 409 | more than 10 pending (FR-015) |
| `accessrequests.notPending` | 409 | `{"state": "approved"}`; message "Request already approved" (FR-022) |
| `accessrequests.notEligible` | 403 | caller cannot decide (FR-019/FR-020) |
| `accessrequests.forbidden` | 403 | not requester/approver/org admin |

## Shared types

```ts
type Kind = 'resource_access' | 'team_membership' | 'role_elevation';
type TargetType = 'dashboard' | 'folder' | 'datasource' | 'team' | 'org';
type RequestState = 'pending' | 'approved' | 'denied' | 'expired' | 'revoked' | 'cancelled';
type Channel = 'web' | 'api' | 'slack' | 'oncall';

interface TargetRef { type: TargetType; uid?: string }       // uid omitted for org
interface HomeRef   { type: 'folder' | 'team' | 'datasource' | 'org'; uid?: string }

interface PersonRef { uid: string; displayName: string }     // never email/login for requester view (FR-009)

interface ResourceSummary {
  public: { targetType: TargetType; title: string; folderPath: string[]; orgName: string; levelLabel: string };
  restricted?: {                                             // only for approvers & org admins (FR-008)
    description?: string; tags?: string[]; childDashboardTitles?: string[];
    datasource?: { type: string; url: string; database?: string };
  };
}

interface AccessRequest {
  uid: string;
  orgId: number;
  kind: Kind;
  target: TargetRef;
  level: string;                      // View|Edit|Admin|Query|Member|Editor
  home: HomeRef;
  requester: PersonRef;
  justification: string;              // plain text, render as text only (FR-043)
  durationSeconds: number | null;     // null = permanent (team only)
  state: RequestState;
  requiredApprovals: 1 | 2;
  approvers: PersonRef[];             // resolved, requester excluded
  noEligibleApprover: boolean;
  notifiedVia: Array<{ channel: 'inapp' | 'email' | 'slack'; slackChannelName?: string }>;
  timeline: Array<{ decision: 'approve' | 'deny'; actor: PersonRef | null /* null = On-call schedule */; channel: Channel; at: string }>;
  summary: ResourceSummary;           // snapshot at submission (FR-010)
  extendsGrantUid?: string;
  grant?: Grant;
  targetUrl: string;                  // where to navigate on approval
  viewerCan: { decide: boolean; cancel: boolean; revoke: boolean; relinquish: boolean };
  created: string; decidedAt?: string;
}

interface Grant {
  uid: string; state: 'active' | 'ended' | 'revoked';
  startsAt: string; endsAt: string | null; endReason?: string;
}
```

## Requests

### `POST /api/access-requests/preview`

Builds the request page data. It requires no access to the target (FR-003) and is rate-limited to 30/min/user.

Request:

```json
{ "kind": "resource_access", "target": { "type": "dashboard", "uid": "abc" }, "orgId": 2, "home": { "type": "folder", "uid": "f1" } }
```

- `orgId` is optional and defaults to the current org. A different org is allowed only when `allow_cross_org_requests` is on (FR-048).
- `home` is optional and checked against the server's derivation (FR-013).

`200` response:

```json
{
  "summary": { "public": { … } },
  "home": { "type": "folder", "uid": "f1" },
  "levels": ["View", "Edit", "Admin"],
  "defaultDurationSeconds": 3600,
  "maxDurationSeconds": 14400,
  "allowPermanent": false,
  "approvers": [{ "uid": "u1", "displayName": "Jonas Berg" }],
  "notifiedVia": [{ "channel": "inapp" }, { "channel": "email" }, { "channel": "slack", "slackChannelName": "#payments-access" }],
  "noEligibleApprover": false,
  "alreadyHasAccess": false,
  "existingPendingUid": null
}
```

The response never contains `restricted`. Errors: `404 notRequestable`, `403 kindNotAllowed`, `403 elevationDisabled`, `429`.

### `POST /api/access-requests`

Creates a request. Rate limit: 10/min/user.

```json
{
  "kind": "resource_access",
  "target": { "type": "dashboard", "uid": "abc" },
  "level": "View",
  "orgId": 2,
  "home": { "type": "folder", "uid": "f1" },
  "durationSeconds": 7200,
  "permanent": false,
  "justification": "Investigating INC-4411",
  "extendsGrantUid": null
}
```

- Any client-supplied summary or approver fields are ignored (FR-010).
- If on-call auto-approval applies, the response already has `state: "approved"` and a `grant`.
- `201` returns an `AccessRequest`.
- Errors: all the shared errors above, plus `400 validation` and `400 durationTooLong`.

### `GET /api/access-requests/{uid}`

Visible to the requester (in any org), the resolved approvers and org admins of the request's org (FR-049). Anyone else gets `404 notRequestable`. Returns `AccessRequest`; `summary.restricted` is included only for approvers and org admins.

### `GET /api/access-requests`

Inbox listing. Query parameters:
- `role=approver|requester|all`
- `state=pending,approved,…`
- `kind`
- `page`, `perpage` (max 100)

Returns `{ "items": AccessRequest[], "totalCount": n }`. Org admins with `role=all` see every request in the current org.

### `GET /api/access-requests/counts`

Returns `{ "toReview": n, "myUpdates": n }`, used for the nav badge (research R-11).

### `POST /api/access-requests/seen`

Updates the caller's inbox watermark and returns `204`.

### `POST /api/access-requests/{uid}/decisions`

```json
{ "decision": "approve" }
```

`decision` is `approve` or `deny`. Channel `web`, or `api` for service-account tokens.
- `200` returns `AccessRequest`. It is still `pending` if a second approval is required.
- Errors: `403 notEligible` (requester, insufficient role for elevation, not an approver), `409 notPending`.
- Refused attempts are audited and not stored as decisions (FR-050).

### `POST /api/access-requests/{uid}/cancel`

Requester only, while `pending` (FR-017). `200` returns `AccessRequest` with `state: "cancelled"`. Otherwise `409 notPending`.

## Grants

### `GET /api/access-requests/grants`

Query parameters: `user=me|any`, `state=active`. `user=any` requires `accessrequests:read` on the home, or org admin.

### `POST /api/access-requests/grants/{uid}/revoke`

Allowed for resolved approvers and org admins. The requester may also call it, which relinquishes the grant. Returns `200 Grant` with `state: "revoked"`. Access is reverted synchronously before the response (US7 AS3).

### `POST /api/access-requests/grants/{uid}/extend`

Shortcut for `POST /api/access-requests` with `extendsGrantUid` and the grant's kind, target and level. Body: `{ "durationSeconds": n, "justification": "…" }`. Returns `201 AccessRequest`.

There is no endpoint to apply or revert a grant directly (spec Assumptions).

## Policies

Home scopes: `folders:uid:<uid>`, `teams:id:<id>`, `datasources:uid:<uid>`, `accessrequests:home:org`.

### `GET /api/access-requests/policies/{homeType}/{homeUid}`

Use `homeType=org` with `homeUid=default` for the org default. Requires `accessrequests.policies:read` on the home. Returns:

```json
{
  "uid": "p1",
  "home": { "type": "folder", "uid": "f1" },
  "inherited": false,
  "inheritedFrom": null,
  "approvers": { "users": [{ "uid": "u1", "displayName": "…" }], "teams": [{ "uid": "t1", "name": "…" }] },
  "requiredApprovals": 2,
  "maxDurationSeconds": 14400,
  "defaultDurationSeconds": 3600,
  "allowedKinds": ["resource_access"],
  "allowPermanent": false,
  "contactPointUid": "cp-slack",
  "onCall": {
    "type": "pagerduty",
    "settings": { "scheduleIds": ["P123"] },
    "secureFieldsSet": { "apiKey": true },
    "autoApproveKinds": ["resource_access"]
  },
  "updatedBy": { "uid": "…", "displayName": "…" },
  "updated": "…",
  "editableFields": ["approvers", "requiredApprovals", "maxDurationSeconds", "defaultDurationSeconds", "allowedKinds", "contactPointUid"]
}
```

When no own policy exists, the endpoint returns the effective one with `inherited: true` and `inheritedFrom`. `editableFields` tells the UI which fields the caller may change (FR-028).

### `PUT /api/access-requests/policies/{homeType}/{homeUid}`

Takes the same body with the read-only fields omitted. On-call secrets go in `onCall.secureSettings: {apiKey: "…", headers: {"X-Token": "…"}}`. They are write-only; omitting them keeps the stored values, and `null` removes them.
- Requires `accessrequests.policies:write`.
- Fields reserved for org admins return `403` when changed by a non-org-admin (FR-028).
- Changes are audited (FR-029).

### `DELETE /api/access-requests/policies/{homeType}/{homeUid}`

Removes the own policy, so the effective policy is inherited again. Not allowed for `org/default`.

### `POST /api/access-requests/policies/test-oncall-source`

Org admin only (`accessrequests.oncall:write`). The body is the `onCall` object (secrets may reference the stored policy with `policyUid`). Response:

```json
{ "status": 200, "pathMatched": true, "emails": ["a@example.com"], "body": "<pretty JSON truncated to 4 KiB>", "error": null }
```

When egress is blocked, it returns `{ "error": "destination not allowed" }` and no `status` or `body` (FR-047).

## Org settings

### `GET` / `PUT /api/access-requests/settings`

Body: `{ "enabled": true, "roleElevationEnabled": true }`. `GET` is allowed for any signed-in org member (the UI needs it to hide entry points). `PUT` requires `accessrequests.settings:write` (org admin). Setting `enabled=false` cancels pending requests in the org (FR-036).

## Frontend settings (boot data)

`config.accessRequests = { enabled: boolean, maxGrantDurationSeconds: number, allowCrossOrg: boolean }`. It is present only when the toggle is on.
