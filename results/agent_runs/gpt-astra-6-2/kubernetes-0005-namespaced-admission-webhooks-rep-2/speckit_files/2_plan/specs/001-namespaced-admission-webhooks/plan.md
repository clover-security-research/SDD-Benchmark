# Implementation Plan: Namespaced Admission Webhooks

**Feature branch identifier** `001-namespaced-admission-webhooks` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Add two namespaced admissionregistration resources and two gate-controlled admission plugins. A configuration can cover its home namespace or a verified team. The API server owns scope selection, destination and credential authorization, mutation ordering and the boundary on Namespace patches. Build on the cluster webhook matcher, AdmissionReview codec and existing admission chain. Keep cluster configuration and behavior compatible.

## Technical context

| Aspect | Design |
|---|---|
| Language and platform | Go 1.27.0 per go.mod. Kubernetes API server, etcd3, kubectl and generated client-go clients. No new module. |
| Dependencies | Existing API machinery, generic registry, authorizer, client-go informers, CEL, TLS/HTTP, apiserver audit and component-base metrics. |
| Storage | One alpha storage version per new kind, namespace keys, separate status subresources and an internal transactionally maintained capacity record. No alpha migration. |
| Scale | Ten entries per config, default combined capacity ten configs per namespace. Team scope covers future namespaces. Validate with 40 owned namespaces and multiple API servers. |
| Hot path | No team endpoint, Secret lookup or per-config scan for an uncovered request. Budget under 1 ms added p99. Fail closed before disclosure when authorization or freshness cannot be established. |
| Validation | Go unit, API round-trip/defaulting, kubectl command, integration with real etcd and TLS test servers, comparative load and rollout measures. See [quickstart](quickstart.md). |

## Constitution check

Before research, inspected `.specify/memory/constitution.md`. It contains only unratified template placeholders, so it supplies no project-specific gates. Repository contributor constraints apply. After design, checked staging dependency direction, generation with `make update`, Go boilerplate for new source files, package-local and integration tests, and unchanged module dependencies. Both reviews pass for planning. The latency target and runtime acceptance criteria require implementation measurements.

## Project structure

| Repository location | Planned responsibility |
|---|---|
| `staging/src/k8s.io/api/admissionregistration/v1alpha1`, `pkg/apis/admissionregistration` | External and internal types, scheme registration, defaults, conversions, validation, lifecycle and generators. |
| `pkg/registry/admissionregistration`, `staging/src/k8s.io/apiserver/pkg/storage/etcd3` | Namespace-scoped strategies, tables, status, limited-create storage primitive, versioned REST provider. Keep the staging storage interface independent of Kubernetes resource types. |
| `pkg/controlplane`, `pkg/kubeapiserver/options`, `pkg/features` | Gate, API resource configuration, flag plumbing, plugin registration and ordering. Enable only the two new alpha resources by default when gated on. Respect explicit runtime-config settings. |
| `staging/src/k8s.io/apiserver/pkg/admission/configuration`, `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook` | Configuration sources, candidate indexes, membership checks, dispatch, reinvocation and transport. Inject policy, authorizer and typed clients from control-plane initialization. |
| `staging/src/k8s.io/client-go`, `staging/src/k8s.io/kubectl/pkg/cmd`, `staging/src/k8s.io/kubectl/pkg/describe` | Generated clients, listers and informers, short-name creation, describe and pause. |
| `plugin/pkg/auth/authorizer/rbac/bootstrappolicy`, `test/integration/apiserver/admissionwebhook` | Aggregated role rules, HA and admission acceptance scenarios. |

Design artifacts beside this file are [research](research.md), [data model](data-model.md), [external contracts](contracts/admission.md) and [quickstart](quickstart.md).

## Implementation sequence and integration decisions

1. **API and persistence (FR-001–003, 010, 016–017).** Extend the staged v1alpha1 types and corresponding internal package. Reuse shared field validation, retaining field presence where necessary to reject forbidden selectors. Expose resource-specific status strategies, clients, discovery and RBAC. Implement atomic counter/object writes at the etcd3 boundary, including create-on-update and final deletion. Namespace deletion cleans private bookkeeping once empty. Run generators from source and verify serialization, field ownership, storage lifecycle and gate-off behavior.
2. **Membership and matching (FR-004–005).** Enforce the independent assignment permission and attest bootstrap membership as defined in the contract. Share a configuration and Namespace watch index across both plugins. Index local entries by home and team entries by verified team. Publish consistent snapshots only after caches have synchronized. Carry a storage revision fence across these indexes, advance from watch progress, and fall back to current consistent reads if behind. Batch concurrent fence checks where their linearization point follows request arrival. Never infer an empty result from an unsynced cache. Evaluate exclusions, recovery exemption, coverage and pause before rules, selectors and CEL. For Namespace operations use the object's name, verified old state and independently authorized incoming assignment. Recheck positive candidates including home UID, pause and target membership at dispatch. Benchmark the read barrier early.
3. **Delivery and execution (FR-006–009).** Add the dedicated egress transport and owner grants before enabling any calls. Insert team mutation after MutatingAdmissionPolicy and the cluster mutating webhook, sort candidates by config name then namespace and keep declaration order. Reuse the admission chain's reinvocation context with distinct plugin keys and UID/entry identities. A later team change can trigger eligible earlier cluster hooks and vice versa. Insert team validation in the validating chain against the final object. Preserve existing platform policy enforcement. Diff a patched Namespace against the per-invocation input before accepting its changes. Test ordering, conversion, dry-run, explicit denials and failures.
4. **Recovery and telemetry (FR-011–015).** Add pause patching and describe output. Evaluate expiry with an injectable clock. Project coverage from the shared index and call results from dispatch to an asynchronous status writer. Coalesce writes by UID, use resourceVersion conflicts and compare completion timestamps against stored status. Track consecutive failures per entry and aggregate Events. Status traffic must avoid team dispatch recursion. Bound metric lifecycle and collect every audit invocation in a concurrency-safe request-local accumulator. Flush at completion before emission of the final audit stage, including denial paths.
5. **Acceptance.** Run focused tests and `make update`, review generated API/client/OpenAPI and feature-gate artifacts, and run repository verification. Exercise the four stories, storage and observability in the quickstart. Record rollout baselines separately from CI results. Keep the feature default off throughout alpha.

## Complexity tracking

No constitution exceptions. The shared limit requires a storage transaction spanning keys, and Team selection requires cross-resource freshness. Exercise both on multiple API servers before accepting the alpha implementation.
