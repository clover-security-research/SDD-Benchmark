# Contract: HTTP API

**Feature**: `001-alert-response-actions` | Entities: [../data-model.md](../data-model.md) | Permissions: [permissions-and-config.md](./permissions-and-config.md)

Declared in `pkg/services/ngalert/api/tooling/definitions/response_actions.go`, generated into the alerting OpenAPI specification, authorised in `pkg/services/ngalert/api/authorization.go`.

## Common rules

- All routes require a logged-in user, are bound to the user's current organisation, and return **404** when the feature is off.
- Errors use the standard Grafana error body (`message`, `messageId`, `statusCode`).
- An object the caller is not allowed to read answers **404**, never 403, so existence is not revealed (FR-045).
- No response of any route contains a secure value. Secure headers appear as `{"name": "...", "secure": true}` and in `secureFields`.
- Timestamps are RFC 3339; durations are Prometheus-style strings (`4h`).

## Actions

| Method and path | Permission | Result |
|---|---|---|
| `GET /api/v1/alerting/actions` | `alert.actions:read` | 200 list of Action |
| `GET /api/v1/alerting/actions/{uid}` | `alert.actions:read` | 200 Action, including `attachedRuleCount` |
| `POST /api/v1/alerting/actions` | `alert.actions:write` | 201 Action |
| `PUT /api/v1/alerting/actions/{uid}` | `alert.actions:write` | 200 Action; 409 on `version` mismatch |
| `DELETE /api/v1/alerting/actions/{uid}` | `alert.actions:write` | 204; 409 `alerting.actions.in-use` with the rule count |
| `POST /api/v1/alerting/actions/{uid}/test` | `alert.actions:write` | 200 TestResult |

Additional checks: `operation: api_request` needs `alert.actions.grafana-api:write` for create, update and test; disabling approval or lowering the quorum needs `alert.actions.runs:approve`.

**Action**

```json
{
  "uid": "restart-job",
  "name": "Restart worker",
  "description": "",
  "type": "http",
  "inputs": [{ "name": "queue", "type": "string", "default": "", "required": true }],
  "http": {
    "method": "POST",
    "url": "https://automation.example.com/api/jobs/{{ .Inputs.queue }}/run",
    "headers": [
      { "name": "Content-Type", "value": "application/json" },
      { "name": "Authorization", "secure": true }
    ],
    "body": "{\"instance\": \"{{ .Labels.instance }}\"}",
    "bodyFormat": "json",
    "acceptedStatusCodes": ["2xx"],
    "timeoutSeconds": 10,
    "allowedDestinations": []
  },
  "secureFields": { "Authorization": true },
  "requiresApproval": false,
  "quorum": 0,
  "approvalReceiver": "",
  "recordResponseBody": true,
  "version": 3,
  "createdBy": "…", "updatedBy": "…", "created": "…", "updated": "…"
}
```

- Write requests send secure values in `secureHeaders: {"Authorization": "Bearer …"}`. Omitting a name keeps the stored value, unless `url` or `allowedDestinations` changed, in which case every secure header must be supplied (**400** `alerting.actions.secure-values-required`).
- `type: grafana` replaces `http` with `grafana: {"operation": "...", ...}`.
- **400** covers: template does not parse, URL not `http`/`https` or containing credentials, variable host without `allowedDestinations`, timeout out of range, invalid inputs, quorum outside 1–3.

**Test request** — `{"sample": true}` or `{"ruleUid": "...", "instance": "<labels hash>"}`, plus optional `inputs`. A real instance requires read access to its rule (otherwise 404).

**TestResult** — `{"sent": true, "runUid": "...", "request": {...}, "responseStatus": 200, "responseHeaders": {...}, "responseBody": "...", "durationMs": 12, "error": ""}`. For an action that requires approval: `sent: false` with `request` only. Test runs are stored with trigger `test`.

## Attachments (inside rule payloads)

Not a separate endpoint. Ruler, provisioning, export (JSON, YAML, HCL), file provisioning and the app-platform `AlertRule` kind gain:

```yaml
response_actions:
  - action_uid: restart-job
    mode: automatic        # or manual
    run_on_resolve: false
    inputs: { queue: payments }
    runtime_inputs: []
```

