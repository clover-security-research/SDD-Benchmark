# Alpha API, streaming and command contracts

## Kubernetes discovery and RBAC

Serve the group under `/apis/access.k8s.io/v1alpha1/namespaces/{namespace}/` when WorkloadAccessRequests and the alpha group version are enabled. Resources support JSON, typed clients and standard Kubernetes Status errors. Mutating subresources are named-object operations. RBAC checks use the authenticated caller. The server also enforces ownership and transition rules.

| Relative resource and method | Contract |
|---|---|
| workloadaccessrequests POST, GET collection/item, WATCH, PUT/PATCH item | Create or read an incident request. Requester-only updates require a current revision. Describe includes pending vs effective terms and retained history. |
| workloadaccessrequests/{name}/approval POST | Body carries request UID, generation, resourceVersion, approve/deny and optional explicit bounds. Require create and approve on the subresource. Stale decision returns 409. |
| workloadaccessrequests/{name}/done or /revoke POST | Require create on corresponding subresource. Done additionally requires requester UID. Revoke requires administrator authority. |
| workloadaccessrequests/{name}/credential POST | Require create plus requester UID and live Active state. Return token and absolute expirationTimestamp once over TLS. Suppress response bodies in audit and logs. |
| workloadaccessrequests/{name}/history GET | Return ordered revision records with pagination. Same namespace read permission as the parent, additionally granted by view. |
| workloadaccessrequests/{name}/connect GET or POST | Node-only negotiated shell to a named, approved Node and pinned debug pod. Accept exec/attach options and authenticate as for pod streams. Ordinary namespace administrators cannot directly operate the privileged pod. |
| workloadaccesspolicies GET/LIST/WATCH/POST/PUT/PATCH/DELETE | Namespace-admin management of singleton default. |
| workloadaccessrecordings GET/LIST/WATCH, /{name}/segments GET | Read-only manifests, filtered by grant UID and session number. Page ordered segments by sequence and snapshot high-water mark. Missing chunks or interrupted recording are explicit replay errors. |

Return 403 for denied access, mismatched identity, unapproved scope or exhausted budget, 409 for stale resource versions, 422 for invalid terms, and 503 for unavailable authoritative state or recorder. Apply default-off bootstrap roles consistently with feature discovery. Aggregate approval and revocation into admin, evidence reads into view. Bind workload-access-requester per namespace for parent create/get/list/watch/update/patch, credential creation and done. Authorize node connect against the live grant. Grant cluster-only synthetic approve on nodes/hostdebug via workload-access-host-approver. Protect the Node delegation annotation from node or tenant writers via admission. During node approval verify live placement and delegation, or separately authorize cluster host approval. Validate debug pod availability and identity before connecting.

## Streaming and credential boundary

For ordinary `pods/{pod}/{exec,attach,portforward}` preserve standard request options, POST/SPDY and GET/WebSocket (including tunneled SPDY), TTY resize and exit status. Record stdin/stdout/stderr with ordered sequence and monotonic offsets. A TTY may supply merged output. Record forwarded port connection metadata and counts only. Bind the recorder and audit annotations to the selected grant before sending payload. At Metadata level emit lifecycle and start/end audit records with outcome, session number, actor UID and `access.k8s.io/request` and `access.k8s.io/approved-by`. Keep approval and update correlation on ordinary API audit events.

Accept delegated tokens only for the workload-access audience. Use a distinct scoped principal with original identity held in trusted server context. Reject wrong audience, impersonation, general API and nonstream requests before other authorizers. On each connect check live request UID, deadline and target. A terminal service can use the direct named stream URL with explicit container, avoiding discovery or pod reads. Disable access if the gate or authorizer is misconfigured on participating servers. Require consistent rollout across all serving API servers before namespace onboarding.

## Operator and user interfaces

Enable the controller with the same gate. Expose controller-manager settings for retention (default 30d), cluster-wide HTTPS notification URL, and an operator-configured privileged diagnostics namespace/image. Protect webhook credentials, restrict destinations to the configured endpoint, use bounded timeouts and retry independently. Provide trusted human group configuration and require a human paging destination for sev1 escalation via the event/notification integration. At ten minutes continuously pending, reconcile once per pending revision and emit an Escalated Event for the review queue. Send JSON with event ID, namespace, request name/UID, revision, reason, actor, timestamp and request diff for Filed, Approved, Denied, RequestUpdated, Revoked and Escalated. A receiver acknowledges with 2xx. Ignore response content.

With `KUBECTL_ACCESS=1`, register `kubectl access` and honor standard namespace, context and output options.

```text
request NAME --target KIND/NAME --verb VERB --reason TEXT [--duration D] [--max-sessions N] [--incident REF] [--severity sev1|sev2|sev3|sev4]
list
describe NAME
approve NAME [--allow-target KIND/NAME] [--allow-verb VERB] [--until RFC3339]
deny NAME
revoke NAME
done NAME
watch NAME
credential NAME
connect NAME --node NODE -- COMMAND
replay NAME --session N
```

Repeat target and verb flags for multiple entries. Approve displays reviewed terms and submits the same revision. Use ordinary kubectl patch/edit to amend. Credential prints only the token by default. Replay resolves the request UID, streams segments incrementally at original timing and displays port metadata for forwarded sessions. Expose request totals by result, approval latency histogram, active sessions gauge and recording byte counter through component metrics. Avoid usernames, request names and session IDs as metric labels.
