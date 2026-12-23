# Response Actions HTTP Contract

This document defines the intended versioned Grafana HTTP API and notification-template behavior for implementation. The API uses Grafana's authenticated session, organization context, standard JSON errors and RBAC checks except the explicitly restricted response-link confirmation endpoints. API/client schemas are to be generated from the repository's chosen alerting API source.

## Common rules

- API base path: `/api/v1/response-actions`.
- All authenticated operations require the `alertingResponseActions` feature toggle and organization-level feature enablement.
- Action library reads/writes use organization-wide response-action read/write permission. Attachment edits, manual runs, run detail/history and instance lookups also require the associated rule's folder access. Approval/rejection requires approval permission plus access to the associated rule.
- Secure configuration writes accept secret values; reads return `secureFields: {headerName: true}` only. A missing secret field in an update leaves its existing value unchanged; an explicit clear operation removes it. Never echo secrets in errors.
- Error responses use Grafana's normal API error envelope. Validation errors identify the invalid field without including secure input values.

## Authenticated API

| Method and path | Purpose and authorization |
|---|---|
| `GET /api/v1/response-actions/actions` | List organization actions. Requires response-action read. |
| `POST /api/v1/response-actions/actions` | Create an action. Requires response-action write. |
| `GET /api/v1/response-actions/actions/{actionUid}` | Read action with secure-field presence only. Requires response-action read. |
| `PUT /api/v1/response-actions/actions/{actionUid}` | Replace/update an action; secure-field omission preserves existing value. Requires response-action write. |
| `DELETE /api/v1/response-actions/actions/{actionUid}` | Delete an unattached action. Requires response-action write. |
| `POST /api/v1/response-actions/actions/{actionUid}/test` | Render and execute against a supplied sample alert or authorized selected instance; returns status, redacted headers, up to 4 KiB body and duration without persisting a run. Requires write permission and instance access when applicable. |
| `GET /api/v1/response-actions/rules/{ruleUid}/attachments` | List actions attached to a Grafana-managed rule. Requires rule read. |
| `PUT /api/v1/response-actions/rules/{ruleUid}/attachments` | Replace the rule's attachment set with action references, mode, inputs and run-on-resolve values. Requires rule edit and response-action read. |
| `POST /api/v1/response-actions/rules/{ruleUid}/attachments/{attachmentUid}/runs` | Request a manual run for an authorized active alert instance. Returns a run in `pendingApproval` or `queued`. Requires rule access and response-action write/run permission. |
| `GET /api/v1/response-actions/runs` | List runs filtered by rule, alert instance, action, state and time. Each result is filtered by associated rule access; requires response-action read. |
| `GET /api/v1/response-actions/runs/{runUid}` | Read run, approvals and redacted request/outcome. Requires associated rule read. |
| `POST /api/v1/response-actions/runs/{runUid}/approvals` | Approve pending run. Request body may contain an optional comment. Requires approval permission, non-requester identity, and associated rule access. Duplicate approval returns success with `result: "alreadyApprovedByYou"`. |
| `POST /api/v1/response-actions/runs/{runUid}/rejection` | Reject pending run with optional comment. Requires approval permission, eligible non-requester identity, and associated rule access. |
| `POST /api/v1/response-actions/rules/{ruleUid}/response-links` | Issue a signed, short-lived response link for an active alert instance. Supports `acknowledge` or bounded `silence` operations (`instance`, `rule`, or rule-constrained `explicitLabels` scope). Requires response-action read and associated rule read access. |
| `GET /api/v1/response-actions/settings` | Read organization feature, response-link, retention and execution-limit settings. Requires organization administrator/read permission. |
| `PUT /api/v1/response-actions/settings` | Update organization settings. Requires organization administrator permission. |

### Representative schemas

Action writes accept:

```json
{
  "name": "Restart service",
  "description": "Request service restart",
  "type": "webRequest",
  "inputs": [{ "name": "service", "type": "string", "required": true }],
  "config": {
    "method": "POST",
    "url": "https://ops.example.net/services/{{ .Inputs.service }}/restart",
    "headers": { "Authorization": "Bearer {{ .Secrets.token }}" },
    "body": "{}",
    "acceptedStatuses": [200, 202],
    "timeoutSeconds": 10
  },
  "secureSettings": { "token": "write-only credential" },
  "approvalPolicy": { "requiredApprovals": 2 }
}
```

Action reads replace secure values with presence metadata:

```json
{
  "uid": "action-uid",
  "type": "webRequest",
  "secureFields": { "token": true },
  "config": { "method": "POST", "url": "https://ops.example.net/...", "timeoutSeconds": 10 }
}
```

An attachment has `actionUid`, `mode` (`automatic` or `manual`), `runOnResolve` (default `false`) and `inputValues`. A run read includes `uid`, references, alert context, trigger, requester, state, approval summary, redacted request, response status/headers/body preview, duration, attempt count and sanitized error. It never includes resolved credential values.

## Anonymous response-link flow

| Method and path | Behavior |
|---|---|
| `GET /response-actions/links/{opaqueToken}` | Validate token and display a minimal confirmation page for acknowledge or silence. This operation is read-only and must not mutate alert state. Return `Cache-Control: no-store` and `Referrer-Policy: no-referrer`; do not load third-party assets. |
| `POST /response-actions/links/{opaqueToken}/confirm` | Apply the token's single scoped acknowledge/silence operation after explicit confirmation. Revalidate signature/expiry, organization enablement, response-link setting, rule and alert-instance state, scope and parameters. A repeated confirmation returns the prior outcome idempotently. |

The token authorizes only its encoded organization, active alert instance, operation and validated parameters. It cannot authorize arbitrary actions or approvals. If the organization disables links, the alert/rule no longer exists, the alert is no longer eligible, or the token is altered/expired, no operation is applied and the page returns a clear unavailable result. A template or notification preview GET cannot apply an operation.

## Notification template controls

Extend Grafana-managed notification template rendering and sample preview with a typed response-control descriptor. A template author can request:

- Acknowledge for the current alert instance, with optional comment.
- Silence for `1h`, `4h`, `24h`, or a supplied duration; scope `instance`, `rule`, or `explicitLabels`; optional matchers and comment.
- Run a manual action or approve a run using an authenticated Grafana link.

Renderers for Slack, Microsoft Teams, email and webhook payloads emit links/control representations appropriate to each channel. Acknowledge and silence links target the anonymous confirmation flow. Run and approval links target Grafana and require sign-in and permission. Template preview renders the same controls using sample alert context without issuing usable mutation tokens.

## API invariants

- Reject invalid types, missing required inputs, unsafe URL schemes/destinations, timeout above 60 seconds, malformed accepted statuses, quorum outside 1–3, unsupported rule types and invalid silence scopes before side effects.
- Missing template variables produce a visible test/render failure and prevent sending.
- Automatic retries cover network failures and server errors only, at most two retries with backoff; terminal run state and final sanitized result are retained.
- A unique automatic-run event returns the existing run rather than creating another row.
- All run list/detail/copy results contain redacted request data. Copy as curl serializes that safe snapshot and does not retrieve the secret store.
