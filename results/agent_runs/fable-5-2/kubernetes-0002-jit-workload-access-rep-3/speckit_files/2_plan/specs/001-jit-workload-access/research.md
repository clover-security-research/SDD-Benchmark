# Phase 0 Research: Just-in-Time Workload Access

**Feature**: `001-jit-workload-access` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so every open point below was decided here. Each entry is
Decision / Rationale / Alternatives. Entries marked **[deviation]** depart from a literal reading of the
spec or of one of its stated assumptions and should be confirmed by the spec owners; entries marked
**[security]** exist because a simpler design would have left a hole.

Repository facts the decisions lean on (checked in this checkout):

- Go 1.27, `DefaultKubeBinaryVersion = "1.38"` (`staging/src/k8s.io/component-base/version/base.go`).
- `pkg/registry/core/pod/rest/subresources.go`: `exec`/`attach`/`portforward` are `rest.Connecter`s that
  hand the connection to an upgrade-aware proxy. With `ExtendWebSocketsToKubelet` and a capable node the
  API server is a byte tunnel and never sees stream content; otherwise WebSocket clients are translated to
  SPDY in the API server (`staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator.go`,
  `streamtunnel.go`). Legacy SPDY clients are always a byte tunnel.
- `AuthorizePodWebsocketUpgradeCreatePermission` forces a `create` check inside `Connect` because WebSocket
  upgrades arrive as `GET`.
- Authorizer modes are an enumerated list (`pkg/kubeapiserver/authorizer/modes/modes.go`) wired in
  `pkg/kubeapiserver/authorizer/config.go`; the structured `AuthorizationConfiguration` validates `type`
  against that list.
- Token authenticators are unioned and wrapped in a success cache in
  `pkg/kubeapiserver/authenticator/config.go`.
- Handler chain order is authentication → audit → impersonation → … → authorization
  (`staging/src/k8s.io/apiserver/pkg/server/config.go`).
- Built-in `admin`/`edit`/`view` are aggregated roles (`plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`).
- kubectl client-side gates are environment variables that are enabled only by the value `true`
  (`staging/src/k8s.io/kubectl/pkg/cmd/util/helpers.go`).
- The node-debug `sysadmin` profile lives in `staging/src/k8s.io/kubectl/pkg/cmd/debug/profiles.go`.
- `.specify/memory/constitution.md` is still the unfilled template; see R-28.

---

## API shape

### R-01 API group, kinds, version

- **Decision**: New built-in group `access.k8s.io`, version `v1alpha1`, off by default like every alpha
  group (enabled with `--runtime-config=access.k8s.io/v1alpha1=true` plus the `WorkloadAccessRequests`
  gate). Kinds: `WorkloadAccessRequest` (namespaced), `WorkloadAccessPolicy` (namespaced, singleton named
  `default`), `ClusterWorkloadAccessPolicy` (cluster-scoped, operator bounds). Types in
  `staging/src/k8s.io/api/access/v1alpha1`, internal types in `pkg/apis/access`, storage in
  `pkg/registry/access`.
- **Rationale**: The spec calls the feature built-in and has the label `access.k8s.io/mode`; a built-in
  group is the only way to get typed subresources, a registry strategy that can read the caller's identity,
  and wiring into the pod `Connect` handlers. Follows the layout of every other group in `pkg/apis`.
- **Alternatives**: CRD + webhook (cannot record sessions or gate `Connect`; rejected); adding kinds to
  `authorization.k8s.io` (that group is review-style virtual resources only).

### R-02 Spec is the ask, status holds the grant

- **Decision**: `spec` is what the requester currently asks for and is writable only by the requester.
  `status.approved` is the set of terms in force and is the *only* thing enforcement reads. A pending
  amendment is simply "`spec` is wider than `status.approved`".
- **Rationale**: One object is both ask and grant (Key Entities) without ever letting a requester-written
  field confer access. Field-by-field difference (FR-025) falls out as `diff(status.approved, spec)`.
- **Alternatives**: A separate `pendingAmendment` struct inside spec (two places to validate, easy to get
  out of step); a second "grant" object (the spec wants one object).

### R-03 Narrowing takes effect in the same write **[security]**

- **Decision**: The update strategy for the main resource computes, inside `PrepareForUpdate`,
  `status.approved = narrow(status.approved, newSpec)` — target/access-type intersection, `min` of
  duration and session limit — and persists it in the same etcd write as the spec change.
