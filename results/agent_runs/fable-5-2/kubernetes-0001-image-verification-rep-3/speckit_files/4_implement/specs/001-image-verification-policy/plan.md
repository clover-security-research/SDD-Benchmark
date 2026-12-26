# Implementation Plan: Image Signature & Attestation Verification Policy

**Branch**: `001-image-verification-policy` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a built-in, validating-only admission control to kube-apiserver that verifies container image signatures and attestations for Pods. It is expressed as five new alpha kinds in `admissionregistration.k8s.io/v1alpha1` (policy, namespaced binding, cluster binding, namespaced and cluster trust bundle), enforced by a new in-tree admission plugin `ImageVerificationPolicy` under `plugin/pkg/admission/imageverification/`, and switched by one feature gate of the same name (Alpha, off by default, v1.38).

The plugin normalizes image references, selects applicable policy/binding pairs, resolves trust material (inline keys, parameter objects, trust roots), fetches signatures and attestations from the image's registry through a hardened HTTPS client, verifies them with the Go standard library, evaluates CEL conditions over verified attestations, and emits a decision as admission result, warning, audit annotation and metrics. Definite decisions are cached per API server, keyed by every input that determined them.

Decisions taken in planning that the spec left open (details in [research.md](./research.md)):

- **API group**: `admissionregistration.k8s.io/v1alpha1`, next to the other CEL admission policy types (R1).
- **Operator activation (FR-013)**: a cluster-scoped `ClusterImageVerificationPolicyBinding` (R3).
- **Trust bundle kinds**: `ImageTrustBundle` (namespaced) and `ClusterImageTrustBundle` (cluster-scoped). The spec's `TrustBundle` name is not used verbatim; see R2 for why.
- **No Sigstore library is vendored.** Verification is implemented on the standard library plus modules already in `vendor/` (R5). This is the largest cost and risk in the plan.
- **Exemption authorization (FR-044)**: a virtual-verb authorization check performed by the plugin on Namespace writes (R9).

## Technical Context

**Language/Version**: Go 1.27 (as pinned by `go.mod`; toolchain go1.27.4)

**Primary Dependencies**: no new modules. Uses `k8s.io/apiserver` (admission, CEL environment, audit, warning, authorizer), `k8s.io/client-go` (generated informers/listers for the new kinds), `k8s.io/component-base` (feature gates, metrics), `github.com/distribution/reference`, `github.com/opencontainers/go-digest`, `github.com/opencontainers/image-spec`, `github.com/google/cel-go`, `golang.org/x/sync/singleflight`, `k8s.io/kubernetes/pkg/credentialprovider`, and Go standard library crypto (`crypto/ecdsa`, `crypto/ed25519`, `crypto/rsa`, `crypto/x509`)

**Storage**: etcd through the generic registry for the five new resources (storage version `v1alpha1`); the decision cache and trust-root material cache are in-memory per API server

**Testing**: `go test` via `make test WHAT=...` for unit tests; `make test-integration WHAT=./test/integration/apiserver/imageverification` for end-to-end admission behaviour against an in-process API server and an `httptest` TLS registry; `make verify` for generated-code and API-rule checks

**Target Platform**: kube-apiserver on Linux (control plane); no node-side or kubectl changes beyond generated clients and table printers

**Project Type**: Kubernetes core feature: API types (staging) + registry + in-tree admission plugin

**Performance Goals**: cache-hit decision under 10 ms p99 with zero signature-retrieval round-trips (SC-006); cache-miss verification bounded by the configured time limit (default 10s) for the whole request (FR-040, SC-007)

**Constraints**: validating only, never mutates (FR-025); HTTPS-only outbound with loopback/link-local/unspecified destinations refused at dial time (FR-031); remote content never echoed to callers (FR-032); fixed size/count limits on fetched material (FR-033); generated files only via `make update`; no `k8s.io/kubernetes` imports from staging; no new entries in `go.mod`

**Scale/Scope**: 5 new API kinds, 1 feature gate, 1 admission plugin with a versioned configuration kind, 1 registry client, 1 signature/attestation verifier, 5 metrics, 1 audit annotation. Sized for clusters with hundreds of policies/bindings and a decision cache of 10,000 entries per API server (default)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it defines no principles, so it imposes no gates. The binding project rules are the ones checked into the repository (`AGENTS.md`), and they are used as the gates here.

