# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-jit-workload-access` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-jit-workload-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a built-in request/approve workflow for time-bound `exec`, `attach` and `port-forward` access in
operator-opted-in namespaces, with every session recorded (Alpha, gate `WorkloadAccessRequests`, off by
default).

Technical approach, in one paragraph: a new API group `access.k8s.io/v1alpha1` carries
`WorkloadAccessRequest` (spec = what the requester asks, `status.approved` = what is in force) with
action subresources for approval, revocation, credential issue and recording read, plus namespace and
cluster policy kinds. A new `WorkloadAccess` authorizer mode gives the requester an advisory allow; the
authoritative decision is **session registration** inside the pod `Connect` handlers — a quorum read and
compare-and-swap status write that appends the session before any stream starts, which is what makes
expiry, revocation, coverage and session limits exact across API servers. Registered sessions are
terminated in the API server and teed into size-bounded recording chunks in etcd; each API server closes
the sessions it carries within 30 s of losing coverage. Terminal-service credentials are opaque tokens
confined at authentication to session opens and validated against the live request on every use. A
kube-controller-manager controller handles lapse, expiry bookkeeping, node debugging pods, retention,
events and notifications; an admission plugin handles opt-in protection, policy, tamper-resistance and
controller-ownership stamps; `kubectl access` is the client.

All decisions and their reasons are in [research.md](./research.md) (R-01 … R-33).

## Technical Context

**Language/Version**: Go 1.27 (repository `go.mod`); tree is at Kubernetes 1.38 development, feature targets 1.39 (research R-29)

**Primary Dependencies**: In-tree only — `k8s.io/apiserver` (generic registry, authn/authz interfaces, admission, stream translator/tunnel in `pkg/util/proxy`), `k8s.io/apimachinery` (httpstream/spdy, wsstream), `k8s.io/client-go` (generated clients/informers), `k8s.io/component-base` (feature gates, metrics), `k8s.io/kubectl` (cobra command group). No new vendored modules; `go.mod`/`go.work` untouched.

**Storage**: etcd through the generic registry for the three kinds; recording chunks through a non-served storage resource from the same storage factory (research R-20)

**Testing**: `make test` (unit, next to each package), `make test-integration WHAT=./test/integration/workloadaccess` (real API server + etcd, two API servers for cross-server cases), e2e in `test/e2e/auth` behind `[Feature:WorkloadAccessRequests]`, `make verify`

**Target Platform**: kube-apiserver, kube-controller-manager, kubectl; Linux control plane. No kubelet or node-side change (spec non-goal)

**Project Type**: Feature inside the Kubernetes monorepo: API group + API server plugins + controller + CLI

**Performance Goals**: File → approve → first prompt under 2 min (SC-001), of which server-side session admission adds one quorum GET and one status write (target p99 < 250 ms on a healthy etcd); no measurable change to request latency outside opted-in namespaces; zero added work when the gate is off

**Constraints**: Fail closed whenever request state cannot be confirmed (FR-032); open sessions closed ≤ 30 s after loss of coverage on every API server (FR-030); session limits exact under concurrency (FR-029); no session unrecorded (FR-042); recording ≤ 8 MiB stored per session and ≤ 512 MiB cluster-wide by default (R-20); request object bounded (≤ 256 sessions, R-15); behaviour byte-for-byte unchanged with the gate off or in namespaces not opted in (FR-001, FR-002)

**Scale/Scope**: Designed for hundreds of concurrently active requests and low thousands of sessions per day per cluster; 3 new kinds, 5 subresources, 1 authorizer, 1 authenticator, 1 admission plugin, 1 controller, 1 kubectl command group, ~64 functional requirements

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template, so it defines no principles or gates
(research R-28). The gates below are the repository's binding rules from `AGENTS.md` and Kubernetes API
conventions; they are what a reviewer will hold the change to.

