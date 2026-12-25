# Implementation Plan: Cross-Namespace Secret Sharing

**Branch**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-cross-namespace-secret-sharing/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Phase 0 decisions are in [research.md](./research.md). Phase 1 design is in [data-model.md](./data-model.md), [contracts/sharing-api.md](./contracts/sharing-api.md), [contracts/remote-read.md](./contracts/remote-read.md), and [quickstart.md](./quickstart.md).

## Summary

Add an alpha, feature-gated API, `sharing.k8s.io/v1alpha1`, with two kinds: `SecretExport` (owner side, in the owner's namespace) and `SecretImport` (consumer side). A controller in kube-controller-manager keeps consumer copies in sync with the source Secret, using one render path for pull imports and push copies. Create-time admission rejects consumers the owner has not allowed. Remote peer reads are a separate, later phase. The approach follows the in-tree pattern used by recent alpha APIs (`evictionrequest`, `storagemigration`): types in staging, internal types and registry in `pkg/`, a controller under `pkg/controller/`, admission under `plugin/pkg/admission/`, and a feature gate in `pkg/features/`.

## Technical Context

**Language/Version**: Go, version as declared in `go.mod` (currently `go 1.27.0`)

**Primary Dependencies**: In-repo packages only: `k8s.io/apimachinery`, `k8s.io/apiserver` (registry, admission), `k8s.io/client-go` (informers, workqueue, event recorder). No new third-party dependency is planned.

**Storage**: etcd through the standard registry store. Local copies are ordinary Secrets and ConfigMaps. No new encryption layer and no change to the storage format (FR-043).

**Testing**: `go test` through `make test WHAT=...`; integration tests through `make test-integration WHAT=./test/integration/sharing`; `make verify` for boilerplate, generated-file, and API checks.

**Target Platform**: Linux control plane: kube-apiserver (API, admission) and kube-controller-manager (controller). Peer reads (phase F) use the same kube-apiserver on the peer side.

**Project Type**: In-tree Kubernetes API group plus controller and admission plugin (cluster platform component).

**Performance Goals**: Local rotation to consumers in 60 s at p99 (FR-018, SC-001). Peer rotation in 2 min (SC-002). Remote refresh at least every 60 s by default (FR-019). Namespace label changes reflected within 60 s; resync backstop at 10 min (FR-026).

**Constraints**:
- Alpha, gated off by default (FR-039, FR-044).
- Stopping sync must not remove copies (FR-040).
- Removing a consumer never removes or stops updating its copy (FR-021, FR-027).
- Failures never write a partial copy (FR-029, FR-030).
- Remote values are returned only to an authenticated, listed peer; identity comes from the transport, not the request (FR-031, FR-032).
- The remote-read capability is never granted in a user-facing role (FR-038).

**Scale/Scope**: Corvel pilot: about 4,100 namespaces, with push exports fanning out to labelled namespaces. Brightwave: multi-cluster fleet, phase F only. Hollin: pilot on templates that already carry the accept-push label. A single export may have thousands of push targets, so fan-out must be batched through informers, not per-namespace polling.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its principles are placeholders (`[PRINCIPLE_1_NAME]` and so on). It has no enforceable principles, so the gates below are evaluated against the repository rules in `AGENTS.md`. The constitution should be filled in before the next plan revision, and these gates re-checked then.

| Gate | Source | Result | Notes |
|---|---|---|---|
| Generated files are not hand-edited | AGENTS.md | PASS | Use `make update` (quickstart §1) |
| `go.mod` / `go.work` not changed by `go mod tidy` | AGENTS.md | PASS | No new dependency planned; if one is needed, use `hack/pin-dependency.sh` and `hack/update-vendor.sh` |
| Staging is the source of truth for `k8s.io/*` | AGENTS.md | PASS | API types go to `staging/src/k8s.io/api/sharing/v1alpha1/`; staging never imports `k8s.io/kubernetes` |
| License header on every `.go` file | AGENTS.md | PASS | Required in every new file |
| Changes focused and reviewable | AGENTS.md | PASS with condition | Work is split into phases A–F (below) so each phase lands alone. Phase F is gated separately. |
| Tests added; no trivial coverage-only tests | AGENTS.md | PASS | Test list in research §16 maps to spec acceptance scenarios |
| Pull request discloses AI use and reminds the author of responsibility | AGENTS.md | DEFERRED | Applies when a PR is opened, not at planning time |
| Spec-level decisions flagged for review | spec.md Assumptions | PASS with condition | Bootstrap window (SIG Auth), remote trust (SIG Auth), `POST`-as-read (SIG API Machinery) are flagged in research.md and contracts |
| New in-tree API group needs an approved KEP | Kubernetes process (outside this repo) | OPEN | Process prerequisite, not a code gate. `keps/` is not present in this checkout. Blocks merge to the main branch, not design. |

**Gate result**: No ERROR. Two conditions remain open: the KEP prerequisite and the SIG reviews listed above. Both are external to this repository and are recorded, not resolved in code.

## Project Structure

### Documentation (this feature)

```text
specs/001-cross-namespace-secret-sharing/
├── spec.md                         # Input (feature specification)
├── plan.md                         # This file (/speckit-plan output)
├── research.md                     # Phase 0 output
├── data-model.md                   # Phase 1 output
├── quickstart.md                   # Phase 1 output
├── contracts/
│   ├── sharing-api.md              # User-facing API contract
│   └── remote-read.md              # Peer-to-peer read contract (phase F)
├── checklists/
│   └── requirements.md             # Spec quality checklist (existing)
└── tasks.md                        # Phase 2 output (/speckit-tasks, NOT created here)
```

### Source Code (repository root)

Kubernetes is a large monorepo; the paths below follow the layout of existing alpha APIs. Only new or touched paths are listed.

```text
staging/src/k8s.io/api/sharing/v1alpha1/       # NEW: external types (SecretExport, SecretImport), generated deepcopy, protobuf
staging/src/k8s.io/client-go/                  # generated clientset, listers, informers via make update

pkg/apis/sharing/                              # NEW: internal types, defaults, conversion, validation
pkg/apis/sharing/validation/                   # NEW: create/update validation
pkg/apis/sharing/consumer/                     # NEW: shared consumer predicate used by admission and controller
pkg/apis/sharing/install/                      # NEW: scheme install, following pkg/apis/storagemigration/install

pkg/registry/sharing/secretexport/             # NEW: REST storage, status and render subresource (phase F)
pkg/registry/sharing/secretimport/             # NEW: REST storage, status subresource
pkg/registry/sharing/rest/                     # NEW: group registration
pkg/kubeapiserver/default_storage_factory_builder.go   # EDIT: storage for the new group

pkg/features/kube_features.go                  # EDIT: SecretSharingAPI (alpha, 1.38), SecretSharingRemote (alpha, phase F)

pkg/controller/sharing/                        # NEW: controller, render, push fan-out, status, events
pkg/controller/sharing/metrics/                # NEW: sync outcomes, latency, remote read outcomes, consumers per export (FR-041)
cmd/kube-controller-manager/names/controller_names.go   # EDIT: register controller name
cmd/kube-controller-manager/app/options/       # EDIT: sharing controller flags (excluded namespaces, remote refresh period)
cmd/kube-controller-manager/app/               # EDIT: controller wiring, following evictionrequest

plugin/pkg/admission/sharing/                  # NEW: SecretSharingImport validating admission (create-time consumer checks, bootstrap window)
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go   # EDIT: aggregate sharing resources into edit and view; no remote-read grant

test/integration/sharing/                      # NEW: pull, push, adoption, deletion, rotation timing, bootstrap window
test/integration/sharing/remote/               # NEW (phase F): two-apiserver remote read tests
```

**Structure Decision**: Follow the in-tree alpha API pattern: staging types, `pkg/apis/<group>`, `pkg/registry/<group>`, `pkg/controller/<name>`, `plugin/pkg/admission/<name>`, and a feature gate in `pkg/features`. The shared predicate under `pkg/apis/sharing/consumer` keeps admission and sync rules identical (research §3). The remote-read path is isolated in its own subpackage and gate so phases A–E do not depend on it.

## Phases

Phase order is a dependency order; tasks.md sequences the work within each phase.

| Phase | Scope | Spec coverage | Depends on |
|---|---|---|---|
| A | API types, defaults, validation, registry, feature gate, storage registration | FR-001–FR-009, FR-010–FR-012, FR-035–FR-038, FR-044 | — |
| B | Create-time admission: consumer predicate, bootstrap window, excluded set | FR-003, FR-004, FR-013, FR-045–FR-047; US1-3, US2-2/3, US9 | A |
| C | Pull path: render, write, rotation, status, events, adoption, release, finalizer, export recreation rules | FR-014, FR-018, FR-020–FR-025, FR-028–FR-030, FR-042; US1, US2-1/4, US4, US5, US6, US8 | A, B |
| D | Push path: fan-out by selector and accept-push label, takeover, no-removal rule | FR-005–FR-007, FR-026, FR-027; US3, US8-1 | C (shared render and write) |
| E | RBAC aggregation, metrics, operator docs, excluded-set consistency check | FR-035–FR-037, FR-041, FR-039/040 wiring | C, D |
| F | Peer clusters: render subresource, trust config, remote refresh, error mapping, redirects | FR-008, FR-015–FR-017, FR-019, FR-031–FR-034; US7 | A–E, and the SIG Auth trust design |

Each phase lands as its own reviewable change set. Phases B and C can be developed in parallel once A is merged.

## Key Design Decisions (summary)

Details are in [research.md](./research.md). Each is one line here so the plan stands alone.

1. **In-tree alpha API group** `sharing.k8s.io/v1alpha1`, behind `SecretSharingAPI` (research §1).
2. **Single controller** in kube-controller-manager for pull and push, using informers (research §2).
3. **Create-time checks in admission**, shared predicate with the controller (research §3).
4. **Selector semantics**: nil selector grants nothing, non-nil empty grants all outside the excluded set (research §4).
5. **Bootstrap window** in admission, 15 minutes, per-export opt-out, creation only (research §6). Flagged for SIG Auth review.
6. **Managed marker** as a label and annotation on the local object, not owner references (research §7).
7. **Finalizer on import** to release adopted objects and delete created ones (research §8).
8. **Push copies are never removed** by membership changes (research §9).
9. **Remote peers**: identity from mTLS, addresses owner-operated, `POST` render subresource, separate gate (research §13). Flagged for SIG Auth and API review.

## Risks

| Risk | Impact | Mitigation | Owner |
|---|---|---|---|
| Bootstrap window weakens the owner-controls goal (G1), since any tenant that can create namespaces can use it | A tenant imports a Secret it was not granted, within 15 minutes of namespace creation | Per-export opt-out (FR-046). Visible status (FR-047). Window limited to creation. Flagged for SIG Auth review before merge. | SIG Auth |
| Two flags for the excluded set (apiserver admission and controller) can drift | Admission accepts a namespace the controller then refuses, or the reverse | Controller logs effective set at startup. Integration test sets both from one fixture. Consider a shared config object if drift shows up in pilots. | Feature owner |
| Remote trust mechanism not defined in this plan | Phase F blocked | Phases A–E proceed. Trust design needed before phase F starts. | Fleet operator and SIG Auth |
| Push fan-out to thousands of namespaces causes write bursts | Rotation latency, API server load | Informer-driven work queue with a per-export rate limit. Batch status updates. Measured in the Corvel-scale test before pilot. | Feature owner |
| Adoption overwrites a Secret that a Pod is using | Running Pods read new values | Adoption only for unmanaged objects (FR-024). Keys are replaced, not the object (SC-008). Environment-variable consumers need restart as today (spec assumption). | Feature owner |
| Error-body excerpt (512 bytes) leaks a secret value from a misbehaving peer | Value disclosure to view-only users | Peers must not echo values (spec assumption). Truncation limits exposure. Flagged for review. | SIG Auth |
| Spec assumption: `Secret` type can become invalid after key filtering | Import fails late | Validation of required keys at sync, reported as a condition (spec assumption). | Feature owner |

## Complexity Tracking

> Constitution Check has no enforced violations. The items below are complexity the spec requires, recorded so reviewers can see why.

| Complexity | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New in-tree API group, controller, admission plugin | Feature gate (FR-039), admission-time rejection (FR-013, SC-003), and rotation timing (FR-018) need the control plane | Out-of-tree CRDs with a webhook make create-time rejection depend on webhook availability (research §1) |
| Separate remote-read subresource and gate (phase F) | Peer reads need an authenticated, namespace-scoped path that is not a user-facing grant (FR-031, FR-038) | Sidecar service on each peer adds a second trust path to audit (research §13) |
| Finalizer on `SecretImport` | Adopted objects must survive import deletion, and created ones must be deleted (FR-023) | Owner references delete adopted objects by garbage collection (research §7, §8) |
