# Research: Namespaced Admission Webhooks

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

No `NEEDS CLARIFICATION` markers remain in the spec. The decisions below resolve the technical unknowns found while surveying the repository. Each decision is one the reviewer can overturn; the ones most likely to be challenged are flagged **Review**.

## Repository facts the design relies on

- The API kinds for cluster-level webhooks live in `staging/src/k8s.io/api/admissionregistration/v1/`, `v1beta1/` and `v1alpha1/` (`types.go`), with internal types in `pkg/apis/admissionregistration/`, validation in `pkg/apis/admissionregistration/validation/validation.go`, and storage in `pkg/registry/admissionregistration/{validatingwebhookconfiguration,mutatingwebhookconfiguration}/`.
- Alpha-only kinds already exist in `admissionregistration/v1alpha1` (`MutatingAdmissionPolicy`, `MutatingAdmissionPolicyBinding`). Their storage is wired in `pkg/registry/admissionregistration/rest/storage_apiserver.go` (`v1alpha1Storage`), gated by `apiResourceConfigSource.ResourceEnabled(...)`.
- The webhook plugin lives in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/`. `generic/webhook.go` holds the shared `Webhook` (`NewWebhook`, `ShouldCallHook`, `Dispatch`, `SetExternalKubeInformerFactory`, `SetUnconditionalAuthorizer`). `mutating/` and `validating/` hold the dispatchers. `generic/composite_webhook_source.go` merges a static (manifest) source and an API source, ordered by `StaticFirst`, `StaticLast` or `ByName`.
- `generic.Source` is an interface with `Webhooks() []webhook.WebhookAccessor` and `HasSynced() bool`. A new source fits the existing dispatch path without changing it.
- `predicates/namespace/matcher.go` implements `namespaceSelector` matching through a namespace lister. The namespaced kinds must not use `namespaceSelector` (FR-003), so coverage needs its own predicate.
- `staging/src/k8s.io/apiserver/pkg/util/webhook/client.go` (`ClientManager.HookClient`) caches REST clients keyed by the JSON of `ClientConfig`. A rotating credential must not be part of that cache key.
- `staging/src/k8s.io/apiserver/pkg/util/webhook/authentication.go` sets `BearerToken` on a `rest.Config` from kubeconfig data. It does not cover a rotating Secret value.
- Metrics live in `staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics.go`. The apiserver's admission audit hook is `staging/src/k8s.io/apiserver/pkg/admission/audit.go`.
- Feature gates: the alpha gate pattern for admission is `ManifestBasedAdmissionControlConfig` and `MutatingAdmissionPolicy` in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`. The highest version in the gate tables under `pkg/features/` is 1.38.
- `pkg/kubeapiserver/admission/initializer.go` wires informers and authorizers into admission plugins.
- `WebhookAdmission` (`staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/config/apis/webhookadmission/types.go`) is the existing admission configuration type the webhook plugin reads from `--admission-control-config-file`.

## R1. API shape

**Decision**: Two new kinds, `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration`, in `admissionregistration.k8s.io/v1alpha1` only. They are namespace-scoped. Their webhook entries mirror the cluster-level v1alpha1 entries, minus `namespaceSelector`, and add `scope` and `clientConfig.authSecretRef`. Resource names are `namespacedvalidatingwebhookconfigurations` and `namespacedmutatingwebhookconfigurations`. Each kind has a `status` subresource.

**Rationale**: Matches FR-001 to FR-003 and FR-050. Reusing the v1alpha1 group keeps all admission registration in one place and keeps the alpha-only rule. Kinds that mirror the cluster-level shape let teams reuse their existing manifests.

**Alternatives considered**:
- Add a `namespace` field to the cluster-scoped kinds. Rejected: changes the semantics of cluster-scoped objects, and RBAC for `admin` in a namespace cannot express it.
- A CRD. Rejected: the admission plugin is in-tree and must not depend on a CRD being installed. Admission would also run outside the group the spec names.

## R2. Where the calls are dispatched

**Decision**: Add a third webhook source, `namespacedSource`, in `generic/`. It is built from namespaced-config informers and the namespace lister. The mutating and validating plugins include it in the webhook list. Its webhooks are always placed after the cluster-level webhooks, whatever `staticOrder` is. Ordering is applied after `mergeAccessors`, so `ByName` sorting cannot interleave them.

**Rationale**: FR-029 requires cluster-level mutating webhooks and mutating admission policies to run first. FR-031 requires namespaced validating webhooks to see the final object, which an append at the end of the validating list gives. Reinvocation (FR-030) already works over the whole list, so namespaced mutators participate without new logic.

**Alternatives considered**:
- Interleave namespaced webhooks by config name, as `ByName` does for static and API webhooks. Rejected: a team config named `a-…` would run before a platform webhook, which breaks FR-029.
- A separate dispatcher for namespaced webhooks. Rejected: reinvocation and audit would have to be duplicated and kept in step.

