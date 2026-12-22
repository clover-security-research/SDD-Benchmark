# Management, execution and history contract

## Versioned HTTP API

Proposed base `/api/alerting/response-actions/v1`. Derive org from authenticated context and publish OpenAPI for generated UI clients and provider consumers.

| Method and relative path | Semantics |
|---|---|
| GET /actions, GET /actions/{uid} | List or read org definitions. Secure headers return names and secure indicators only. |
| POST /actions, PUT /actions/{uid}, DELETE /actions/{uid} | Create, update and delete library definitions. Require revision on updates and use existing provenance rules where applicable. Absent secure value retains the stored secret, explicit replacement rotates it, and removal deletes the slot. |
| POST /actions/{uid}/test | Accept sample context or accessible rule and instance references plus input values. Return run UID, state and location. Review and evidence use ordinary runs. |
| POST /rules/{ruleUid}/instances/{instanceId}/runs | User requests a manual attachment by UID with allowed input overrides, using a client request ID scoped to actor and target for retry safety. |
| GET /runs, GET /runs/{uid} | Return permission-filtered paged history or run details. Accept rule UID, action UID, state and instance filters. Stable order by creation time and UID, cursor based. |
| POST /runs/{uid}/decisions | Accept approve/reject under the actor's current rule and approval permissions. Return recorded decision and current run state. |
| GET /runs/{uid}/curl | Export sanitized HTTP evidence as shell-quoted curl with placeholders. Require the same rule read permission. |
| GET /settings, PUT /settings | Org administrators manage link enablement. A revision prevents concurrent overwrites. |

Create and request mutations return 201 or 202 with the resource location. Return 400 for malformed input, 401 for missing authentication, 403 for forbidden operations on visible resources, 404 for invisible or cross-org resources, and 409 for stale writes or ineligible transitions. Return the prior specific result for confirmed repeats. Run outcomes such as rate limiting are represented on the run resource.

Read permission applies to the referenced rule even in central history. Sample-only runs are visible to authorized action authors, using library test permission. Viewers can read library data and rule-visible history. Editors and Admins can write and test, and can run where folder-scoped run authorization and instance visibility both apply. Admins have approval by default. Fixed roles delegate library reader, writer and approver capabilities. Delegated approvers need rule read access, and the requester is excluded. Cross-org references fail for every operation. Recheck the live action, rule, attachment and current execution grants before side effects.

## Rules and Terraform

Expose `responseActions` on Grafana-managed rule specs. Each item has `uid`, `actionUid`, `mode`, `inputs` and `runOnResolve`. Carry this through both rule APIs, CUE versions, conversion, provisioning YAML/JSON and generated clients. Omission preserves existing configuration on update by a legacy client. An explicit empty list clears it. Export includes attachment config while library secrets remain write-only.

The provider release adds an action resource with create/read/update/delete and import by UID, plus attachment blocks on its managed rule resource. Preserve attachment identity on updates. Carry explicit clearing and feature-disabled behavior in provider tests. Treat secure values as write-only in the API and use provider write-only secret attributes so plans, refresh and state do not expose the secret. Provider acceptance must show apply, refresh with no diff, import, update and attachment removal.

## UI behavior

Add library and central Runs routes, a rule editor attachment section, a rule Runs tab and linked instance timeline entries. Offer Run from the alert list and instance details only where authorized. Every view resolves the same run UID and displays the same sanitized evidence. Use generated RTK Query hooks and refresh affected views after a mutation. Pending runs display quorum progress, expiry and eligible decisions.