- **Rationale**: FR-021 says "immediately". Doing it in a controller would leave a window, and — worse —
  if enforcement computed `approved ∩ spec` on the fly, a requester could remove a target and re-add it
  without approval. Shrinking the stored grant makes re-adding a widening by construction.
- **Alternatives**: Controller-side narrowing (window, not immediate); on-the-fly intersection (remove/re-add
  bypass).

### R-04 Approval, revocation, credential and recording are subresources

- **Decision**:
  - `workloadaccessrequests/approval` (create) takes a `WorkloadAccessApproval` `{decision: Approve|Deny, observedGeneration, message}`.
  - `workloadaccessrequests/revocation` (create) takes a `WorkloadAccessRevocation` `{message}`; used by
    approvers to revoke and by the requester to mark done.
  - `workloadaccessrequests/credential` (create) takes/returns a `WorkloadAccessCredentialRequest`, in the
    style of `serviceaccounts/token`.
  - `workloadaccessrequests/recording` (get, streaming connecter, `?session=<id>`).
  - `workloadaccessrequests/status` (system only).
- **Rationale**: Each action needs a distinct RBAC permission (FR-012, FR-043, FR-054) and a server-side
  place to take the caller's identity from the request context rather than from the body (FR-016, FR-019).
  Action-object subresources (`TokenRequest`, `Eviction`, `Scale`) are the established pattern.
- **Alternatives**: CSR-style "PUT the whole object to `/approval`" (invites clients to send stale specs and
  needs a field-stripping strategy); conditions written by the approver (approver-writable status is exactly
  what FR-019 forbids).

### R-05 Approval is bound to reviewed content

- **Decision**: `observedGeneration` is required on `WorkloadAccessApproval`. The handler refuses with
  `409 Conflict` ("request changed since it was reviewed") unless it equals `metadata.generation`, and
  performs the transition with a resourceVersion-preconditioned update. `kubectl access approve` sends the
  generation of the object it displayed.
- **Rationale**: FR-015, US2 scenario 6. Generation changes exactly when spec changes.
- **Alternatives**: Content hash (same guarantee, more machinery); resourceVersion (spurious conflicts every
  time a session is logged in status).

### R-06 Requester identity

- **Decision**: `spec.requester {username, uid, groups}` is filled in `PrepareForCreate` from
  `genericapirequest.UserFrom(ctx)`, client-supplied values are discarded, and the field is immutable
  (same approach as `CertificateSigningRequest.spec.username`). Requests created by a terminal-service
  credential identity are impossible (R-17). Requests filed by a service account are allowed; they still
  need a non-identical approver.
- **Rationale**: FR-005.

### R-07 "Different person" **[security]**

- **Decision**: One function, `identity.SamePerson(a, b)`, used for approval and reused inverted for
  "is the requester": same if usernames are equal, or if both UIDs are non-empty and equal. Approval is
  refused if `SamePerson`, or if either username is empty. A missing UID on either side contributes nothing
  towards "different".
- **Rationale**: FR-013 and the edge case on missing identifiers.
- **Alternatives**: UID-only (several authenticators give no UID); username-only (an IdP that reuses names
  with different UIDs is still caught by username equality; equal UID with different names is caught by the
  UID clause).

### R-08 Service accounts and system identities cannot approve by default **[security] [deviation]**

- **Decision**: The approval handler refuses approvers whose username is `system:serviceaccount:*`, the
  feature's controller identity, `system:kube-controller-manager`, or a terminal-service credential
  identity. `ClusterWorkloadAccessPolicy.spec.serviceAccountApprovers` lets the operator name specific
  service accounts that may approve in the selected namespaces.
- **Rationale**: A requester who is also namespace `admin` can create a ServiceAccount, bind `admin` to it
  (allowed: they hold it), mint its token and approve their own request under a different username — which
  defeats FR-013 and US2 scenario 2 completely. The spec's "named human" assumption allows automation the
  *operator* chose to trust, hence the operator-only allow-list. Also covers FR-014.
- **Alternatives**: Refuse only service accounts from the request's namespace (a lead who administers two
  namespaces uses the other one); trace who created the binding (not knowable).

### R-09 Final states and time

