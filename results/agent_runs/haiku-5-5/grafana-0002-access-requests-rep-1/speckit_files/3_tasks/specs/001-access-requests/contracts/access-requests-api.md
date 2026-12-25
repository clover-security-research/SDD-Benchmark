# Contract: Access Requests HTTP API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

All routes are under `/api/access-requests` and require a signed-in user unless noted. Every route returns 404 when the `accessRequests` toggle is off or the org has disabled the feature (FR-037). Responses use Grafana's standard JSON error shape `{ "message": string }`. Error codes listed here are the HTTP status codes.

Conventions:
- IDs in paths are the request or policy `uid`.
- Times are RFC 3339 UTC.
- All write routes require a valid Grafana session and CSRF protection through the existing middleware.
- Access rules: requests are visible only to the requester, resolved approvers and org admins (FR-044). Decisions are allowed only for resolved approvers and org admins (FR-008, FR-012).

## Requests

### `POST /api/access-requests`

Create a request.

Request body:

```json
{
  "kind": "resource_access",
  "target": { "type": "dashboard", "uid": "abc123" },
  "level": "Edit",
  "durationSeconds": 7200,
  "justification": "Investigating the checkout latency alert.",
  "home": { "type": "folder", "uid": "folder-uid" },
  "source": "ui"
}
```

- `kind`: `resource_access` | `team_membership` | `role_elevation`.
- `target.type`: `dashboard` | `folder` | `data_source` | `team` | `org`.
- `home` is optional. When omitted, the server derives it (FR-005). When supplied, it must match the server's derivation or be refused (FR-006). External callers must send it explicitly.
- `durationSeconds` is optional for team membership (permanent when the team policy allows it); required otherwise.
- `source`: `ui` | `api`, for metrics only.

Responses:
- `201 Created`: returns the request (see Response: Request object).
- `400`: invalid kind, level, target, or justification shorter than 10 characters for resource access or role elevation (spec edge case).
- `409 Conflict`: duplicate pending request for the same requester, access and target; body includes `existingRequestUid` (spec edge case).
- `422 Unprocessable Entity`: duration above policy maximum or instance ceiling; body includes `maxDurationSeconds` so the UI can state the maximum (FR-022, US1 scenario 5).
- `403`: target kind not allowed by the policy, Server Admin requested, role elevation disabled for the org.

### `GET /api/access-requests`

List requests visible to the caller.

Query parameters:
- `view`: `mine` (requests made by the caller) | `to-decide` (requests waiting for the caller as approver) | `all` (org admins only).
- `state`: optional, one or more of `pending`, `approved`, `denied`, `expired`, `revoked`, `cancelled`, `failed`.
- `limit` (default 50, max 200), `cursor` (opaque).

Response `200`: `{ "items": [Request], "nextCursor": string | null }`.

### `GET /api/access-requests/{uid}`

Returns the request with its resource card, approvers snapshot, timeline and grant (if any).

Responses: `200`; `404` when the caller is not requester, approver or org admin (FR-044 — do not reveal existence).

### `POST /api/access-requests/{uid}/decision`

Approve or deny.

```json
{ "action": "approve" }
```

- `action`: `approve` | `deny`.
- Recorded with `channel: "web"` (FR-014).

Responses:
- `200`: returns the updated request. For a two-approval policy, the state remains `pending` after the first approval.
- `403`: caller is the requester (FR-012) or not a resolved approver or org admin.
- `409`: request is already decided, expired, revoked, cancelled or failed; the existing state is returned in the body (FR-013).

### `POST /api/access-requests/{uid}/cancel`

Requester cancels a pending request. `200` or `409` when not pending.

### `POST /api/access-requests/{uid}/extend`

Create an extension (FR-024). Body is the same as create, minus `kind` and `target`, which are copied from the current grant. Creates a new request with `parentRequestUid` set. `201`, `409` if the grant is not active, `422` if the new end exceeds policy.

### `POST /api/access-requests/{uid}/revoke`

Approver or org admin ends an active grant early (US9 scenario 4). Reverts through the grant reverter (FR-017). `200` with state `revoked`; `409` if no active grant.

## Inbox

Use `GET /api/access-requests?view=to-decide` and `view=mine`. There is no separate inbox resource (FR-043).

## Policies

### `GET /api/access-requests/policies?homeType={type}&homeUid={uid}`

Returns the policy for a home and whether it is inherited (folder inheritance, FR-034). Response includes `inheritedFrom` when applicable.

### `PUT /api/access-requests/policies`

Create or replace a policy for a home.

