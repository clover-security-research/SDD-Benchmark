# Research

## Native API and release wiring

**Decision** — Add a built-in namespaced `sharing.k8s.io/v1alpha1` API. Register storage and status behind the default-off feature gate and standard alpha runtime-config opt-in.

**Rationale** — The provider and status wiring in `pkg/registry/storagemigration/rest/storage_storagemigration.go` and `pkg/controlplane/instance.go` provide precedents. Native storage also supports synchronous authorization and a separately authorized peer subresource. Use Kubernetes generators for published client and API artifacts.

**Alternatives considered** — CRDs with external webhooks would introduce a separate deployment and availability dependency. Core v1 would expose an alpha API through the stable group.

## Authorization and binding

**Decision** — Server-side create admission resolves the live export and destination namespace, authorizes the grant, and records the export UID and admission class in protected fields. Export creation or source-reference change also requires the caller to have get access to that source Secret. Persist bootstrap expiry from namespace creation time. Require delete and recreate to change an import's source or destination identity.

**Rationale** — Namespace edit can manage declarations without enabling a custom declaration-only role to publish arbitrary Secrets. UID binding prevents name reuse from transferring authorization. Regular local admission is durable. Bootstrap eligibility is time limited and must still be backed by the current owner authorization and namespace label.

**Alternatives considered** — Controller-only admission cannot reject unauthorized local creation synchronously. Rechecking the local namespace grant for every regular pull would interrupt migration.

## Destination ownership and reconciliation

**Decision** — Use protected provenance on each materialized object. Allow takeover through a destination-side approval naming the exact share UID and tied to the current target object. Use conditional API writes and UID/resourceVersion preconditions for cleanup. Keep import cleanup finalizers controller-owned. Drive local reconciliation through indexed informer events and rate-limited queues with periodic repair.

**Rationale** — Kubernetes resource versions arbitrate concurrent writes. Finalizers support foreground cleanup with live identity checks. Push outputs can safely survive eligibility loss and export deletion. Use metadata watches plus live Secret reads to avoid retaining all Secret payloads in the controller cache.

**Alternatives considered** — Cross-namespace owner references cannot represent push ownership. Unconditional apply could overwrite a conflicting share. Polling all sources on one interval would increase load and rotation lag.

## Operator settings and labels

**Decision** — Use kube-controller-manager component configuration for exclusions, remote refresh and outbound peers. Use API-server operator configuration for inbound principal-to-peer mapping. Use `sharing.k8s.io/push=enabled` as the provisional push opt-in and `sharing.k8s.io/bootstrap=<token>` for explicit export-specific bootstrap authorization.

**Rationale** — The referenced PRD and its exact push label are absent from this checkout. Qualified labels fit normal Namespace operations. The export must supply the bootstrap token and explicitly name eligible namespaces or select them. Selector-based bootstrap respects operator exclusions. Keep the exclusion setting consistent across admission and reconciliation.

**Alternatives considered** — An automatic grant based on age or label alone would bypass owner authorization. Storing credentials in sharing declarations would expose them through ordinary API reads.

## Remote peers

**Decision** — Fetch through a dedicated API subresource with independent authorization, authenticated peer mapping and live grant checks. Use configured HTTPS origins and API path boundaries, system or operator-supplied roots, and explicit redirect handling. Start the 60-second refresh schedule after the initial request. Pin the first successfully authorized remote export UID.

**Rationale** — The token subresource in `pkg/registry/core/serviceaccount/storage/token.go` demonstrates custom REST handling. Client-go transport and Go TLS support standard authentication and certificate verification. An explicitly bound peer principal and destination namespace are required even for repeat fetches.

**Alternatives considered** — Generic remote Secret reads would grant broader access. Implicit HTTP redirects would leave credential routing to general client behavior.

## Visibility and scale

**Decision** — Use native status conditions, sanitized events, component-base metrics and metadata-only auditing for payload-bearing operations. Coalesce export consumer status updates, budget fanout and benchmark the full 4,100-namespace inventory and rotation.

**Rationale** — The default edit and view roles aggregate resource-specific permissions through `plugin/pkg/auth/authorizer/rbac/bootstrappolicy`. Audit and status must account for ConfigMaps carrying previously Secret-only values. A percentile alone would conceal a slow tail in the registry migration pilot.

**Alternatives considered** — Per-import metric labels inflate cardinality. Exporting a full import object in each consumer record increases storage and watch costs. Treat successful peer fetches separately from local delivery because the source cannot attest to remote writes.
