# Phase 0 decisions

## Serving and persistence

**Decision.** Selectively enable the two resources in pkg/controlplane/instance.go and hard-gate v1alpha1Storage in pkg/registry/admissionregistration/rest/storage_apiserver.go. Mirror validating admission policy status storage and webhook strategies with namespace scope. Explicitly choose alpha storage encoding.

**Rationale.** The alpha version defaults off. Broad enablement exposes unrelated APIs. Removing REST registration preserves data.

**Alternatives considered.** CRDs require external lifecycle management. A list before create races across servers. Instead compare a per-home revision key in the same etcd transaction as create after reading that key and consistently counting both prefixes. Advance it on successful creation only. Deletes can only reduce the count. Retry conflicts with fresh reads, skip writes for dry run and disallow create-on-update bypasses. Require colocated storage and identical limits across servers.

## Dispatch and freshness

**Decision.** Extend existing webhook plugins through an injected source. Use consistent namespace reads and a configuration index fenced by storage progress for both kinds before selection. Wait for caches to reach a fresh read revision or fall back to consistent lists. Never use stale positive or negative decisions. Benchmark this first.

**Rationale.** pkg/kubeapiserver/options/plugins.go already places mutating policy before cluster webhooks. The mutating dispatcher tracks reinvocation by UID. The validating dispatcher uses goroutines and needs an ordered team path. A plain informer can miss a pause, first request or ownership change.

**Alternatives considered.** Independent plugins duplicate reinvocation state. Per-request full scans scale poorly. A linearizable fence may exceed SC-004. Treat measured overhead as a release gate, batch concurrent read barriers only for requests present before the barrier starts.

## Trust decisions

**Decision.** Use operator-managed admission plugin configuration shared by both stages for trusted provisioning identities and explicit delivery grants. Enforce reserved label writes on all Namespace write paths, including while dispatch is disabled via prerequisite platform policy. Bootstrap only independently attested existing namespace UIDs. Require a trusted provisioner for new ownership assignments and verify persisted membership against platform attestations keyed by UID and value.

**Rationale.** Labels alone are self-assertions. A caller's privileges cannot authorize delivery on behalf of the recipient. Use a dedicated TLS client and live Secret resolution. Keep grants outside tenant control.

**Alternatives considered.** Reusing the cluster webhook client risks implicit credentials. Generic Secret read rights would expose shared subscriptions. Free-form remote errors can echo private data, so use operator-approved public messages only.

## Operations

**Decision.** Authorize pause changes with a separate RBAC verb. Persist per-entry observations using optimistic status updates, serialize by configuration and merge conflicts by observation sequence. Use server completion order at successful status commit for concurrent calls.

**Rationale.** Ordinary patch rights cannot distinguish annotations. Process-local counters lose consecutive errors across replicas.

**Alternatives considered.** A global bypass would suspend independent checks. Synchronous status writes on the admission path add latency and recursion. Use bounded background work with explicit retry and failure reporting.