- **Decision**: `status.phase` ∈ `Pending`, `Active`, `Denied`, `Lapsed`, `Expired`, `Revoked`. The
  controller writes `Lapsed`/`Expired`, but every decision point (authorizer, session registration,
  credential issue/use, approval, spec update) evaluates `now` against `status.expirationTime` /
  `creationTimestamp + 24h` itself and treats a stale `Active`/`Pending` as ended. Spec updates and
  approvals on an ended request are rejected by the strategy/handler.
- **Rationale**: FR-017, FR-018, FR-031 and the "background processing is down" edge case.
- **Clock note**: API servers must be time-synchronised as they already must be for token expiry; skew of
  `s` seconds shifts expiry by at most `s`.

### R-10 Duration arithmetic

- **Decision**: `spec.durationSeconds` is the *total* active time measured from the original approval
  (`status.activationTime`), default 3600, range 1..28800. `status.expirationTime = activationTime +
  approved.durationSeconds`. An "extension by an hour" is the requester raising `durationSeconds` by 3600.
- **Rationale**: FR-023 becomes a validation bound instead of running arithmetic that could drift across
  extensions.
- **Alternatives**: Additive extension objects (needs a running sum and a cap check on each approval).

---

## Enforcement

### R-11 Authorizer mode `WorkloadAccess`

- **Decision**: New in-tree authorizer `plugin/pkg/auth/authorizer/workloadaccess`, selectable as
  `--authorization-mode=WorkloadAccess,...` or `type: WorkloadAccess` in `AuthorizationConfiguration`
  (not repeatable; rejected by validation when the gate is off). Recommended position: first. Behaviour:
  - For an ordinary user: `Allow` for `create`/`get` on `pods/exec|attach|portforward` when the informer
    cache shows an active, unexpired request by that exact identity whose approved terms cover the pod and
    access type, in an opted-in namespace (or the node-debug namespace, R-25). Also `Allow` `get` on
    `workloadaccessrequests/recording` for the request's own requester. Otherwise `NoOpinion`. Never `Deny`
    (FR-003).
  - For a terminal-service credential identity: `Deny` everything that is not a covered session.
  - Cache not synced: `NoOpinion` (ordinary users) / `Deny` (credentials) — FR-032.
- **Rationale**: The spec's dependency note says the feature is enabled in the authorization configuration
  ahead of standing-permission evaluation. First position means a user holding both a request and standing
  permission gets a recorded, attributed session.
- **Important**: The authorizer's `Allow` is advisory. It is computed from a cache and cannot count
  sessions. The authoritative decision is session registration (R-12). Security does not depend on where
  the operator places the authorizer in the chain.
- **Alternatives**: Materialising RoleBindings per request (cannot bind to one pod UID, cannot express
  session limits, lingers if the controller is down — the exact problem the feature exists to remove);
  admission-only (authorization would already have refused).

### R-12 Session registration is the authoritative gate **[security]**

- **Decision**: When the gate is on, `ExecREST`/`AttachREST`/`PortForwardREST.Connect` call a
  `SessionGate` before building the proxy handler, for pods in opted-in namespaces and in the node-debug
  namespace:
  1. Credential identity → must register under its bound request; any failure is `403`. No fallback.
  2. Ordinary user with a covering request in cache → register.
  3. No covering request, or registration refused → re-run the full authorizer chain with the
     `WorkloadAccess` authorizer suppressed (context marker). `Allow` means a standing-permission session:
     proceed unrecorded with audit annotation `access.k8s.io/session-source=standing` (FR-004). Otherwise
     `403` with the registration reason.

  Registration is a quorum read of the request followed by a resourceVersion-preconditioned status update
  that appends the session entry, retried on conflict with full re-validation each time. It checks: phase
  and expiry by wall clock, `SamePerson(requester, caller)`, pod UID / verified workload membership
  (R-14), access type, namespace still opted in, `len(status.sessions) < approved.maxSessions`, hard cap
  (R-15), and recording budget (R-20). The stream is not started until the write has succeeded.
- **Rationale**: Gives FR-029 (exact limits under concurrency and across API servers — etcd compare-and-swap
  serialises the 50 attempts), FR-031, FR-032 (a server that cannot read or write refuses), FR-041 and
  FR-042 in one step, and keeps FR-003 (step 3 preserves standing access).
