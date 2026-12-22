# Interface Contracts — Alert Response Actions

Paths and field names are proposed for the versioned OpenAPI contract. Grafana supplies organization scope from the session. Apply normal authenticated request protections to mutations.

## Authenticated API

Base path `/api/alerting/response-actions/v1`.

| Method and path | Input and result |
|---|---|
| GET /actions, GET /actions/{uid} | List or read org definitions. Secure values are write-only. Viewers have default read access. |
| POST /actions, PUT /actions/{uid}, DELETE /actions/{uid} | Typed definition or revision precondition. Separate secure header set, retain and clear semantics. Return safe definition or 204 on deletion. |
| POST /actions/{uid}/test | Authorized rule UID, sample data or existing instance key, and input values. Returns 202 with run UID and location. Same approval, policy and validation as live execution. |
| POST /runs | Rule UID, attachment UID, instance key and optional overrides. Requires rule write and operation grant. Returns 202 and run location. |
| GET /runs, GET /runs/{uid} | List accepts rule, instance, action and state filters and opaque cursor. Both use current rule/folder read authorization and return the same redacted projection. |
| POST /runs/{uid}/decision | Approve or reject. Requires an eligible human with approval and rule read access. Returns updated state and quorum. Repeated approval returns the same run state and “Already approved by you.” |
| GET /runs/{uid}/curl | Sanitized shell-quoted export under the same read scope, with redacted credentials represented as placeholders. |
| GET /settings, PUT /settings | Org administrator reads/updates response button policy. Disabling advances the revocation generation. |

Run views include trigger, requester when present, votes, duration, state and attempt evidence. Bound the response body preview to 4 KiB after sanitization. Use structured validation errors, 403 for in-scope forbidden operations, 404 for concealed resources, and 409 for revision or state conflicts. Record quota denials in the run projection even when enqueue succeeds.

## Rule configuration and provisioning

Versioned Grafana-managed rule APIs and provisioning carry optional `responseActions` entries with `uid`, `actionUid`, `inputs`, `mode` and `runOnResolve`. Exports preserve stable UIDs and omit library credentials. File/legacy provisioning validates org-local action references, target scopes and input bindings. Terraform implements library CRUD and rule attachment round-tripping against the same schema. Secure provider inputs must be documented with their Terraform state handling.

## Notification and confirmation

- Routine links offer Acknowledge, Silence 1h, Silence 4h and Silence 24h. Manual attachments contribute Run links. Grouped payloads associate each set with its specific alert instance. Slack bot and incoming webhook, Teams and HTML email show named links. Webhook payloads add a per-alert `responseLinks` collection with operation, label and URL.
- Custom template helper `responseLink` accepts operation, selected alert context and typed options for scope, matchers, duration and comment. Default silence scope is instance, default duration one hour. Rule scope is explicit. Explicit matchers must provably restrict to authorized scope. Preview validates options and shows inert URLs.
- GET `/alerting/respond/{capability}` displays an escaped confirmation form with no effect. POST confirms the originally bound operation using form protection. Return the confirmed acknowledgement or silence outcome. Reject invalid, expired, revoked or out-of-scope capabilities. Repetition displays the recorded result. Avoid capability exposure in access logs, referrers and shared caches.
- Run links route to authenticated launch confirmation. Slack/Teams Approve and Reject links route to the same authenticated run detail, preselecting the requested decision for confirmation. No GET route executes a run or records a decision. Re-evaluate permissions and stale references on submission.

## UI behavior

List actions with editing controls for authorized users. In the rule editor, pick an action, enter bindings and choose mode and resolve independently. From the alert list or instance view, show instance context before submitting manual runs. Instance timeline, rule Runs tab and org Runs screen link to the same result. Run details show quorum, state, attempts and sanitized diagnostics. Permission-gated controls, disabled-state handling and backend denials apply consistently.
