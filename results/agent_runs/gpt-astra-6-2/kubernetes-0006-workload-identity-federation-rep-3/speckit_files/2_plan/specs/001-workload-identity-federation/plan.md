# Implementation Plan: Namespaced Workload Identity Federation

**Feature branch** `001-workload-identity-federation` (checkout is detached) • **Date** 2026-12-25 • **Input** [spec.md](spec.md)

## Summary

Add a native namespaced alpha policy that authenticates an externally issued workload credential as a live ServiceAccount. Cluster operators approve issuer reachability and attribute delegation. Teams select credentials and grant cross-namespace consent on the destination account. Introduce the API and its verifier together under the default-off WorkloadIdentityFederation gate targeting v1.39.

## Technical Context

| Area | Implementation baseline |
|---|---|
| Language and platform | Go 1.27.0 per root go.mod, Kubernetes HA control plane and kubectl |
| Dependencies | Staged API machinery, apiserver, client-go, component-base, vendored OIDC/JOSE and CEL |
| Storage | Native versioned REST storage in etcd with status subresource. Per-apiserver indexes, verifier cache and refresh workers |
| Tests | Go unit/race tests, real etcd integration tests, multi-apiserver auth integration, kubectl command tests and comparative load run |
| Budget | At 1,000 federated requests/s/server, p99 increase ≤2 ms. Recovery and revocation measured on every replica. Subject observations visible within one minute |
| Scale | Default cap 50 policies per namespace, 100 teams per central policy and 140 trusting clusters per common audience |

## Constitution Check

Pre-research gate passed. The repository constitution contains unratified template fields and supplies no additional normative principles. Use the checkout's contributor rules: native staging APIs, inward-only imports from the main module to staging, generated artifacts through make update, licensed Go files and focused regression tests. Post-design gate passed. The design reuses existing auth, RBAC and client infrastructure, requires no module edits and leaves generated code to the generators.

## Project Structure

| Location | Changes during implementation |
|---|---|
| staging/src/k8s.io/api/authentication/v1alpha1, pkg/apis/authentication | Public types, lists, registration, internal conversion/defaulting, field validation and round-trip tests |
| pkg/registry/authentication, pkg/controlplane, cmd/kube-apiserver/app | Resource/status strategies, gate and resource registration, storage priorities, informer lifecycle and flag wiring |
| staging/src/k8s.io/apiserver/pkg/{apis/apiserver,storage}, pkg/kubeapiserver/{options,authenticator} | Versioned operator trust configuration, reload, opt-in atomic create limit, chain integration and review audiences |
| pkg/features, pkg/registry/core/serviceaccount, plugin/pkg/auth/authorizer/rbac/bootstrappolicy | Alpha gate, target consent validation and scoped role aggregation |
| staging/src/k8s.io/client-go, staging/src/k8s.io/kubectl/pkg/{cmd/create,describe} | Generated typed clients/apply configurations/informers, create alias and typed describe output |
| test/integration/auth, test/integration/apiserver | End-to-end identity, HA revocation, lifecycle, concurrency and performance fixtures |

Feature documents comprise this plan, [research](research.md), [data model](data-model.md), [interface contracts](contracts/federation.md), and [validation guide](quickstart.md).

## Implementation sequence

1. **Serve and persist (FR-001–005, FR-013).** Register gate and storage version, expose discovery and OpenAPI only when served, honor resource configuration throughout. Implement normal and status strategies, server-side apply resets, namespace filtering, capped create, and profile/consent validation. Aggregate main-resource reads to view (inherited by edit/admin) and writes to admin. Keep status separate. Generate protobuf, conversions, clients, OpenAPI and lifecycle artifacts using make update.
2. **Establish trust (FR-005, FR-008, FR-010).** Load profiles before enabling workers, build the transport, compile policy validation and claim mappings, establish informers and key readiness. Feed all users of a trust tuple from shared results. Avoid remote calls under global locks or on ordinary request paths.
3. **Resolve identity (FR-006, FR-007, FR-009, FR-012).** Index candidates by issuer/audience and consent by account name and source UID. Treat unverified routing hints only as candidate filters. Walk stable precedence until a candidate fully passes. Use serviceaccount identity helpers, then pass the result through the normal request and audit filters. Verify new tokens independently. Add the bounded exact-token cache and freshness barriers described in research. Configure cache TTL via --workload-identity-federation-cache-ttl (default 15m, zero disables reuse) and namespace limit via --workload-identity-federation-max-per-namespace (default 50, positive). Configure identical limits and trust profiles across replicas.
4. **Report observations (FR-010–012, FR-014).** Enqueue all policies affected by readiness/target changes. Batch successful subject updates on each replica at intervals short enough for retries within one minute. Merge by UID under status resourceVersion conflicts. Skip unchanged writes, reject stale generation work, protect status from tenant writes and publish low-cardinality metrics. Wire kubectl create/describe and validate whoami through the existing SelfSubjectReview client.
5. **Release checks.** Run the quickstart matrix with cold and warm caches. Exercise gate-off startup and downgrade against existing storage, then re-enable and rebuild from live state. Disable authentication, refresh, status updates and API serving whenever the resource is disabled. Leave persisted objects readable after returning to a compatible gated binary. Finish mixed-version rollouts before relying on federation; disable/drain every enabled replica for cluster-wide shutdown.

## Complexity Tracking

No constitution exceptions. Cross-key capacity enforcement and freshness leases require explicit real-etcd and stalled-watch validation before release.