| # | Gate | Before research | After design |
|---|------|-----------------|--------------|
| G1 | Generated files (`zz_generated.*`, `generated.pb.go`, OpenAPI, clients, applyconfigurations, feature lists) are produced by `make update`, never hand-edited | PASS | PASS — plan lists them as generated outputs only |
| G2 | `go.mod`/`go.work` not edited by hand; no `go mod tidy` | PASS | PASS — no new dependencies |
| G3 | Staging is source of truth; nothing under `staging/` imports `k8s.io/kubernetes` | PASS | PASS — API types and kubectl in staging use only staging modules; kubectl re-implements the small diff/sanitise helpers instead of importing `pkg/` |
| G4 | License boilerplate on every new `.go` file | PASS | PASS (task-level requirement) |
| G5 | New behaviour is feature-gated, off by default, and inert when off | PASS | PASS — gate + alpha API group; every hook returns early when the gate is off |
| G6 | Focused, reviewable changes; meaningful tests, no coverage filler | PASS | PASS with note — the feature is large; it is split into independently mergeable slices (see Structure Decision) |
| G7 | Packages lowercase, single word, matching directory | PASS | PASS — `access`, `workloadaccess`, `workloadaccessrequest`, … |
| G8 | Comments explain why; errors are specific and actionable | PASS | PASS — stable error wording is part of the contracts |
| G9 | Security-sensitive decisions fail closed | PASS | PASS — R-09, R-12, R-13, R-17, R-21 |

No violations requiring justification. Deviations from the spec's literal text (not from the gates) are
listed under Complexity Tracking so they are visible in one place.

## Project Structure

### Documentation (this feature)

```text
specs/001-jit-workload-access/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md                 # REST resources, subresources, errors, component settings
│   ├── authorization.md       # Roles, virtual checks, authorizer, audit, events, metrics
│   ├── recording-format.md    # Recording stream
│   └── kubectl.md             # kubectl access
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/access/v1alpha1/          # NEW external types, register.go, doc.go (+ generated)
pkg/apis/access/                                 # NEW internal types, install/, v1alpha1/ (defaults, conversion), validation/
pkg/registry/access/
├── rest/                                        # NEW storage provider for the group
├── workloadaccessrequest/                       # NEW strategy (requester stamping, own-request check, narrowing)
│   └── storage/                                 # NEW REST + status, approval, revocation, credential, recording
├── workloadaccesspolicy/                        # NEW
├── clusterworkloadaccesspolicy/                 # NEW
└── recordingchunk/                              # NEW non-served chunk store

pkg/workloadaccess/                              # NEW shared server-side logic (no API machinery wiring)
├── identity/                                    # SamePerson, refused approver classes, credential identity
├── terms/                                       # narrowing/widening classification, diff, expiry arithmetic
├── coverage/                                    # does request R cover (user, pod, access type) now
├── policy/                                      # effective policy combination and checks
├── token/                                       # credential format, hashing
├── session/                                     # SessionGate: registration, live-session table, 30 s closer
└── recording/                                   # frame encoding, chunk writer, budget, recording stream handlers

plugin/pkg/auth/authorizer/workloadaccess/       # NEW authorizer mode
plugin/pkg/auth/authenticator/workloadaccess/    # NEW credential request authenticator
plugin/pkg/admission/workloadaccess/             # NEW admission plugin
pkg/controller/workloadaccess/                   # NEW controller (+ config/ for its options)

pkg/registry/core/pod/rest/subresources.go       # CHANGED: call SessionGate; recording handlers for registered sessions
pkg/registry/core/pod/storage/                   # CHANGED: plumb SessionGate
staging/src/k8s.io/apiserver/pkg/util/proxy/     # CHANGED: stream-wrapping hook on the translator; port-forward stream proxy
staging/src/k8s.io/apiserver/pkg/apis/apiserver/ # CHANGED: authorizer type validation
pkg/kubeapiserver/authorizer/                    # CHANGED: modes + config wiring, suppression marker
pkg/kubeapiserver/authenticator/config.go        # CHANGED: add credential authenticator ahead of the token union
pkg/kubeapiserver/options/                       # CHANGED: plugin registration/order, recording flags
pkg/controlplane/                                # CHANGED: install group, system namespace, chunk sweeper post-start hook
pkg/features/kube_features.go                    # CHANGED: gate
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/ # CHANGED: roles, controller role (+ testdata)
pkg/printers/internalversion/printers.go         # CHANGED: table columns
cmd/kube-controller-manager/app/, names/         # CHANGED: controller registration, flags
staging/src/k8s.io/kube-controller-manager/config/ # CHANGED: controller configuration type

staging/src/k8s.io/kubectl/pkg/cmd/access/       # NEW kubectl access …
staging/src/k8s.io/kubectl/pkg/cmd/cmd.go        # CHANGED: register behind KUBECTL_ACCESS
staging/src/k8s.io/kubectl/pkg/describe/         # CHANGED: describer

# Generated by `make update` (never hand-edited)
staging/src/k8s.io/client-go/{kubernetes,informers,listers,applyconfigurations}/…/access/v1alpha1/
api/openapi-spec/, api/discovery/, pkg/generated/openapi/
test/compatibility_lifecycle/reference/versioned_feature_list.yaml

test/integration/workloadaccess/                 # NEW integration suite (incl. adversarial cases)
test/e2e/auth/workload_access.go                 # NEW e2e, [Feature:WorkloadAccessRequests]
```

