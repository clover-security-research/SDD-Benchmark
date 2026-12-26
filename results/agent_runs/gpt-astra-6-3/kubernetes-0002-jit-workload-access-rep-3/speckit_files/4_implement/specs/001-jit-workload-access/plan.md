# Implementation Plan: Just-in-Time Workload Access

**Branch** `001-jit-workload-access` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [feature](spec.md)

**Input** `specs/001-jit-workload-access/spec.md`

## Summary

Add a disabled-by-default v1.39 alpha API. Reviewers approve immutable snapshots. API servers enforce current rights and record ordinary Pod connections. Controller-manager handles deadlines, notifications, debug environments and retention. kubectl supplies review and replay.

## Technical Context

- **Language/version** Go 1.27.0 per go.mod
- **Primary dependencies** Existing apimachinery, apiserver, client-go, component-base, Cobra, streaming libraries and RBAC
- **Storage** Kubernetes etcd via REST storage, private token records and segmented recording data
- **Testing** Go table and race tests, fake clocks, real etcd multi-server integration and isolated Linux cluster drills
- **Target platform** HA Kubernetes control planes, Linux debug nodes and existing kubectl platforms
- **Project type** In-tree API group, control-plane components and CLI
- **Performance goals** 19/20 prompts under two minutes, 100/100 single winners, zero late starts, closure within 30 seconds
- **Constraints** No new agent or external evidence store. Bound relay buffers and apply backpressure. Benchmark etcd write latency, space and compaction under sustained parallel capture before rollout.
- **Scale/scope** Namespace enrollment across replicas, unlimited lifetime session count when omitted, eight-hour grant ceiling and 720-hour default retention

## Constitution Check

Before research, pass. The constitution is an unfilled template with no ratified gates. Apply AGENTS.md and the specification. After design, pass. Staging dependencies flow toward public modules, generated outputs use make update, no module changes are planned, and tests cover both enrolled and unchanged paths. Require repository boilerplate for new Go files. No exceptions.

## Project Structure

### Documentation (this feature)

Under `specs/001-jit-workload-access/` use [research](research.md), [data model](data-model.md), [interfaces](contracts/access.md) and [validation](quickstart.md) alongside plan.md and spec.md.

### Source Code (repository root)

| Area | Existing or planned paths |
|---|---|
| Versioned types, clients, apply configurations, informers and listers | staging/src/k8s.io/api/access/v1alpha1, staging/src/k8s.io/client-go |
| Internal scheme, conversion, validation and storage | pkg/apis/access, pkg/registry/access, pkg/controlplane/instance.go |
| Gates, configuration, identity and RBAC | pkg/features/kube_features.go, pkg/kubeapiserver/{options,authenticator,authorizer}, plugin/pkg/auth/authorizer/rbac/bootstrappolicy |
| Pod integration and relay | pkg/registry/core/pod/rest, pkg/workloadaccess, staging/src/k8s.io/apiserver/pkg/util/proxy |
| Reconciliation | pkg/controller/workloadaccess, cmd/kube-controller-manager/app |
| CLI registration and commands | staging/src/k8s.io/kubectl/pkg/cmd/{cmd.go,access/} |
| Coverage | Adjacent Go tests, test/integration/workloadaccess, test/e2e/auth |

### Integration order and boundaries

1. Register schemes, OpenAPI, storage, feature version and controller options. Generate clients and serialization through make update. Test round trips, strict input ownership, disabled discovery and bootstrap rules (FR-001–010).
2. Implement the [transition model](data-model.md) and protected REST operations. Exercise stale writes, policy rejection, fake deadlines and concurrent review before exposing streaming (FR-011–014).
3. Install the wrapper and final Connect guard together. Match only core Pod streaming subresources for GET/POST and internal create checks. Pass unrelated traffic through unchanged. Reject missing mode at enabled startup and unsafe reload. Require consistent configuration on every replica before labeling. Namespace label removal invalidates the enrollment epoch and triggers termination. Persist a fresh protected epoch on each opt-in through namespace admission. Compare namespace UID and epoch on all uses, including after rapid relabeling.
4. Integrate token authentication, node reconciliation and recording relay using the [contract](contracts/access.md). Test both protocols, competing replicas, disconnects, storage faults and controller outages (FR-015–020).
5. Wire CLI, audit, metrics and asynchronous events. Validate migration, rollback and SC-001–005 with the [drills](quickstart.md) before alpha enablement (FR-021–023).

## Complexity Tracking

No constitution violations.
