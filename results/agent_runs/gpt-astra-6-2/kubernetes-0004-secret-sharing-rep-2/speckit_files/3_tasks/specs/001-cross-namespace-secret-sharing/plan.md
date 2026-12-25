# Implementation Plan: Cross-Namespace Secret Sharing

**Feature** `001-cross-namespace-secret-sharing` · **Date** 2026-12-25 · **Checkout** detached HEAD · [Specification](spec.md)

## Summary

Add gated, namespaced SecretExport and SecretImport APIs. The API server admits and binds local requests. A kube-controller-manager controller maintains ordinary destination Secrets and ConfigMaps in place. A fleet operator may configure mutually authenticated peers for pull delivery. Existing workloads continue using their current object names.

## Technical Context

| Area | Design |
| --- | --- |
| Language and platform | Go 1.27.0 per root go.mod, built-in Kubernetes control plane and staged kubectl. Alpha target v1.39, beta target v1.41. |
| Dependencies | Existing apimachinery, generic apiserver, client-go, component-base metrics, RBAC and Go HTTP/TLS. No new module is planned. |
| Storage | Existing etcd-backed API storage and cluster encryption configuration. Store grants, bindings and delivery metadata on declarations. Write selected bytes to ordinary core targets. |
| Performance | Local p99 rotation ≤60 seconds, healthy remote p99 ≤120 seconds with 60-second polling. Full eligibility reconciliation every ten minutes. Exercise 4,100 namespaces and measure total fleet rotation under two minutes. |
| Testing | Go unit tests, API/etcd and controller integration, kubectl command tests and two-cluster and scale validation. See [quickstart](quickstart.md). |

## Constitution Check

Pre-research gate passed. The repository constitution contains unfilled template placeholders. The supplied Kubernetes contributor rules apply. Use staged public types, keep dependencies directed from the main repository into staging, add Go boilerplate and regenerate checked-in outputs with `make update`.

Post-design gate passed. The design uses existing storage, clients and controllers, keeps credential values out of status and diagnostics, and introduces no dependency pins. Verification covers authorization and failure recovery as well as successful rotation. No complexity exception is required.

## Project Structure

| Repository path | Implementation responsibility |
| --- | --- |
| `staging/src/k8s.io/api/sharing/v1alpha1`, `pkg/apis/sharing` | External and internal types, scheme registration, conversion, defaulting, validation and API installation. |
| `pkg/registry/sharing`, `pkg/controlplane` | Strategies, status, binding, peer subresources, discovery, storage provider and resource enablement. Register known versions and API discovery priorities. Include OpenAPI, protobuf and storage compatibility generation. |
| `staging/src/k8s.io/client-go` | Generate typed clients, apply configurations, informers and listers from staged types. |
| `pkg/features`, `cmd/kube-apiserver/app/options`, `cmd/kube-controller-manager/app`, `cmd/kube-controller-manager/names` | Register versioned feature gate, component options, validated peer configuration and controller descriptor. |
| `plugin/pkg/auth/authorizer/rbac/bootstrappolicy` | Aggregate declaration permissions and give the controller a dedicated identity and scoped resource verbs. |
| `pkg/controller/secretsharing` | Eligibility/indexing, rendering, ownership, local and peer reconciliation, conditions, events and metrics. |
| `staging/src/k8s.io/kubectl/pkg/cmd/create`, `staging/src/k8s.io/kubectl/pkg/describe` | Create both declarations through standard printers, dry-run and namespace handling. Describe binding, target, last success and current condition. |
| `test/integration/secretsharing`, `test/e2e/auth` | Exercise real API admission, rotation, identity, peer authorization and user-visible behavior. |

## Delivery sequence

1. **API and gate (FR-001–006, 013, 016–017).** Model the [API](contracts/api.md) and [data lifecycle](data-model.md). Register CrossNamespaceSecretSharing as alpha, false by default on both binaries. With the server gate enabled, expose the alpha resources subject to runtime configuration. With the manager gate enabled, start the controller unless deselected. Validate exclusions on both components and positive remote polling intervals at startup. A disabled manager performs no reconciliation or cleanup.
2. **Local delivery (FR-007–010).** Enqueue targets by source, export UID and namespace change. Share one renderer for push and pull. Validate the whole payload before a single atomic target write. Use current ownership and write preconditions during adoption, update and cleanup. Reconcile deletion by import UID, including retries after a crash. Persist only completion metadata after delivery. Keep separate queues for target writes and export inventory to contain contention.
3. **Peer delivery (FR-011–012).** Admit declarations without network calls. Enforce current grants at every fetch, consume bounded typed responses, preserve last good data on denial or outage and schedule recovery. Apply consent and rendering checks locally before acknowledging success.
4. **Operations (FR-013–015).** Integrate CLI, default RBAC, metrics and transition events. Register secret_sharing_sync_total by result, secret_sharing_sync_latency_seconds as a histogram, secret_sharing_remote_fetch_total by configured cluster ID and code, and secret_sharing_consumers as a gauge by export namespace. Emit Synced, ExportMissing, NotAConsumer, RemoteUnavailable and Adopted on transitions. Bound error messages to local safe vocabulary. Document metadata-level auditing for requests carrying Secret bytes, including the data subresource and managed target writes, while retaining controller identity and object references.
5. **Acceptance.** Run focused tests with the gate off and on, then execute the scale and migration scenarios. Record latency distributions, object UIDs, availability during adoption and unsynced duration. Pilot owners verify zero workload edits, incident diagnosis, retirement by v1.40 and three documented migration paths by beta.

## Design artifacts

[Research decisions](research.md) · [Data model](data-model.md) · [Interface contract](contracts/api.md) · [Validation guide](quickstart.md)
