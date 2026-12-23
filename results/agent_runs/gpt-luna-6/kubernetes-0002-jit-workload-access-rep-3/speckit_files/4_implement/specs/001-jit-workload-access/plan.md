# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-jit-workload-access` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-jit-workload-access/spec.md`

## Summary

Add an alpha, disabled-by-default built-in workload access API and enforce active request scope in kube-apiserver before pod streaming connections are opened. Requests and policy are Kubernetes API objects; approval, scope, expiry, and session limits are checked server-side so existing `kubectl exec`, `attach`, and `port-forward` commands need no extra flags. A server-side streaming recorder, request/session audit history, and request-scoped credential authenticator provide recording, revocation, replay, and terminal-service support. Node access uses a tightly controlled, request-owned diagnostic pod pinned to the approved node.

## Technical Context

**Language/Version**: Go 1.27.0 (repository `go.mod`)

**Primary Dependencies**: Kubernetes API machinery, generic registry/storage, kube-apiserver authorization and authentication chains, client-go, Cobra kubectl commands, existing remote-command streaming and proxy packages. Do not add dependencies without a demonstrated need.

**Storage**: etcd for request, policy, session metadata, credentials, and immutable request events. An operator-configured, cluster-local recording store holds encrypted stream payload chunks and port-forward metadata; etcd stores references, checksums, and retention metadata only.

**Testing**: Go unit tests for API validation, registry strategies, authorization, stream wrappers, credential authentication, and CLI; kube-apiserver integration tests for end-to-end request/approval/connect/revoke/record/replay flows. Use repository targets such as `make test WHAT=./pkg/registry/...` and targeted integration packages.

**Target Platform**: Kubernetes control plane and nodes; Alpha API served by kube-apiserver when its feature gate and API resource are enabled. Requires a shared, durable recording store reachable by every kube-apiserver instance.

**Project Type**: Go control plane API, authorization/session services, and built-in kubectl CLI.

**Performance Goals**: Keep the JIT authorization check on the API-server path; on warm state, add no remote service hop. The spec gives no numeric admission-latency SLO, so measure JIT admission latency and set a threshold before beta. Non-opted-in namespaces must not incur request lookups or recording overhead. Enforce the 30-second active-session shutdown limit across API-server replicas.

**Constraints**: Feature gate defaults off; namespace opt-in is explicit and operator-controlled. Authorization and recording fail closed for opted-in sessions if request state or recording storage cannot be verified. Do not store stream payloads in etcd. Concurrent session admission must use an atomic API-server storage update. Workload targets resolve to pods only when their controller ownership chain matches the requested workload. Node diagnostic pods must be created and constrained server-side. Existing RBAC remains in force; teams opting in must remove standing permissions they intend JIT to replace.

**Scale/Scope**: Alpha implementation for namespaced requests targeting Pods, Deployments, StatefulSets, DaemonSets, Jobs, and Nodes; exec, attach, and port-forward; built-in `kubectl access`; request events, session metadata, and replay for the configured retention period. Excludes recurring templates, replay speed controls, recording search, and out-of-cluster recording storage.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders and defines no ratified project principles or gates. The following repository-level rules apply:

- **PASS**: Keep implementation within the existing Go API machinery, registry, kube-apiserver, and kubectl structure.
- **PASS**: Add tests for API contracts, authorization, streaming, and integration behavior; avoid coverage-only tests.
- **PASS**: Generated API/client artifacts are produced with repository generators (`make update`); generated files are not hand-edited. `go.mod` and `go.work` remain generator-managed.
- **PASS**: New Go files include the Kubernetes boilerplate. Keep the API in `staging/src/k8s.io/api` as the source of truth for `k8s.io/*` types.

No constitution violation is identified. The feature's stream interception and request-token authenticator add control-plane components because the current proxy and authentication paths do not provide recording or request-bound user credentials.

## Project Structure

### Documentation (this feature)

```text
specs/001-jit-workload-access/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── workload-access-api.md
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/workloadaccess/v1alpha1/   # versioned public API types
pkg/apis/workloadaccess/                          # internal API types, conversion, defaults
pkg/apis/workloadaccess/validation/               # request and policy validation
pkg/registry/workloadaccess/                       # REST storage and strategies
pkg/registry/workloadaccess/{request,policy,session,event,credential}/
pkg/registry/workloadaccess/rest/storage_workloadaccess.go
pkg/registry/core/pod/rest/                       # JIT connect authorization and stream recording hook
pkg/registry/core/pod/                            # target ownership and node diagnostic resolution
pkg/kubeapiserver/                                 # JIT authorizer/authenticator and recording-store wiring
pkg/features/kube_features.go                      # WorkloadAccess alpha feature gate
staging/src/k8s.io/kubectl/pkg/cmd/access/         # built-in kubectl access workflows
staging/src/k8s.io/kubectl/pkg/cmd/cmd.go          # register kubectl access
pkg/registry/workloadaccess/.../*_test.go          # validation, strategy, registry, service tests
pkg/registry/core/pod/rest/*_test.go               # connect authorization and stream lifecycle tests
staging/src/k8s.io/kubectl/pkg/cmd/access/*_test.go # command tests
test/integration/workloadaccess/                   # API-server integration scenarios
```

**Structure Decision**: Implement a Kubernetes-owned built-in API group `workloadaccess.k8s.io/v1alpha1`, following staged API and generic registry patterns such as `PodCertificateRequest`. Connect admission and stream handling belong in the existing pod REST connect path because it serves the ordinary pod subresources. Keep request-token authentication and recording-store wiring in kube-apiserver; do not rely on a separately distributed kubectl plugin or an external authorizer to provide core enforcement.

## Complexity Tracking

No constitution gates are violated. The API-server stream recorder and shared recording store are required by the spec because the existing proxy forwards upgraded streams to kubelets and standard API audit does not capture terminal data. The request-scoped credential authenticator is required because service-account tokens and impersonation do not preserve a human requester identity while enforcing live request state.

## Phase 0: Research

See [research.md](research.md). Decisions cover API ownership, connect authorization, session recording and retention, concurrency, node diagnostics, and terminal-service credentials.

## Phase 1: Design & Contracts

- [Data model](data-model.md) defines request, policy, event, session, recording, and credential state and validation.
- [API contract](contracts/workload-access-api.md) defines versioned resources, decision operations, request-scoped credentials, CLI workflows, and authorization expectations.
- [Quickstart](quickstart.md) defines control-plane setup and runnable integration scenarios for validating request, approve, session, revoke, record, and replay behavior.

The design is consistent with the current feature specification and repository structure. Implementation planning should preserve disabled-by-default behavior, existing RBAC checks, fail-closed recording, and the 30-second revocation bound.