**Review**: Adding a source changes how `generic.Webhook` builds its list. The change must not alter the output for clusters with no namespaced configs (SC-003, SC-004).

## R3. Coverage lookup

**Decision**: Keep two in-memory indexes, both built from informers: `nsName -> []config` for `Namespace` scope and `teamValue -> []config` for `Team` scope. Team-scope configs are keyed by the team label value of their own namespace. Excluded namespaces (FR-019) are dropped when the index is built. On each request:
1. If no namespaced config is loaded, return immediately. This is the fast path for SC-003.
2. Resolve the request namespace's team label from the namespace lister. For a Namespace request, use the value in the request object (FR-018).
3. Collect the `nsName` entries for the request namespace and the `teamValue` entries for that label value.

Index updates follow the informer, so a relabel takes effect within the informer's delay (SC-009 allows 1 minute).

**Rationale**: O(1) per request in the common case. The index avoids a scan over every config in the cluster.

**Alternatives considered**: Scan all configs per request. Rejected: cost grows with cluster size, and SC-003 targets under 1 ms p99. Re-derive coverage at write time and store it in status. Rejected: coverage changes when a namespace is relabelled, and the config is not written then.

## R4. Credential reference check at write time (FR-024)

**Decision**: On create and update of a config with `authSecretRef`, the registry checks, through the apiserver's authorizer and the submitting user's identity, that the submitter may `get` the referenced Secret in its namespace. The value is never read at write time. Denial returns a 403-class error naming the Secret and saying the submitter lacks read access. The check runs on create and on update when the reference changes.

**Rationale**: The spec's only access control on cross-namespace credentials is this check (FR-024). `get` is the verb that matches "read access" for one object. Authorizing without reading keeps the value out of the request path.

**Alternatives considered**: Use `list` or `watch` as well. Rejected: a single-object reference needs only `get`. Read the Secret with the submitter's own client. Rejected: the apiserver has no such client for an arbitrary user.

**Review**: The apiserver's own identity reads the Secret at call time (R5). That identity must be able to read the referenced Secret. SIG Auth should review this, as the spec already requests.

## R5. Secret value at call time (FR-022, FR-025, FR-026)

**Decision**: The apiserver reads the Secret with its own privileged client, through a cache keyed by `(namespace, name, key)`. Entries expire after 5 minutes and are re-read when they expire. A call captures the value when it starts, so a rotation during a call does not change that call. The value is never placed in a `ClientConfig`, the `HookClient` cache key, an event, an audit annotation, a status field, or an error message.

**Rationale**: A 5-minute TTL meets FR-025 and SC-008. Lazy per-reference reads avoid caching every Secret in the cluster.

**Alternatives considered**: A cluster-wide Secret informer. Rejected: it keeps every Secret in apiserver memory, a large footprint and a broad read on all Secrets. A projected file. Rejected: the apiserver has no volume for this.

## R6. Bearer injection, redirects, and the transport

**Decision**: Build the webhook's HTTP client with `rest.HTTPClientFor` plus a wrapper round-tripper. The wrapper reads the cached Secret value on each request and sets `Authorization: Bearer <value>`. The client's `CheckRedirect` allows at most 3 redirects and returns an error naming the limit beyond that. `rest.RESTClientForConfigAndClient` builds the REST client from that HTTP client. The bearer header is kept on redirects to any host.

**Rationale**: The wrapper lets the value rotate without a new client, so `HookClient`'s cache stays valid. A custom `CheckRedirect` gives the 3-redirect cap FR-027 requires.

**Alternatives considered**: Set `BearerToken` in the `rest.Config`. Rejected: it fixes the value when the client is built, so rotation would need a new client. Let Go strip `Authorization` on cross-host redirects. Rejected for this feature: US3 scenario 4 has the team's endpoint redirect to a regional endpoint, which must still receive the credential when it needs one.

**Review**: Keeping the bearer across cross-host redirects sends the platform Secret to a host chosen by the endpoint owner. FR-024 already accepts this trust model. SIG Auth should confirm it.

## R7. Pause (FR-033 to FR-037)

**Decision**: A pause is the annotation `admission.k8s.io/paused-until` on the namespaced config. It is checked in `ShouldCallHook` for that config's webhooks only. Validation runs on create and on update, but only when the annotation value changes. A malformed value or a time more than 30 minutes after the write is refused, with the 30-minute maximum in the error. Pause state for status and metrics comes from the same informer state the request path reads.

**Rationale**: Checking only on change means an expired pause does not block unrelated updates to the config. Scoping the pause to the paused config's own webhooks keeps guardrails in place (FR-037), as the spec's Assumptions describe.

**Alternatives considered**: Skip all webhook calls for the covered namespace during a pause, as the PRD literally describes. Rejected: it would let a team switch off platform guardrails, which breaks SC-004. Clamp the time to 30 minutes instead of refusing. Rejected: the spec asks for a refusal so the team sees the limit.

**Review**: This is the main deviation from the PRD (spec Assumptions). It should be confirmed at the design-partner call the spec names.

## R8. Operator settings (FR-014, FR-019, FR-048)

