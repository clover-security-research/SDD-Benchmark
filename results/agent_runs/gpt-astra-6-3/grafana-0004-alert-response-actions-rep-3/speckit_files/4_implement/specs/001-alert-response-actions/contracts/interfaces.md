# Proposed interfaces

## Authenticated JSON API

Use Grafana session organization and existing ngalert error envelopes. Under `/api/alerting/response-actions` expose the following routes. Enforce authorization in services as well as handlers.

| Method and path | Behavior |
|---|---|
| GET /actions and /actions/{uid} | List or inspect sanitized definitions with revision and secureFields indicators |
| POST /actions, PUT or DELETE /actions/{uid} | Create (201), replace with matching revision (200), delete unused definition (204) |
| POST /actions/{uid}/test | Sample context or readable rule UID and instance key plus inputs. Return 202 and run UID for real execution and poll detail for outcome |
| POST /runs | Rule UID, instance key, attached manual action UID, inputs and confirmation ID. Resolve context server-side and return 202 with run UID and state |
| GET /runs and /runs/{uid} | Cursor pagination by created time and UID, filters ruleUid, instance, actionUid and state. Apply access before counts, pagination and detail |
| GET /runs/{uid}/curl | Same read check, sanitized literal command as text |
| POST /runs/{uid}/decisions | approve or reject, derive actor and channel from trusted context. Return current state and 200 “Already approved by you” for a repeated approval even after quorum |
| GET and PUT /settings | Org admin manages linksEnabled, grants and Slack/Teams review destinations |

Use 400 for invalid input, 401 for login, 403 for forbidden operations, 404 for inaccessible records and 409 for stale revisions or closed decisions. Execution failures are run outcomes. Never return raw transport exceptions.

Fixed reader, writer and approver roles grant respectively `alert.actions:read`, `alert.actions:write` and `alert.actions:approve`. Viewer and higher read, Editor and Admin write/test, Admin approves by default. Allow separate user/team approval grants. Require rule edit for binding changes and instance read plus folder change rights for manual launch. Offer eligible approvers a minimal review projection with proposed effect, requester and deadline even when history is restricted. Notify in Grafana and configured chat channels at pending creation. History requires rule read, falling back to original folder read on deletion. Sample-only history is author/admin only.

## Definitions and rule exchange

Example readable action and rule fragment (separate objects) follow.

```json
{
  "uid":"restart", "name":"Restart worker", "description":"Repair ingestion",
  "type":"http", "revision":3, "approvals":2,
  "inputs":[{"name":"pool","type":"string","required":true,"default":"primary"}],
  "settings":{"method":"POST","url":"https://jobs.example/restart",
    "headers":{"Content-Type":"text/plain"},"body":"{{ .Labels.host }}","timeout":"10s"},
  "secureFields":{"Authorization":true}
}
```

```json
{"responseActions":[{"actionUid":"restart","inputs":{"pool":"primary"},"mode":"automatic","runOnResolve":false}]}
```

Write-only secureHeaders map accepts replacement values, omission preserves, explicit null clears. Reject case-insensitive collisions. Bind preserved secrets to approved destinations and require reauthorization on destination changes. Allow manual or automatic mode. Omission preserves existing bindings on compatibility updates, explicit [] clears. File provisioning resolves org-scoped definitions before rule groups and validates references before applying. Export no secret values. Share these fixtures with Terraform 13.3 grafana_alerting_response_action and grafana_rule_group.response_actions maintainers, including write-only secrets and stable UID imports.

Render notification functions with Labels, Annotations, Values, RuleUID, RuleTitle, Inputs and ExternalURL in URL including host, header values and body. Missing optional labels render empty. Validate rendered HTTP(S) destinations and every redirect through notification proxy, TLS and destination policy, including allowed service.namespace names. Reject invalid header syntax. Strip all secure headers on origin change. Enforce positive timeout up to 60s across redirects. Accept final 2xx by default or configured status list. Retry only automatic network failures and unaccepted 5xx twice. Stop on success.

Grafana kinds createSilence, addAnnotation, pauseRule and grafanaApi use validated matchers/duration, annotation target/text, rule UID or method/local path/templated body respectively. Lazily provision persistent org Admin sa-alerting-actions. Enforce admin grants on resolved resources and body fields, including a bounded link-silence grant. Deny unapproved operations, absolute URLs, redirects, org overrides and ambiguous paths. Never expose identity credentials. No automatic unpause.

Return [run fields](../data-model.md) with decisions and attempts. Redact protected values and echoes in every field before persistence, logging or display, including transformed error strings and redirect URLs. Sanitize before truncating to first 4096 response body bytes, guarding boundary overlaps. Withhold unsafe evidence if redaction is uncertain. Copy final sent method, URL, headers and body with shell-literal quoting, option-safe arguments and explicit protected placeholders. Render evidence as text.

## Notification and UI surfaces

For each identified attached instance, both Slack variants, Teams and default HTML email show Acknowledge, Silence 1h/4h/24h and Run per manual attachment. Each webhook alert has responseLinks keyed acknowledge, silence_1h, silence_4h, silence_24h and run_<actionUid>. Expose responseLink in every template with alert context, operation and optional duration, scope, matchers and comment. Preview returns inert links.

GET /alerting/respond/{token} displays only the issued target and proposed effect. Run and decision links require login and return to review. POST /api/alerting/respond/{token} accepts only a confirmation nonce bound to the browser and invitation. Enforce same-origin submission, no caching, no referrer and token-free logs. Recheck gates, digest, org, rule incarnation, instance, attachment and effect on both requests. Never consume a reusable invitation on GET. New confirmations may reuse it. Disabling links suppresses issuance and consumption while direct actions remain available.

Only acknowledge and silence allow anonymous confirmation. Default to one hour and exact instance labels. Rule scope uses __alert_rule_uid__ alone. Labels scope requires valid nonempty matchers matching the target and excluding empty scope. Reject missing targets and invalid durations without fallback. Append acknowledgement to timeline. Post successful silence duration and verified or anonymous attribution to the originating Slack thread when supported.

Alerting → Response actions offers library, test results and Runs. Rule editor includes Response actions. Alert list and instance expose Run action. Timeline, rule Runs and global Runs link to one detail with pending decisions, status, evidence and copy. Alerting → Settings exposes the admin switch. Hide unavailable controls and explain stale, expired and failed outcomes.
