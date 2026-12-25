# Implementation Plan: Container checkpoint and restore

**Spec Kit branch** `001-container-checkpoint-restore` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

Deliver the v1.39 alpha in dependency order. First establish API ownership, storage, gating and authorization. Then deliver diagnostic capture, verified download, evidence retention and import. Enable restore and Job migration only after the runtime compatibility and security gates below pass.

## Technical Context

Kubernetes monorepo, Go 1.27.0, versioned Go API types, protobuf CRI, client-go informers and workqueues, component-base metrics and Cobra. Persist metadata and finalizers in etcd, archive bytes in HTTPS OCI registries and transient files on compatible Linux nodes. Stream with bounded buffers and cancellation. Bound capture/import/download and node cache use independently of available memory. Default maximum archive size is 64 GiB.

Target 40 replicas with median readiness ≤15 s on the warmed partner fixture. Migration must finish within a two-minute notice for the specified training fixture. Run Go package tests with fake clocks and fault-injected registry/runtime clients, real-apiserver integration tests, Linux node e2e and runtime-specific performance trials.

## Constitution Check

Before research, the constitution file contained an unratified template with no operative gates. Repository instructions govern staging ownership, Go boilerplate, test coverage and regeneration with `make update`. After design, the layout meets those constraints. Any necessary dependency changes go through hack/pin-dependency.sh and hack/update-vendor.sh.

**Design gate — blocked for unrestricted restore.** FR-014 permits cross-namespace use on destination Pod-create permission alone. FR-016 requires running archive settings even when only different submitted settings passed admission. Require a source-owner grant for cross-namespace use and approval of effective settings under destination Pod admission, including controller-created Pods. A benign difference may emit RestoreSettingsDiffer and continue after approval. This is a proposed specification change requiring feature-owner resolution. Runtime qualification is a separate release prerequisite. Capture, store, import and retention planning can proceed independently.

## Project Structure

| Repository area | Implementation responsibility |
| --- | --- |
| staging/src/k8s.io/api/{checkpoint/v1alpha1,core/v1}, pkg/apis/{checkpoint,core}, pkg/api/pod | Types, conversions, defaults, validation, preserve stored gated fields on update. Restrict restoreFrom to regular containers, including templates. |
| pkg/features, pkg/registry, pkg/controlplane, pkg/kubeapiserver | Register version, storage, archive streaming, gate dependency, atomic default-store selection and enforcement of status ownership. |
| plugin/pkg/auth/authorizer/{node,rbac}, plugin/pkg/admission/noderestriction | Least-privilege bootstrap roles, bound-Pod reference graph, assigned node reads and constrained writes. Test reassignment, unrelated nodes and Secret isolation. |
| pkg/controller, pkg/controller/job, cmd/kube-controller-manager/app | Reconcile store probes, import, capture assignment, TTL, hold and deletion. Job controller owns replacement selection. |
| pkg/kubelet/{server,kuberuntime}, staging/src/k8s.io/{kubelet,cri-api,cri-client} | Instance serialization, transfer and cleanup, local configuration and restore negotiation. |
| staging/src/k8s.io/{client-go,kubectl}, pkg/apis, test/{integration,e2e,e2e_node} | Generate client and schema surfaces, implement CLI and verify API, node and workload behavior. |

## Delivery and verification

1. Register ContainerCheckpointAPI alpha/off with ContainerCheckpoint dependency across serving, reconciliation and kubelet paths. Test gate-off discovery, old Pod updates, node endpoint authorization and configured checkpoint directory. Apply server-owned finalizers at creation so immediate delete cannot race protection.
2. Establish store resolution and access diagnostics before data transfer. Snapshot a store binding by UID and location so store changes cannot redirect cleanup. Enforce default uniqueness through one transactional singleton claim on writes, including concurrent creation, update and deletion. Retain referenced store access until managed cleanup succeeds.
3. Build capture and import around immutable identity, idempotent upload, digest verification and status updates with resourceVersion preconditions. Exercise restart after upload, duplicate reconcile, source replacement and deletion before completion. Instrument outcomes at durable transitions.
4. Deliver archive streaming, kubectl verification, retention reconciliation and held-read behavior. Test scoped identity, corruption, interrupted reads, extension versus expiry races and registry outages.
5. Qualify explicit CRI restore on containerd 2.0+ and CRI-O 1.25+ checkpoint-capable configurations. Require tests of saved process state and destination inputs. Resolve the restore security gate before enabling any workload restore or migration handoff.

## Design documents

[Research decisions](research.md) · [Data model](data-model.md) · [API and runtime contracts](contracts/interfaces.md) · [Validation guide](quickstart.md)
