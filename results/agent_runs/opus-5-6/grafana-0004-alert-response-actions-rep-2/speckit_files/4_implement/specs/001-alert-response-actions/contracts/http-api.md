# Contract: HTTP API

Defined in `pkg/services/ngalert/api/tooling/definitions/response_actions.go`; stubs, Swagger and the frontend client are generated from it. Data types follow [data-model.md](../data-model.md).

**General rules**

- When the toggle or operator setting is off, all endpoints return `404`.
- Objects the caller may not see return `404`, the same as objects that do not exist.
- Secure values are never returned. Responses list the names of secure headers that are set.
- Errors use Grafana's `errutil` format: `{messageId, message, statusCode}`.

## Actions

| Method and path | Permission | Result |
|---|---|---|
| `GET /api/v1/response-actions` | `alert.actions:read` | List; filters `type`, `query` |
| `POST /api/v1/response-actions` | `alert.actions:write` | `201` |
| `GET /api/v1/response-actions/{UID}` | `alert.actions:read` | Includes `version` and `provenance` |
| `PUT /api/v1/response-actions/{UID}` | `alert.actions:write` | `409` if `version` is out of date |
| `DELETE /api/v1/response-actions/{UID}` | `alert.actions:write` | `204`, or `409` if attached |
| `POST /api/v1/response-actions/test` | `alert.actions:write` | `202 {runUid}` |
| `GET /api/v1/response-actions/export` | `alert.actions:read` | YAML, JSON or HCL, without secure values |

Additional checks, made in the service for every caller, including file provisioning:

- `api_request` actions: org role Admin to create, change, delete or test (`403`).
- Weakening approval: also `alert.actions:approve` (`403`, `alerting.response-actions.approval-weakened`).
- Changing the destination or un-securing a header without sending the secure values again: `400`, `alerting.response-actions.secrets-required`, with the header names.
- Provisioned actions cannot be changed with another provenance. `X-Disable-Provenance` works as in the provisioning API.

**Secure headers on write**: `{"name": "Authorization", "secure": true, "value": "…"}` sets a value. Omitting `value` keeps the stored one, if FR-007 allows. An empty string is refused.

**Delete conflict**: `{"ruleCount": 5, "rules": [{"uid", "title", "folderUid"}]}`. `rules` lists only those the caller can read.

**Test body**: `confirmationId`, `inputs`, and either `actionUid` or a complete `definition` (with `actionUid` if it changes a stored action), and either `sample` (`labels`, `annotations`, `values`) or `instance` (see below). A test that uses a rule's instance needs read access to that rule. If the stored or the submitted definition needs approval, the higher quorum applies.

## Runs

| Method and path | Permission | Result |
|---|---|---|
| `GET /api/v1/response-action-runs` | See below | Filters `ruleUid`, `actionUid`, `state`, `instance`; cursor pages of up to 100 |
| `GET /api/v1/response-action-runs/{RunUID}` | See below | Full record with approvals, `curl` and what the caller can do |
| `POST /api/v1/response-action-runs/preview` | `alert.rules:write` on the folder | Redacted request; returns a `confirmationId` |
| `POST /api/v1/response-action-runs` | `alert.rules:write` on the folder | `201`, or `200` with the existing run for a repeated `confirmationId` |
| `POST …/{RunUID}/approve` | `alert.actions:approve` | `200` |
| `POST …/{RunUID}/reject` | `alert.actions:approve` | `200` |
| `POST …/{RunUID}/cancel` | Requester | `200` |

**Reading runs**: needs `alert.rules:read` and `folders:read` on the rule's **current** folder. Runs without an existing rule are visible to org admins and, for tests, to whoever ran them. The list filters in the query, so that page sizes and cursors do not reveal hidden runs.

**Requesting a run**: `{ruleUid, actionUid, instance, inputs, confirmationId, source}`. `source` is `ui`, `api` or `link`; `link` gives trigger `link`.

- `instance` is `{"hash": "…"}` or `{"labels": {…}}` with the visible labels. The server resolves it to an instance of that rule and uses its **own** labels, annotations and values. No match or several matches is `400`.
- The action must be attached in Manual mode, or the request is refused (`400`).
- A service account cannot request a run that needs approval (`403`).

**Approving** returns `{outcome, run}` with status `200` for all decisions that were understood:

| `outcome` | Meaning |
|---|---|
| `counted` | Recorded; `run.state` shows whether the quorum was reached |
| `already_approved` | "Already approved by you" |
| `not_counted_requester` | The requester cannot approve |
| `not_pending` | Already decided, cancelled or expired |

Missing permission is `403`. Service accounts, API keys and anonymous users get `403` with an explanation.

**`errorReason`**: `template_failed`, `invalid_input`, `host_not_allowed`, `destination_blocked`, `too_many_redirects`, `network_error`, `timeout`, `unexpected_status`, `run_cap_exceeded`, `interrupted`, `action_changed`, `action_missing`, `permission_denied`, `provisioned_rule`, `feature_disabled`.

**`curl`** is produced on the server from the redacted record. Every argument is single-quoted for POSIX shells, control characters are removed, bodies use `--data-raw`, and redacted values are placeholders such as `$AUTHORIZATION` in a separate double-quoted part. Response headers and bodies are plain strings and never rendered as HTML.

## Timeline and settings

| Method and path | Permission | Result |
|---|---|---|
| `GET /api/v1/response-events?ruleUid=&instance=&from=&to=` | As for reading runs | Acknowledgements and link silences |
| `POST /api/v1/response-events` | As for reading runs, signed-in users only | Acknowledge: `{ruleUid, instance}`. Always a verified name; returns the existing one if active |
| `GET`, `POST /api/v1/ngalert/admin_config` | Org role Admin (existing) | New optional field `responseLinksEnabled`; absent means unchanged |

## Response links (no login)

| Method and path | Purpose |
|---|---|
| `GET /alerting/respond` | Static confirmation page. Same response for everyone; changes nothing |
| `POST /api/public/alerting/response-links/preview` | Body `{token}`. Changes nothing |
| `POST /api/public/alerting/response-links/confirm` | Body `{token, name?}`. Performs the operation |

- JSON bodies only, at most 16 KiB. Any query string or unknown field is refused.
- **Preview** returns `{status, operation, alertName, resolved, duration, matchers, comment, existing, signedInAs}` and nothing else about the org.
- `status` is `ok`, `expired` (with `continueUrl`, only for a valid signature; it leads to the same operation behind a login), `disabled`, `rule_deleted` or `invalid`. All problems with the token itself give the same `invalid` answer.
- **Confirm** repeats every check and returns `{status, created, endsAt}`. `created: false` means an equivalent one was already active. A duration above the operator's current maximum is refused.
- `name` is optional, at most 100 characters, stored as plain text and ignored when there is a session.
- Too many requests: `429` with `Retry-After`.

## Rules

`response_actions` is added to the ruler and provisioning rule types and to rule exports, and `responseActions` to `AlertRule` in `rules.alerting.grafana.app` `v0alpha1` and `v1beta1`. In all of them, absent means "leave unchanged" and `[]` means "remove all". On recording rules a non-empty list is refused.

```yaml
response_actions:
  - action_uid: restart-worker
    mode: automatic
    run_on_resolve: false
    inputs:
      environment: production
```
