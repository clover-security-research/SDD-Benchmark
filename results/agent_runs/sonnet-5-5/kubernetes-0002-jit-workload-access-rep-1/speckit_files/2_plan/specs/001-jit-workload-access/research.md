# Research: Just-in-Time Workload Access

No `NEEDS CLARIFICATION` markers remained in Technical Context. The items below are the design decisions the spec left to the plan, each checked against the current tree.

## R1. API group and shape
- **Decision**: New group `access.k8s.io`, version `v1alpha1`. Resources: `workloadaccessrequests` (with subresources `status`, `approval`, `nodeapproval`, `token`), `workloadaccesspolicies`, `workloadaccessrecordings`. All namespaced.
- **Rationale**: `lifecycle.k8s.io` (`EvictionRequest`) is the closest recent precedent: staging types, `pkg/apis`, `pkg/registry/<group>/rest`, provider added in `pkg/controlplane/instance.go`. Recordings are a separate resource so RBAC can separate them from the request (FR-023). `view` gets `get/list/watch` on requests only.
- **Alternatives**: Put the API in `authorization.k8s.io` (rejected: that group is virtual review types, not stored objects). Store recordings as a subresource of the request (rejected: subresource RBAC works, but retention, size and ownership are cleaner as owned objects).

## R2. Where authorization happens
- **Decision**: A new additive authorizer (`ModeWorkloadAccess`) appended after RBAC in `pkg/kubeapiserver/authorizer`. It reads a shared informer-backed state cache. For `create` on `pods/exec`, `pods/attach` and `pods/portforward` (portforward also uses `get` over SPDY upgrade paths) in a labelled namespace, it returns Allow if some active request covers the pod and verb. Otherwise it returns `NoOpinion`, never Deny.
- **Rationale**: The union authorizer already treats `NoOpinion` as "ask next", which gives FR-015 (only add permission) for free. Expiry is checked as `now < status.activeUntil` inside the decision (FR-018, Edge case "controller unavailable").
- **Alternatives**: Controller-managed RoleBindings (rejected: it is the bastion/RoleBinding-bot pattern the feature replaces, and its expiry is not decision-time). A validating webhook (rejected: cannot add permission).

## R3. Session admission and concurrency (FR-017, SC-006)
- **Decision**: The authorizer is read-only and cannot count sessions. Admission lives in the pod subresource `Connect` path (`pkg/registry/core/pod/rest/subresources.go`). It resolves the request that authorized the call, then appends a session entry to `status.sessions` and increments `status.sessionsAdmitted` and `status.nextSessionIndex` in a single status update using `resourceVersion` CAS, retrying on conflict. A conflict-retry that finds `sessionsAdmitted >= maxSessions` refuses the session. If the stream never reaches the "established" state (upgrade or dial failure) the slot is released with a second CAS (`phase=Failed`, `sessionsAdmitted--`).
- **Rationale**: etcd CAS gives linearizable counting across multiple apiservers. The index comes from the same CAS, so concurrent sessions get distinct identities (FR-022). Overlapping requests: the authorizer records the chosen request in request context (audit annotation) and admission uses that exact request, so each session is attributed to exactly one request. Preference order is the most permissive, then the earliest approval.
- **Alternatives**: In-memory counter (rejected: wrong across apiservers and restarts). A lease per slot (rejected: more objects, no benefit over CAS). Counting in the authorizer (rejected: authorizers can be called without the request proceeding, and they are read-only).

## R4. Session closure within 30 s (FR-018, SC-005)
- **Decision**: Each apiserver keeps an in-process session registry (session → cancel func). The registry subscribes to the state cache. On revoke, expire or narrowing that removes the session's target or verb, it cancels the session context. A 5 s ticker re-checks `activeUntil` as a fallback. Narrowing affects new sessions only, per FR-011, so only revoke and expiry cancel open sessions.
- **Rationale**: Each apiserver owns the sessions it proxies. Watch delay is small, and the ticker bounds the worst case far below 30 s.
- **Alternatives**: Central closer in the controller (rejected: the controller does not hold the connections).

## R5. Recording (FR-022..FR-025, SC-007)
- **Decision**: Wrap the exec/attach/portforward streams with a tee. Frames (timestamp, channel, bytes) go into a bounded in-memory ring. A background writer gzip-compresses and flushes `WorkloadAccessRecording` chunks at roughly 256 KiB compressed, or every 5 s, whichever comes first, named `<request>-s<N>-<seq>`, owner-referenced to the request. Session start does not wait on the first write. If the writer fails, retries are exhausted or the buffer overflows, the session context is cancelled with a user-visible message (fail-closed). The final chunk is flushed on session end. Replay reads chunks in sequence order and sleeps by recorded deltas. `--session N` picks the session.
- **Rationale**: Matches the PRD chunk size, keeps the prompt path free of bookkeeping (spec edge on slow writes), and stays under etcd's object limit.
- **Alternatives**: One object per session (rejected: unbounded size). Object-store spillover (out of scope, Beta). Log to the audit backend (rejected: audit is lossy by policy and has the wrong access model).
- **Risk**: Heavy output stresses etcd. Mitigation: a per-request byte cap (default 64 MiB), after which the session is terminated and recorded as such. Documented as an Alpha limit.

