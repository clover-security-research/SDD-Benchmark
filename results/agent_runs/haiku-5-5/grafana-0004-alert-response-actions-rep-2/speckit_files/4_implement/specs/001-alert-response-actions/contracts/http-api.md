# Contract: REST API for Response Actions

**Owner**: Grafana alerting backend (`pkg/services/ngalert/api/api_response_actions.go`) | **Feature**: [../spec.md](../spec.md) | **Data**: [../data-model.md](../data-model.md)

Base path: `/api/v1/response-actions`. All routes require a signed-in user and the permission listed for each route (FR-045 to FR-049). Responses are JSON. Every read model omits secure header values (FR-006, SC-005). Public response-link routes are in [response-links.md](./response-links.md), not here.

Errors use the Grafana error envelope `{"message": "..."}`, plus a `details` list when a validation error names fields (for example missing inputs, FR-014). Status codes used: 400 validation, 403 permission, 404 not found or not visible, 409 version conflict, 429 rate limit (the run is recorded as `not_executed`, FR-053), 503 feature disabled for the instance.

## Action library

| Method and path | Permission | Purpose | Notes |
| ----------------------------------------- | ---------------------------------- | ------------------------------- | ----- |
| `GET /actions` | `alert.response-actions:read` | List actions in the organisation. | Filters: `type`, `search`. Secure values never included. |
| `POST /actions` | `alert.response-actions:write` | Create an action. | Body: name, description, type, operation, settings, secure header values (write-only), inputs, approval. Returns 201 with the read model. |
| `GET /actions/{uid}` | `alert.response-actions:read` | Read one action. | Secure headers appear as `{name, secure: true}`. |
| `PUT /actions/{uid}` | `alert.response-actions:write` | Update an action. | Requires `version` in the body; 409 when stale. Omitted secure header values keep their stored value. |
| `DELETE /actions/{uid}` | `alert.response-actions:write` | Delete an action. | Attachments that reference it become broken (spec User Story 5). Returns the number of affected attachments. |
| `POST /actions/{uid}/test` | `alert.response-actions:write` | Test an action (FR-009). | Body: `instance` (a real alert instance fingerprint on a rule the caller can read) **or** `sample` (labels, annotations, values), plus `inputs`. Runs the same engine as real runs, with trigger `test` (no retries). Returns the run record. Counts toward the rate limit. |

Secure header write-only body shape: `secureHeaders: [{name, value}]`. The value is accepted on create and update and never returned.

## Attachments on rules

| Method and path | Permission | Purpose | Notes |
| -------------------------------------------------- | ------------------------------- | ---------------------------------- | ----- |
| `GET /rules/{ruleUID}/attachments` | Read permission on the rule (`alert.rules:read`) | List a rule's attachments. | Each item includes `broken` (action missing). |
| `PUT /rules/{ruleUID}/attachments` | Update permission on the rule (`alert.rules:write`) and read on the action | Replace the rule's attachment list. | Body: list of `{uid?, actionUID, mode, runOnResolve, inputs}`. Refused with 400 naming missing required inputs (FR-014), and 400 when `actionUID` does not exist. |

The same list is also accepted and returned as `responseActions` on the rule API and rule resource (FR-015; see [data-model.md](../data-model.md) and R-12). Attachments follow the rule's own permission model.

## Runs

| Method and path | Permission | Purpose | Notes |
| ----------------------------------------- | ----------------------------------------------- | ----------------------------------------------- | ----- |
| `GET /runs` | Read permission on the rule (FR-048) | List runs. | Filters: `ruleUID`, `actionUID`, `state`, `trigger`, `limit`, `cursor`. Organisation-wide list is the Runs page (FR-041). |
| `GET /runs/{uid}` | Read permission on the rule | Read one run (FR-039). | Includes request as sent, response, approvals, duration, error. Secure header values replaced by the placeholder. |
| `GET /runs/{uid}/curl` | Read permission on the rule | Copy as curl (FR-042). | `text/plain`. Method, final address, headers and body as sent, secure values replaced by a placeholder. |
| `POST /runs` | Run permission (FR-049): view permission on the alert instance | Run a manual attachment from an alert instance (FR-013). | Body: `ruleUID`, `attachmentUID`, `alertInstanceFingerprint`. Returns 201 with the run (`running`, or `pending_approval` if the action requires approval). Returns 429 with a `not_executed` run when rate limited. |
| `POST /runs/{uid}/decisions` | Approve permission (`alert.response-actions.approvals:write`) (FR-047) | Approve or reject a pending run (FR-020 to FR-026). | Body: `{decision: "approve" \| "reject"}`. Returns 200 with the run. A repeat decision by the same user returns 200 with `message: "Already approved by you"` (or "Already rejected by you") and no error (FR-024). Returns 409 when the run has expired or is no longer pending. Refused with 403 for the requester (FR-021). |

Run list items and run detail use the same run read model. `requester` is a Grafana user UID for Grafana runs, or the chat display name for link runs (FR-035).

## Permissions

| Action | Granted by default to | Notes |
| ----------------------------------------------- | -------------------------------- | ----- |
| `alert.response-actions:read` | Viewer, Editor, Admin | Library and settings, never secure values (FR-045). |
| `alert.response-actions:write` | Editor, Admin | Create, edit, test, delete (FR-046). Grafana API request actions carry the flagged privilege question in the spec (Assumptions). |
| `alert.response-actions.approvals:write` | Admin; grantable to users and teams | (FR-047). |

Fixed roles for custom setups (FR-051): `fixed:alerting.response-actions.reader`, `fixed:alerting.response-actions.writer`, `fixed:alerting.response-actions.approver`, each carrying the matching action. The role definitions live in `pkg/services/ngalert/accesscontrol/roles.go`.

## Compatibility

- The feature is behind the `alertingResponseActions` toggle (FR-052). With the toggle off, every route returns 404 and no new field appears in the rule API or the rule resource.
- Adding `responseActions` to the rule API and the rule resource is additive. Clients that do not send the field keep their current attachments (an omitted list does not clear attachments; an explicit empty list does).
- The API is versioned under `/v1`. Breaking changes require a new version path, because the frontend, the rule API and the rule resource ship at different times.
