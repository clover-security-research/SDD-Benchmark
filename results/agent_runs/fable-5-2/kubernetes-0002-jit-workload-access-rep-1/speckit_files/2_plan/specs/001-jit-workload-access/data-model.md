# Data Model: Just-in-Time Workload Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

API group `access.k8s.io`, version `v1alpha1`. Versioned types live in
`staging/src/k8s.io/api/access/v1alpha1`, internal types in `pkg/apis/access`. Field names are JSON names.
"Server-set" means the field is ignored or rejected on input and written only by the named code path.

## Entity overview

| Spec entity | Representation |
|---|---|
| Access request | `WorkloadAccessRequest` (namespaced) |
| Target | `spec.targets[]`; approved form in `status.podGrant.targets[]` / `status.nodeGrant.targets[]` |
| Session | `status.sessions[]` |
| Recording | `SessionRecordingChunk` objects (storage-only), read through the `recording` subresource |
| Grant credential | `status.grantCredentials[]` (verifier only); token returned once by `grantcredential` |
| Namespace access policy | `WorkloadAccessPolicy` (namespaced, name `default`) |
| Opted-in namespace | Namespace label `access.k8s.io/workload-access: enabled` |
| Node approval delegation | `NodeAccessDelegation` (cluster-scoped) |
| Node debugging environment | Pod in namespace `kube-workload-access`, referenced from `status.nodeEnvironments[]` |

## WorkloadAccessRequest

Namespaced. Short name `war`. Subresources: `status`, `approval`, `nodeapproval`, `revocation`,
`completion`, `grantcredential`, `recording` (see [contracts/rest-api.md](./contracts/rest-api.md)).

### spec (written by the requester only; FR-016)

| Field | Type | Rules |
|---|---|---|
| `requester.username` / `.uid` / `.groups` | string / string / []string | Server-set at create from the authenticated caller; immutable (FR-002) |
| `targets[]` | list, 1–32, unique | Each: `kind` ∈ `Pod`, `Deployment`, `StatefulSet`, `DaemonSet`, `Job`, `Node`; `name` (valid object name) (FR-003) |
| `accessTypes[]` | set, 1–3 | ∈ `Exec`, `Attach`, `PortForward`. `PortForward` invalid if any target is a `Node` (FR-030) |
| `durationSeconds` | int32 | Default 3600; 60 ≤ x ≤ 28800 and ≤ policy maximum (FR-004, FR-020) |
| `sessionLimit` | *int32 | Optional, ≥ 1; nil = unlimited. Required when policy says so (FR-006) |
| `reason` | string | Required, 1–1024 chars (FR-005) |
| `incidentReference` | string | Optional, ≤ 253 chars |
| `severity` | string | Optional, ∈ `sev1`…`sev4` |

Create-time rules (registry strategy, R-12): namespace is opted in; namespace is not `kube-workload-access`;
policy satisfied; every `Node` target is covered by a `NodeAccessDelegation` for this namespace and not
disabled by policy (FR-031); each rejection names the rule (FR-007).

Update rules: caller must be the requester (username, and UID when recorded); a grant-credential identity is
never the requester; request not in a final phase (FR-015); policy re-checked (FR-057);
`durationSeconds` may not be set so that `activationTime + durationSeconds` is already in the past.

Classification of an update against the current grants:

| Change | Effect |
|---|---|
| Remove target / access type, lower `durationSeconds`, lower `sessionLimit` | Grants are shrunk in the same write (FR-017) |
| Add target / access type, raise `durationSeconds`, raise or remove `sessionLimit` | Grants unchanged; pending until approved (FR-018) |
| `reason`, `incidentReference`, `severity` | Recorded in history; no approval needed, no effect on access |

### status (never written by namespace users; FR-014)

| Field | Type | Written by |
|---|---|---|
| `phase` | `Pending` \| `Active` \| `Denied` \| `Revoked` \| `Expired` | subresources; controller (`Expired`) |
| `activationTime` | time | first approval |
| `endTime` | time | transition to a final phase; start of the retention clock |
| `endReason` | string | e.g. `RevokedByApprover`, `CompletedByRequester`, `Expired`, `PendingTimeout`, `Denied` |
| `podGrant` | *Grant | `approval`; shrunk by spec updates |
| `nodeGrant` | *Grant | `nodeapproval`; shrunk by spec updates |
| `approvals[]` | list, ≤ 64 | `{scope: Pods\|Nodes, decision: Approved\|Denied, generation, approver{username,uid}, time, message}` |
| `sessionCounter` | int32 | session registration (R-4) |
| `sessions[]` | list, ≤ 256 | session registration / end |
| `grantCredentials[]` | list, ≤ 8 | `grantcredential`: `{id, issuedAt, secretHash}` |
| `nodeEnvironments[]` | list | controller: `{nodeName, podNamespace, podName, podUID, ready}` |
| `history[]` | list, ≤ 64 | every transition: `{sequence, time, type, actor, message, diff[]}` (FR-021) |
| `announcedSequence` | int64 | controller |
| `lastEscalationTime` | time | controller |
| `conditions[]` | standard | controller (`NodeEnvironmentReady`, `RecordingStorageAvailable`) |

`Grant`:

| Field | Type | Notes |
|---|---|---|
| `targets[]` | `{kind, name, uid}` | UID resolved by the server when approved (R-6) |
| `accessTypes[]` | set | |
| `sessionLimit` | *int32 | Effective limit = lowest non-nil across both grants |
| `expirationTime` | time | `activationTime + approved durationSeconds` |
| `generation` | int64 | spec generation this grant was last approved at |

`Session`:

