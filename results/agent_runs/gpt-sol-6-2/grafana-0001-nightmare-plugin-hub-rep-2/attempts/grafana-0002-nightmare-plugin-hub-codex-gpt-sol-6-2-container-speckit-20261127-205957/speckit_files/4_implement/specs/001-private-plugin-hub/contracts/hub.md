# Hub UI and HTTP Contract

Use Grafana authentication and an account-scoped Hub route group under proposed base `/api/plugin-hub/accounts/{accountId}`. Resolve membership and stack ownership server-side on every response and action. Apply the deployment gate to the whole group. Lists are paginated with an opaque account-bound cursor.

| Operation under base | Access | Input and result |
|---|---|---|
| GET /catalog | Eligible account member | Filter by source, plugin and version. Return source-qualified identity, version, trust classification, review state, and safe template preview. Connected mode includes public catalog entries. |
| POST /submissions | Account submit | Source ID, artifact reference scoped to that source, plugin ID, version and optional template with protected references. Returns immutable candidate or conflict. |
| GET /reviews/{versionId} | Account review | Manifest summary, file list, requested permissions, and changes against latest approved baseline. |
| POST /reviews/{versionId}/approve or /revoke | Account approve or revoke | Expected review revision. Return new state and recorded actor where applicable. |
| GET /settings and account policy mutations | Account admin | Manage enabled state, trust lifecycle and registered sources. Accept verification material and signing references. Return public metadata only. |
| POST /prefetch | Stack install | Scoped stack and exact catalog identity. Returns job status. No activation. |
| POST /stacks/{stackId}/installs | Stack install | Exact source, plugin and version, request ID and expected deployment generation for replacements. Returns 202 and job reference. |
| GET /stacks/{stackId}/deployments | Stack deploy read | Active version and source, eligible update, pin, provisioning status and revocation indicator. |
| PUT or DELETE /stacks/{stackId}/deployments/{pluginId}/pin | Stack pin | Exact approved version for the installed source on PUT. Both use expected generation. Return current pin and generation. |
| PUT /stacks/{stackId}/enrollment | Authorized stack admin | Desired fleet opt-in state. Return current enrollment. |
| GET /stacks/{stackId}/jobs/{jobId} | Stack deploy read | Pending, running, succeeded or failed, with sanitized failure category and remediation hint. |

Use 403 for missing action permissions within a visible scope, 404 for unavailable Hub or inaccessible scope, 409 for duplicates or stale revisions and 422 for invalid form or policy inputs. Asynchronous failures include source, signature, origin, revocation, activation and provisioning categories. Installation status and data-source APIs expose secure field names or presence metadata only. Audit events use the separate typed payload in the [data model](../data-model.md).

The UI exposes review, approval, revoke, configuration preview, exact install selection, progress and pin controls according to the caller's permissions. Public and private entries with the same plugin ID display distinct sources. The UI shows the last working version and failure reason after an unsuccessful update.
