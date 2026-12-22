# Contract: Response Actions HTTP API (authenticated)

**Spec FRs**: FR-001–FR-011, FR-016–FR-025, FR-037–FR-042 | **Data model**: [../data-model.md](../data-model.md)

**Where the API is declared**:
- Swagger tooling: `pkg/services/ngalert/api/tooling/definitions/response_actions.go`
- Generated routes: `generated_base_api_response_actions.go`
- Authorization: `pkg/services/ngalert/api/authorization.go`

**General behaviour**:
- Every endpoint returns **404** when the `alertingResponseActions` toggle or `[unified_alerting.response_actions] enabled` is off (FR, story 7.3).
- Errors use the standard Grafana `errutil` JSON shape: `{ "message", "messageId", "statusCode" }`.
- `messageId` values are `alerting.responseActions.<reason>`.

Secure values are **never** in any response. Secure headers are returned as `{ "name": "...", "secure": true, "value": "", "secureSet": true }`.

---

## 1. Actions library

| Method & path | Permission | Notes |
|---|---|---|
| `GET /api/v1/ngalert/actions?type=&query=&limit=&page=` | `alert.actions:read` | returns `{ items: Action[], total }` |
| `GET /api/v1/ngalert/actions/{uid}` | `alert.actions:read` | returns `Action` and `attachedRuleCount` |
| `POST /api/v1/ngalert/actions` | `alert.actions:write` (+ org Admin for `grafana.operation=api_request`) | **201** with `Action` |
| `PUT /api/v1/ngalert/actions/{uid}` | same as POST | body must include `version`; a mismatch returns **409** `alerting.responseActions.versionConflict`. Cancels this action's pending runs. |
| `DELETE /api/v1/ngalert/actions/{uid}` | same as POST | **409** `alerting.responseActions.actionInUse` with `{ rules: [{uid, title}], hiddenCount }` if the action is attached anywhere |
| `POST /api/v1/ngalert/actions/{uid}/test` | `alert.actions:write` | see §2 |
| `POST /api/v1/ngalert/actions/test` | `alert.actions:write` | tests an **unsaved** action definition; the body is `{ action: ActionSpec, ... }` as in §2 |

### Action (response) / ActionSpec (request)

```json
{
  "uid": "restart-ingest",
  "name": "Restart ingestion worker",
  "description": "Launches AWX job 42",
  "type": "http",
  "inputs": [{ "name": "job_template", "type": "string", "default": "42", "required": true }],
  "http": {
    "method": "POST",
    "url": "https://awx.example.com/api/v2/job_templates/{{ .Inputs.job_template }}/launch/",
    "headers": [
      { "name": "Content-Type", "value": "application/json" },
      { "name": "Authorization", "value": "", "secure": true, "secureSet": true }
    ],
    "body": "{\"extra_vars\": {\"host\": \"{{ .Labels.host }}\"}}",
    "acceptedStatusCodes": ["2xx"],
    "timeoutSeconds": 10,
    "allowedHostPattern": ""
  },
  "grafana": null,
  "approval": { "required": false, "quorum": 1 },
  "version": 3,
  "createdBy": { "uid": "u1", "login": "ana" }, "createdAt": "2026-12-12T10:00:00Z",
  "updatedBy": { "uid": "u1", "login": "ana" }, "updatedAt": "2026-12-12T10:05:00Z"
}
```

- `http` and `grafana` are mutually exclusive and must match `type`. The `grafana` shape is `{ "operation": "...", "silence"|"annotation"|"apiRequest": {...} }` (data model §1).
- **Write semantics for secure headers**: send `value` to set it. Send `""` together with `secureSet: true` to keep the stored value. Leave the header out to remove it.
- The editor warns when fewer users hold `alert.actions:approve` than the quorum. `GET` returns this as `approval.eligibleApproverCount`.

---

## 2. Test an action (FR-010)

`POST /api/v1/ngalert/actions/{uid}/test`

```json
{
  "source": "sample" ,
  "instance": { "ruleUid": "abc", "fingerprint": "8f2c..." },
  "sample": { "labels": {"host": "ing-3"}, "annotations": {}, "values": {"A": 12} },
  "inputs": { "job_template": "42" }
}
```

- `source` is `sample` or `instance`.
- When `source=instance`, the caller must be able to read the rule, and the instance comes from current state.

**Response (200)**: a `Run` (see §4) with `trigger: "test"`. The request, response and error are filled in, and secure values are redacted.

The test goes through the same executor as real runs, including the destination policy, the rate cap, redaction and recording.

---

## 3. Manual runs (FR-016, FR-017)

