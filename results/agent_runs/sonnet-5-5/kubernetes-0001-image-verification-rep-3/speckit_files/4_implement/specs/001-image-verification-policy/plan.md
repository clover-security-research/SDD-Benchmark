# Implementation Plan: Image Signature & Attestation Verification Policy

**Branch**: `001-image-verification-policy` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

## Summary

Add an Alpha, feature-gated, off-by-default built-in admission plugin that verifies container image signatures and attestations for Pods on create/update. New `policy.k8s.io/v1alpha1` resources: `ImageVerificationPolicy` (cluster), `ImageVerificationPolicyBinding` (namespaced, own-namespace scope only), `ClusterImageVerificationPolicyBinding` (cluster-wide activation, resolves spec A6), `ClusterImageTrustBundle` (keys, trust-root endpoints/certs) and `ImageTrustBundle` (namespaced, keys only). The plugin reuses the CEL machinery in `k8s.io/apiserver` (compilation, match conditions, `validationActions`-style Warn/Audit) but adds Pod-specific image extraction, registry/Sigstore verification, a wide-keyed shared decision cache, and an SSRF-guarded outbound client. Cluster-level settings (timeout, cache TTL, default trust root, allowed hosts, instance credentials) come from the admission plugin configuration file. Security deviations from the PRD (A1–A5) are built in.

## Technical Context

