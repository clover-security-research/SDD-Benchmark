# Implementation Plan: Just-in-Time Workload Access

**Feature** `001-jit-workload-access` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Implement the default-off v1.39 alpha as a built-in namespaced API with four-eyes approval. kube-apiserver authorizes and records every protected pod connection; kube-controller-manager reconciles decisions, host diagnostic pods, expiry and retention. Standard kubectl streaming commands keep their wire interface. The new access commands manage the grant and replay its evidence.

## Technical context

| Area | Design |
|---|---|
| Platform | Go 1.27.0 Kubernetes monorepo, HA control plane, existing kubelet and kubectl on supported platforms. Host diagnostics initially require Linux nodes and the configured compatible image; reject unsupported targets explicitly. |
| Dependencies | Existing API machinery, generic registry and storage, client-go, Cobra, SPDY/WebSocket streaming, Pod Security admission, audit, component-base metrics and controller workqueues. |
| Storage and scale | Replicated etcd; small mutable grant, separate history/header objects and immutable ≤256 KiB payloads. Bound per-stream buffers, paginate history and retention sweeps; benchmark etcd throughput and space for 720h retention before enabling. |
| Timing | First prompt within two minutes in the staffed drill. Refuse new starts immediately at termination. Close both stream directions within 30 seconds, including during apiserver isolation. |
| Validation | Go package tests, real-etcd integration tests with multiple API servers, kubectl command tests, real-kubelet streaming e2e and operator drill. |

## Constitution check

Before research, the checked-in constitution contains only unratified template fields. The applicable repository gates are staged API ownership, dependency direction, generator ownership, license headers, focused changes and relevant tests. The design uses existing dependencies. After design, staging imports remain upstream-facing, generated clients, conversions, OpenAPI, protobuf and deep copies go through make update, and every new Go source receives the repository boilerplate. Both checks pass; no exception is required.

## Project structure

| Repository path | Planned responsibility |
|---|---|
| staging/src/k8s.io/api/access/v1alpha1; pkg/apis/access | Versioned types, internal types, conversions, defaults, scheme installation and validation |
| pkg/registry/access; pkg/controlplane | REST strategies, CAS transitions and storage provider, known-version import, discovery and alpha runtime config |
| pkg/features; pkg/kubeapiserver/{authenticator,authorizer}; plugin/pkg/auth/authorizer/rbac/bootstrappolicy | Gate registration, restricted bearer path ahead of generic token cache, mode/config/reload validation, default roles |
| pkg/registry/core/pod/rest; staging/src/k8s.io/apiserver/pkg/util/proxy | Final protected Connect check and cancellable, recording-aware relay; inject interfaces into staging without importing Kubernetes internals |
| pkg/controller/workloadaccess; cmd/kube-controller-manager/app | Gated controller descriptor, options, authenticated controller client, deadline/retention queues and webhook |
| plugin/pkg/admission/security/podsecurity | Narrow verified exception for server-managed diagnostic pods |
| staging/src/k8s.io/kubectl/pkg/cmd/access; staging/src/k8s.io/kubectl/pkg/cmd/cmd.go | Commands, replay and environment-gated registration |
| test/integration/workloadaccess; test/e2e/kubectl | API, HA, lifecycle and transport verification |

## Delivery design

1. Register API and storage behind the gate on both components, following the certificates group's approval strategy. Provide default-off compatibility coverage, policy validation, identity ownership and separate privilege checks (FR-001–006, FR-014).
2. Apply decisions, edits, node placement checks, completion and revocation against authoritative state. Persist bounded transition receipts, reconcile history idempotently before replacing a receipt, and use committed history for Events and notifications. No external calls inside retried storage mutations (FR-005–007, FR-009–010, FR-015).
3. Resolve named targets and match pods on live controlling ownership. Route every covered upgraded connection through the same admission/recording path regardless of protocol or authorizer preflight. Verify policy namespace mode and target UID before first data, fail closed on missing evidence. Keep protection for existing grant sessions and diagnostic pods through namespace relabeling (FR-008–013).
4. Reconcile server-owned node pods, escalation, incomplete starts and retention from durable timestamps. Scope exceptional pod creation to the dedicated controller, bind its pod to the exact decision, deny other access paths, and remove it promptly at termination. Preserve open sessions across ordinary edits. Implement CLI, audit, notifications and bounded-cardinality metrics (FR-007, FR-010–016).
5. Exercise the [validation drill](quickstart.md) plus integration tests for denied self-approval, terminal-state races, namespace and UID isolation, node placement changes, stale credentials, simultaneous transports and capture outages. Run the compatibility matrix with both gate settings and with translation/tunneling enabled and disabled.

## Design artifacts

[Research decisions](research.md) · [Data model](data-model.md) · [API, CLI and operator contracts](contracts/interfaces.md) · [Quickstart validation](quickstart.md)
