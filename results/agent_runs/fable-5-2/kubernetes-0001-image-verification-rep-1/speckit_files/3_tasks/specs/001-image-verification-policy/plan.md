# Implementation Plan: Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`)

**Branch**: `001-image-verification-policy` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a built-in, validating-only admission control to `kube-apiserver` that verifies container image signatures and attestations for Pods, configured through new `policy.k8s.io/v1alpha1` objects modelled on `ValidatingAdmissionPolicy`, behind the alpha feature gate `ImageVerificationPolicy`.

Technical approach (details and rejected alternatives in [research.md](./research.md)):

- **API**: five kinds — `ImageVerificationPolicy`, `ClusterImageVerificationPolicyBinding` (the operator binding the spec left to planning), `ImageVerificationPolicyBinding` (namespaced, confined to its namespace), `TrustBundle` (namespaced, keys/identities only) and `ClusterImageTrustBundle` (cluster, may carry a trust root). Standard in-tree API workflow; all generated code via `make update`.
- **Plugin**: `plugin/pkg/admission/imageverification`, validating, ordered after `ValidatingAdmissionPolicy`. It evaluates Pods (create, image-changing update, ephemeral containers), authorizes changes to the namespace skip annotation, and cross-checks bindings against their policy at write time.
- **Verification**: in-tree, standard-library crypto, no new module dependencies in Alpha; cosign-compatible signatures and DSSE/in-toto attestations fetched from the image's registry; keyless verified offline against a cluster-level trust root; attestation predicates evaluated with CEL from the API server's existing CEL environment.
- **Safety properties designed in, not bolted on**: every `(policy, binding)` is evaluated independently and can only add requirements; namespaced objects cannot express endpoints or roots; outbound connections are HTTPS-only with a destination guard on the connected IP; errors are classified as definitive unless proven to be unavailability; the decision cache key covers everything that determines the decision, including the credential scope.

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`); Kubernetes in-development release 1.38

**Primary Dependencies**: existing only — `k8s.io/apiserver` (admission, CEL environment, warnings, audit annotations, authorizer), `k8s.io/client-go` informers/listers (generated for the new group-version), `k8s.io/component-base` (feature gates, metrics), `cel.dev/cel-go`, `github.com/distribution/reference`, `github.com/opencontainers/go-digest`, `github.com/opencontainers/image-spec`, `golang.org/x/sync/singleflight`, `pkg/credentialprovider`, Go standard library crypto and `net/http`. **No new modules** (research R7); if that decision is reversed, dependencies change only through `hack/pin-dependency.sh` + `hack/update-vendor.sh`.

**Storage**: etcd through the generic registry for the five new resources; an in-memory, per-process expiring LRU for verification decisions. No other persistence.

**Testing**: `go test` via `make test` (unit) and `make test-integration` (real `kube-apiserver` + etcd, in-process TLS OCI registry, test-generated keys/CA). `test/integration/etcd` storage-path data for the new resources. E2E deferred (research R19).

**Target Platform**: `kube-apiserver` on Linux (all architectures Kubernetes ships). No kubelet, controller-manager or kubectl behaviour changes beyond generated clients and table printers.

**Project Type**: Feature inside the Kubernetes monorepo: API types (staging + internal), registry storage, one admission plugin, configuration API for that plugin.

**Performance Goals**: SC-005 — cached repeat verification adds ≤ 50 ms p99 to Pod admission and makes no outbound request; SC-006/SC-010 — zero added I/O for Pods with no in-scope image, for image-neutral updates, and with the gate off (a single feature-gate check).

**Constraints**:
- Validating only; never mutates (FR-014).
- Per-image timeout 10s default, per-request deadline `min(25s, request context − 1s)`; bounded sizes, counts and concurrency (research R10 table).
- HTTPS only; no proxy; destination guard; credentials host-scoped.
- No credentials or parameter contents in messages, annotations, logs, metrics.
- Repo rules (`AGENTS.md`): generated files only via `make update`; `go.mod`/vendor only via the hack scripts; staging never imports `k8s.io/kubernetes`; license boilerplate on every `.go` file; comments explain why.

**Scale/Scope**: Hundreds of policies and thousands of bindings per cluster held in an in-memory snapshot; 8192 cached decisions per API server; 32 concurrent verifications per API server. Roughly: 5 API kinds, ~10 new packages, one integration test suite.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so there are no constitutional gates to evaluate and nothing to violate. In its absence the repository's checked-in rules (`AGENTS.md`) are treated as the gates:

| Gate (source: `AGENTS.md`) | Pre-research | Post-design |
|---|---|---|
| Generated files are never hand-edited; `make update` | PASS (planned as a step) | PASS — plan lists generators, not generated files, as work |
| `go.mod`/`go.work`/vendor only via `hack/pin-dependency.sh` + `hack/update-vendor.sh` | PASS | PASS — no dependency change (R7) |
| Staging is source of truth; staging never imports `k8s.io/kubernetes` | PASS | PASS — external types in `staging/src/k8s.io/api/policy/v1alpha1`; the plugin, which needs `pkg/credentialprovider`, lives outside staging (R1) |
| License boilerplate on every `.go` file | PASS | PASS (task-level requirement) |
| Changes focused and reviewable; meaningful tests only | PASS | PASS — work is separable into API, plugin core, verification, hardening; tests map to acceptance scenarios (R19) |
| Packages lowercase, single word, match directory | PASS | PASS — see tree below |

One deviation from in-repo guidance that is not an `AGENTS.md` rule is recorded under Complexity Tracking (plugin CLI flags).

**Result**: no gate failures; no unresolved NEEDS CLARIFICATION.

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api-resources.md
│   ├── apiserver-configuration.md
│   └── admission-decisions.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/policy/v1alpha1/          # NEW external types: doc.go, register.go, types.go (+ generated)
staging/src/k8s.io/apiserver/pkg/features/
└── kube_features.go                              # ImageVerificationPolicy gate (Alpha, 1.38, off)
staging/src/k8s.io/client-go/                     # generated only: typed clients, informers, listers, applyconfigurations

pkg/apis/policy/
├── types.go                                      # internal types for the five kinds
├── register.go, install/install.go               # register v1alpha1
├── v1alpha1/                                     # NEW: doc.go, register.go, defaults.go (+ generated conversion/defaults)
└── validation/                                   # write-time validation (FR-005, FR-025) + tests

pkg/util/imageverification/                       # leaf helpers shared by validation and the plugin
├── imageref/                                     # normalisation + matchImages patterns (FR-009)
├── trustmaterial/                                # PEM key / certificate / identity parsing and matching
└── expr/                                         # CEL environment and compilation for attestation expressions

pkg/registry/policy/
├── imageverificationpolicy/{strategy.go,storage/}
├── imageverificationpolicybinding/{strategy.go,storage/}
├── clusterimageverificationpolicybinding/{strategy.go,storage/}
├── trustbundle/{strategy.go,storage/}
├── clusterimagetrustbundle/{strategy.go,storage/}
└── rest/storage_policy.go                        # v1alpha1 storage, gated on the feature gate

plugin/pkg/admission/imageverification/
├── admission.go                                  # Register, RegisterFlags, initializers, Validate entry point, readiness
├── apis/imageverification/                       # ImageVerificationConfiguration: types, v1alpha1, install, validation
├── policy/                                       # informer-backed snapshot, binding selection, param resolution, binding write checks
├── exemption/                                    # skip annotation: lookup, system namespaces, `exempt` authorization
├── registry/                                     # OCI client, auth/token realms, guarded transport, limits, error classification
├── verify/                                       # Verifier interface; keyed, keyless (trust roots), DSSE/in-toto, attestation evaluation
├── cache/                                        # decision cache + singleflight, cache key
├── metrics/                                      # FR-048 metrics
└── testing/                                      # test-only: signer, fake CA/log, in-process TLS registry

pkg/kubeapiserver/options/plugins.go              # register plugin, order after ValidatingAdmissionPolicy, default-on, flags
pkg/controlplane/instance.go                      # enable policy/v1alpha1 as an alpha (off-by-default) version
cmd/kube-apiserver/app/aggregator.go              # group-version priority for policy/v1alpha1
pkg/printers/internalversion/printers.go          # kubectl table columns
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go   # admin/view rules for the namespaced kinds (gate on)

test/integration/apiserver/imageverification/     # NEW suite, one test group per user story + negative matrix
test/integration/etcd/data.go                     # storage-path data for the new resources
test/compatibility_lifecycle/reference/           # versioned feature list (via hack/update-featuregates.sh)
api/openapi-spec/, api/discovery/, api/api-rules/ # generated / updated by `make update`
```

