# Contract: HTTP API `/api/access-requests`

**Feature**: `001-access-requests` | R*n* → [research.md](../research.md) | entities → [data-model.md](../data-model.md)

All routes are registered only when the `accessRequests` toggle and `[access_requests] enabled` are on; otherwise they return 404. Handlers carry `swagger:route` annotations (`make swagger-gen`). JSON in and out. Errors use Grafana's standard `{ "message", "messageId", "statusCode" }` with `messageId` prefixed `accessrequest.`.

## Rules that apply to every route

| # | Rule |
|---|---|
| G1 | Authentication is required (session or token) except for the Slack interaction endpoint, which is authenticated by signature ([slack-and-oncall.md](./slack-and-oncall.md)). Anonymous access → 401. |
| G2 | The acting user is always the authenticated identity. No route accepts a user ID, login or e-mail to act *as* or request *for* (FR-004). Unknown body fields are rejected. |
| G3 | Requests are created and decided by human users only: service accounts may create requests for themselves through the API (spec assumption: "automation … for the identity it authenticates as") but can never decide, revoke or be approvers. Disabled users are refused. |
| G4 | A request addressed by UID that the caller is not entitled to view (not requester, not currently eligible approver, not org admin of the owning org) → **404**, identical to a non-existent UID (FR-013). |
| G5 | State-changing routes are `POST`/`PUT`/`DELETE` only. No `GET` changes state (FR-021). |
| G6 | Response bodies are built from per-audience DTOs (`RequesterView`, `ApproverView`, `PolicyView`); there is no shared struct serialised to both audiences. Secrets are never present in any DTO. |
| G7 | Authorization shown below as an RBAC action is evaluated server-side on the **system-derived** home, never on a home or scope named by the client. |

## Requester routes (evaluated for the user, across orgs)

### `GET /api/access-requests/preview`

Query: `kind`, `targetKind`, `targetRef`, `orgId` (optional; default active org), `level` (optional), `originDashboardUid` (elevation, optional).

`200`:

```jsonc
{
  "shape": "minimal",              // or "detailed"
  "kind": "resource",
  "targetKind": "dashboard",
  "targetRef": "abc123",           // echo of what the caller sent
  "levels": ["View", "Edit", "Admin"],
  "defaultDurationSeconds": 3600,
  "maxDurationSeconds": 28800,
  "allowPermanent": false,
  "existingRequest": null,         // RequesterView of the caller's own pending request, if any
  // present only when shape == "detailed":
  "target": { "title": "...", "folderTitle": "...", "url": "..." },
  "currentLevel": "View",
  "alreadyHasAccess": false,
  "approverNames": ["Ada L.", "Platform team"]
}
```

