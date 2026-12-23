# Access Requests HTTP Contract

This contract describes the Grafana HTTP operations required by the feature. All routes are additive. Authentication and authorization are enforced by Grafana and the access-request service; hiding a UI action is never authorization.

## Common rules

- JSON request and response bodies use UTF-8. Timestamps are RFC 3339 UTC.
- Organization scope is resolved from the session and validated owning resource. A caller cannot select another namespace by supplying an organization ID.
- Request and policy mutations use resource-version preconditions. A stale update returns `409 Conflict`; clients reload before retrying.
- Lists are paginated with opaque continuation tokens and are scoped to the caller's relationship to the request. Requesters see their requests; eligible approvers and organization administrators see requests they can review.
- The API never accepts a requester UID, decision actor, grant start/end timestamp, or approval outcome as trusted request-creation input.
- Expected errors: `400` invalid kind/duration/body; `401` unsigned-in; `403` caller cannot perform the operation or cross-organization requests are disabled; `404` unknown target/request; `409` stale version or terminal request; `422` policy constraint or target no longer grantable; `429` configured limits; `5xx` transient service failure.

## Request context

`GET /api/access-requests/context?kind={resource-kind}&uid={target-uid}`

Returns safe metadata for a valid dashboard, folder, data source, or team and the request options allowed by its resolved policy. The server may return this metadata to a signed-in user who lacks resource read permission. It must not reveal metadata for a nonexistent target. For another organization, context is requestable only when the instance cross-organization setting is enabled.

Example response:

```json
{
  "target": { "kind": "dashboard", "uid": "cpu-overview", "title": "CPU Overview", "orgId": 12 },
  "approvalHome": { "kind": "folder", "uid": "infra", "title": "Infrastructure" },
  "requestable": true,
  "accessLevels": ["view", "edit", "admin"],
  "defaultDurationSeconds": 28800,
  "maximumDurationSeconds": 28800,
  "policyRevision": 4
}
```

## Submit and read requests

`POST /api/access-requests`

```json
{
  "kind": "resource",
  "target": { "kind": "dashboard", "uid": "cpu-overview" },
  "access": "view",
  "durationSeconds": 3600,
  "justification": "Investigating the production latency alert"
}
```

Team membership requests use `kind: "team_membership"`, a team target, and permitted `durationSeconds` or `permanent: true`. Role requests use `kind: "org_role"`, an organization target, and `access: "editor"` or `"admin"`. `extensionOfGrantUid` may be supplied only for a reminder-generated extension request belonging to the caller. The server resolves the owner, policy, requester, and approval home.

Returns `201 Created` with request UID, owning organization, status, policy summary, eligible approver display names, and timestamps. On-call approval may make the returned request approved immediately; the response then includes grant state.

`GET /api/access-requests?status={status}&continue={token}&limit={n}` lists visible requests.

`GET /api/access-requests/{requestUid}` returns request summary, status, decision timeline, and grant period when visible to the caller.

## Decide and revoke

`POST /api/access-requests/{requestUid}/decisions`

```json
{
  "outcome": "approve",
  "resourceVersion": "12"
}
```

Authenticated Grafana user identity and `grafana` channel are derived server-side. Eligible approvers and organization administrators may decide; the requester is always rejected as an actor. Approval-count and immediate-denial rules are applied atomically. A valid successful response returns the updated request and grant status. A repeat action after completion returns `409` or the idempotent prior result when its idempotency key matches.

`POST /api/access-requests/{requestUid}/revoke`

```json
{ "resourceVersion": "15", "reason": "Incident resolved" }
```

Only an eligible approver or organization administrator may revoke an active grant. The service records the actor and removes only that grant's access contribution.

## Policies and organization settings

`GET /api/access-requests/policies/{homeKind}/{homeUid}` reads the applicable policy and inheritance source.

`PUT /api/access-requests/policies/{homeKind}/{homeUid}` replaces a policy using an `If-Match` resource version. Only administrators of that folder, team, or data source, or organization administrators for organization policy, may update it. A successful update increments revision and appends an audit event.

`GET /api/access-requests/settings` and `PUT /api/access-requests/settings` read or update organization-level settings. Organization administrators may change organization enablement, role elevation, and organization defaults. Instance-wide enablement, cross-organization requests, and maximum duration are configured by the instance operator, not through this organization endpoint.

`POST /api/access-requests/policies/{homeKind}/{homeUid}/on-call/test` tests the configured resolver using the same timeout and validation path as request submission. Only policy administrators may call it. The result includes success/failure, selected identity fields needed to verify mapping, and timestamp; provider secrets and raw credentials are never returned.

## Slack actions

`POST /api/access-requests/slack/actions` is the Slack interactive callback. It verifies the provider request signature and timestamp, resolves the Slack actor to a Grafana identity, validates the signed action token and request version, then invokes the same decision operation used by Grafana. The token is short-lived, bound to one request/action, and unusable for arbitrary targets. Duplicate callbacks are idempotent. The response updates the original Slack message with the accepted outcome or a safe expired/unauthorized status.

## Supported integrated workflows

Internal Grafana workflows call the same request-creation service with their authenticated actor, target, and intended approval home. They do not write request resources directly or supply approval results. The service validates the intended home against the target, organization, policy, and feature settings before creating the request.
