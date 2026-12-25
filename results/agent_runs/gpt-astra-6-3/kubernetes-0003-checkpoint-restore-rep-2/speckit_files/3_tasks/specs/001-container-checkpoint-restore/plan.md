# Implementation Plan: Container Checkpoint and Restore

**Branch** `001-container-checkpoint-restore` (Spec Kit identifier, checkout detached at `d576041686e`)  
**Date** 2026-12-25 · **Input** [Feature specification](spec.md)

## Summary

Deliver the v1.39 Alpha as a native API group, controller-manager reconciliation, kubelet capture and restore, Job recovery and kubectl commands. Keep metadata in Kubernetes and stream unchanged runtime archives to OCI registries. Prove the runtime contract with partner implementations before enabling workloads.

## Technical Context

| Area | Choice |
|---|---|
| Language and project | Go 1.27.0 Kubernetes monorepo, protobuf CRI v1, Cobra |
| Dependencies | apimachinery, generic registry, client-go informers and workqueues, component-base metrics and feature gates, net/http and vendored OCI types |
| Storage | etcd metadata and durable claims, HTTPS registry, private node staging and digest cache under the existing checkpoint directory |
| Platform | Linux nodes with compatible checkpoint/restore runtimes and plugins |
| Testing | Go table tests, fake clocks and CRI, httptest TLS registry, real API server/etcd integration, Ginkgo node and cluster e2e |
| Performance and scope | 40 independent restores with median readiness below 30 seconds versus 460 seconds cold, 120-second Job drill, 64 GiB default limit, bounded streaming buffers and per-digest fetch coalescing |

## Constitution Check

**Before research — pass.** The constitution contains only template placeholders. Apply AGENTS.md and the approved specification. Keep staging independent of Kubernetes internals, use licensed Go sources, generate derived files with make update and use repository dependency scripts only if required.

**After design — pass.** Shared public types stay in staging. Internal controllers consume staged clients. No manual generated or module edits, new language or separate deployment. Tests cover lifecycle, permissions, skew and runtime failures. No constitution exceptions.

## Project Structure

### Documentation (this feature)

[Research](research.md) · [Data model](data-model.md) · [Contracts](contracts/interfaces.md) · [Validation guide](quickstart.md) under `specs/001-container-checkpoint-restore/`.

### Source code (repository root)

| Location | Responsibility |
|---|---|
| staging/src/k8s.io/{api,client-go,kubectl} | checkpoint/v1alpha1, core/v1 Container field, generated clients and command registration |
| pkg/apis/{checkpoint,core}, pkg/registry/{checkpoint,core}, pkg/controlplane | internal types, conversion, validation, REST strategies, storage provider and discovery |
| pkg/features, cmd/kube-controller-manager/app, pkg/controller/{checkpoint,job} | gates, configuration, reconciliation and replacement |
| plugin/pkg/auth/authorizer/{rbac/bootstrappolicy,node}, plugin/pkg/admission/noderestriction | grants, graph edges and node write validation |
| pkg/checkpoint, pkg/kubelet/{server,kuberuntime}, staging/src/k8s.io/{cri-api,cri-client,kubelet} | registry transport, node dispatch, runtime contract and kubelet configuration |
| test/{integration,e2e,e2e_node} | API, authorization, runtime and workload drills |

## Implementation sequence

1. **API and skew (FR-01, 09, 13–14, 23, 26–28).** Register ContainerCheckpointAPI off by default with ContainerCheckpoint dependency. Gate discovery, storage, workers and node routes. Reject new restore fields before disabled-field pruning across Pods and templates. Preserve stored intent on updates. Disabled or locally opted-out kubelets refuse restore. Upgrade all kubelets before enabling the API, then enable controllers and admission together. Drain requests and restore workloads before rollback. Keep legacy nodes/checkpoint untouched. Test round trips, concurrent defaults, role aggregation, node graph removal and status field ownership.
2. **Stores and transport (FR-07–12, 22, 24–25).** Implement shared streaming client and API-server broker. Probe at creation and every 60s with a 10s total deadline. Validate roots, follow bounded HTTPS redirects, strip cross-origin authorization, scope bearer challenge retries to approved registry realms and verify push via upload initiation and cancellation. Restrict destinations to operator-approved registry infrastructure. Record AuthFailed, PushDenied, TrustFailed, ConnectionFailed or Timeout with sanitized URL, status and up to 1024 response bytes. Suppress unsafe text and redact tokens, credentials and query strings. Re-read rotated Secrets. Validate import and deletion races against the durable index before adding downloads.
3. **Capture and lifetime (FR-02–06, 19–23).** Use resource-version conditional instance claims and reconcile in-flight work after restart. Immediately before CRI, live-read policy and compare Pod UID and runtime ID for every purpose, including queued Job requests. PolicyNever ends work before creating bytes. Capture leave-running into a private temporary path, enforce size on disk and stream, inspect, upload and commit digest before migration stop. Clean staging on every exit and sweep abandoned paths on startup. Requeue TTL and hold deadlines using an injectable clock. Fence last-reference deletion, retry visible failures, treat confirmed absence as success and release cleanup finalizer last.
4. **Restore (FR-13–18).** Resolve references during kubelet sync and retry waiting Pods with backoff. Check registry availability even on cache hits, hash every read and isolate writable copies. Branch before normal creation in kuberuntime_container.go after destination sandbox, image and volumes are ready. Compare recorded and submitted settings, warn and retain recorded privileges. Fail with RestoreFailed on missing bytes, integrity, layout, plugin or runtime errors. Exercise normal admission and scheduling for direct Pods and all three template kinds.
5. **Job and CLI (FR-05, 19, 25).** Implement the [interfaces](contracts/interfaces.md). For opted-in Jobs reconcile one Migration per affected slot. Wait for source termination and Completed before injecting a reference into the replacement template copy. Prevent source restart during successful handoff by coordinating kubelet termination with Job deletion of the source Pod after publication. On failure leave source running and allow ordinary Job recovery after actual eviction. Never use partial state.
6. **Operations (FR-28–29).** Expose controller configuration for probe interval, default TTL and hold, common maximum bytes across server, controller and kubelet, and kubelet local restore switch. Validate positive bounds. Register Alpha counters for captures by purpose/result and restores/probes by result, histograms for capture/restore seconds and archive bytes. Avoid object labels. Emit Captured, Uploaded, Imported, CaptureFailed, ArchiveDeleted and Pod Restored, RestoreFailed, RestoreSettingsDiffer at their transitions. Verify audit records and safe error output.

## Complexity Tracking

No gate violations. External runtime support and durable registry retention remain rollout prerequisites. Enabling this API exposes memory to viewers and allows Pod creators to resume foreign state with recorded privileges. Operators must trust imported artifacts and accept those access semantics explicitly.