**Language/Version**: Go (version pinned by the repo's `.go-version`)

**Primary Dependencies**: `k8s.io/apiserver` CEL admission libs (`pkg/admission/plugin/cel`, `plugin/policy/...`), `k8s.io/apiserver/pkg/cel`, client-go informers. New vendored third-party deps, to be pinned with `hack/pin-dependency.sh` + `hack/update-vendor.sh`: `github.com/google/go-containerregistry` (digest resolution, referrers, cosign tag fallback) and `github.com/sigstore/sigstore-go` (bundle, certificate and Rekor/TUF verification). Neither is vendored today; dependency/license review is a gating task (see research.md R3).

**Storage**: etcd for the five API types via the generic registry store. The decision cache is in-memory, per apiserver, never persisted.

**Testing**: Go unit tests (`make test WHAT=...`), fuzz round-trip and validation tests, `test/integration/apiserver/imageverification` (in-process registry from go-containerregistry `registry` package, fake Sigstore trust root), e2e under `test/e2e/auth` (feature-tagged, Alpha), `make verify`.

**Target Platform**: kube-apiserver on Linux.

**Project Type**: Kubernetes monorepo: staging API types + in-tree apiserver admission plugin and registry storage.

**Performance Goals**: Cache hit adds <50 ms p99 to admission (SC-002). Decision within timeout+1s when the registry is down (SC-003). Concurrent identical verifications are collapsed (singleflight).

**Constraints**: Validating only, no mutation (FR-005). Default verification timeout 10s, cache TTL 5m. No outbound traffic to hosts outside policy scope or cluster-configured trust endpoints (FR-016). Bounded attestation size and referrer count.

**Scale/Scope**: Five new kinds, one admission plugin, one config API, ~10 new packages. Alpha only. No node-side component.

## Constitution Check

`.specify/memory/constitution.md` is the unfilled Spec Kit template and defines no ratified principles, so there are no project-specific gates to evaluate. The binding rules are those in `AGENTS.md`; the plan was checked against them:

| Rule | Status |
|------|--------|
| Generated files read-only (`zz_generated.*`, `generated.pb.go`) | PASS: produced by `make update` only |
| go.mod/go.work generated; no `go mod tidy` | PASS: `pin-dependency.sh` + `update-vendor.sh` |
| Staging is source of truth; no `k8s.io/kubernetes` import from staging | PASS: API types in `staging/src/k8s.io/api`; plugin lives in k/k `plugin/pkg/admission` |
| Boilerplate header on every `.go` file | PASS: enforced by `make verify` |
| Focused changes, meaningful tests only | PASS: tests target security invariants (SC-006, SC-008), not coverage |
| Lowercase single-word package names | PASS: `imageverification`, `verifier`, `netguard`, `decisioncache` |

Post-design re-check: PASS, no violations. See Complexity Tracking for justified scope.

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api-types.md              # policy.k8s.io/v1alpha1 resource contracts
│   ├── plugin-config.md          # ImageVerificationConfiguration (cluster settings)
│   ├── cel-environment.md        # CEL variables/functions available to rules
│   └── observability.md          # audit annotations, warnings, metrics, messages
└── tasks.md                      # created by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/policy/v1alpha1/                 # types.go, register.go, doc.go (+ generated)
pkg/apis/policy/                                         # internal types added to types.go/register.go
pkg/apis/policy/v1alpha1/                                # defaults, conversion (+ generated)
pkg/apis/policy/validation/imageverification.go          # validation incl. glob, wildcard-subject, CEL compile checks
pkg/apis/policy/install/                                 # register v1alpha1
pkg/registry/policy/imageverificationpolicy/             # strategy + storage
pkg/registry/policy/imageverificationpolicybinding/
pkg/registry/policy/clusterimageverificationpolicybinding/
pkg/registry/policy/clusterimagetrustbundle/
pkg/registry/policy/imagetrustbundle/
pkg/registry/policy/rest/storage_policy.go               # v1alpha1Storage, gated by feature + resource enablement
pkg/features/kube_features.go                            # ImageVerificationPolicy (Alpha, default false)
pkg/kubeapiserver/options/plugins.go                     # register + add to default-off list
cmd/kube-apiserver/app/aggregator.go                     # priority entry for policy.k8s.io/v1alpha1 if needed
plugin/pkg/admission/imageverification/
├── admission.go                 # plugin: Pod create/update, dispatch, decision aggregation
├── config/                      # ImageVerificationConfiguration (internal, v1alpha1, validation, install)
├── images.go                    # extract containers/init/ephemeral images, glob match
├── activation.go                # policy + binding + cluster binding resolution, param lookup
├── decisioncache/               # key = digest|policy gen|trust fingerprint|scope; singleflight
├── verifier/                    # registry resolve/fetch, key + keyless verification, limits
├── netguard/                    # dialer-level IP/host guard, redirect policy, host allowlist
├── creds/                       # per-host credential selection, Pod-namespace pull secrets
├── celrules/                    # attestation CEL env (parsed predicates)
└── metrics/                     # decision, fail-open, cache, duration metrics
test/integration/apiserver/imageverification/            # enforce/warn/audit, tenancy, SSRF, cache isolation
test/e2e/auth/image_verification.go                      # Alpha e2e
```

**Structure Decision**: API types go in staging (`policy.k8s.io/v1alpha1`, the existing group that already holds PodDisruptionBudget); the Pod-specific plugin is in k/k `plugin/pkg/admission/` like `imagepolicy`, because it consumes internal Pod types and reuses, but does not modify, the generic policy framework in `k8s.io/apiserver`. Cluster-wide activation is a separate cluster-scoped binding kind so RBAC alone decides who can enforce cluster-wide.

## Complexity Tracking

| Violation / Cost | Why Needed | Simpler Alternative Rejected Because |
|------------------|------------|-------------------------------------|
| Five kinds instead of the two named in FR-001/002 | FR-017/FR-020 need cluster-only trust endpoints and tenant-proof cluster activation; A9 needs namespaced key-only bundles | One namespaced binding with a namespaceSelector lets namespace owners edit/delete enforcement; one bundle kind cannot split cluster-only fields from tenant fields by RBAC |
| Two new third-party dependencies | Reimplementing OCI referrers and Sigstore bundle/TUF verification is higher risk | Hand-rolled crypto/registry code is more likely to contain flaws |
| Dedicated `netguard` dialer | FR-016 requires redirect-safe, post-DNS IP checks | URL/host string checks alone are bypassed by DNS rebinding and redirects |
