# Implementation Plan: Image Signature and Attestation Verification

**Branch**: `001-image-verification` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-image-verification/spec.md`

## Summary

Add an opt-in, built-in kube-apiserver validating admission plugin backed by cluster-scoped `ImageVerificationPolicy` objects and namespaced `ImageVerificationPolicyBinding` objects. The plugin selects matching Pod images, resolves tags to digests, obtains OCI signature and attestation material, evaluates key-based or keyless trust and predicate rules, then applies enforcement, warning, audit, and external-failure behavior. Shared informers supply policy and trust configuration; a bounded verifier interface handles registry and trust-service I/O. Results are cached by resolved digest and policy revision. The API and plugin are Alpha and disabled by default.

## Technical Context

**Language/Version**: Go 1.27 (repository `go.mod`)

**Primary Dependencies**: Kubernetes apimachinery, apiserver admission, client-go informers/listers, existing CEL support for attestation predicate rules, OCI registry client and Sigstore verification libraries selected through dependency review. No Sigstore verifier is currently pinned in the repository.

**Storage**: Kubernetes API storage/etcd for policy and binding resources; namespace ConfigMaps for explicitly permitted team trust parameters; bounded in-memory verifier cache.

**Testing**: Go package tests and Kubernetes API/conformance conventions; targeted unit and integration validation described in [quickstart.md](quickstart.md).

**Target Platform**: kube-apiserver, Linux control plane; Alpha API gated by an off-by-default feature gate.

**Project Type**: Kubernetes control plane API and admission plugin.

**Performance Goals**: Complete verification or apply configured external-failure behavior within the configured timeout (10 seconds by default); reuse matching successful verification within the configured cache lifetime (5 minutes by default). Avoid network calls for unmatched images, inactive policies, and valid cache hits.

**Constraints**: Admission must not mutate Pod fields. All external calls must use request contexts and bounded timeouts. Only explicitly configured availability or missing-parameter behavior may fail open; absent or invalid signatures and policy failures remain noncompliance. Metric labels must not include image, digest, namespace, or arbitrary error values; per-policy series scale with the configured policy set. Namespace owners may update only authorized trust parameters and cannot alter policy action or failure behavior. Generated Go files are produced by repository generators, never edited by hand.

**Scale/Scope**: Every Pod create/update, including ephemeral-container updates, when at least one active binding and image pattern match. Multiple matching policies evaluate independently; all enforcing policies must pass.

## Constitution Check

The repository's `.specify/memory/constitution.md` contains only the uncustomized Spec Kit placeholder text. It defines no enforceable project principles or gates. No constitution violations can be assessed; this plan follows the repository's `AGENTS.md` requirements and Kubernetes API/admission conventions. Re-check after design: **PASS**, subject to implementation preserving API compatibility conventions, generated-file workflow, and default-off Alpha behavior.

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api-examples.yaml
│   └── admission.md
└── tasks.md              # Created by the separate speckit-tasks step
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/imageverification/v1alpha1/  # Published versioned API types
pkg/apis/imageverification/                         # Internal types, scheme, validation, defaulting
pkg/apis/imageverification/v1alpha1/                # Version conversion and external API registration
pkg/registry/imageverification/                     # Policy and binding REST strategies/storage
pkg/imageverification/                              # Scope matching, trust resolution, decision and cache interfaces
plugin/pkg/admission/imageverification/              # Pod admission plugin and verifier integration
pkg/features/kube_features.go                        # ImageVerification feature gate
pkg/kubeapiserver/options/plugins.go                 # Plugin registration and default-off wiring
```

Generated deep-copy, conversion, defaults, validation, OpenAPI, and protobuf outputs follow the Kubernetes API generation pipeline via `make update`; the implementation must not hand-edit generated files. API installation, control-plane storage wiring, metrics registration, and feature-gate plumbing are also required.

**Structure Decision**: Implement as a first-party API group plus an in-tree kube-apiserver validating admission plugin. The existing `imagepolicy.k8s.io` API is a webhook review protocol and is not suitable for policy storage. Follow the ValidatingAdmissionPolicy API/registry pattern for policy, binding, selectors, and parameter scope, and PodSecurity/ImagePolicyWebhook patterns for Pod admission integration.

## Complexity Tracking

No constitution gates are defined by the placeholder constitution, so no deviations are recorded here. The added API group, registry resources, plugin, OCI verifier, and cache are the minimum separable boundaries needed to keep policy storage, admission decisions, and network verification testable and governable.

