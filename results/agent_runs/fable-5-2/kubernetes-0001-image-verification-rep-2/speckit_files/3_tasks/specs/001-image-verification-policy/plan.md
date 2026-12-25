# Implementation Plan: Image Signature & Attestation Verification Policy

**Branch**: `001-image-verification-policy` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a built-in, validating-only admission control to `kube-apiserver` that verifies container image signatures and attestations for Pods, driven by new `policy.k8s.io/v1alpha1` objects, behind the Alpha feature gate `ImageVerificationPolicy` (off by default).

Technical approach (details and alternatives in [research.md](./research.md)):

- **API**: five kinds — `ImageVerificationPolicy`, `ClusterImageVerificationPolicyBinding`, `ImageVerificationPolicyBinding` (namespaced), `ClusterImageTrustBundle`, `TrustBundle` (namespaced, keys only). Tenant-isolation rules are made structural where possible: the namespaced binding has no parameter-namespace field, the namespaced trust type has no keyless fields, and action / failure policy / tag policy exist only on the policy.
- **Enforcement**: a new admission plugin in `plugin/pkg/admission/imageverification/` implementing `Validate` only. Each applicable (policy, binding) pair is evaluated independently with its own effective trust; results are ANDed.
- **Verification**: in-tree, standard-library crypto; cosign simple-signing and Sigstore-bundle formats; DSSE/in-toto attestations; keyless via X.509 chain plus offline transparency-log evidence. No new vendored module. Attestation content rules are CEL, compiled with the API server's existing CEL environment.
- **Outbound**: a small HTTPS-only OCI registry client with a dial-time address guard, bounded sizes/redirects, host-bound credentials, and classified errors. The API server contacts registries of policy-matched images and nothing else.
- **Caching / availability**: per-process LRU+TTL cache keyed by everything that determined the result; single deadline per admission request; fail-closed by default; fail-open only for genuine unavailability.

