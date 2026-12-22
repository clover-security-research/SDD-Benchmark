# Implementation Plan: Image Signature & Attestation Verification Policy

**Branch**: `001-image-verification-policy` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add an Alpha, feature-gated (`ImageVerificationPolicy`, off by default) built-in admission capability to
kube-apiserver that verifies cosign/Sigstore image signatures and in-toto attestations for Pods at
admission time.

Technical approach, in one paragraph: four new API kinds in `policy.k8s.io/v1alpha1`
(`ImageVerificationPolicy`, `ImageVerificationPolicyBinding`, `ImageTrustBundle`,
`ClusterImageTrustBundle`) served by kube-apiserver with registry strategies that enforce the tenant
boundary at write time (same-namespace `paramRef`, `allowNamespacedParams` opt-in, a dedicated
`parameterize` authorization check). A new validating admission plugin, `ImageVerification`, in
`plugin/pkg/admission/imageverification` is built on the existing generic policy framework in
`k8s.io/apiserver/pkg/admission/plugin/policy/generic` (policy source, matcher, CEL compiler, cost
budget, validation actions). It normalizes every container image reference, matches it against anchored
segment-aware globs, fetches signatures and attestations through a bounded, SSRF-guarded OCI
distribution client, and verifies them with `sigstore-go`. Results are cached in a bounded LRU whose key
includes digest, policy UID/generation and an effective-trust fingerprint. Decisions surface as audit
annotations, client warnings, denial messages and low-cardinality metrics. Operator settings (timeouts,
cache, default trust root, endpoint allowlist, exemptions, instance credentials) live in an
`AdmissionConfiguration` plugin configuration file, not new flags.

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`)

**Primary Dependencies**: k8s.io/apiserver generic admission policy framework and CEL
(`pkg/admission/plugin/policy/generic`, `.../policy/matching`, `pkg/admission/plugin/cel`,
`pkg/cel/environment`); k8s.io/component-base metrics and featuregate; `github.com/distribution/reference`,
`github.com/opencontainers/image-spec`, `github.com/opencontainers/go-digest` (already vendored);
`golang.org/x/sync/singleflight`, `k8s.io/utils/lru` (already vendored); **new**:
`github.com/sigstore/sigstore-go` (verification, trusted root, TUF client) and its transitive set, pinned
via `hack/pin-dependency.sh` and vendored via `hack/update-vendor.sh`, imported only from
`k8s.io/kubernetes` (not staging). See research.md R1.

**Storage**: etcd, via standard generic registry storage for the four new kinds. Verification cache is
in-memory per apiserver instance only.

**Testing**: `go test` unit tests (`make test WHAT=...`), integration tests under
`test/integration/apiserver/imageverification` using an in-process OCI registry and locally generated
Sigstore test roots (`make test-integration`), e2e under `test/e2e/apimachinery` tagged
`[Feature:ImageVerificationPolicy]` `[FeatureGate:ImageVerificationPolicy]` `[Alpha]`, plus
`make verify` (codegen, API linters, boilerplate, vendor, featuregate lists).

**Target Platform**: kube-apiserver on Linux (all platforms kube-apiserver supports).

**Project Type**: Built-in Kubernetes API + admission plugin inside the kubernetes monorepo.

**Performance Goals**: cached verification adds < 10 ms p99 to Pod admission (SC-003); uncached against a
healthy registry < 2 s p95; Pods with no in-scope image incur zero network calls and negligible CPU
(pattern match only).

**Constraints**: per-request verification deadline (default 10 s, capped by request deadline); bounded
referrers/payload/total bytes per image; bounded cache entries; no mutation of submitted objects; no
outbound connection to non-allowlisted endpoints or internal addresses; no secret material in
annotations/warnings/errors/logs; metric labels exclude image, digest and namespace.

**Scale/Scope**: Alpha. Expected tens of policies, hundreds of bindings, thousands of distinct digests per
cluster; cache default 10,000 entries. Code footprint: ~4 API kinds, 1 admission plugin, 1 status
controller, plugin config API, tests.

All Technical Context items are resolved; none remain `NEEDS CLARIFICATION` (decisions in research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template (placeholders only). The effective governing
rules are therefore the repository's `AGENTS.md` and standard Kubernetes API/KEP conventions. Gates:

| # | Gate (source) | Pre-design | Post-design |
|---|---------------|-----------|-------------|
| G1 | Generated files never hand-edited; `zz_generated.*`, `generated.pb.go`, clients, listers, informers, applyconfigs, openapi produced by `make update` (AGENTS.md) | PASS – plan lists generators, no hand edits | PASS – project structure marks generated paths |
| G2 | `go.mod`/`go.work`/vendor changed only via `hack/pin-dependency.sh` + `hack/update-vendor.sh`; never `go mod tidy` (AGENTS.md) | PASS – new dep follows this path | PASS, with justification in Complexity Tracking |
| G3 | Staging is source of truth for `k8s.io/*`; staging never imports `k8s.io/kubernetes` (AGENTS.md) | PASS – external API types in `staging/src/k8s.io/api/policy/v1alpha1`; plugin lives in `k8s.io/kubernetes` and imports staging only | PASS |
| G4 | License boilerplate on every new `.go` file (AGENTS.md) | PASS | PASS |
| G5 | Focused, reviewable changes; relevant tests, no trivial coverage tests (AGENTS.md) | PASS – work splits into API, registry, plugin, verifier, cache, tests | PASS – quickstart maps each user story to a test |
| G6 | New alpha API off by default behind a feature gate; not served when gate off (K8s API conventions, FR-036) | PASS | PASS – `v1alpha1` resources disabled by default and gate-checked |
| G7 | Error messages actionable and specific (AGENTS.md) | PASS | PASS – contracts/decision-and-observability.md fixes message formats |
| G8 | Package names lowercase single word matching directory (AGENTS.md) | PASS | PASS – `imageverification`, `imageref`, `registry`, `verifier`, `cache` |

No gate violations. One justified complexity item (new third-party dependency) is tracked below.

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api-policy-v1alpha1.md
│   ├── admission-plugin-configuration.md
│   ├── decision-and-observability.md
│   └── image-pattern-grammar.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# Feature gate
pkg/features/kube_features.go                          # ImageVerificationPolicy (Alpha, default false)
test/compatibility_lifecycle/reference/versioned_feature_list.yaml   # regenerated

# External API (staging = source of truth)
staging/src/k8s.io/api/policy/v1alpha1/
├── doc.go, register.go, types.go                      # 4 kinds + lists
├── zz_generated.*                                     # generated
└── generated.proto / generated.pb.go                  # generated
staging/src/k8s.io/client-go/{kubernetes,listers,informers,applyconfigurations}/.../policy/v1alpha1/  # generated
api/openapi-spec/, api/discovery/                      # regenerated
staging/src/k8s.io/api/testdata/HEAD/policy.v1alpha1.*   # roundtrip fixtures, generated

# Internal API, defaults, validation
pkg/apis/policy/types.go                               # internal types added
pkg/apis/policy/v1alpha1/{doc,register,defaults}.go    # + zz_generated conversion/defaults
pkg/apis/policy/install/install.go                     # register v1alpha1 (lowest priority)
pkg/apis/policy/validation/imageverification.go        # FR-002/004/007/008/015 static validation
pkg/apis/policy/validation/imageverification_test.go
pkg/apis/policy/fuzzer/fuzzer.go                       # fuzz funcs for new kinds

# Registry / storage
pkg/registry/policy/imageverificationpolicy/{strategy.go,storage/storage.go}          # + status subresource
pkg/registry/policy/imageverificationpolicybinding/{strategy.go,authz.go,storage/storage.go}  # FR-004/005
pkg/registry/policy/imagetrustbundle/{strategy.go,storage/storage.go}
pkg/registry/policy/clusterimagetrustbundle/{strategy.go,storage/storage.go}
pkg/registry/policy/rest/storage_policy.go             # serve v1alpha1 when enabled + gate on
pkg/controlplane/apiserver/options or pkg/controlplane/instance.go  # alpha GV default-disabled list
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go  # aggregate-to-admin/edit/view rules (no parameterize verb)

# Admission plugin (k8s.io/kubernetes; Pod-specific)
plugin/pkg/admission/imageverification/
├── admission.go          # Register, plugin wiring on generic.Plugin, gate check, Validate()
├── dispatcher.go         # per-Pod: images → applicable policies (mandatory + bindings) → verify → decide
├── decision.go           # aggregation, audit annotation, warnings, denial messages (FR-033/034)
├── exemption.go          # FR-030..032
├── metrics.go            # FR-035 (component-base/metrics)
├── compile.go            # CEL compilation of attestation assertions (reuses apiserver cel/environment)
├── imageref/             # FR-008/010/011 normalization + anchored glob matcher (pure, fuzzable)
├── registry/             # bounded OCI distribution client: manifests, referrers, .sig/.att fallback, blobs
├── netguard/             # allowlist + dial-time IP checks + redirect re-check (FR-020)
├── credentials/          # host-scoped credential resolution (FR-021), reuses pkg/credentialprovider parsing
├── trust/                # TrustBundle/param resolution → sigstore-go TrustedMaterial; TUF client; fingerprint
├── verifier/             # sigstore-go verification of signatures + attestations; FR-013..016
├── cache/                # LRU + TTL + singleflight; key per FR-022
└── apis/imageverification/{types.go,v1alpha1/,validation/}   # plugin configuration API (FR-037)

pkg/kubeapiserver/options/plugins.go                    # register plugin after ValidatingAdmissionPolicy; default-on, inert while gate off (research R3)

# Status controller (FR-028)
pkg/controller/imageverificationpolicystatus/           # type-checks CEL, resolves trust refs, writes conditions
  (run as an apiserver post-start hook, like the VAP type-checking status controller)

# Tests
test/integration/apiserver/imageverification/          # in-process registry + test Sigstore roots, US1–US6
test/e2e/apimachinery/image_verification.go            # alpha e2e
test/featuregates_linter/ … (as required by make verify)
```

**Structure Decision**: Follow the existing split for built-in APIs: external types in
`staging/src/k8s.io/api/policy/v1alpha1`, internal types/validation in `pkg/apis/policy`, storage in
`pkg/registry/policy/*`. Put the admission plugin in `plugin/pkg/admission/imageverification` rather than
in staging because it is Pod-specific, needs `pkg/credentialprovider`, and carries the new Sigstore
dependency, which keeps that dependency out of `k8s.io/apiserver`'s module for downstream consumers. The
plugin reuses staging's generic policy framework (policy source/informers, matcher, CEL compiler and cost
budget) instead of duplicating it.

## Phase summary

- **Phase 0** → [research.md](./research.md): R1–R14 decisions (dependency choice, API group/kind names,
  plugin placement, config surface, TUF handling, registry client, SSRF guard, credentials, cache key,
  CEL variables, mandatory-binding mechanics, update diffing, status, metrics).
- **Phase 1** → [data-model.md](./data-model.md), [contracts/](./contracts/),
  [quickstart.md](./quickstart.md).
- **Phase 2** (not in this command) → `tasks.md` via `/speckit-tasks`.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New third-party dependency tree (`sigstore-go`, transitively `go-tuf/v2`, `sigstore/protobuf-specs`, `in-toto/attestation`, `transparency-dev/merkle`, `secure-systems-lab/go-securesystemslib`) | FR-014/016/019 require Fulcio chain, Rekor inclusion proof/SET, signed-timestamp checks, DSSE/in-toto parsing and TUF-backed root refresh; this is security-critical verification logic | In-tree reimplementation of Sigstore/TUF verification means owning a second, unaudited implementation of a crypto protocol; static embedded roots go stale when public Sigstore rotates (breaks FR-019). Exposure is limited by importing it from one package (`plugin/.../verifier`, `.../trust`) in `k8s.io/kubernetes` only. `go-containerregistry` is deliberately not added; the small OCI client is in-tree because it needs custom limits and dialer anyway |
| Two trust-bundle kinds (`ImageTrustBundle`, `ClusterImageTrustBundle`) instead of the spec's single "TrustBundle" | A Kubernetes resource has exactly one scope | One kind cannot be both cluster- and namespace-scoped; reusing `ClusterTrustBundle` name would collide with `certificates.k8s.io` in kubectl short-name resolution |