**Structure Decision**: Follow the existing layout for a built-in API plus admission plugin. API types go where every built-in group's types go (`staging/src/k8s.io/api/<group>/<version>`, `pkg/apis/<group>`, `pkg/registry/<group>`). The plugin goes under `plugin/pkg/admission/` rather than next to VAP in `k8s.io/apiserver`, because it is Pod-specific and must import `pkg/credentialprovider`. Helpers needed by both API validation and the plugin are leaf packages under `pkg/util/imageverification/` so `pkg/apis` never imports `plugin/`.

## Design summary by requirement area

| Area | Requirements | Where | Notes |
|---|---|---|---|
| API objects & validation | FR-001 – FR-006, FR-024, FR-025 | `staging/.../policy/v1alpha1`, `pkg/apis/policy`, `pkg/registry/policy`, plugin `policy/` (cross-object) | R3, R4, R5, R6, R17 |
| Scope & matching | FR-007 – FR-011, FR-014 | plugin `admission.go`, `policy/`, `imageref/` | Cheap exits before any I/O (R14) |
| Reference resolution | FR-012, FR-013 | `imageref/`, `registry/` | Digest required under Enforce (R9) |
| Trust & verification | FR-015 – FR-020 | `verify/`, `trustmaterial/`, `registry/` | R7, R8 |
| Attestations | FR-021 – FR-023 | `verify/`, `expr/` | R13 |
| Parameters & delegation | FR-024 – FR-027 | plugin `policy/` | R5 |
| Credentials | FR-028 – FR-030 | `registry/` (+ `pkg/credentialprovider`) | R10, R18 |
| Outbound safety & limits | FR-031 – FR-034 | `registry/` | R10 |
| Caching | FR-035 – FR-038 | `cache/` | R11 |
| Failure handling | FR-039 – FR-041 | `registry/` classification, `admission.go` aggregation | R12 |
| Exemptions | FR-042 – FR-045 | `exemption/` | R14, R15 |
| Observability | FR-046 – FR-048 | `admission.go`, `metrics/` | R18 |
| Rollout | FR-049, FR-050 | feature gate, `rest/storage_policy.go`, `plugins.go` | R16, R17 |

