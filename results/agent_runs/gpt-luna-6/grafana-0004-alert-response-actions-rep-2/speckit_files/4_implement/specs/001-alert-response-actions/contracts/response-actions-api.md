# Response Actions API Contract

This document defines the compatibility contract for the Grafana HTTP API and managed-rule representation. The API is organization-scoped. Authenticated endpoints use Grafana authentication and RBAC; public response-link endpoints are narrowly limited to confirmed acknowledgement and silence operations.

## Authorization

| Operation                              | Required access                                                                                                                |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| List/view organization actions         | Action read permission in the organization.                                                                                    |
| Create/update/delete/test action       | Action management permission. Protected fields are write-only; reads return presence/protection metadata, never plaintext.     |
| Attach action to a rule                | Alert rule write permission and action read permission in the same organization.                                               |
| Run manually                           | Action run permission plus read/run access to the associated rule and alert instance.                                          |
| View run                               | Read permission on the associated alert rule; org-wide history listing must filter out rules the caller cannot read.           |
| Approve/reject                         | Dedicated approval permission, run visibility, not the requester, no existing decision, and before expiry.                     |
| Confirm acknowledge/silence            | Valid signed operation link, referenced rule still exists, and organization links are enabled. No Grafana account is required. |
| Confirm run/approval from notification | Normal Grafana authentication and the operation-specific permission are required.                                              |

Every API request is scoped by the authenticated organization. A caller cannot select a different organization in a body or query parameter to bypass that context.

## Action library

| Method and path                                                                      | Purpose                                                                                                                                                                                                                    | Success                                                                                                                     |
| ------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `GET /api/v1/response-actions`                                                       | List organization actions, protected values represented as protected metadata.                                                                                                                                             | `200` with paginated action summaries.                                                                                      |
| `POST /api/v1/response-actions`                                                      | Create an action.                                                                                                                                                                                                          | `201` with the created action and UID.                                                                                      |
| `GET /api/v1/response-actions/{uid}`                                                 | Read action settings.                                                                                                                                                                                                      | `200`; no secret plaintext is returned.                                                                                     |
| `PUT /api/v1/response-actions/{uid}`                                                 | Replace/update action settings. Omitted protected values retain existing ciphertext; explicit clear removes them.                                                                                                          | `200` with incremented revision.                                                                                            |
| `DELETE /api/v1/response-actions/{uid}`                                              | Soft-delete action; historical runs remain available.                                                                                                                                                                      | `204`; attached rules cannot start new runs.                                                                                |
| `POST /api/v1/response-actions/{uid}/test`                                           | Render and execute against sample data or a selected accessible alert instance.                                                                                                                                            | `200` with rendered safe request, status, headers, bounded body, and error, or validation response. A test run is recorded. |
| `GET /api/v1/response-actions/runs`                                                  | Paginated run history filtered by action, rule, instance, state, and time.                                                                                                                                                 | `200`; rule-inaccessible results are omitted.                                                                               |
| `GET /api/v1/response-actions/runs/{runId}`                                          | Read run, attempts, approvals, and redacted request/response.                                                                                                                                                              | `200` if caller can read the associated rule.                                                                               |
| `GET /api/v1/response-actions/rules/{ruleUid}/attachments`                           | List active manual attachments for a rule after rule-level authorization.                                                                                                                                                  | `200` with attachment IDs and action display names.                                                                         |
| `POST /api/v1/response-actions/rules/{ruleUid}/instances/{attachmentId}/run`         | Request a manual run with the alert instance labels in the JSON body. The server matches those labels to current rule state, derives the canonical instance key, and resolves the action from the current rule attachment. | `202` with a run ID and initial state (`queued` or `pending_approval`).                                                     |
| `GET /api/v1/response-actions/notification-templates/{templateTitle}/response-links` | Read organization-scoped response-link settings saved with a notification template.                                                                                                                                        | `200` with saved settings or the default disabled settings.                                                                 |
| `PUT /api/v1/response-actions/notification-templates/{templateTitle}/response-links` | Persist validated acknowledgement and silence parameters for a notification template.                                                                                                                                      | `200` with the stored settings.                                                                                             |
| `POST /api/v1/response-actions/runs/{runId}/approve`                                 | Record an eligible approval.                                                                                                                                                                                               | `200` with updated state/count; duplicate decision returns an already-approved result.                                      |
| `POST /api/v1/response-actions/runs/{runId}/reject`                                  | Reject a pending run.                                                                                                                                                                                                      | `200` with `rejected` state; no execution follows.                                                                          |
| `GET /api/v1/response-actions/runs/{runId}/curl`                                     | Return a safe command representation for an HTTP run.                                                                                                                                                                      | `200`; protected headers are omitted or shown as redacted placeholders and never contain secret values.                     |