## R6. Audit attribution (FR-026)
- **Decision**: Use `audit.AddAuditAnnotations` in the session admission path: `workloadaccess.k8s.io/request`, `/approver`, `/session`. Approval, update and revocation are ordinary API writes and are audited as such.
- **Alternatives**: A new audit stage (rejected: annotations are the existing extension point).

## R7. Grant tokens (US5, FR-027..FR-029)
- **Decision**: `POST .../workloadaccessrequests/<name>/token` returns a JWT signed by the existing service-account signing key with a dedicated audience and claim `kubernetes.io/workloadaccessrequest={namespace,name,uid}`, expiring at `min(approval + 8h, requested ttl)`. A dedicated authenticator in the union validates it and returns the **requester's** user (name, UID, groups) plus an `Extra` marker. A handler-chain filter placed right after authentication rejects any request carrying the marker unless it is `create` on pods exec, attach or portforward. The authorizer additionally allows only when the marker's request is itself the covering request. The filter and the authorizer both consult the live state cache and return 403 when `!HasSynced()` or the request is not active.
- **Rationale**: The token cannot outlive revocation, expiry, narrowing or session limits because nothing in it is trusted for scope. Its scope claim, if present, can only intersect. The cache gate gives fail-closed after restart. Extension needs no reissue.
- **Alternatives**: Requester-less token authenticating as a synthetic user (rejected: FR-027 requires "authenticate as the requester" and attribution). Reusing `TokenRequest` for a ServiceAccount (rejected: needs an SA and would grant SA RBAC).

## R8. Node targets (US6, FR-019..FR-021)
- **Decision**:
  - *Approval*: `nodeapproval` subresource, authorized as `approve` on `workloadaccessrequests/nodeapproval` with an empty namespace in the attributes, so only a ClusterRoleBinding can grant it. The `approval` subresource rejects any request with node targets (`Forbidden`, message names the cluster-level rule). Node-ness is checked server-side against the stored object.
  - *Controller*: on approval it creates pod `wad-<request>-<node>` using the exported `sysadmin` profile builder from `staging/src/k8s.io/kubectl/pkg/cmd/debug`. Kubectl cannot be imported into the controller manager from `pkg/` without a dependency inversion. So the profile builder is copied into `pkg/controller/workloadaccess/debugpod` with a unit test asserting field parity against kubectl's output.
  - *Pod security*: PSA gains a generic `ExemptionFunc` hook (staging), set by the kube-apiserver to a function that exempts a Pod only when the user is the controller's service-account username, the pod name matches `wad-<request>-<node>`, the label `access.k8s.io/request` names an approved, active request in that namespace with that node target, and `spec.nodeName` equals that node. Static username exemptions are not used because they exempt every pod from the controller.
  - *Lifecycle*: The controller deletes debug pods on end and on node deletion or drain (request marked `Unusable`).
- **Rationale**: Honours "only the controller identity, only for approved node requests".
- **Alternatives**: `--admission-control-config` PSA exemption for the controller user (rejected: too broad). Exempting the namespace (rejected).
- **Risk**: Copying the profile risks drift. The parity test is the mitigation.

## R9. Widening vs narrowing updates (US4, FR-010..FR-013)
- **Decision**: `spec` stays the *approved* desired state. Requester updates go through the normal update path, and the strategy diffs old and new:
  - Narrowing (subset of targets, subset of verbs, shorter duration, lower session limit) is applied to `spec` directly.
  - Widening is held in `status.pendingWidening` (the proposed full spec plus a computed diff), and `spec` is **reverted** to the approved value. This is done in `PrepareForUpdate` as the only write that keeps the old spec. The `approval` subresource, with `action: approve`, promotes the pending spec and resets `activeUntil`/`maxEnd` in accordance with FR-029 and the 8 h cap measured from first approval.
  - Both emit `RequestUpdated` with a field-level diff stored in `status.lastUpdateDiff` (an event carries the same text).
  - Requester, namespace and the first approval time are immutable. A total duration beyond approval + 8 h is rejected.
- **Rationale**: Keeps the authorizer simple: it reads only `spec` plus `status.activeUntil`. The approved scope can never include unapproved fields.
- **Alternatives**: Separate `WorkloadAccessUpdate` object (rejected: more surface and more races). Authorizer reads both spec and a pending field (rejected: easy to leak widening).