**Structure Decision**: Follow the layout every built-in API group uses (`staging/src/k8s.io/api/<group>`,
`pkg/apis/<group>`, `pkg/registry/<group>`, `plugin/pkg/{auth,admission}`, `pkg/controller/<name>`,
`staging/src/k8s.io/kubectl/pkg/cmd/<name>`). The decision logic that must be identical in the authorizer,
the session gate, the registry and the controller lives once in `pkg/workloadaccess/*` as pure functions,
so each rule in the spec has one implementation and one unit-test home.

Mergeable slices, in dependency order (each leaves the tree green and the feature inert until the last):

1. Gate, API types, validation, registry for the three kinds, generated code, printers, RBAC roles.
2. Approval/revocation subresources, requester stamping, own-request check, narrowing, policy admission,
   opt-in and status/delete protection → US2, US4, US5 at the API level.
3. Authorizer mode, coverage, controller-owner stamps, `SessionGate` registration and standing fallback,
   live-session closing → US1 (sessions admitted, limits exact; recording stubbed as "refuse").
4. Recording: stream termination, chunk store, budgets, `/recording`, retention clean-up → US3; removes the
   stub so sessions actually open.
5. Controller: lapse, expiry, events, escalation, notifications, metrics, retention → US8.
6. Terminal-service credentials → US7.
7. Node targets and node debugging environment → US6.
8. `kubectl access` → FR-062 (can proceed in parallel from slice 2).

Slice 3 deliberately cannot grant a usable session before slice 4 lands, so there is never a commit in
which request sessions run unrecorded.

## Design overview

### Where each requirement is enforced

| Concern | Enforced in | Requirements |
|---------|-------------|--------------|
| Feature off / namespace not opted in → no change | Early returns on gate and namespace label in authorizer, admission, `SessionGate` | FR-001 – FR-003 |
| Opt-in is cluster-level | Admission: cluster-scoped `set-access-mode` check | FR-002 |
| Requester identity, immutability, own-request amendments | Registry strategy (`PrepareForCreate`, `ValidateUpdate` with context user) | FR-005, FR-020 |
| Shape, bounds, safe text | `pkg/apis/access/validation` | FR-006 – FR-010, FR-047 |
| Policy on create and amend | Admission plugin + `policy` package; re-checked at approval | FR-011, FR-056 – FR-058 |
| Approval rules | `/approval` handler + `identity`, `terms` | FR-012 – FR-018, FR-022, FR-023, FR-034 |
| Narrowing immediate, widening pending | Strategy `PrepareForUpdate` + `terms` | FR-021, FR-024 |
| Tamper-resistance | Admission cluster-wide checks; no write endpoint for chunks; RBAC defaults | FR-019, FR-044, FR-055 |
| Who may open a session | Authorizer (advisory) + `SessionGate` registration (authoritative) + `coverage` | FR-007, FR-027 – FR-032 |
| Closing sessions | `session` live table: timer, informer, 10 s quorum re-check | FR-024, FR-030 |
| Recording and its limits | `recording` + recording stream handlers | FR-040 – FR-042, FR-046 |
| Recording read, replay safety | `/recording` handler; `kubectl access replay` sanitiser | FR-039, FR-043, FR-047 |
| Retention | Controller deletes request; API server delete hook + sweeper drop chunks | FR-045 |
| Credentials | `/credential` handler, authenticator, authorizer deny, `SessionGate` no-fallback | FR-048 – FR-053 |
| Node targets | Policy, `/approval` node checks, controller pod lifecycle, admission on `kube-workload-access` | FR-033 – FR-039 |
| Notifications, escalation | Controller | FR-025, FR-059 – FR-061 |
| Audit and metrics | Audit annotations in `SessionGate` and handlers; component metrics | FR-004, FR-063, FR-064 |
| CLI | `kubectl access` | FR-062 |