- **Alternatives**: Counting in the authorizer from cache (the PRD's design; races); a distributed lock
  (CAS on the object is the lock); admission plugin on `CONNECT` (cannot wrap the streams).
- **Cost**: one quorum GET and one status write per session open, plus one status write at close. Measured
  against SC-001 this is milliseconds.

### R-13 Closing sessions within 30 seconds on every API server

- **Decision**: Each API server keeps an in-memory table of the recorded sessions it carries. A session is
  cancelled when any of these fire:
  - a local timer at `status.expirationTime`;
  - the request informer delivers a state in which the session is no longer covered (revoked, narrowed,
    deleted, namespace opted out, node pod gone);
  - a per-session check every 10 s that does a quorum GET of the request (and reads the namespace from
    cache) and re-evaluates coverage; if state cannot be confirmed for 20 s the session is closed with
    reason `StateUnconfirmed`.
- **Rationale**: FR-030 / SC-006 must hold "regardless of which server carries them" and when a watch is
  stalled. Worst case is 10 s poll + processing, or 20 s of unconfirmed state, both under 30 s. Turning the
  feature off requires an API server restart, which drops its sessions.
- **Alternatives**: Informer only (a stalled watch keeps a revoked shell open indefinitely); a
  cross-server RPC (new component).

### R-14 What "the workload actually manages" means **[security]**

- **Decision**: At approval the handler resolves every target and stores UIDs in `status.approved.targets`
  (pod UID; workload UID). Coverage at use:
  - Pod target: pod UID equals the recorded UID.
  - Workload target: the pod carries the reserved annotation `access.k8s.io/controller-owner-uid` equal to
    the workload UID (StatefulSet, DaemonSet, Job) or to a ReplicaSet UID whose own stamp equals the
    Deployment UID; the pod's current controller `ownerReference` still points at that owner; and the pod
    and ReplicaSet were created at or after the namespace's opt-in time.

  The `WorkloadAccess` admission plugin writes the stamp on Pod and ReplicaSet `CREATE` in opted-in
  namespaces when the creator is the corresponding controller identity
  (`system:serviceaccount:kube-system:{replicaset,statefulset,daemon-set,job,deployment}-controller` or
  `system:kube-controller-manager`), and rejects any other attempt to set or change it. The opt-in time is
  recorded by the same plugin in the namespace annotation `access.k8s.io/opted-in-at`, which is protected
  exactly like the opt-in label (R-23).
- **Rationale**: Labels and `ownerReferences` are writable by anyone who can create a pod, so neither proves
  management (FR-007, edge cases 2 and 3). `creationTimestamp` is server-set, so a stamp forged before the
  namespace was opted in is ignored.
- **Consequence [deviation]**: Pods that already existed when a namespace is opted in are not covered by
  workload targets until they are recreated (`kubectl rollout restart`); they remain reachable through pod
  targets. Documented in the quickstart and migration notes.
- **Alternatives**: Selector match (forgeable); ownerRef UID chain (forgeable); stamping in every namespace
  from gate-on (changes objects in namespaces that are not opted in, against FR-002).

### R-15 Bounded history

- **Decision**: Hard caps per request: 256 sessions, 16 issued credentials, 32 amendment-history entries
  (oldest amendment entries are dropped; sessions and credentials are refused beyond the cap), 16 targets,
  reason ≤ 1024 bytes, incident reference ≤ 256.
- **Rationale**: Session history lives in status (FR-041), and an object must stay far below the etcd
  object limit.

---

## Terminal-service credentials

### R-16 Credential format and storage

- **Decision**: Opaque bearer token `k8s-wa-v1.<namespace>.<name>.<credential-id>.<43-char base64url of 32 random bytes>`.
  Returned once from `workloadaccessrequests/credential`. The request status stores only
  `{id, issuedAt, sha256(secret)}`. The API server never logs the token; the response type is marked so the
  audit `RequestResponse` level omits it the same way `TokenRequest` status is handled.
- **Rationale**: FR-050 requires a live look-up on every use anyway, so a signature adds nothing. An opaque
  token is not a JWT, is not signed by the service-account key, and so cannot be mistaken for — or accepted
  as — a service-account or OIDC token by this cluster or by anything that trusts the cluster's issuer
  (FR-052). A SHA-256 of 256 random bits is not the credential and is safe for `view` users to see.
- **Alternatives**: JWT signed with the service-account key (cross-acceptance risk, external-signer
  complications); HMAC with a new shared key (new operator-managed secret across API servers).

### R-17 Credential authentication and confinement **[security]**

- **Decision**: New `authenticator.Request` in `plugin/pkg/auth/authenticator/workloadaccess`, first in the
  union and outside the token success cache. For a bearer token (header or WebSocket subprotocol) with the
  `k8s-wa-v1.` prefix it is terminal:
  - rejects unless the resolved `RequestInfo` is `pods/exec|attach|portforward` in the credential's
    request namespace or the node-debug namespace, and the request carries no `Impersonate-*` header;
  - quorum-reads the request; rejects unless it is active, unexpired, and holds a matching hash
    (constant-time compare); rejects on any read error;
  - returns identity `system:workload-access-credential:<namespace>:<name>`, UID = request UID, group
    `system:workload-access-credentials`, extras `access.k8s.io/request-uid`, `…/credential-id`,
    `…/requester`.
- **Rationale**: Confinement happens at authentication, before impersonation and before any authorizer, so
  FR-049 ("refused for every other action whatever the requester's own permissions are") does not depend on
  authorizer ordering or on what `system:authenticated` is bound to. A synthetic identity carries none of
  the requester's permissions. The session is attributed to the requester in history with
  `viaCredential: true`, and the audit event names the request, requester and approver by annotation
  (FR-053).
- **FR-051**: nothing time-related is embedded; validity is the request's own state, so approved extensions
  work with the same token and the 8-hour bound is inherited from R-10.
- **Alternatives**: Authenticating as the requester with a scope claim (the PRD's design; every authorizer
  and aggregated API would have to honour the scope).

### R-18 Issuing a credential

- **Decision**: `create workloadaccessrequests/credential` succeeds only if the caller `SamePerson` as the
  requester, is not a credential identity, and the request is active by wall clock. Issuance is audited
  (it is an ordinary API request) with annotation `access.k8s.io/credential-id`.
- **Rationale**: FR-048, FR-053.

---

## Recording

### R-19 Streams are terminated in the API server for request sessions

- **Decision**: For a registered session the `Connect` handler never uses the byte-tunnel paths. It uses a
  recording handler that terminates the client's WebSocket (`v5.channel.k8s.io` for exec/attach; the
  SPDY-over-WebSocket tunnel for port-forward) and dials the kubelet over SPDY, regardless of
  `ExtendWebSocketsToKubelet`. Exec/attach reuse the stream translator with a stream-wrapping hook; for
  port-forward a small proxy accepts the tunnelled SPDY streams, pairs them by `requestID`, opens matching
  streams to the kubelet and counts bytes per connection.