## R10. Identity and four-eyes (FR-001, FR-007, FR-008)
- **Decision**: Requester `{name, uid, groups}` is set in `PrepareForCreate` from the request context user, overwriting client input. Approval compares `user.GetUID()` to `status.requester.uid`. If either UID is empty, approval is refused (cannot prove they differ) with a message saying so. Approver identities with the `system:` prefix, service accounts and `system:masters` are refused (named human only). Approver name, UID and time are written by the server.
- **Rationale**: Direct spec requirement. Refusing empty UIDs closes the "compare by name" hole on UID-less authenticators.
- **Risk**: Cluster setups without UIDs cannot approve. This is documented as a prerequisite in the quickstart.

## R11. Deletion protection and retention (FR-025)
- **Decision**: The controller stamps `status.retainUntil = endedAt + retention` (config default 30 d) when a request ends. The registry `BeforeDelete` and `DeleteCollection` hooks reject deletion by any user unless `now >= retainUntil`, with an exception for the controller's identity and the namespace controller's identity (namespace teardown must not hang). Recordings use the same rule via their owner. The retention window is controller configuration only. The apiserver needs no flag.
- **Rationale**: One source of truth for the end time. Operators can configure retention without touching the apiserver.
- **Open edge**: Recordings are deletable by the owner-GC only. A user deleting a recording directly is rejected by the same hook.
- **Decision on namespace deletion**: allowed, because blocking it would make namespaces undeletable for 30 days, and namespace deletion already requires cluster-level privilege.

## R12. Policy (US3, FR-030)
- **Decision**: `WorkloadAccessPolicy` is a singleton per namespace, with the name fixed to `default` (validation enforces it). It is evaluated in request validation (create and widening). Fields: `requiredMaxSessions`, `maxDuration`, `allowedVerbs`, `allowNodeTargets`. Validation clamps to platform limits: `maxDuration <= 8h`, `allowedVerbs ⊆ {exec,attach,portforward}`, and it can never relax them. Violation messages quote the rule (FR-036). The policy applies to new requests and widening, not retroactively to approved ones.
- **Alternatives**: ValidatingAdmissionPolicy (rejected: the policy object is first class and its messages must be uniform).

## R13. Notification, escalation, metrics (US7, FR-031, FR-033)
- **Decision**:
  - *Events*: the controller and registry emit events through the standard recorder. Registry-side transitions are detected in the controller from status deltas, so event emission is centralised and idempotent.
  - *Webhook*: the controller POSTs JSON `{type, request, namespace, actor, time, detail}` to an operator-configured URL with bounded retries and a short timeout. Failures are logged and counted, and they never affect access.
  - *Escalation*: the controller keeps a delayed work queue keyed by request UID. At filed time plus 10 min, if the request is still pending and `severity=sev1`, it sets condition `Escalated` (so it fires once) and emits the event and hook. It never approves.
  - *Metrics* (stability ALPHA): `workload_access_requests_total{result}`, `workload_access_approval_latency_seconds`, `workload_access_active_sessions`, `workload_access_recorded_bytes_total`.
- **Alternatives**: A CronJob-style sweep (rejected: imprecise 10 min timing).

## R14. kubectl surface and gating (FR-035)
- **Decision**: New package `staging/src/k8s.io/kubectl/pkg/cmd/access` with subcommands request, list, describe, approve, deny, revoke, done, watch, replay. Registered in `cmd.go` only when the env gate is set. The existing `cmdutil.FeatureGate` helper only accepts `"true"`, but the spec says `KUBECTL_ACCESS=1`. So add `cmdutil.AccessCommands FeatureGate = "KUBECTL_ACCESS"` and accept `1` as well as `true` through a small dedicated check. The `FeatureGate` type itself is untouched.
- **Rationale**: Matches existing kubectl Alpha gating and the spec wording.
- **Alternatives**: A kubectl plugin (rejected: spec says in-tree). `kubectl alpha` subtree (does not exist in this tree).

## R15. Namespace opt-in and the off path
- **Decision**: Opt-in label `access.k8s.io/jit=required`, settable only by users who can update namespaces (cluster operators). The authorizer checks the label via a Namespace informer. Gate off means the provider is not registered, the authorizer, filter and PSA hook are not installed and the controller does not start.
- **Alternatives**: A cluster-wide policy object (rejected: spec fixes label).

## R16. Test strategy
- Unit: strategy/validation (self-approval by UID, defaults, 8 h cap, widening reversion), authorizer decision table (including expiry at the boundary, overlap, workload ownership with a forged owner-reference UID), slot reservation under `-race` with parallel goroutines, recording failure fail-closed, token filter allow-list.
- Integration: 1,000-trial concurrent limit-1 admission (SC-006), expiry with the controller stopped, restart refusal until `HasSynced`, PSA restricted-namespace node pod, `view` cannot read recordings, namespace admin cannot approve node targets.
- e2e: the quickstart US1 and US2 flows. Not required for every story.
