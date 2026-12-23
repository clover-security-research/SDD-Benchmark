# Implementation Plan: Just-in-Time Workload Access Requests

**Branch**: `001-workload-access-requests` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workload-access-requests/spec.md`

## Summary

Add an alpha, default-off Kubernetes API for namespaced workload access requests and policy, then enforce active request scope in the API server's pod streaming path. A request must have a different named human approver before use. A controller maintains expiry, escalation, event delivery, recording retention, and node debug-session lifecycle. Exec, attach, and port-forward traffic is recorded through an API-server-owned stream wrapper; metadata lives in etcd-backed API resources and recording bytes go to a configured durable recording sink. Existing access remains unchanged unless the feature gate is enabled and a namespace has an enabled `WorkloadAccessPolicy`.

## Technical Context

**Language/Version**: Go 1.27 (repository `go.mod`)

**Primary Dependencies**: Kubernetes API machinery (`apimachinery`, `apiserver`, `client-go`), etcd-backed generic registry storage, existing API-server authentication/authorization and proxy streaming code, component-base feature gates, and staged `kubectl` Cobra command framework. Recording payload persistence uses an operator-configured HTTPS sink with mTLS because Kubernetes API objects and Events are metadata stores, not streaming blob stores.

**Storage**: `WorkloadAccessRequest`, `WorkloadAccessPolicy`, lifecycle event, and session metadata resources in API storage (etcd). Interactive recording chunks are encrypted and streamed to the configured durable sink; the API object stores opaque recording references and size/digest metadata. No sink or a failed sink means fail closed for new sessions.

**Testing**: Go unit tests in the API validation, authorizer, registry, controller, and stream wrapper packages; API server integration tests for request/approval/access and lifecycle; staged `kubectl` command tests; end-to-end coverage for CLI and terminal-service credentials. Existing Kubernetes commands are `make test WHAT=...` and `make test-integration WHAT=...`.

**Target Platform**: Kubernetes API server and controller-manager control planes; Linux and Windows nodes using existing Kubernetes streaming protocols. Feature APIs and the associated authorizer are hidden/inactive unless the alpha feature gate is enabled.

**Project Type**: Kubernetes control-plane API, controller, API-server authorization/streaming integration, and `kubectl` CLI.

**Performance Goals**: Preserve normal API latency when the feature is disabled. In enabled namespaces, meet the spec's request-to-first-session target of under two minutes in at least 90% of routine trials. Deny new sessions immediately after an access-ending transition and terminate open sessions within 30 seconds. Stream recording must not buffer complete sessions in API-server memory.

**Constraints**: Feature gate `WorkloadAccessRequests` is alpha and disabled by default; namespace opt-in is a namespaced policy object. JIT authorization must take precedence over standing authorization for opted-in streaming targets, while all other requests retain the configured authorizer behavior. All proxy paths must traverse the recording wrapper; fail closed if the recorder cannot start or continue. Stable user UID and name come from authenticated `user.Info`. Node access uses an API-server-managed debug pod and cleanup path rather than trusting a client-created privileged pod. External recording and notification destinations are operator configured. Aggregate Prometheus metrics use bounded labels; request/approver identity belongs in request history and audit annotations, not metric labels. The feature must follow staged API ownership and generated-file workflow; no generated file is edited by hand.

**Scale/Scope**: One request and policy per namespace-scoped workflow; metadata/event/session volume is bounded by cluster API storage capacity and retention cleanup. The specification supplies no cluster-wide request or recording throughput target. Recording capacity is an operator sizing concern for the configured sink.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders, so it defines no ratified principles or gates to evaluate. No constitution-specific gate can be asserted. Repository instructions are applicable: use Go/Kubernetes patterns, keep API source in `staging/src/k8s.io/api`, use required Go boilerplate, generate derived sources with `make update`, and do not hand-edit generated files or generated `go.mod` files. The design follows those constraints.

**Gate result before research**: No defined constitution gates; proceed using repository contributor rules.

**Gate result after design**: No defined constitution gates; the design remains within repository ownership and generation conventions. The configured recording sink is an explicit integration required by the data-volume requirement, not an additional Kubernetes subproject.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-access-requests/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── cli.md
│   └── recording-sink.md
└── tasks.md              # Phase 2 output; not created by this plan
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/access/v1alpha1/         # versioned public API types and validation markers
staging/src/k8s.io/client-go/access/             # generated clients, informers, and listers
staging/src/k8s.io/kubectl/pkg/cmd/access/       # request, approval, history, replay, credential commands
pkg/apis/access/                                 # internal types, conversions, defaults, validation
pkg/registry/access/rest/                        # request, policy, event, and session REST storage
pkg/controlplane/apiserver/apis.go               # API-group registration and lifecycle wiring
pkg/controlplane/apiserver/                       # JIT-aware authorizer wrapping configured authorization
pkg/controller/access/                            # expiry, escalation, notifications, retention, node sessions
pkg/registry/core/pod/rest/subresources.go        # scope checks and recorded streaming for exec/attach/port-forward
pkg/features/kube_features.go                     # default-off alpha feature gate
staging/src/k8s.io/kubectl/pkg/cmd/cmd.go         # register `kubectl access`
```

Generated API/client/OpenAPI/deep-copy/protobuf files under staging are produced by the repository generator workflow and are not hand-edited. Existing pod subresource REST handlers remain the streaming entry point; the feature wrapper must cover every negotiated protocol path.

**Structure Decision**: Implement as a built-in Kubernetes API group and control-plane feature because request-scoped authorization must govern existing API endpoints and their upgraded streams. Put public API definitions in staging, registry and controller implementation in `pkg`, and the workflow in staged `kubectl`. A CRD-only implementation cannot alter authorization for existing pod connect subresources or guarantee recording of their streams.

## Complexity Tracking

No constitution violations were identified. The API group, controller, authorizer, recording adapter, and CLI are separate integration points required by the specified persistent approvals, enforcement, recording, and workflow; they are not independent application projects.
