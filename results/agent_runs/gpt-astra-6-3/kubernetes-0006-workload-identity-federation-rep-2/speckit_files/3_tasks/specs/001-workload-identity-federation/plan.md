# Implementation Plan: Namespaced Workload Identity Federation

**Branch** `001-workload-identity-federation` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Add default-off v1.39 alpha trust objects and a final kube-apiserver token authenticator. Each successful candidate resolves one live local ServiceAccount. Existing authorization, admission, Pod Security and quota processing continue unchanged.

## Technical Context

- **Language and platform** — Go 1.27.0, HA kube-apiserver and kubectl.
- **Dependencies** — Generic registry, client-go informers and workqueues, etcd v3, go-jose, CEL, component-base metrics and Cobra.
- **Storage** — Namespaced etcd records and status, private transactional slot index, bounded per-server memory for verified signatures, compiled policies and keys.
- **Testing** — Go table tests with fake clocks and TLS servers, real etcd integration, multi-server and CLI scenarios in [quickstart](quickstart.md).
- **Performance and scope** — 1,000 requests/s/server for 15 minutes with fresh tokens, p99 delta ≤2 ms. Validate 140 clusters and over 100 central targets with raised limits. Revocation and activity reporting budget is 60 seconds.

## Constitution Check

Before research — Pass. The constitution contains only template placeholders. Apply repository rules for staging ownership, dependency management, licensing, generation and tests.

After design — Pass. Staging packages expose reusable interfaces without importing the root module. Use repository boilerplate for new Go files and make update for generated clients, informers, apply configurations, schema, protobuf, conversions, deep copies, feature lists and RBAC fixtures. No module edits or exceptions.

## Project Structure

### Documentation (this feature)

Under specs/001-workload-identity-federation/ use [research.md](research.md), [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md) alongside this plan and spec.md.

### Source Code (repository root)

1. **API and lifecycle (FR-001–006)** — Extend staging/src/k8s.io/api/authentication/v1alpha1 and pkg/apis/authentication registration, conversions, defaults and validation. Add strategies and status storage in pkg/registry/authentication and wire its rest provider. Register the gate in pkg/features and require both gate and runtime API enablement for storage, discovery, workers and fallback. Wire flags through pkg/kubeapiserver/options and control-plane construction. Update plugin/pkg/auth/authorizer/rbac/bootstrappolicy. Test disabled startup, downgrade with retained data and re-enable.
2. **Storage** — Extend staging/src/k8s.io/apiserver/pkg/storage/etcd3 through an optional create/delete constraint configured only for federations. Read a namespace slot map outside the resource list prefix and compare its revision in the same transaction as object creation or final removal. Retry conflicts with fresh state. Track UID per name, count terminating objects, handle dry-run, generated names, finalizers and collection deletes. Bootstrap absent maps from a consistent list with create-if-absent CAS. Keep empty maps. A reduced limit blocks only new creates. Require uniform limits across replicas during rollout.
3. **Authentication (FR-007–012)** — Build a lifecycle-bound manager in pkg/kubeapiserver/authenticator/federation. Start loopback informers after server startup, wait for sync and fresh snapshots, stop on cancellation. Follow [research decisions](research.md) for chain and review wiring. Extract shared helpers under staging/src/k8s.io/apiserver/pkg/authentication and pkg/apis/apiserver/validation within that module. Compile before persistence and again on observation. Use immutable indexes and the [verification sequence](data-model.md). Never block unrelated issuers on network refresh.
4. **Reporting (FR-013–017)** — Run keyed workers with loopback status-only writes, merge on conflict and register metrics once per server. Exercise request audit and review parity. Add Cobra creation and describe support in staging/src/k8s.io/kubectl/pkg/cmd/create and staging/src/k8s.io/kubectl/pkg/describe. Cover aliases, printers, dry-run and invalid flags.
5. **Release evidence** — Pair package tests with test/integration/auth coverage for each story. Run the acceptance matrix before enabling in pilots. Roll back by disabling the gate on every replica, verify discovery and access disappear, retain stored records and review trust before re-enabling.

## Complexity Tracking

No constitution exceptions.
