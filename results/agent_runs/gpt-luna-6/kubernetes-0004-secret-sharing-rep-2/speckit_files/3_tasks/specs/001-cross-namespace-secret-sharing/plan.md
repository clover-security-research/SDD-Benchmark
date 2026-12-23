# Implementation Plan: Cross-Namespace Secret Sharing

**Branch**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-cross-namespace-secret-sharing/spec.md`

## Summary

Add namespace-scoped `SecretExport` and `SecretImport` resources in a built-in `sharing.k8s.io/v1alpha1` API. A default-off `SecretSharing` feature gate controls API serving, admission, and kube-controller-manager reconciliation. An event-driven controller copies owner-selected Secret keys to local Secret or ConfigMap targets, supports namespace push delivery, and records status without copying values into status. A dedicated HTTPS export data subresource provides a bounded remote-fetch contract for operator-configured peer clusters.

## Technical Context

**Language/Version**: Go 1.27.0, matching the repository `go.mod`.

**Primary Dependencies**: Kubernetes staged API packages (`k8s.io/api`, `apimachinery`, `apiserver`, `client-go`, and `component-base`); kube-controller-manager component configuration; existing Kubernetes generated API, client, informer, and deep-copy tooling.

**Storage**: API objects stored through kube-apiserver REST storage in etcd. Shared payloads are materialized as ordinary namespace-scoped Secret or ConfigMap objects and use existing storage encryption and access controls.

**Testing**: Kubernetes Go unit and integration test conventions, with control-plane/API integration coverage and multi-cluster protocol integration coverage. This planning step does not run tests.

**Target Platform**: Kubernetes control plane and workloads in one or more operator-connected Kubernetes clusters.

**Project Type**: Kubernetes monorepo control-plane API, admission, and controller feature.

**Performance Goals**: Event-driven local reconciliation must deliver source changes within 60 seconds at p99. Remote imports refresh at a configurable interval no greater than 60 seconds and reflect source changes within two minutes. Keep reconciliation queues bounded and coalesce repeated source/namespace events.

**Constraints**: Alpha and disabled by default. Serving the API and running controllers must both be gated. The controller needs privileged Secret reads and cross-namespace target writes, so authorization and source scoping must be enforced in API admission and reconciliation. Status, events, logs, and remote errors must not disclose shared values. Remote TLS must validate peer identity and trust roots; redirects are limited to three and cannot downgrade HTTPS or forward credentials to a different origin. Disabling the feature leaves materialized objects intact.

**Scale/Scope**: Support the namespace, Secret, and controller-event scale expected of a Kubernetes cluster. Use informer indexes and workqueues rather than periodic local scans. Remote source data is fetched only for active imports; push delivery tracks selected namespaces and operator exclusions.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is an unfilled template and defines no ratified principles or gates. No constitution-specific gate can be evaluated. The repository instructions are applied: changes stay focused; generated Go files are produced with repository generators and are not hand-edited; API types follow staging source-of-truth conventions; new Go files require the Kubernetes boilerplate; dependency manifests are not edited directly.

**Gate**: PASS against the available project guidance; there are no populated constitution rules to fail. Re-evaluate after design below.

## Project Structure

### Documentation (this feature)

```text
specs/001-cross-namespace-secret-sharing/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── sharing-api.md
    └── remote-fetch.md
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/sharing/v1alpha1/                  # Public resource types
staging/src/k8s.io/client-go/kubernetes/typed/sharing/    # Generated typed clients
staging/src/k8s.io/client-go/informers/externalversions/sharing/
staging/src/k8s.io/client-go/listers/sharing/             # Generated informers/listers
staging/src/k8s.io/kube-controller-manager/config/        # Peer and controller settings
pkg/apis/sharing/                                          # Internal types, defaults, validation
pkg/apis/sharing/install/                                  # Scheme installation
pkg/registry/sharing/                                      # REST storage and status/data subresources
pkg/controlplane/                                          # API group installation and serving gate
plugin/pkg/admission/secretsharing/                        # Synchronous import authorization
pkg/controller/secretsharing/                             # Local, push, and remote reconciliation
cmd/kube-controller-manager/app/                           # Gated controller wiring
pkg/features/kube_features.go                              # Default-off alpha feature gate
```

Generated API, deep-copy, OpenAPI, conversion, client, informer, lister, and apply-configuration files are outputs of the repository generation workflow, not hand-edited sources. Standard `kubectl apply`, `get`, and `describe` use the built-in resource API; no separate kubectl command implementation is planned.

**Structure Decision**: Implement native built-in resources and controller support in the Kubernetes API server and kube-controller-manager. A CRD-only approach would require a separate installation and controller distribution path that this repository does not provide, and it would not make the feature gate control API serving.

## Design Decisions

- Use the `sharing.k8s.io/v1alpha1` API group and namespace-scoped resources. Exports can reference only Secrets in their own namespace; imports refer to a source export and a target name in the import's namespace.
- Add a default-off `SecretSharing` gate to API serving, admission, and the kube-controller-manager controller descriptor. API resource enablement and feature-gate state are separate in Kubernetes, so storage registration must check both. With the gate off, materialized Secret and ConfigMap resources remain accessible as ordinary objects.
- Validate import authorization synchronously in API-server admission on create and source-reference changes, then revalidate during reconciliation. This meets the rejected-create behavior while covering stale-cache and time-of-check/time-of-use changes. Bind the admitted import to the export UID so deleting and recreating an export under the same name cannot silently resume it.
- Reconcile local imports and push targets from Secret, export, import, and Namespace informer events through rate-limited keyed queues. Push requires both export selection and the namespace acceptance label; operator-excluded namespaces always win. Local exports with an empty selector select all namespaces except exclusions. Local accepted imports continue syncing after later authorization removal; push copies stop refreshing but remain present when selection or acceptance is removed.
- Keep status separate from payload data. Use a status subresource for synchronization conditions, source revision, and consumer tracking. Mark materialized objects with management identity so import deletion only removes the object it manages. Update an adopted push target in place to preserve its UID and availability.
- Implement remote transfer through a `SecretExport/data` subresource served by the source API server. The consumer cluster's controller uses operator-configured peer identity, endpoint, trust roots, and client credentials. The source endpoint returns only selected export keys after validating the authenticated peer identity and the authorized cluster/namespace pair. It never exposes payload through ordinary export reads or status.
- Require HTTPS and peer identity validation for remote fetches. Follow at most three redirects only when the resulting endpoint still authenticates as the configured peer; reject HTTPS downgrade and do not forward credentials across origins. Limit failed response-body reads to 512 bytes and persist only known-safe structured error codes/reasons (or a generic HTTP-status message), never arbitrary peer response text or shared values.
- Add configurable kube-controller-manager settings for excluded namespaces, remote refresh interval (default 60 seconds, maximum 60 seconds), and peer endpoints/trust. Use `sharing.k8s.io/accept-push=true` and `sharing.k8s.io/bootstrap-from=<export-namespace>` as the namespace labels because the spec leaves their key names open.

## Constitution Check (Post-Design)

The constitution remains an unfilled template, so no project-defined principles are available for a second gate evaluation. The design follows the checked-in repository constraints and keeps generated artifacts on the repository generation path.

**Gate**: PASS against the available project guidance. No constitution violations are recorded.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| None against a ratified constitution | The checked-in constitution contains placeholders only | No populated project gate exists to justify an exception |