```json
{
  "home": { "type": "folder", "uid": "folder-uid" },
  "approvers": [{ "userId": 12 }, { "teamId": 4 }],
  "requiredApprovals": 2,
  "defaultDurationSeconds": 3600,
  "maxDurationSeconds": 7200,
  "allowedKinds": ["resource_access", "role_elevation"],
  "slackContactPointUid": "slack-cp-uid",
  "onCallSourceUid": "oncall-uid"
}
```

Rules:
- Caller must hold Admin on the home or be an org admin (FR-036). Org home policy requires org admin (US10 scenario 2).
- `maxDurationSeconds` is capped at the instance ceiling on save (US10 scenario 4).
- `requiredApprovals` ∈ {1, 2}.
- `slackContactPointUid` must reference an existing Slack contact point (spec assumptions). If that point has no token, the save is refused with `422` and a message explaining Slack cannot update messages (research.md R-06, V-5).
- Response: `200` with the policy. Secrets are never returned.

Errors: `403` for callers without rights, `422` for validation errors.

### `DELETE /api/access-requests/policies/{uid}`

Removes a non-org policy. Pending requests keep their snapshot. Org default policy cannot be deleted, only replaced.

## Org settings

### `GET /api/access-requests/settings` and `PUT /api/access-requests/settings`

Org admin only (FR-037). Fields: `enabled` (bool), `roleElevationEnabled` (bool), `defaultPolicy` (see policies).

Instance-level settings are not editable through the API. They come from `[access_requests]` in configuration (FR-038):
`enabled`, `max_grant_duration`, `sweep_interval`, `cross_org_enabled`, `oncall_cache_ttl`.

## On-call sources

### `PUT /api/access-requests/oncall-sources` / `GET` / `DELETE /{uid}`

Org admin or policy home admin can manage sources. Body follows `contracts/on-call-sources.md`. `secureSettings` are write-only.

### `POST /api/access-requests/oncall-sources/{uid}/test`

Runs the on-call check without caching and returns:

```json
{
  "status": 200,
  "body": "...response body truncated to 4 KB...",
  "emails": ["alice@example.com"]
}
```

Responses: `200` (includes upstream status even if the upstream failed); `422` for invalid configuration. Secrets never appear in `body` (FR-032). Body is truncated.

## Team membership requests

Use the same `POST /api/access-requests` with `kind: "team_membership"` and `target: { "type": "team", "uid": "<team id>" }`. Home is the team (FR-005).

## Role elevation

Use `POST /api/access-requests` with `kind: "role_elevation"` and `target: { "type": "org" }`. When requested from a dashboard, include `home: { "type": "folder", "uid": "..." }` (FR-005, US6). `level` must be `Editor` or `Admin`. Server Admin is refused.

## Response: Request object

```json
{
  "uid": "req_01",
  "kind": "resource_access",
  "target": { "type": "dashboard", "uid": "abc123", "title": "Checkout latency" },
  "level": "Edit",
  "durationSeconds": 7200,
  "justification": "Investigating the checkout latency alert.",
  "home": { "type": "folder", "uid": "folder-uid", "title": "Payments" },
  "requester": { "userId": 7, "login": "dana", "email": "dana@example.com" },
  "state": "pending",
  "requiredApprovals": 2,
  "approvalsCount": 1,
  "needsAttention": false,
  "approvers": [{ "userId": 12, "login": "eve", "source": "policy" }],
  "resourceCard": { "title": "...", "folderPath": "...", "description": "...", "tags": [], "adminHolders": ["eve"] },
  "decisions": [{ "actor": "eve", "action": "approve", "channel": "web", "decidedAt": "..." }],
  "grant": { "state": "active", "startAt": "...", "endAt": "..." },
  "slackMessage": { "channel": "C123", "ts": "..." },
  "createdAt": "...",
  "decidedAt": null
}
```

Fields `decisions` and `grant` are present only for callers allowed to view (FR-044). `slackMessage` is omitted for non-approvers.

## Errors summary

| Status | Meaning |
|--------|---------|
| 400 | Malformed request or invalid field |
| 403 | Caller not allowed for this action |
| 404 | Not found, or caller may not view the request (do not reveal existence) |
| 409 | Conflict: duplicate pending, already decided, grant not active |
| 422 | Valid shape, failed policy rule (duration ceiling, Slack contact point without token) |
| 500 | Unexpected error; logged with source `accessrequests` |

## Compatibility

- Versioned under `/api/access-requests` with no version segment. Breaking changes require a new prefix, because the frontend and API clients ship on different cadences (AGENTS.md).
- Server-side fields may be added without notice; clients must ignore unknown fields.
