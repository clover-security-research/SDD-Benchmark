# Alpha interface contracts

## API

Use standard Kubernetes discovery and JSON under `/apis/access.k8s.io/v1alpha1`. Namespaced resource paths begin with `/namespaces/{namespace}`. Register the resources only when the feature gate and API version are enabled.

| Resource or operation | Method and behavior |
| --- | --- |
| `workloadaccessrequests` | POST files a request. GET and WATCH use standard list/watch semantics. An own-only requester permission applies server-side identity filtering before pagination and watch delivery |
| `workloadaccessrequests/{name}` | GET describes the current request. PATCH or PUT edits targets, actions and duration through a resourceVersion precondition. Transition fields are server-owned |
| `workloadaccessrequests/{name}/approval` | POST decision with resourceVersion and proposal revision. Approve or deny. Node decisions requiring cluster approval also check an explicit cluster-wide permission |
| `workloadaccessrequests/{name}/revoke` | POST with resourceVersion. Authorized approver ends access |
| `workloadaccessrequests/{name}/complete` | POST with resourceVersion. Identity must match the requester |
| `workloadaccessrequests/{name}/credential` | POST returns a bearer credential once, only to the active requester. Suppress body logging |
| `workloadaccessrequests/{name}/history` | GET paginates durable transitions and applies request read permission |
| `workloadaccessrequests/{name}/sessions` | GET lists session summaries or reads a selected session and recording through paginated session/sequence query parameters. Check recording read permission for each read |
| `workloadaccesspolicies/default` | GET, PUT, PATCH and DELETE. POST the singleton through the policy collection. Require policy management permission for mutations |

Use Kubernetes Status responses. Return Forbidden for insufficient authorization or scope, Conflict for stale preconditions and contended allowance, Invalid for schema or transition inputs outside policy, and ServiceUnavailable when current access or recording readiness cannot be verified. Prevent ordinary object deletion from bypassing terminal lifecycle or retention.

Approval operations are separately grantable from requester operations. Built-in namespace admin receives request and policy management and namespace approval. Built-in view receives history and recording reads. Namespace-scoped grants cannot satisfy cluster approval. Request creation, read and watch authorize each namespace. Requester-only authorization covers the caller's own objects and resists field selector changes, pagination and watch reconnects.

## Streams and CLI

Pod exec, attach and port-forward retain the existing command and wire protocols. Direct authentication uses the caller's Kubernetes identity. A console supplies the request-scoped bearer credential on those same endpoints. Use the diagnostic Pod returned by request status for approved node exec or attach. Record actual target identity and approver in both modes.

With `KUBECTL_ACCESS=1`, use `kubectl -n NS access` with these proposed commands:

- `request -f FILE`, `list`, `describe NAME`, `watch [NAME]`
- `approve NAME`, `deny NAME`, `revoke NAME`, `complete NAME`
- `credential NAME` for terminal service handoff
- `replay NAME --session UID` for original-timing playback or a forwarding summary

## Operator interfaces

Enable `WorkloadAccess` and the API version and supply identical operator-managed enrollment settings on all apiservers. Configure trusted human identity group, retention and optional authenticated HTTPS notification endpoint. Use Kubernetes Events tied to request UID for filing, approval, denial, update, revocation and escalation. Hook payloads carry stable transition IDs, namespaced request reference and event kind. Update events include field-level scope and duration diffs. Retry idempotently by transition ID. Publish bounded-cardinality request outcomes, approval latency, active session gauge and captured byte count. Include request/session IDs and approver on metadata-level audit annotations and start/end records. Do not log bearer values or recording contents.