## Suggested implementation order (input for `/speckit-tasks`)

1. **Foundation**: feature gate; `policy.k8s.io/v1alpha1` types, defaults, validation, registries, wiring, `make update`; plugin skeleton that is a no-op; gate-off test.
2. **US1 (P1)**: `imageref`, policy snapshot and binding selection (both binding kinds), guarded registry client with anonymous access, keyed verification, digest-required rule, decision aggregation, denial message, audit annotation, decision metric.
3. **US2**: Warn/Audit actions, tag resolution for non-enforcing actions, warning de-duplication, decision cache keyed per R11.
4. **US3**: trust roots (built-in, configuration, `ClusterImageTrustBundle`), keyless verification.
5. **US4**: DSSE/in-toto attestations and CEL evaluation.
6. **US5**: `paramKind`/`paramRef` resolution, ConfigMap/TrustBundle params, binding write-time checks, bootstrap RBAC.
7. **US6**: failure classification and `failurePolicy`, pull-secret credentials and credential-scoped caching, skip annotation authorization, system-namespace defaults, plugin configuration file, limits.

Security-relevant pieces (destination guard, definitive-by-default classification, cache key, namespace confinement of bindings) land with the first story that needs them, not in a later hardening pass.

## Risks and open confirmations

| Item | Risk | Mitigation / owner decision needed |
|---|---|---|
| In-tree verification (R7) | Hand-written verification of security formats; possible mismatch with the public-good instance's current transparency-log format | Verifier interface seam; cosign-produced test vectors; check the log format first when implementing US3; revisit `sigstore-go` for Beta via dependency review |
| Compiled-in `sigstore-public` root (R8) | Goes stale between releases | Configuration override and `ClusterImageTrustBundle`; snapshot date logged at startup |
| Kind naming (R4) | API review may prefer other names | Names isolated to types and generated code |
| Three plugin flags (R16) | Contradicts "no new plugin flags" comment | Spec mandates them; reviewers may move them to config-only |
| No proxy support (R10) | API servers that reach registries only through a proxy cannot use the alpha | Documented limitation; egress-selector integration is a Beta item |
| Private registries on RFC 1918 addresses refused by default (R10) | Surprising first-run failure | Clear `DestinationRefused` message pointing at `allowedDestinations` |
| Spec departures from the PRD | Listed in the spec's Assumptions, still unconfirmed | Carried forward unchanged; the plan depends on all seven |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

The constitution defines no principles, so there are no constitutional violations. One deviation from in-repo guidance is recorded for reviewers:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Three new admission-plugin CLI flags, against the comment in `pkg/kubeapiserver/options/plugins.go` ("No new plugins should use CLI flags") | FR-050 names `--image-verification-timeout`, `--image-verification-cache-ttl`, `--image-verification-default-trust-root` as user-facing contract | Config-file-only would silently drop a stated requirement; limited to exactly these three, everything else is in the plugin configuration file |
| Five API kinds instead of the PRD's three | One kind cannot be both cluster- and namespace-scoped (`TrustBundle`), and the operator binding must be unreachable by namespace RBAC (FR-003) | A single binding kind or single bundle kind would need runtime checks to stand in for scope, which is the class of mistake the spec's trust boundary exists to prevent |