| Gate (source: `AGENTS.md`) | Pre-research | Post-design | Notes |
|---|---|---|---|
| Generated files are read-only; regenerate with `make update` | PASS | PASS | New types need deepcopy, conversion, defaults, protobuf, openapi, clients, informers, listers, apply configurations. All listed as generated in Project Structure; none hand-edited. |
| `go.mod`/`go.work`/`vendor/` are generated; no `go mod tidy` | PASS | PASS | No new module. R5 rejects vendoring `sigstore-go` because it pulls modules listed in `hack/unwanted-dependencies.json`. If a package of an already-required module becomes newly used, `hack/update-vendor.sh` refreshes `vendor/modules.txt`. |
| Staging is the source of truth; staging never imports `k8s.io/kubernetes` | PASS | PASS | Versioned types live in `staging/src/k8s.io/api`. The plugin needs `pkg/credentialprovider` and internal core types, so it lives in `k8s.io/kubernetes` (`plugin/pkg/admission/`), not in staging. |
| Boilerplate license header on every `.go` file | PASS | PASS | Applies to all new files; checked by `hack/verify-boilerplate.sh`. |
| Changes focused and reviewable | PASS (with note) | PASS (with note) | The feature is large. It is structured so it can land as separable commits: API types, registry, plugin skeleton and key-based path, delegation, keyless, attestations, exemption. See Complexity Tracking. |
| Add relevant tests, no trivial ones | PASS | PASS | Unit tests target matching, normalization, verification, error classification, cache identity, and SSRF guards; integration tests cover the acceptance scenarios. |
| Error messages actionable and specific | PASS | PASS | Message catalogue fixed in [contracts/observability.md](./contracts/observability.md) (FR-049). |
| Comments explain "why"; packages lowercase single word matching directory | PASS | PASS | Package names: `imageverification`, `imageref`, `registry`, `verify`, `trustroot`, `cache`, `metrics`. |

No gate fails. No unresolved `NEEDS CLARIFICATION` remains after Phase 0.

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api-types.md         # the five API kinds: fields, defaults, validation
│   ├── plugin-configuration.md  # admission plugin config kind, feature gate, enablement
│   ├── observability.md     # audit annotation, warnings, denial messages, metrics
│   └── authorization.md     # RBAC surface and the exemption virtual verb
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── types.go                       # + ImageVerificationPolicy, ImageVerificationPolicyBinding,
│                                  #   ClusterImageVerificationPolicyBinding, ImageTrustBundle,
│                                  #   ClusterImageTrustBundle (+ List kinds)
├── register.go                    # register the new kinds
└── generated.proto, generated.pb.go, zz_generated.*, types_swagger_doc_generated.go   # GENERATED

pkg/apis/admissionregistration/
├── types.go                       # internal versions of the new kinds
├── register.go
├── fuzzer/fuzzer.go               # fuzz funcs honouring defaults
├── v1alpha1/defaults.go           # failurePolicy=Ignore, parameterNotFoundAction=Deny, namespacedBindingParams=Forbidden
├── v1alpha1/defaults_test.go
├── validation/imageverification.go        # write-time validation (FR-004), CEL compile of conditions
├── validation/imageverification_test.go
└── zz_generated.deepcopy.go, v1alpha1/zz_generated.*   # GENERATED

pkg/registry/admissionregistration/
├── imageverificationpolicy/{strategy.go,strategy_test.go,storage/storage.go,storage/storage_test.go}
├── imageverificationpolicybinding/...
├── clusterimageverificationpolicybinding/...
├── imagetrustbundle/...
├── clusterimagetrustbundle/...
└── rest/storage_apiserver.go      # serve the five resources in v1alpha1 only when the gate is on

pkg/features/kube_features.go      # ImageVerificationPolicy gate, Alpha, default false, v1.38
test/compatibility_lifecycle/reference/versioned_feature_list.yaml   # gate lifecycle entry

pkg/kubeapiserver/options/plugins.go          # register plugin, add to AllOrderedPlugins and default-on set
pkg/kubeapiserver/default_storage_factory_builder.go   # storage version for the alpha-only resources (if required by existing pattern)
cmd/kube-apiserver/app/options/validation.go  # fail startup when gate is on but admissionregistration.k8s.io/v1alpha1 is not served
pkg/printers/internalversion/printers.go      # kubectl get columns for the new kinds

