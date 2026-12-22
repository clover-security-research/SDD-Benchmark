# Contract: Response Actions REST API

**Feature**: `001-alert-response-actions` | Source of truth after implementation: `pkg/services/ngalert/api/tooling/definitions/response_actions.go` (Swagger), which generates `generated_base_api_response_actions.go` and is merged into `public/api-merged.json`.

**Common rules**
- Base path: `/api/v1/alerting/response-actions`. Every endpoint requires a signed-in user and works within the user's current org.
- When the `alertingResponseActions` toggle or `[unified_alerting.response_actions] enabled` is off, every route returns `404`.
- Error body: the standard Grafana error shape `{ "message": string, "messageId": string, "statusCode": int }`. `messageId` uses the `alerting.responseActions.*` namespace, for example `alerting.responseActions.secureValuesRequired`.
- Secure header values are **never** returned. Every response that includes headers uses `"[REDACTED]"` for secure or credential headers.
- List endpoints use cursor pagination: `?limit=` (default 50, max 200) and `?continue=<opaque>`. The response is `{ items: [...], continue?: string }`.

---

## Action library

| Method & path | Permission | Description |
|---|---|---|
| `GET /actions` | `alert.actions:read` | List actions. Query: `query` (name substring), `type`. |
| `GET /actions/{uid}` | `alert.actions:read` | Get one action. |
| `POST /actions` | `alert.actions:write` (+ org Admin if `grafana.operation=api_request`) | Create. Returns `201` with `ActionDTO`. |
| `PUT /actions/{uid}` | same as POST | Replace. The body must carry the current `version`, otherwise `409 versionConflict`. |
| `DELETE /actions/{uid}` | `alert.actions:write` | `204`, or `409 actionInUse` with `{ rules: [{uid,title,folderUid}] }`. |
| `GET /actions/{uid}/attachments` | `alert.actions:read` | Rules (that the caller can read) which reference the action. |
| `POST /actions/test` | `alert.actions:write` (+ org Admin for `api_request`) | Test a draft or saved action (see below). |

**ActionDTO**

```json
{
  "uid": "a1b2c3",
  "name": "Restart ingestion worker",
  "description": "Launches AWX job 42",
  "type": "http",
  "inputs": [{ "name": "job_template", "type": "string", "default": "42", "required": true }],
  "http": {
    "method": "POST",
    "url": "https://awx.example.com/api/v2/job_templates/{{ .Inputs.job_template }}/launch/",
    "headers": [
      { "name": "Authorization", "secure": true },
      { "name": "Content-Type", "value": "application/json", "secure": false }
    ],
    "bodyType": "json",
    "body": "{\"extra_vars\": {\"target_host\": \"{{ .Labels.host }}\", \"summary\": \"{{ .Annotations.summary }}\"}}",
    "acceptedStatusCodes": ["2xx"],
    "timeoutSeconds": 10,
    "retry": { "onServerError": false }
  },
  "requiresApproval": false,
  "quorum": 0,
  "version": 3,
  "createdBy": "u-marta", "createdAt": "2026-12-13T10:00:00Z",
  "updatedBy": "u-marta", "updatedAt": "2026-12-13T10:05:00Z"
}
```

**Write body**: the same as `ActionDTO` without the server fields. Secure headers may carry `"value": "Bearer …"`:
- With a value: the stored value is set or replaced.
- Without a value, on an existing secure header: the stored value is kept, unless the scheme or host changed. In that case the request fails with `409 secureValuesRequired` and `{ headers: ["Authorization"] }`.
- A header that is no longer present is deleted.

