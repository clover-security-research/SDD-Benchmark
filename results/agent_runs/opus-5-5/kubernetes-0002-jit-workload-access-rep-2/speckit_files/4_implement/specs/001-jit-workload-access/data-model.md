# Data Model: Just-in-Time Workload Access

**Feature**: `001-jit-workload-access` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

API group `workloadaccess.k8s.io/v1alpha1`. Internal types go in `pkg/apis/workloadaccess`. Versioned types go in `staging/src/k8s.io/api/workloadaccess/v1alpha1`. Field names follow Kubernetes API conventions. The wire shapes are in [contracts/api-types.md](./contracts/api-types.md).

Labels and annotations owned by the feature:

| Key | On | Writer | Meaning |
|-----|----|--------|---------|
| `workloadaccess.k8s.io/mode: jit` | Namespace | cluster operator | Namespace is in JIT mode (FR-002) |
| `workloadaccess.k8s.io/controller-uid` | Pod, ReplicaSet | `WorkloadAccess` admission plugin only | UID of the workload that really created this object (FR-023, research R9) |
| `workloadaccess.k8s.io/request-uid` | Recording, node-debug Pod | kube-apiserver / controller | Links an object back to its request |
| `workloadaccess.k8s.io/session` | Recording | kube-apiserver | Session number (zero-padded) |

---

## 1. WorkloadAccessRequest (namespaced)

The request is also the grant once it is approved. Subresources: `status`, `approval`, `revocation`, `credential`.

### spec (proposed scope plus request metadata)

| Field | Type | Rules |
|-------|------|-------|
| `requester` | `RequesterIdentity{username, uid, groups[], extra{}}` | Set by the server from the authenticated user on create. Client values are overwritten. Immutable (FR-004). |
| `targets` | `[]Target` | 1 to 16 entries. Unique by (kind, name) (FR-005). |
| `targets[].kind` | enum `Pod \| Deployment \| StatefulSet \| DaemonSet \| Job \| Node` | Required. Unknown kinds are rejected with the field path (edge case). |
| `targets[].name` | string | Required. DNS subdomain (Pod/workload) or node name. |
| `verbs` | `[]Verb` enum `exec \| attach \| port-forward` | 1 to 3, unique. If any target is a `Node`, `port-forward` is rejected (FR-006). |
| `duration` | `metav1.Duration` | Defaults to `1h`. Must be > 0 and ≤ `8h`, and ≤ the policy `maxDuration` (FR-007, FR-044). |
| `maxSessions` | `*int32` | Optional. nil means unlimited. If set, ≥ 1. Required when the policy has `requireSessionLimit` (FR-009). |
| `reason` | string | Required. 1 to 1024 characters (FR-008). |
| `incidentRef` | string | Optional, ≤ 256 characters. |
| `severity` | enum `sev1 \| sev2 \| sev3 \| sev4` | Optional. |

**Who may change spec**: only the user whose username **and** UID match `spec.requester` (FR-016). Any other caller, including namespace admins, gets `403 Forbidden: only the requester (<username>) may change a workload access request; approvers may approve, deny or revoke it`. Metadata-only updates are open to anyone with `update`.

### status (system-managed; written only by kube-apiserver internals, the `approval`/`revocation`/`credential` subresources and the controller)

| Field | Type | Notes |
|-------|------|-------|
| `phase` | enum `Pending \| Active \| Denied \| Expired \| Revoked` | See the state machine below. |
| `approvedScope` | `Scope{targets, verbs, duration, maxSessions}` | Snapshot set by approval. It shrinks when the requester narrows spec and only grows through `approval` (research R11). |
| `approval` | `ApprovalRecord{approver{username,uid}, approvedAt, lastApprover{username,uid}, lastApprovedAt, approvedGeneration}` | `approvedAt` is set once, on the first approval (FR-012). |
| `expiresAt` | `metav1.Time` | = `approval.approvedAt + effective duration`. Recomputed when duration narrows or an extension is approved. Never later than `approvedAt + min(8h, policy.maxDuration)` (FR-020). |
| `denial` | `DecisionRecord{actor{username,uid}, time, message}` | Set on Deny. |
| `revocation` | `DecisionRecord{actor, time, message, done bool}` | `done=true` when the requester revoked their own request (FR-021). |
| `endTime` | `*metav1.Time` | Set when the request reaches a terminal phase. |
| `sessionCount` | int32 | Number of sessions admitted so far. Monotonic. Authoritative for `maxSessions` (FR-024). |
| `sessions` | `[]SessionRecord` | Append-only. The 100 most recent are kept. Older ones survive in the recordings and the audit log. |
| `credentials` | `[]IssuedCredential{id, tokenSHA256, issuedAt, expiresAt}` | At most 16. The plaintext token is never stored (research R10). |
| `nodeEnvironments` | `[]NodeEnvironment{nodeName, podName, podUID, ready bool}` | Written only by the controller (research R13). |
| `history` | `[]ChangeRecord{generation, time, actor{username,uid}, type, diff[]string}` | Keeps the 32 most recent entries. `type` is one of `Filed, ScopeNarrowed, ScopeChangeRequested, Approved, ExpansionApproved, Denied, Revoked, Done, Escalated, Expired`. |
| `observedHistoryIndex` | int64 | Controller bookkeeping for exactly-once events. |
| `conditions` | `[]metav1.Condition` | `Escalated`, `NodeEnvironmentReady`, `ExpansionPending`. |

