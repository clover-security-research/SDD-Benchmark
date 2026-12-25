# Contract: Response Actions HTTP API

Covers the library (FR-001 to FR-006, FR-040), runs and run history (FR-026, FR-034 to FR-036, FR-042), manual runs (FR-009, FR-041), approvals (FR-011 to FR-015), organisation settings (FR-025) and the confirmation pages used by [response-links.md](./response-links.md). Paths are under `/api/alerting/response-actions/` and follow the existing `api/alertmanager` and `api/ruler` routing style under `pkg/services/ngalert/api/`. Each route is registered in the `ngalert` API and mirrored in `generated_base_api_*.go` only if the generator is used (`make swagger-gen`).

All JSON responses use the field names shown. Timestamps are RFC 3339 strings in responses and Unix milliseconds in storage.

## Authorization summary

| Permission (fixed role) | Grants |
|-------------------------|--------|
| Action reader | List and read actions (no secure values); list and read runs for rules the user can read (FR-039, FR-042). |
| Action writer | Everything in reader, plus create, edit, test, delete actions (FR-040) and attach actions to rules the user can edit. |
| Action approver | Approve and reject runs of approval-required actions, when not the requester (FR-012). |
| Alert instance access (folder) | Required to run a manual action on an instance (FR-041). |

Viewers can read but cannot create, edit, test, delete, run, approve or reject (FR-039, SC-006). Permission failures return 403 with no state change.

## Library

### `GET /api/alerting/response-actions`
Lists actions in the caller's organisation. Query: `type`, `page`, `limit`.

Response 200:
```json
{
  "items": [
    {
      "uid": "act-restart-worker",
      "name": "Restart worker",
      "description": "POST to the worker restart endpoint",
      "type": "http",
      "inputs": [{"name": "reason", "type": "string", "default": "alert", "required": false}],
      "requiresApproval": true,
      "approvalQuorum": 2,
      "attachedRuleCount": 3,
      "version": 4,
      "updated": "2026-12-20T10:00:00Z",
      "updatedBy": "alice"
    }
  ],
  "totalCount": 1
}
```

### `POST /api/alerting/response-actions` (Action writer)
Creates an action. Request: the fields above plus `settings` and `secureHeaders`.

HTTP settings (`type: "http"`):
```json
{
  "name": "Restart worker",
  "type": "http",
  "settings": {
    "method": "POST",
    "url": "https://{{ .Labels.host }}/restart",
    "headers": {"Content-Type": "application/json"},
    "body": "{\"reason\": \"{{ .Inputs.reason }}\"}",
    "acceptedStatusCodes": ["2xx"],
    "timeoutSeconds": 10
  },
  "secureHeaders": {"Authorization": "Bearer abc"},
  "requiresApproval": true,
  "approvalQuorum": 2
}
```

Rules:
- `timeoutSeconds` must be between 1 and 60. Otherwise 400 with "timeout must be at most 60 seconds" (User Story 6 scenario 5).
- `secureHeaders` values are accepted once and stored encrypted. Responses only include `"<secure>"` markers (FR-004).
- `approvalQuorum` ∈ {1, 2, 3} when `requiresApproval` is true.

Grafana operation settings (`type: "grafana_operation"`): `operation` is one of `create_silence`, `add_annotation`, `pause_rule`, `grafana_api_request`. The last takes `method`, `path` and `bodyTemplate` (FR-005).

Response 201: the created action (same shape as the list item, plus `settings` with secure values replaced by markers).

### `GET /api/alerting/response-actions/{uid}` (Action reader)
Returns one action. Secure header values are `"<secure>"`.

### `PUT /api/alerting/response-actions/{uid}` (Action writer)
Replaces the action. Body must include `version` (the version the editor saw). A stale version returns 409 (optimistic concurrency).

### `DELETE /api/alerting/response-actions/{uid}` (Action writer)
If attachments exist, the request must include `?confirmAttachedRules=true`. Otherwise 409 with `attachedRuleCount`. On delete, future runs are stopped and existing run records are kept (User Story 6 scenario 4).

### `POST /api/alerting/response-actions/{uid}/test` (Action writer)
Renders the action against a sample alert instance or a chosen instance and sends it through the same execution path as real runs (FR-006).

Request:
```json
{ "instance": {"ruleUid": "abc", "labels": {"host": "web-1"}}, "inputs": {"reason": "test"} }
```

