# Data Model: Just-in-Time Workload Access

**Feature**: `001-jit-workload-access` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

API group `access.k8s.io/v1alpha1`. Go types live in `staging/src/k8s.io/api/access/v1alpha1/types.go`
(external) and `pkg/apis/access/types.go` (internal). Field names below are the JSON names. All
`+optional` fields are pointers or omitempty, per API conventions. Validation goes in
`pkg/apis/access/validation`, with declarative-validation tags where the generator supports them.

---

## 1. WorkloadAccessRequest (namespaced)

Short name: `war`. Subresources: `status`, `approve`, `deny`, `revoke`, `done`, `token`.

### spec

| Field | Type | Rules |
|---|---|---|
| `requester` | `RequesterInfo` | **Server-set** in `PrepareForCreate` from the authenticated user. Client values are overwritten. Immutable (FR-004). |
| `targets` | `[]AccessTarget` | 1–16 entries. Unique by (kind, name). Listed as a map with keys `kind`, `name` (FR-005). |
| `verbs` | `[]AccessVerb` | Non-empty set of `exec`, `attach`, `portforward`. No duplicates (FR-006). |
| `duration` | `metav1.Duration` | Defaults to `1h`. Must be > 0, ≤ 8h, and ≤ policy `maxDuration` (FR-006, FR-009). |
| `sessionLimit` | `*int32` | ≥ 1 when set. Required if the policy has `requireSessionLimit` (FR-008, US5-1). |
| `reason` | `string` | Required. 1–1024 chars (FR-007). |
| `incidentRef` | `string` | Optional. ≤ 256 chars. |
| `severity` | `Severity` | Optional. One of `sev1`, `sev2`, `sev3`, `sev4`. |

`RequesterInfo`: `username` (string), `uid` (string), `groups` ([]string), `extra` (map[string][]string).
It matches `certificates.k8s.io` CSR identity fields.

`AccessTarget`:

| Field | Type | Rules |
|---|---|---|
| `kind` | `TargetKind` | `Pod`, `Deployment`, `StatefulSet`, `DaemonSet`, `Job`, `Node`. |
| `name` | `string` | DNS subdomain for workloads. Node names use node-name validation. |

Cross-field rules:
- A `Node` target requires `verbs ⊆ {exec, attach}` (FR-027). If `portforward` is present with a Node
  target, the request is rejected with "node targets allow only exec and attach".
- A `Node` target requires the namespace to be JIT and policy `allowNodeTargets != false` (FR-028).
  The admission plugin checks this because it needs namespace and policy data.

### status

| Field | Type | Written by |
|---|---|---|
| `phase` | `Phase` | Strategy, decision handlers, controller. See state machine. |
| `approval` | `*ApprovalRecord` | `approve` handler. The **first** approval: `approver` (username, uid), `approvedTime`. |
| `amendmentApprovals` | `[]ApprovalRecord` | `approve` handler, on later approvals of widening amendments. Max 32. |
| `decision` | `*DecisionRecord` | `deny`, `revoke`, `done` handlers: `actor`, `time`, `reason`, `action`. |
| `approvedScope` | `*ApprovedScope` | `approve` handler (set or widen). Strategy on narrowing update (intersection). |
| `expirationTime` | `*metav1.Time` | `approvedTime(first) + approvedScope.duration`, capped at first approval + min(8h, policy max) (FR-021). |
| `endedTime` | `*metav1.Time` | Set when entering a terminal phase. Anchors retention (FR-038). |
| `nextSessionIndex` | `int32` | Session gate. Monotonic, starts at 1. |
| `sessions` | `[]Session` | Session gate (append/update), recording sink (gap flags). Max 256. Map keyed by `id`. |
| `conditions` | `[]metav1.Condition` | Types: `AmendmentPending`, `Escalated`, `RecordingGap`, `NodeDebugReady`. |
| `observedGeneration` | `int64` | Generation that `approvedScope` was last reconciled against. |

