# Implementation Plan: Just-in-Time Workload Access

**Spec Kit branch** `001-jit-workload-access` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

Ship a default-off v1.39 alpha built into kube-apiserver, kube-controller-manager and kubectl. An independent approval grants one identified requester bounded access to pod streams. The apiserver owns the admission decision, lifetime budget and recording boundary. The controller reconciles deadlines, notifications, diagnostic pods and retention. Its availability never determines whether expired access still works.

## Technical context

| Aspect | Design baseline |
|---|---|
| Language and dependencies | Go 1.27.0 from go.mod. Use API machinery, client-go, standard compression, component-base metrics, existing streaming transports and Cobra. |
| Storage and platform | Native namespaced REST storage in etcd, multi-apiserver clusters and existing kubelets. Pin the alpha diagnostic template to supported Linux nodes. |
| Scope | One optional policy per namespace, many grants per owner, multiple simultaneous terminal and forwarding connections. No node agent. |
| Performance | Healthy incident exercise reaches a prompt within two minutes including human approval. Limit compressed pieces to 256 KiB. Bound buffers and measure durable-write latency under concurrent streams. |
| Testing | Go unit and registry tests, real etcd integration with two API servers, Linux cluster and kubectl e2e scenarios. Measure the 30-second termination bound under lost notifications. |

## Constitution check

Before research, `.specify/memory/constitution.md` contains an unratified template with no project principles. The supplied contributor rules apply. The plan uses staging as the public API source, existing frameworks, licensed Go files, focused behavioral tests and repository generators.

After design, the dependency direction remains staging to staging or root to staging. Keep Kubernetes-specific grants and admission decisions in the root module. Run `make update` for generated clients, schemas, protobuf, deepcopy and fixtures. No new module dependency is planned. Both reviews pass with no exceptions.

## Project structure and delivery boundaries

| Location (new leaves where needed) | Responsibility |
|---|---|
| `staging/src/k8s.io/api/access/v1alpha1/`, `pkg/apis/access/`, `pkg/registry/access/` | External types, registration, conversion/defaulting/validation, REST strategies, decision transactions and recording reads. Generate clients under client-go. |
| `pkg/features/`, `pkg/controlplane/instance.go`, `cmd/kube-apiserver/app/options/` | Gate, group installation, runtime config, trusted identity settings, retention and consistent startup validation. |
| `pkg/kubeapiserver/{authorizer,authenticator}/`, `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/` | Configure and validate authorizer mode in legacy and structured configuration, audience-bound bearer authentication, scoped roles and aggregation. |
| `pkg/registry/core/pod/rest/`, `staging/src/k8s.io/apiserver/pkg/util/proxy/` | Mandatory Connect check, local session registry and cancellable protocol-aware relay. Generic stream code accepts recording/lifecycle interfaces. |
| `pkg/controller/workloadaccess/`, `cmd/kube-controller-manager/app/` | Gated descriptor, least-privilege controller identity, reconciliation, durable history projection, retention, hook config and retry. |
| `plugin/pkg/admission/security/podsecurity/`, `pkg/registry/core/` | Validate the narrow diagnostic pod exception and protect operator labels, diagnostic pod identity and mutation paths. |
| `staging/src/k8s.io/kubectl/pkg/cmd/access/` and sibling `cmd.go` | Environment-gated command group, polling/watch recovery and replay. |
| `test/integration/workloadaccess/`, `test/e2e/auth/`, package-local tests | Prove concurrent admission, streaming, isolation and lifecycle behavior. |

## Integration sequence

1. Establish the versioned API, discovery, gated storage, REST write boundaries and bootstrap roles (FR-001–007). Require operator authorization for changes to enrollment and isolation labels on create and update. Validate rollout across all serving replicas before enrolling namespaces.
2. Implement approval and amendment transactions, UID-based ownership resolution, policy validation and durable decision history (FR-003–008). Emit field-level diffs from committed revisions.
3. Integrate direct admission, delegated credentials and stream recording as one release boundary (FR-009–011, FR-013, FR-015). Route both SPDY and WebSocket streams through the relay before enabling discovery in a test cluster. Exercise multi-server races and process loss.
4. Reconcile node isolation, diagnostics, cleanup and retention (FR-012, FR-014). Use controller reconciliation for eventual work and live checks for admission and session deadlines.
5. Expose CLI, Events, audit annotations, metrics and escalation (FR-016–017). Count requests by bounded result, histogram filing-to-decision latency, gauge open sessions per serving replica and count durable recorded bytes. Keep names, reasons and token material out of metric labels. Emit start and end Metadata audit events correlated by request UID and session index, including synthetic end events on recovery.
6. Verify all five success criteria via the [validation guide](quickstart.md). Exercise feature-off and unenrolled compatibility, API round trips, bootstrap RBAC and both clients alongside failure and recovery tests.

## Planning artifacts

[Research decisions](research.md), [data model](data-model.md), [API and stream contract](contracts/access.md), [validation guide](quickstart.md).
