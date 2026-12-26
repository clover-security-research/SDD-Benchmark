# Implementation Plan: Namespaced Admission Webhooks

**Branch** `001-namespaced-admission-webhooks` (Spec Kit identifier, detached checkout) · **Date** 2026-12-25 · **Input** [spec.md](spec.md)

## Summary

Introduce two optional v1.39 alpha resources and integrate their entries into existing admission dispatch. Keep platform enforcement independent of tenant availability. Verify ownership and recipient authority before disclosing any request. Support bounded recovery, diagnosis and gate rollback.

## Technical Context

| Area | Choice |
|---|---|
| Language and platform | Go 1.27.0, Kubernetes API server and kubectl |
| Dependencies | Existing apimachinery, client-go, CEL, component-base, Cobra, net/http and TLS |
| Storage | Native registry and etcd, private capacity and failure state, informer indexes |
| Testing | Go table tests, fake clocks, httptest TLS, real API server and etcd integration, CLI and matched-load tests |
| Scale | Ten configurations across both kinds per namespace by default, ten entries each, test 40+ team members and many unrelated teams |
| Performance | Under 1 ms added p99 for unaffected namespaces. No global scans per request or new aggregate team timeout |
| Constraints | Default off, full Secret reviews only in scope, no staging imports of the root module, no new dependencies |

## Constitution Check

Pre-research pass. The constitution is an unratified placeholder with no active gates. Apply repository rules for staged APIs, license headers, generated output and meaningful tests.

Post-design pass. Keep Kubernetes-specific wiring outside staging, use the repository boilerplate on new Go files and run `make update` for generated artifacts. Leave module/workspace files untouched. No exceptions.

## Project Structure

### Documentation

Under `specs/001-namespaced-admission-webhooks/`, [research.md](research.md) records alternatives, [data-model.md](data-model.md) defines state, [contracts/interfaces.md](contracts/interfaces.md) defines public behavior and [quickstart.md](quickstart.md) covers validation.

### Source code

| Repository paths | Responsibility |
|---|---|
| staging/src/k8s.io/api/admissionregistration/v1alpha1, pkg/apis/admissionregistration | External and internal types, registration, defaulting, conversions, validation, fuzz and round-trip tests |
| pkg/registry/admissionregistration, pkg/kubeapiserver/default_storage_factory_builder.go | Strategies, status, storage version, capacity and discovery |
| pkg/features, staging/src/k8s.io/apiserver/pkg/features, cmd/kube-apiserver/app/options, pkg/kubeapiserver/options | Single versioned gate in staging, registration, flags and plugin injection |
| staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook, staging/src/k8s.io/apiserver/pkg/util/webhook | Scope source, dispatch, transport, reporting and metrics |
| staging/src/k8s.io/client-go, staging/src/k8s.io/kubectl/pkg, plugin/pkg/auth/authorizer/rbac/bootstrappolicy | Generated clients and informers, CLI, describe and role aggregation |
| test/integration/apiserver/admissionwebhook | Cross-component acceptance and performance |

## Implementation sequence

1. Establish both schemas and gate resource defaults, REST and status registration together. Pin alpha encoding, implement conditional reservation in staging storage and wire bootstrapped roles. Regenerate deepcopy, conversions, defaults, protobuf, OpenAPI, clients, listers, apply configurations, informers and compatibility fixtures. Verify disabled discovery even with broad runtime config. Stop workers and dispatch while disabled, retain stored objects and rebuild indexes on restart.
2. Start shared configuration and Namespace informers and wait for sync before serving enabled traffic. Resolve Namespace CREATE/UPDATE from object name and proposed membership, other namespaced requests from current membership. Skip other cluster operations and excluded sources/targets. Index local and verified team candidates separately. On cache miss for a new Namespace read it consistently. Confirm source, target, configuration and pauses against current state before delivery. Use watch progress barriers after writes to avoid stale negative results across replicas. Reject uncertain scope without disclosure. Benchmark barriers and cache misses separately.
3. Preserve platform matching and virtual resource exclusions. Bypass tenant dispatch for internal status reporting and authorized pause-only updates or removals after comparing old and proposed objects, ignoring server bookkeeping. Recheck the final diff after platform mutation. Evaluate active pause unions before rule matching. Apply existing rule, object selector, CEL and dry-run checks for every identity. Append eligible mutations after platform hooks sorted by configuration name, namespace and entry position. Share change tracking with cluster IfNeeded hooks keyed by UID and entry. Reevaluate matches on reinvocation.
4. Apply patches to a copy and reject protected Namespace changes before committing, including replacement of parent maps. Permit only platform-approved business label keys on Namespace mutations. Preserve ownership, verification and Pod Security labels. Keep all existing validation including Pod Security on the final object. Run team validators alongside existing validators after mutation. Preserve platform rejections and never let tenant failure policy suppress them.
5. Implement isolated delivery and reporting per contract. Buffer audit outcomes safely across concurrent validators and flush on every exit. Queue status and Events outside the admission deadline, coalesce coverage changes and avoid status-triggered loops. Add CLI commands and describe output. Run the validation matrix before enabling on a test cluster.

## Complexity Tracking

No constitution violations. Shared reservations and trust grants address cross-replica consistency and disclosure risks documented in research.
