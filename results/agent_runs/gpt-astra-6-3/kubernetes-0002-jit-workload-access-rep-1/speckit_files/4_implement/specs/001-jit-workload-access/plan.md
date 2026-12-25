# Implementation Plan: Just-in-Time Workload Access

**Branch** `001-jit-workload-access` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [feature](spec.md)

## Summary

Introduce an opt-in native API, additive authorization and a recording bridge for ordinary pod connections. Keep decisions and cumulative capacity authoritative in API storage. Use controller-manager for reconciliation and kubectl for review and replay.

## Technical Context

- **Language and platform** Go 1.27.0 per go.mod, Kubernetes v1.39 Alpha control plane, Linux host debugging, existing kubectl platforms.
- **Dependencies** apimachinery, generic apiserver, client-go, streaming, Pod Security Admission, component-base metrics and Cobra. No new modules or node agents.
- **Storage and scale** shared etcd across API servers, namespace-local selection, unlimited cumulative sessions unless capped. Index candidates by namespace and requester UID, verify against consistent storage and fall back to live lists during sync. Bound recording objects to 256 KiB and paginate history. Load test concurrent streams, etcd growth over 720 hours and slow storage backpressure.
- **Performance** first shell under two minutes in at least nine of ten drills. Immediate admission cutoff and 30-second maximum disconnect. Keep history projection and notifications off the prompt path.
- **Tests** Go table tests, fake clocks, real etcd integration with two servers, kubectl command tests and isolated cluster drills.

## Constitution Check

Pre-research pass. The constitution is an unratified placeholder with no normative gates. Apply repository source ownership, licensing, generation and testing rules.

Post-design pass. Public packages stay in staging without root imports. Use repository boilerplate for new Go files and make update for generated clients, protobuf, conversions, defaults, OpenAPI and gate fixtures. No module edits or exceptions required.

## Project Structure

### Documentation

Under specs/001-jit-workload-access/ this plan links [research](research.md), [model](data-model.md), [interfaces](contracts/access.md) and [validation](quickstart.md).

### Source code and integration order

| Area | Existing roots and proposed additions |
|---|---|
| API and storage (FR-01–07) | staging/src/k8s.io/api/access/v1alpha1, staging/src/k8s.io/client-go, pkg/apis/access, pkg/registry/access, pkg/controlplane, pkg/features. Register schemes, validation, storage and discovery together. |
| Identity and permissions (FR-01,06,07,12,13) | pkg/kubeapiserver/{options,authenticator,authorizer}, plugin/pkg/auth/authorizer/rbac/bootstrappolicy. Wire gated mode, scoped authentication and role aggregation. |
| Opening and evidence (FR-04,08–13,16) | Inject a shared grant service from pkg/registry/core/rest into pkg/registry/core/pod/rest. Keep protocol adapters in the latter and lifecycle logic in pkg/registry/access. |
| Reconciliation (FR-09–12,14–16) | pkg/controller/workloadaccess and cmd/kube-controller-manager/app. Wire options, controller RBAC, queues and recovery. Integrate debug validation with plugin/pkg/admission/security/podsecurity. |
| User surface (FR-14) | staging/src/k8s.io/kubectl/pkg/cmd/access and parent command registration. Use generated clients. Ship migration instructions with command examples. |
| Verification | Tests beside packages, test/integration/workloadaccess and test/e2e/auth. Follow quickstart acceptance matrix before rollout. |

Use the existing built-in API split so clients share wire types while server-only storage and policy stay in the root module. Enable servers consistently before enrollment. Drain and revoke grants, verify debug cleanup and preserve retained evidence before disabling controllers or API serving.
