# Org API and rule provisioning

Proposed preview base path: `/apis/notifications.alerting.grafana.app/v0alpha1/namespaces/{namespace}`. Resolve the namespace through Grafana’s tenant mapping and authorize the authenticated principal in that org. Use the existing Kubernetes resource envelope, status errors, OpenAPI discovery, list pagination and resource-version checks. Export generated clients from `@grafana/api-clients`.

| Method and relative path | Input and successful result | Required access |
| --- | --- | --- |
| GET /responseactions or /responseactions/{uid} | List or read action metadata, inputs, operation and policy. Secure headers expose only their names and configured indicators. | Library reader |
| POST /responseactions | Action spec. Return 201 with server-assigned version. | Library writer |
| PUT or DELETE /responseactions/{uid} | Versioned replacement or deletion. Return a conflict for stale writes or deletion while attached. | Library writer |
| POST /responseactions/{uid}/test | Rule and folder context, sample labels/annotations/values or a real instance reference, typed inputs and request key. Return 202 with run reference, including pending runs. | Writer with access to the selected rule context |
| POST /actionruns | Rule UID, instance reference, action UID, input overrides and client request key. Return 202 with the run. Repeating the same key and request returns the same run. | Current Editor-equivalent authority in the rule’s folder |
| GET /actionruns or /actionruns/{uid} | Filter by ruleUID, actionUID, instance and state. List in descending creation time with a stable UID tie-breaker. Detail includes approved evidence and attempt history. | Current read access to the rule folder, applied before pagination |
| GET /actionruns/{uid}/curl | Render recorded method, final URL, headers and body as a shell-quoted command with named local placeholders for credentials. | Same as detail |
| POST /actionruns/{uid}/decision | Decision approve or reject. Respond with updated state, distinct count, required count and caller’s decision. | Eligible user or team grantee, authenticated as an individual, excluding requester |
| GET or PUT /responseactionsettings/default | Read or replace org response-buttons setting with version check. | Org admin |

Assign fixed library reader to Viewer/Editor/Admin, writer to Editor/Admin, and approver to Admin by default. Grant approver independently to users or teams. A review grant permits the scoped review and decision, with requester, operation, target, quorum and votes visible. Detailed run evidence remains subject to folder read. Validate effective authoring authority for the actual privileged Grafana operation, path, target and bound inputs before delegating to the org identity. Disallow Grafana API targets that could grant broader privileges than the approved operation. Cross-org records and unreadable run IDs return 404. Invalid fields return 422 with field diagnostics, stale or closed decisions return 409, and insufficient authority returns 403. A duplicate valid approval returns 200 with “Already approved by you” even after execution. A cap-denied dispatch records a failed run with the limiting reason.

Represent a secure header change as one of keep, replace with a write-only value, or explicitly remove. A masked read followed by a write keeps an existing value. Permit a single named definition per input, with type, optional default and required flag. Reject mismatched defaults, missing required inputs and unresolved bindings before delivery. Runtime results reference an immutable action revision. The API strips secure values from request and response evidence, including echoed secrets and errors, before delivery to clients.

## Definition and rendering

Use a discriminated operation with type `http` or `grafana`. HTTP settings include method, templated absolute URL, header entries, body, accepted status codes/ranges and timeout. Grafana settings select Create silence (matchers, duration and comment), Add annotation (text, tags and optional dashboard target), Pause rule (rule UID) or Grafana API request (method, local path and templated body). Name the managed org Admin service account `sa-alerting-actions`. Store its stable service account ID separately from the display name.

For preview, support string, number and boolean inputs. Bind literal values directly and validate templated bindings against the declared type after rendering. Extend the notification template context with the selected instance's labels, annotations and values, rule UID/title, resolved inputs and Grafana external URL. Allow templating in the hostname. Validate the final URL, header values and method before dispatch. Preserve the original action revision and context for reviews and retries.

Approval policy carries quorum and reviewer destinations. Resolve designated users and team members to Grafana principals with the independent approver grant. Deliver choices through configured review contact points, then check the signed-in voter's current eligibility on POST. Validate that a protected definition has an addressable reviewer destination.

## Rule representations

Add the same optional attachment list to the Grafana-managed Ruler rule under `grafana_alert.response_actions`, to the Kubernetes AlertRule `spec.responseActions` in both served versions, and to the file/provisioning rule as `responseActions`. Preserve attachment order and round-trip these fields through list, export, update, conversion and import. Map one element to one action UID, named input bindings, mode (`automatic` or `manual`) and `runOnResolve` (default false). Reject duplicate action UIDs, recording-rule attachments, invalid modes, inaccessible definitions and unknown inputs. Omission on older payloads preserves existing attachments on update. An explicit empty list clears them. New or imported rules with no attachments retain existing behavior.

Terraform preview maps `grafana_alerting_response_action` to the library resource and `grafana_rule_group.response_actions` to the nested rule list. Share create/read/update/delete, import-by-UID, secure-value preservation, drift and empty-list round-trip fixtures with the external provider maintainers. Keep credentials out of read and export payloads. Provider releases are coordinated separately.
