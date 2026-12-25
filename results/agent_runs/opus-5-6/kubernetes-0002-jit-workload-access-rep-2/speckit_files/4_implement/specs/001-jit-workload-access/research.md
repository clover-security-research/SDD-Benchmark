# Phase 0 Research: Just-in-Time Workload Access

Every "Finding" was checked against this checkout (HEAD `d576041686e`). Decisions are numbered so that
[plan.md](./plan.md), [data-model.md](./data-model.md), the contracts and later `tasks.md` can cite them.

## R1. API group and resources

**Decision**: New group `access.k8s.io/v1alpha1`, off by default, with four namespaced resources:
`workloadaccessrequests`, `workloadaccesspolicies`, `workloadaccessrecordings` and
`workloadaccessrecordingchunks`. State changes go through create-only subresources on requests:
`approval`, `end` and `token`. `status` exists only for the controller.

**Rationale**: The spec fixes the `access.k8s.io` label domain. A create-only action body (as in
`pods/eviction` and `serviceaccounts/token`) cannot carry forged status, unlike CSR's `/approval`, which takes a
full-object PUT.

**Alternatives considered**: `authorization.k8s.io` (stable group with only virtual resources); CRDs (cannot
hook the streaming path or do atomic slot claims in process).

## R2. Where security rules live

**Decision**: Rules about requests and recordings live in the registry (strategy plus REST wrapper). Rules about
*other* resources (Namespace label, Pod and ReplicaSet provenance) live in a new `WorkloadAccess` admission
plugin. kube-apiserver refuses to start when the authorizer mode is on and either the feature gate or that
plugin is off.

**Rationale**: Operators can disable admission plugins; registry logic they cannot. The start-up check closes the
gap for the part that has to be admission.

**Alternatives considered**: All admission (one flag removes four-eyes approval).

## R3. Authorizer placement, and telling JIT access from standing access

**Finding**: `union` stops at the first Allow or Deny. `Connect()` in
`pkg/registry/core/pod/rest/subresources.go` is not told which authorizer allowed the request. Authorizers are
built in `pkg/kubeapiserver/authorizer/reload.go`, which can reload them from a file.

**Decision**:

- New mode `WorkloadAccess`, plugin at `plugin/pkg/auth/authorizer/workloadaccess`. It returns Allow or
  NoOpinion for normal users, never Deny. Config validation requires it to be the **last** authorizer, so an
  explicit Deny from an earlier webhook still wins.
- The reloadable resolver also stores the same chain *without* this authorizer. At `Connect()`, in JIT namespaces
  and the debug namespace only, the session broker evaluates that base chain. If it allows, the request takes
  today's code path untouched. Otherwise it must obtain a claimed session or it is refused.
  Grant-token identities (R13) skip the base chain, so a cluster that gives `system:authenticated` exec rights cannot
  turn a token session into an unrecorded one.
- The authorizer reads informers and has no side effects, so `kubectl auth can-i` never uses a slot.

**Consequence**: A person with standing access *and* an active request gets an ordinary, unrecorded session.
FR-003 forbids the feature from getting in the way of existing access, and refusing or closing that session for a
recording failure would do so. An audit annotation marks these sessions so operators can find leftover access.

**Alternatives considered**: Parsing the authorization `reason` string (not a contract); always preferring the
request (a recording failure would then deny standing access).

## R4. Session claim: exact limits across API servers

**Finding**: `storage.Interface.GuaranteedUpdate` is an etcd compare-and-swap and re-runs its callback on conflict.

**Decision**: Sessions are entries in `status.sessions`. Opening one runs this order, all before contacting the
kubelet:

1. Fresh (quorum) read of the request; choose the candidate that expires soonest and has capacity, ties broken by
   creation time, then name.
2. `GuaranteedUpdate`: re-check phase, expiry, scope, mode and capacity inside the callback, then append the entry.
   If this request has just filled up, try the next candidate.
3. Create the `WorkloadAccessRecording`. If that fails, remove the entry and refuse.
4. Dial the kubelet. If no stream is established, remove the entry and the empty recording.

"Established" means the kubelet accepted the upgrade. A bad container name fails earlier in `pod.ExecLocation`,
before step 1. A command that does not exist fails after the upgrade, so it **does** use the slot. If the server
crashes between steps 2 and 4 the slot stays used: the limit is never exceeded, at the cost of a refiled request.