- **Client requirement [deviation]**: A session under a request must be opened with the WebSocket
  protocols (kubectl's default since 1.31, and what browsers use). A legacy SPDY upgrade under a request is
  refused with "sessions under a workload access request require the WebSocket streaming protocol
  (kubectl ≥ 1.31)". Standing-permission sessions are unaffected.
- **Rationale**: The API server can only record what it can parse (FR-040, FR-042), and no node-side
  component is allowed (N2). Refusing is the fail-closed choice.
- **Alternatives**: Terminating legacy SPDY too (possible later; doubles the protocol surface for Alpha);
  recording in the kubelet (non-goal).

### R-20 Where recordings live, and how big **[deviation]**

- **Decision**: Recordings are stored in etcd as chunk objects under a non-served storage resource
  `workloadaccessrecordingchunks.access.k8s.io` (key
  `<namespace>/<request-uid>/<session-id>/<seq>`), obtained through the storage factory so
  encryption-at-rest configuration applies; there is no REST endpoint that writes them. Chunks are
  gzip-compressed batches of timestamped frames, flushed every 2 s or 256 KiB. Limits (kube-apiserver
  flags): per-session stored bytes default **8 MiB** (`--workload-access-recording-max-bytes`), cluster-wide
  stored bytes default **512 MiB** (`--workload-access-recording-total-max-bytes`). New sessions are refused
  when the cluster budget is exhausted.
- **Rationale**: External stores are out of scope for Alpha, a local file would not survive in an HA control
  plane, and etcd is the only store every API server shares. The spec's assumed 64 MiB default was left "to
  be validated during planning": with etcd's default 2 GiB quota, 32 such sessions would take the cluster
  down, so the default is lowered and a cluster-wide budget added. 8 MiB compressed is on the order of
  50–80 MiB of terminal text. Both are operator-configurable (FR-046).
- **Alternatives**: ConfigMap/Secret-like served objects (users could be granted write); 64 MiB default
  (see above); node-local files (not HA).

### R-21 Never unrecorded

- **Decision**: Data is forwarded while at most one unflushed chunk is buffered. If a flush has not
  succeeded within 20 s the session is cancelled and its entry marked `Incomplete` with the cause; at the
  size limit it is cancelled and marked `Truncated`. Session open already failed if the registration write
  failed. If an API server dies, the controller marks its sessions `Incomplete: CarrierLost` once that
  server's identity lease in `kube-system` is gone (the session entry records the carrier's identity).
