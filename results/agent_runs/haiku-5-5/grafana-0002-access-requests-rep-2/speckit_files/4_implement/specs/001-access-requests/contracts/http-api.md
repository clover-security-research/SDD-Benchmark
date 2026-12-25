# Contract: Access Requests HTTP API

**Feature**: `001-access-requests` | **Data model**: [data-model.md](../data-model.md) | **Research**: [R1, R7](../research.md)

Base path: `/api/access-requests`. Every route requires a signed-in user, is refused when the `accessRequests` toggle is off (FR-043), and is scoped to the caller's organization unless a cross-org field is stated. The route group is registered in `pkg/api/` and calls into `pkg/services/accessrequests/`.

Errors use Grafana's existing JSON error shape (`{"message": "..."}`). Refusals that a user can act on carry a `message` that names the cause (for example the maximum allowed duration or the allowed kinds).

## Conventions

- Dates and durations: request durations are integer seconds. Timestamps are RFC 3339 in responses.
- Enumerations are lowercase strings as defined in the data model.
- The API never returns secret values (on-call credentials, Slack signing secrets).

---

## Request page support

### `GET /api/access-requests/preview`

Returns the request card before submission (FR-040). Visible to any signed-in user.

Query parameters:

| Name | Required | Notes |
|---|---|---|
| `kind` | yes | `resource_access`, `team_membership`, `role_elevation`. |
| `target_type` | yes | `dashboard`, `folder`, `datasource`, `team`, `org`. |
| `target_uid` | conditional | Required except for `org`. For a cross-org target, pass `target_org_id`. |
| `target_org_id` | no | Defaults to the caller's org. |
| `home` | no | Explicit home (`type` and `uid`). Derived server-side when omitted (FR-006 requires it from programmatic callers). |

Response `200`:

```json
{
  "target": {"type": "dashboard", "uid": "abc", "title": "Payments latency", "folder_path": ["Payments"], "description": "...", "tags": ["payments"]},
  "snapshot": {"folder_dashboards": null, "datasource": null},
  "current_admins": [{"name": "Ada", "login": "ada", "email": "ada@example.com"}],
  "home": {"type": "folder", "uid": "payments"},
  "allowed_kinds": ["resource_access"],
  "allowed_levels": ["View", "Edit", "Admin"],
  "default_duration_seconds": 7200,
  "max_duration_seconds": 14400,
  "approvers": [{"user_id": 3, "name": "Grace", "channels": ["email", "web"]}],
  "slack": {"contact_point": "payments-approvals"},
  "role_elevation_offered": true,
  "cross_org": false
}
```

- `approvers` lists who will be asked and where, so the page can show it before submission (FR-039).
- `role_elevation_offered` is `false` when an org admin has disabled role elevation for the org (User Story 7 scenario 5).
- `cross_org` is `true` when the target is in another organization that the instance allows (FR-004).

Errors: `403` when the target kind is not offered to the caller (for example elevation when disabled); `404` when the target does not exist at all (the request page is not shown for missing targets).

---

## Requests

### `POST /api/access-requests`

Creates a request (FR-002, FR-003). Requests from the programmatic interface must include `home` (FR-006).

Request body:

```json
{
  "kind": "resource_access",
  "target": {"type": "dashboard", "uid": "abc", "org_id": 1},
  "level": "Edit",
  "home": {"type": "folder", "uid": "payments"},
  "duration_seconds": 7200,
  "justification": "Investigating the Payments latency alert"
}
```

Response `201`:

```json
{
  "uid": "req_01",
  "state": "pending",
  "approvers": [{"user_id": 3, "name": "Grace", "channels": ["email", "web", "slack"]}],
  "notified_at": "2026-12-24T10:00:00Z"
}
```

Refusals (`422`, with a message):

| Condition | Message names |
|---|---|
| Duration above the policy or instance maximum | the maximum allowed duration (User Story 1 scenario 4) |
| Kind not allowed by the home's policy | the allowed kinds (FR-027) |
| Level not valid for the target type | the valid levels |
| Open request for the same requester, target and level | the existing request uid (edge case) |
| Target is Server Admin | refused outright (FR-044) |
| Cross-org disabled for a cross-org target | the setting is off (User Story 8 scenario 3) |

### `GET /api/access-requests/{uid}`

Returns the request card and timeline (FR-039, FR-041). Visible to the requester, the approvers and org admins. Other users receive `404`, not `403`, so the existence of a request is not revealed.

Response includes `state`, `decisions[]` (each with `decider`, `outcome`, `channel`, `decided_at`), `grant` (when present: `starts_at`, `ends_at`, `state`), `can_decide`, `can_revoke`, and `can_extend`.

`can_decide` is `false` for the requester (FR-009) and for any user who has already decided with the same approver identity.

### `GET /api/access-requests?role=requester|approver&state=...`

Lists requests for the inbox. `role=approver` returns requests waiting for the caller's decision, including requests reached through a team or a folder Admin role. Org admins can pass `role=org_admin` to see requests with no eligible approver (edge case).

---

## Decisions

### `POST /api/access-requests/{uid}/decisions`

Request body:

```json
{ "outcome": "approve", "channel": "web" }
```

`channel` is `web` or `email` for signed-in decisions. Slack decisions use the Slack contract, and on-call decisions are recorded by the service and are not accepted here.

Responses:

- `200`: decision recorded. Body includes the new `state`. When two approvals are required and only one has been recorded, `state` is still `pending`.
- `409`: the request is already decided, expired or cancelled (FR-012). Message: "already decided". The request is not changed.
- `403`: the caller is the requester (FR-009), or is not an eligible approver.

---

## Grants

### `POST /api/access-requests/{uid}/revoke`

Ends an active grant early (FR-023). Allowed for approvers and org admins.