The broker writes through the registry store in process, not over loopback HTTP, so no API exists that could be
used to forge a session.

**Alternatives considered**: One object per slot (needs a counter anyway); Lease-based locks (not exact);
checking the informer cache (the PRD approach; fails SC-006).

## R5. Request object size

**Finding**: etcd rejects requests over about 1.5 MiB by default. 1,000 sessions plus a long amendment history
can get there, and a request too big to write is a request that **cannot be revoked**.

**Decision**: At most 16 targets and 50 changes after filing per request (pending edits included). Bounded strings (reason 1 KiB, incident reference
256 B). New sessions and amendments are refused once the encoded object passes 1 MiB; ending, denying and
closing sessions are always allowed. `managedFields` for `status` are not tracked by the internal writer.

**Alternatives considered**: Separate Session and Amendment resources (more RBAC surface, and slot claims would
span objects).

## R6. Recording every streaming protocol

**Finding**: Protocols a client may use, and what the API server does today:

| Client protocol | Today | Can the API server see stream contents? |
|---|---|---|
| exec/attach over SPDY v1-v4 | raw byte proxy | no |
| exec/attach over WebSocket v1-v4 channels | raw byte proxy | no |
| exec/attach over WebSocket v5 | raw proxy to kubelet (`ExtendWebSocketsToKubelet` is GA and locked on in 1.38), else translated | only when translated |
| port-forward over SPDY | raw byte proxy | no |
| port-forward over tunnelled WebSocket | raw proxy to kubelet, else tunnelled | no |
| port-forward over legacy WebSocket | raw byte proxy | no |

**Decision**: For JIT sessions only, the API server terminates the client protocol and opens its own SPDY stream to
the kubelet:

- SPDY and WebSocket v1-v4: `k8s.io/cri-streaming`'s `ServeExec`, `ServeAttach` and `ServePortForward`, already
  used by the kubelet, with an executor that dials the kubelet through `client-go/tools/remotecommand`.
- WebSocket v5: the existing `StreamTranslatorHandler`, given an optional stream-wrapping hook. JIT sessions skip
  the "proxied to kubelet" shortcut.
- Tunnelled port-forward: `NewTunnelingHandler` around the same port-forward handler.

A wrapper on `spdy.Upgrader` reports "established" for R4. The per-connection bandwidth limit still applies.
Non-JIT sessions keep today's handlers.

**Alternatives considered**: Parsing SPDY frames from the raw proxy (fragile, six formats); recording in the kubelet
(new node behavior is out of scope, and version skew would leave gaps); forcing WebSocket v5 (breaks FR-021).

## R7. Recording format and durability

**Decision**:

- Metadata object `WorkloadAccessRecording`, one per session, named with the session's random UUID. Content is in
  `WorkloadAccessRecordingChunk` objects named `<session-uuid>-<6-digit sequence>`, created once, never updated.
- A chunk is gzip-compressed JSON Lines: `{"t":<ms since start>,"s":"i|o|e|r|c","d":"<base64>"}` for stdin, stdout,
  stderr, resize and port-forward connection events. Port-forward events carry times, port and byte counts only.
- Flush at 256 KiB uncompressed (the PRD planning input) or 2 seconds, whichever is first. Idle sessions write
  nothing.
- At most 1 MiB may wait unsaved; then the stream is paused. If the oldest unsaved data is 8 seconds old, the
  session closes and the recording is marked incomplete (FR-034 allows 10).
- A recording is `Complete` only if it was closed normally and all sequence numbers are present.

**Rationale**: 2 s flush leaves margin inside the 5 s of FR-035. Pausing bounds memory without dropping data.

**Alternatives considered**: asciicast (no stdin/stderr separation in v2, needs valid UTF-8); one growing object
(rewrites 64 MiB; hits the etcd limit); Secrets (readable by `edit`, wrong permission).

## R8. Recording storage limits - spec default changed

**Finding**: etcd's default space quota is 2 GiB. When exceeded, etcd goes read-only for the **whole cluster**.
The spec's 1 GiB cluster-wide default would allow recordings to take half of it. The spec asked planning to check this.

**Decision**: Keep 64 MiB per session and 256 MiB per namespace. **Lower the cluster-wide default from 1 GiB to
512 MiB.** All three are flags. Chunks are a separate resource, so operators can move them to their own etcd with
the existing `--etcd-servers-overrides=access.k8s.io/workloadaccessrecordingchunks#https://...` and raise the limit.
The docs recommend this for production.

