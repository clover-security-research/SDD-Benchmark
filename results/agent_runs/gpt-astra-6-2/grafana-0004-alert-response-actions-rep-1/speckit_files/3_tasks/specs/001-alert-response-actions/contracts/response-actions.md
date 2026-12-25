# Proposed response actions interfaces

## Library and responder API

Use Grafana JSON APIs under `/api/alerting/response-actions`. Resolve the org from the authenticated context. Return stable UIDs and RFC 3339 times. List responses carry items and an opaque continuation cursor. Use 400 for invalid render/input/matcher data, 403 for denied operations, 404 for inaccessible records and 409 for revision or state conflicts. Define these routes in Swagger and generate frontend client types.

| Method and suffix | Request and result | Required authority |
|---|---|---|
| GET /actions, GET /actions/{uid} | List or read action with version, input schema, policy and secure-field indicators. | Library read |
| POST /actions, PUT or DELETE /actions/{uid} | Definition or revision-checked mutation. Secure header edits distinguish retain, replace and clear. Create returns 201 and UID. | Library write and authority for defined Grafana operations |
| POST /actions/{uid}/tests | Sample + folder UID, or rule UID + instance reference, and typed inputs. Return 202 and run UID. | Test, folder access and real-instance access where applicable |
| POST /runs | Rule UID, instance reference, attachment UID and inputs. Resolve alert and attachment server-side. Return 202 and run UID. Support an org/requester-scoped request ID for repeated submissions. | Execute plus current owning-folder instance access |
| GET /runs, GET /runs/{uid}, GET /runs/{uid}/curl | Filter by rule, action, state or instance. Apply folder access before pagination, totals and export. Return the same sanitized exchanges to each UI. | Current rule read in owning folder, or recorded folder read for sample tests |
| POST /runs/{uid}/decisions | Approve or reject. Return state, count, current user's decision and duplicate message “Already approved by you”. | Current approver grant and configured eligibility, authenticated non-requester |
| GET or PUT /settings | Org button setting. Disable suppresses issuance and refuses outstanding links. | Org Admin |

Grant `fixed:alerting.actions:reader` to Viewers, Editors and Admins, `fixed:alerting.actions:writer` (write, test, execute) to Editors and Admins, and `fixed:alerting.actions:approver` to Admins. Support explicit user/team grants. Check rule edit separately for attachments. On rule moves use current folder access and handle deleted rules via recorded folder access for history only.

## Settings and rendering

HTTP settings comprise method, URL template, headers with individual secure markers, body template, accepted statuses (default 2xx) and timeout. Provide notification functions with Labels, Annotations, Values, RuleUID, RuleTitle, Inputs and ExternalURL. Resolve input defaults, then render and type-check. Recheck org egress controls for each resolved address and redirect, honor notification proxy/TLS and strip credentials across origins. Only explicitly authorized internal destinations may receive requests.

Grafana settings select Create silence, Add annotation, Pause rule or Grafana API request. Normalize the latter's method and org-relative path against supported operations and validate rendered body and resource scope. Preserve the authorized target in the snapshot. Record the responder separately from the dedicated org identity.

Expose one sanitized exchange projection. Include actual method, final URL, header names and values, sent body, response status/headers, and first 4096 bytes of sanitized response body. Redact secure inputs and their echoes before truncation or serialization, including across stream boundaries. Suppress uncertain echo content when safe rendering cannot be guaranteed. Use shell-safe literal quoting for curl and explicit local credential placeholders. Never emit link tokens or secret configuration in logs or exports.

## Rule and provisioning surfaces

Expose optional `responseActions` in the Grafana-managed ruler definition and App SDK AlertRule spec. Each entry contains action UID, inputs, mode and runOnResolve. Preserve across DTO conversions, rule history, edits and file export/import. Treat an absent field on an older client's update as preserve, an explicit empty array as detach all. Update both `apps/alerting/rules/kinds/{v0alpha1,v1beta1}`, legacy ruler and provisioning definitions, and `pkg/services/provisioning/alerting/rules_types.go`. Add file-provisioned action definitions keyed by org and UID, resolve secret inputs via provisioning configuration, reconcile definitions before attachments and honor provenance. Coordinate `grafana_alerting_response_action` and `grafana_rule_group.response_actions` with provider maintainers.

## Notification and browser contract

Issue links per alert in participating rules for Acknowledge, Silence 1h/4h/24h and Run for each manual attachment. Slack bot-token and incoming-webhook messages, Teams link-opening cards and HTML email label the target instance. Each webhook alert includes `responseLinks` keyed by `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h` and `run_<action UID>`. Add the email controls to `emails/templates/ng_alert_notification.mjml` and regenerate the HTML.

Expose `responseLink` in per-alert template context with operation and optional duration, scope, matcher list and comment. Require an attachment reference for Run. Instance scope matches all identifying labels, rule scope uses literal equality on `__alert_rule_uid__`, labels scope validates a nonempty matcher list. Default to instance scope and one hour. Preview returns illustrative, inert links. Production issuance binds every parameter and instance. Org button disable or feature disable suppresses buttons and refuses confirmations.

GET on a public response URL displays the bound target, operation and parameters. POST confirms with same-origin form protection, rechecks link integrity, current rule and settings, and consumes a per-confirmation receipt atomically. Use a scoped confirmation form and redact tokens from access logs and referrers. Anonymous acknowledge and silence record a verifiable chat actor where available, otherwise “response-link holder”. Run and vote resume at confirmation after Grafana login and recheck authorization. Approval messages in configured Slack/Teams destinations include authenticated Approve and Reject links. Use server-owned thread information for result replies where the transport permits.

## UI contract

Use RTK Query, React Hook Form and Grafana UI controls in the existing alerting routes. In Alerts and instance views show Run for attached manual actions the user may request. Use one run-detail view from instance timeline, rule Runs tab and library Runs list. Show status, requester, votes, attempts, error and timing, including test and unknown-delivery indicators. Rule detail alone shows last run status. Use an explicit confirmation screen accessible on mobile. Show pending count and deadline until a decision, then display the result.

## Operator contract

Under `[unified_alerting.response_actions]` propose `enabled = true`, `retention = 720h` and `executions_per_minute = 60`. Effective availability requires both enabled and the release toggle. Count runs by type, trigger and state, duration by type, decisions by decision and link uses by operation. Use finite label sets. Emit one informational terminal summary with org, rule, action, run, trigger, state and duration. Aggregate usage as action counts by type, attachments by mode and link-triggered runs divided by total runs over the reporting interval (zero for an empty interval).
