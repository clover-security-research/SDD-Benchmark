# Implementation Plan: Image Signature & Attestation Verification Policy

**Branch**: `001-image-verification-policy` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-image-verification-policy/spec.md`

## Summary

Add an alpha, opt-in, in-process kube-apiserver validating admission plugin that evaluates selected Pod images against persisted cluster policies and namespace bindings. Introduce the two built-in API resources in a new `imageverification.k8s.io/v1alpha1` API group. Resolve tags to digests, retrieve and verify OCI signatures and attestations through Cosign, evaluate attestation CEL with Kubernetes' existing CEL runtime, and return an admission decision with audit annotations and warnings. Bound remote work by the configured deadline and cache results per API-server process using digest, policy, and effective parameter versions.

## Technical Context

**Language/Version**: Go 1.27.0 (repository `go.mod`)

**Primary Dependencies**: Kubernetes API machinery, apiserver admission, client-go informers, `cel.dev/cel-go` (already pinned); Cosign Go verification library v3 behind a narrow adapter; OCI registry client APIs as required. Any new module is pinned with `hack/pin-dependency.sh` and vendored with `hack/update-vendor.sh`.

**Storage**: Built-in API objects persisted through the existing kube-apiserver storage path/etcd. Decision cache and compiled CEL programs are in-memory per kube-apiserver process; decision results are not persisted as API objects.

**Testing**: Go unit tests in API validation, verifier, cache, and admission packages; apiserver integration tests in `test/integration/apiserver` for API discovery/storage and end-to-end admission. Follow Kubernetes test conventions and generated-code workflow.

**Target Platform**: kube-apiserver on supported Kubernetes control-plane platforms; registry and trust-service access from each API-server instance.

**Project Type**: Kubernetes built-in API and kube-apiserver admission feature.

**Performance Goals**: Keep 95% of decisions within 10 seconds while dependencies respond within the configured timeout; use one request-wide deadline equal to the shortest timeout among applicable policies, so verification across images and policies stays bounded. Reuse cached decisions for 5 minutes by default.

**Constraints**: Alpha feature gate disabled by default. No Pod mutation. Only matching active bindings and image patterns cause evaluation. `Enforce`, `Warn`, and `Audit` apply to completed policy mismatches; `Fail` and `Ignore` apply to unavailable verification. Registry credentials are namespace/image scoped and sent only to the registry named by the image reference. CEL programs have compile-time and evaluation cost limits. Per-process caches are not shared between HA API-server instances.

**Scale/Scope**: Evaluate every in-scope regular, init, and ephemeral container image against all applicable policies for a Pod create/update or image-changing subresource request. Use informer-backed policy, binding, namespace, and parameter lookups and bounded concurrency; avoid API reads per image. Kubernetes API cardinality and request-size limits bound the inputs; no additional cardinality target is defined by the feature.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains template placeholders and no ratified principles or gates. The project instructions in `AGENTS.md` provide the applicable constraints: use Go/Kubernetes structure, keep generated files generator-owned, keep staging as the source of truth, update dependencies with repository scripts, and include Go boilerplate. The proposed design follows these constraints. **Gate: PASS**, with the feature-gate owner and KEP reference supplied through the normal Kubernetes feature proposal process before implementation.

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── image-verification-api.md
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/imageverification/v1alpha1/  # external API types
staging/src/k8s.io/client-go/                       # generated clients/informers/listers
pkg/apis/imageverification/                         # internal types, conversion, validation, install
pkg/registry/imageverification/                     # REST storage and strategies
pkg/controlplane/                                    # API group/storage registration
plugin/pkg/admission/imageverification/              # validating plugin and admission tests
pkg/features/                                        # alpha feature gate
pkg/kubeapiserver/options/                           # plugin registration and ordering
pkg/apis/imageverification/*_test.go                 # API unit tests
test/integration/apiserver/                          # API and admission integration coverage
```

**Structure Decision**: Implement this as a built-in API group and a dedicated apiserver admission plugin. This matches the spec's in-process enforcement and feature-gate requirements. `staging/src/k8s.io/api/imagepolicy/v1alpha1` is the existing ImageReview webhook protocol and is not used for persisted policy resources. Generated API/client artifacts are produced by repository generators; no generated files are hand-edited.

## Constitution Check (Post-Design)

The design keeps public API types in staging, internal API and REST storage in the Kubernetes server tree, and admission behavior in a focused plugin. It adds no independent service, persistence layer, or Pod mutation path. Any added verifier dependency follows the repository pin/vendor scripts. **Gate: PASS.** A KEP and feature-gate owner remain release-process prerequisites; they do not block producing this design artifact.

## Complexity Tracking

No constitution violations identified. The built-in API group and in-process admission plugin are required by the product requirements for persistent policy objects, native admission outcomes, and a Kubernetes alpha feature gate.
