# Research: Namespaced Admission Webhooks

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md)

This document resolves the open design points for the plan. There were no `NEEDS CLARIFICATION` markers in Technical Context; the items below are the decisions the spec left to planning (FR-014 publishing mechanism, FR-006 team label, FR-034 status shape, metric names, the pause and audit details) plus the codebase facts that drove them. Each entry lists the decision, the rationale, and the alternatives considered.

## Findings from the codebase

- **Admission chain order.** `pkg/kubeapiserver/options/plugins.go` defines `AllOrderedPlugins`. `MutatingAdmissionWebhook` sits after `MutatingAdmissionPolicy`, and `ValidatingAdmissionWebhook` sits before `ResourceQuota` and `AlwaysDeny`, which must stay last.
- **Mutate then validate.** `staging/src/k8s.io/apiserver/pkg/admission/chain.go` runs `Admit` (mutation) across the chain and then `Validate` across the chain. A validating plugin therefore sees the final object.
- **Webhook source is not request-aware.** `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go` gets its webhooks from a `Source` with `Webhooks()`, which has no request input. Coverage cannot be expressed there, so the namespaced plugin needs its own dispatcher. The rule, object-selector and match-condition predicates (`predicates/`, `matchconditions`) and `request.CreateAdmissionReview` are request-independent and can be reused.
- **Outbound client.** `staging/src/k8s.io/apiserver/pkg/util/webhook/client.go` builds a `rest.RESTClient` from a `rest.Config`. Redirect handling is done by `http.Client.CheckRedirect`, which a RoundTripper cannot influence, so a redirect policy needs its own `http.Client`.
- **Namespace matching precedent.** `predicates/namespace/matcher.go` reads namespaces from a lister and falls back to a client GET on miss. This is the precedent for reading Namespace labels on the request path.
- **Reinvocation.** `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/reinvocationcontext.go` holds the per-request reinvocation state and is unexported. The namespaced mutating plugin needs to share it.
- **Audit.** `staging/src/k8s.io/apiserver/pkg/audit/context.go` provides `AddAuditAnnotation(s)`, which the namespaced plugin uses for per-call annotations.
- **Alpha API registration.** `pkg/registry/admissionregistration/rest/storage_apiserver.go` registers `v1alpha1` resources through `v1alpha1Storage`, with `ResourceEnabled` checks. New kinds are added there.
- **Gate conventions.** Alpha gates are declared in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`, and the most recent alpha entries use version `1.38`. The new gate follows that.
- **RBAC.** `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/` holds the admissionregistration rules, and `admin`/`edit`/`view` are built there.
- **Go version.** `go 1.27.0` in the root `go.mod`.

## Decisions

### D1. API kinds and placement

- **Decision**: Two kinds in `admissionregistration.k8s.io/v1alpha1`, namespaced, named `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration`, resources `namespacedvalidatingwebhookconfigurations` and `namespacedmutatingwebhookconfigurations`, short names `nvwc` and `nmwc` (spec PRD question 1).
- **Rationale**: The spec requires the existing group at the alpha version (FR-001). Namespaced resources match the "owned by one namespace" model (Key Entities). Full names are kept, with short names as CLI aliases only.
- **Alternatives considered**: A new group (rejected by FR-001). Cluster-scoped kinds with a namespace field (rejected: RBAC would need cluster-level grants, contradicting FR-027).

### D2. Plugin placement and activation

- **Decision**: `NamespacedMutatingAdmissionWebhook` is inserted immediately after `MutatingAdmissionWebhook`. `NamespacedValidatingAdmissionWebhook` is inserted immediately after `ValidatingAdmissionWebhook`, before `ResourceQuota`. Both are active only when the gate is on, following the `MutatingAdmissionPolicy` pattern.
- **Rationale**: FR-018 requires namespaced mutators to run after cluster-level mutators, so team defaults win. FR-020 requires namespaced validators to see the final object, which the mutate-then-validate chain guarantees. Keeping `ResourceQuota` and `AlwaysDeny` last respects the existing rule in `plugins.go`.
- **Alternatives considered**: One combined plugin (rejected: the mutating and validating phases must be separate for the chain to order them). Running namespaced validators before cluster-level validators (rejected: changes the order of reported errors for existing requests and gives no guarantee benefit).

### D3. Coverage semantics

- **Decision**: A configuration in namespace C covers request namespace N when:
  - scope `Namespace` and C == N; or
  - scope `Team`, C has a non-empty value for the team label key, and N's team label value equals C's.
  Excluded namespaces (`kube-system`, `kube-public`, `kube-node-lease` by default) are never covered. Coverage is evaluated per request from the Namespace lister.
- **Rationale**: Live evaluation makes "namespaces created later are covered on the first request" true without any event handling (SC-001). The team label key is a cluster operator option (FR-006), default `team`.
- **Alternatives considered**: A materialised namespace-to-configuration index updated by Namespace informer events (kept as an optimisation if SC-003 measurements need it; it adds a window in which a label change is not yet reflected). A list of covered namespaces stored in status (rejected by FR-038 and PRD question 3).

### D4. Namespace-object requests

- **Decision**: For requests on the `namespaces` resource, the request namespace is the object's name (`attr.GetName()`), because `attr.GetNamespace()` is empty. The team label used for the match is taken from the incoming object for create and update (the namespace may not exist in the lister yet), and from the lister for other verbs.
- **Rationale**: FR-008 requires rules to match Namespace objects. Using the incoming labels means a namespace created with `team=payments` is covered by the same request that creates it.
- **Alternatives considered**: Always reading the lister (rejected: a brand-new namespace is not in the lister, so its creation would be invisible to coverage).

### D5. Requests exempt from namespaced coverage

- **Decision**: Requests whose resource is one of the two namespaced kinds (any verb, including `status`) are never sent to namespaced webhooks.
- **Rationale**: A team webhook with a catch-all rule must not be able to block the write that pauses it (the deadlock recovery case in the spec and FR-021). The apiserver's own status writes also must not recurse into admission.
- **Alternatives considered**: Exempting only the pause annotation update (rejected: it is harder to state and check, and status writes would still recurse). Letting a team webhook see its own config (rejected: deadlock).

### D6. Credential publishing (FR-014)

- **Decision**: A Secret publishes itself for sharing with an explicit annotation, `admissionregistration.k8s.io/shared-with-namespaces`, whose value is a comma-separated list of namespace names. Wildcards are not accepted. A reference from a configuration in namespace C to Secret S in namespace O is allowed when O == C, or S carries the annotation and C is in its list.
- **Rationale**: The publisher is the Secret's owner, who already controls who can write that Secret, so no new cluster-level permission is introduced (FR-029). An explicit list keeps the platform team in control of which team namespaces get the vendor credential. Annotations need no new API object.
- **Alternatives considered**:
  - A new cluster-scoped "shared credential" object (rejected: new API surface for one case, and a second object to keep in sync).
  - A wildcard value (rejected: any new namespace would silently receive the platform credential, and a team admin could point a webhook at a URL they control).
  - RBAC on a `secrets/share` subresource (rejected: the spec says no new cluster-level permission).

### D7. Existence oracle

- **Decision**: At write time and at call time, "Secret missing" and "Secret not shared with this namespace" produce the same message, which names the Secret and namespace the team admin typed and says that it is missing or not shared. A missing key inside an accessible Secret gets its own message naming the key, never the value.
- **Rationale**: A distinct message would let a team admin probe which Secrets exist in other namespaces. FR-014 still holds: the message names the Secret.
- **Alternatives considered**: Distinct messages (rejected for the probing reason above).

### D8. Credential resolution and caching

- **Decision**: The apiserver reads the Secret through its own client (the same privileged loopback client used by the namespace matcher's fallback). It does not run an informer over all Secrets. Resolved values are cached in memory for 60 seconds per (namespace, name, key), which keeps rotation within FR-015's 5 minutes.
- **Rationale**: A cluster-wide Secret informer would hold every Secret in apiserver memory and watch them all, which is much more exposure than this feature needs. The per-call GET is rare because of the cache.
- **Alternatives considered**: A Secret informer (rejected: memory and exposure). No cache (rejected: a GET per request on the admission path).

### D9. Outbound calls and redirects (FR-016, FR-017)

- **Decision**: Namespaced calls use an opt-in `http.Client` built from the webhook client config, with `CheckRedirect` that:
  - fails after 3 redirects, naming the redirect limit;
  - fails on a non-HTTPS redirect target;
  - when a credential is attached and the redirect host differs from the configured host, fails with a message telling the team to configure the regional endpoint directly.
  The bearer token is added on each outgoing request by the client, so it is never placed in a redirect the policy did not approve.
- **Rationale**: Go's default client follows redirects (up to 10) and drops `Authorization` only on cross-domain hops. The spec requires a failure with an actionable message, not a silent drop, and a 3-hop limit. This has to be an `http.Client` policy, not a RoundTripper.
- **Alternatives considered**: A RoundTripper that strips headers (rejected: it cannot stop the redirect or report it). Changing the cluster-level client (rejected: would change existing webhook behaviour, which FR-030 forbids).

### D10. Pause (FR-021 to FR-023)

- **Decision**: The annotation `admissionregistration.k8s.io/paused-until` holds an RFC 3339 timestamp. Validation at write time, using the apiserver clock:
  - not parseable: rejected with the parse error;
  - in the past: rejected;
  - more than 30 minutes after the write: rejected with the maximum allowed time.
  While `now < paused-until`, the configuration's webhooks are skipped for requests it covers. Clearing the annotation or waiting for expiry restores calls with no other action. Cluster-level webhooks, policies and Pod Security are unaffected.
- **Rationale**: The spec's open question on pause scope is answered as the spec decided (pause only the configuration's own webhooks, to keep platform guardrails intact). An annotation needs no new object and is writable under D5.
- **Alternatives considered**: A separate pause subresource (rejected: new API surface). A `spec` field (rejected: a spec change would need a generation bump and a rollback story for a short-lived state).

### D11. Status and events (FR-034, FR-035, FR-038)

- **Decision**: Status fields per configuration: `coveredNamespaces` (integer count), `lastCallTime` (timestamp), `lastError` (text, at most 1 KiB, same text as the developer sees). A background worker writes status at most once per 10 seconds per configuration, and only when a value changes. Repeated call failures and timeouts are emitted as events on the configuration through `client-go/tools/record`, deduplicated by the recorder.
- **Rationale**: Writing status on the request path would add an API write to every call. A throttled worker keeps writes bounded and keeps the request path fast.
- **Alternatives considered**: Status on every call (rejected: write amplification). Status per webhook (the spec asks for status per configuration; per-webhook detail is in the error text and metrics).

### D12. Audit (FR-037)

- **Decision**: For each call that reaches a webhook, one annotation with key `namespacedwebhook.admission.k8s.io/<namespace>.<configuration>.<webhook>` and value `allowed=<bool>,mutated=<bool>`. No patch content and no response body is recorded. Skipped calls (paused, or failure policy `Ignore` after an error) record no per-call annotation; the pause itself is visible on the configuration write audit event and in metrics.
- **Rationale**: One key per webhook is needed because the audit annotation API stores one value per key per request. Excluding patches and bodies follows FR-037 and SC-008.
- **Alternatives considered**: A single annotation with a combined value (rejected: multiple webhooks in one request overwrite each other). Annotating paused skips (rejected for alpha: the spec asks for annotations on calls; pauses are already recorded on the audited write and in metrics).

### D13. Metrics (FR-036; names confirmed here)

- **Decision**:
  - `apiserver_admission_namespaced_webhook_call_duration_seconds{namespace,configuration,webhook,outcome}` (histogram; outcome: `allowed`, `rejected`, `error`, `timeout`).
  - `apiserver_admission_namespaced_webhook_rejections_total{namespace,configuration,webhook,reason}` (counter).
  - `apiserver_admission_namespaced_webhook_paused{namespace,configuration}` (gauge: 1 while paused, 0 otherwise).
- **Rationale**: Follows the `apiserver_admission_*` naming used by existing webhook metrics and the per-namespace/configuration/webhook labels in FR-036. The per-namespace label is high cardinality. It is kept as the spec asks, and the quickstart includes a check on series count.
- **Alternatives considered**: Dropping the namespace label (rejected: FR-036 requires it). Logging instead of metrics (rejected: FR-036).

### D14. Interaction with the cluster-level mutating chain (FR-019)

- **Decision**: Reinvocation state is shared, not duplicated. The per-request reinvocation context type in `webhook/mutating/reinvocationcontext.go` is exported (or moved to a shared package) so the namespaced mutating plugin can record invocations and set `RequireReinvokingPreviouslyInvokedPlugins` when it changes the object.
- **Rationale**: FR-019 requires `IfNeeded` to work across both kinds. A second, separate context would not know what the cluster-level webhooks had already seen.
- **Alternatives considered**: A separate reinvocation mechanism for namespaced kinds (rejected: two mechanisms to keep consistent).

### D15. RBAC (FR-027, FR-028)

- **Decision**: `admin` gains create, update, patch and delete on both kinds, and their `status`, in its existing admissionregistration rules. `view` gains get, list and watch on both kinds. `edit` is unchanged, as the spec assumes.
- **Rationale**: Uses existing role-based grants, so no new cluster-level permission is needed (FR-027). The spec asks that view users see coverage cluster-wide (FR-028), and view is the role that already reads cluster-wide admissionregistration objects.
- **Alternatives considered**: Granting `edit` write access (rejected: the spec's assumption is to leave edit unchanged).

### D16. Testing approach

- **Decision**: Unit tests in the new package for coverage (including Namespace-object requests, excluded namespaces, team label absent), credential resolution (sharing, missing secret, missing key, cache), redirect policy (hop limit, HTTPS-only, host pinning), pause parsing and bounds, and error formatting. Integration tests in `test/integration/apiserver/admissionwebhook/` for the isolation suite (SC-007), the guardrail regression (FR-030, SC-002, SC-010), credential non-disclosure (SC-008), and ordering (FR-018 to FR-020). Latency is measured with a benchmark (SC-003), not asserted in unit tests.
- **Rationale**: Covers behaviour the spec names as acceptance criteria. Avoids trivial coverage-only tests, as AGENTS.md requires.
- **Alternatives considered**: Only integration tests (rejected: slow feedback for redirect and parsing logic).

## Open items carried to tasks

- Confirm the exact RBAC rule shape in `bootstrappolicy` for `admin` and `view` when implementing (D15).
- Confirm whether the audit annotation key length and character set are accepted by the audit backend (D12). Shorten the key if needed.
- Confirm the `record` event deduplication window meets FR-035 (D11).