Accounting: each recording holds `status.reservedBytes`, starting at 1 MiB and growing in 4 MiB steps as the session
writes, then trimmed to actual size at close. Usage is the sum of reservations from the informer.

- New session: refused if usage plus 1 MiB exceeds the namespace or cluster limit.
- Open session needing more than a shared limit allows: closed with a clear message, recording incomplete. Letting
  it continue would make the limit unbounded.
- At any limit, what the client or the container may already have received (about 1 MiB) is still stored, so nothing
  that happened in the session is missing.
- Overshoot of the shared limits is limited to one step per session that reserves within the same informer delay (normally under a second).

**Alternatives considered**: A single exact counter object (every session in the cluster contends on it); reserving
64 MiB up front (only four sessions per namespace); an informer over chunks (caches all content in memory).

**Measured** with `test/integration/workloadaccess/benchmark_test.go` (two in-process API servers for the first row, one for
the others, a local etcd, WebSocket v5, a machine shared with other heavy jobs, 2026-12-25):

| Measurement | Standing access | Recorded | Limit |
|---|---|---|---|
| Time to first output, p50 / p99 of 400 sessions | 8 ms / 32 ms | 55 ms / 217 ms | +1 s at p99 (SC-010) |
| Time until a typed character is echoed, p50 / p99 of 2,000 | 0.10 ms / 0.50 ms | 0.09 ms / 0.42 ms | not noticeable |
| etcd writes per session printing 10 lines/s | none | 0.6 per second, 640 bytes per second | none set |

The start delay comes from fresh reads of the request, its namespace and the owners of the pod, and from storing the session
slot and the recording before the kubelet is contacted. Idle sessions write nothing.

The chunk resource supports no `watch` and gets watch-cache size 0 in `DefaultWatchCacheSizes`, like Events, so
content is not held in API server memory.

## R9. Recordings: who can read and delete

**Decision**:

- `get`/`list` on `workloadaccessrecordings` and `workloadaccessrecordingchunks`. Only `admin` and the reader role
  have them. Session *metadata* that `view` may see lives on the request.
- Recordings of **node** sessions are stored in the debug namespace (R12), so namespace RBAC keeps them from team
  admins on every read path without extra filtering.
- No create or update API. Delete and deletecollection are refused before retention ends unless the caller is
  authorized for that delete **at cluster scope** or the namespace is terminating (fresh read). This holds even
  against a RoleBinding to `cluster-admin`.
- `ownerReferences` and `finalizers` are rejected on requests and recordings, on every write. Otherwise a requester
  could add a dangling owner and have the garbage collector, which has cluster-wide delete, remove the evidence.
- Deleting a recording deletes its chunks. A delete that skips reading an undecodable object always needs cluster scope.
- Retention end is `status.retainUntil` on the request, set by the API server when the request ends. If the request is
  gone (its namespace was deleted), node recordings use their own end time plus retention.

**Encryption key rotation**: chunks cannot be rewritten through the API, so operators must keep old decryption keys
until retention has passed. Documented.

**Alternatives considered**: A recording subresource (cannot be routed to another etcd); an authorizer check on
node recordings (list and watch need filtering, easy to miss a path).

## R10. Requester identity, humans, and impersonation

**Finding**: The impersonation filters replace the user in the context and keep the original only in the audit
event, which is empty when auditing is off. The built-in `edit` role can impersonate service accounts and create
their tokens.

**Decision**:

- Add `request.WithImpersonator`/`ImpersonatorFrom` to `k8s.io/apiserver` and set it in both impersonation filters
  (`impersonation.go`, `constrained_impersonation.go`). The value is set by the server and never read from headers.
- "Human" means: not a service account, no `system:` username prefix, and not in `system:serviceaccounts`,
  `system:nodes` or `system:unauthenticated`. Filing and deciding require **both** the effective and the original
  user to be human.
- Same person: usernames equal, or both UIDs non-empty and equal. Used for approver ≠ requester, against both identities.
- Owner match (opening sessions, amending, completing): username **and** UID exactly as recorded.
- JIT sessions and grant tokens are refused to impersonated callers. Otherwise a service account able to impersonate
  the engineer would open a shell recorded under the engineer's name. Terminal services use grant tokens.

**Alternatives considered**: Reading the audit event (fails open with auditing off).

## R11. Scope, targets and workload membership

**Decision**:

