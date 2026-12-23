# Implementation Plan: Just-in-Time Workload Access

**Branch**: `001-jit-workload-access` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-jit-workload-access/spec.md`

## Summary

Add an alpha, feature-gated built-in Kubernetes API for namespace-scoped access requests and policy, then enforce approved grants at the API server's pod streaming boundary. A control loop expires grants and node access environments; API-server stream mediation records interactive I/O and port-forward metadata, while a configured recording sink holds the high-volume payloads. Kubernetes API objects hold request, decision, session, and retention metadata. A short-lived request-scoped credential endpoint supports terminal services without granting them reusable standing permissions.

## Technical Context

**Language/Version**: Go 1.27 (repository `go.mod`)

**Primary Dependencies**: Kubernetes API machinery, generic API server REST storage, client-go informers, existing pod streaming/proxy translation, Kubernetes feature gates, and the repository's generated API tooling.

**Storage**: etcd-backed API resources for requests, policies, decisions, session metadata, and recording references. An operator-configured, durable recording sink stores encrypted recording payloads; do not store terminal streams in etcd or on API-server-local disk.

**Testing**: Go unit tests in API validation, registry, authorizer/session manager, and stream recorder packages; API-server integration tests for approval, admission, multi-replica revocation, expiry, and retrieval; end-to-end validation with kubectl and a terminal-service client.

**Target Platform**: Kubernetes control plane and Linux worker nodes; ordinary workload sessions use existing Kubernetes exec/attach/port-forward transports.

**Project Type**: Kubernetes built-in API and control-plane feature.

**Performance Goals**: Decide authorization and admission before opening each stream; access must stop admitting new sessions as soon as request state is ended. Revocation, completion, and expiry must close established sessions within the specified 30 seconds. The feature must not impose an additional recording hop on non-opted-in namespaces.

**Constraints**: Fail closed if grant state, session reservation, node environment, or mandatory recording initialization cannot be verified. Avoid credential scope expansion and prevent requesters from approving themselves. Enforce session limits across API-server replicas. Do not persist session payloads in etcd. Feature-gate API serving and behavior, and retain existing namespace behavior when the gate or namespace opt-in is absent. The constitution file is an unedited template and does not define ratified project-specific gates.

**Scale/Scope**: New `workloadaccess.k8s.io/v1alpha1` API group; namespaced requests, policies, and session metadata; API-server authorization and streaming integration; lifecycle/expiry controller; recording and notification integrations; temporary node-debug environment lifecycle.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` contains only template placeholders, so there are no ratified constitution gates to evaluate. The supplied repository instructions require focused Go changes, API types under staging as source of truth, generated files to be produced by repository tooling, and tests appropriate to the change. The planned API group and controller-plane integrations follow those conventions. No constitution violation is identified; complexity comes from the acceptance requirements for cross-replica enforcement, recorded sessions, and node access.

## Project Structure

### Documentation (this feature)

```text
specs/001-jit-workload-access/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── api.md
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/workloadaccess/v1alpha1/       # Public API types and registration
pkg/apis/workloadaccess/                              # Internal types, conversion, validation
pkg/registry/workloadaccess/                          # REST storage and approval/action subresources
pkg/controlplane/apiserver/apis.go                    # Built-in API provider registration
cmd/kube-apiserver/app/aggregator.go                  # API discovery priority
pkg/features/kube_features.go                         # Alpha feature gate
pkg/kubeapiserver/authorizer/                          # JIT authorizer wiring
pkg/registry/core/pod/rest/subresources.go            # JIT grant checks and stream mediation
pkg/registry/core/node/rest/                          # Node access integration if a node subresource is selected
pkg/controller/workloadaccess/                        # Expiry, cleanup, node environment, and retention reconciliation
pkg/kubeapiserver/options/                            # Operator configuration for recording and notifications
```

Tests should live beside the implementation and in the corresponding `test/integration/apiserver` and `test/e2e` suites. Generated API clients, deep-copy code, OpenAPI, protobuf, and lifecycle metadata must be generated through Kubernetes repository targets; do not edit generated files by hand.

**Structure Decision**: Extend the existing Kubernetes API machinery and control-plane layout. Public API types belong in staging, with internal API and REST storage in `pkg/apis` and `pkg/registry`; lifecycle controllers follow `pkg/controller` patterns. Existing pod `Connecter` handlers are the enforcement and session-mediation boundary. The node API has no current exec/attach subresource, so the node design uses a controller-created, request-bound debug Pod unless implementation discovery demonstrates a safer supported node transport.

## Design Decisions

- Add `workloadaccess.k8s.io/v1alpha1` with `WorkloadAccessRequest`, `WorkloadAccessPolicy`, and read-only `WorkloadAccessSession` resources. A namespace opt-in annotation is controlled by cluster operators; namespace policy resources express local guardrails.
- Keep normal authentication and RBAC intact. Add a JIT authorizer before general RBAC evaluation for opted-in `pods/{name}/exec`, `attach`, and `portforward` requests: it denies missing/mismatched grants and allows only an active matching grant. Recheck request scope and reserve a session in the `Connect` handlers before opening a stream. Ordinary access in non-opted-in namespaces follows the existing path.
- Resolve workload targets to pod membership at connection admission, including pods created after approval. Reserve session slots with a durable compare-and-swap update so concurrent API-server replicas cannot exceed the policy limit.
- Route JIT streams through API-server protocol-aware mediation. Do not permit opaque direct-to-kubelet streaming for JIT sessions because it cannot satisfy recording or timely cancellation. If a supported protocol cannot be mediated, reject the session with a specific error.
- Maintain a per-API-server active connection registry and watch shared request/session state. Revoke, complete, or expiry updates cancel local connections; state watches and a periodic deadline reconciler provide cross-replica convergence within 30 seconds.
- Store recordings in a durable, encrypted, operator-configured sink behind a narrow interface. Store metadata, digest, expiry, and sink reference in API resources. Sink write failure prevents session admission; retention reconciliation deletes the payload and ended request history after the configured period.
- Serve a short-lived credential endpoint only to the authenticated requester. Bind the credential to requester identity, request UID, allowed actions/targets, request expiry, and an eight-hour absolute upper bound. Every use rechecks the live request so revocation takes effect before credential expiry.
- For node requests, approval checks node pod placement at decision time. Namespace approvers can approve only when a pod from the request namespace is present; otherwise only cluster-operator approval is accepted. A controller creates and removes a request-bound debug Pod with tightly constrained lifetime and access.
- Expose filing, decisions, updates, revocation, session start/end, and escalation via request event history and audit annotations; use low-cardinality Prometheus metrics for the specified operator measures. Deliver configured external notifications through an operator-configured webhook with bounded retries and no session content.

## Constitution Re-check

The post-design check is unchanged: the constitution is still a placeholder template, and no ratified project-specific gate is available. The design uses established API machinery and repository conventions. Complexity tracking is not applicable because the design does not violate a defined gate.

## Complexity Tracking

No constitution violations to justify.
