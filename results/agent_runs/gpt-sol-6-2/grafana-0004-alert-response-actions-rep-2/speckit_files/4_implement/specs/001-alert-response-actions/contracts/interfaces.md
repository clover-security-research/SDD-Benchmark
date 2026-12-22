# Interface contracts | Alert Response Actions

These paths and fields define the proposed preview contract. Authenticated endpoints take organization from Grafana's request identity. Responses use Grafana's normal API error envelope. Return 400 for malformed input, 403 for missing operation grants, 404 for inaccessible cross-org or folder objects, 409 for invalid state or referenced deletion and 410 for revoked links. Every listing uses bounded cursor pagination with stable ordering and authorization before pagination.

## Authenticated API

Base path `/api/alerting/response-actions`. Publish the schemas with the backend and use generated frontend clients.

| Method and path | Contract |
|---|---|
| GET /actions, GET /actions/{uid} | Library grant. Return definitions, revisions, provenance and secure-field presence only. |
| POST /actions, PUT /actions/{uid}, DELETE /actions/{uid} | Write grant. Create returns 201. Update takes the last-read revision. Omitting an existing secure value preserves it, setting a replacement rotates it and explicit removal deletes it. Return conflict when deleting a referenced action. |
| POST /actions/{uid}/test | Write grant and access to rule. Body contains rule UID, typed inputs and either sample labels, annotations and values or accessible instance identity. Return 202 and run UID. |
| POST /runs | Run grant and rule/instance access. Body contains rule UID, instance identity, attached manual action UID and optional input overrides. Return 202 and run UID. |
| GET /runs, GET /runs/{uid} | Current rule-folder read access. List filters include rule UID, action UID, state and instance identity. Detail contains redacted attempt data, timing and decision history. |
| POST /runs/{uid}/decisions | Approval grant, rule access and eligible actor. Body contains approve or reject. Return current run status and URL. Duplicate counted approval returns 200 with “Already approved by you”. |
| GET /settings, PUT /settings | Org admin access. Read or set response links enabled. Disabling revokes existing tokens before returning success. |

Use typed string, number and boolean inputs in preview. Effective inputs merge declared defaults, attachment overrides and allowed submission overrides in ascending precedence. Reject undeclared fields and missing required values. Action reads identify secure names but never serialize secure values. Attempt response carries a status code, header map, sanitized body preview and truncation marker. Display HTTP successes and failures via run status. Use shell-safe quoting for Copy as curl and named environment-variable placeholders for secure headers. Preserve the original rendered destination for reproducing redirects and expose the final destination separately.

## Rules and provisioning

Add optional `responseActions` with entries `actionUID`, `inputs`, `mode` (`automatic` or `manual`) and `onResolve` (default false). Support the field across the legacy Grafana-managed Ruler and provisioning APIs, supported versions of the rules App SDK API, and alerting file import/export. A compatibility write from a client unaware of the field must preserve existing attachments. An explicit empty list clears attachments. Apply the same org and validation rules across entry points. Provisioning must create actions before resolving rule references. Expose library CRUD and rule group field support to the Terraform provider. Sensitive header inputs follow the provider's sensitive/write-only capabilities and are absent from API readbacks.

## Notification confirmation

`GET /alerting/response/confirm?token=…` displays the operation and parameters with a confirmation control. `POST /alerting/response/confirm` consumes the submitted token subject to the bound operation, original rule identity and current org preference. Use same-origin form protections, HTTPS deployment configuration, disabled caching, a no-referrer policy and token exclusion from access logging. Repeat ACK/Silence confirmation returns the previously recorded receipt. Use a durable confirmation key and an idempotent silence identifier at the existing silence service boundary so a timeout cannot produce a second silence. Run/Approve/Reject retain the destination through Grafana login and recheck current role and rule access at POST. Show outcomes or a link to the resulting run. Treat verified chat context as attribution only, scoped to the operation and originating notification. Use the notification-link responder label otherwise.

Each eligible alert instance in a grouped notification receives its own link set. Slack bot-token and webhook messages, Teams URL cards and default HTML email show Acknowledge, Silence 1h/4h/24h and one Run control per attached manual action. Slack posts a thread confirmation when verified reply context is available. Webhook JSON adds a top-level `responseLinks` object keyed by alert fingerprint, each with `acknowledge`, `silence` keyed by ISO duration and `run` keyed by action UID. Disabled links omit the controls and object entries. Approval notices use configured Slack/Teams destinations and include Approve, Reject and run URLs.

The Go template helper takes an alert reference, operation and options (for example `responseLink $alert "silence" "duration" "8h" "scope" "labels" "matchers" $matchers "comment" "Regional maintenance"`). Silence defaults to one hour and canonical instance label matchers. Rule scope uses the rule UID matcher. Explicit matcher scope validates types, organization and allowed targets under the execution principal. The helper returns an actionable preview error for invalid parameters. Preview produces sample URLs that cannot confirm live changes.

## Grafana UI

Add organization library and Runs navigation, action create/edit/test forms, and attachment controls in the Grafana-managed rule editor. Provide authorized manual actions in rule/alert list instance affordances and the instance detail. Use a shared query and detail DTO for the rule Runs tab, instance timeline and organization Runs page. Provide status, retry attempts, approval progress, errors and curl copy on HTTP run detail. Use the same run detail URL in notifications. Keep the last-run status on rule and run detail surfaces.
