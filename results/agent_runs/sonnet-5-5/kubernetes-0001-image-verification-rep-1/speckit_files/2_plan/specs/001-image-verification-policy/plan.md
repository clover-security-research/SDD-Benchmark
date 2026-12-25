# Implementation Plan: Image Signature & Attestation Verification Policy

**Branch**: `001-image-verification-policy` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

## Summary

Add an alpha, feature-gated, validating-only admission plugin that verifies container image signatures and
attestations for Pods. It is built on the existing generic policy framework
(`staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/generic`) and the CEL admission machinery
(`.../plugin/cel`), and adds four new API types to `admissionregistration.k8s.io/v1alpha1`:
`ImageVerificationPolicy`, `ImageVerificationPolicyBinding` (namespaced), `ImageVerificationTrustBundle`
(cluster) and `ImageVerificationKeyBundle` (namespaced, keys only). Splitting the trust bundle into two
types makes FR-015 structural: a tenant-writable type has no endpoint or root-certificate fields to abuse.

Verification runs through a single internal `verifier` package that owns: reference normalization and glob
matching, a restricted outbound HTTP transport (allowlist, SSRF denial, redirect re-check), a pod-scoped
credential keyring, signature/attestation discovery (OCI referrers, cosign tag fallback), key and keyless
verification, and a per-apiserver TTL cache keyed on all trust inputs. The dispatcher resolves the Pod's
images, fans out verification concurrently under one request-wide deadline, evaluates attestation CEL, and
applies Enforce/Warn/Audit plus failure policy. The Pod is never mutated.

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`)

**Primary Dependencies**: existing: `k8s.io/apiserver` admission + policy/generic + CEL, `k8s.io/api`,
`k8s.io/apimachinery`, `github.com/distribution/reference`, `github.com/opencontainers/go-digest` and
`image-spec`, `k8s.io/kubernetes/pkg/credentialprovider` (keyring/secret parsing). New, not in `go.mod` or
`vendor/` today: a registry client (`github.com/google/go-containerregistry`) and Sigstore verification
(`github.com/sigstore/sigstore-go`, plus `github.com/sigstore/sigstore` for raw-key verifiers). See research R1.

**Storage**: etcd for the four API types (standard generic registry). Verification decisions: in-memory
TTL cache per API server, no persistence.

**Testing**: `go test` unit tests next to each package; `test/integration/apiserver/imageverification` against
an in-process fake OCI registry and fake Sigstore trust root; API roundtrip/fuzz/validation tests per
`pkg/apis/admissionregistration`; featuregate linter and API-compat checks via `make verify`. No e2e in alpha
beyond a smoke test.

**Target Platform**: kube-apiserver on Linux.

**Project Type**: Kubernetes control-plane component (API types + admission plugin in staging + wiring in
`pkg/`).

**Performance Goals**: cache hit adds <50 ms (SC-005); cold path bounded by the configured request timeout
(default 10 s) plus 1 s slack (SC-004).

**Constraints**: validating only, never mutates (FR-010); defaults `Fail` for failure policy; no tenant
ability to reach arbitrary addresses (SC-003); no credentials or raw registry bodies in any output (FR-021);
`zz_generated.*` and `generated.pb.go` only via `make update`; `go.mod`/`go.work` only via
`hack/pin-dependency.sh` + `hack/update-vendor.sh`; license header on every `.go` file.

**Scale/Scope**: tens of policies, hundreds of bindings, Pods with up to a few dozen images; cache bounded by
entry count (default 10,000, configurable).

No NEEDS CLARIFICATION remain; the decisions are in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template (no ratified principles), so there are no
project-constitution gates. The repository's `AGENTS.md` constraints are used as the gates instead.

| Gate | Status |
|------|--------|
| Generated files not hand-edited; use `make update` | Pass: plan lists generators only |
| `go.mod`/`go.work` via `hack/pin-dependency.sh` + `hack/update-vendor.sh`, no `go mod tidy` | Pass, but new third-party deps need dependency review (risk R1) |
| Staging is source of truth; staging never imports `k8s.io/kubernetes` | Pass: plugin lives in `staging/src/k8s.io/apiserver`; pull-secret keyring (in `pkg/credentialprovider`) is injected via an interface from `pkg/` |
| License header on every `.go` file | Pass (task-level check) |
| Focused, reviewable changes; tests for non-trivial behavior | Pass: delivery split into reviewable slices (see research R10) |
| No `@mentions`/`fixes #`/`Co-authored-by` in commits | n/a to design |

Post-design re-check (after Phase 1): unchanged, all gates still pass. The credential-keyring injection
(R6) is what keeps the staging import rule satisfied.

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api-types.md
│   ├── cel-environment.md
│   ├── plugin-config.md
│   └── observability.md
├── checklists/requirements.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/apis/admissionregistration/
├── types.go, register.go                    # + internal types (hand-written)
├── v1alpha1/                                # + versioned types come from staging api; defaults, conversion
├── validation/validation.go                 # + policy/binding/bundle validation (+ _test)
└── fuzzer/                                  # + fuzz funcs
staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go   # public types
staging/src/k8s.io/client-go, applyconfigurations, ...           # generated by `make update`
pkg/registry/admissionregistration/
├── imageverificationpolicy/                 # strategy, storage
├── imageverificationpolicybinding/
├── imageverificationtrustbundle/
├── imageverificationkeybundle/
└── rest/storage_apiserver.go                # register 4 resources in v1alpha1Storage, gated
pkg/features/kube_features.go                # ImageVerificationPolicy gate (alpha, off)
staging/src/k8s.io/apiserver/pkg/features/kube_features.go   # gate defined here (shared with plugin)
pkg/kubeapiserver/options/plugins.go         # register plugin name, add to default-off list
staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/
├── plugin.go                                # admission.ValidationInterface via policy/generic
├── dispatcher.go                            # scope, fan-out, actions, failure policy, audit/warn
├── source.go                                # informers for policy/binding/params/bundles
├── apis/imageverification/{,v1alpha1}/      # plugin config types (timeout, cache, allowlist, default root)
├── reference/                               # normalize + glob matcher
├── netguard/                                # allowlist dialer, SSRF denial, redirect check
├── keyring/                                 # Pod-scoped credential interface + host scoping
├── verifier/                                # discovery, key verify, keyless verify, trust-root cache
├── cache/                                   # TTL cache, key builder, singleflight
├── cel/                                     # env: image, attestations, params, object
└── metrics/
pkg/kubeapiserver/admission/imageverification_keyring.go   # adapter over pkg/credentialprovider
test/integration/apiserver/imageverification/              # fake registry + fake Sigstore
test/featuregates_linter/                    # versioned feature list update via `make update`
api/openapi-spec, api/discovery              # regenerated
```

**Structure Decision**: Mirror how `ValidatingAdmissionPolicy` is built: public types in
`staging/src/k8s.io/api/admissionregistration/v1alpha1`, internal types and validation under
`pkg/apis/admissionregistration`, registry strategies under `pkg/registry/admissionregistration`, and the
plugin in the apiserver staging repo on top of `policy/generic`. Reusing the `admissionregistration.k8s.io`
group avoids a new API group's worth of wiring (install, storage version, RBAC bootstrap, discovery) for
an alpha.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New third-party dependencies (go-containerregistry, sigstore-go) | Signature/attestation verification must not be hand-rolled | A bespoke registry and Sigstore client in-tree is a larger security liability than a reviewed dependency |
| Two bundle types instead of one | FR-015: tenants must not be able to set endpoints/roots | One type with admission-time field stripping is easier to get wrong and invisible in the schema |
