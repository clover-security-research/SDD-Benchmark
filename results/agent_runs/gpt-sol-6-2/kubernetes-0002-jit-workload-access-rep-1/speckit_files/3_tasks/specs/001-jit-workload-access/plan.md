# Implementation Plan: Just-in-Time Workload Access

**Feature** | `001-jit-workload-access`  
**Checkout** | detached at `d576041686e`  
**Date** | 2026-12-08  
**Specification** | [spec.md](spec.md)

## Summary

Add a disabled-by-default `WorkloadAccess` Alpha gate for Kubernetes v1.39. Enrolled namespaces require an approved request for Pod exec, attach and port-forward. Native API storage holds approval and session state. The apiserver authorizes and records streams, controller-manager reconciles request lifecycle work, and the opt-in kubectl command handles requests and replay. See [research](research.md), [data model](data-model.md), [interface contracts](contracts/access.md) and [validation](quickstart.md).

## Technical Context

| Area | Chosen approach |
| --- | --- |
| Language | Go 1.27.0 as declared by the checkout |
| Dependencies | Kubernetes generic apiserver, API machinery, client-go, RBAC, Cobra, existing streaming protocol libraries and etcd |
| Storage | Native etcd-backed resources, with private session admission state and chunked recordings |
| Testing | Go unit, integration and Linux cluster end-to-end tests, including multiple apiservers sharing etcd |
| Deployment | kube-apiserver, kube-controller-manager and kubectl. Existing kubelet streaming |
| Performance | First usable session within two minutes in 95% of pilot drills with an approver available. Close established streams within 30 seconds of termination. Measure the first-attempt completion rate separately |
| Constraints | Default off, per-namespace opt-in, four-eyes approval, eight-hour hard cap, fail closed, immutable target identity, one allowance across paths, bounded capture buffering |
| Scope | Namespaced incidents and request-bound node diagnostics, built-in recording storage and replay. 30-day default retention |

## Constitution Check

**Before research** | The constitution is an unfilled template and defines no enforceable gates. Apply the repository contributor constraints and the feature's access and compatibility requirements.

**After design** | The layout keeps published clients and types in staging, implementation in Kubernetes, and generated changes in the existing generator workflow. The design uses normal authentication and admission, retains the unenrolled stream paths, and puts the grant and session safety checks on the apiserver data path. Verify those properties in integration and end-to-end tests.

## Project Structure

| Area | Repository locations |
| --- | --- |
| API types, validation and storage | `staging/src/k8s.io/api/access/v1alpha1/`, `pkg/apis/access/`, `pkg/registry/access/`, `pkg/controlplane/apiserver/` |
| Gates and access path | `pkg/features/`, `pkg/kubeapiserver/`, `pkg/registry/core/pod/rest/`, `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/` |
| Lifecycle | `pkg/controller/workloadaccess/`, `cmd/kube-controller-manager/app/` |
| Clients and CLI | `staging/src/k8s.io/client-go/`, `staging/src/k8s.io/kubectl/pkg/cmd/access/` and built-in registration in `pkg/cmd/cmd.go` within kubectl |
| Tests | Code-adjacent tests, `test/integration/` and `test/e2e/` |
| Design | This feature directory and `contracts/` |

## Implementation Design

1. **API and identity (FR-001–006, FR-012–013).** Register gated types, strategies, storage and discovery. Server-side defaulting and transition validation use current policy at filing, edit and decision time. Resolve identities from authenticated context and use separate operation permissions for approval, cluster-level approval, completion and credential issuance. Reconcile bootstrap roles and add an explicit requester role. Derive immutable history and scope changes from server-side transitions using resourceVersion preconditions.
2. **Connect authorization and admission (FR-003, FR-007, FR-011).** Match the requester, current approved scope, approved target UIDs and applicable container stream action. Integrate at authorization and Pod Connect storage to cover both HTTP methods and protocol upgrades. Require the final grant check before any user traffic can pass. For direct commands select the earliest-expiring eligible grant with UID tie-break. A delegated credential selects its bound grant exclusively. Reject connection paths outside this contract for enrolled engineers through permission migration and validate that direct kubelet access, broad Pod proxy and impersonation privileges are absent.
3. **Session lifecycle and recording (FR-007, FR-009–010).** Reserve a slot and durable recording metadata before preparing the stream. After upstream initialization, commit establishment against the same request revision and release buffered traffic only after commit. The commit is the opening linearization point and serializes with closure and scope changes. Abort failed preparations and reclaim expired reservations using fencing. Established sessions count permanently. Monitor authoritative request state with a bounded poll and use a local expiry deadline. If terminal state is observed or authoritative checks cannot be refreshed within the closure budget, cancel both sides. Keep routine approved reductions and pending edits from canceling established sessions while the request remains active. Persist capture before forwarding each buffered unit using bounded backpressure and finalize incomplete capture on errors.
4. **Node environment (FR-008).** Recheck node UID and qualifying Pod placement during approval. Use a request-bound Pod and persist its UID. Pin the environment to the approved node via scheduler affinity and verify placement and node UID before connecting. The cluster operator must approve host profiles and any node lacking a qualifying Pod. Clean up diagnostic Pods on terminal state with UID preconditions and retry. A validation guard must reject provisioning after termination or if the node identity changes.
5. **Lifecycle, CLI and observability (FR-010, FR-014–016).** Reconcile sev1 escalation, Events, optional webhook delivery, diagnostic cleanup and retention. Keep recording bytes, credentials and incident text out of metrics and metadata audit annotations. Build the opt-in CLI, including original-timing replay. Run generators via `make update`, then exercise the verification matrix.

## Validation Gates

Cover concurrent admission and terminal races across apiservers, pod and owner replacement, both streaming methods and protocols, stale credentials and authorization outages, capture failure, node confinement and cleanup, policy and RBAC boundaries, Events and retention. Test the gate disabled and namespaces outside enrollment. Measure SC-001 and SC-005 in pilot drills and SC-002–004 and SC-006 in automated scenarios.