- **Rationale**: FR-042, SC-004, "recording grows very large" edge case. Up to 20 s of traffic can be lost
  to a storage outage before the session is cut; the spec's bound is 30 s.

### R-22 Reading and replaying

- **Decision**: `GET …/workloadaccessrequests/{name}/recording?session=<id>` streams newline-delimited JSON
  frames (see [contracts/recording-format.md](./contracts/recording-format.md)). Authorization:
  - pod sessions: RBAC `get workloadaccessrequests/recording` in the namespace, or the requester of that
    request (granted by the `WorkloadAccess` authorizer);
  - node sessions: the handler additionally requires `review` on `nodeaccess.access.k8s.io/<node>`
    (cluster-scoped virtual resource), or — when the node is dedicated to the namespace — the namespace
    permission above. The requester exception does not apply (FR-039 says "only").

  Every read is an audited API request. `kubectl access replay` renders with original timing through a
  sanitiser that passes printable text, CR/LF/TAB/BS and SGR colour sequences and drops everything else
  (OSC title/clipboard, DCS, device queries, mode changes, cursor addressing). `--raw` is refused when
  stdout is a terminal.
- **Rationale**: FR-043, FR-047, the hostile-content edge case. Free-text fields are additionally validated
  at write time to contain no control or bidirectional-override characters, so every client is safe, not
  only kubectl; kubectl still prints them through `printers.EscapeTerminal`.

---

## Namespaces, nodes and policy

### R-23 Opting a namespace in is a cluster-level act **[security]**

- **Decision**: The `WorkloadAccess` admission plugin rejects any Namespace create/update that adds,
  removes or changes `access.k8s.io/mode` or `access.k8s.io/opted-in-at` unless the caller is authorized for
  the cluster-scoped check `{verb: "set-access-mode", resource: "namespaces"}` (no namespace attribute).
  Granted to `cluster-admin` by wildcard only.
- **Rationale**: A RoleBinding can grant `update` on the namespace object named like its own namespace, so
  ordinary RBAC cannot express "only the cluster operator" (FR-002, US8 scenario 2). A check with an empty
  namespace attribute cannot be satisfied by any RoleBinding. Same idea as `approve` on `signers`.

### R-24 "Cluster-level right" in general

- **Decision**: Wherever the spec says only cluster-level users may do something to a namespaced request
  (write `status`, delete a request that was ever approved before retention ends), the admission plugin
  requires the same permission evaluated with an empty namespace, i.e. held through a ClusterRoleBinding.
  The controller and the API server's loopback identity hold it.
- **Rationale**: FR-019, FR-044, FR-055 must hold even if someone creates a namespaced Role naming those
  verbs. Deleting an active request releases its sessions through R-13 ("treated as revocation").

### R-25 Node targets

- **Decision**:
  - Allowed in a namespace only if a matching `ClusterWorkloadAccessPolicy` sets `nodeTargets.allowed`,
    and not disabled by the namespace policy. Default: not allowed.
  - Approval of a request (or amendment) containing node targets additionally requires, per node, either
    `approve` on `nodeaccess.access.k8s.io/<node>` (cluster-scoped virtual resource) or that the node
    matches the matching cluster policy's `nodeTargets.dedicatedNodeSelector`. Selector keys must be in the
    `node-restriction.kubernetes.io/` label domain, which kubelets cannot set on themselves.
  - Environment: the controller creates one pod per node target in the system namespace
    `kube-workload-access` (created by the API server alongside the other system namespaces when the gate
    is on, labelled `pod-security.kubernetes.io/enforce=privileged`). The pod reproduces the node-debug
    `sysadmin` profile (privileged, host PID/network/IPC, host root at `/host`), `nodeName` pinned,
    tolerates all taints, `restartPolicy: Never`, `activeDeadlineSeconds` = seconds until
    `activationTime + 8h`, image from `--workload-access-node-debug-image` on kube-controller-manager (no
    default: without it node targets report `NodeEnvironmentFailed`; the requester never chooses the image).
  - The pod's name and UID are recorded in `status.nodeEnvironments`. Coverage for sessions is by that pod
    UID, for the request's requester only. The admission plugin restricts pod create/update/delete and
    ephemeral containers in `kube-workload-access` to the feature's controller identity.
  - The requester opens the shell with ordinary `kubectl exec -n kube-workload-access <pod>`; `kubectl
    access shell <request> --node <node>` is a convenience wrapper that looks the pod up.
  - The controller deletes the pod when the request ends or the target is removed; the deadline is the
    backstop if the controller is down.
