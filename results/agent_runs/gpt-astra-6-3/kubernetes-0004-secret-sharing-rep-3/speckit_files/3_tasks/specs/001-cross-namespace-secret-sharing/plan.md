# Implementation Plan for Cross-Namespace Secret Sharing

**Branch** `001-cross-namespace-secret-sharing` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Feature requirements](spec.md)

## Summary

Add namespaced SecretExport and SecretImport APIs, a gated kube-controller-manager controller and authenticated peer subresources. Keep workloads on ordinary Secrets and ConfigMaps. Resolve local authorization at creation, preserve binding identity across rotation and verify remote authorization at each fetch.

## Technical Context

| Area | Choice |
|---|---|
| Language and dependencies | Go 1.27.0, existing apimachinery, generic apiserver, client-go, component-base metrics and Go TLS |
| Storage | Existing API server etcd, ordinary core objects and protected ownership records |
| Testing | Go table tests, fake clocks, httptest TLS peers, real apiserver/etcd integration and Ginkgo e2e |
| Platform and scope | Kubernetes control plane and kubectl, v1.39 alpha, single and paired clusters |
| Performance | Healthy local p99 ≤60s, all remote ≤120s, 4,100 namespaces under 120s, new push matches ≤10m |
| Constraints | Default off, no workload or storage migration, no sensitive diagnostics, trusted namespace provisioning |

## Constitution Check

Before research, pass. The constitution contains placeholders only. Apply AGENTS.md licensing, staging boundaries, generated-file rules and meaningful tests. After design, pass. No new dependency, hand-edited generated output or staging import of the root module is required. No exceptions.

## Project Structure

### Documentation

Under `specs/001-cross-namespace-secret-sharing/` use [research](research.md), [data model](data-model.md), [API and operations contract](contracts/sharing.md) and [validation guide](quickstart.md) alongside this plan and the specification.

### Source code

| Repository path | Responsibility |
|---|---|
| staging/src/k8s.io/api/sharing/v1alpha1, pkg/apis/sharing | External and internal types, install, conversions, defaulting, validation |
| staging/src/k8s.io/client-go, staging/src/k8s.io/kubectl/pkg/describe | Generated clients, apply configurations, listers and informers, safe describe output |
| pkg/registry/sharing, pkg/controlplane/instance.go, pkg/controlplane/apiserver/aggregator.go | REST strategies, binding, peer endpoints, provider wiring and discovery priority |
| pkg/features/kube_features.go, cmd/kube-apiserver/app/options, pkg/kubeapiserver/options/plugins.go | Versioned gate, operator settings and registration of plugin/pkg/admission/secretsharing |
| pkg/controller/secretsharing, cmd/kube-controller-manager/app | Descriptor, options, queues, delivery, peer client, events and metrics |
| plugin/pkg/auth/authorizer/rbac/bootstrappolicy | Aggregated user grants and dedicated controller role |
| test/integration/secretsharing, test/e2e/apimachinery | API, controller, authorization, lifecycle and fleet scenarios |

Follow existing built-in group registration including scheme, API enablement, OpenAPI and code generation inputs. Run `make update` for generated outputs and inspect the diff. Use repository boilerplate on new Go files.

## Integration sequence

1. Establish types, status boundaries, role aggregation and gated storage. Share one eligibility evaluator across REST binding and controller status. Require provenance protection when enabled. Verify discovery, validation, apply, patch, authorization and gate-off behavior before enabling writes.
2. Register a requiredFeatureGates descriptor and dedicated service account. Wait for cache sync. Index exports by source and imports by export UID and target. Watch namespace changes, sources, targets, imports and exports. Enqueue only affected destinations, using one filtered source snapshot per rotation and discarding stale work. Rescan every five minutes for missed matches. Schedule bootstrap expiry precisely.
3. Serialize claims per destination using the [lifecycle rules](data-model.md). Recheck current namespace UID, binding, push consent and source generation before writes. Use optimistic concurrency, retry conflicts from fresh state and back off failures independently. Reconcile orphaned claims at startup and on deletion. Suppress unchanged writes and status feedback loops.
4. Add peer fetch and receipt handlers, jitter initial polls within one interval, bound timeouts and retry without delaying healthy refreshes. Add safe diagnostics, events, describe output and metrics per [contract](contracts/sharing.md).
5. Batch recipient status updates per export with a short bounded flush interval and resourceVersion retries. Merge peer receipts without losing local changes. Benchmark serialized status at pilot size against storage limits. Budget client QPS, workers and API fairness for destination, claim and status traffic using measured throughput. Test saturation and restart recovery before rollout.

## Rollout and verification

Follow [quickstart](quickstart.md). Enable API servers consistently before controllers. Stop legacy writers before adoption. Pause push independently for staged rollout. For rollback stop controllers first, disable peer access and the gate on all servers, preserve stored records and copies, then verify ordinary reads. Re-enable with the same configuration and reconcile live identities before resuming. Track SC-06 separately through Corvel's v1.40 migration and three partner guides by v1.41 beta. These require external confirmation.