- `minimal` is returned whenever the caller cannot already read the target: target exists but is hidden, does not exist, org does not exist, caller is not a member. In that shape `levels`, durations and `allowPermanent` are derived from instance settings and `targetKind` only, and the response is identical for all those cases (R5).
- `detailed` contains only fields the caller could obtain from existing APIs with their current permissions; `approverNames` (display names only — no login, e-mail, IDs or channels) only if the caller can read the home (FR-011).
- Not available (cross-org off, org disabled, elevation disabled/externally synced, data sources unsupported) → `200 { "available": false }` for members; for non-members when cross-org is off → 404 (today's behavior).

### `POST /api/access-requests`

Body: `{ kind, targetKind, targetRef, orgId?, level, durationSeconds | permanent, justification, originDashboardUid?, home?, extendsGrantUid? }`.

- `201` → `RequesterView`. For a `minimal`-shape target the response is the same whether or not the target exists.
- `200` → existing `RequesterView` when an identical request is already pending (US1-8).
- `400` validation (justification, level, duration over the **instance** maximum, mismatching `home` — the latter only for `detailed` shape).
- `409` `accessrequest.alreadyHasAccess`; `422` policy refusal with the maximum / reason — **both only when shape is `detailed`** (R5).
- `429` pending cap, rate limit or denial cool-down (evaluated before target resolution).
- `extendsGrantUid` must name an active grant of the caller for the same target and level; otherwise it is ignored and the request is an ordinary one.

`RequesterView`: `{ uid, orgId, kind, targetKind, targetRef, level, durationSeconds, permanent, justification, state, stateReason?, created, decidedAt?, grant?: { startsAt, endsAt, state }, timeline: [{ type, at, channel?, actorName? }], approverNames? }` — `actorName`/`approverNames` only if the caller can read the home or the request has been approved.

### `GET /api/access-requests/mine`

Caller's own requests in all orgs, newest first; filter `state`; paginated. → `RequesterView[]`.

### `GET /api/access-requests/:uid`

Returns `RequesterView` to the requester, `ApproverView` to eligible approvers and org admins (G4 otherwise). A caller who is both (impossible for deciding) gets `RequesterView`.

### `POST /api/access-requests/:uid/cancel`

Requester only, pending only. `200`; `409` if not pending.

## Approver routes (evaluated in the caller's active org = owning org)

### `GET /api/access-requests/inbox`

Pending requests the caller may decide **now** (eligibility evaluated per request; the caller's own requests are never included). Org admins may pass `scope=org&state=…` to list every *resolved* request in the org (US9). → `ApproverView[]`.

`ApproverView` = request fields + `requester: { name, login, email, external }`, `target: { title, location }`, `home`, `approvers: [{ name, kind }]`, `requiredApprovals`, `approvals`, `announcedIn?`, `notApprovableReason?`, `elevationWarning?`, full `timeline` with actor names and channels. Extra target details (data source connection info, folder contents) are **not** part of this DTO; the UI links to the target, where the approver's own permissions apply (FR-012).

### `POST /api/access-requests/:uid/approve` · `POST /api/access-requests/:uid/deny`

No body. Authorization = `decisions.Decide` (R6): caller ≠ requester (always), eligible at this moment, request pending. Responses: `200 ApproverView`; `404` (G4: caller may not view the request); `403 accessrequest.ownRequest` when the caller is the requester (they may view it, so this reveals nothing), whatever roles or permissions they hold; `403 accessrequest.notEligible` when the caller may view but not decide; `409 accessrequest.notPending`; `422 accessrequest.notApprovable` with reason code when re-validation fails (FR-025).

### `POST /api/access-requests/:uid/revoke`

Eligible approver of the request or org admin; not the requester acting as approver of their own request. Grant must be active. Access is removed before the response is sent. `200`; `409` if no active grant.

## Policy routes

| Route | Authorization |
|---|---|
| `GET /api/access-requests/policies/:homeKind/:homeRef` | `accessrequests.policies:read` on that home (404 otherwise, so policy existence is not revealed) |
| `PUT /api/access-requests/policies/:homeKind/:homeRef` | `accessrequests.policies:write` on that home; body `version` for optimistic concurrency |
| `DELETE /api/access-requests/policies/:homeKind/:homeRef` | same |
| `POST /api/access-requests/policies/:homeKind/:homeRef/oncall/test` | same as write; rate-limited; see [slack-and-oncall.md](./slack-and-oncall.md) |
| `GET /api/access-requests/receivers` | signed in + policy-write on at least one home; returns only Slack-capable receivers the **caller** can read: `{ uid, name, interactive }` |

`homeKind` ∈ `folder`, `team`, `datasource`. `PolicyView` returns secrets only as `{ "configured": true }`. `PUT` semantics for secrets: omitted ⇒ keep; value ⇒ replace; and if `oncall.type`, URL or host differ from the stored ones, omitted secrets ⇒ **cleared** and the save is refused with `422 accessrequest.secretRequired` when the source needs one (FR-043). Folder/team/data source policy bodies containing elevation fields or `allowedKinds: ["elevation"]` → 400.

## Org settings routes — all require `accessrequests.settings:read` / `:write`

| Route | Purpose |
|---|---|
| `GET/PUT /api/access-requests/settings` | `{ enabled, elevationEnabled, crossOrgEnabled }` |
| `GET/PUT /api/access-requests/settings/default-policy` | org default policy (may allow `elevation`) |
| `GET/POST /api/access-requests/elevation-rules`, `PUT/DELETE …/:uid`, `POST …/:uid/oncall/test` | elevation rules (R7) |
| `GET/PUT/DELETE /api/access-requests/slack-integrations/:receiverUid` | signing secret (write-only) + workspace ID; additionally requires `alert.notifications.receivers:write` on the receiver; `GET` returns the interaction URL to paste into Slack |

## In-app notifications

| Route | Notes |
|---|---|
| `GET /api/access-requests/notifications?unread=true` | caller's own items, re-filtered by current entitlement |
| `POST /api/access-requests/notifications/read` | `{ ids }` — only the caller's own |
| `GET /api/access-requests/summary` | `{ inboxCount, unreadCount }` for the nav badge |

## Frontend routes (SPA; all require sign-in)

`/access-requests` (inbox + my requests), `/access-requests/:uid` (detail, timeline, approve / deny / revoke / cancel / extend), `/access-requests/new?kind=…&targetKind=…&targetRef=…&orgId=…` (stand-alone form; also rendered in place on error pages), `/admin/access-requests` (org settings), plus an *Access requests* tab on folder, team and data source pages. E-mail and Slack links point to `/access-requests/:uid` only.
