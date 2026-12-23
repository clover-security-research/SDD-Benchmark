# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

## Summary

Add an alpha, off-by-default namespaced `WorkloadIdentityFederation` API to Kubernetes. The API server will verify external OIDC tokens through its existing bearer-token path, then map a valid token to the live UID and groups of a referenced ServiceAccount. A dynamic authenticator will reuse issuer discovery and signing-key state while evaluating federation-specific audiences, subjects, CEL rules, and mappings from watched API objects. It will be appended after operator-configured token authenticators, including webhook authentication, so configured identities retain precedence. Target-namespace-owned grants will authorize cross-namespace ServiceAccount references. Status, bounded diagnostics, metrics, audit identity extras, and a kubectl create workflow complete the alpha experience.

## Technical Context

**Language/Version**: Go 1.27.0 (root `go.mod`)

**Primary Dependencies**: Kubernetes API machinery and generated clients/codecs; existing `k8s.io/apiserver/plugin/pkg/authenticator/token/oidc` verifier; CEL claim-rule support; client-go informers/listers; generic etcd registry and ResourceQuota admission accounting; kubectl Cobra commands.

**Storage**: Built-in namespaced resources stored through the Kubernetes generic registry and configured etcd backend. Federation issuer/JWKS and resource state are cached per API server from watches; status is persisted through the status subresource.

**Testing**: Go unit tests for API validation, claim evaluation, verifier/cache, status, and CLI; API-server integration tests for CRUD, authentication precedence, TokenReview, revocation, limits, audit and metrics. Use repository `make test WHAT=...` and integration targets when implementation is performed.

**Target Platform**: Kubernetes API server and kubectl across supported Kubernetes platforms; external HTTPS OIDC issuers.

**Project Type**: Kubernetes control-plane API/authentication feature and kubectl CLI extension in the existing monorepo.

**Performance Goals**: Preserve the spec target of 1,000 federated requests/second/API server and no more than 2 ms added p99 request latency. Issuer discovery/JWKS refresh must happen asynchronously and be shared per issuer, not on every request.

**Constraints**: Feature gate is alpha and false by default. Issuer and discovery URLs use HTTPS; network fetches must be bounded, reject redirects, cap response sizes, honor configured CA material, and use API-server egress controls. Fetches to loopback, link-local, and control-plane service destinations are denied; private issuers require operator-configured egress policy. Token checks allow at most 60 seconds of clock skew. Federation, grant, and ServiceAccount changes must stop prior access within 60 seconds. No successful-auth token, subject, issuer, or namespace values are metric labels. Namespace cap is 50 by default and must hold under concurrent creates across API servers. Generated files are changed only through `make update`; staged `k8s.io/*` APIs remain the public source of truth.

**Scale/Scope**: Up to 50 federations per namespace by default, up to 20 recent distinct subjects per federation, multiple federations per issuer, and 1,000 requests/second per API server as specified.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` contains only unfilled template placeholders, so it defines no ratified principles or gates. The supplied repository `AGENTS.md` rules apply: keep the change focused, use native Kubernetes Go/API machinery, preserve staging as the source of public `k8s.io/*` APIs, regenerate generated output with `make update`, and include the required Go license boilerplate in source files.

| Gate | Result | Evidence |
|---|---|---|
| Project conventions and structure | PASS | Uses existing API, registry, authenticator, feature-gate, and kubectl packages; no new project or framework. |
| API and auth compatibility | PASS | Alpha resource/version and behavior are feature gated; token authentication remains on the standard bearer-token path. |
| Security and revocation | PASS | Enforces issuer/signature/time/audience/subject/claim checks, target-owned cross-namespace consent, live ServiceAccount UID, bounded issuer fetches, and a 60-second stale-state ceiling. |
| Scale and concurrency | PASS WITH DESIGN REQUIREMENT | Async shared issuer verification and bounded status writes address request cost; the per-namespace limit uses quota admission accounting and must not be implemented as an informer LIST/count check. |
| Generated artifacts | PASS | Public types and generated clients/codecs are generated from staging sources using repository generators. |

There are no constitution-defined violations to justify. The quota-accounting implementation is a required design constraint: implementation must prove its reservation/update semantics enforce the configured hard maximum across concurrent API-server writes.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── workload-identity-federation-api.md
└── tasks.md              # Phase 2; not created by this plan
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/authentication/v1alpha1/       # Public API types
staging/src/k8s.io/client-go/                         # Generated typed clients, informers, listers
pkg/apis/authentication/                              # Internal API types, defaults, validation, conversions
pkg/registry/authentication/                          # Generic REST storage and status strategies
pkg/controlplane/apiserver/                           # API group registration and storage plumbing
pkg/kubeapiserver/authenticator/                      # Dynamic WIF token authenticator and lifecycle wiring
pkg/features/                                         # WorkloadIdentityFederation alpha feature gate
staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/ # Shared OIDC verification extension, if needed
staging/src/k8s.io/kubectl/pkg/cmd/create/             # `kubectl create workloadidentityfederation`
staging/src/k8s.io/kubectl/pkg/cmd/describe/           # Generic resource description; custom output only if needed
pkg/controller/...                                    # Optional async status aggregation, if kept outside API-server auth manager
```

**Structure Decision**: Extend the existing Kubernetes monorepo packages. Serve `WorkloadIdentityFederation` and `WorkloadIdentityFederationGrant` from `authentication.k8s.io/v1alpha1`. Keep the authentication implementation in the kube-apiserver authenticator path, where the standard bearer authenticator and TokenReview already converge. Add only a narrow OIDC verifier extension if the existing verifier cannot expose verified claims and share issuer state safely; do not duplicate JWT signature, time, discovery, or JWKS logic in a Kubernetes-only implementation.

## Phase 0: Research

See [research.md](research.md). The main design choices are dynamic per-object claim evaluation over shared issuer verification, an explicit target-owned grant for cross-namespace references, standard API-server resource/status storage, and quota-based namespace cap enforcement.

## Phase 1: Design & Contracts

See [data-model.md](data-model.md), [contracts/workload-identity-federation-api.md](contracts/workload-identity-federation-api.md), and [quickstart.md](quickstart.md).

## Post-Design Constitution Check

PASS. The design uses the repository's existing API and authentication extension points, preserves public API staging rules, bounds network and status work, and addresses every gate listed above. The constitution remains an unfilled template; this check uses the applicable repository contribution rules and feature requirements.

## Complexity Tracking

No constitution violations. The additional `WorkloadIdentityFederationGrant` resource is needed to make cross-namespace consent target-controlled and revocable without granting the source federation administrator authority over the target namespace. Shared issuer verification and quota admission are required to meet the latency, duplicate-issuer, revocation, and concurrent-cap requirements.
