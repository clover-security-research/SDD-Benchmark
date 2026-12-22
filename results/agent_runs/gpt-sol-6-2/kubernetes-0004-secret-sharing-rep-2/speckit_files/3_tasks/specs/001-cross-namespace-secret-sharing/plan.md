# Implementation Plan — Cross-Namespace Secret Sharing

**Feature** `001-cross-namespace-secret-sharing` (detached checkout)  
**Date** 2026-12-09  
**Input** [Feature specification](spec.md)

## Summary

Introduce an opt-in built-in alpha API for sharing selected Secret data with authorized namespaces. The API server binds local imports to an authorized export UID at create time. A controller reconciles local pull, local push, and remote pull into ordinary namespace-local Secrets or ConfigMaps. Copies retain their last successful data on authorization loss or refresh failure. Peer exchange uses an operator-configured authenticated endpoint with per-request authorization.

## Technical context

| Area | Design |
| --- | --- |
| Language and dependencies | Go 1.27.0 from the checkout's module. Kubernetes API machinery, client-go, component-base, kubectl/Cobra, and Go TLS/HTTP. |
| Storage | Existing etcd-backed API storage for declarations and status. Existing core API storage for materialized copies. No migration is required to turn off sharing. |
| Platform and project | kube-apiserver, kube-controller-manager and kubectl in the existing Kubernetes monorepo. |
| Testing | Go package tests, real API-server/etcd integration tests, TLS peer fixtures, and fleet latency measurements. |
| Performance | Healthy local rotation within 60 seconds at p99. Peer rotation within 120 seconds at default polling. New eligible and opted-in push destinations within ten minutes. Exercise the 4,100-namespace, 140-cluster pilot profile separately. |
| Constraints | Gated alpha defaults off. Ordinary destination RBAC. Audit metadata only for sensitive requests. Identity-bound ownership, optimistic writes and bounded peer transport. |

## Constitution check

Before research, the constitution contained only template placeholders. The applicable gates came from the repository contributor instructions. Keep staged API and client packages independent of internal Kubernetes packages, use repository generators for generated files, preserve Go license headers, and cover behavior with relevant tests. The proposed work fits existing API, registry, controller and kubectl boundaries.

After design, the same gates pass. New public types live in staging, while storage, binding and reconciliation stay in internal packages. Generator outputs are deferred to implementation and must follow `make update`. The validation guide covers authorization, rotation, lifecycle, peer trust and audit behavior. No gate exception is needed.

## Project structure

| Area | Proposed location and existing integration points |
| --- | --- |
| API and clients | `staging/src/k8s.io/api/sharing/v1alpha1`, `pkg/apis/sharing`, generated clients in `staging/src/k8s.io/client-go` |
| Storage and feature gating | `pkg/registry/sharing`, `pkg/controlplane/instance.go`, `pkg/features/kube_features.go`. Follow certificates storage registration. |
| Peer endpoint | `pkg/registry/sharing` with API-server authentication and operator options in `cmd/kube-apiserver/app/options` |
| Controller | `pkg/controller/sharing`, `cmd/kube-controller-manager/app`, and existing controller-manager option and component config packages |
| RBAC | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy` |
| kubectl | `staging/src/k8s.io/kubectl/pkg/cmd/create` and `staging/src/k8s.io/kubectl/pkg/describe` |
| Tests | Package-local tests and `test/integration/sharing` using the existing integration framework |

## Implementation design

1. Register declaration storage, status strategies, defaults, validation, controller and gate. Wire server-owned binding in the import create path. Prevent user mutation of binding and claim metadata through regular writes, patches and apply. Cover claim protection across gate changes so preexisting ownership remains trustworthy after re-enable. [FR-001–005, FR-013]
2. Build a shared policy and projection path. Fan out work on export, Secret, namespace and import changes. Index exports by source and imports by export reference. Gate delivery on fresh authorization, including namespace identity and opt-in. Construct and validate the whole projected object before writing. Use current resource version on updates and retry races from authoritative state. Do not treat authorization across separate objects as a transaction. [FR-001–007]
3. Register the import finalizer before any copy write and serialize work per import under controller leader election. Use a protected claim as the recoverable authority when status or acknowledgements lag a target commit. Check the claim and target UID before conditional cleanup. If the controller is disabled while cleanup is pending, finalization resumes when it is enabled again. Explicitly releasing a retired claim requires destination-owner approval and an operator-authorized release. [FR-006–007, FR-013]
4. Add peer configuration, the authenticated exchange, scheduled refresh and receipt reconciliation. Keep fetch credentials scoped to a configured peer, verify redirects before connecting, and keep sanitized reason categories through transport, protocol and status handling. Coalesce receipt retries and deduplicate by authenticated import identity and sequence. [FR-008–010]
5. Expose status, RBAC, CLI workflows and telemetry. Recompute current consumer authorization on policy changes even when copy writes are suspended by eligibility. Use bounded metric labels, suppress payload logging and prevent higher audit verbosity for the peer exchange and controlled copy writes. Validate with a view-only reader. [FR-010–012]

## Design artifacts

- [Research decisions](research.md)
- [Data model](data-model.md)
- [API, CLI and peer contracts](contracts/sharing-api.md)
- [Validation quickstart](quickstart.md)