- `spec` is what the requester wants; `status.approvedScope` is what is enforced. On update of an active request, in
  one write: `approvedScope` becomes the overlap of old approved and new proposed scope (narrowing, immediate), and
  anything beyond it becomes `status.pendingAmendment`. Denying an amendment resets `spec` to the approved scope, so
  a later edit cannot revive the denied part.
- Approvals carry the request UID and `metadata.generation` reviewed. A mismatch is a 409 Conflict.
- The server resolves each target to a UID when filing and re-checks it at approval. A recreated workload is a
  different target. Clearing `uid` in an amendment re-resolves it, which counts as widening.

**Finding**: Pod `ownerReferences` can be written by anyone who can create pods; so can those of a ReplicaSet. UID
matching alone therefore accepts a forged pod.

**Decision**: In JIT namespaces the admission plugin stamps `access.k8s.io/controller-uid` on Pods and ReplicaSets
when the creator is the matching built-in controller identity, and strips or freezes it for everyone else. When a
namespace enters JIT mode the plugin records `access.k8s.io/mode-since` on it. A pod is covered by a workload target
only if each ownership link has a matching UID, the owner's selector matches, **and** the child is stamped or its
server-set `creationTimestamp` is before `mode-since`.

**Consequence**: Existing pods work without a restart. Pods adopted by a controller after opt-in are not covered by
the workload target and must be named directly.

**Alternatives considered**: Comparing pod spec with template (breaks with injected sidecars); blocking forged
owner references (denies something the cluster allows today).

## R12. Node targets

**Decision**:

- Approving needs `approve` on the virtual cluster-scoped resource `nodetargets.access.k8s.io`, named after the node.
  Cluster admins have it through wildcards; operators delegate with `resourceNames`. No built-in namespace role has it.
- Debug pods run in the fixed namespace `kube-workload-access`, created by the controller with Pod Security label
  `enforce: privileged` on that namespace only. The JIT label is rejected there. Cluster Pod Security defaults are
  not changed.
- The pod matches `generateNodeDebugPod` plus `sysadminProfile` in kubectl: privileged, host namespaces, `/` at
  `/host`, `nodeName` set, tolerates everything. In addition: `automountServiceAccountToken: false`, and
  `activeDeadlineSeconds` up to original approval plus 8 h. The kubelet enforces that with no controller running.
- Image comes from `--workload-access-node-debug-image`. There is no default; without it, node requests show
  `NodeAccessReady=False` with reason `DebugImageNotConfigured` as soon as they are filed.
- The controller lists debug pods and deletes any whose request is ended, missing, or no longer has that node. This is
  level-based, so a missed event or restart is harmless and no finalizer is needed.
- Authorization goes from pod UID to the request that created it. A Pod target can never match a debug pod.
- While the node target is active, the authorizer also lets the requester `get` that one debug pod. `kubectl exec` reads the
  pod before it connects, and nobody has a role in this namespace. List, other verbs, other pods and grant tokens stay refused.

**Alternatives considered**: Importing kubectl's debug package (controller depending on CLI code). The spec is
rebuilt in the controller, with a test comparing it to kubectl's output.

## R13. Grant tokens - opaque, not JWT

**Finding**: Service account tokens may carry any audience the holder asks for, so audience cannot separate the two
kinds (FR-047). Current request state must be read on each use anyway (FR-045), so self-contained claims add nothing.
Successful token authentications are cached for 10 s.

**Decision**: Token = `k8s-wag-v1.<base64url(namespace/name)>.<token id>.<256-bit random secret>`. The request stores
only id, SHA-256 of the secret, and times. Expiry is original approval plus 8 h, so extensions need no reissue.
At most 50 per request.

- The authenticator sits **outside** the token cache, and claims only tokens with this prefix. It looks up the
  informer first, then a rate-limited fresh read for tokens issued moments ago elsewhere.
- Identity: username `system:workload-access-grant:<request UID>`, with request and token id in `access.k8s.io/` extra
  keys (a reserved domain in structured authentication config). It never uses the engineer's username, so no RBAC
  given to the engineer applies.
- A guard in front of the **whole** chain denies such identities everything except `get`/`create` on `pods/exec`,
  `pods/attach` and `pods/portforward` that the WorkloadAccess authorizer allows. Without it, `system:authenticated`
  would grant discovery and self-reviews. The deny is safe for FR-003: no existing user has this identity.