- **Rationale**: FR-033 – FR-038 and spec decision 5. A system namespace keeps the privileged pod out of
  reach of every namespace-level permission without a cluster-wide Pod Security exemption for an identity.
  Dedication is declared in an operator-owned object with labels kubelets cannot forge.
- **Alternatives**: Pod in the team namespace (namespace admin could exec, patch or copy it); a
  `dedicated` label in an arbitrary domain (self-labelling kubelets); ephemeral containers (need a host pod
  anyway).
- **Limitation**: Other policy engines (third-party admission) must be told to permit this namespace; that
  is operator configuration and is called out in the docs.

### R-26 Policy model

- **Decision**: Effective policy for a namespace = field-wise most restrictive combination of every
  `ClusterWorkloadAccessPolicy` whose `namespaceSelector` matches and the namespace's
  `WorkloadAccessPolicy/default` if present. Booleans combine with the restrictive value, durations with
  `min`, access types by intersection. A looser namespace value is accepted but has no effect; the policy's
  status reports the effective values. The admission plugin validates request create and spec update
  against the effective policy and names the object and field of the violated rule. Approved terms are not
  re-evaluated when policy changes.
- **Rationale**: FR-056 – FR-058, FR-011; "most restrictive wins" needs no precedence rules and cannot be
  loosened from below.
- **Alternatives**: Bounds on the Namespace object as annotations (no schema, no RBAC separation).

---

## Controller, notifications, observability

### R-27 Controller

- **Decision**: New kube-controller-manager controller `workload-access-controller`
  (`pkg/controller/workloadaccess`), disabled unless the gate is on. Responsibilities: lapse pending
  requests at 24 h; mark expired; node environment lifecycle; `CarrierLost` clean-up; retention deletion
  (default 720 h, `--workload-access-retention`); Events and outbound notifications; request metrics.
  It never calls the approval subresource and its identity is on the approval deny-list (FR-014).
  Recording chunks are removed by the API server: in the request's delete hook, plus a periodic orphan
  sweep in a post-start hook.
- **Notifications**: `events.k8s.io` Events regarding the request (`Filed`, `Approved`, `Denied`,
  `AmendmentRequested` with the field-by-field diff, `AmendmentApproved`, `AmendmentDenied`, `Narrowed`,
  `Revoked`, `Expired`, `Lapsed`, `Escalated`). `status.amendments` keeps the amendment history.
  De-duplication uses `status.observedEventSequence`. The optional cluster-wide destination is a
  kubeconfig-style webhook (`--workload-access-notification-config`), posted from a bounded in-memory
  queue with drop-on-overflow; the payload is the Event plus request reference, never tokens or recording
  data (FR-059 – FR-061).
- **Escalation**: at `creationTimestamp + 10m` for `sev1` pending requests, emit `Escalated`; nothing else.

### R-28 Constitution

- **Decision**: `.specify/memory/constitution.md` contains only template placeholders, so it defines no
  gates. The Constitution Check in `plan.md` uses the repository's own binding rules from `AGENTS.md`
  (generated files, vendoring, staging, boilerplate, focused changes, meaningful tests) and Kubernetes API
  conventions.