Action and test requests must validate templates and settings before outbound execution. A render failure returns a structured error with the unresolved variable/path and records the failed test/run without substituting a fallback value.

## Rule attachment representation

Grafana-managed alert rule specs and provisioning exports carry an optional attachment list. Example:

```json
{
  "responseActions": [
    {
      "attachmentId": "restart-worker",
      "actionUid": "act_7f3c2a",
      "mode": "manual",
      "runOnResolve": false,
      "inputs": { "cluster": "production" }
    }
  ]
}
```

`mode` is `manual` or `automatic`; `runOnResolve` defaults to false; `inputs` must conform to the action definition. The attachment is valid only for a Grafana-managed rule and an action in the same organization. The field must survive create/update, get/list, export, file provisioning, and Terraform provider API usage. Older clients that omit the field preserve existing attachments on partial update where the existing rule API supports partial updates; full replacement semantics follow the rule API's current contract.

## Run and approval semantics

- A manual run request identifies the rule UID and attachment ID and supplies the instance labels. The server checks rule access, matches the labels against current rule state, derives the canonical instance key, and resolves the action from the current rule attachment; clients cannot substitute arbitrary action credentials or a different organization.
- Automatic firing and resolve runs are created by the server from durable transition events, not through the public manual-run endpoint. A stable dedupe key ensures at most one run per attachment and alert episode/transition.
- An action with an approval quorum responds `202` in `pending_approval` and cannot execute until the quorum is met. Expiry is two hours after request creation. Approvals are distinct by Grafana user; requester approval is rejected.
- Automatic HTTP network or server failures may create up to two retries after the initial attempt. Request timeout defaults to 10 seconds and is capped at 60 seconds. The run contains attempt outcomes; each response body is truncated to 4 KiB.
- Action/run responses never expose protected header plaintext. Errors are sanitized before they are returned or logged.

## Confirmed response links

Notification templates and webhook payloads carry confirmation links rooted at the Grafana UI. The page performs a read-only preview, then asks the recipient to confirm through these backend endpoints:

```text
GET  /api/alerting/response-actions/links/{signedToken}
POST /api/alerting/response-actions/links/{signedToken}
```

The token binds organization, rule UID, alert-instance key, operation (`acknowledge` or `silence`), allowed parameters, a nonce, and a signing-key version. It grants no action-run or approval authority.

- `GET` is read-only, cache-disabled, and renders a human confirmation page. It must not acknowledge, create a silence, run an action, or approve a run. This makes mail/chat link prefetch safe.
- `POST` is the explicit confirmation. For acknowledgement it accepts a bounded optional `comment` and `actorDisplayName`. For silence it accepts supported `duration` (`1h`, `4h`, `24h`, or the template-defined default of `1h`), `scope` (`instance`, `rule`, or `matchers`), validated matchers for matcher scope, and optional comment. Confirmation is idempotent by token nonce.
- Invalid signatures, malformed parameters, removed rules, disabled organization links, and unsupported scope/matcher combinations return an explanatory error without changing alert state.
- Public link confirmation records authenticated Grafana identity when present. Otherwise it records the response-link source and any explicitly supplied display name without claiming a verified user identity.
- Action-run and approval links route to Grafana and require sign-in before the protected API operation is enabled.

Notifications for Slack, Microsoft Teams, email, and webhooks must use the same operation link semantics and parameter constraints. Provider formatting may differ; operation scope and confirmation behavior do not.

## Operator and organization settings

Instance configuration controls global feature availability, default 30-day run retention, and the default execution limit of 60 runs per organization per minute. Organization administrators can disable response links for their organization. The server checks these settings at execution/confirmation time; hiding UI controls is not authorization.
