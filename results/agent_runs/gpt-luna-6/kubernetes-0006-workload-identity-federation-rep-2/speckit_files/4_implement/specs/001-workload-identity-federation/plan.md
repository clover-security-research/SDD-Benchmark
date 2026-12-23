# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

## Summary

Add a feature-gated, namespaced `WorkloadIdentityFederation` resource to the existing `authentication.k8s.io/v1alpha1` API. The kube-apiserver will watch these resources and verify external JWTs after existing authenticators decline them. It will reuse Kubernetes' OIDC/JWT verification and CEL claim machinery, then construct the authenticated user from the referenced ServiceAccount. The ServiceAccount UID, current federation configuration, and cross-namespace consent are checked against live informer state. Authentication results use a bounded cache while issuer state and subject history are reported through resource status.

## Technical Context

**Language/Version**: Go, using the version declared by the Kubernetes repository modules

**Primary Dependencies**: Kubernetes API machinery and client-go; existing `k8s.io/apiserver` OIDC/JWT authenticator, CEL claim mapping and validation, generic registry, informers, feature gates, component-base metrics, and kubectl command/describe frameworks

**Storage**: Built-in API resources persisted through kube-apiserver generic registry storage and the configured etcd storage backend; bounded successful identity decision cache and issuer metadata/JWKS caches are in memory

**Testing**: Go unit tests in affected packages, API machinery and kube-apiserver integration tests, and kubectl command tests; run through repository `make test` and `make test-integration` targets as appropriate

**Target Platform**: Kubernetes control plane, primarily kube-apiserver, with kubectl for resource creation and inspection

**Project Type**: Go monorepo with staging API libraries, built-in API server, admission, registry, and CLI packages

**Performance Goals**: At 1,000 federated authentication requests per second per authentication service, steady-state p99 authentication overhead no more than 2 ms; successful identity decisions may be reused for 15 minutes by default

**Constraints**: Feature gate is alpha and off by default; all other configured authenticators retain precedence; federation or ServiceAccount deletion/replacement must stop new federated authentication within 60 seconds; issuer metadata fetching must use the API server's egress controls, HTTPS, bounded timeouts and response sizes; no hand-edits to generated files or module files

**Scale/Scope**: Default maximum 50 federations per namespace, configurable by the operator; one issuer may be shared across federations; subject status retains no more than 20 distinct subjects

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains template placeholders rather than ratified principles, so it defines no enforceable project gates. The repository instructions in `AGENTS.md` remain applicable: follow existing Go package layout and boilerplate, treat `staging/src/k8s.io` as source of truth, and use `make update` for generated artifacts. This plan passes those constraints.

| Gate | Result | Evidence |
|---|---|---|
| API and compatibility | PASS | Add an alpha API in the existing authentication group and leave the new feature disabled by default. |
| Authentication precedence | PASS | Add federation as the final bearer-token authenticator after existing ServiceAccount, operator JWT, and webhook authenticators. |
| Revocation and security | PASS | Recheck federation generation, ServiceAccount UID/existence, and cross-namespace consent from informer state; fail closed when watch state is stale beyond the revocation window. Use the configured egress selector for issuer retrieval. |
| Performance | PASS, subject to validation | Keep discovery/JWKS retrieval off the request path and use bounded caches; measure the specified p99 target in integration/performance validation. |
| Scope and maintainability | PASS | Extend existing API, authentication, storage, RBAC, and kubectl subsystems; no separate service or external dependency is required. |

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── workloadidentityfederation-api.md
```

`tasks.md` is intentionally left for the separate Spec Kit tasks step.

### Source Code (repository root)

```text
staging/src/k8s.io/api/authentication/v1alpha1/     # Public API types and registration
pkg/apis/authentication/                            # Internal types, conversions, defaults, validation
pkg/registry/authentication/workloadidentityfederation/ # Strategy and generic registry storage
pkg/registry/authentication/rest/                   # Authentication API resource registration
plugin/pkg/admission/workloadidentityfederation/    # Cross-namespace consent and namespace cap admission
pkg/kubeapiserver/authenticator/workloadidentityfederation/ # Dynamic issuer and federation authenticator
pkg/kubeapiserver/authenticator/                    # Authenticator-chain integration
pkg/kubeapiserver/options/                           # Operator cache and namespace-limit configuration
pkg/features/                                        # Off-by-default feature-gate registration
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/     # Admin, edit, and view permissions
staging/src/k8s.io/kubectl/pkg/cmd/create/          # `kubectl create workloadidentityfederation`
staging/src/k8s.io/kubectl/pkg/describe/             # Federation describe output
```

Generated API clients, deep-copy/conversion code, OpenAPI/protobuf artifacts, and RBAC policy test data must be produced by the repository's generation workflows, not edited by hand.

**Structure Decision**: Extend the built-in Kubernetes authentication API and control-plane packages. Keep API definitions in staging and Kubernetes-specific storage, admission, and authenticator wiring in the root module. Reuse standard `SelfSubjectReview`/`TokenReview` identity propagation and the kubectl `UserInfo.Extra` display path.