**SessionRecord**: `number int32` (1-based, unique per request; FR-033), `user string` (always the requester's username), `credentialID string` (empty if the session didn't use a credential), `verb`, `target{namespace, pod, container, ports[]}`, `startTime`, `endTime` (set once, best effort), `apiServerID`, `recordingPrefix` (= `<requestUID>-s<NNNNN>`).

### Derived values (computed at the point of use, never stored as authority)

- **Effective scope** = `spec ∩ status.approvedScope`. Targets and verbs are intersected, `duration` is the minimum, and `maxSessions` is the minimum, with nil meaning unlimited.
- **Usable** ⇔ `phase == Active` ∧ `now < expiresAt` ∧ namespace has `workloadaccess.k8s.io/mode=jit` (the system namespace `kube-workload-access` always counts as JIT, for node targets).
- **Covers(pod, verb)** ⇔ `verb ∈ effective.verbs` and one of the following holds:
  - a `Pod` target has `name == pod.name`
  - a workload target matches the `controller-uid` chain (research R9)
  - a `Node` target's `status.nodeEnvironments[].podUID == pod.uid`, with `verb ∈ {exec, attach}`
- **Expansion pending** ⇔ `spec` ⊄ `approvedScope`: any target or verb not approved, `duration` greater than approved, or `maxSessions` raised or removed.

### Validation summary (create and update)

- Every rule in the spec table above, with field paths in errors (`spec.targets[2].kind: Unsupported value: "CronJob": supported values: ...`).
- `spec.requester` cannot change. `status` cannot change through the main resource, except the narrowing propagation (research R11).
- Updates to a request in a terminal phase are rejected: `request is Revoked; terminal requests cannot be changed`.

### State machine

```text
            create
              │
              ▼
          ┌────────┐  approve (≠ requester, authz, policy)  ┌────────┐
          │Pending │ ─────────────────────────────────────▶ │ Active │
          └────────┘                                        └────────┘
           │   │  │                                           │   │  │
     deny  │   │  │ 24h, no decision        now ≥ expiresAt   │   │  │ narrow spec (stays Active)
           ▼   │  ▼                                           ▼   │  │ expand spec → ExpansionPending
      ┌──────┐ │ ┌───────┐                              ┌───────┐ │  │   → approve → stays Active
      │Denied│ │ │Expired│ ◀────────────────────────────│       │ │  │
      └──────┘ │ └───────┘                              └───────┘ │
               │ revoke/done                       revoke / done  │
               ▼                                                  ▼
          ┌───────┐ ◀──────────────────────────────────────────────┘
          │Revoked│
          └───────┘
```

`Denied`, `Expired` and `Revoked` are terminal (FR-014). Deleting a request has the same effect on access as `Revoked` (FR-025), but its recordings stay (FR-037).

---

## 2. Session (not a stored resource)

One `exec`/`attach`/`port-forward` stream admitted under a request. It is held in the `SessionRecord` in request status, in the recording chunks, and in the per-apiserver `SessionTracker` entry (`{requestKey, requestUID, number, verb, target, credentialID, cancel}`).

Lifecycle: **Admitted** (status CAS succeeded and chunk 0 written) → **Streaming** → **Closed** for one of these reasons: `ClientClosed`, `Expired`, `Revoked`, `Narrowed`, `RequestDeleted`, `NamespaceLeftJIT`, `RecordingFailed`, `RecordingSizeLimit`, `StateUnverifiable`. The close reason is written to the final recording chunk and the audit annotation.

---

## 3. WorkloadAccessRecording (namespaced, write-once)

One object per chunk. There is no spec/status split because the object is immutable.