(`responseActions`, `actionUid`, `runOnResolve`, `runtimeInputs` in camel-case formats.) Saving a rule that names an unknown action, omits a required input or supplies a value of the wrong type returns **400** `alerting.actions.invalid-attachment`. The field is ignored on read and refused on write while the feature is off.

## Runs

| Method and path | Permission | Result |
|---|---|---|
| `POST /api/v1/alerting/rules/{ruleUid}/actions/{actionUid}/run` | `alert.actions:run` on the rule's folder, plus rule read | 202 Run |
| `GET /api/v1/alerting/action-runs` | `alert.actions:read`; filtered to rules the caller can read | 200 page of RunSummary |
| `GET /api/v1/alerting/action-runs/{uid}` | as above | 200 Run |
| `GET /api/v1/alerting/action-runs/{uid}/curl` | as above | 200 `text/plain` |
| `POST /api/v1/alerting/action-runs/{uid}/approve` | `alert.actions.runs:approve`, plus rule read | 200 ApprovalResult |
| `POST /api/v1/alerting/action-runs/{uid}/reject` | `alert.actions.runs:approve`, plus rule read | 200 Run |
| `POST /api/v1/alerting/action-runs/{uid}/cancel` | requester of the run | 200 Run |
| `GET /api/v1/alerting/rules/{ruleUid}/instances/{labelsHash}/response-events` | rule read | 200 list of timeline events (runs, acknowledgements, link silences) |

**Start a manual run** — body `{"instance": "<labels hash>", "inputs": {...}}`.

- **404** if the rule is not readable. **403** without run permission. **400** `alerting.actions.not-attached` if the action is not attached to that rule in manual mode; **400** `alerting.actions.unknown-instance` if the instance does not currently exist for the rule; **400** if `inputs` names anything outside the attachment's `runtimeInputs` or has a wrong type.
- The response is the Run in state `queued`, `running`, a final state, or `pending_approval`.

**List filters** — `ruleUid`, `actionUid`, `state`, `trigger`, `from`, `to`, `limit` (≤ 500), `continue`. Test runs appear only for callers with `alert.actions:write`.

**Run**

```json
{
  "uid": "…", "state": "failed", "stateReason": "unexpected_status",
  "trigger": "automatic", "onResolve": false,
  "action": { "uid": "restart-job", "name": "Restart worker", "type": "http" },
  "rule": { "uid": "…", "title": "…", "folderUid": "…" },
  "instance": { "labelsHash": "…", "labels": { "…": "…" }, "currentState": "Alerting" },
  "requestedBy": null,
  "quorum": 0,
  "decisions": [{ "user": "…", "decision": "approve", "source": "grafana", "at": "…" }],
  "expiresAt": null,
  "request": { "method": "POST", "url": "…", "headers": { "Authorization": "[REDACTED:Authorization]" }, "body": "…" },
  "response": { "status": 404, "headers": { "…": "…" }, "body": "…", "bodyTruncated": false },
  "error": "…", "attempt": 1,
  "created": "…", "startedAt": "…", "finishedAt": "…", "durationMs": 87
}
```

`instance.currentState` is read live so approvers see the alert's present state (FR-029).

**ApprovalResult** — `{"outcome": "approved" | "already_approved" | "executed", "run": Run}`.

- `already_approved` is a 200 with the message "Already approved by you" (FR-027).
- **403** `alerting.actions.self-approval` for the requester. **409** `alerting.actions.run-not-pending` with the current state (`expired`, `rejected`, …) when the run can no longer be approved.

**curl** — the stored request as a command line; secure values appear as the same placeholders (FR-046).

## Organisation response settings

| Method and path | Permission | Result |
|---|---|---|
| `GET /api/v1/alerting/response-settings` | `alert.actions.settings:read` | 200 `{"linksMode": "on", "signingKeyId": "…", "apiRequestGrants": [...]}` |
| `PUT /api/v1/alerting/response-settings` | `alert.actions.settings:write` | 200; 400 if a grant is on the deny-list or exceeds the caller's own permissions |
| `POST /api/v1/alerting/response-settings/rotate-link-key` | `alert.actions.settings:write` | 200; all issued links stop working |

The signing key is never returned.