- The broker re-reads the request and checks token id and expiry before each session.

`kubectl exec` first GETs the pod, which the token cannot do. Terminal services call the subresource directly.

**Alternatives considered**: JWT signed by the service account key (kind confusion, external signer support);
separate signing key (new key management with no benefit).

## R14. Failing with a retryable error

**Finding**: Authentication errors always become 401, authorizer errors become 500. `Aggregate` supports
`errors.Is` but not `errors.As`.

**Decision**: Add a sentinel error in `k8s.io/apiserver` for "state temporarily unavailable". The authentication and
authorization filters turn it into 503 with `Retry-After: 1`. The new code returns it when caches have not synced or a
fresh read fails. No existing code returns it, so existing responses do not change.

## R15. Closing sessions within 30 seconds

**Decision**: Each API server tracks the sessions it carries. A session ends on the first of: informer event showing
the request ended; a fresh poll of each request with open sessions every 10 s (covers a stalled watch); a local timer
at the last known expiry. If the poll fails, the session continues to that expiry, never past it. None of this needs the
controller. Narrowing scope does not close open sessions (FR-019).

If an API server dies, its sessions drop with it. The controller marks their entries `ServerLost` and recordings
incomplete once the server's identity Lease (`APIServerIdentity`, beta, on by default) is gone, or 1 minute after the
request ended.

## R16. Events, notifications and escalation

**Decision**: `status.history` is an append-only list written with each state change. The controller treats it as an
outbox: each entry becomes an Event with a deterministic name and, if configured, a webhook call, then its sequence
number is recorded. Delivery is at-least-once. Escalations use a counter and time, not history entries, because a
request undecided for 24 h would add 143 of them.

The hook uses a kubeconfig file (`--workload-access-notification-config`), loaded with the existing
`webhook.LoadKubeconfig`; `https` and credentials are required. It has its own queue and workers, so failures cannot
hold up expiry, node cleanup or retention.

## R17. Audit

**Finding**: Exec requests are long-running, so audit already records start (`ResponseStarted`) and end
(`ResponseComplete`). At `RequestResponse` level, response bodies are logged for every resource, including tokens.

**Decision**: Add annotations `access.k8s.io/request`, `/approver`, `/session`, `/close-reason` to session events. Add a
small registration point to `k8s.io/apiserver/pkg/audit` for resources whose bodies are never logged, and register
`workloadaccessrequests/token` and `workloadaccessrecordingchunks`. Operator policies still choose the level.

## R18. Controller

**Decision**: One `workload-access-controller` in kube-controller-manager, requiring the feature gate. It handles
lapse and expiry status, debug pods, lost sessions, retention, events, notifications and escalation. It writes
through `status`, which the registry limits to those fields, checks against the clock, and requires cluster-scope
permission for. The controller can never approve.

Every access decision computes the effective phase from timestamps, so a stopped controller never extends access.

## R19. kubectl

**Finding**: `cmdutil.FeatureGate.IsEnabled()` accepts only `true`; the spec fixes `KUBECTL_ACCESS=1`.

**Decision**: `kubectl access` in `staging/src/k8s.io/kubectl/pkg/cmd/access`, registered only when `KUBECTL_ACCESS` is
`1` or `true`. User text goes through `printers.WriteEscaped`. Replay uses an allow-list terminal filter: printable
text, newline, tab, carriage return, backspace, colors, cursor movement and erase pass; everything else (OSC, DCS,
APC, PM, SOS, device queries, mode changes, 8-bit C1) is dropped.

**Alternatives considered**: Block-list filter (misses new sequences); stripping everything (full-screen programs
unreadable).

## R20. Built-in roles

**Decision**: As in FR-051, added to `bootstrappolicy` only when the gate is on. The three new roles use the spec's
names. `admin` gains approve and revoke but not filing.

**Consequence**: RBAC stops people granting permissions they lack, so a team `admin` cannot bind
`workload-access-requester`. The operator binds it at onboarding or grants `bind` on that role. Documented.

## Open items for the owners (none block tasks)

1. The spec's [departures from the PRD](./spec.md#departures-from-the-prd) still need the PRD owners' confirmation.
2. R8 lowers the cluster-wide recording default to 512 MiB.
3. R3: sessions by people who still have standing access are not recorded.
4. R10: impersonated callers get no JIT sessions.
5. The API group, R14 and the audit hook in R17 need sig-auth and sig-api-machinery API review in the KEP.
