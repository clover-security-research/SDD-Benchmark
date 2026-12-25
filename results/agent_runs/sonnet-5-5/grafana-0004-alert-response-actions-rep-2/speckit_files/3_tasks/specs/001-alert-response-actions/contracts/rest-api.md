# Contract: Authenticated REST API

Base path `/api/alerting/response-actions` (new; registered in `pkg/services/ngalert/api`, with swagger via `make swagger-gen`). All endpoints require a Grafana session or token, return `404` when the feature is disabled, and never return secure values.

Permission shorthand: **R** = `alert.response.actions:read`, **W** = `:write`, **A** = `:approve`, **rule:read/write** = `alert.rules:read/write` on the rule's folder.

## Action library

| Method | Path | Auth | Notes |
|--------|------|------|-------|
| GET | `/actions` | R | list; `?type=` |
| POST | `/actions` | W (+ Admin if `grafana`/`api_request`) | `400` template error with `{line, column, message}`; `409` duplicate name |
| GET | `/actions/{uid}` | R | secure headers returned as `{name, secure: true, hasValue: true}` |
| PUT | `/actions/{uid}` | W | a secure header omitted or sent with `secure:true` and no `value` keeps the stored secret; `version` required (`412` on conflict) |
| DELETE | `/actions/{uid}` | W | `409 {"rules":[{"uid","title"}]}` if attached |
| POST | `/actions/{uid}/test` | W | body `{instance: {labels, annotations, values}|{ruleUid, fingerprint}, inputs}`; returns `{run, rendered, warnings[]}`; trigger `test`; sends the request |
| POST | `/actions/test` | W | same, for an unsaved draft action (`{action, ...}`) |

Action body (JSON):

```json
{
  "name": "Restart ingest worker",
  "description": "",
  "type": "http",
  "inputs": [{"name": "grace", "type": "number", "default": "30", "required": false}],
  "http": {
    "method": "POST",
    "url": "https://awx.example.com/api/v2/job_templates/42/launch/",
    "headers": [{"name": "Authorization", "value": "Bearer …", "secure": true}],
    "body": "{\"limit\": \"{{ .Labels.host }}\"}",
    "acceptedStatus": ["2xx"],
    "timeoutSeconds": 10
  },
  "requiresApproval": false,
  "quorum": 1,
  "version": 3
}
```

`type: "grafana"` replaces `http` with `grafana: {operation: "create_silence"|"add_annotation"|"pause_rule"|"api_request", ...}`.

## Runs

| Method | Path | Auth | Notes |
|--------|------|------|-------|
| GET | `/runs` | rule:read (results filtered to readable folders) | filters `ruleUid`, `actionUid`, `state`, `fingerprint`, `trigger`, `from`, `to`; `limit`/`continue` cursor. Test runs excluded unless `trigger=test` and caller has W |
| GET | `/runs/{uid}` | rule:read on the run's rule | request (masked), response, attempts, approvals, requester, identity |
| GET | `/runs/{uid}/curl` | rule:read | `text/plain`, secure values as `$SECRET_<HEADER>` placeholders |
| POST | `/rules/{ruleUid}/actions/{actionUid}/runs` | rule:write on folder + instance visible | body `{fingerprint, inputs}`; `201` run; `422` field errors `{field: message}`; `403` Viewer; `404` action not attached; `409` instance not currently in the rule/resolved |
| POST | `/runs/{uid}/approve` | A | `200 {state, alreadyApproved}`; "already approved" is `200`, not an error (FR-015) |
| POST | `/runs/{uid}/reject` | A | `200`; `409` if already terminal |

Run states: `pending_approval|queued|running|succeeded|failed|rejected|expired`.

## Rule attachments

Carried on rules: see [rule-attachment.md](./rule-attachment.md).

## Org settings

| Method | Path | Auth | Notes |
|--------|------|------|-------|
| GET/PUT | `/settings` | Admin (GET: R) | `{responseButtonsEnabled: bool}` (FR-024) |

## Common errors

`401` unauthenticated, `403` missing permission, `404` unknown or not visible, `409` state conflict, `412` version conflict, `422` validation, `429` rate limited on test. Error body follows the existing alerting `util.ErrorResponse` shape.
