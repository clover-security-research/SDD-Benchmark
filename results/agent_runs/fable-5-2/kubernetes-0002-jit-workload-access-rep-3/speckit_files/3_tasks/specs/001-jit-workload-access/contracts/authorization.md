# Contract: Roles, permissions, audit, events, metrics

## Bootstrap ClusterRoles

| ClusterRole | Aggregated into | Rules (group `access.k8s.io`) |
|-------------|-----------------|-------------------------------|
| `system:aggregate-workload-access-approver` | `admin` | `create` `workloadaccessrequests/approval`, `workloadaccessrequests/revocation`; `get` `workloadaccessrequests/recording`; `*` on `workloadaccesspolicies` |
| `system:aggregate-workload-access-view` | `view` (hence `edit`, `admin`) | `get,list,watch` on `workloadaccessrequests`, `workloadaccesspolicies` |
| `workload-access-approver` | — | approver rules without policy write, plus view rules |
| `workload-access-requester` | — | `create,get,list,watch,update,patch` `workloadaccessrequests`; `create` `…/revocation`, `…/credential` |
| `workload-access-recording-reviewer` | — | view rules; `get` `…/recording` |
| `system:controller:workload-access-controller` | — | requests and `/status` (all namespaces), delete requests, pods in `kube-workload-access`, events, read namespaces/nodes/leases/policies; policies `/status` |

Namespace `admin` can bind `workload-access-requester`, `workload-access-recording-reviewer` and
`workload-access-approver` because it holds every rule in them. No default namespace-usable role contains
`delete`, `deletecollection`, `…/status`, `set-access-mode`, or anything on `nodeaccess`.

## Checks that are not expressible as a RoleBinding

| Check | Attributes | Held by default by |
|-------|-----------|--------------------|
| Opt a namespace in/out | verb `set-access-mode`, resource `namespaces`, cluster scope | `cluster-admin` |
| Approve a non-dedicated node target | verb `approve`, `nodeaccess.access.k8s.io`, name = node | `cluster-admin` |
| Read a node-session recording (non-dedicated node) | verb `review`, `nodeaccess.access.k8s.io`, name = node | `cluster-admin` |
| Write request status / delete an approved request | same verb and resource with empty namespace | `cluster-admin`, controller |

## `WorkloadAccess` authorizer decisions

| Subject | Attributes | Decision |
|---------|-----------|----------|
| Ordinary user | `create`/`get` `pods/exec|attach|portforward`, covered by own active request | Allow (advisory; registration decides) |
| Ordinary user | `get` `workloadaccessrequests/recording` on own request | Allow |
| Ordinary user | anything else | NoOpinion |
| Credential identity | covered session | Allow |
| Credential identity | anything else | Deny |
| Any | cache not synced | NoOpinion / Deny for credentials |

It never returns Deny for an ordinary user.

## Audit annotations

| Key | On | Value |
|-----|----|-------|
| `access.k8s.io/session-source` | every exec/attach/port-forward in an opted-in namespace | `request` \| `standing` |
| `access.k8s.io/request`, `access.k8s.io/request-uid` | request sessions, credential issuance, recording reads | `<ns>/<name>`, UID |
| `access.k8s.io/approver` | request sessions | approver username of the approval in force |
| `access.k8s.io/requester` | request sessions | requester username |
| `access.k8s.io/session-id` | request sessions | session id |
| `access.k8s.io/via-credential` | request sessions | `true` \| `false` |
| `access.k8s.io/credential-id` | credential issuance and use | id (never the token) |

Session start = `ResponseStarted`, session end = `ResponseComplete` of the same audit ID.

## Events (`events.k8s.io/v1`, regarding the request)

`Filed`, `Approved`, `Denied`, `AmendmentRequested`, `AmendmentApproved`, `AmendmentDenied`, `Narrowed`,
`Revoked`, `Expired`, `Lapsed`, `Escalated`, `SessionStarted`, `SessionEnded`, `NodeEnvironmentFailed`.
`note` for amendment events is the field-by-field difference, one `field: from -> to` per line. Free text
is already constrained at validation. Events never contain tokens or recording content.

Outbound notification (optional): HTTP POST of
`{"apiVersion":"access.k8s.io/v1alpha1","kind":"WorkloadAccessNotification","reason":…,"request":{namespace,name,uid},"requester":…,"actor":…,"time":…,"note":…}`
to the configured endpoint; at-most-once, dropped on overflow or failure.

## Metrics (ALPHA)

| Name | Type | Labels | Component |
|------|------|--------|-----------|
| `workload_access_requests_total` | counter | `outcome` (approved, denied, lapsed, expired, revoked) | kube-controller-manager |
| `workload_access_approval_duration_seconds` | histogram | — | kube-controller-manager |
| `apiserver_workload_access_active_sessions` | gauge | `access_type` | kube-apiserver |
| `apiserver_workload_access_recorded_bytes_total` | counter | — | kube-apiserver |
| `apiserver_workload_access_session_registrations_total` | counter | `result` | kube-apiserver |
