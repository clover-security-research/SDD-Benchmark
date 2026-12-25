# Contract: HTTP API

All paths start with `/api/v1/response-actions` unless noted. Definitions go in `pkg/services/ngalert/api/tooling/definitions/response_actions.go`; run `make` in `api/tooling` and then `make swagger-gen`. Library endpoints carry the `stable` tag because the Terraform provider uses them.

Errors use `errutil` and the usual Grafana error body. Paths return `404` when the feature is off. Objects the caller may not see also return `404`, so their existence is not revealed.

## Library

| Method and path | Permission | Notes |
|---|---|---|
| `GET /actions` | `alert.actions:read` | Filters: `query`, `type` |
| `POST /actions` | `alert.actions:write` | Org admin for `grafana_api` |
| `GET /actions/{uid}` | `alert.actions:read` | |
| `PUT /actions/{uid}` | `alert.actions:write` | `alert.actions:approve` too for protected changes. `409` if `version` is stale |
| `DELETE /actions/{uid}` | `alert.actions:write` | `409` while attached |
| `GET /actions/{uid}/rules` | `alert.actions:read` | Rules the caller can read, plus `hiddenCount` |
| `GET /actions/export`, `GET /actions/{uid}/export` | `alert.actions:read` | `format=yaml|json|hcl`. Secure values are omitted |

`X-Disable-Provenance` works as for other provisioning endpoints. Provisioned actions are read-only in the UI.

```json
{
  "uid": "restart-worker",
  "name": "Restart ingestion worker",
  "description": "Launches the AWX restart job",
  "type": "http",
  "inputs": [{ "name": "env", "type": "string", "required": true, "default": "prod" }],
  "settings": {
    "method": "POST",
    "url": "https://awx.example.com/api/v2/job_templates/42/launch/",
    "headers": [{ "name": "Authorization", "secure": true, "isSet": true }],
    "contentType": "application/json",
    "body": "{\"limit\": \"{{ .Labels.host }}\"}",
    "acceptedStatusCodes": "200-299",
    "timeoutSeconds": 10,
    "allowedHosts": []
  },
  "approval": { "required": true, "quorum": 2, "contactPoint": "sre-leads" },
  "version": 3,
  "provenance": "",
  "created": "2027-01-12T09:00:00Z",
  "createdBy": "u000000012",
  "updated": "2027-01-12T09:00:00Z",
  "updatedBy": "u000000012"
}
```

For secure headers, a request sends `value` to set it, or `isSet: true` without `value` to keep it. Responses never contain `value`. Keeping a value while changing the destination returns `400` with code `alerting.response-actions.secretsRequired`.

`DELETE` conflict:

```json
{ "messageId": "alerting.response-actions.inUse", "extra": { "rules": [{ "uid": "r1", "title": "Ingestion lag" }], "hiddenCount": 2 } }
```

## Test and preview

| Method and path | Permission | Notes |
|---|---|---|
| `POST /actions/preview` | `alert.actions:write` | Renders, does not send. Returns the masked request and warnings |
| `POST /actions/test` | `alert.actions:write` | Sends. Creates a run with trigger `test`. Org admin for `grafana_api` |

Both accept a stored `uid`, or an unsaved `action` with an optional `uid` whose stored secrets may be reused if the destination is unchanged. `alert` is `{ "sample": true }` or `{ "ruleUid": "…", "instanceKey": "…" }`, which requires read access to that rule. `test` also needs `confirmationId`.

If the **stored** action requires approval, sending its test needs approval too, whatever the unsaved copy says.

## Runs

| Method and path | Permission | Notes |
|---|---|---|
| `POST /runs` | Edit access to rules in the rule's folder | Body: `ruleUid`, `instanceKey`, `actionUid`, `confirmationId`. Returns `202` and the run. Repeating `confirmationId` returns the same run with `200` |
| `POST /runs/preview` | As above | What the confirmation dialog shows |
| `GET /runs` | Read access to rules | Filters: `ruleUid`, `actionUid`, `instanceKey`, `state`, `trigger`, `from`, `to`. Cursor pagination |
| `GET /runs/{uid}` | Read access to the rule | Full detail |
| `POST /runs/{uid}/approve`, `POST /runs/{uid}/reject` | Approver with an interactive session | See below |

`POST /runs` refuses with `400` if the action is not attached in Manual mode or the instance does not belong to the rule, and with `409` if the instance is not firing.

`GET /runs` applies folder permissions in SQL, so page sizes and totals cover only visible runs.

**Approve** results, all with `200` and `{ "result": …, "approvals": 1, "quorum": 2, "state": … }`:

| `result` | Meaning |
|---|---|
| `counted` | Recorded; more approvals needed |
| `quorum_reached` | Recorded; the run was released |
| `already_approved` | "Already approved by you" |

Not eligible returns `403` with one of `requesterCannotApprove`, `notInteractive`, `missingPermission`. A run that is no longer pending returns `409` with its state.

## Instances and timeline

| Method and path | Permission | Notes |
|---|---|---|
| `GET /rules/{ruleUid}/instances` | Read access to the rule | Current instances with `instanceKey`, labels, state and manual actions the caller may run |
| `GET /rules/{ruleUid}/events` | Read access to the rule | Acknowledgements and link silences. Filters: `instanceKey`, `from`, `to` |

## Organization settings

| Method and path | Permission | Notes |
|---|---|---|
| `GET /settings`, `PUT /settings` | Org admin | `{ "linksEnabled": true, "version": 4 }` |
| `POST /settings/rotate-link-key` | Org admin | Invalidates every outstanding link |
| `GET /identity`, `PUT /identity` | Org admin | `{ "permissions": [{ "action": "dashboards:write", "scope": "folders:uid:abc" }], "version": 2 }` |

`PUT /identity` returns `400` for permanently denied permissions and `403` for ones the caller does not hold.

## Response links (no login)

| Method and path | Notes |
|---|---|
| `POST /links/describe` | Body: `{ "token": "…" }`. Changes nothing |
| `POST /links/confirm` | Body: `{ "token": "…", "name": "Jonas", "confirmationId": "…" }` |

The generated alerting routes are always wrapped in `middleware.ReqSignedIn`, so these two are registered by hand, outside that group, in `pkg/services/ngalert/api/api.go`. They accept requests without a session and use the session, if any, only for attribution and for `run`. They are the only response-action endpoints without an authorization entry in `authorization.go`, and a test asserts this.

`POST` keeps tokens out of URLs and logs. Both responses set `Cache-Control: no-store`. Details in [response-links.md](./response-links.md).

## Changes to existing APIs

| API | Change |
|---|---|
| Ruler (`/api/ruler/grafana/…`) | `grafana_alert.response_actions` on read and write |
| Provisioning (`/api/v1/provisioning/alert-rules`, rule groups, exports) | `responseActions` on read, write and export (YAML, JSON, HCL) |
| `rules.alerting.grafana.app` `AlertRule`, `v0alpha1` and `v1beta1` | `spec.responseActions` |
| Alertmanager alerts and alert groups | `__alert_response_ref__` removed from responses |

```json
"responseActions": [
  { "actionUid": "restart-worker", "mode": "automatic", "runOnResolve": false, "inputs": { "env": "prod" } }
]
```

**Every write path**: a missing field or `null` keeps the current attachments, and `[]` removes them. New rules default to none.
