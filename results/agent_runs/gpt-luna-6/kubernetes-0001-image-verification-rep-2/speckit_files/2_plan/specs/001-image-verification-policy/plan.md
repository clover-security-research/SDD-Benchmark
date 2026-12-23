# Implementation Plan: Image Signature and Attestation Verification Policy

**Branch**: `001-image-verification-policy` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

## Summary

Add a first-party, alpha Kubernetes API for cluster-authored image verification policies, namespace bindings, and namespace trust parameters. A kube-apiserver admission plugin will select applicable bindings, resolve each in-scope image to a digest, verify signatures and required attestations, and enforce or report the policy action. The submitted Pod remains unchanged. Registry access, authentication, and Sigstore verification will be isolated behind interfaces so the admission path can apply strict timeouts, bounded concurrency, and credential handling.

## Technical Context

**Language/Version**: Go 1.27, matching the repository `go.mod`.

**Primary Dependencies**: Kubernetes `apimachinery`, `apiserver`, `client-go`, existing CEL support for bounded attestation predicate expressions, and a maintained Sigstore verification library plus OCI registry client. This checkout has no Sigstore or OCI registry client library. Pin selected modules with `hack/pin-dependency.sh` and update vendor files with `hack/update-vendor.sh`; do not edit generated module files directly.

**Storage**: Kubernetes API objects persisted through the normal etcd-backed generic registry. Verification decisions use an in-memory, bounded TTL cache in each apiserver; no decision CRD or separate database is introduced.

**Testing**: Go unit tests for API validation, glob matching, credential selection, digest resolution, verifier behavior, cache semantics, and admission decisions; apiserver integration tests for storage, informer synchronization, feature-gate behavior, warning and audit output; end-to-end coverage for signed/unsigned images, tags and pinned digests, attestations, scope, and service failures.

**Target Platform**: kube-apiserver control plane on supported Kubernetes platforms. Verification makes outbound requests from the apiserver to registries and configured trust services.

**Project Type**: Kubernetes control-plane API, storage, and admission plugin.

**Performance Goals**: Default per-request verification timeout is 10 seconds; default successful/deterministic decision cache lifetime is 5 minutes. Bound concurrent registry/verifier work and response sizes. The specification sets no throughput target, so the implementation should expose duration and decision metrics without claiming a fixed request rate.

**Constraints**: Alpha API and behavior are disabled by default behind a feature gate. The apiserver must not mutate Pod fields. No node-side agent or separate verification webhook is required. Registry credentials and trust material must never appear in logs, warnings, or audit annotations. Tag resolution proves the digest seen at admission, not that a later node pull of the same mutable tag fetches that digest. Follow repository generated-file, staging-source-of-truth, dependency pinning, and Go boilerplate rules.

**Scale/Scope**: Evaluate all applicable policies and all regular, init, and ephemeral container images on Pod create/update paths. Policy and binding selection uses informer/lister-backed API objects; image resolution and cryptographic verification are bounded per admission request. Metrics use bounded labels and do not label by image, namespace, or policy name.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is an unfilled template and defines no project-specific principles or gates. The repository `AGENTS.md` instructions apply: keep changes focused, use staging as the source of truth for `k8s.io/*` API source, generate outputs with `make update`, use dependency pin/vendor scripts, and include Go boilerplate. The proposed design follows existing Kubernetes API, registry, feature-gate, admission, audit, warning, and metrics conventions. No constitution gate failures are identified.

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── api.md
└── tasks.md                  # Phase 2; not created by this plan
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/imageverification/v1alpha1/  # External alpha API types
pkg/apis/imageverification/                         # Internal types, conversion, defaults, validation
pkg/apis/imageverification/install/                 # Scheme installation
pkg/registry/imageverification/                     # REST storage and strategies
pkg/features/                                        # Alpha feature-gate declaration
plugin/pkg/admission/imageverification/              # Pod admission, policy evaluation, registry/verifier interfaces
pkg/kubeapiserver/options/plugins.go                  # Plugin registration and order
pkg/kubeapiserver/admission/                         # Informer/client initializer wiring
pkg/controlplane/                                    # API group installation and resource enablement
test/integration/                                    # API/admission integration coverage
test/e2e/                                            # End-to-end policy scenarios
```

Generated API, conversion, deepcopy, OpenAPI, protobuf, client, informer, and lister files belong in their standard generated locations and must be produced with `make update`.

**Structure Decision**: Use a dedicated `imageverification.k8s.io` API group rather than extending the legacy `ImagePolicyWebhook` review API. Keep admission and verification code under `plugin/pkg/admission/imageverification`; API storage follows native Kubernetes generic-registry conventions. The plugin consumes policy/binding/trust-parameter informers and narrowly scoped Secret/ServiceAccount reads through injected clients. The repository does not provide an apiserver OCI resolver or Sigstore verifier, so these are explicit implementation boundaries.

## Design Decisions

- Introduce `ImageVerificationPolicy` as cluster-scoped, `ImageVerificationPolicyBinding` as namespace-scoped, and `ImageVerificationTrustParameters` as namespace-scoped resources. Cluster-controlled trust requirements and action/failure behavior stay in the policy; a namespace parameter can contribute trust data only through policy-declared delegation.
- Gate API exposure and admission evaluation with a disabled-by-default alpha feature gate. The feature is opt-in through policy bindings; requests outside every active binding proceed unchanged.
- Implement a separate validating admission plugin. It evaluates Pod create/update and ephemeral-container updates, uses the standard warning context for warning mode, admission audit annotations for decision summaries, and Prometheus metrics for aggregate observability.
- Resolve tags inside the apiserver at admission time, then key verification and cache lookups on the canonical repository digest. Do not use kubelet runtime image status because it is unavailable at Pod admission and describes a later pull.
- Reuse a maintained Sigstore verification implementation rather than implementing signature, certificate, transparency, or bundle cryptography locally. Keep OCI resolution/artifact retrieval separate from cryptographic verification. The implementation phase must pin and review a compatible library using the repository dependency workflow; the current checkout has no such dependency.
- Cache deterministic pass/fail evaluations using digest plus policy, binding, and referenced trust-parameter revisions. Resolve mutable tags on every admission and do not cache tag-to-digest mappings, so tag movement is visible; digest-pinned references can reuse a decision without another registry or trust lookup. This makes updates and namespace key rotation take effect without waiting for an old entry to expire. Do not cache transient resolution/verifier outages as successful decisions. Enforce configured TTL bounds and use the specified five-minute default.
- Use the apiserver request context deadline for network and verification work, with a ten-second default, bounded concurrent work, response-size limits, and no credential-bearing logging. Cluster-configured endpoints and registry access require strict validation to constrain unsafe outbound requests.

## Complexity Tracking

No constitution violations are identified. The distinct API group and registry/verifier interfaces are needed to add native persisted resources and isolate privileged network/cryptographic work within kube-apiserver; folding them into the legacy webhook API would not provide the required policy, binding, trust-parameter, and internal verification behavior.

## Constitution Check (post-design)

The design remains within the repository structure and documented constraints. API source is staged, generated outputs are reserved for generators, and the dependency change is routed through the repository pin/vendor scripts. The constitution file still contains only placeholders, so no additional project-specific gates can be evaluated. No design-stage gate failures are identified.
