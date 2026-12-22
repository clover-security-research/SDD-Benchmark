# Implementation Plan for Namespaced Admission Webhooks

**Feature branch identifier** — `001-namespaced-admission-webhooks` (detached checkout at `d576041686e`)  
**Date** — 2026-12-09  
**Specification** — [spec.md](spec.md)

## Summary

Add alpha namespaced validating and mutating webhook configurations to kube-apiserver and expose their management through kubectl. Use native admission registration and storage, shared webhook matching and review handling, and a dedicated dispatch transport with operator-controlled destination and credential authorization.

## Technical Context

- **Language** — Go 1.27.0, pinned by the repository.
- **Dependencies** — Kubernetes API machinery, generic admission webhook and CEL packages, client-go, kubectl/Cobra and Go HTTP/TLS.
- **Storage** — Existing kube-apiserver etcd and versioned REST storage. Status uses native subresources. One alpha storage version.
- **Testing** — Go package tests and API server integration tests with existing etcd and TLS fixtures. Compare enabled and disabled admission latency at representative load.
- **Target** — kube-apiserver and kubectl on their existing supported platforms.
- **Performance** — Less than 1 ms added p99 admission latency for uncovered namespaces. Verify one Team configuration across 40 namespaces.
- **Constraints** — Gate off by default. Combined limit defaults to 10 configurations per namespace, with up to 10 entries per configuration. Total per-invocation timeout is 1–30 seconds. Pause is bounded to 30 minutes.
- **Scope** — CLI-managed alpha validating and mutating webhooks for namespaced resources and eligible Namespace CREATE and UPDATE requests.

## Constitution Check

**Before research** — Pass. The constitution file contains an unfilled template. Apply repository contributor instructions and AGENTS.md. Use the existing Go stack and staging ownership, keep changes focused, preserve generated-file workflows, and include relevant tests.

**After design** — Pass. API, admission, quota, status and CLI changes use the existing component boundaries. The implementation will regenerate API artifacts with `make update`, retain the Go license header in added files, and use existing unit and integration test infrastructure. No external dependencies are planned.

## Project Structure

| Repository path | Implementation responsibility |
|---|---|
| `staging/src/k8s.io/api/admissionregistration/`, `pkg/apis/admissionregistration/`, `staging/src/k8s.io/client-go/` | Versioned/internal types, scheme, defaults, validation and generated clients |
| `pkg/registry/admissionregistration/`, `pkg/controlplane/` | Namespaced storage, status strategies, discovery and gate wiring |
| `pkg/features/`, `pkg/kubeapiserver/options/`, `pkg/controlplane/apiserver/admission/` | Feature registration, plugin order and dependency injection |
| `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/`, `staging/src/k8s.io/apiserver/pkg/util/webhook/` | Matching, reinvocation, AdmissionReview handling, transport and attribution |
| `plugin/pkg/admission/resourcequota/`, `pkg/quota/`, `pkg/controller/` | Shared usage reservations, quota provisioning and status reconciliation |
| `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/` | Default namespace administration and read grants |
| `staging/src/k8s.io/kubectl/pkg/cmd/`, `staging/src/k8s.io/kubectl/pkg/describe/` | Pause command, generic create and describe |
| `test/integration/apiserver/admissionwebhook/` | API server acceptance scenarios and regression coverage |

## Implementation Design

1. Register both kinds and alpha codecs. Add namespaced REST resources and status subresources, discovery aliases, generated clients, and bootstrap RBAC. Use a platform-managed quota that charges a shared resource for either kind. Test atomic usage updates across API server replicas.
2. Inject operator policy and membership readers. Validate protected membership before team dispatch and recheck it after mutation. Index eligible entries by owner and team, and keep the empty-index path allocation-light. Gate dispatch on source readiness and trusted membership.
3. Order team mutation after initial platform mutation, with distinct reinvocation state. Run team validation after platform validation and before quota. Apply existing conversion and dry-run checks, and validate resulting objects against protection rules after each team patch. Preserve the existing final validation path, including Pod Security Admission.
4. Apply destination and credential policy before transmission on each hop. Use Service resolution without the platform loopback shortcut, the configured egress path and normal TLS identity validation. Use a single deadline for the call and redirects. Use fixed failure categories and apply Fail or Ignore only to call failures. A valid denial always denies.
5. Record safe observations in audit and metrics, and publish status and repeated-failure events outside the request path. Scope the worker's write grant to status and events. Keep platform admission in effect during configuration recovery. Implement kubectl pause as an authorized conditional patch.
6. Exercise the contract and the gate lifecycle using the [quickstart](quickstart.md). Measure uncovered latency separately from design-partner rollout outcomes. Keep the release dates from the specification as proposed milestones.

## Design Artifacts

- [Research decisions](research.md)
- [Data model](data-model.md)
- [API, CLI and operator contracts](contracts/interfaces.md)
- [Validation quickstart](quickstart.md)
