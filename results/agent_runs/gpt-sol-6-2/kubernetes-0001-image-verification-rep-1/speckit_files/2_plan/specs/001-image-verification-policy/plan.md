# Implementation Plan | Image Signature and Attestation Verification Policy

**Branch** `001-image-verification-policy` (Spec Kit feature identifier, checkout detached)
**Date** 2026-12-08  
**Spec** [Image Signature and Attestation Verification Policy](spec.md)

## Summary

Add native alpha policy and binding APIs and a validating kube-apiserver plugin for Pod image signatures and attestations. Enforce requires immutable digest references. Warn and Audit support rollout against tags and record the resolved digest. The plugin verifies each applicable binding independently under a shared deadline and reuses successful verification only within the same trust and access scope.

## Technical Context

| Area | Design |
|---|---|
| Language | Go 1.27.0 as declared by the checkout |
| Dependencies | Kubernetes admission, storage, client-go informers, RBAC authorizer, CEL and component-base metrics. Add pinned OCI and Sigstore libraries behind the verifier interface. |
| Storage | Standard Kubernetes API storage for policies and bindings, CRD storage for delegated TrustBundles, operator admission configuration for shared roots, bounded process-local cache |
| Testing | Focused Go unit tests and kube-apiserver integration tests with local TLS registry and trust fixtures |
| Target | kube-apiserver with the default-off `ImageVerificationPolicy` alpha gate and explicit alpha API serving |
| Performance | Ten-second default total verification budget, five-minute default success reuse, zero verification network calls on eligible pinned-image hits |
| Scope | Pod CREATE and UPDATE plus UPDATE of `pods/ephemeralcontainers`, including controller-created Pods. No activation ships by default. |

## Constitution Check

**Before research.** The constitution is an unfilled template. Apply the repository contributor constraints. The design uses native Go packages and Kubernetes API conventions. API generation and dependency changes use repository tooling.

**After design.** The design keeps public types in staging, internal conversion and validation in the owning API group, and Kubernetes-specific admission in the main repository. Generated sources and module metadata will be regenerated through the repository workflows. Unit and integration coverage is specified in the quickstart. No gate violations identified.

## Project Structure

| Path | Ownership |
|---|---|
| `staging/src/k8s.io/api/policy/v1alpha1` | External API types and registration |
| `pkg/apis/policy` | Internal types, conversion, defaulting and validation |
| `pkg/registry/policy` | Policy and binding storage, protected binding write checks, API provider registration |
| `pkg/features`, `pkg/kubeapiserver/options`, `cmd/kube-apiserver/app/options` | Feature gate, admission registration and server options |
| `plugin/pkg/admission/imageverification` | Pod validation, exemption authorization, match and trust resolution, evidence verification, cache and observability |
| `test/integration/imageverification` | API, admission, authorization, latency and dependency integration coverage |

Use API code generation and `make update` for registration outputs and clients as applicable. Follow the existing Kubernetes license boilerplate for Go sources. Define the TrustBundle CRD as an operator-installed manifest and exercise it in integration tests.

## Phase 0 | Research

[Research decisions](research.md) resolve library boundaries, authority, proof discovery, cache reuse and settings names.

## Phase 1 | Design

1. Register cluster policies and namespaced bindings with REST validation and alpha serving. Add protected authorization for Required binding lifecycle and Namespace exemption changes, including removal.
2. Index bindings by namespace, policies by name and all referenced inputs by namespace and name as appropriate. On admission, use the current observed revisions and handle informer initialization within the request budget. Skip external verification when no image matches. Visit all three image lists on each covered operation.
3. Resolve each binding's parameters and approved root. Reuse image-reference normalization and Docker credential matching conventions. Apply operator destination constraints before any registry, token realm or trust-service request. Bound request-wide work, response sizes, candidate counts and CEL cost.
4. Resolve preview tags, verify signed digest claims and required predicates, and cache eligible successes. Evaluate each binding independently and aggregate warnings, audit entries and final denial.
5. Verify API behavior, namespace isolation, rotated trust, timeout and network-call counts, and observability using the [validation guide](quickstart.md).

[Data model](data-model.md) · [API and admission contract](contracts/api.md)