### Session open, step by step

1. Authentication. A `k8s-wa-v1.` bearer token is handled only by the credential authenticator and only on
   session paths (R-17).
2. Authorization. `WorkloadAccess` allows from cache if the caller's own active request covers the pod and
   access type; otherwise the rest of the chain decides.
3. `Connect` → `SessionGate`: register under the covering request (quorum read, validate everything by
   current state and clock, CAS-append the session) or fall back to a suppressed re-authorization for
   standing permission; credentials never fall back (R-12).
4. Registered session: recording handler terminates the client WebSocket, dials the kubelet, tees frames
   to the chunk writer, registers itself in the live table (R-19 – R-21).
5. Close: client, target, expiry timer, informer event, 10 s re-check, recording failure or size limit;
   then the session entry is completed in status (R-13).

### Failure behaviour

| Failure | Result |
|---------|--------|
| etcd unreachable at session open | Session refused (`request state could not be confirmed`) |
| etcd unreachable mid-session | Session closed within 20 s, `Incomplete` |
| Request informer stalled | 10 s quorum re-check still closes sessions |
| Controller down | Expiry/lapse still enforced by clock; node pods die by `activeDeadlineSeconds`; phases, events and retention catch up later |
| API server crash | Its streams drop; controller marks sessions `Incomplete: CarrierLost` |
| Notification endpoint down | Dropped; nothing waits on it |
| `WorkloadAccess` authorizer not configured or misordered | No request sessions are granted, or attribution falls to standing permission first; nothing is over-granted |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate violations. The table records where the design is more complex than, or departs from, the literal
spec, and why — for confirmation by the spec owners.

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|-------------------------------------|
| Authoritative check in `Connect` in addition to the authorizer (R-12) | Exact session limits and fail-closed expiry across API servers | An authorizer alone decides from cache and cannot count |
| Request sessions need WebSocket clients (R-19) | API server must parse streams to record them | Tunnelled SPDY is opaque; node-side recording is a non-goal |
| Per-session recording default 8 MiB and a 512 MiB cluster budget instead of the assumed 64 MiB (R-20) | Recordings live in etcd | 64 MiB × a few dozen sessions exhausts a default etcd quota |
| Service accounts cannot approve unless the operator lists them (R-08) | Namespace admins can mint a second identity for themselves | Username/UID comparison alone is bypassed by a self-bound ServiceAccount |
| Controller-owner stamp; pre-existing pods not covered by workload targets until recreated (R-14) | Labels and ownerReferences are forgeable | Selector/ownerRef matching covers pods that "merely claim the relationship" |
| Node debugging pods in system namespace `kube-workload-access` (R-25) | Must be unreachable through namespace permissions, exemption limited to these pods | A pod in the team namespace is under namespace admin control |
| `maxSessionLimit` policy field beyond FR-056's four (data-model) | US5 requires mandating *one* session; "limit required" alone lets a requester ask for 1000 | Without it the compliance rule in US5 is unenforceable |
| Extra role `workload-access-approver` and command `kubectl access amend`/`shell`/`credential` (R-32, R-30) | Leads need approval rights without `admin`'s standing exec; the stories need a client for amend, node shell and credential | Omitting them leaves stories without a usable path |
| `KUBECTL_ACCESS` accepts `1` and `true` (R-30) | Spec says `=1`, repository convention is `true` | Either alone surprises someone |
| Opaque stored-hash credential rather than a signed token (R-16) | Must not be acceptable as any other credential type | A JWT from the cluster's issuer key could be honoured elsewhere |
