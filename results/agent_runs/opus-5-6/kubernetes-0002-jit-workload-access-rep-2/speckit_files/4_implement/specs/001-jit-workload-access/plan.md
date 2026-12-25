# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-jit-workload-access` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-jit-workload-access/spec.md`

## Summary

Engineers file a `WorkloadAccessRequest`, another person approves it, and ordinary `kubectl exec`, `attach` and
`port-forward` work until it ends, with every session recorded.

The approach, with reasons in [research.md](./research.md):

- A new API group, `access.k8s.io/v1alpha1`. Rules for approving, amending and keeping evidence sit in the registry,
  where no admission setting or namespace role can bypass them.
- A new `WorkloadAccess` authorizer, last in the chain, decides whether a request *could* allow a session. A **session
  broker** in kube-apiserver then re-reads the request, claims a slot atomically and creates the recording, all before
  contacting the kubelet.
- For these sessions only, kube-apiserver terminates the streaming protocol so it can record it. All other sessions
  keep today's code path.
- A controller handles node debug pods, retention, events and notifications. Expiry and revocation do not depend on it.
- Grant tokens are opaque and tied to one request. `kubectl access` ships hidden.

## Technical Context

**Language/Version**: Go 1.27.4 (`.go-version`)

**Primary Dependencies**: Already in the tree: `k8s.io/apiserver`, `client-go`, `apimachinery`, `cri-streaming`,
`streaming`, `component-base`, `kubectl`. No new third-party modules.

**Storage**: etcd through the generic registry. Recording chunks are a separate resource that can use its own etcd.

**Testing**: `make test`, `make test-integration`, e2e in `test/e2e/auth`, declarative validation tests, `make verify`

**Target Platform**: kube-apiserver and kube-controller-manager on Linux; kubectl on all platforms; no kubelet changes

**Project Type**: Kubernetes control-plane feature plus CLI command

**Performance Goals**: at most 1 s added to session start at p99 (SC-010); open sessions closed within 30 s (SC-007); no
extra work for non-JIT namespaces beyond a feature-gate and cached-label check

**Constraints**: captured data stored within 5 s, sessions closed within 10 s of recording failure; request object ≤ 1 MiB;
≤ 1 MiB unsaved data per session; Alpha, off by default; KEP approved before code freeze on 2027-02-12

**Scale/Scope**: 1,000 sessions per request; recordings 64 MiB per session, 256 MiB per namespace, 512 MiB per cluster by
default; 57 functional requirements, 8 stories

No open clarifications.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no gates. As the spec says, `AGENTS.md` governs.