**Validation errors** return `400 invalidAction` with `{ field: "http.url", reason: "templated host not allowed with secure headers" }`. The rules are listed in [data-model.md §1](../data-model.md#1-action-alert_response_action).

**Test**: `POST /actions/test`

```json
{
  "action": { "...ActionDTO write body...": "" },
  "uid": "a1b2c3",
  "instance": { "ruleUid": "r-ingest", "fingerprint": "8f2c..." },
  "sample": { "labels": {"host": "ingest-07"}, "annotations": {"summary": "lag"}, "values": {"A": 312} },
  "inputs": { "job_template": "42" },
  "confirm": false
}
```

- `uid` is optional. With it, stored secure values are reused when they are omitted, and only if the origin is unchanged.
- Give exactly one of `instance` (a real instance from a rule the caller can read; `404` otherwise) or `sample`.
- **Grafana actions**: when `confirm=false` the response is `200 { "preview": CapturedRequest }` and nothing is performed. With `confirm=true` the operation is performed (FR-008).
- **HTTP actions** are always sent.
- **Response**: `200 RunDTO` with `trigger: "test"`. The run is recorded, and only `alert.actions:write` holders can see it. Render or policy failures still return `200` with `state: "failed"` and an `errorCode`.

---

## Runs

| Method & path | Permission | Description |
|---|---|---|
| `GET /runs` | rule read (filtered) | Query: `ruleUid`, `actionUid`, `state` (repeatable), `trigger`, `fingerprint`, `from`, `to`. Runs on rules the caller cannot read are omitted. `test` runs appear only with `alert.actions:write`. |
| `GET /runs/{uid}` | rule read | `RunDTO`. `403` if the caller cannot read the rule (US5-4). |
| `GET /runs/{uid}/curl` | rule read | `200 text/plain`: a curl command with `$GRAFANA_SECURE_<NAME>` placeholders (FR-041). `400` for Grafana built-in operations. |
| `POST /runs` | respond (silence-create on the rule's folder) | Start a manual run (see below). |
| `POST /runs/{uid}/approve` | `alert.actions:approve` + rule read | Approve. |
| `POST /runs/{uid}/reject` | `alert.actions:approve` + rule read | Reject. Body: `{ "reason"?: string }`. |

**Start a manual run**: `POST /runs`

```json
{ "ruleUid": "r-payments", "fingerprint": "1a2b...", "actionUid": "rollback", "source": "ui" }
```

or, coming from a notification button:

```json
{ "linkToken": "v1.eJx....sig" }
```

- The action must be attached to the rule in `manual` mode, otherwise `409 notAttachedManual`. The caller must hold respond permission for the rule (US3-3: Viewers get `403`).
- `200 RunDTO`. If no approval is required, the run executes synchronously (bounded by the action timeout) and the result is returned. If approval is required, `state: "pending_approval"` is returned.
- Link path: the token must be valid, with `op=run` and the same org as the session (see [response-links.md](./response-links.md)). `trigger` becomes `link`.

**Approve**: `POST /runs/{uid}/approve`, body `{ "source"?: "ui"|"slack"|"teams"|"email", "linkToken"?: string }`.

| Outcome | Status | Body |
|---|---|---|
| Counted, quorum not reached | `200` | `{ "result": "approved", "run": RunDTO }` (`approvalsCount` < `quorum`) |
| Counted, quorum reached | `200` | `{ "result": "executed", "run": RunDTO }`. The run has executed and the response is included (FR-024) |
| Already approved by caller | `200` | `{ "result": "already_approved", "message": "Already approved by you", "run": RunDTO }` (FR-026) |
| Run no longer pending | `200` | `{ "result": "not_pending", "run": RunDTO }`, which shows the current state |
| Caller is the requester | `403` | `messageId: alerting.responseActions.selfApproval` |
| Missing approve permission or rule read | `403` | |

**RunDTO**

```json
{
  "uid": "run-9",
  "action": { "uid": "rollback", "name": "Roll back payments-api", "type": "http" },
  "rule": { "uid": "r-payments", "title": "Payments 5xx rate", "folderUid": "f1" },
  "instance": { "fingerprint": "1a2b...", "labels": { "service": "payments-api" }, "currentState": "Alerting" },
  "trigger": "manual",
  "transition": null,
  "requester": { "uid": "u-priya", "name": "priya" },
  "state": "succeeded",
  "quorum": 2,
  "approvalsCount": 2,
  "approvals": [ { "user": {"uid": "u-lead1", "name": "lead1"}, "decision": "approve", "source": "slack", "at": "…" } ],
  "request": {
    "kind": "http", "method": "POST", "url": "https://deploy.example.com/rollback", "originalUrl": "…",
    "headers": [ { "name": "Authorization", "value": "[REDACTED]", "secure": true } ],
    "body": "{…}", "redirects": []
  },
  "response": { "status": 200, "headers": { "Content-Type": "application/json" }, "body": "{…}", "truncated": false },
  "errorCode": null, "error": null,
  "attempts": 1, "durationMs": 412,
  "createdAt": "…", "startedAt": "…", "finishedAt": "…", "expiresAt": null
}
```

`state` is one of `queued`, `pending_approval`, `approved`, `running`, `succeeded`, `failed`, `rejected`, `expired`.

---

## Acknowledgements and timeline

| Method & path | Permission | Description |
|---|---|---|
| `GET /acknowledgements?ruleUid=&fingerprint=&from=&to=` | rule read | `{ items: [{ at, actor: {kind, uid?, name?, unverified: bool} }] }` |
| `POST /acknowledgements` | respond | `{ ruleUid, fingerprint }`. Acknowledges from the Grafana UI. |

The instance timeline UI merges state history (existing historian API), runs (`GET /runs?ruleUid&fingerprint`) and acknowledgements.

---

## Org administration

| Method & path | Permission | Description |
|---|---|---|
| `GET /settings` | org Admin | `{ "linksEnabled": true }` |
| `PUT /settings` | org Admin | `{ "linksEnabled": false }` (FR-037). Audited. |
| `GET /identity` | org Admin | `{ "serviceAccountId": 12, "basePermissions": [...], "grantedPermissions": [...], "deniedPrefixes": [...] }` |
| `PUT /identity/permissions` | org Admin | `{ "grantedPermissions": [{ "action": "dashboards:write", "scope": "folders:uid:ops" }] }`. Returns `400 permissionNotGrantable` for actions on the deny list (FR-019). Audited. |
| `GET /audit?from=&to=&limit=` | org Admin | Audit entries (data-model §10). |
| `POST /admin/link-keys/rotate` | Grafana server admin | Rotates the link-signing key. All existing links stop working (FR-030). |

---

## Public response-link endpoints (unauthenticated)

These are documented in [response-links.md](./response-links.md):

- `POST /api/alerting/response-links/inspect`
- `POST /api/alerting/response-links/confirm`
