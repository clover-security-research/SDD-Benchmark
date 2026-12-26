# Contract: Response Actions HTTP API

Authenticated JSON API under `/api/v1/response-actions`. It is defined in `pkg/services/ngalert/api/tooling/definitions/` and generated like the other alerting APIs. It is suitable for a Terraform resource (FR-059).

**Common rules**

- Every route returns `404` when the feature toggle `alertingResponseActions` is off or `[unified_alerting.response_actions] enabled = false`.
- The org is always the caller's current org. A UID from another org is answered with `404`.
- Errors use Grafana's standard error body (`message`, `messageId`, `statusCode`).
- Secure values are write-only. No response on this API contains a secure value.

Permissions are listed in [permissions-and-config.md](./permissions-and-config.md).

## Actions

| Method and path | Permission | Result |
|---|---|---|
| `GET /actions` | read | `200` list of Action |
| `GET /actions/{uid}` | read | `200` Action |
| `POST /actions` | write | `201` Action |
| `PUT /actions/{uid}` | write | `200` Action; `409` when `version` is stale |
| `DELETE /actions/{uid}` | write | `204`; `409` with the number of rules when attached |
| `POST /actions/{uid}/test` | write | `200` Run |

Extra conditions:

- `operation = api_request`: create and update need the org Admin role, else `403`.
- Update or delete of an action whose stored `requiresApproval` is true also needs the approve permission, else `403`.
- Changing `url` or `allowedHosts` without sending every secure header again: `400`.

**Action**

```json
{
  "uid": "ra_restart_ingest",
  "name": "Restart ingestion worker",
  "description": "Launches the AWX job template 42",
  "type": "http",
  "inputs": [{ "name": "service", "type": "string", "default": "", "required": true }],
  "settings": {
    "method": "POST",
    "url": "https://awx.example.com/api/v2/job_templates/42/launch/",
    "headers": { "Content-Type": "application/json" },
    "body": "{\"extra_vars\": {\"service\": {{ .Inputs.service }}, \"instance\": {{ .Labels.instance }}}}",
    "bodyFormat": "json",
    "acceptedStatusCodes": ["2xx"],
    "timeoutSeconds": 10
  },
  "allowedHosts": [],
  "secureHeaders": { "Authorization": "Bearer …" },
  "secureFields": { "Authorization": true },
  "requiresApproval": false,
  "quorum": 0,
  "approvalReceiver": "",
  "version": 3,
  "attachedRuleCount": 2,
  "lastRun": { "uid": "…", "state": "succeeded", "finishedAt": "2026-12-26T10:00:00Z" },
  "createdBy": "…", "updatedBy": "…", "created": "…", "updated": "…"
}
```

- `secureHeaders` is accepted on create and update and is never returned.
- `secureFields`, `version`, `attachedRuleCount`, `lastRun` and the audit fields are returned only.
- On update, a secure header that is omitted keeps its stored value; one sent as an empty string is removed.

**Template data** for `url`, header values, `body` and the Grafana operation templates: `.Labels`, `.Annotations`, `.Values`, `.Rule.UID`, `.Rule.Title`, `.Inputs`, `.ExternalURL`, `.Status` (`firing` or `resolved`). Escaping rules are in [research R7](../research.md).

**Test request**

```json
{ "instance": { "ruleUID": "…", "fingerprint": "…" }, "inputs": { "service": "ingest" } }
```

Without `instance`, a built-in sample alert is used. With `instance`, the caller must be able to read that rule and its instances, else `404`. The answer is a Run with `trigger = "test"`. If the action requires approval the request is rendered but not sent, and the Run has `dryRun = true` (FR-015). Tests count towards the execution cap.

## Runs

| Method and path | Permission | Result |
|---|---|---|
| `GET /runs?ruleUID=&actionUID=&state=&instance=&limit=&cursor=` | read, plus rule read per run | `200` `{items, nextCursor}` containing only runs the caller may see |
| `GET /runs/{uid}` | same | `200` Run; `404` when not visible |
| `POST /runs` | run on the rule's folder, plus read on rule and instances | `201` Run |
| `POST /runs/{uid}/approve` | approve; signed-in user only | `200` `{run, result}` |
| `POST /runs/{uid}/reject` | approve; signed-in user only | `200` `{run, result}` |
| `POST /runs/{uid}/withdraw` | the requester only | `200` Run |

There are no update or delete routes for runs.

**Start a manual run**

```json
{ "ruleUID": "…", "instanceFingerprint": "…", "attachmentUID": "…", "source": "grafana" }
```

- `403` without the run permission on the rule's folder.
- `404` when the rule is not visible to the caller.
- `422` when the attachment is not on that rule, is not in Manual mode, or the instance does not currently exist for the rule.
- The request has no field for inputs; the attachment's inputs are used (FR-023). Unknown fields are rejected.
- `source` (`grafana`, `slack`, `teams`, `email`) only sets the recorded trigger to `manual` or `link`.

**Approve and reject** take `{ "source": "grafana" }`. `result` is one of:

| `result` | Meaning |
|---|---|
| `recorded` | counted; quorum not reached yet |
| `quorum_reached` | counted; the run is now `approved` and will execute |
| `already_approved` | the caller approved before; nothing changed (not an error) |
| `rejected` | the run is now `rejected` |
| `not_pending` | the run already left `pending_approval`; `run.state` says where it is |

`403` with a message when the caller is the requester, is not a user, or lacks the permission.

**Run**

```json
{
  "uid": "…",
  "action": { "uid": "…", "name": "…", "type": "http", "version": 3 },
  "rule": { "uid": "…", "title": "…", "folderUID": "…" },
  "attachmentUID": "…",
  "instance": { "fingerprint": "…", "labels": { "alertname": "…" }, "resolvedAtExecution": false },
  "episode": 4, "phase": "firing",
  "trigger": "automatic", "dryRun": false,
  "requester": { "kind": "attachment_author", "uid": "…", "login": "…" },
  "state": "succeeded",
  "approval": {
    "quorum": 2, "expiresAt": "…",
    "decisions": [{ "user": "…", "decision": "approve", "source": "slack", "at": "…" }]
  },
  "request": { "method": "POST", "url": "…", "headers": { "Authorization": "[REDACTED]" }, "body": "…" },
  "response": { "status": 201, "headers": {}, "body": "…", "bodyTruncated": false },
  "attempts": [{ "startedAt": "…", "durationMs": 120, "status": 201, "error": "" }],
  "error": "", "errorReason": "",
  "created": "…", "startedAt": "…", "finishedAt": "…", "durationMs": 120
}
```

## Acknowledgements

| Method and path | Permission | Result |
|---|---|---|
| `GET /acknowledgements?ruleUID=&instance=` | read on the rule | `200` list |
| `POST /acknowledgements` `{ruleUID, instanceFingerprint}` | read on rule and instances | `201`; recorded with the caller's identity |

## Org settings

| Method and path | Permission | Result |
|---|---|---|
| `GET /settings` | read | `200` `{ "linksEnabled": true }` |
| `PUT /settings` | org Admin | `200` |

## Public endpoints

`POST /api/public/alerting/response-links/describe` and `…/confirm` are described in [response-links.md](./response-links.md).
