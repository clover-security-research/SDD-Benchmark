# Implementation Plan: Cross-Namespace Secret Sharing

**Branch** `001-share-secrets` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-25 · **Spec** [Feature specification](spec.md)

## Summary

Add namespaced built-in publications and requests, a controller that materializes ordinary core objects, and a peer-only fetch interface. Keep authorization for existing local pulls bound to identity. Recheck push and remote grants on each delivery.

## Technical Context

- **Language and platform** Go 1.27.0, Kubernetes control plane and kubectl, v1.39 alpha.
- **Dependencies** Existing apimachinery, generic apiserver, client-go informers and workqueues, component-base metrics, Cobra and Go TLS. No new module.
- **Storage** Standard etcd REST stores for sharing resources and status. Core objects hold copies. Peer configuration stays operator-local.
- **Testing** Go package tests, real API server and etcd integration, two-cluster TLS fixtures, kubectl and workload e2e, scale pilot.
- **Targets** 99% local within 60s, all healthy remote within 120s, both fleet rotations under 120s across 4,100 namespaces. Discover push changes within 10 minutes.
- **Constraints** Default off, no migration, no credential-bearing diagnostics. Exclude templating, converters, per-destination push naming and new encryption.

## Constitution Check

Before research — pass. The constitution contains placeholders only. Apply repository staging boundaries, boilerplate, generator ownership and meaningful tests. Keep the design within the specified alpha scope.

After design — pass. Public types and CLI stay in staging with no reverse imports. Use hack/boilerplate/boilerplate.go.txt and make update for generated clients, schema, conversions, protobuf, deepcopy and fixtures. Review generated diffs and run make verify. No module edits or exceptions.

## Project Structure

### Documentation (this feature)

- [Research](research.md)
- [Data model](data-model.md)
- [Resource and CLI contract](contracts/api.md)
- [Peer protocol](contracts/peer.md)
- [Validation guide](quickstart.md)

### Source code (repository root)

| Area | Existing integration points and proposed packages |
|---|---|
| Public API and clients | staging/src/k8s.io/api/sharing/v1alpha1, staging/src/k8s.io/client-go |
| Internal API | pkg/apis/sharing/{install,v1alpha1,validation}, pkg/registry/sharing/{rest,secretexport,secretimport} |
| Serving | pkg/features/kube_features.go, pkg/controlplane/{import_known_versions.go,instance.go}, pkg/controlplane/apiserver/{apis.go,aggregator.go}, cmd/kube-apiserver/app/options |
| Runtime | pkg/controller/secretsharing, cmd/kube-controller-manager/{app,app/options,names}, pkg/controller/apis/config |
| Authorization | plugin/pkg/auth/authorizer/rbac/bootstrappolicy/{policy.go,controller_policy.go} |
| CLI | staging/src/k8s.io/kubectl/pkg/{cmd/create,describe} |
| Verification | adjacent Go tests, test/integration/secretsharing, test/e2e/common/storage |

## Integration sequence

1. Register types, scheme, discovery priority, status and peer storage. Explicitly enable the alpha version by default only with CrossNamespaceSecretSharing on. Honor explicit runtime disablement. Test both gate states, round trips, create via apply, immutable binding and status isolation.
2. Wire the controller descriptor with the same gate and independent controller selection. Require discovery before starting. Use a dedicated service account with only required core reads, destination writes, Events, sharing reads, status and finalizer updates. Stop workers on API withdrawal, confirm the live parent before writes and never prune on shutdown. Disable workers first during rollback, then unserve the API. Resume persisted bindings on re-enable.
3. Reconcile local pulls first, then consent-based pushes through the same projection and claim logic in [data model](data-model.md). Index imports by export UID and exports by source. Namespace events reevaluate selectors and current listings. Rescan every five minutes. Queue delayed bootstrap expiry and peer refresh independently. Retry transient failures with bounded backoff and reset on relevant changes.
4. Add [peer delivery](contracts/peer.md), CLI, role rules and diagnostics. Coalesce consumer status writes per export, compare before updating and ignore status-only triggers. Spread remote timers, bound workers and tune client QPS and burst against measured API throttling. Cancel stale batches on source or policy changes.
5. Validate [acceptance scenarios](quickstart.md) before rollout. Benchmark destination writes separately from status convergence. Record queue delay, throttling, object sizes and API load at fleet scale. Keep feature enablement opt-in throughout alpha.

## Complexity Tracking

No gate exceptions.
