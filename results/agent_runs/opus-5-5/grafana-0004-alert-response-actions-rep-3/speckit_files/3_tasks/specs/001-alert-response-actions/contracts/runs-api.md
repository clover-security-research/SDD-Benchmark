# Contract: Runs and approvals API

Base path: `/api/v1/alerting/response-actions/runs`. It has the same toggle, org and error conventions as [actions-api.md](./actions-api.md).

Run fields are defined in [data-model.md](../data-model.md#run).

## Visibility rule (FR-046, SC-010)

The server returns only runs whose `folderUID` the caller can read rules in (`alert.rules:read` on the folder scope). It applies this filter in the SQL query by passing the caller's readable folder UIDs, so pagination stays correct. A run for an unreadable folder returns `404`, not `403`, to avoid revealing that it exists.

## `GET /api/v1/alerting/response-actions/runs`

Query parameters (all optional):

- `ruleUID`, `actionUID`
- `state` (repeatable)
- `trigger` (repeatable)
- `instanceFingerprint` (used by the instance timeline)
- `from` and `to` (RFC3339)
- `limit` (default 50, max 500)
- `continue`

Results are ordered by `created` descending.

`200`:

```json
{
  "items": [ /* RunSummary: uid, actionUID, actionName, ruleUID, ruleTitle, folderUID, instanceFingerprint, instanceLabels, trigger, requester, state, reason, responseStatus, attempts, created, finished, durationMs, approvalsCount, quorum */ ],
  "continue": ""
}
```

List items never include request or response headers or bodies (FR-044).

## `GET /api/v1/alerting/response-actions/runs/{uid}`

`200`: the full Run, including `request` (`method`, `url`, `headers[]`, `body`), `response` (`status`, `headers[]`, `body`, `bodyTruncated`), `approvals[]`, `attempts`, `error` and `reason`.

Redaction rules:

- Header values from secure headers are stored as the literal `[REDACTED]`, with `redacted: true` on the header.
- Response headers in the redaction list are stored the same way. The list covers `Authorization`, `Proxy-Authorization`, `Set-Cookie`, `Cookie`, `X-Api-Key`, `X-Auth-Token` and any header whose name contains `token`, `secret` or `password`, case-insensitively.
- Bodies are plain strings, up to 4096 bytes, cut at a UTF-8 boundary, with `bodyTruncated: true` when cut.

## `GET /api/v1/alerting/response-actions/rules/{ruleUID}/latest-runs`

Returns the latest run per attached action, for the rule detail page (FR-049).

`200`: `{"items": [{"actionUID": "...", "run": RunSummary | null}]}`.

## `POST /api/v1/alerting/response-actions/runs` (manual run)

Request body:

```json
{ "ruleUID": "...", "actionUID": "...", "instanceFingerprint": "...", "transition": "firing" | "resolved" }
```

The server checks, in order:

1. The rule exists, is Grafana-managed, and has an attachment for `actionUID`. A Manual attachment can be run at any time. An Automatic attachment can also be re-run manually.
2. The caller can act on the instance (FR-014). That means either `alert.instances:create`, or `alert.silences:create` scoped to the rule's folder (the same check as `SilenceService.AuthorizeCreateSilence` for a rule-scoped silence).
3. The instance exists in the state cache for that rule. If it does not, the server returns `404 instanceNotFound`.

| Status | When |
|---|---|
| `201` | Returns the Run with state `succeeded` or `failed` for actions without approval, executed synchronously within the action timeout. For approval-required actions, state is `pending_approval`. |
| `403` | Not allowed. |
| `429` | `rateLimited`. The run is still recorded as `failed` with reason `rate_limited`, and its uid is returned in the body (FR-019). |

## `POST /api/v1/alerting/response-actions/runs/{uid}/approve`

## `POST /api/v1/alerting/response-actions/runs/{uid}/reject`

Request body (optional): `{"source": "ui" | "slack" | "teams" | "email"}`. The run page sets `source` from the `?source=` query parameter that notification buttons add. The value is informational only.

Approval semantics (FR-022 to FR-028). Everything happens in one DB transaction unless noted:

1. **Load the run.** If it does not exist or is not visible, return `404`.
2. **Check the caller.** Return `403 notApprover` if the caller lacks `alert.actions:approve` or cannot read the rule. Return `403 requesterCannotApprove` if the caller is the requester.
3. **Insert the decision** into `alert_response_approval`, which has a unique index on `(run_id, user_id)`.
   - If the insert hits the unique constraint, the caller has already decided. Return `200` with `alreadyDecided: true` and `message: "Already approved by you"` (or `"Already rejected by you"`). The run is returned unchanged (FR-028).
   - If the run is no longer `pending_approval`, return `200` with the current run and `message` describing the final state, for example "This run has already been executed". Never return an error page.
4. **Reject.** `UPDATE alert_response_run SET state='rejected', version=version+1 WHERE id=? AND state='pending_approval'`.
5. **Approve.** Recount valid approvals. Each approver must currently hold `alert.actions:approve` and rule read, must not be the requester, and must have decided `approve`. This is re-evaluated for every stored approver (FR-024).
   - If `count >= quorum`: `UPDATE ... SET state='running', version=version+1 WHERE id=? AND state='pending_approval' AND action_version=?`. Only the request whose update affected 1 row executes.
   - That request commits, then runs the action synchronously and returns the finished run (FR-025).
   - If 0 rows were affected, another approval won the race. Return the current run.

`200`:

```json
{
  "run": { /* Run */ },
  "alreadyDecided": false,
  "message": "Approved (2 of 2). Action executed."
}
```

## Expiry

A background loop runs every minute on every replica. It moves `pending_approval` runs with `created < now - 2h` to `expired`, reason `approval_timeout`, using conditional updates so replicas don't conflict (FR-027).

The same loop moves `running` runs older than `timeout × attempts + 60s` to `failed`, reason `interrupted`, to cover a replica crash mid-run.

## Acknowledgements (read)

`GET /api/v1/alerting/response-actions/acknowledgements?ruleUID=&instanceFingerprint=&from=&to=`

Same visibility rule as runs.

`200`: `{"items": [{"uid", "ruleUID", "instanceFingerprint", "actorType": "user" | "link", "userUID", "userLogin", "displayName", "displayNameVerified": bool, "created"}]}`

## Org setting

| Endpoint | Permission | Body |
|---|---|---|
| `GET /api/v1/alerting/response-actions/settings` | `alert.actions:read` | |
| `PUT /api/v1/alerting/response-actions/settings` | Org admin, checked as `org.RoleAdmin` or the fixed action `alert.actions.settings:write` granted to Admin (FR-038) | `{"responseLinksEnabled": true}` |