| Method & path | Permission | Notes |
|---|---|---|
| `POST /api/v1/ngalert/rules/{ruleUid}/runs/preview` | `alert.instances:create` on the rule's folder + `alert.actions:read` | body `{ actionUid, fingerprint }`; returns `{ action, request (redacted), inputs, requiresApproval, quorum }`; creates nothing |
| `POST /api/v1/ngalert/rules/{ruleUid}/runs` | same | body `{ actionUid, fingerprint, source? }`; the action must be a **manual** attachment of the rule. Returns **201** with `Run` in state `pending_approval`, `succeeded` or `failed` (executes synchronously when no approval is needed, bounded by the timeout). |

- The attachment must exist and the instance must be found. Otherwise the result is **404** `alerting.responseActions.instanceNotFound` or `alerting.responseActions.notAttached`.
- `source` is `ui`, or the `src` value from a followed link.
- Viewers get **403**.

---

## 4. Runs (FR-038–FR-042)

| Method & path | Permission | Notes |
|---|---|---|
| `GET /api/v1/ngalert/runs?ruleUid=&actionUid=&state=&trigger=&fingerprint=&from=&to=&limit=&continue=` | `alert.rules:read` on the folder; results are filtered to readable folders | sorted by newest first; uses cursor pagination; returns `{ items: Run[], continue }` |
| `GET /api/v1/ngalert/runs/{uid}` | `alert.rules:read` on the run's folder | returns **404** (not 403) when the caller cannot read the folder, so the run's existence is not revealed |
| `POST /api/v1/ngalert/runs/{uid}/approve` | `alert.actions:approve` | body `{ comment?, source? }`; see below |
| `POST /api/v1/ngalert/runs/{uid}/reject` | `alert.actions:approve`, **or** the caller is the requester | body `{ comment?, source? }` |

### Run

```json
{
  "uid": "r-7Hk2",
  "action": { "uid": "restart-ingest", "name": "Restart ingestion worker", "type": "http", "version": 3 },
  "rule": { "uid": "abc", "title": "Ingestion lag > 5m", "folderUid": "f1" },
  "instance": { "fingerprint": "8f2c...", "labels": { "host": "ing-3" } },
  "trigger": "automatic",
  "transition": "firing",
  "requester": null,
  "state": "failed",
  "stateReason": null,
  "quorum": 0,
  "approvals": [{ "user": {"uid":"u2","login":"lee"}, "decision": "approve", "source": "slack", "createdAt": "..." }],
  "request": {
    "method": "POST",
    "url": "https://awx.example.com/api/v2/job_templates/42/launch/",
    "headers": [{ "name": "Authorization", "value": "[REDACTED]", "secure": true }],
    "body": "{\"extra_vars\": {\"host\": \"ing-3\"}}"
  },
  "response": { "status": 400, "headers": { "Content-Type": ["application/json"] }, "body": "{\"detail\":...}", "bodyTruncated": false },
  "attempts": [{ "startedAt": "...", "durationMs": 120, "status": 400, "error": "" }],
  "error": "unexpected status 400",
  "durationMs": 120,
  "createdAt": "...", "startedAt": "...", "finishedAt": "...", "expiresAt": null
}
```

### Approve and reject responses

**200** returns `{ "run": Run, "alreadyApproved": bool, "executed": bool }`:
- `alreadyApproved: true` means the caller had already approved. Nothing changes and no error is returned (FR-022).
- `executed: true` means this call completed the quorum. The run was executed synchronously and `run` holds the outcome (FR-023).

**Errors** (`messageId` suffix):

| Status | Reason |
|---|---|
| 403 | `requesterCannotApprove` |
| 403 | missing permission |
| 409 | `runNotPending` (current `state` is included) |
| 409 | `runExpired` |
| 409 | `runCancelled` (action or attachment changed; lazy check, research R5) |

---

## 5. Acknowledgements (logged-in path)

| Method & path | Permission | Notes |
|---|---|---|
| `POST /api/v1/ngalert/rules/{ruleUid}/acknowledgements` | `alert.instances:create` on the folder | body `{ fingerprint }`; **201** |
| `GET /api/v1/ngalert/rules/{ruleUid}/acknowledgements?fingerprint=&from=&to=` | `alert.rules:read` on the folder | |

Acknowledgement:

```json
{ "actor": { "kind": "link", "name": "Jonas", "verified": false }, "source": "slack", "createdAt": "..." }
```

The instance **timeline** combines acknowledgements, runs and state history on the frontend. No extra endpoint is needed.

---

## 6. Org admin switch (FR-037)

The existing endpoints `GET/POST /api/v1/ngalert/admin_config` (`ReqOrgAdmin`) get a new field `responseLinksEnabled: boolean`:
- It is optional on POST. Leaving it out keeps the current value.
- GET always returns it, with a default of `true`.