**Decision**: Add three fields to the `WebhookAdmission` configuration type: `teamLabelKey` (default `team`), `excludedNamespaces` (default `kube-system,kube-public,kube-node-lease`), and `maxNamespacedConfigsPerNamespace` (default 10). The webhook plugin reads them when it is constructed. The registry gets the same values through the admission configuration.

**Rationale**: `WebhookAdmission` is the existing operator-facing configuration for the webhook plugin, so it avoids new flags. The 10-webhook limit (FR-009) is a fixed constant in the API validation, not an operator setting, because the spec lists it only as a limit.

**Alternatives considered**: New kube-apiserver flags. Rejected: one flag per setting duplicates the config file and is harder to version. Hard-coded constants. Rejected: FR-048 requires operator control.

**Review**: Confirm during implementation that the admission configuration can reach the REST storage provider. If it cannot, the fallback is a single `NamespacedAdmissionWebhookOptions` struct passed through the apiserver options, with the same three fields.

## R9. Status and events (FR-041, FR-042)

**Decision**: The status subresource exposes `coveredNamespaces`, `lastCallTime`, `lastError`, and `paused`. The apiserver writes status through its own client. It writes when the error text changes, when a pause starts or ends, or at most once every 30 seconds per config, so status does not change on every call. Events `WebhookCallFailed` and `WebhookTimeout` are emitted through a `client-go` `record.EventRecorder` built on the apiserver's external clientset.

**Rationale**: Writing status on every call would load etcd with writes under normal traffic. The 30-second interval still meets the spec's "last call time" requirement.

**Alternatives considered**: Write status on every call. Rejected: write amplification. Keep status in memory and expose it through a debug endpoint. Rejected: the spec asks for status on the object, which `kubectl describe` reads.

## R10. Metrics (FR-036, FR-051)

**Decision**: Add to `staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics.go`:
- a duration histogram labelled `namespace`, `configuration`, `webhook`, `call_type`, and `rejected`;
- a rejection counter labelled `namespace`, `configuration`, `webhook`, `call_type`, and `reason`;
- a gauge of paused configurations.

**Rationale**: The spec requires these labels, so they are not optional. The metrics are registered through the existing `metrics` wrapper, which the apiserver already uses for admission.

**Review**: The `namespace` label multiplies series by namespaces × configs × webhooks. The spec requires it, so the plan accepts it, but a cardinality budget should be set before beta.

## R11. Audit (FR-052, FR-053)

**Decision**: Each call adds one audit annotation with key `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>` and value `allowed=<bool>,mutated=<bool>`. No patch body is recorded.

**Rationale**: Matches FR-052 and FR-053, and uses the existing admission audit helper.

**Review (spec conflict)**: The key's name part is `<namespace>.<config>.<webhook>`. Kubernetes qualified names limit the name part to 63 characters, and the config and webhook names can each reach 253 characters. Some keys would therefore be invalid. Decision: refuse, at write time, any config whose `<namespace>.<config>.<webhook>` exceeds 63 characters, with an error that states the limit. This is a restriction the spec does not state, so a reviewer should approve it or choose another key format. Silently dropping the annotation would break FR-052.

## R12. Feature gate and API serving (FR-047, FR-049, FR-050)

**Decision**: Declare `NamespacedAdmissionWebhooks` in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go` as alpha, default off, at the current development release (confirm the release number when the gate is added; the highest in the tables today is 1.38). The new kinds are served only when the gate is on, through `ResourceEnabled`. The webhook source returns nothing when the gate is off.

**Rationale**: With the gate off, stored objects are not served or called, and nothing deletes them. This matches FR-049 and the spec's gate-off edge case.

**Alternatives considered**: Serve the kinds and make the webhook source no-op when the gate is off. Rejected: it exposes an API that does nothing, which is confusing and leaves an unserved surface.

## R13. Limits and validation (FR-004 to FR-010)

**Decision**: Field-level validation (`clientConfig` exclusivity, `https://`, timeout range 1–30 seconds, `failurePolicy`, webhook count ≤ 10, unique names) goes in `pkg/apis/admissionregistration/validation/validation.go`, following the cluster-level validators. The per-namespace count (≤ 10) and the excluded-namespace check need the namespace's other objects, so they run in the registry strategy.

**Rationale**: Field validation is pure and unit-testable. The count and exclusion checks need the store.

**Alternatives considered**: Put every check in the strategy. Rejected: field validation would then be untestable without a store, and it would differ from how the cluster-level kinds are validated.

## R14. kubectl

**Decision**: Ship the `kubectl create nvwc|nmwc` and `kubectl admission pause` commands as a follow-up change in `staging/src/k8s.io/kubectl/`, after the server side is merged. The server does not depend on them, because a team can write the YAML or set the annotation directly.

**Rationale**: Keeps the first PR focused and reviewable, as AGENTS.md asks.

**Alternatives considered**: Ship kubectl in the same PR. Rejected: it would enlarge the review without changing server behavior.
