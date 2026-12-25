# Contract: HTTP API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

Routes are defined in `pkg/services/ngalert/api/tooling/definitions/response_actions.go` and generated like the other ngalert APIs. Base path: `/api/v1/ngalert/response-actions`. JSON in and out.

## Rules for every route

- Requires a Grafana session or token, except the two `/alerting/respond` routes at the end.
- With the `alertingResponseActions` toggle off, or `[unified_alerting.response_actions] enabled = false`, every route answers `404`.
- The org is always the caller's org. An identifier from another org answers `404` (FR-053).
- A resource the caller may not see answers `404`, not `403`, where the spec asks that existence is not revealed (runs).
- Errors use Grafana's standard error body (`message`, `messageId`, `statusCode`). `messageId` values start with `alerting.responseActions.`.
- Secure header values are never present in any response body.
- List routes take `limit` (default 50, maximum 500) and `cursor`, and return `nextCursor`.

## Library

| Method and path | Permission | Purpose |
|---|---|---|
| `GET /actions` | `alert.actions:read` | List actions. Filter: `type`, `query` (name) |
| `GET /actions/{uid}` | `alert.actions:read` | One action, including `attachedRuleCount` and `eligibleApproverCount` |
| `POST /actions` | `alert.actions:write` | Create |
| `PUT /actions/{uid}` | `alert.actions:write` (+ `alert.actions:approve` in the cases of FR-030) | Replace; body must carry the current `version` |
| `DELETE /actions/{uid}` | `alert.actions:write` | Delete; refused while attached |
| `POST /actions/{uid}/test` | `alert.actions:write` | Test a saved action |
| `POST /actions/test` | `alert.actions:write` | Test an unsaved definition (body contains the action) |
| `POST /actions/lint` | `alert.actions:write` | Validate templates and return warnings (for the editor) |

Creating or replacing an action whose Grafana operation is `api_request` additionally requires the org Admin role (FR-011).

### Action object

```json
{
  "uid": "restart-ingest",
  "name": "Restart ingestion worker",
  "description": "",
  "type": "http",
  "inputs": [{ "name": "queue", "type": "string", "default": "default", "required": false }],
  "settings": {
    "method": "POST",
    "url": "https://awx.example.com/api/v2/job_templates/42/launch/",
    "headers": { "Content-Type": "application/json" },
    "body": "{\"extra_vars\": {\"host\": {{ .Labels.host | toJson }}}}",
    "acceptedStatusCodes": ["2xx"],
    "timeoutSeconds": 10
  },
  "secureHeaders": { "Authorization": true },
  "requiresApproval": false,
  "quorum": 0,
  "approvalContactPoint": "",
  "version": 3,
  "createdBy": "u1", "updatedBy": "u1",
  "created": "2026-12-24T10:00:00Z", "updated": "2026-12-24T10:00:00Z"
}
```

On write, `secureHeaders` is a map of header name to value. A name omitted keeps its stored value; a name set to `null` removes it. On read it is a map of name to `true`.

### Library errors

| Status | When |
|---|---|
| `400` | Validation failed: bad template, template in a forbidden URL position, secure header with a templated host, quorum outside 1–3, timeout outside 1–60, unknown contact point |
| `403` | Missing permission; change needs approve permission (FR-030); `api_request` by a non-admin |
| `409` | Name already used; `version` out of date; delete while attached (message includes the number of rules); secure headers must be re-entered after a scheme or host change |

### Test

Request: `{ "instance": { "ruleUid": "...", "labels": { ... } } | null, "inputs": { ... } }`. With `instance` null a built-in sample instance is used. A real instance must belong to a rule the caller can read (FR-013).

Response `200`: a Run object (below) with `trigger: "test"`. The test goes through the executor, so destination rules, masking, the rate limit and recording all apply. If the action requires approval the run is returned in `pending_approval` with `request` filled from the rendered, masked request and nothing sent.

## Runs

| Method and path | Permission | Purpose |
|---|---|---|
| `GET /runs` | rule read, applied per row | List. Filters: `ruleUid`, `actionUid`, `state`, `trigger`, `instanceHash`, `from`, `to` |
| `GET /runs/{uid}` | rule read; or approve permission while pending; or actions write for rule-less tests | One run with approvals |
| `POST /runs` | `alert.actions:run` on the rule's folder and rule read | Request a manual run |
| `POST /runs/{uid}/approve` | `alert.actions:approve` | Approve |
| `POST /runs/{uid}/reject` | `alert.actions:approve` | Reject |
| `POST /runs/{uid}/cancel` | requester of the run | Cancel a pending run |

