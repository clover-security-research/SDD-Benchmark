# Contract: Access Requests HTTP API

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Base path: `/api/access-requests` (org-scoped via the session org, as other `/api` routes). Every route is registered only when the `accessRequests` toggle is on (FR-049); otherwise the route is absent and the normal 404 is returned. JSON in and out. Errors use the existing Grafana error envelope `{"message": "..."}`.

Authorization column: **R** requester (any signed-in user with a valid identity, not anonymous), **A** resolved approver for the request or org admin, **PA** admin of the item's home (folder, team or data source admin) or org admin, **OA** org admin.

Input is validated on the server for every field, including identifiers, level, role, home, duration and justification (FR-054). The browser is never trusted.

## Items and access

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/item?kind=dashboard\|folder\|datasource&uid=...` | R | Item summary for the request page (FR-003). Returns the same body for a missing item and for an item the user cannot see that is not missing (no existence leak beyond today's behaviour). Missing items return 404 with a plain message. |
| GET | `/team/{teamUid}` | R | Team summary and membership policy for the request page. |
| GET | `/eligibility?kind=...&target=...&level=...` | R | Returns one of `already_has_access`, `pending_exists` (with request uid), `requestable` (with policy maxima and allowed durations), `refused` (with reason, e.g. kind not allowed, elevation disabled). Used before submit (FR-004, FR-005, US1 scenarios 3 and 4). |

## Requests

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/requests` | R | Create a request (FR-001, FR-007). Body below. Returns the created or existing pending request. |
| GET | `/requests/{uid}` | R, A, OA | Card and timeline (FR-048). Others get 404. |
| GET | `/requests?scope=mine\|to-decide\|all` | R / A / OA | Inbox lists. `all` is OA only. |
| POST | `/requests/{uid}/cancel` | R | Requester cancels own pending request (FR-006). |
| POST | `/requests/{uid}/decision` | A | Body `{"outcome": "approve" \| "deny"}`. Records channel `web`. Refused when already decided (FR-015). |
| POST | `/requests/{uid}/end` | A, OA | End an active grant early; moves request to `revoked` (FR-024). |
| POST | `/requests/{uid}/extend` | R | Opens a new request for the same access (US8). Returns the new request. |

### POST /requests body

```json
{
  "kind": "view | edit | admin | query | member | role_editor | role_admin",
  "targetType": "dashboard | folder | datasource | team | org",
  "targetUid": "string",
  "durationSeconds": 3600,
  "justification": "string, max 1000 chars, plain text",
  "home": { "type": "folder | team | datasource | org", "uid": "string" }
}
```

- `home` is required (FR-007). For `role_editor` or `role_admin`, the server verifies `home` against the requester's last dashboard context and falls back to `org` (FR-008). The client value is not trusted for elevation.
- `durationSeconds` is validated ≥ 900. Values above the cap are accepted and returned with `durationCapped: true`, `grantedDurationSeconds` set to the cap (FR-021).

### Response (created or existing)

```json
{
  "uid": "string",
  "state": "pending | approved | denied | expired | revoked | cancelled",
  "displayStatus": "awaiting_approval | no_eligible_approver | null",
  "existing": false,
  "kind": "...",
  "targetType": "...",
  "targetUid": "...",
  "requestedDurationSeconds": 3600,
  "grantedDurationSeconds": 3600,
  "durationCapped": false,
  "justification": "string (plain text)",
  "approvers": [ { "login": "string", "name": "string", "channels": ["email", "in_app", "slack"] } ],
  "notifiedAt": "RFC3339",
  "grant": { "startsAt": "RFC3339", "endsAt": "RFC3339", "state": "active | ended" } | null,
  "timeline": [ { "event": "string", "actor": "string | null", "channel": "string | null", "at": "RFC3339" } ]
}
```

- `approvers` and `channels` are resolved server-side (FR-003, SC-010).
- `existing: true` when a pending request for the same item and level already exists (FR-005, US1 scenario 4). The response is 200 with that request; no duplicate is created.
- Status codes: 201 created; 200 existing; 403 policy refusal (kind not allowed, elevation disabled, instance cross-org disabled); 409 already has access (FR-004) with body `{"message": "...", "reason": "already_has_access"}`; 400 invalid input; 404 unknown target (no existence leak).

### POST /requests/{uid}/decision

- 200 with the updated request when the decision is recorded or the quorum is met.
- 200 with `{"alreadyDecided": true, ...}` when the request is already decided and the outcome matches; 409 when it conflicts with the existing outcome (FR-015, US2 scenario 7). The existing outcome is always included.
- 403 if the caller is not a resolved approver and not an org admin (FR-016). The requester gets 403 for their own request, even as org admin (FR-011, SC-004).

## Policies

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/policies/{homeType}/{homeUid}` | PA | Policy with inheritance source (FR-032). |
| PUT | `/policies/{homeType}/{homeUid}` | PA | Create or replace policy (FR-033). `maxDurationSeconds` capped to instance max (FR-035). Returns the saved policy. Refused for non-admins with 403 (US6 scenario 3). |
| DELETE | `/policies/{homeType}/{homeUid}` | PA | Remove the item policy; falls back to inheritance or org default. |
| GET | `/policies/org/default` | OA | Org default policy (FR-032, FR-047). |
| PUT | `/policies/org/default` | OA | Set org default (FR-047). |

`homeType` is one of `folder`, `team`, `datasource`, `org`.

Policy body:

```json
{
  "approvers": [ { "type": "user | team", "id": 1 } ],
  "requiredApprovals": 1,
  "defaultDurationSeconds": 3600,
  "maxDurationSeconds": 28800,
  "allowedKinds": ["view", "edit"],
  "teamPermanentAllowed": false,
  "slackContactPointUid": "string | null",
  "oncallSourceId": 0
}
```

## On-call sources

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/oncall-sources` | PA / OA | List. Secrets are never returned (FR-030). |
| POST | `/oncall-sources` | OA | Create. Credentials write-only (FR-030). |
| PUT | `/oncall-sources/{id}` | OA | Update. Omitted secret keeps the stored value; a new value replaces it. |
| POST | `/oncall-sources/{id}/test` | OA | Returns response status and body from the source (FR-029, US5 scenario 5). The body is shown to OA only. |

Details of the source-specific request and response handling are in [oncall-source.md](./oncall-source.md).

## Org controls

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/settings` | OA | Org enable flag, elevation enable flag (FR-047). |
| PUT | `/settings` | OA | Update. Non-OA gets 403 (US10 scenario 4). |

## Slack

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/api/access-requests/slack/interactions` | Slack signature or resolved identity, see [slack-interactions.md](./slack-interactions.md) | Receives button clicks (FR-040..043). |

## Observability

Operators read counts and timings through the existing metrics endpoint (FR-053). No separate route.

## Error and status summary

| Code | Meaning |
|---|---|
| 200 | Read, or existing request or already-decided outcome returned |
| 201 | Request created |
| 400 | Invalid input (FR-054) |
| 403 | Not permitted for caller (role, policy, elevation disabled, cross-org disabled) |
| 404 | Unknown item or request, or a request the caller may not see (no leak) |
| 409 | Already has access; or decision conflicts with existing outcome |
| 429 | Rate limit on request creation (recommended; not in spec, decide during implementation) |
| 503 | On-call or Slack upstream unavailable where a synchronous call is required (does not block request creation; on-call failures fall back per FR-027) |