Decisions that narrow or change the spec and need owner confirmation are listed under [Open Items for Review](#open-items-for-review).

## Technical Context

**Language/Version**: Go, as pinned by the repository (`go 1.27.0` in `go.mod`); Kubernetes development version 1.38

**Primary Dependencies**: existing in-repo and already-vendored code only — `k8s.io/apiserver` (admission, CEL environment, warning, audit, registry), `k8s.io/client-go` informers/listers (generated for the new types), `k8s.io/component-base` (feature gates, metrics), `github.com/google/cel-go`, `github.com/distribution/reference`, `github.com/opencontainers/go-digest`, `golang.org/x/sync/singleflight`, `pkg/credentialprovider`, Go standard library `crypto/*` and `net/http`. **No new modules** (research R3, R9)

**Storage**: etcd through the standard generic registry for the five new resources; verification results in process memory only (`k8s.io/apimachinery/pkg/util/cache.LRUExpireCache`)

**Testing**: `make test` (Go unit tests, fuzz targets), `make test-integration` with an in-process `kube-apiserver` + etcd and an `httptest` TLS registry; `make verify` for generated code, OpenAPI, feature-gate lists

**Target Platform**: `kube-apiserver` on Linux control-plane hosts (all platforms the API server builds for)

**Project Type**: feature inside an existing monorepo — API types + REST storage + admission plugin

**Performance Goals**: cached decision adds < 50 ms p99 (SC-005; in practice a hash and map lookup); requests with no new in-scope image add no network I/O and no Secret reads; uncached verification bounded by the time limit

**Constraints**: total added latency per request ≤ `verificationTimeout` (default 10s, max 25s) regardless of image/policy count (FR-044); Pod never mutated (SC-010); HTTPS only; no connection to host-local addresses unless allow-listed; credentials presented only to their registry; response bodies never relayed; no hand-edits to generated files, `go.mod` or `vendor/` (AGENTS.md)

**Scale/Scope**: designed for hundreds of policies/bindings and tens of thousands of cached image results per API server; per image ≤ 20 signatures + 20 attestations verified, blobs ≤ 1 MiB, manifests ≤ 4 MiB; ≤ 64 patterns, 16 attestation requirements, 32 identities per policy

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it imposes no gates and there is nothing to violate. In its place the plan is checked against the repository's binding rules in `AGENTS.md`.

| Gate (source: `AGENTS.md`) | Pre-research | Post-design |
|---|---|---|
| Generated files are read-only; regenerate with `make update` | PASS | PASS — plan lists generated outputs as products of `make update`, never as edits |
| `go.mod` / `vendor/` only via `hack/pin-dependency.sh` + `hack/update-vendor.sh` | PASS | PASS — design adds no module (R3, R9); staging `go.mod` changes, if any, come from `hack/update-vendor.sh` |
| Staging is source of truth for `k8s.io/*`; staging never imports `k8s.io/kubernetes` | PASS | PASS — external types in `staging/src/k8s.io/api/policy/v1alpha1`; plugin lives in `plugin/pkg/admission/` precisely because it needs `k8s.io/kubernetes` packages (R1) |
| Boilerplate header on every `.go` file | PASS | PASS — carried into tasks |
| Focused, reviewable changes; meaningful tests, no coverage padding | PASS | PASS — work is sliced into independently mergeable units (see Structure Decision); tests map to acceptance scenarios (quickstart) |
| Error messages actionable and specific | PASS | PASS — message catalogue fixed in `contracts/` |
| Packages lowercase, single word, match directory | PASS | PASS — `imageverification`, `reference`, `verify`, `registry`, `trust`, `rules`, `metrics` |

**Result**: no violations; Complexity Tracking is empty.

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
│   ├── admission-behavior.md
│   └── admission-configuration.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/policy/v1alpha1/          # NEW external types: doc.go, register.go, types.go (+ generated)

pkg/apis/policy/
├── types.go                                     # + internal types for the five kinds
├── install/install.go                           # + v1alpha1
├── v1alpha1/                                    # NEW: doc.go, register.go, defaults.go (+ generated conversion/defaults)
├── validation/
│   ├── imageverification.go                     # NEW: object validation (patterns, keys, identities, actions, CEL compile)
│   └── imageverification_test.go
└── fuzzer/fuzzer.go                             # + fuzz funcs for round-trip tests

pkg/registry/policy/
├── imageverificationpolicy/                     # NEW: strategy.go, storage/storage.go
├── clusterimageverificationpolicybinding/       # NEW: strategy.go, authz.go, storage/storage.go
├── imageverificationpolicybinding/              # NEW: strategy.go, authz.go, storage/storage.go
├── clusterimagetrustbundle/                     # NEW: strategy.go, storage/storage.go
├── trustbundle/                                 # NEW: strategy.go, storage/storage.go
└── rest/storage_policy.go                       # + v1alpha1 storage, gated on feature gate + resource enablement

pkg/features/kube_features.go                    # + ImageVerificationPolicy (Alpha, 1.38, default off)
pkg/kubeapiserver/options/plugins.go             # + register, order, default-on (inert without the gate)
pkg/printers/internalversion/printers.go         # + table columns for the new kinds
cmd/kube-apiserver/app/aggregator.go             # + policy/v1alpha1 group-version priority
hack/lib/init.sh                                 # + policy/v1alpha1 in available group versions
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/ # + admin (write) / view (read) rules for namespaced kinds; testdata regenerated

plugin/pkg/admission/imageverification/          # NEW admission plugin
├── admission.go                                 # Register, initializers, Validate: request filter, pair selection, outcome
├── config.go                                    # load + validate plugin configuration
├── apis/imageverification/                      # config API: types.go, install/, v1alpha1/, validation/ (eventratelimit layout)
├── reference/                                   # image reference normalisation; pattern compile + match
├── trust/                                       # effective trust per pair: inline keys, params, ConfigMap parsing, trust roots, content digest
├── verify/                                      # signature + attestation verification (formats, keys, keyless, tlog), testdata/ vectors
├── registry/                                    # OCI client: dial guard, auth, redirects, limits, error classification, credentials
├── rules/                                       # CEL compile + evaluate for attestation rules
├── cache.go                                     # result cache + singleflight
├── decision.go                                  # decision types, messages, audit annotation, warnings
└── metrics/                                     # metric definitions

test/integration/imageverification/              # NEW: apiserver + etcd + fake TLS registry, one file per user story
test/integration/etcd/data.go                    # + storage fixtures for the five resources

# Produced by `make update` (never hand-edited):
#   zz_generated.* and generated.pb.go / generated.proto under the paths above,
#   staging/src/k8s.io/client-go/{kubernetes/typed,informers,listers,applyconfigurations}/policy/v1alpha1/,
#   api/openapi-spec/, api/discovery/, api/api-rules/, pkg/generated/openapi/,
#   staging/src/k8s.io/api/testdata/, test/compatibility_lifecycle/reference/versioned_feature_list.yaml
```

**Structure Decision**: Follow the repository's existing split for an in-tree API plus admission control. External types go in staging (`k8s.io/api/policy/v1alpha1`); internal types, validation and REST storage extend the existing `policy` group under `pkg/apis/policy` and `pkg/registry/policy`; the enforcement logic is a kube-apiserver admission plugin under `plugin/pkg/admission/imageverification/`, with its sub-packages kept free of admission types so each can be unit-tested and fuzzed alone. Plugin configuration mirrors `plugin/pkg/admission/eventratelimit/apis/`. Integration tests get their own directory under `test/integration/`.

Reviewable slices, in dependency order (input for `/speckit-tasks`):

1. Feature gate + API types + generated code + validation + REST storage + RBAC bootstrap + etcd fixtures (no behaviour change).
2. `reference/` (normalisation, patterns) and plugin skeleton: config API, request filter, pair selection, audit annotation — with a verifier stub that fails closed.
3. `registry/` client with guard, limits, credentials; `verify/` key-based signatures; cache; metrics → **US1, US3, US6**.
4. Attestations + `rules/` → **US2**.
5. Keyless + trust roots → **US4**.
6. Parameter resolution, namespaced binding, write-time authz/warnings → **US5**.
7. Integration suite completion and docs text (FR-031 statement, Alpha limitations).

## Requirement Coverage

| Spec area | Where it is met |
|---|---|
| FR-001–006 objects, validation, action placement | `data-model.md`; `pkg/apis/policy/validation`; registry strategies |
| FR-007–014 scope, matching, no self-exemption | `admission.go` request filter and pair selection; `reference/`; research R6, R7 |
| FR-015–017 digest / tag handling | `reference/`, decision flow in `data-model.md` |
| FR-018–026 verification, attestations, rules | `verify/`, `rules/`, `trust/`; research R3, R4, R11 |
| FR-027–031 self-service and isolation | separate kinds, `authz.go`, RBAC bootstrap; research R2, R5, R14 |
| FR-032–037 outbound and credentials | `registry/`; research R9 |
| FR-038–044 cache and availability | `cache.go`; research R8, R10 |
| FR-045–050 observability | `decision.go`, `metrics/`; `contracts/admission-behavior.md` |
| FR-051–053 rollout and administration | feature gate, `rest/storage_policy.go`, config API, RBAC; research R13, R14 |

## Open Items for Review

Nobody was available during planning; these were decided and recorded in `research.md`. Each is reversible before implementation.

1. **In-tree verification instead of vendoring `sigstore-go`** (R3). Needs SIG Auth / SIG Architecture agreement either way.
2. **No zero-config public-good Sigstore default; no endpoint fields on trust objects in Alpha** (R4). Departs from FR-052 and from the endpoint wording in FR-004; the operator supplies a `trusted_root.json` file or a `ClusterImageTrustBundle`.
3. **Kind name `ClusterImageTrustBundle`** to avoid colliding with `certificates.k8s.io` `ClusterTrustBundle` (R2).
4. **Pods only; no `resources` field** (R6). FR-001's "which resources" is fixed in Alpha.
5. **Alpha format limits**: Rekor v1 evidence only, in-toto Statement v1 only (R3).
6. **No proxy / egress-selector support** for registry access in Alpha (R9).
7. **Private (RFC 1918) addresses are not blocked by default**, only host-local ones, with an operator deny-list (R9, R16).
8. **ConfigMap parameters** are required by FR-004 but writable by the `edit` role; mitigated by a warning only (R5).
9. The spec's own nine PRD departures (spec → Assumptions) are still unconfirmed and this plan builds on all of them.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