### Request a manual run

```json
{ "ruleUid": "r1", "actionUid": "restart-ingest", "instanceHash": "9f2c…", "inputs": { "queue": "priority" }, "linkToken": null }
```

Accepted only when the action is attached to that rule in manual mode, the instance currently belongs to that rule, and `inputs` names only inputs the attachment leaves open, each valid for its type (FR-022). `linkToken` may be given instead of the three identifiers when the request comes from a notification's Run button; the token is verified as in [response-links.md](./response-links.md) and the trigger is recorded as `link`.

Responses: `201` with the Run (`running`, a final state, or `pending_approval`); `400` invalid inputs; `403` no run permission; `404` rule, action or instance not found, not visible, or not attached. A run refused by the rate cap is still created, with `state: "failed"`, `reason: "rate_limited"`.

### Approve, reject, cancel

No request body besides `{ "surface": "grafana" | "notification" }`.

| Status | Meaning |
|---|---|
| `200` | Decision recorded. Body is the Run. When this approval completed the quorum the handler waits for the execution (up to the action timeout) and the Run carries the result |
| `200` with `"alreadyDecided": true` | The caller had already approved; nothing changed (FR-027) |
| `403` | Caller is the requester, is not a human user, or lacks approve permission |
| `409` | Run is no longer pending (rejected, cancelled, expired, already executed) |

### Run object

```json
{
  "uid": "run-abc",
  "action": { "uid": "restart-ingest", "name": "Restart ingestion worker", "type": "http", "version": 3 },
  "ruleUid": "r1", "ruleTitle": "Ingest lag", "folderUid": "f1",
  "instance": { "hash": "9f2c…", "labels": { "host": "web-1" } },
  "event": "firing",
  "trigger": "automatic",
  "requester": { "uid": "u7", "name": "Asha" },
  "source": "scheduler",
  "state": "succeeded", "reason": "",
  "quorum": 0,
  "approvals": [{ "user": { "uid": "u9", "name": "Jonas" }, "decision": "approve", "surface": "grafana", "at": "…" }],
  "snapshot": { "settings": { }, "inputs": { } },
  "request": { "method": "POST", "url": "https://…", "headers": { "Authorization": "[REDACTED]" }, "body": "…" },
  "attempts": [{ "n": 1, "startedAt": "…", "durationMs": 212, "status": 201, "error": "" }],
  "response": { "status": 201, "headers": { }, "body": "…", "truncated": false },
  "error": "",
  "durationMs": 212,
  "requestedAt": "…", "startedAt": "…", "finishedAt": "…", "expiresAt": null
}
```

Requests sent to receivers carry `X-Grafana-Action-Run-Id: <uid>` and `X-Grafana-Action-Attempt: <n>` on every attempt (FR-019).

## Acknowledgements and timeline

| Method and path | Permission | Purpose |
|---|---|---|
| `GET /acknowledgements?ruleUid=&instanceHash=` | rule read | List acknowledgements for a rule or instance |
| `POST /acknowledgements` | `alert.instances:write` and rule read | Acknowledge from Grafana (`ruleUid`, `instanceHash`) |

The frontend builds the instance timeline from state history plus `GET /runs` and `GET /acknowledgements` filtered by instance.

## Org settings

| Method and path | Permission | Purpose |
|---|---|---|
| `GET /settings` | `alert.actions:read` | `{ "buttonsEnabled": true, "buttonsSupported": true, "linkValidity": "168h", "maxLinkSilenceDuration": "24h" }` |
| `PUT /settings` | org Admin | `{ "buttonsEnabled": false }` |

`buttonsSupported` is false when the org's notifications are rendered by a remote Alertmanager.

## Rule APIs

Existing routes gain the attachment field; see [rule-attachments.md](./rule-attachments.md).

## No-login pages

Served by Grafana as HTML, not under `/api`. No authentication. See [response-links.md](./response-links.md) for behaviour.

| Method and path | Purpose |
|---|---|
| `GET /alerting/respond?t=<token>` | Show what the link will do. Changes nothing |
| `POST /alerting/respond` | Form fields `t` and `name`. Performs Acknowledge or Silence |

Both answer `429` when the per-link or per-source limit is exceeded, and a refusal page with status `403` for links that fail verification.
