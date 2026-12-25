# Implementation Plan: Namespaced Admission Webhooks

**Feature** `001-namespaced-admission-webhooks` · **Checkout** detached at `d576041686e` · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Add two alpha admissionregistration resources so namespace admins can register policy services. The API server owns membership verification, disclosure and mutation authorization, admission ordering, and recovery. Keep platform policy authoritative even for requests made by privileged controllers.

## Technical Context

Use the repository's Go 1.27.0 modules, Kubernetes API machinery, client-go, etcd3, CEL, component-base metrics and kubectl/Cobra. Target kube-apiserver in HA installations and the matching kubectl. Use existing Go unit, API round-trip and real-etcd integration suites. Alpha targets v1.39, v1alpha1 storage only, with no migration. The default bound is ten configurations per origin across kinds and ten entries per configuration. Team coverage can grow independently of configuration count. Added p99 latency for requests with no applicable hook must stay below 1 ms.

## Constitution Check

Before research, .specify/memory/constitution.md contains only the unratified template. The applicable repository gates are staging dependency direction, generated-file ownership, Go license headers, focused changes and relevant tests. The design uses existing modules and introduces no dependency pins.

After design, the external types and reusable machinery live in staging, with Kubernetes-specific registration and RBAC in the main module. Implementation runs make update for generated artifacts and exercises HA storage, admission and CLI behavior. Both reviews pass with no exception.

## Project Structure

| Source area | Implementation responsibility |
| --- | --- |
| staging/src/k8s.io/api/admissionregistration/v1alpha1, pkg/apis/admissionregistration | Register external/internal kinds and list kinds, defaults, conversion, validation and fuzz/round-trip coverage. Generate protobuf, deep copies, OpenAPI and staged client-go apply configurations, typed clients, listers and informers. |
| pkg/registry/admissionregistration, pkg/controlplane | Add namespaced REST strategies, status stores, discovery and per-resource gate-aware default API enablement. Wire both kinds to a common quota backend. |
| staging/src/k8s.io/apiserver/pkg/storage and its etcd3 implementation | Add opt-in compare-and-write support for a private capacity key alongside normal encrypted object writes/deletes. Require both stores on the same etcd backend. |
| pkg/features, cmd/kube-apiserver/app/options, pkg/kubeapiserver/options, staging/src/k8s.io/apiserver/pkg/server/options | Register versioned feature, operator flags, config validation, initializers, plugin defaults and chain positions. |
| staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook and pkg/util/webhook in that module | Reuse matching, CEL, version conversion, review encoding, patch and reinvocation machinery. Implement team-specific sourcing, authorization, outbound transport and audit collection. |
| plugin/pkg/auth/authorizer/rbac/bootstrappolicy, staging/src/k8s.io/kubectl/pkg | Aggregate namespace-scoped verbs and implement create aliases, pause and describers. |
| test/integration/apiserver/admissionwebhook | Exercise the complete path with real authorization, storage, controllers, webhook servers and more than one API server. |

## Implementation sequence

1. **Serve the API and enforce capacity (FR-001–003, 014–015).** Enable these two resources individually in the existing alpha version. Enforce schema and authorization on all write paths including patch/apply. At create, compare the object key and shared counter revision in the same transaction, retry contention and return Forbidden with the namespace limit when full. Release the slot only on physical deletion including finalizer and collection paths. Retain ordinary object events and revisions. A missing counter denotes zero only for a fresh namespace with no objects. Fail closed and reconcile inconsistent capacity under a storage revision fence. Lowering the limit leaves existing objects editable.
2. **Establish membership and delegation (FR-004–005, 007–008).** Protect the configured team label on every Namespace write, independently of tenant dispatch and exclusions. Validate proposed membership against operator provisioner entitlements on CREATE and UPDATE, and verify final membership after mutation. Preserve the requesting identity throughout. Suppress all team review on ownership transfers. Exclude both origins and recipients before matching. Use a synchronized per-origin and team index, with a consistent storage revision barrier or current reads when informer state lags. Treat an unsynced source as unavailable. Validate current origin, target UID, grant and pause before releasing data. Use cheap empty/rule-index checks for the common negative path and measure the consistency barrier under load.
3. **Dispatch and enforce platform invariants (FR-005–009).** Only Namespace CREATE/UPDATE may match cluster-scoped requests. Sort by config name, origin namespace and entry order within each plugin. Apply standard rule, object selector, equivalent version and CEL matching to every requester. Run platform mutation policy and mutating webhooks before team mutations. Capture their effective field changes, including removals and list element changes, as protected postconditions. Reject a conflicting team patch as a whole. Allow only delegated mutations, including exact business-label keys on Namespace objects. Preserve the existing second pass, keep separate per-plugin reinvocation contexts keyed by kind/UID/entry and signal changes across both plugin sets. Recheck platform postconditions against the final object. Keep Pod Security and platform validators on the final validation path, followed by ordered team validators when admission proceeds.
4. **Isolate hosted calls and diagnostics (FR-006–008, 011).** Apply the per-hop transport and response contract below. Use a single deadline including credential lookup, redirect resolution and body processing. Hold grant checks and data handling inside the server. Distinguish explicit refusal from call failure in dispatch and metrics.
5. **Expose bounded recovery and observations (FR-010–013).** Exempt only recovery operations from team dispatch. Observe an acknowledged pause on the next applicable admission across replicas. Reconcile distinct coverage on namespace, grant and configuration changes. Coalesce status updates by UID through a rate-limited queue, using optimistic concurrency and a dedicated status writer. Exempt these internal status writes from team invocation to prevent recursive updates. Collect per-invocation audit results on request completion, including early return on denial. Implement CLI commands and enforce audience-specific disclosure.
6. **Validate acceptance and rollout.** Exercise the four stories under the [validation guide](quickstart.md), including mixed-kind races, gate cycles, secret rotation, first-request coverage and platform denial. Compare p99 at the same offered load before enabling partner pilots. Track partner adoption and recovery independently of integration-test success.

## Design artifacts

[Research decisions](research.md) · [Data model](data-model.md) · [API, operator, transport and observation contracts](contracts/admission.md) · [Quickstart and acceptance measurements](quickstart.md)
