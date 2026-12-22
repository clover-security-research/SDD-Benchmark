# Data Model: Just-in-Time Workload Access

API group `access.k8s.io`, version `v1alpha1`. Internal types in `pkg/apis/access/types.go`, external in `staging/src/k8s.io/api/access/v1alpha1/types.go`. Field names below are the external (JSON) names. Rationale for each mechanism is in [research.md](./research.md); the REST surface is in [contracts/api-access-v1alpha1.md](./contracts/api-access-v1alpha1.md).

## Entity overview

```text
Namespace (label access.k8s.io/mode=jit) 1 ── 0..1 WorkloadAccessPolicy ("default")
   │
   └── * WorkloadAccessRequest ──(status.sessions[])── * Session (embedded)
                │                                          │
                │ ownerRef (blockOwnerDeletion)            │ 1..* chunks
                └──────────────────────── * WorkloadAccessRecording
                │
                └─(Node target, approved)── 0..* node debug Pod (in node-debug namespace; labelled, not ownerRef'd — cross-namespace)
Grant credential: JWT referencing request {namespace,name,uid}; not stored.
```

## WorkloadAccessRequest (namespaced)

### `spec` — written by the requester only (after create, only the requester may change it; FR-019)

| Field | Type | Rules |
|-------|------|-------|
| `requester` | `RequesterInfo{username, uid, groups[], extra{}}` | Server-set from the caller on CREATE; any client value overwritten; immutable (FR-006). `groups`/`extra` informational only. |
| `targets` | `[]Target`, 1..16 | Required, unique by (kind,name). |
| `targets[].kind` | enum `Pod`, `Deployment`, `StatefulSet`, `DaemonSet`, `Job`, `Node` | `Node` requires gate `WorkloadAccessNodeTargets` and cluster flag/policy allowing it. |
| `targets[].name` | string | DNS subdomain (Pod/workloads in the request's namespace; Node cluster-scoped). |
| `verbs` | `[]Verb` enum `exec`,`attach`,`portforward` | Non-empty, unique (FR-009). If any Node target: only `exec`,`attach` (FR-034). Must ⊆ effective `allowedVerbs`. |
| `duration` | `metav1.Duration` | Default `1h`; `0 < d ≤ min(8h, ceilings)` (FR-010). |
| `reason` | string | Required, 1..1024 chars (spec decision). |
| `incidentRef` | string | Optional, ≤256. |
| `severity` | enum `sev1`…`sev4` | Optional. |
| `maxSessions` | `*int32` | Optional, ≥1, ≤1000; required if effective `requireMaxSessions` (FR-012). |
| `relinquished` | bool | One-way `false→true`; requester only (FR-025, R-5). |

Name: DNS subdomain, ≤200 characters (leaves room for recording chunk names).

### `status` — written only by the approval subresource, the controller and the in-apiserver session gate/recorder (FR-017)

| Field | Type | Writer | Notes |
|-------|------|--------|-------|
| `conditions` | `[]metav1.Condition` | approval, controller | Types below. |
| `approvals` | `[]ApprovalRecord{decision, username, uid, time, generation, nodeScope bool}` | approval | Append-only history (≤50); first `Approve` defines `firstApprovalTime`. |
| `firstApprovalTime` | `*metav1.Time` | approval | Immutable once set. Anchor for the 8 h cap (FR-024) and credential `exp`. |
| `approvedScope` | `ApprovedScope{targets, verbs, duration, maxSessions}` | approval (copy of spec), controller (normalise ∩ spec) | Never widened except by an approval. |
| `approvedGeneration` | int64 | approval | `metadata.generation` that was approved. |
| `pendingAmendment` | `*AmendmentStatus{diff []FieldChange, observedGeneration, since}` | controller | Present iff spec ⊄ approvedScope while active. |
| `endTime` | `*metav1.Time` | controller | Effective end (computed; informational—authorizer recomputes). |
| `sessionsOpened` | int64 | session gate | Monotonic counter; also next session ID source (FR-027/028). |
| `sessions` | `[]Session`, ≤1000 | session gate / recorder | Visible to `view` (metadata only, FR-047). |
| `recordedBytes` | int64 | recorder | Sum over sessions; namespace cap accounting. |
| `nodeDebugPods` | `[]NodeDebugPodRef{node, namespace, name, uid, phase}` | controller | Node targets only. |
| `lastEscalationTime` | `*metav1.Time` | controller | sev1 escalation cadence. |

### Conditions and state machine

Condition types: `Approved`, `Denied`, `Revoked`, `Expired`, `AmendmentPending`, `NodeDebugReady`. Derived phase (printed column):

```text
            approve (≠requester, right scope, generation match)
 Pending ───────────────────────────────────────────────► Active
   │  deny                                                │  │  │
   ▼                                                      │  │  └─ spec reduced  → stays Active (effective scope shrinks immediately)
 Denied (terminal)                                        │  └──── spec expanded → Active + AmendmentPending
                                                          │            ├ approve-amendment → Active (approvedScope := spec)
   revoke | relinquished=true (reason RequesterDone)      │            └ deny-amendment    → Active (effective scope unchanged)
 Revoked (terminal) ◄─────────────────────────────────────┤
                                                          │ now ≥ effective end
 Expired (terminal)  ◄────────────────────────────────────┘
 Pending ── relinquished=true ──► Revoked (RequesterDone)
```

Terminal states reject every further approval-subresource decision and every spec change (FR-016).

`deny-amendment` leaves the spec as written; `AmendmentPending` becomes `False` with reason `Denied` for that generation, effective scope stays `spec ∩ approvedScope`, and a further spec change starts a new amendment.

### Derived values (helpers in `pkg/apis/access/helpers.go`)

- `EffectiveScope(r)` = `spec ∩ status.approvedScope` (targets ∩, verbs ∩, `min` duration, `min` maxSessions with unset = ∞); empty if `relinquished`.
- `EffectiveEnd(r)` = `firstApprovalTime + min(EffectiveScope.duration, ceilingMaxDuration, 8h)`.
- `IsActive(r, now)` = `Approved` and not terminal and `now < EffectiveEnd`.
- `Covers(r, pod, verb)` — see coverage rules in research R-11.

### Session (embedded in status)

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 | = `sessionsOpened` at reservation; unique within request; never reused. |
| `user` | `{username, uid}` | Caller at session start. |
| `viaCredential` | bool | Opened with a grant credential (`jti` in `credentialID`). |
| `credentialID` | string | Token `jti`, if any. |
| `verb` | enum | exec / attach / portforward. |
| `target` | `{podNamespace, podName, podUID, container, nodeName}` | |
| `ports` | `[]int32` | portforward only. |
| `approvers` | `[]{username, uid}` | Approvers in force at start (FR-045). |
| `startTime`, `endTime` | `metav1.Time` | `endTime` set at close. |
| `endReason` | enum `ClientClosed`, `Revoked`, `Expired`, `ScopeRemoved`, `RecordingFailed`, `RecordingLimit`, `ServerShutdown` | |
| `apiServerID` | string | Identity of the proxying apiserver. |
| `recordedBytes` | int64 | |
| `chunks` | int32 | Number of recording chunks written. |

## WorkloadAccessRecording (namespaced, immutable)

| Field | Type | Rules |
|-------|------|-------|
| `metadata.name` | `<request-name>.s<id>.c<index>` | Deterministic; create-only. |
| `metadata.labels` | `access.k8s.io/request-uid`, `access.k8s.io/session` | For `kubectl access replay` listing. |
| `metadata.ownerReferences` | → request, `blockOwnerDeletion: true` | GC after request deletion. |
| `spec.requestRef` | `{name, uid}` | |
| `spec.sessionID` | int64 | |
| `spec.chunkIndex` | int32 | 0 = header. |
| `spec.header` | `*RecordingHeader{requester, approvers, verb, target, tty, terminalSize, startTime, apiServerID}` | chunk 0 only (FR-045). |
| `spec.events` | `[]RecordingEvent{offsetMicros int64, stream enum, data []byte, port int32, bytesIn int64, bytesOut int64}` | Serialized size ≤256 KiB. `data` only for stdin/stdout/stderr/resize. |
| `spec.final` | bool | Last chunk; carries `endTime`, `endReason`. |

No status. All updates rejected (strategy); create/delete restricted by admission (R-17).

## WorkloadAccessPolicy (namespaced; name must be `default`)

| Field | Type | Default | Rules |
|-------|------|---------|-------|
| `spec.requireMaxSessions` | bool | false | |
| `spec.maxDuration` | `*metav1.Duration` | unset (= ceiling) | `0 < d ≤ 8h` |
| `spec.allowedVerbs` | `[]Verb` | all three | non-empty subset |
| `spec.allowNodeTargets` | `*bool` | true | Still subject to cluster switch and FR-036. |

Effective policy = tighter of this and cluster ceilings (FR-054). Applied at request CREATE and spec UPDATE only (FR-053).

## Cluster-level configuration (not API objects)

See [contracts/operator-config.md](./contracts/operator-config.md): ceilings, recording caps, retention, node-debug namespace/image, notification hook.

## Grant credential (not stored)

JWT claims: `iss`, `aud=["access.k8s.io/workload-access"]`, `sub=system:workloadaccess:<ns>:<name>`, `exp ≤ firstApprovalTime+8h`, `iat`, `nbf`, `jti`, `access.k8s.io: {namespace, name, uid, requester{username, uid}}`. Authenticated identity → see [contracts/grant-credential.md](./contracts/grant-credential.md).

## Pod annotations / labels introduced

| Key | On | Set by | Meaning |
|-----|----|--------|---------|
| `access.k8s.io/mode=jit` (label) | Namespace | cluster operator (guarded, R-18) | JIT namespace. |
| `access.k8s.io/verified-controller` (annotation) | Pod in JIT namespace | admission only | Controller UID that really created the pod (R-11a). |
| `access.k8s.io/request-uid`, `request-namespace`, `request-name`, `node` (labels) | Node debug Pod | controller | Linkage for coverage and cleanup. |

## Validation summary (`pkg/apis/access/validation`)

- Create: rules in tables above; requester ignored from client.
- Update (main): caller must match requester (strategy, R-4 rule) for any spec change; `requester` immutable; no spec change when terminal; `relinquished` one-way; Node-target verb restriction; ceilings/policy via admission.
- Approval: decision valid for current state; `generation == metadata.generation`; terminal states reject all.
- Status: `sessionsOpened` never decreases; `sessions` append-only except `endTime/endReason/recordedBytes/chunks` of existing entries; `firstApprovalTime` immutable once set.
