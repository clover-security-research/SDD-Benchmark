# Contract: Action library API

Base path: `/api/v1/alerting/response-actions`. It is registered in `pkg/services/ngalert/api` and described in Swagger in `pkg/services/ngalert/api/tooling/definitions/response_actions.go`. The handler base is generated with `make swagger-gen`.

All endpoints:

- Require a signed-in user. They are unavailable (`404`) when the `alertingResponseActions` toggle or `[unified_alerting.response_actions] enabled` is off.
- Are org-scoped through the request's org.
- Return errors in Grafana's standard `errutil` JSON shape: `{"message": "...", "messageId": "alerting.responseActions.<reason>", "statusCode": N}`.

Field-level shapes are defined in [data-model.md](../data-model.md#action).

## Permissions

| Endpoint | Required |
|---|---|
| `GET` list, `GET` one | `alert.actions:read` |
| `POST` create | `alert.actions:write`. Org admin role is also needed when `type=grafana` and `grafana.operation=api_request` (FR-041). |
| `PUT` update | `alert.actions:write`. Also `alert.actions:approve` if the stored action has `approval.required=true` (FR-023). Also org admin for `api_request`. |
| `DELETE` | `alert.actions:write` (plus approve when approval is required) |
| `POST .../test` | `alert.actions:write`. Real-instance tests also need read access to the instance's rule folder. |

## `GET /api/v1/alerting/response-actions`

Query parameters: `type` (`http` or `grafana`), `query` (substring of the name), `limit` (default 100, max 1000), `continue` (opaque).

`200`:

```json
{
  "items": [ /* Action, secure values masked */ ],
  "continue": "opaque-or-empty"
}
```

## `GET /api/v1/alerting/response-actions/{uid}`

`200`: an Action. `404`: unknown in this org.

Every secure header is returned as `{"name": "Authorization", "secure": true}`, with no `value` key (FR-005).

Each item and each single read also includes `attachedRules: [{ruleUID, title, folderUID}]`. Only rules the caller can read are listed by title. The rest are counted in `attachedRulesHiddenCount`.

## `POST /api/v1/alerting/response-actions`

Request body: `ActionSpec` (data-model). Secure headers are sent as `{"name": "...", "value": "...", "secure": true}`.

| Status | When |
|---|---|
| `201` | Created. Returns the stored Action (masked). |
| `400` | Validation error, with one `messageId` per rule: `invalidURLTemplate`, `noAllowedDestinations`, `invalidDestinationPattern`, `timeoutOutOfRange` (1–60 s), `invalidAcceptedCodes`, `duplicateInputName`, `invalidQuorum` (1–3), `invalidGrafanaOperation`, `invalidApiPath` (must start with `/api/`, no scheme, host, or `..`). |
| `403` | Missing a permission listed above. |
| `409` | `nameTaken`. Names are unique per org (FR-001). |

## `PUT /api/v1/alerting/response-actions/{uid}`

Request body: the full `ActionSpec` plus `version` (optimistic lock).

- A secure header sent without `value` keeps its stored value. Sending `value` replaces it.
- If `http.url` or `http.allowedDestinations` changed and the request keeps any stored secure value without re-sending it, the server returns `400 secureValuesMustBeReentered` and lists the affected header names (FR-006).
- A successful update increments `version`. In the same transaction, every run of this action in `pending_approval` moves to `expired` with reason `action_changed` (FR-026).

| Status | When |
|---|---|
| `200` | Returns the updated Action. |
| `400` | Validation errors as for create, plus `secureValuesMustBeReentered`. |
| `403` | Missing permission. For approval-related edits, `messageId` is `approvalPermissionRequired`. |
| `409` | `versionConflict` or `nameTaken`. |

## `DELETE /api/v1/alerting/response-actions/{uid}`

| Status | When |
|---|---|
| `204` | Deleted. |
| `409` | `actionInUse`. The body includes `attachedRules` (FR-009). Rules the caller cannot read appear only as a count. |

## `POST /api/v1/alerting/response-actions/{uid}/test`

Request body:

```json
{
  "instance": {
    "mode": "sample" | "existing",
    "ruleUID": "only when mode=existing",
    "fingerprint": "only when mode=existing",
    "labels": {"...": "only when mode=sample"},
    "annotations": {"...": "..."},
    "values": {"A": 1.0}
  },
  "inputs": {"name": "value"},
  "spec": { /* optional unsaved ActionSpec to test; secure values come from the stored action if omitted */ }
}
```

`200`:

```json
{
  "run": { /* Run with trigger "test" (see runs-api.md) */ },
  "sent": true,
  "warnings": [{"field": "http.body", "message": "reference .Labels.target_host has no value in the sample"}]
}
```

- For approval-required actions, `sent` is `false`, `run.state` is `succeeded` with `run.reason = "not_sent_requires_approval"`, and only `run.request` is filled (FR-008).
- Test runs are never retried. They count toward the per-org rate limit.
- An unsaved `spec` whose URL or destinations differ from the stored action cannot use stored secure values (FR-006). Each such header must be supplied again, otherwise the response is `400 secureValuesMustBeReentered`.

## Usage statistics and metrics

These are emitted by the backing service, not part of the HTTP contract:

- Usage statistics `stats.alerting.response_actions.actions.<type>.count` and `stats.alerting.response_actions.attachments.<mode>.count`.
- The metrics listed in [plan.md](../plan.md#observability).
