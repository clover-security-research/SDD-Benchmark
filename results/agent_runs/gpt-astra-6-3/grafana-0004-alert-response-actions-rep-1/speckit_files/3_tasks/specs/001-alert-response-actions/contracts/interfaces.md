# Proposed interfaces

## Authenticated Grafana API

Use JSON under `/api/v1/provisioning/response-actions` for library management and `/api/alerting/response-actions` for runtime operations. Derive organization from authenticated context. Require feature and instance enablement. Scope every lookup before returning data.

| Method and relative path | Request and result |
| --- | --- |
| GET library root or /{uid} | List summaries or inspect [action](../data-model.md) with secure indicators only |
| POST library root | Create definition, return 201 with UID and revision |
| PUT or DELETE /{uid} | Require current revision via If-Match, return updated definition or 204. Deleted references become unavailable. |
| POST /actions/{uid}/test | Sample context or accessible rule and instance, inputs and confirmation ID. Return 202 and run UID. |
| POST /runs | Rule UID, instance fingerprint, manual attachment UID, inputs and confirmation ID. Return 202 and run UID. |
| GET /runs or /runs/{uid} | Cursor page filtered by ruleUID, actionUID, instance and state, or shared run detail |
| POST /runs/{uid}/decisions | approve or reject, return state and progress. Derive actor and source server-side. |
| GET or PUT /settings | Organization Admin reads or updates linksEnabled |

Return 400 for invalid data, 401 for login, 403 for denied access, 404 for absent or cross-tenant resources and 409 for stale revisions or closed decisions. Report admission denial as a failed run with rate-limit reason. Repeat approval returns 200 “Already approved by you” even after quorum. Exclude requester and nonhuman voters.

Reader fixed role defaults to Viewer, Editor and Admin. Writer defaults to Editor and Admin for management and tests. Approver defaults to Admin with explicit delegation. Require instance access and folder rule edit for manual launches. Validate instance read for selected tests. Filter history before pagination by current rule read or retained original folder scope after deletion. Deny if scope cannot be verified. Restrict sample history to author and organization Admins. Give assigned approvers a run-specific review and result projection without general history or execution rights.

## Definition and rule interchange

HTTP settings include method, URL, headers with name/value/secure, body, acceptedStatuses (default 200–299) and timeoutSeconds (1–60, default 10). Omitted secure values preserve ciphertext on edit, explicit removal deletes it. Expose Labels, Annotations, Values, RuleUID, RuleTitle, Inputs and ExternalURL in URL including host, header values and body. Apply defaults before validating required values and types. Missing optional labels render empty. Grafana variants accept silence matchers/duration/comment, annotation text/tags, target rule to pause, or allowed method/path and templated API body.

Ruler, provisioning, file and rules app representations carry the same managed rule field. Omission preserves existing data, empty array clears it.

```json
{"responseActions":[{"actionUID":"restart","mode":"automatic","inputs":{"pool":"blue"},"runOnResolve":false}]}
```

Map provider resource grafana_alert_response_action to library CRUD and import by UID. Map repeated response_action blocks in grafana_rule_group to this field. Use write-only secret arguments with rotation versions and verify unchanged plans after refresh.

## Notifications and confirmation

For enabled attached rules, both Slack variants, Teams open links and default HTML email group buttons by labeled instance. Webhook alerts each carry responseLinks mapping acknowledge, silence_1h, silence_4h, silence_24h and run_<actionUID> for every manual attachment to absolute links. Offer Review, Approve and Reject for pending requests.

Register responseLink in every template context with arguments alert, operation, duration, scope, matcher list and comment. Accept label-derived strings and matcher objects with name, operator and value. Preview returns inert sample URLs. Default silence to 1h and exact instance labels, rule scope to exact __alert_rule_uid__, labels scope to nonempty validated matchers. Reject invalid or nonpositive durations, unknown operations and missing targets.

GET /alerting/response/ signed-reference page only displays confirmation or local sign-in. Use fragment transport for the signed opaque reference, no referrer or caching, and a read-only lookup. POST /api/alerting/response/confirm accepts reference and single-use confirmation nonce plus permitted manual inputs. Check origin and CSRF protection, signature via established signing library, stored organization, live settings, rule incarnation, instance and full immutable instructions. Reject overrides. Anonymous authority covers only acknowledge and silence. Require authenticated same-organization authorization for run and decisions. Recheck on POST even after sign-in. No episode expiry. Return actor and outcome, duration for silence and a run link where authorized. Use verified chat identity or anonymous link responder and update supported Slack threads.

## Evidence

Return lifecycle, decisions, attempts and explicit unsent reason. Show effective method, final URL, headers and body, response status, headers and first 4096 body bytes. Sanitize before persistence, truncation, logging or export. Mask protected fields and echoed raw or encoded values throughout, suppress unsafe opaque content and use structured errors. Never log references or raw transport errors. Generate shell-quoted curl from the sanitized request with credential placeholders. Render evidence as text.
