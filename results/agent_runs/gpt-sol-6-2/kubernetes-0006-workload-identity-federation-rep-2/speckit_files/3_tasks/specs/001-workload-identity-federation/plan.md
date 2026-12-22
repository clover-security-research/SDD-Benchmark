# Implementation Plan: Namespaced Workload Identity Federation

**Feature identifier** — `001-workload-identity-federation` (detached checkout)  
**Date** — 2026-12-09  
**Input** — [Feature specification](spec.md)

## Summary

Serve a gated native namespaced trust resource and authenticate approved external OIDC tokens as live Kubernetes ServiceAccounts. Extend kube-apiserver's existing bearer authentication path and reuse structured OIDC and CEL primitives, API machinery, RBAC, audit and kubectl. Keep issuer retrieval and status publication asynchronous. Bound authorization freshness separately from verification cache lifetime.

## Technical Context

| Area | Design |
|---|---|
| Language | Go 1.27.0 per repository go.mod |
| Dependencies | API machinery, etcd3 storage, client-go, go-oidc, CEL, component-base metrics and Cobra already in the checkout |
| Storage | Native objects and status in etcd, ServiceAccount metadata for instance-bound consent, in-process issuer and verification state |
| Testing | Go unit tests, Kubernetes integration test harness with controlled TLS issuers and shared etcd, kubectl command tests, and acceptance runs against enabled clusters |
| Platform | kube-apiserver and kubectl on existing Kubernetes platforms |
| Performance | At most 2 ms p99 additional latency at 1,000 requests/sec per instance with ready issuers and fresh tokens in the workload |
| Constraints | Default-off v1.39 alpha target, revocation on every instance within 60 seconds, issuer refresh every ten minutes, status history of 20 subjects, cap default 50 per namespace, cache TTL default 15 minutes |
| Scope | Bearer federation, lifecycle, operator policy, CLI and telemetry in Kubernetes. The external CI action has its own release. |

## Constitution Check

**Before research.** The constitution is an unfilled template. Repository contributor guidance supplies the applicable gates. Use staged public types, preserve staging dependency direction, and use Kubernetes generators for derived files. Plan relevant unit, integration and end-to-end validation.

**After design.** Pass. The interfaces fit the existing API and CLI trees, and reuse the current dependencies and Go conventions. Use `make update` for derived files, required boilerplate in new Go sources, and repository test targets. A storage-level create predicate and the protected target subresource address the concurrency and consent requirements separately. See [research](research.md) for design choices.

## Project Structure

| Location | Planned integration |
|---|---|
| `staging/src/k8s.io/api/authentication/v1alpha1/`, `pkg/apis/authentication/` | Types, registration, defaults, validation, conversions and generated clients/schema |
| `pkg/registry/authentication/`, `pkg/registry/core/serviceaccount/`, `cmd/kube-apiserver/app/` | Namespaced REST storage and status, target approval, rebind, short names and version priority |
| `staging/src/k8s.io/apiserver/pkg/storage/etcd3/` | Optional atomic prefix-cap check for the federation create path |
| `pkg/features/`, `pkg/kubeapiserver/options/`, `pkg/kubeapiserver/authenticator/` | Gates, flags, validated operator configuration and authenticator lifecycle |
| `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/` | Reusable verifier and claim evaluation seams for federation |
| `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/` | Aggregated namespace permissions and controller access where required |
| `staging/src/k8s.io/kubectl/pkg/{cmd/create,describe,cmd/auth}/` | Create, describe and identity output |
| `test/integration/{auth,apiserver/oidc,controlplane/audit}/` | End-to-end API-server behavior with controlled dependencies |

## Implementation Design

1. Register the API, gate, flags and operator policy. Use resource serving checks in both REST installation and authenticator startup. Keep data readable by compatible builds when reenabled and guard protected ServiceAccount metadata across gate transitions. Enforce the namespace cap at object creation regardless of quota admission settings.
2. Install approval and binding storage with explicit authorization and optimistic concurrency. Reconcile current target state and persist the initial UID before authenticating. Treat deletion timestamps and mismatched or stale observation state as inactive. Keep control-plane trust reads and status writes independent of the request identity being authenticated.
3. Maintain issuer discovery and key snapshots using policy-checked transport and bounded refresh workers. Compile valid rule sets outside request handling. Index ready candidates by issuer and effective audiences. Order deterministically, skip failed candidates, verify signature and timestamps, evaluate subjects and claim policy, and construct the ServiceAccount identity. Check freshness and current trust before returning success. Preserve prior authenticator results and errors when federation cannot authenticate.
4. Configure issuer conditions, approval state and recent subject history through the status subresource. Sanitize diagnostics before publication, with a 1 KiB limit for approved response content. Record metrics without issuer, token, subject or namespace labels. Send the ordinary identity to TokenReview, SelfSubjectReview and auditing.
5. Wire kubectl create, reuse generic describe and whoami, and verify output. Exercise HA revocation, token verification invariants, transport policy, cap concurrency and load. Cover requirements and acceptance criteria using the [validation guide](quickstart.md).

## Phase Outputs

- Phase 0 — [Research and decisions](research.md)
- Phase 1 — [Data model](data-model.md), [interface contract](contracts/interfaces.md) and [validation guide](quickstart.md)
