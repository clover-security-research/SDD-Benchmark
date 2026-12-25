# Contract: HTTP API

Base path `/api/alerting/response-actions`. All routes return 404 when `alertingResponseActions` is off. Errors use Grafana's standard `{message, traceID}` body. Secure header values are never returned; a header is returned as `{"name": "Authorization", "secure": true}` and a PUT with `secure: true` and no `value` keeps the stored value.

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET | `/actions` | `alert.response-actions:read` | List actions (filter `type`, `q`) |
| POST | `/actions` | `:write` (Admin for `api_request`) | Create (FR-001..005) |
| GET | `/actions/{uid}` | `:read` | Get |
| PUT | `/actions/{uid}` | `:write` (Admin for `api_request`) | Update, bumps `version` |
| DELETE | `/actions/{uid}` | `:write` | 409 with `rules: [...]` when in use |
| POST | `/actions/{uid}/test` | `:write` | Render and send against `{instance}` or sample; returns masked request and response (FR-006). Creates a `test` run visible to the author only |
| GET | `/runs` | `:read` + rule read | List; filters `ruleUid, actionUid, state, trigger, from, to`, paging `limit, cursor`; scoped to readable rules |
| GET | `/runs/{uid}` | rule read | Run detail (FR-033) |
| GET | `/runs/{uid}/curl` | rule read | `{ "curl": "curl -X POST ... -H 'Authorization: <SECRET:Authorization>' ..." }` |
| POST | `/runs` | `:read` + rule read + Editor-level on folder (FR-021) | Manual run: `{ruleUid, actionUid, instanceLabels, inputs}`. 201 with run. 409 if the instance does not exist in current state |
| POST | `/runs/{uid}/approve` | `:approve` | Idempotent. 200 `{state, approvals, quorum, alreadyApproved}` |
| POST | `/runs/{uid}/reject` | `:approve` | Terminal. 409 if already decided |
| GET | `/runs/pending` | `:approve` | Pending approvals for the caller |
| GET | `/instances/timeline` | rule read | Runs and acknowledgements for `ruleUid` + labels |
| GET / PUT | `/settings` | org Admin | `{responseButtonsEnabled}` |

Statuses: 400 validation (field-level `errors: [{field, message}]`), 403 permission, 404 not found, 409 state conflict, 429 per-org cap (the run is still recorded as `failed`).

## Action payload (create/update)

```json
{
  "name": "Restart ingestion worker",
  "description": "",
  "type": "http",
  "inputs": [{"name": "env", "type": "string", "default": "prod", "required": true}],
  "http": {
    "method": "POST",
    "url": "https://awx.internal/api/v2/job_templates/42/launch/",
    "headers": [{"name": "Authorization", "value": "Bearer ...", "secure": true}],
    "body": "{\"extra_vars\": {\"host\": {{ json .Labels.host }}}}",
    "acceptedStatus": ["2xx"],
    "timeoutSeconds": 10
  },
  "requiresApproval": true,
  "quorum": 2
}
```
Grafana type replaces `http` with `grafana: {operation, params}`.

## Rule payload extension

Rule definitions (ruler API, provisioning API, export in JSON/YAML/HCL) gain an optional field:

```json
"response_actions": [{"action_uid": "abc", "mode": "manual", "run_on_resolve": false, "inputs": {"env": "prod"}}]
```
Validated on save. Omitted for data-source-managed and recording rules. Terraform `grafana_rule_group` gets a matching `response_action` block (external provider repo; tracked as a follow-up).

## Authorization wiring
New actions and fixed roles are defined in `pkg/services/ngalert/accesscontrol/`. Route definitions live in `pkg/services/ngalert/api/authorization.go`.