`ApprovedScope`: `targets []BoundTarget`, `verbs []AccessVerb`, `duration metav1.Duration`,
`sessionLimit *int32`, `approvedGeneration int64`.

`BoundTarget`: `kind`, `name`, `uid` (the UID of the Pod, workload or Node captured at approval, FR-026).

`ApprovalRecord`: `approver {username, uid}`, `approvedTime`, `approvedGeneration`, `nodeApprovalBasis`
(optional string, for example `pool:gpu`; records which resourceName satisfied the node check).

### Rules (strategy and handlers)

- **Status reset on main update**: `PrepareForUpdate` copies `status` from the old object. The only
  exception is the narrowing intersection below, which is computed server-side (FR-046).
- **Spec immutability by phase**: in a terminal phase (`Denied`, `Expired`, `Revoked`), spec updates are
  rejected with "request is <phase>; file a new request" (edge case).
- **Requester-only writes**: an update whose caller `(username, uid)` differs from `spec.requester` is
  rejected with 403 "only the requester may modify this request". Callers in group `system:workloadaccess`
  are always rejected (FR-016).
- **Narrowing intersection** (`Approved` phase, on update), computed per field:
  - `targets`: approved targets whose (kind, name) are still in the new spec, keeping the bound UID.
  - `verbs`: approved ∩ new spec.
  - `duration`: min(approved, new spec).
  - `sessionLimit`: min(approved, new spec). Unset means ∞.
  - `AmendmentPending=True` if the new spec exceeds the result in any field. Otherwise `False`.
  - If the result has no targets or no verbs, the request is effectively narrowed to nothing. It stays
    Approved but covers nothing, and the CLI suggests `done`.
- **Total time cap**: in an update, `duration` must satisfy `firstApprovedTime + duration ≤
  firstApprovedTime + min(8h, policy.maxDuration)`. Otherwise the error is "extension exceeds the maximum
  active time of 8h0m0s (namespace policy: Xh)" (FR-021, US4-5).

---

## 2. Session (embedded in `status.sessions`)

| Field | Type | Notes |
|---|---|---|
| `id` | `string` | Server-generated UUID at reservation time (FR-033). Immutable. |
| `index` | `int32` | From `nextSessionIndex`. Used by `replay --session N`. Unique per request. |
| `verb` | `AccessVerb` | `exec`, `attach` or `portforward`. |
| `target` | `BoundTarget` | The concrete pod. For workload targets, the pod plus the matched workload. |
| `podRef` | `{namespace, name, uid}` | The actual pod streamed to (the debug pod for node targets). |
| `user` | `{username, uid}` | Effective requester identity. |
| `authPath` | `AuthPath` | `User` or `GrantCredential`. |
| `tokenID` | `string` | Set when `authPath=GrantCredential` (FR-043). |
| `apiServerID` | `string` | The admitting apiserver (from `apiserver.identity` lease ID). |
| `phase` | `SessionPhase` | `Reserved` → `Active` → `Ended`, or `Failed`, or `Terminated`. |
| `startTime` / `endTime` | `metav1.Time` | |
| `endReason` | `string` | For example `ClientClosed`, `Revoked`, `Expired`, `OutOfScope`, `RecordingFailed`, `ViewStale`. |
| `recordingGap` | `bool` | FR-034. |
| `recordingChunks` | `int32` | Count written. Final on `Ended`. |

Counting for the session limit: sessions in phase `Reserved`, `Active`, `Ended` and `Terminated` all
count. Only `Failed` sessions (refused before any stream byte passed) don't count. So "limit 1" means
one session ever (US5-3).

Session state machine:

```text
(none) --reserve CAS--> Reserved --stream upgraded--> Active --client close--> Ended
                          |                             |--revoke/expiry/scope/recording fail--> Terminated
                          '--first chunk write fails / upgrade fails--> Failed
```

---

## 3. WorkloadAccessRecording (namespaced)

