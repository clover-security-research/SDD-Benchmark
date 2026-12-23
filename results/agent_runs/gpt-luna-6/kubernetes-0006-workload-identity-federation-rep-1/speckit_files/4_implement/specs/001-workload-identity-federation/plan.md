# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

## Summary

Add a namespaced `WorkloadIdentityFederation` API resource in `authentication.k8s.io/v1alpha1`, disabled by default behind an alpha feature gate. Kube-apiserver will verify external OIDC JWTs through an informer-backed token authenticator, map accepted tokens to an existing ServiceAccount identity, and expose identity provenance through `user.Info.Extra`. Separate reconciliation will publish issuer and ServiceAccount readiness. API validation, bounded status reporting, kubectl commands, TokenReview, metrics, and revocation behavior will follow Kubernetes API conventions.

## Technical Context

**Language/Version**: Go; repository toolchain and formatting conventions

**Primary Dependencies**: Kubernetes apimachinery, apiserver authenticator and generic registry packages; client-go informers; existing OIDC/JWT and CEL validation libraries; kubectl Cobra commands

**Storage**: kube-apiserver generic registry backed by the configured Kubernetes storage backend (etcd in normal deployments); no new storage system

**Testing**: Go unit tests in owning packages; API integration tests under `test/integration`; existing OIDC test server at `test/utils/oidc/testserver.go`

**Target Platform**: Kubernetes control plane, principally kube-apiserver and kube-controller-manager; kubectl client

**Project Type**: Go monorepo with staged public API modules and control-plane binaries

**Performance Goals**: At 1,000 federated requests/second per API server, add no more than 2 ms p99 authentication latency; avoid network fetches on the request path

**Constraints**: Feature gate alpha and off by default; HTTPS issuers; 60-second maximum revocation after federation or ServiceAccount changes; 60-second JWT clock skew; maximum 50 federations per namespace by default; bounded status and metrics cardinality; no changes to operator-configured authenticator precedence

**Scale/Scope**: Up to 50 configurations per namespace by default; up to 20 recent distinct subjects per federation; multiple configurations may share an issuer

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders and defines no project-specific principles or gates. No constitution-specific violations can therefore be evaluated. The design follows the repository instructions: public `k8s.io/*` API types are authored in staging, generated files are produced with repository generators, changes remain focused in existing Go packages, and API/authenticator integration receives package and integration coverage.

**Pre-design gate**: PASS with no actionable constitution rules present. Repository requirements still apply.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── workloadidentityfederation.yaml
    └── kubectl-create.md
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/authentication/v1alpha1/  # public API types and registration
pkg/apis/authentication/                         # internal API types, conversion, validation
pkg/features/                                    # WorkloadIdentityFederation feature gate
pkg/registry/authentication/                     # generic registry and status storage
pkg/kubeapiserver/authenticator/                 # dynamic federation token authenticator
pkg/controller/workloadidentityfederation/       # issuer and target readiness reconciliation
pkg/kubeapiserver/                                # authenticator, API and controller wiring
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/  # default admin/edit/view resource rules
staging/src/k8s.io/kubectl/pkg/cmd/create/        # create command
staging/src/k8s.io/kubectl/pkg/describe/          # resource describer
pkg/registry/authentication/tokenreview/          # existing TokenReview chain integration
test/integration/authentication/                  # end-to-end API and authentication coverage
```

**Structure Decision**: Extend the existing Kubernetes monorepo packages. Keep the public API in staging, its internal representation and registry in the root Kubernetes module, and kubectl behavior in staged kubectl. Use a controller-manager reconciliation loop for readiness and API-server-local informer snapshots for authentication; do not add a separate service or storage dependency.

## Implementation Approach

1. Define the alpha public/internal resource types, defaults, validation, conversions, generated code, and namespaced generic registry storage with a `/status` subresource. Register the group-version and resource only when both API resource configuration and the feature gate permit it. Add default RBAC rules and a create-time namespace cap with a configurable operator limit.
2. Add issuer and target reconciliation for discovery, JWKS validity, and ServiceAccount availability. Report bounded failure details in status. Authentication consumes synchronized informer snapshots of federation and ServiceAccount objects, sorts candidates by creation time, verifies signatures and registered CEL/claim checks, and fails closed on stale configuration or missing targets. Do not perform issuer network I/O during request authentication.
3. Add the token authenticator after all operator-configured authenticators without moving or wrapping them in a way that changes their precedence. Return the referenced ServiceAccount's standard username, UID, and groups, then append configured groups and federation provenance in `user.Info.Extra`. Existing TokenReview, SelfSubjectReview, `kubectl auth whoami`, and audit propagation should carry the extra attributes.
4. Add bounded recent-subject status aggregation, metrics with bounded labels, `kubectl create workloadidentityfederation`, a dedicated describe renderer, and integration coverage for authentication and revocation.

The 15-minute configurable cache lifetime applies to issuer metadata and signing keys. Configuration and ServiceAccount revocation must be driven by informer invalidation and bounded freshness checks, not by waiting for that cache lifetime; successful authentication must stop within 60 seconds. Request-result caching, if retained, must be invalidated on observed changes and independently capped to the revocation bound.

## Constitution Check (post-design)

The constitution still contains placeholders, so there are no project-specific gates to re-evaluate. The design uses existing API machinery, isolates network and reconciliation work from the request path, bounds status and metrics, and preserves fail-closed authentication and existing precedence.

**Post-design gate**: PASS; no constitution-defined violations. Namespace-wide counting and asynchronous status updates require concurrency-safe implementation and integration coverage.

## Complexity Tracking

No constitution violations identified. The control-plane reconciliation and API-server informer integration are needed to meet readiness reporting, low request latency, and the 60-second revocation requirement.