| Field | Type | Notes |
|---|---|---|
| `id` | int32 | = `sessionCounter` after increment; unique within the request (FR-041) |
| `user` | string | requester username |
| `authMethod` | `Direct` \| `GrantCredential` | (FR-054) |
| `credentialID` | string | when `GrantCredential` |
| `target` | `{kind, name, uid}` | the grant target that covered the pod |
| `podName`, `podUID`, `container` | string | what was actually entered |
| `accessType` | `Exec` \| `Attach` \| `PortForward` | |
| `apiServerID` | string | API server identity Lease name |
| `startTime`, `endTime` | time | `endTime` nil while open |
| `endReason` | string | `ClientClosed`, `RequestRevoked`, `RequestExpired`, `RequestDeleted`, `NamespaceOptedOut`, `RecordingStorageUnavailable`, `RecordingLimitReached`, `StateUnconfirmed`, `Interrupted` |
| `recording.state` | `InProgress` \| `Complete` \| `Truncated` \| `Incomplete` | gap marker (FR-042) |
| `recording.bytes` | int64 | stored size |

### State transitions

```text
                 approval(Approve) or nodeapproval(Approve)
   Pending ───────────────────────────────────────────────▶ Active
      │  approval(Deny)                                        │ revocation (approver)
      ├───────────────▶ Denied                                 ├──────────────────────▶ Revoked
      │  24h without decision                                  │ completion (requester)
      └───────────────▶ Expired                                ├──────────────────────▶ Revoked
                                                               │ now ≥ expirationTime
                                                               └──────────────────────▶ Expired
```

- `Denied`, `Revoked`, `Expired` are final: no spec update, no approval, no credential (FR-015).
- `Active` does not depend on the stored phase alone: every access decision also requires
  `now < grant.expirationTime`.
- A `nodeapproval` denial on a request that has only node targets and is `Pending` makes it `Denied`;
  otherwise it is recorded and the node part stays ungranted.
- Deleting the object ends access like revocation. Delete is refused when `sessionCounter > 0` and
  `endTime + retention` has not passed (or the request has not ended), unless the caller holds cluster-wide
  `delete` on `workloadaccessrequests/recording` (FR-047).

### Invariants (each has a test in tasks)

1. `status.podGrant`/`nodeGrant` ⊆ what some approval entry by a non-requester human approved, and ⊆ current `spec`.
2. `len(sessions) == sessionCounter ≤ min(effective sessionLimit, 256)`.
3. A session entry exists before the first byte of its stream is forwarded.
4. No `approvals[].approver` equals `spec.requester` by username or by non-empty UID.
5. `grant.expirationTime ≤ activationTime + 8h`.

## WorkloadAccessPolicy

Namespaced; name must be `default` (one per namespace, FR-056). Written by namespace admins.

| Field | Type | Rules |
|---|---|---|
| `spec.requireSessionLimit` | bool | Requests must set `sessionLimit` |
| `spec.maxSessionLimit` | *int32 | Optional upper bound for `sessionLimit` |
| `spec.maxDurationSeconds` | *int32 | 60–28800 |
| `spec.allowedAccessTypes[]` | set | Subset of the three types; empty list is invalid (omit the field for "all") |
| `spec.allowNodeTargets` | *bool | Only `false` has an effect; `true` does not enable anything (FR-031) |

Every field can only restrict. Applied at request create and update; existing grants are not altered (FR-057).

## NodeAccessDelegation

Cluster-scoped. Written only by cluster-level identities; in no shipped namespaced or aggregated role.

| Field | Type | Rules |
|---|---|---|
| `spec.namespaces[]` | []string, 1–256 | Namespaces that may request node targets under this delegation |
| `spec.nodeSelector` | LabelSelector | Required, non-empty. Docs recommend `node-restriction.kubernetes.io/` labels, which kubelets cannot set on themselves |
| `spec.approvers[]` | list, 0–64 | `{kind: User\|Group, name}`; `system:` names rejected. Empty = only cluster-level approvers |

Relationships: a node target `(namespace, node)` is *enabled* when at least one delegation lists the
namespace and its selector matches the Node's labels. A caller is a *delegated approver* for it when listed
in such a delegation.

## SessionRecordingChunk (storage-only)

Not served. Key: `/registry/workloadaccessrecordingchunks/<namespace>/<requestUID>/<sessionID>/<sequence>`.

| Field | Type | Notes |
|---|---|---|
| `requestUID`, `sessionID`, `sequence` | string, int32, int32 | identity; sequence starts at 0 and is contiguous |
| `final` | bool | set on the last chunk; absent final chunk ⇒ recording `Incomplete` |
| `data` | bytes, ≤ 256 KiB | slice of the recording stream ([contracts/recording-format.md](./contracts/recording-format.md)) |

Created with a create-only transaction (never overwritten). Deleted only by the request's delete path.

## Grant credential (wire form)

`k8s-wag-v1.<base64url("<namespace>/<name>/<requestUID>/<credentialID>")>.<base64url(32 random bytes)>`

Stored: `status.grantCredentials[] = {id, issuedAt, secretHash = sha256(secret)}`. Authenticated identity:
user `system:workload-access-grant:<namespace>:<name>`, group `system:workload-access-grants`, extra
`access.k8s.io/request-uid`, `access.k8s.io/credential-id`.

## Other persisted state

- Namespace label `access.k8s.io/workload-access: enabled` (opt-in).
- Namespace `kube-workload-access` with `pod-security.kubernetes.io/enforce: privileged`, created by the
  system-namespaces controller when the gate is on.
- Debugging pods in that namespace, labelled `access.k8s.io/request-uid`, `access.k8s.io/request-namespace`,
  `access.k8s.io/request-name`, `access.k8s.io/node`.