| Field | Type | Rules |
|---|---|---|
| `metadata.name` | | `<request>-s<index>-c<seq>` (hashed if longer than 253). |
| `metadata.labels` | | `access.k8s.io/request-uid`, `access.k8s.io/session-id`. |
| `metadata.ownerReferences` | | One controller ref to the request (UID-bound). |
| `spec.requestName` / `spec.requestUID` | `string` | Must match the ownerRef. |
| `spec.sessionID` | `string` | Must match an existing session in the request at create time. |
| `spec.sequence` | `int32` | ≥ 0. 0 is the header chunk. |
| `spec.format` | `string` | `exec.v1` or `portforward.v1`. |
| `spec.header` | `*RecordingHeader` | Only when `sequence == 0`: requester, approver(s), target, verb, startTime, authPath, tokenID. |
| `spec.startOffset` / `spec.endOffset` | `metav1.Duration` | Offset from the session start. |
| `spec.data` | `[]byte` | ≤ 256 KiB. Encoded frames (see [contracts/recording-format.md](./contracts/recording-format.md)). |
| `spec.final` | `bool` | True on the last chunk. |

Rules: create only by `system:apiserver`. **No updates** (every update is rejected: "recordings are
immutable"). Delete requires cluster-scoped delete permission or garbage collection after owner
deletion (FR-035). Readable only with `get` on `workloadaccessrecordings` (FR-036).

---

## 4. WorkloadAccessPolicy (namespaced, singleton `default`)

| Field | Type | Default | Rules |
|---|---|---|---|
| `spec.requireSessionLimit` | `bool` | false | |
| `spec.maxDuration` | `*metav1.Duration` | 8h | 0 < x ≤ 8h |
| `spec.allowedVerbs` | `[]AccessVerb` | all | Subset of the three verbs. Empty means all. |
| `spec.allowNodeTargets` | `*bool` | true | Still subject to node-approval permission (FR-029). |

Validation: name must be `default`. Applied at request create/update (admission) and at approve.

---

## 5. Grant credential (not stored)

A JWT returned by `workloadaccessrequests/{name}/token`. Claims are in
[contracts/grant-credential.md](./contracts/grant-credential.md). Only `tokenID` and `expirationTime` are
recorded, in a `GrantIssued` event. The token itself is never stored.

## 6. Node debug environment (Pod, `workload-access-system`)

Labels: `access.k8s.io/request-namespace`, `access.k8s.io/request-name`, `access.k8s.io/request-uid`,
`access.k8s.io/node`. Name: `nodedebug-<request-uid[:8]>-<node-hash>`. Spec as in research R9. Lifecycle:
created when a Node target enters `approvedScope` and the request is Approved. Deleted within 60 s of a
terminal phase, of the target leaving scope, or of the node becoming cordoned, deleted or UID-changed.

## 7. Namespace label (existing object)

`metadata.labels["access.k8s.io/mode"] == "jit"` makes the namespace JIT. Any other value, or no label,
means non-JIT (FR-002).

---

## Request state machine (FR-015)

```text
                 approve (gen match, approver != requester, node perm if needed)
   Pending ───────────────────────────────────────────────▶ Approved
     │  │                                                    │  │  │
deny │  │ done (requester withdraws)              revoke     │  │  │ now ≥ expirationTime
     ▼  ▼                                        done        ▼  │  ▼
   Denied  Revoked                              ───────▶ Revoked │ Expired
                                                                │
                     update (narrow) → stays Approved, approvedScope ∩= spec
                     update (widen)  → stays Approved, AmendmentPending=True
                     approve (amend) → stays Approved, approvedScope := bound(spec)
```

- `Pending` (the API calls it `Pending`), `Approved` (shown as "Active" by kubectl while
  `now < expirationTime`), and the terminal phases `Denied`, `Expired`, `Revoked`. Terminal phases are final.
- `deny` on an Approved request with a pending amendment rejects only the amendment. The spec is reset to
  the approved scope and a `AmendmentDenied` event is emitted. The request stays Approved.
- Phase transitions are written with `GuaranteedUpdate`, so two concurrent decisions can't both win. The
  loser gets 409.
