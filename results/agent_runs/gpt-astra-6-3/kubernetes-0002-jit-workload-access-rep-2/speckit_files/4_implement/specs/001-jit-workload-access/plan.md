# Implementation Plan: Just-in-Time Workload Access

**Branch** `001-jit-workload-access` (Spec Kit identifier, detached HEAD d576041686e) | **Date** 2026-12-25 | **Spec** [feature specification](spec.md)

## Summary

Introduce a default-off Kubernetes v1.39 Alpha API. The API server owns grant transitions, stream admission, recording and shutdown. The controller manager reconciles delayed work. Ordinary Pod commands keep their existing URLs. Built-in kubectl access manages requests and evidence.

## Technical Context

| Area | Choice |
|---|---|
| Language and platform | Go 1.27.0 per go.mod, Kubernetes control plane, Linux host debugging, kubectl |
| Dependencies | Existing apimachinery, apiserver, client-go, component-base, Cobra and streaming packages |
| Storage | Native namespaced access.k8s.io/v1alpha1 resources in etcd with private operational records |
| Testing | Go table and race tests, fake clocks, real etcd multi-server integration, Ginkgo e2e and timed drills |
| Performance | First prompt under two minutes in 19/20 drills, one winner among 100 starts, immediate cutoff and closure within 30 seconds |
| Scope and constraints | Multiple API servers, direct and delegated streams, eight-hour ceiling, 256 KiB units, 720-hour default retention |

## Constitution Check

Before research — Pass. The constitution is an unratified placeholder with no substantive gates. Apply repository instructions for staging boundaries, license headers, generators and focused tests.

After design — Pass. Shared interfaces live in staging without Kubernetes imports. Concrete wiring stays in the main module. Use hack/boilerplate/boilerplate.go.txt for new Go files and make update for generated clients, schemas, conversions, protobuf and fixtures. No module changes or exceptions planned.

## Project Structure

### Documentation

[Research](research.md), [data model](data-model.md), [API and CLI contracts](contracts/access.md) and [validation guide](quickstart.md) accompany this plan.

### Source code

| Repository path | Responsibility |
|---|---|
| staging/src/k8s.io/api/access/v1alpha1 and staging/src/k8s.io/client-go | Versioned types, generated clients, informers and apply support |
| pkg/apis/access and pkg/registry/access | Internal types, defaults, validation, storage strategies and action handlers |
| pkg/features, pkg/controlplane/instance.go and pkg/kubeapiserver | Gates, scheme, storage provider, resource config, authentication and authorization |
| plugin/pkg/auth/authorizer/rbac/bootstrappolicy | Gated roles and controller permissions |
| pkg/registry/core/pod/rest and staging/src/k8s.io/apiserver/pkg/util/proxy | Connect enforcement and transport hooks via injected interfaces |
| pkg/controller/workloadaccess and cmd/kube-controller-manager/app | Reconciliation and component configuration |
| staging/src/k8s.io/kubectl/pkg/cmd/access and parent cmd.go | Cobra commands and environment switch |
| test/integration/workloadaccess and test/e2e/auth | Shared-storage races, real client and kubelet drills |

## Implementation sequence

1. **API and review (FR-001–008).** Register WorkloadAccess on both binaries and opt in to the Alpha API via runtime config. Validate mode ordering at startup and structured reload in pkg/kubeapiserver/authorizer. Reject inconsistent enabled configurations. Install restricted REST verbs and role rules. Exercise defaults, policy errors, trusted identities, ownership walks, revision conflicts and terminal invariants before wiring streams.
2. **Streaming (FR-007–010, 012–014).** Keep authorization side-effect free. For enrolled namespaces deny uncovered GET and create, including synthetic checks. Return NoOpinion outside enrollment for ordinary users. Inject the same resolver into all three Connect paths before any upgrade proxy or translation branch. Cover SPDY, WebSocket v5 and tunneled port forwarding with and without ExtendWebSocketsToKubelet. Fence the final upstream channel until admission. Recheck Pod UID at handoff and bind the kubelet destination to that UID. Validate actual ports and channels. Never fall back to an unrecorded path. Add isolated console authentication only after direct and delegated requests can share accounting.
3. **Lifecycle (FR-010–015).** Reconcile by UID on watch, restart and delayed queue deadlines. Handle expired reservations, orphan sessions, escalation, debug Pods, notifications and retention idempotently. Use least-privilege controller credentials. Enforce debug Pod restrictions on creation and mutation through admission and on entry through Connect. Test admission refusal, isolation changes and cleanup on real nodes.
4. **Clients and operations (FR-015–017).** Register commands, printers, event watches and replay. Add audit annotations before upgrade and a distinct Metadata audit event on closure, including recovered ends. Register component-base metrics once. Validate disabled discovery, flag combinations and mixed-version rollout. Run [acceptance drills](quickstart.md) before enabling production namespaces.

## Operational limits

Estimate etcd capacity from measured encoded bytes per second multiplied by concurrent recording time over retention, plus indexes and replication. Load-test latency, quota alarms and compaction with sustained output. Stop affected capture on storage failure. Upgrade every replica and verify controller readiness before labeling. Drain and revoke before rollback, remove debug Pods and preserve evidence through retention before disabling its API.
