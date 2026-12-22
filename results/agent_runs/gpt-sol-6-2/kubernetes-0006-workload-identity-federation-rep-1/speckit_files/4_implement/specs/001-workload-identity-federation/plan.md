# Implementation Plan — Namespaced Workload Identity Federation

**Spec Kit branch** `001-workload-identity-federation` (checkout is detached)  
**Date** 2026-12-09  
**Input** [Feature specification](spec.md)

## Summary

Add opt-in, namespaced JWT federation to kube-apiserver for CI and build-cluster workloads. A verified credential resolves to one UID-bound runtime ServiceAccount. A new destination-side grant controls cross-namespace delegation. Existing Kubernetes authorization applies to the resulting identity.

## Technical Context

| Area | Decision |
|---|---|
| Language | Go 1.27.0 from the checkout's root module |
| Dependencies | Generic API registry, etcd, typed client-go watches, Kubernetes structured JWT CEL, vendored JOSE, Go HTTP/TLS, component-base metrics |
| Storage | Built-in alpha objects in etcd, plus bounded per-server indexes and verification state |
| Testing | Go unit tests and benchmarks, real-etcd API integration, HA revocation and two-cluster acceptance |
| Platform | kube-apiserver and kubectl, targeting Kubernetes v1.39 alpha |
| Performance | Added p99 latency ≤2 ms at 1,000 requests/s/server with fresh tokens, measured against equivalent API work |
| Constraints | Disabled by default, 60-second revocation and subject publication targets, periodic discovery and key refresh within 10 minutes |
| Scale | Default 50 federations per namespace, one central federation serving at least 100 independently approved destinations |

## Constitution Check

**Before research** — The constitution is an unfilled template. The repository instructions govern source placement, generators, licensing and relevant tests. The plan adds to the built-in control plane and kubectl and uses existing dependencies.

**After design** — Pass. Staged packages own public API and client code, internal storage and control-plane wiring stay under Kubernetes, and all generated artifacts are produced through `make update`. Unit, integration and acceptance coverage is mapped below. No constitution exceptions identified.

## Project Structure

```text
specs/001-workload-identity-federation/
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── api.md
│   └── authentication.md
└── quickstart.md
```

| Repository path | Intended change |
|---|---|
| `staging/src/k8s.io/api/authentication/v1alpha1/`, `pkg/apis/authentication/`, `staging/src/k8s.io/client-go/` | Versioned and internal types, schemes, validation, defaulting and generated clients |
| `pkg/features/`, `pkg/registry/authentication/`, `cmd/kube-apiserver/app/` | Feature gate, namespaced storage, status strategy and discovery |
| `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/`, `pkg/quota/v1/evaluator/` | Aggregation and enforced per-namespace quota |
| `pkg/controlplane/apiserver/`, `pkg/kubeapiserver/authenticator/`, proposed `pkg/kubeapiserver/federation/` | Operator configuration, per-server lifecycle, verifier, status and metrics |
| `staging/src/k8s.io/apiserver/pkg/authentication/cel/`, `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/` | Shared claim validation and mapping semantics |
| `staging/src/k8s.io/kubectl/pkg/cmd/create/`, `staging/src/k8s.io/kubectl/pkg/describe/` | Create command and federation describer |
| `test/integration/auth/`, `test/integration/apiserver/oidc/` | Registration, identity, policy, issuer and HA validation |

## Implementation Design

1. Register the alpha APIs, access rules and quota together. Add discovery, conversion, defaulting, storage and write validation. Verify gate-off, explicit runtime-config disablement and downgrade behavior with objects already stored. The cap must hold during concurrent creates across servers. **FR-001–006**
2. Compile claim policy on write and build immutable indexed snapshots on each server. Bind delegations to ServiceAccount UIDs and require destination grant UIDs to match stored object references. Bound stale policy use using a source-backed freshness lease. **FR-003–008, FR-010**
3. Wire federation after the existing token chain, outside its result cache. Verify every fresh token, recheck request-specific and live policy on cache hits, and preserve ServiceAccount authorization and audit identity. Exercise request authentication, TokenReview and SelfSubjectReview. **FR-007–010, FR-013**
4. Publish conditions and sampled-by-time status updates, wire CLI support and register bounded-cardinality metrics. Test successful subject recency, issuer diagnostics and audit attribution. **FR-011–014**
5. Run the [validation guide](quickstart.md), including deployment on two clusters, build-cluster issuer, HA revocation under load, group delegation, 100-target enrollment, and a fresh-token latency comparison. **SC-001–005**

## Complexity Tracking

No constitution exceptions.