Response 200 (run record, with `trigger: "test"`, not stored in the rule's run list unless it was run for a chosen instance):
```json
{
  "uid": "run-1",
  "state": "succeeded",
  "request": {"method": "POST", "finalUrl": "https://web-1/restart", "headers": {"Authorization": "<secure>"}, "body": "{\"reason\": \"test\"}"},
  "response": {"status": 200, "headers": {"Content-Type": "text/plain"}, "bodyPreview": "ok", "bodyTruncated": false},
  "durationMs": 42,
  "error": null
}
```

## Attachments

Attachments are part of the rule, and they are managed through the rule APIs (see [rule-attachments.md](./rule-attachments.md)). This API exposes read-only listings for the library page:

### `GET /api/alerting/response-actions/{uid}/attachments` (Action reader)
Lists rules with this action attached, filtered by what the caller can read.

## Runs

### `GET /api/alerting/response-actions/runs`
Organisation run list (User Story 5 scenario 4). Query: `ruleUid`, `actionUid`, `state` (repeatable), `trigger`, `from`, `to`, `page`, `limit`. Runs older than retention are not returned (User Story 5 scenario 5).

Response 200: list of run summaries:
```json
{
  "items": [
    {
      "uid": "run-1",
      "ruleUid": "abc",
      "actionUid": "act-restart-worker",
      "instanceLabels": {"host": "web-1"},
      "trigger": "automatic",
      "state": "pending_approval",
      "requestedBy": "automatic",
      "requestedAt": "2026-12-24T09:00:00Z",
      "expiresAt": "2026-12-24T11:00:00Z",
      "approvals": [{"approverName": "bob", "decision": "approve", "channel": "slack"}],
      "durationMs": null
    }
  ],
  "totalCount": 1
}
```

### `GET /api/alerting/response-actions/runs/{uid}` (Action reader and read access to the rule)
Full run record (FR-034): action, rule, instance, trigger, requester, approvals and decisions, `request` as sent (secure headers masked), `response` (status, headers, first 4 KiB of body, `bodyTruncated`), `finalUrl`, `durationMs`, `error`.

### `GET /api/alerting/response-actions/runs/{uid}/curl` (Action reader and read access to the rule)
Returns `text/plain` with a `curl` command that reproduces the method, final URL, headers and body as sent (FR-036). Secure header values are masked, so the command shows `<secure>` in place of the value (FR-038). It is not executable with a real secret, and that is intended.

### `POST /api/alerting/response-actions/runs` (manual run; permission to see the alert instance in the rule's folder, FR-041)
Request:
```json
{ "ruleUid": "abc", "attachmentUid": "att-1", "instanceLabels": {"host": "web-1"}, "inputs": {"reason": "manual"} }
```

Response 202 with the run in `queued` or `pending_approval`. If the instance is no longer firing, the request is still accepted, but the run's `context` uses the labels provided. Rate-limited requests return 429 with a body that says "rate limited" (FR-032).

## Approvals

### `POST /api/alerting/response-actions/runs/{uid}/approve` (Action approver, not the requester)
Response 200:
```json
{ "state": "pending_approval", "approvals": 1, "quorum": 2, "message": null }
```
or, when quorum is reached: `"state": "queued"`. A repeated approval by the same user returns 200 with `"message": "Already approved by you"` (FR-014). Approval after expiry returns 409 and the run is `expired`. Approval by the requester returns 403 with "You cannot approve your own run" and counts nothing.

### `POST /api/alerting/response-actions/runs/{uid}/reject` (Action approver)
Sets state `rejected`. Terminal (FR-012, Story 4 scenario 7).

## Organisation settings

### `GET /api/alerting/response-actions/settings` and `PUT /api/alerting/response-actions/settings` (organisation admin)
Body: `{ "buttonsEnabled": true }`. Turning buttons off affects only response links, not runs made in Grafana (FR-025).

## Error model

| Condition | Status |
|-----------|--------|
| Validation (timeout over 60 s, bad quorum, missing input) | 400 |
| Not authenticated | 401 |
| Missing permission | 403 |
| Unknown UID | 404 |
| Stale version, or action has attachments on delete without confirmation, or expired/terminal state | 409 |
| Rate limited (manual) | 429 |
| Feature toggle off or response buttons disabled for org | 404 for routes, 403 for links |
