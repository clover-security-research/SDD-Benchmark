# Contract: HTTP API

Defined in `pkg/services/ngalert/api/tooling/definitions/response_actions.go`. JSON only. Errors use Grafana's `errutil` format with a stable `messageId`.

An object the caller may not read, or that belongs to another org, gives the same `404` as one that does not exist. When the feature is off, every route gives `404`.

## Action library

Base path `/api/v1/provisioning/response-actions`, tagged `stable`. The UI, API clients and Terraform use the same routes. As with other provisioning routes, writes set provenance `api` unless `X-Disable-Provenance` is sent; the UI sends it. Items with another provenance cannot be edited in the UI.

| Method and path | Permission | Result |
|---|---|---|
| `GET /` | `alert.actions:read` | List |
| `POST /` | `alert.actions:write` | `201` |
| `GET /{uid}` | `alert.actions:read` | Action |
| `PUT /{uid}` | `alert.actions:write` | `200`; `409` if `version` is outdated |
| `DELETE /{uid}` | `alert.actions:write` | `204`; `409` with `rules` and `hiddenRuleCount` if attached |
| `GET /{uid}/rules` | `alert.actions:read` | Rules using it that the caller can read, plus `hiddenRuleCount` |
| `GET /export`, `GET /{uid}/export` | `alert.actions:read` | `format=yaml`, `json` or `hcl`; secure values as placeholders |

Additional checks: `grafana_api` actions need an org admin to create, change, test or delete. Lowering the quorum needs `alert.actions:approve`.

```json
{
  "uid": "restart-ingest",
  "name": "Restart ingest worker",
  "description": "Launches AWX job 42",
  "type": "http",
  "version": 3,
  "inputs": [{ "name": "target_host", "type": "string", "required": true }],
  "settings": {
    "method": "POST",
    "url": "https://awx.example.com/api/v2/job_templates/42/launch/",
    "headers": [
      { "name": "Content-Type", "value": "application/json" },
      { "name": "Authorization", "secure": true }
    ],
    "body": "{\"limit\": \"{{ .Inputs.target_host }}\"}",
    "successCodes": [],
    "timeout": "10s",
    "allowedHosts": []
  },
  "approval": { "quorum": 2, "contactPoint": "sre-leads" },
  "createdBy": "marta", "created": "2026-12-26T10:00:00Z",
  "updatedBy": "marta", "updated": "2026-12-26T10:00:00Z",
  "provenance": ""
}
```

A secure header is written as `{ "name", "value", "secure": true }` and always returned without `value`. Sending `"secure": true` without `value` keeps the stored one. If the destination changed, that gives `400` with `messageId` `alerting.responseActions.secretsRequired`.

Settings by type:

| Type | Settings |
|---|---|
| `grafana_silence` | `scope` (`instance`, `rule`), `duration`, `comment` |
| `grafana_annotation` | `text`, `tags` |
| `grafana_pause_rule` | none |
| `grafana_api` | `method`, `path` (starts with `/api/` or `/apis/`), `body` |

## Runs

Base path `/api/v1/ngalert/response-actions`, tagged `stable`.

| Method and path | Access | Result |
|---|---|---|
| `GET /runs` | Filtered to readable rules | Filters `ruleUid`, `actionUid`, `instanceId`, `state`, `from`, `to`; `limit`, `cursor` |
| `GET /runs/{uid}` | Can read the rule | Run with attempts, decisions and `curl` |
| `GET /runs/pending` | `alert.actions:approve` | Runs the caller may decide |
| `POST /runs` | Can edit the rule in its folder | `202` with the run |
| `POST /test` | `alert.actions:write` | `202` with the run |
| `POST /runs/{uid}/decision` | `alert.actions:approve`, signed-in person | `200` |
| `GET /available?ruleUid=&instanceId=` | Can edit the rule in its folder | Manual actions the caller can run |
| `GET /timeline?ruleUid=&instanceId=&from=&to=` | Can read the rule | Runs and acknowledgements |
| `GET /account` | Org admin | Service account state and permissions |

Visibility:

- Runs without a rule need `alert.actions:write`. Runs of deleted rules need an org admin.
- Deciding or testing against a rule also requires being able to read that rule.
- Response headers and body of `grafana_api` runs are left out for everyone but org admins, with `responseRestricted: true`.

**Start a run**

```json
{ "actionUid": "restart-ingest", "ruleUid": "abc", "instanceId": "1f2e", "inputs": {}, "submissionId": "uuid", "source": "ui" }
```

`source` is `ui` or `link` and only affects the recorded trigger. Repeating a `submissionId` returns the first run. `400` means invalid inputs, `409` not attached in Manual mode or no such instance, `429` with `Retry-After` over the limit.

**Test**

```json
{ "actionUid": "restart-ingest", "definition": {}, "inputs": {}, "instance": { "ruleUid": "abc", "instanceId": "1f2e" }, "submissionId": "uuid" }
```

`definition` tests an unsaved draft. Without `instance`, sample data is used. The client polls the run for the result.

**Decide**: `{ "decision": "approve", "source": "grafana" }`. Cases that do not count are not errors:

```json
{ "counted": false, "outcome": "already_approved", "message": "Already approved by you", "run": {} }
```

`outcome` is one of `counted`, `already_approved`, `own_run`, `expired`, `already_decided`.

## Response links

| Method and path | Sign-in | Purpose |
|---|---|---|
| `GET /alert-response` | no | Page; always sent with `X-Frame-Options: deny` and `frame-ancestors 'none'` |
| `POST /api/alert-response/preview` | no | Body `{ "token" }`; describes the operation, changes nothing |
| `POST /api/alert-response/confirm` | no | Body `{ "token", "name" }` |
| `POST /api/v1/ngalert/response-links/redeem` | yes | An expired but authentic token, with the caller's own permissions |

Preview returns `operation`, `alertName`, `matchers`, `duration`, `comment`, `expiresAt` and `signedInAs`. Confirm returns `silenceId`, `endsAt`, `existing` and `attributedTo`.

| Status | `messageId` suffix | When |
|---|---|---|
| `404` | `linkInvalid` | Forged, altered, unknown key, other org, deleted rule; identical body |
| `410` | `linkExpired` | Authentic but expired; the page offers sign-in |
| `403` | `linksDisabled` | Authentic, but links are off for the org |
| `429` | `tooManyRequests` | Per client address and per replica |

Anonymous access does not count as signed in. Tokens and names are never logged.

When redeeming, a silence needs the caller's normal silence permissions. An acknowledgement needs `alert.instances:read` and read access to the rule.

## Org switch

`GET` and `POST /api/v1/ngalert/admin_config` gain the optional `responseLinksDisabled`. Leaving it out of a `POST` keeps the current value.

## Frontend routes

| Route | Purpose |
|---|---|
| `/alerting/response-actions` | Library |
| `/alerting/response-actions/new`, `/alerting/response-actions/:uid/edit` | Editor |
| `/alerting/response-actions/runs` | All runs and pending approvals |
| `/alerting/response-actions/runs/:uid` | Run; `?decision=approve` or `reject` opens the confirmation |
| `/alerting/response-actions/run?action=&rule=&instance=` | Target of **Run** buttons |
