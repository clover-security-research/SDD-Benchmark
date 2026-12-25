# Implementation Plan: Cross-Namespace Secret Sharing

**Branch**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-cross-namespace-secret-sharing/spec.md`

## Summary

Add an alpha API group, `sharing.k8s.io/v1alpha1`, and a controller in kube-controller-manager that copies owner-approved Secrets into consuming namespaces. The API server checks requesters when exports and imports are created. The controller re-reads the export live before every write, after reading the source, so revoking a consumer and then rotating cannot leak the new value. Clusters share through one authenticated subresource; peers never read each other's Secrets directly.

## Needs sign-off

Spec departures D1 to D12 are still unconfirmed. Planning adds these points:

1. **Partial TLS exports fail.** Kubernetes rejects a `kubernetes.io/tls` Secret without `tls.key`, so sharing only `tls.crt` from one reports `SecretTypeKeysMissing`. It works from an `Opaque` source or as a permitted ConfigMap ([R13](research.md#r13-secret-types-that-require-keys)).
2. **Copies have no ownerReference.** Garbage collection could otherwise delete them during a rollback. The cost is a finalizer: running the API without the controller blocks import and namespace deletion ([R6](research.md#r6-cleanup-without-ownerreferences)).
3. **All JWT users gain two `user.Extra` entries** (verified issuer and subject) when the gate is on. This is how the server proves which peer workload is calling ([R10](research.md#r10-peer-authentication)). SIG Auth should review it.
4. **Connected clusters need unique ServiceAccount issuers.** Clusters using the common default must change theirs first.
5. **Remote imports cannot report `ExportMissing`**, because the peer must not distinguish it from being unlisted ([R12](research.md#r12-refusals-and-failure-reasons)).

## Technical Context

**Language/Version**: Go 1.27.4 (`.go-version`)

**Primary Dependencies**: Existing in-tree libraries only: `k8s.io/apiserver`, `client-go`, `component-base`, `controller-manager`, `kubectl`. No `go.mod` changes expected.

**Storage**: etcd through the generic registry. `SharedDataRequest` is never stored. Copies use existing Secret and ConfigMap storage.

**Testing**: `make test`, `make test-integration` with real API servers and etcd, declarative validation tests, e2e in `test/e2e/auth`

**Target Platform**: Kubernetes control plane on Linux; `kubectl` on all supported platforms

**Project Type**: In-tree API, controller and CLI

**Performance Goals**: Local delivery p99 under 60 s with 5,000 consumers on one export; remote under 2 minutes

**Constraints**: Alpha, off by default; no Secret values outside Secret/ConfigMap data and the peer response; nothing deleted on rollback; no new full-cluster informers

**Scale/Scope**: 5,000 consumers per export; 4,100 adopted copies in one migration; 3 persisted kinds, 1 virtual kind, 1 controller

**Prerequisites**: `DefaultKubeBinaryVersion` at 1.39 ([R16](research.md#r16-version-prerequisite)); an approved KEP before enhancements freeze on 2027-02-05

No unresolved clarifications remain.

## Constitution Check

`.specify/memory/constitution.md` is an unfilled template and sets no gates. The gates below come from `AGENTS.md`.

| Gate | Before research | After design |
|---|---|---|
| Generated files are not hand-edited | Pass | Pass: types and tags are written, then `make update` |
| No manual `go.mod` or `go.work` changes | Pass | Pass: no new dependencies |
| Staging never imports `k8s.io/kubernetes` | Pass | Pass: the authenticator change is an `oidc.Options` boolean set from `pkg/kubeapiserver`, so staging does not read the gate |
| License header on every `.go` file | Pass | Pass |
| Focused, reviewable changes | At risk | Pass with the commit split below |
| Relevant tests, no trivial ones | Pass | Pass: see [quickstart.md](quickstart.md) |
| Actionable errors | Pass | Pass: see the [contracts](contracts/api.md) |
| Package names: lowercase single word matching the directory | Pass | Pass: `sharing`, `secretsharing`, `secretexport`, `secretimport`, `secretsharingpeer` |

## Project Structure

### Documentation (this feature)

```text
specs/001-cross-namespace-secret-sharing/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── shared-data.md
│   └── operator-and-cli.md
└── tasks.md                 # created by /speckit-tasks
```

### Source Code (repository root)

```text
# API
staging/src/k8s.io/api/sharing/v1alpha1/         # NEW: doc.go, register.go, types.go
pkg/apis/sharing/                                # NEW: internal types, install, v1alpha1, validation
pkg/features/kube_features.go                    # CrossNamespaceSecretSharing, alpha 1.39
hack/lib/init.sh                                 # group registration
cmd/kube-apiserver/app/aggregator.go             # group priority
pkg/controlplane/instance.go                     # provider, disabled-by-default list, Extra settings
pkg/printers/internalversion/printers.go         # table columns

# API server behaviour
pkg/util/secretsharing/                          # NEW: consumer evaluation, key computation, markers, settings
pkg/registry/sharing/rest/                       # NEW: storage provider
pkg/registry/sharing/secretexport/               # NEW: strategy; storage/ has authorizing REST, status, shareddata
pkg/registry/sharing/secretimport/               # NEW: strategy; storage/ has authorizing REST, status
pkg/registry/sharing/secretsharingpeer/          # NEW: strategy and storage
cmd/kube-apiserver/app/options/                  # shared flags
staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go   # verified iss/sub extras
staging/src/k8s.io/apiserver/pkg/authentication/user/user.go               # the two key constants
pkg/kubeapiserver/authenticator/config.go        # enables the option when the gate is on