| Field | Type | Rules |
|-------|------|-------|
| `metadata.name` | `<requestUID>-s<NNNNN>-c<NNNNNN>` | Deterministic. Create-only (FR-033). |
| `metadata.labels` | `request-uid`, `session` | Set by the server. |
| `request` | `{name, uid}` | Required. |
| `sessionNumber` | int32 | ≥ 1. |
| `chunkIndex` | int32 | ≥ 0. Chunk 0 carries the header. |
| `final` | bool | True on the last chunk, which also carries `closeReason`. |
| `header` | `*RecordingHeader{requester{username,uid}, approver{username,uid}, credentialID, verb, target{pod, container, ports}, startTime, tty, initialSize}` | Required on chunk 0 and forbidden on later chunks (FR-034). |
| `format` | enum `asciicast-v2+gzip \| portforward-events-v1+gzip` | Required. |
| `data` | bytes | ≤ 1 MiB. |
| `startOffsetMillis` | int64 | Offset of the first event in this chunk from the session start. |
| `requestEndBound` | `metav1.Time` | = original approval + effective max duration. Used for retention (research R7). |
| `closeReason` | string | Only when `final`. |

Rules: create is allowed only for `system:apiserver`. Every update is rejected with `WorkloadAccessRecording objects are immutable`. `ownerReferences` and `finalizers` are forbidden. Delete is governed by RBAC (cluster-admin, retention controller). Retention deletes when `now > requestEndBound + retention` (default 720h) (FR-038).

---

## 4. WorkloadAccessPolicy (namespaced, singleton `default`)

| Field | Type | Rules |
|-------|------|-------|
| `metadata.name` | must be `default` | `metadata.name: Invalid value: "foo": only one policy per namespace, named "default"`. |
| `spec.requireSessionLimit` | bool | Default false. |
| `spec.maxDuration` | `*metav1.Duration` | > 0 and ≤ `8h`. Anything larger fails with `spec.maxDuration: Invalid value: "12h": must not exceed the cluster maximum of 8h` (US4 scenario 5). |
| `spec.allowedVerbs` | `[]Verb` | Optional subset of the three verbs. Empty means all. |
| `spec.allowNodeTargets` | `*bool` | Default true. |

Enforced by the admission plugin on request create, spec update, and `approval` with `Approve` (research R15). Written by the namespace `admin` role (FR-044).

---

## 5. Request Credential (not a stored object; only its hash is stored)

`WorkloadAccessCredential` is the request and response body of `POST .../credential`. See [contracts/api-types.md](./contracts/api-types.md).

- Token format: `k8swac.<b64url(requestUID)>.<b64url(32 random bytes)>`.
- Authenticated identity: `system:workloadaccess:<ns>:<name>`, group `system:workloadaccess-credentials`, plus extra keys (research R10).
- Valid ⇔ the request with that UID exists, a matching `status.credentials[].tokenSHA256` entry exists, `now < credentials[].expiresAt`, and the request is Usable. Coverage is always computed from the live effective scope (FR-041).

---

## 6. Node Debug Environment (a Pod in `kube-workload-access`)

- Name `wa-<requestUID[:8]>-<nodeName-hash>`. Labels `workloadaccess.k8s.io/request-uid`, `workloadaccess.k8s.io/request-namespace`, `workloadaccess.k8s.io/request-name`.
- The spec is equivalent to `kubectl debug node --profile=sysadmin` (research R13). `activeDeadlineSeconds` = remaining request time.
- Linked to the request **only** through `request.status.nodeEnvironments` (system-written).
- Lifecycle: created when the request becomes Active with a node target and the image is configured. Deleted when the request becomes terminal, is deleted, or the node target is narrowed away (FR-030).

---

## 7. JIT Namespace

A `Namespace` labelled `workloadaccess.k8s.io/mode=jit`. No new fields. `kube-workload-access` is implicitly JIT for coverage of node-debug pods.

---

## Relationships

```text
Namespace(jit) 1──* WorkloadAccessRequest 1──* SessionRecord (status)
Namespace      1──0..1 WorkloadAccessPolicy("default")
WorkloadAccessRequest 1──* WorkloadAccessRecording   (by request-uid label; NO ownerReference)
WorkloadAccessRequest 1──* IssuedCredential (status, hash only)
WorkloadAccessRequest 1──* NodeDebugPod in kube-workload-access (via status.nodeEnvironments; NO ownerReference: cross-namespace)
Target(Deployment) ─▶ ReplicaSet[controller-uid=deploy.UID] ─▶ Pod[controller-uid=rs.UID]
Target(StatefulSet|DaemonSet|Job) ─▶ Pod[controller-uid=workload.UID]
```