Response `200`: `{"state": "revoked", "grant": {"state": "revoked", "ended_at": "..."}}`. The access is removed within one minute (FR-018). Errors: `409` when there is no active grant.

### `POST /api/access-requests/{uid}/extend`

Opens a new request linked to the current grant (FR-021). Body as for `POST /api/access-requests`, with `parent_request_uid` set to `{uid}`. The extension goes through approval again. On approval the existing grant's end time is moved, and no second grant is created.

### `POST /api/access-requests/{uid}/cancel`

Withdraws a pending request by its requester. Response `200` with `state: cancelled`. `409` if the request is not pending.

---

## Policies

### `GET /api/access-requests/policies?home_type=...&home_uid=...`

Returns the policy that applies to a home, with `inherited_from` when it comes from a parent folder or the org default (FR-024).

### `PUT /api/access-requests/policies?home_type=...&home_uid=...`

Creates or updates a policy. Allowed for Admins of the home and for org admins (FR-026). Others receive `403`, and a viewer sees the policy read-only.

Request body:

```json
{
  "approver_user_ids": [],
  "approver_team_ids": [12],
  "required_approvals": 2,
  "default_duration_seconds": 3600,
  "max_duration_seconds": 14400,
  "allowed_kinds": ["resource_access"],
  "slack_contact_point_uid": "payments-approvals",
  "oncall_source": {"type": "http", "endpoint": "https://oncall.example.com/payments", "email_path": "$.oncall[*].email", "headers": {"Authorization": "Bearer ..."}}
}
```

Response `200` returns the saved policy. `max_duration_seconds` is capped at the instance maximum; the response shows the capped value and `capped: true` (User Story 6 scenario 4). Secret values are write-only: responses show `"headers": {"Authorization": "set"}` and never the value.

### `POST /api/access-requests/policies/oncall/test`

Runs **Test source** (FR-037) for an on-call source. Body is the same `oncall_source` object. Response:

```json
{"status": 200, "body": "{\"oncall\":[{\"email\":\"grace@example.com\"}]}", "emails": ["grace@example.com"], "error": null}
```

Secret header values in `body` are masked before return. Refused for callers who cannot edit the policy.

---

## Organization settings

### `GET /api/access-requests/settings` and `PUT /api/access-requests/settings`

Org admins only (FR-042). Fields: `enabled` (turn Access Requests off for the org), `role_elevation_enabled`, and `default_policy` (the org default policy, same shape as above).

---

## Notifications

### `GET /api/access-requests/notifications?unread=true`

Returns the caller's in-app notifications (R11). `POST /api/access-requests/notifications/{id}/read` marks one read.

---

## Slack interactions

Documented separately in [slack-interactions.md](./slack-interactions.md). The route `POST /api/access-requests/slack/interactions` is not part of the signed-in API and is authenticated by the Slack signature or the posted-message check, as that contract describes.

---

## Stability

- Routes are versioned by the feature toggle, not by path. The toggle is in public preview, so breaking changes before general availability are allowed and listed in the release notes.
- The API is added to the generated OpenAPI document (`make swagger-gen`, R14).

## Implementation notes

Where this contract is silent, the server follows the frontend types in `public/app/features/access-requests/types.ts`.

- **Lists**: `GET /api/access-requests` returns `{"items": [...]}`. Each item has `uid`, `kind`, `state`, `target` (`type`, `uid`, `org_id`, `title`, `folder_path`, `description`, `tags`), `level`, `home` (`type`, `uid`), `requester` (`name`, `login`), `duration_seconds` and `created_at`.
- **Detail**: `GET /api/access-requests/{uid}` has the same `target` and `requester` shapes, plus `justification`, `duration_seconds`, `current_admins`, `approvers`, `decisions`, `grant` (`state`, `starts_at`, `ends_at`, `reverted_at` when set), `decided_at`, `can_decide`, `can_revoke` and `can_extend`.
- **Notifications**: `GET /api/access-requests/notifications` returns `{"items": [...]}`. Each item has `id`, `kind`, `request_uid`, `title`, `created_at` and `read_at`, which is `null` until the notification is read.
- **Decisions and cancel**: both return `{"uid", "state"}`. A decision that still needs another approval returns `pending`.
- **Revoke**: returns `{"uid", "state", "grant": {"state", "starts_at", "ends_at", "ended_at"}}`. `ended_at` is when the revoke was recorded.
- **Extend**: `POST /api/access-requests/{uid}/extend` takes `duration_seconds` and `justification` and answers `201` with the create response. The target, level and home come from the parent request. A body that also sends them is accepted and those fields are ignored.
- **Organization settings**: `PUT /api/access-requests/settings` is a partial update. A switch left out of the body keeps its stored value. The route does not write `default_policy`; the organization default is saved with `PUT /api/access-requests/policies?home_type=org`. `default_policy` is `null` until one is saved.
- **Policies without a saved policy**: when no policy is saved for the home, its parent folders or the organization, the built-in defaults are returned with `inherited_from` set to `null`. `can_edit` is `true` for the home's admins and organization admins.
- **Test source**: the optional `home_type` and `home_uid` query parameters name the policy whose admins may run the test, and are validated as on the policy route. Without them only an organization admin may run it. `status` is `null` when the source returned no HTTP status.
- **Cross-org requests**: the request is stored in the requester's organization, and `target_org_id` names the owning organization. Approvers and org admins of the owning organization can view, decide and revoke the request, and receive its notifications, which are stored in that organization. Every other organization gets `404`. The Slack contact point and the on-call source are read from the owning organization.
- **Slack unsigned contact points**: the payload is parsed before the posted-message check, because that check needs the channel and action from it. Signed contact points verify the signature before any parsing.
