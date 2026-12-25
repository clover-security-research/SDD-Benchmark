# Contract: Response Actions REST API

**Feature**: `001-alert-response-actions` | **Data model**: [../data-model.md](../data-model.md) | **Research**: [../research.md](../research.md)

Base path: `/api/alerting/response-actions` (Grafana API, session or API-key auth, `X-Grafana-Org-Id` honoured as for other alerting APIs). Responses are JSON. Errors use the Grafana error envelope `{"message": "..."}`.

Permission column: **R** read, **W** write, **Run**, **Approve**, **Rule-R** read on the rule's folder, **Rule-Run** permission to see the alert instance and its run menu on the rule's folder (FR-038). The permission matrix is in spec FR-037.

## Action library

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET | `/` | R (Viewer, Editor, Admin) | List actions. Secure header values are never returned, only the `secure` marker (FR-004, FR-007) |
| POST | `/` | W (Editor, Admin) | Create an action |
| GET | `/{uid}` | R | Get one action |
| PUT | `/{uid}` | W | Update; body must include `version` for optimistic concurrency |
| DELETE | `/{uid}` | W | Delete. Refused with `409` and the referencing rules when the action is attached (US5.5) |
| POST | `/{uid}/test` | W | Run through the same execution path as real runs with trigger `test`. Body: `{ "instance": { "fingerprint", "labels", "annotations", "values" }, "ruleUid": "...", "inputs": {...} }`. Response: the run, including response status, headers and body (US1.5, FR-006) |

**Create/update body (HTTP action)**

```json
{
  "name": "Restart worker",
  "description": "Launch the restart job for the alerting host",
  "type": "http",
  "settings": {
    "method": "POST",
    "url": "https://automation.example.com/api/job/{{ .Labels.host }}/launch",
    "headers": [
      { "name": "Content-Type", "value": "application/json" },
      { "name": "Authorization", "value": "Bearer ...", "secure": true }
    ],
    "body": "{\"host\": \"{{ .Labels.host }}\"}",
    "acceptedStatusCodes": [200, 201, 202],
    "timeoutSeconds": 10
  },
  "inputs": [{ "name": "job_template", "type": "string", "default": "restart", "required": false }],
  "approval": { "required": false, "quorum": 1 },
  "version": 3
}
```

**Read shape**: identical except every secure header is `{ "name": "Authorization", "secure": true }` with no `value` (FR-004).

**Validation errors (examples)**

| Condition | Status | Message intent |
|---|---|---|
| `timeoutSeconds` > 60 | 400 | Timeout above the 60-second maximum (US5.3) |
| Unknown `type` | 400 | Type must be `http` or `grafana` |
| Duplicate name in org | 409 | Name already in use |
| Delete while attached | 409 | Lists referencing rule titles (US5.5) |
| Stale `version` | 412 | Changed by someone else; reload |

## Rule attachments

Attachments are part of the existing rule API (spec FR-041), not a separate endpoint. The rule create and update payloads gain an optional `responseActions` array:

```json
{
  "responseActions": [
    {
      "uid": "att-1",
      "actionUid": "act-42",
      "mode": "automatic",
      "runOnResolve": false,
      "inputs": { "job_template": "restart" }
    }
  ]
}
```

- Omitting `responseActions` on update keeps existing attachments (FR-041).
- Sending `responseActions: []` removes all attachments.
- Refused for data-source-managed rules (FR-042).
- Mirrored in the Grafana rule resource (`apps/alerting/rules`) with the same field names.

## Runs

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET | `/runs` | Rule-R per returned rule | Cross-rule list, newest first (US4, FR-032). Filters: `ruleUid`, `actionUid`, `fingerprint`, `trigger`, `state`, `from` (inclusive), `to` (exclusive), `limit` (1 to 200, default 50), `cursor`. Response: `{ "runs": [...], "nextCursor": "..." }`, where `nextCursor` is empty on the last page. Runs of rules whose folder the caller cannot read are left out. The instance timeline uses the `fingerprint` filter. |
| GET | `/runs/{runUid}` | Rule-R on the run's rule folder | Run detail with approvals, request as sent and response (FR-031, US4.1) |
| GET | `/runs/{runUid}/curl` | Rule-R | Returns the request as `text/plain` curl command. Secure header values are `<secure>` (R4) |
| GET | `/rules/{ruleUid}/runs` | Rule-R | Runs tab for one rule (FR-032) |

**Run object (abridged)**

```json
{
  "uid": "run-9f2",
  "ruleUid": "rule-1",
  "actionUid": "act-42",
  "actionName": "Restart worker",
  "actionType": "http",
  "fingerprint": "a1b2c3d4e5f60718",
  "instanceLabels": { "host": "ingest-07" },
  "trigger": "automatic",
  "requestedBy": "automatic",
  "state": "failed",
  "failureReason": "http_status",
  "quorum": 1,
  "approvals": [],
  "request": {
    "method": "POST",
    "url": "https://automation.example.com/api/job/ingest-07/launch",
    "headers": [{ "name": "Authorization", "value": "<secure>" }],
    "body": "{\"host\": \"ingest-07\"}"
  },
  "response": { "status": 400, "headers": {}, "bodyPreview": "first 4 KiB..." },
  "attempts": 1,
  "durationMs": 182,
  "errorMessage": "",
  "createdAt": "2026-12-24T10:00:00Z"
}
```

Runs older than the configured retention are never returned (SC-008).

## Manual run and approval (Grafana UI actions)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| POST | `/rules/{ruleUid}/instances/{fingerprint}/runs` | Run and Rule-Run | Request a manual run. Body: `{ "attachmentUid": "att-1" }`. Refused with `409` when the instance is not Alerting (FR-012). Returns the run in `running` or `pending_approval` |
| POST | `/runs/{runUid}/approvals` | Approve | Body: `{ "decision": "approve" \| "reject" }`. Returns the run. Repeated approval returns `200` with `alreadyApproved: true` and the message "Already approved by you" (FR-018). Refused for the requester (FR-015) and expired runs (FR-017) |

## Service and operator endpoints

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET | `/settings` | Org admin | Whether response actions and response buttons are enabled for the org (FR-030) |
| PUT | `/settings` | Org admin | Turn response buttons on or off for the org (FR-030). When off, existing links are refused (see response-links contract) |

## Error and status conventions

| Status | Meaning |
|---|---|
| 200 | Success, including "already approved" idempotent results |
| 400 | Validation error |
| 403 | Missing permission |
| 404 | Unknown UID or rule (also returned for runs past retention) |
| 409 | Conflict: attached delete, instance not alerting, run not pending |
| 412 | Stale `version` |
| 429 | Not used for the rate cap. Capped executions are recorded as `failed` with `rate_limited` so nothing is silently dropped (FR-047) |

## Compatibility

- The feature is only mounted when the `alertingResponseActions` toggle is enabled. With the toggle off, these routes return `404` and rule payloads ignore `responseActions` (FR-046).
- The rule payload gains an optional field only, so existing clients are unaffected.