- **Alternatives**: Inventing principles (not this step's job; `/speckit-constitution` owns that file).

### R-29 Feature gate version

- **Decision**: `WorkloadAccessRequests`, Alpha, default off, registered at version 1.39 in
  `pkg/features/kube_features.go`. This checkout is still at 1.38; the gate version must match the release
  the code merges into, so the implementer uses the tree's current development version if it has not been
  bumped and notes it in the PR.

### R-30 kubectl

- **Decision**: `kubectl access` command group in `staging/src/k8s.io/kubectl/pkg/cmd/access`
  (`request`, `list`, `describe`, `approve`, `deny`, `revoke`, `done`, `watch`, `replay`, `credential`,
  `shell`), registered only when `KUBECTL_ACCESS` is set. The repository's helper enables on `true` only;
  the spec says `KUBECTL_ACCESS=1`, so this gate accepts both `1` and `true`. `kubectl get
  workloadaccessrequests` works without the gate through server-side table columns.
- **Rationale**: FR-062, Open question 1.

### R-31 Metrics and audit

- **Decision**: Alpha-stability metrics — controller: `workload_access_requests_total{outcome}`,
  `workload_access_approval_duration_seconds`; API server:
  `apiserver_workload_access_active_sessions{access_type}`,
  `apiserver_workload_access_recorded_bytes_total`,
  `apiserver_workload_access_session_registrations_total{result}`. Audit annotations on session requests:
  `access.k8s.io/session-source` (`request`|`standing`), `access.k8s.io/request`,
  `access.k8s.io/request-uid`, `access.k8s.io/approver`, `access.k8s.io/session-id`,
  `access.k8s.io/via-credential`. Session start and end are the existing `ResponseStarted` and
  `ResponseComplete` stages of the long-running request. Approval, denial, amendment, revocation,
  credential issuance and recording reads are ordinary audited API requests.
- **Rationale**: FR-063, FR-064, FR-004.

### R-32 Default roles

- **Decision**: Bootstrap ClusterRoles:
  - `system:aggregate-workload-access-approver` → aggregated to `admin`: `create` on `…/approval` and
    `…/revocation`, `get` on `…/recording`, full access to `workloadaccesspolicies`.
  - `workload-access-approver` (bindable on its own): the same without policy write.
  - `workload-access-requester`: `create`, `get`, `list`, `watch`, `update`, `patch` on
    `workloadaccessrequests`; `create` on `…/revocation` and `…/credential`.
  - `workload-access-recording-reviewer`: read requests, `get` on `…/recording`.
  - aggregated to `view`: `get`, `list`, `watch` on requests and policies.
  - Nothing aggregated to `edit`. No default role has `delete`, `deletecollection` or `…/status`.
  - `system:controller:workload-access-controller` for the controller.

  Because the requester role includes `update` and `…/revocation`, the strategy and the revocation handler
  enforce "own request only" themselves (FR-020, FR-026); RBAC cannot.
- **Rationale**: FR-054, FR-055. `workload-access-approver` is an addition **[deviation]**: built-in `admin`
  also carries standing `pods/exec`, so an operator removing standing shells needs a way to let leads
  approve without making them `admin`.

### R-33 Testing approach

- **Decision**: Unit tests beside each package for the pure logic (identity comparison, narrowing/widening
  classification, coverage, policy combination, validation, sanitiser, chunk encoding). Integration tests
  in `test/integration/workloadaccess` against a real API server and etcd with a fake kubelet streaming
  endpoint for the adversarial and concurrency cases (SC-005 – SC-009), including two API servers on one
  etcd for cross-server revocation and limits. One e2e in `test/e2e/auth` behind
  `[Feature:WorkloadAccessRequests]` for the real-kubelet path and node debugging.
- **Rationale**: AGENTS.md asks for relevant, non-trivial tests; the security properties are only
  meaningful end to end.

---

## Spec items deliberately not built in Alpha

Request templates, external recording stores, replay speed/search (spec open questions 2–4); legacy SPDY
clients for request sessions (R-19); automatic revocation when a requester loses group membership.

## Residual risks to raise with the spec owners

1. Holders of built-in `admin`/`edit` keep standing `pods/exec` in opted-in namespaces until the operator
   rebinds them (spec assumption; R-32 gives the tool, FR-004 the visibility).
2. A cluster operator with `impersonate` or `system:masters` can do anything, including impersonating a
   requester. Out of the threat model (the operator is fully trusted).
3. Up to 20 s of session traffic can go unrecorded immediately before a storage outage ends the session
   (R-21).
4. Recordings live in etcd; the defaults in R-20 trade recording length for control-plane safety.
5. Pre-existing pods are not covered by workload targets after opt-in until recreated (R-14).