| Gate (AGENTS.md) | Before research | After design |
|---|---|---|
| Generated files never edited by hand; `make update` | Pass | Pass. Generated output goes in its own commits |
| No `go mod tidy`; use the pin and vendor scripts | Pass | Pass. No new third-party modules |
| Staging is the source of truth and never imports `k8s.io/kubernetes` | Pass | Pass. API types, small apiserver hooks and kubectl are in staging; the rest is in `pkg/` and `plugin/` |
| License header on every `.go` file | Pass | Pass. Checked by `make verify` |
| Focused, reviewable changes | At risk | Justified under [Complexity Tracking](#complexity-tracking); split into the PRs below |
| Relevant tests, no trivial ones | Pass | Pass. Aimed at races, bypasses and protocols |
| Specific, actionable errors | Pass | Pass. Defined in [contracts/api.md](./contracts/api.md) |
| Lowercase one-word package names matching the directory | Pass | Pass |
| PRs disclose AI use; no mentions, `fixes #` or `Co-authored-by` in commits | Pass | Applies when submitting |

## Project Structure

### Documentation (this feature)

```text
specs/001-jit-workload-access/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md               # endpoints, errors, roles
│   ├── kubectl-access.md    # CLI
│   └── operator-config.md   # flags, hook, events, metrics, audit, migration guide contents
└── tasks.md                 # created later by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/
├── api/access/v1alpha1/                        # NEW external types
├── apiserver/pkg/
│   ├── endpoints/request/                      # WithImpersonator / ImpersonatorFrom (R10)
│   ├── endpoints/filters/                      # 503 for "state unavailable" (R14)
│   ├── endpoints/filters/impersonation/        # record the original user
│   ├── apis/apiserver/validation/              # WorkloadAccess must be last
│   ├── audit/                                  # resources whose bodies are never logged (R17)
│   └── util/proxy/streamtranslator.go          # optional stream-wrapping hook (R6)
├── client-go/                                  # generated
└── kubectl/pkg/cmd/access/                     # NEW command

pkg/
├── features/kube_features.go                   # WorkloadAccessRequests, Alpha 1.39
├── apis/access/{install,v1alpha1,validation}/  # NEW internal types, conversion, validation
├── workloadaccess/                             # NEW, shared by the parts below
│   ├── scope/                                  # effective phase, compare/narrow/widen, pod coverage
│   ├── identity/                               # human, same-person and owner checks
│   ├── grant/                                  # token format and hashing
│   ├── session/                                # broker, live-session tracking and closing
│   └── recording/                              # chunk writer, limits, format reader
├── registry/access/
│   ├── workloadaccessrequest/{,storage/}       # NEW strategy, approval, end, token, status
│   ├── workloadaccesspolicy/{,storage/}        # NEW
│   ├── workloadaccessrecording/{,storage/}     # NEW, guarded delete
│   ├── workloadaccessrecordingchunk/{,storage/}# NEW
│   └── rest/                                   # NEW storage provider
├── registry/core/pod/rest/                     # subresources.go calls the broker; NEW recorded.go
├── registry/core/rest, registry/core/pod/storage/  # pass the broker in
├── kubeapiserver/authorizer/                   # mode, base chain, grant guard
├── kubeapiserver/authenticator/                # grant authenticator outside the token cache
├── kubeapiserver/options/                      # plugin order, start-up checks
├── kubeapiserver/default_storage_factory_builder.go # no watch cache for chunks
├── controlplane/                               # build broker and provider; flags
├── controller/workloadaccess/                  # NEW controller, with config/
└── printers/internalversion/                   # table columns

plugin/pkg/
├── auth/authorizer/workloadaccess/             # NEW
├── auth/authorizer/rbac/bootstrappolicy/       # roles, controller permissions
├── auth/authenticator/token/workloadaccess/    # NEW
└── admission/workloadaccess/                   # NEW label guard, provenance stamps

cmd/kube-apiserver/app/                         # aggregator priority, options
cmd/kube-controller-manager/                    # descriptor, name, options
hack/lib/init.sh                                # add access.k8s.io/v1alpha1 to the group list
test/integration/workloadaccess/                # NEW
test/integration/etcd/data.go                   # storage fixtures
test/declarative_validation/access/             # NEW
test/e2e/auth/                                  # NEW workloadaccess.go
```

**Structure Decision**: Follow the layout of the newest comparable feature, `lifecycle.k8s.io` (types, registry, controller,
integration tests). Code used by more than one component goes in `pkg/workloadaccess`, working on `v1alpha1` types so the
controller and authorizer can use it with informer objects; the registry converts at its boundary.

## Design

### Opening a session

```text
request ─► authentication ─► grant guard ─► authorizers … WorkloadAccess (last) ─► admission ─► Connect()
                                                                                          │
      namespace neither JIT nor debug, or base chain allows ── yes ──► today's handlers, unchanged
                                                                                          │ no
      broker: fresh read ─► claim slot (CAS) ─► create recording ─► dial kubelet ─► stream + record
              │ refuse            │ next candidate     │ return slot     │ return slot       │
              └─ 403 / 503        └─ or 403            └─ 503            └─ error            └─ close within
                                                                                                30 s of the end
```

The authorizer uses caches and is only a first filter; the broker's fresh read decides. A stale cache can delay access after
approval for a moment, but cannot extend it after revocation.

### Defenses to keep during implementation

Each closes a specific bypass found during design. Each needs a negative test.

| Bypass | Defense | Ref | Test in `test/integration/workloadaccess` |
|---|---|---|---|
| `edit` holder impersonates a service account to approve, or a service account impersonates a human | check effective and original identity | R10 | `TestFileAndDecide` (filing is refused, approval is refused) |
| Requester adds a dangling owner so garbage collection deletes the evidence | reject `ownerReferences` and `finalizers` | R9 | `TestNamespaceAdministratorCannotForgeState/owner_references_and_finalizers` |
| Namespace RoleBinding to `cluster-admin` edits status or deletes recordings | require cluster scope for these | R9, R18 | `TestNamespaceAdministratorCannotForgeState/status`, `TestEarlyDeletion` |
| JIT label changed through `namespaces/status` | guard covers all namespace writes | data model | `TestNamespaceAdministratorCannotForgeState/label` |
| Pod or ReplicaSet forges an owner to join a target | server-set stamps, UIDs at every link | R11 | `TestForgedWorkload` |
| Denied widening returns with a later edit | reset `spec` on denial | R11 | `TestAmend/deny` |
| Engineer's RBAC leaks through a grant token | separate identity and guard before all authorizers | R13 | `TestTokenIsolation` |
| Cached token success outlives revocation | authenticator outside the cache, broker re-reads | R13 | `TestGrantToken/follows_the_request` |
| WebSocket v5 goes straight to the kubelet, unrecorded | JIT sessions never use that shortcut | R6 | `TestCommandProtocols` |
| Request grows until it can no longer be revoked | caps, with ending always allowed | R5 | `TestEndLargeRequest`, `TestAmend/too_many_changes` |
| Recordings fill etcd and stop the cluster | bounded reservations, separate etcd option | R8 | `TestRecordingLimits` |
| Tokens or recordings copied to audit logs | bodies never logged | R17 | `TestTokenIsNotDisclosed`, `TestNoContentInAudit` |

### Rollback and version skew

- **Mixed API servers during upgrade**: an old server lacks the authorizer, so it refuses JIT sessions. This fails closed.
  Turn on JIT namespaces only after all servers have the feature; the docs say so.
- **Gate turned off**: requests grant nothing after restart; restarting drops open sessions. Debug pods end at their own
  deadline. Stored objects remain in etcd until the feature is on again or the operator removes them; docs give the steps.
- **Older kubectl** works for sessions; only `kubectl access` is new. Kubelets need no change.

## Delivery

Each PR leaves the tree working with the gate off. Generated files are in separate commits.

| # | PR | Stories |
|---|---|---|
| 0 | KEP in `kubernetes/enhancements`, with the spec's PRD departures and the [open items](./research.md#open-items-for-the-owners-none-block-tasks) | all |
| 1 | Generic apiserver hooks: impersonator context, 503 sentinel, audit body omission, stream-wrapping hook | groundwork |
| 2 | Gate, API types, validation, registry for all four resources, roles | 1, 3 |
| 3 | `WorkloadAccess` admission plugin and `pkg/workloadaccess/{scope,identity}` | 1 |
| 4 | Recording writer, broker, recorded streaming, authorizer, session closing | 1, 2, 3, 5 |
| 5 | Controller: status, lost sessions, retention, events | 2, 3 |
| 6 | `kubectl access`, including replay | 1-5 |
| 7 | Amendments | 4 |
| 8 | Grant tokens | 6 |
| 9 | Node targets | 7 |
| 10 | Notification hook and escalation | 8 |
| 11 | e2e, load tests, website docs with the migration guide | all |

PRs 1-6 are the smallest useful Alpha. Until 7-9 merge, the server **rejects** amendments to active requests that widen
scope, token issue and Node targets, so nothing half-built can grant access. PRs 9 and 10 can move to the next release if
review time runs short, as the spec ranks them P3.

### Test strategy

- **Unit**: scope comparison as a property test (approved scope never grows without approval); identity matrix; chunk writer
  under slow and failing storage; replay filter with fuzzing; debug pod against kubectl's.
- **Integration**, with two API servers on one etcd and a fake kubelet: slot races, closing, all protocols, every bypass
  above, retention and namespace deletion, token isolation across all discovered resources.
- **e2e**: real sessions, node debugging and Pod Security, disabled-gate behavior.
- Security-critical negative tests land in the same PR as the code they cover.

### Main risks

| Risk | Response |
|---|---|
| API and security review not finished by 2027-02-12 | open the KEP first; PRs 9 and 10 can slip |
| PRD owners reject a departure | scope, escalation and node approval are isolated; confirm before PR 2 |
| Terminating streams changes behavior (exit codes, resize, half-close) | compatibility tests compare recorded and direct sessions per protocol |
| Extra etcd load from recordings | 2 s batching, no idle writes, separate etcd; measure in PR 11 |
| Generic apiserver changes affect other servers | all opt-in, no behavior change without the new callers |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Large change across many components | One feature spans API, authorization, streaming, controller and CLI | An add-on cannot claim slots or record inside the streaming path, so it could not meet FR-021, FR-023 or FR-034. Split into 11 PRs instead |
| Edits to generic `k8s.io/apiserver` | The original user, retryable failures and audit bodies are handled only there | Workarounds in `pkg/` would fail open, for example when auditing is off |
| Four resources rather than two | Metadata, content and policy need different permissions and storage | Recordings inside the request would exceed etcd limits and be readable by `view` |
| Authorizer plus broker | Authorizers must have no side effects (`can-i` uses them) | Claiming in the authorizer would use slots for permission checks |
