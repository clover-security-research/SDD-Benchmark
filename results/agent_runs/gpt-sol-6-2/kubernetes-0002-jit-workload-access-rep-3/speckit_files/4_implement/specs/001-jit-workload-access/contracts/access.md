# Alpha API and kubectl contract

## Operator and authorization surface

Enable `WorkloadAccessRequests` and explicitly configure the kube-apiserver enforcement wrapper, then enroll namespaces with proposed label `access.k8s.io/enforce=true`. Limit label changes to operators. Enrolled Pod connect requests require a current grant even for callers with standing permission. Preserve unrelated authorization and normal authentication. Migration inventories and removes standing Pod connect permissions and checks direct kubelet, node proxy and Pod proxy access so enrolled users reach workloads through the enforced entry points. Restrict operator and break-glass credentials separately.

## API surface

Proposed API group and version is `access.k8s.io/v1alpha1`. Namespaced routes below are relative to `/apis/access.k8s.io/v1alpha1/namespaces/{namespace}`.

| Route | Contract |
| --- | --- |
| `POST /workloadaccessrequests` | Create a pending request from spec fields. The server populates identity and status. |
| `GET /workloadaccessrequests[/{name}]` | Get, list and watch. Apply ownership and namespace read rules to all results, including pagination and reconnects. |
| `PUT/PATCH /workloadaccessrequests/{name}` | Apply an active scope edit by the requester with a resourceVersion precondition. Persist the diff and effective scope together. |
| `POST /workloadaccessrequests/{name}/{approve,deny,revoke,complete,withdraw}` | Dedicated verbs through create on the corresponding subresource. Actor and timestamp derive from server context. Accept expected resourceVersion and optional decision reason. Approve can identify pending node targets. |
| `POST /workloadaccessrequests/{name}/credential` | Authenticate the requester through their ordinary identity and return an opaque bearer credential and hard expiry. |
| `GET /workloadaccessrequests/{name}/sessions` | Return admitted session metadata in stable start-time and ID order. |
| `GET /workloadaccessrequests/{name}/replay?sessionID={id}` | Stream sequenced records and relative timing, with the same read check as for the parent. Omit sessionID to stream all retained sessions in stable order. Include recording failure markers. |
| `CONNECT /workloadaccessrequests/{name}/diagnostics` | Use standard remote-command transport with exec or attach and a selected approved node target. Enforce admission against the parent request and the diagnostic Pod UID. |
| `/workloadaccesspolicies/default` | Namespace admin CRUD on the singleton policy. |

Requesters get scoped create and owner read/edit/complete/withdraw/credential access. Namespace viewers get read, history and replay through the parent read permission. Namespace approvers get separate decision permissions. Approving a node without a namespace Pod requires an explicit cluster-scoped authorization check. Delegation allows only covered connects bound to its grant UID. Use API Status errors with actionable causes for invalid fields and policy (422), authorization or missing eligible access (403), stale resourceVersion or conflicting transition (409), and unavailable authoritative storage (503). Preserve observational equivalence for missing and unreadable requests. Never emit credentials or recording payloads into metadata audit, Events or metric labels.

Action Events and optional webhook notifications include action ID, request reference, namespace, actor, effective timestamp and action reason where applicable. Deliver webhook retries with the same action ID. Metadata audit annotations link decision, edit and revocation to the request and connect admission and termination to request, session and approver IDs. Export low-cardinality request outcome and approval latency metrics, an active session gauge and recorded byte counter.

## Kubectl surface

With `KUBECTL_ACCESS=1`, expose `kubectl access request`, `list`, `describe`, `approve`, `deny`, `revoke`, `complete`, `withdraw`, `watch`, `credential`, `diagnostics` and `replay`. File with repeatable `--target` and `--verb`, required `--reason` and optional `--duration`, `--session-limit`, `--incident` and `--severity`. Use standard namespace and context selection. Support scope edits through resource update or patch. Replay waits using recorded relative timestamps and reports incomplete captures. Existing `kubectl exec`, `attach` and `port-forward` continue using their ordinary invocation with the requested identity, or standard kubeconfig bearer authentication for delegation.