plugin/pkg/admission/imageverification/
├── admission.go            # Plugin: Register, initializers, Validate dispatch for pods, pods/ephemeralcontainers, namespaces, bindings
├── admission_test.go
├── config.go               # load + default + validate plugin configuration
├── apis/imageverification/ # internal config types, install, validation
│   └── v1alpha1/           # versioned Configuration kind (imageverification.admission.k8s.io/v1alpha1)
├── dispatch.go             # select policy/binding pairs, collect in-scope images, aggregate actions
├── dispatch_test.go
├── podimages.go            # image extraction and "added or changed" diff for updates (FR-006, FR-010)
├── params.go               # paramRef resolution and delegation rules (FR-026..FR-029)
├── exemption.go            # namespace skip annotation: evaluation + write authorization (FR-043..FR-045)
├── decision.go             # decision record, audit annotation encoding, messages (FR-046, FR-047, FR-049)
├── cel.go                  # compile/evaluate attestation conditions
├── credentials.go          # pull-secret, service-account and server keyring lookup (FR-034, FR-035)
├── imageref/               # normalization and pattern matching (FR-008, FR-009)
├── registry/               # minimal OCI distribution client + guarded transport (FR-016, FR-030..FR-033)
├── verify/                 # signature and attestation verification (FR-017..FR-023)
│   ├── cosign.go           #   simple-signing payload and layer annotations
│   ├── bundle.go           #   Sigstore bundle JSON (messageSignature / dsseEnvelope)
│   ├── dsse.go             #   DSSE envelope + in-toto statement
│   ├── keys.go             #   public-key parsing and signature primitives
│   ├── keyless.go          #   certificate chain, identity match, transparency-log SET
│   └── errors.go           #   typed outcome: Pass / Fail(reason) / Unavailable(reason)
├── trustroot/              # trust root resolution, endpoint fetch + cache, optional TUF mirror client
├── cache/                  # decision cache with identity key, TTL, singleflight (FR-036..FR-039)
└── metrics/                # counters and histogram (FR-048)

test/integration/apiserver/imageverification/
├── main_test.go
├── fixtures_test.go        # in-process TLS registry, signing helpers, fake CA and transparency log
├── keyed_test.go           # US1, US2
├── delegation_test.go      # US3
├── keyless_test.go         # US4
├── attestation_test.go     # US5
├── availability_test.go    # US6
└── exemption_test.go       # US7

test/integration/etcd/data.go       # storage paths for the new resources
api/openapi-spec/, api/discovery/, pkg/generated/openapi/,
staging/src/k8s.io/client-go/{kubernetes/typed,informers,listers,applyconfigurations}/admissionregistration/v1alpha1/,
staging/src/k8s.io/api/testdata/HEAD/   # GENERATED by make update
```

**Structure Decision**: Follow the repository's existing split for API-backed admission features. Versioned types go in `staging/src/k8s.io/api/admissionregistration/v1alpha1`, internal types and validation in `pkg/apis/admissionregistration`, REST storage in `pkg/registry/admissionregistration`. The admission plugin is an in-tree kube-apiserver plugin under `plugin/pkg/admission/imageverification` (same shape as `plugin/pkg/admission/eventratelimit`: plugin + `apis/` config group + helpers), because it must import `k8s.io/kubernetes/pkg/credentialprovider` and internal core types, which staging code may not. It does not reuse `k8s.io/apiserver/pkg/admission/plugin/policy/generic`: that framework assumes cluster-scoped bindings, arbitrary resource matching and one CEL evaluator per policy, none of which fit a Pod-only control with namespaced bindings and network I/O (R4).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. Two items are recorded because a reviewer will ask about them.

| Item | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Hand-written signature, attestation, transparency-log and (optional) TUF verification instead of a Sigstore library | FR-016..FR-023 need cosign/Sigstore formats; nothing in `vendor/` implements them | `github.com/sigstore/sigstore-go` v1.4.2 requires `go-openapi/{analysis,spec,strfmt,validate}` and `asaskevich/govalidator`, all listed in `hack/unwanted-dependencies.json`, plus roughly 60 further modules linked into kube-apiserver. Mitigation: a narrow supported-format list (R6), typed outcomes, golden vectors produced by real cosign in testdata, and the TUF mirror client as the last, separable increment. |
| Fifth kind `ClusterImageVerificationPolicyBinding` beyond what the PRD named | FR-013: operators need an activation that namespace-level permissions cannot delete or narrow | A namespaced binding alone can be deleted by the namespace owner; static manifest files would not be manageable as cluster objects (SC-002) and exist today only for `admissionregistration.k8s.io/v1` policies. |