# Controller
pkg/controller/secretsharing/                    # NEW: queues, import, push, status, metrics
pkg/controller/secretsharing/peer/               # NEW: token source, HTTP client, failure categories
pkg/controller/secretsharing/config/             # NEW: component config
pkg/controller/apis/config/                      # embeds the config
staging/src/k8s.io/kube-controller-manager/config/v1alpha1/types.go
cmd/kube-controller-manager/names/controller_names.go
cmd/kube-controller-manager/app/{controller_descriptor.go,sharing.go}
cmd/kube-controller-manager/app/options/         # KCM flags

# Permissions, CLI and audit
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/{policy.go,controller_policy.go,namespace_policy.go}
staging/src/k8s.io/kubectl/pkg/cmd/create/{create_secretexport.go,create_secretimport.go}   # NEW
staging/src/k8s.io/kubectl/pkg/describe/describe.go
cluster/gce/gci/configure-helper.sh              # audit rule

# Tests
test/integration/secretsharing/                  # NEW, including two-server and scale tests
test/integration/etcd/data.go
test/declarative_validation/sharing/             # NEW
test/e2e/auth/secretsharing.go                   # NEW
```

**Structure Decision**: Follow the layout of `lifecycle.k8s.io`, the latest alpha group. `pkg/util/secretsharing` is shared so that the API server and controller cannot disagree about who is a consumer.

`namespace_policy.go` registers its roles in `init()`, before gates are parsed. The gated token Role must be added when `NamespaceRoles()` is called.

## Design Overview

### Controller

| Queue | Key | Triggered by |
|---|---|---|
| Imports | import | Import, export (by reference), source Secret, target, namespace; timer for remote imports |
| Push | export and namespace | Export, source Secret, namespace, target |
| Export status | export | Any outcome, coalesced to one write per 10 s |

Everything resyncs every 10 minutes. For each local or pushed copy:

1. Find the export and source name in cache, then read the source.
2. GET the export live. Stop unless the UID matches the binding.
3. GET the namespace live if labels matter. Evaluate consumers, exclusions, trusted keys and push rules.
4. Compute keys from the live export. Any failure means no write.
5. Add the finalizer (imports), then create, update or adopt with preconditions. `AlreadyExists` and conflicts requeue and never overwrite.
6. Record status.

**Steps 1 and 2 must not be reordered** ([R3](research.md#r3-authorization-at-delivery)). Remote imports replace steps 1 to 3 with a peer fetch, where the serving cluster applies the same order.

### Security invariants

| Invariant | Enforced by | Requirements |
|---|---|---|
| No delivery without current owner consent | Live check before each write or response | FR-005, FR-006, FR-023 |
| Requesters cannot use the controller to exceed their own access | Checks in REST storage | FR-002, FR-010 |
| An import follows only its original export | Server-set UID, checked on every delivery | FR-012 |
| No unrelated object is overwritten or deleted | Ownership proof and preconditions | FR-019 to FR-021, FR-025 |
| Only a peer's sharing controller gets data | Verified issuer and subject extras | FR-029 |
| Credentials reach only registered addresses | Per-peer audience and explicit redirects | FR-028, FR-030 |
| Existence of exports is not revealed | Identical refusals | FR-011, FR-013, FR-031 |

Unit tests cover the evaluator and state logic. Every row also needs an integration test.

## Delivery Sequence

Each step is a reviewable commit or PR, with generated output in its own commit.

1. API types, validation, gate, registration and generated code.
2. Evaluator, authorizing storage, API server flags and default roles.
3. Controller: local import, rotation, revocation and cleanup (US1, US2). **This is the smallest useful release.**
4. Status, events, metrics, `kubectl` create and describe (US4).
5. Push and adoption (US3), then the scale test.
6. ConfigMap representation (US5) and bootstrap (US7).
7. Peers: authenticator extras, `shareddata`, audit rule, peer client (US6).
8. e2e tests, and operator documentation for FR-041 in `kubernetes/website`.

US6 can move to a later alpha without changing the others. If it does, leave `spec.consumers.remote`, `spec.sourceCluster` and `SecretSharingPeer` out of the types rather than shipping inert fields.

## Risks

| Risk | Mitigation |
|---|---|
| 600 QPS from one controller strains small control planes | The rate scales with KCM's `--kube-api-qps`; workers are configurable; measure in the scale test |
| Finalizers block namespace deletion if the controller is down | Document disabling API and controller together; test cleanup in a terminating namespace |
| Flags differ between API server and KCM | KCM always enforces its own at delivery |
| Operator trusts a label that teams can set | Metadata-name is the only default; documentation gives an admission policy example |
| A replicator and the controller fight over a copy | Migration guide stops the replicator first; repeated drift is visible in events |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Change size exceeds "focused" | New API, controller, CLI and peer protocol are all in the spec | Splitting into separate features would leave exports with no consumer; the sequence above keeps each step reviewable |
| Change to the shared JWT authenticator | FR-029 requires proof of the caller's original identity | Usernames and operator-mapped extras can be collapsed by configuration |
| Finalizer instead of ownerReference | FR-040 forbids losing copies on rollback | GC treats an unserved API as a deleted owner |
