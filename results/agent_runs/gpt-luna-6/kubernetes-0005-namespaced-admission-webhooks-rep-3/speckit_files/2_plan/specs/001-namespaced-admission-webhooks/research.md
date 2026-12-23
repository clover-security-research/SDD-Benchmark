# Research: Namespaced Admission Webhooks

## Repository Findings

- Public API types are authored in `staging/src/k8s.io/api/admissionregistration/`; internal types, defaults, conversions, and validation are in `pkg/apis/admissionregistration/`. The repository requires generated files to be updated with `make update` and treats staging as the source of truth for `k8s.io/*` APIs.
- Admissionregistration REST resources are wired in `pkg/registry/admissionregistration/rest/storage_apiserver.go`. Generic etcd stores, resource strategies, and status subresources are implemented in neighboring registry packages. A status store should use the status strategy pattern in `pkg/registry/admissionregistration/validatingadmissionpolicy/storage/storage.go`.
- The existing webhook AdmissionReview path is in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/{mutating,validating}`. It provides request matching, standard review construction, timeouts, failure behavior, TLS, and mutation reinvocation. Configuration managers under `staging/src/k8s.io/apiserver/pkg/admission/configuration/` currently load cluster-scoped resources and sort configurations by name.
- Admission plugin order is explicit in `pkg/kubeapiserver/options/plugins.go` and asserted in `pkg/kubeapiserver/options/plugins_test.go`. The current order runs mutating admission policy before cluster mutating webhooks, then validating admission policy and cluster validating webhooks. New dedicated team stages can be placed after the corresponding platform stages without changing their configuration or decisions.
- Kube-specific feature gates are defined in `pkg/features/kube_features.go`. API resource installation and version priority are handled by the admissionregistration scheme and REST provider. Existing API resources use the standard REST short-name provider pattern to expose discovery short names.
- Webhook call annotations and metrics exist in the staged dispatchers. Per-configuration covered-namespace counts and latest-call status require a separate cached status updater; doing etcd status writes synchronously during admission would add latency and write load.

## Decisions

### API shape and version

**Decision**: Add `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration` plus list types in `admissionregistration.k8s.io/v1alpha1`. Each is a namespace-scoped resource with a configuration-level `scope` (`Namespace` or `Team`), a list of standard webhook definitions, an optional `spec.pausedUntil`, and a status subresource. Add discovery short names `nvwc` and `nmwc`. Use ordinary namespace RBAC for create, update, delete, get, and list.

**Rationale**: This follows the spec's alpha release assumption, gives each kind native namespaced REST paths and RBAC, and leaves existing cluster-scoped webhook APIs unchanged. A configuration-level scope gives every webhook in one owned object a consistent coverage and pause boundary, which aligns with the spec's references to a configuration's covered namespaces.

**Alternatives considered**: Add fields to existing cluster-scoped configuration kinds (rejected because namespace ownership and namespaced RBAC cannot be represented cleanly); introduce a separate API group (rejected because webhook definitions and discovery belong beside admissionregistration APIs); give each webhook its own scope (rejected for this release because it fragments configuration coverage and pause semantics).

### Admission execution and ordering

**Decision**: Add distinct feature-gated namespaced mutating and validating admission stages. Reuse the existing webhook generic matching/accessor/dispatcher behavior for AdmissionReview, rule matching, object selectors, match conditions, timeouts, failure policy, TLS, and mutation reinvocation. Place namespaced mutation after mutating admission policy and cluster mutating webhook stages. Place namespaced validation after validating admission policy, cluster validating webhooks, and existing pod security enforcement. Keep cluster configuration ordering and results unchanged.

**Rationale**: Separate stages make platform-before-team ordering observable and testable, while the shared dispatcher avoids a second implementation of AdmissionReview details. Requests from cluster administrators receive no special bypass.

**Alternatives considered**: Merge team and cluster configurations into one name-sorted manager (rejected because lexical order cannot guarantee platform-first execution); reimplement AdmissionReview calls (rejected because it duplicates matching, TLS, timeout, audit, and reinvocation behavior).

### Scope resolution, label trust and latency

**Decision**: Keep an informer-backed cache for namespaced configurations and namespace metadata. Index configurations by owning namespace and team-label value. Resolve ordinary resource requests using the request namespace; resolve Namespace create/update using the request object's `metadata.name` and labels. Evaluate the current configured team-label key and exact non-empty value, then filter the operator-configured excluded namespaces. Do not use namespace selectors. Keep the warm lookup entirely in memory and short-circuit when disabled or no candidate configurations exist. On a namespace cache miss, use an authoritative namespace lookup when team-scoped configurations could apply; ensure label changes invalidate or refresh cached values so old team coverage does not persist. The measured common no-match path must remain below the latency target.

Evaluate matching configurations by `metadata.name`, with `metadata.namespace` as a deterministic tie-breaker when names collide across namespaces.

The operator-configured team label is the tenancy boundary. Cluster operators must control who can set or change that label; namespace-level configuration permissions alone must not grant control of team ownership labels.

**Rationale**: This supports newly created namespaces on their first eligible request, tracks label changes, and avoids scanning all namespaces or making API reads on the warm admission path. It is necessary for the no-applicable-webhook latency target.

**Alternatives considered**: Resolve coverage with per-request API reads (rejected for availability and latency); scan all configurations/namespaces per request (rejected because cluster growth would increase admission latency); accept namespace selectors (rejected by FR-007).

### Configuration and namespace limits

**Decision**: Validate no more than 10 webhook definitions in each object through API validation. Enforce no more than 10 namespaced webhook configuration objects across both kinds per namespace through a shared API-server write-path guard. The guard must be safe across API-server replicas; a local informer-only count is insufficient. The implementation should use a storage-backed atomic reservation/counter or an equivalent cross-replica serialization mechanism, release capacity on deletion, and test concurrent creates against multiple API servers.

**Rationale**: The spec requires a hard cross-kind per-namespace cap. A cached count by itself can admit concurrent writes on separate API servers and exceed that cap.

**Alternatives considered**: Count only within each kind (rejected because it permits 20 total configurations); check only an informer cache (rejected because it is race-prone across replicas); defer limits to ResourceQuota (rejected because that requires per-namespace operator setup and does not match the self-service default).

### Credentials and endpoint behavior

**Decision**: Add an optional per-webhook secret reference containing name, key, and optional namespace (defaulting to the configuration namespace). Resolve the reference with a privileged server-side Secret reader/cache, not with the requesting user's permissions. For cross-namespace references, require the configuration namespace and Secret namespace to share the same non-empty value for the operator-configured team-label key; this prevents a namespace administrator from using a webhook to exfiltrate another team's Secret. Inject the value only as a bearer authorization header at dispatch time. Never copy the value to configuration status, events, errors, audit annotations, logs, or user-facing output. Reuse existing service and HTTPS client configuration and CA validation; set redirect handling for external HTTPS destinations to a maximum of three redirects and do not forward bearer credentials across origin changes.

**Rationale**: This permits shared credentials within one team trust boundary without granting teams read access to Secret values. Server-side resolution is required for cross-namespace use and for teams without Secret read permission. Restricting credentials on cross-origin redirects prevents a configured endpoint from forwarding a shared credential to an unrelated host.

**Alternatives considered**: Store a literal token in the webhook object (rejected because it exposes a credential); require a team-readable copied Secret (rejected by FR-010); send bearer auth through a separate auth proxy (rejected because no such dependency exists in this repo).

### Status, events and audit

**Decision**: Maintain `coveredNamespaceCount`, aggregate `lastCallTime`, and sanitized `latestError` on the configuration status via informer-backed status processing. Emit a warning event on transition into failure and rate-limited events while a failure persists; clear the failure state after recovery. Record per-webhook allow/reject and whether mutation occurred using audit annotations or the existing admission audit mechanisms, retaining the original request identity and omitting patch contents. Keep status writes out of the synchronous admission call path.

**Rationale**: The status fields and event requirement are configuration-level operational data and should not add etcd writes to each admission request. Admission audit records already carry requester identity; annotation data can add outcome without logging sensitive patches.

**Alternatives considered**: Update status synchronously on every webhook call (rejected for admission latency/write amplification); store webhook patches in audit records (rejected by FR-018); emit an event for every failed call (rejected because persistent outages can flood the event stream).

### Operator configuration and feature gate

**Decision**: Register `NamespacedAdmissionWebhook` as an alpha Kubernetes feature gate, disabled by default. Add versioned webhook-admission plugin configuration fields for the team-label key (default `team`) and excluded namespace list (default `kube-system`, `kube-public`, `kube-node-lease`). Retain stored API resources while the gate is disabled, but do not dispatch them.

**Rationale**: This follows existing feature-gate and admission plugin configuration patterns and meets the operator control and disable/reenable behavior in the spec.

**Alternatives considered**: Add standalone kube-apiserver command-line flags (rejected in favor of existing admission plugin configuration); delete or migrate objects when disabled (rejected because the spec requires stored configurations to remain unused and reusable).

## Resolved Clarifications and Implementation Risks

- Scope is configuration-level rather than per webhook, as decided above.
- Namespace label ownership is an operator-managed trust boundary. The feature design depends on RBAC/admission controls preventing tenant admins from claiming another team's label value.
- Namespace cache freshness is correctness-sensitive: validate first-request behavior after namespace creation and immediate behavior after label changes, including API-server cache misses and multi-server operation.
- A hard configuration-count cap needs cross-replica write coordination. The exact storage guard is an implementation detail, but a local cache check alone does not satisfy the requirement.
- Cross-namespace Secret references require matching trusted team labels; document this authorization rule and return an actionable sanitized error for mismatched or missing labels.
- Do not forward bearer credentials to a different redirect origin. Requests can follow up to three HTTPS redirects, but the redirected endpoint must receive its own credentials if the origin changes.
- The spec requires webhook failure bodies to be limited to 1 KiB. Reuse existing error composition only if it enforces that bound and redacts credentials; otherwise add bounded, sanitized namespaced webhook error formatting.
- Repeated-failure events are rate-limited to prevent event storms; status retains the latest sanitized failure.

## Success Measurement

The request latency target (SC-007) should be measured with an admission-path benchmark comparing requests with no applicable namespaced configuration before and after enablement. The payment-team coverage outcome (SC-009) can be checked by comparing namespace labels with each relevant configuration's `coveredNamespaceCount` and by exercising representative requests. The two-quarter reduction in cluster policy submissions and median enforcement time (SC-008) are adoption outcomes; capture them through the design-partner's existing policy intake and rollout tracking after deployment rather than adding a new control-plane API for those metrics.
