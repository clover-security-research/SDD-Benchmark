# Research: Namespaced Admission Webhooks

**Feature**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-24

Each decision below resolves an open point in the spec or a technical unknown in `plan.md`. The format is Decision, Rationale, Alternatives considered. Items marked **Verify** must be confirmed by a spike before the related task is marked done.

Existing code that the decisions rely on:

- Cluster-level dispatch: `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go` (`ShouldCallHook`, `Dispatch`)
- Mutating and validating plugins and dispatchers: `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/{mutating,validating}/`
- Namespace matching, including the special case for `namespaces` requests: `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/predicates/namespace/matcher.go`
- Config informers: `staging/src/k8s.io/apiserver/pkg/admission/configuration/`
- Webhook HTTP client, TLS and service resolution: `staging/src/k8s.io/apiserver/pkg/util/webhook/client.go`
- Ordered plugin chain and default on/off sets: `pkg/kubeapiserver/options/plugins.go`
- Feature gate definitions: `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`, `pkg/features/kube_features.go`
- REST registration of admissionregistration kinds: `pkg/registry/admissionregistration/rest/storage_apiserver.go`
- Audit annotations: `staging/src/k8s.io/apiserver/pkg/audit/context.go` (`AddAuditAnnotation`)
- Admission metrics: `staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics.go`

---

## R-1: Coverage semantics and the team label

**Decision**: A configuration in namespace `N` with a webhook of `scope: Namespace` covers requests in `N`. A webhook of `scope: Team` covers requests in `N`, plus every namespace `M` (not excluded) whose value for the team label key equals `N`'s value for that key. The key defaults to `team` and is set by the API server flag in R-13.

If `N` has no team label, a `Team` webhook covers only `N` and its status reports that no team label is set (edge case in spec). The matching is by exact string equality of the label value. Lists of values are out of scope (A-2).

**Rationale**: This is the literal reading of FR-007 and FR-008, and it keeps the trust model simple (A-8).

**Alternatives considered**: Selecting namespaces with a label selector written into the configuration. Rejected because the spec removes namespace selectors (FR-002, FR-006) so that team coverage cannot be widened by a team admin.

---

## R-2: Serving the kinds when the gate is off

**Decision**: Register the REST storage for both kinds unconditionally, the way `ValidatingWebhookConfiguration` is served. The feature gate `NamespacedAdmissionWebhooks` controls only the two admission plugins. With the gate off, stored configurations are kept and never called (FR-040, FR-041).

This departs from the `MutatingAdmissionPolicy` pattern, where storage is gated. The reason is namespace deletion. The namespace controller deletes namespaced resources it finds through discovery. If the kinds are not served, configurations stored in a namespace survive that namespace's deletion in etcd. When the namespace is recreated they return, and they can carry a guardrail that the platform did not intend to apply.

**Rationale**: Keeps namespace cleanup correct regardless of gate state. FR-041 already expects stored configurations to remain.

**Alternatives considered**: Gate the storage like `MutatingAdmissionPolicy`. Rejected because of the orphan problem above. Gating the kinds and handling namespace cleanup separately would add a controller change with no benefit for alpha.

**Flag for review**: This is a deliberate deviation from the existing pattern. Reviewers should confirm it before implementation.

---

## R-3: Coverage index

**Decision**: Keep an in-memory coverage index in the `namespaced` package, updated from two informers:

- Namespaces: index by team label value (using the configured key).
- Namespaced configurations: index by namespace, and keep a set of team-scoped webhook entries per namespace.

For a request in namespace `N`, the webhook list is built from:

1. Configurations in `N`, checked for `Namespace` and `Team` scope.
2. Team-scoped configurations whose namespace `M` has the same team label value as `N` and is not excluded.

A request whose namespace has no own configuration and no team-scoped configuration for its team returns the empty list without further work. This keeps SC-002 achievable.

The index is updated from informer events, so a relabel or a namespace create takes effect as soon as the informer delivers it. The spec's FR-012 expects coverage to change "without any edit to the configuration", and this is how it is met.

**Rationale**: The cluster-level webhook manager already builds per-request lists from informers (`configuration/validating_webhook_manager.go`). The index adds only the mapping from team value to namespace set. Scanning every configuration and namespace per request would grow with cluster size.

**Alternatives considered**:
- Scan all namespaced configurations on each request. Simple, but O(configurations) per request, which breaks the SC-002 budget in large clusters.
- Store a coverage list on each configuration and update it from a namespace controller. Rejected: it adds a writer that races with the admission path and changes stored state on every namespace event.

**Verify**: The informer lister must allow a custom indexer (`AddIndexers`) on the namespace informer before start. The kube-apiserver shares this informer, so the index must be added without breaking other users.

**Spike result (T002)**: `AddIndexers` was not used. The shared namespace informer must take indexers before it starts, and other admission plugins read the same informer. The coverage index is fed from informer event handlers instead (`staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/informers.go`), which work after start and leave the shared informer unchanged. This replaces the indexer step in T025.

---

## R-4: Plugin placement in the ordered chain

**Decision**: In `AllOrderedPlugins` (`pkg/kubeapiserver/options/plugins.go`):

- Mutating block: `MutatingAdmissionPolicy`, `MutatingAdmissionWebhook`, **`NamespacedMutatingAdmissionWebhook`**, `ValidatingAdmissionPolicy`, `AuthorizationConditionsEnforcer`, `ValidatingAdmissionWebhook`, **`NamespacedValidatingAdmissionWebhook`**, `ResourceQuota`, `AlwaysDeny`.

The namespaced mutating plugin comes after both cluster-level mutation plugins, so team mutations apply to the platform output (FR-021). The namespaced validating plugin comes after the cluster-level validating webhook, and it sees the final object (FR-023). Neither changes the relative order of any existing plugin.

Both plugins are listed in `DefaultOffAdmissionPlugins` in the same style as the other gated plugins, and they are enabled only when the gate is on.

**Rationale**: The admission chain runs all mutating plugins before validating ones, so placing the namespaced mutating plugin after `MutatingAdmissionWebhook` gives FR-021. Keeping existing plugins in their relative order keeps FR-024 and FR-031 true.

**Alternatives considered**: Running namespaced webhooks from inside the cluster-level plugin. Rejected because it would couple two code paths, and the reinvocation logic would have to be reworked for both.

**Verify**: Reinvocation (FR-022). The mutating dispatcher reinvokes earlier webhooks through `reinvocationcontext.go` when a later mutator changes the object. The namespaced mutating plugin must use the same reinvocation context so `IfNeeded` works across both kinds. A spike must show that a namespaced webhook is re-run after a later cluster-level mutation.

**Spike result (T004)**: The cluster-level reinvocation state is kept in a context value in the mutating package (`webhookReinvokeContext`). The namespaced mutating plugin reuses that context type under its own key (`NamespacedMutatingAdmissionWebhook`), so the two plugins do not share state. Verified by reading the dispatcher; no test yet re-runs a namespaced webhook after a later cluster-level mutation (T048).

---

## R-5: Credential reference and shared Secrets

**Decision**:

- A credential reference names a Secret, a key and an optional namespace (default: the configuration's namespace), as FR-015 requires.
- A Secret in another namespace is usable only if it carries the annotation `admission.k8s.io/shareable: "true"`. The key name follows the `admission.k8s.io/paused-until` naming used by the spec.
- The check runs at configuration create and update in the REST layer, which has a Secret getter injected at storage build time. It returns an error naming the Secret and the marker (FR-016). The check runs again at call time and fails closed if the marker is gone.
- The value is read by the API server's own client with a `GET`, not through a cluster-wide Secret informer. It is cached per (namespace, name, key) for 5 minutes (FR-020). Concurrent reads for the same key share one request.
- The value is set as `Authorization: Bearer <value>` on the outgoing call only. It is never written into a status, event, audit annotation, log line or error (FR-017, FR-026). Error text is built from the failure, not from the request headers.

**Rationale**: A `GET` with a short TTL needs no cache of every Secret in the cluster and no watch on Secrets, which would widen what the apiserver holds in memory. It also honors the spec's 5-minute bound. The owner-marker is the cheapest opt-in that the spec's A-7 asks for.

**Alternatives considered**:
- A cluster-wide Secret informer. Rejected: it caches every Secret in memory.
- Letting the caller's permission decide (the PRD wording). Rejected by A-7.
- Putting the marker in a label. Equally valid. Chosen annotation because nothing needs to select on it.

**Verify**: The API server's client identity can `get` Secrets in any namespace (this is a new permission for the apiserver's own identity; document it in the kube-apiserver RBAC bootstrap if needed). Confirm which client `SetExternalKubeClientSet` provides in `pkg/kubeapiserver/admission/initializer.go`.

**Spike result (T005)**: The plugins read Secrets through the client that `SetExternalKubeClientSet` provides, which is the kube-apiserver's own clientset, so the read is not limited by the requester's RBAC. Whether that identity holds `get` on `secrets` cluster-wide was not confirmed against a running RBAC configuration; the smoke run used `--authorization-mode=AlwaysAllow`. No new RBAC rule was added for the apiserver identity.

---

## R-6: Outgoing call, TLS, service resolution and redirects

**Decision**:

- TLS, CA bundle, and service resolution reuse `ClientManager.hookClientConfig` (`staging/src/k8s.io/apiserver/pkg/util/webhook/client.go`). This satisfies FR-019 with the same endpoints and trust as cluster-level webhooks.
- The namespaced call uses a dedicated `http.Client` built from that config. Its redirect policy is custom: up to 3 hops, and the next host must equal the host of the configured URL or service. Any other host fails the call with an error that names the old and new host and says the token was not sent (FR-018).
- Go's default redirect policy strips `Authorization` only on cross-domain redirects. It does not fail the call, so it cannot be used as-is.

**Rationale**: The cluster-level path exposes no redirect control (`rest.UnversionedRESTClientFor`), and the spec requires a failure, not a silent strip.

**Alternatives considered**: Following redirects manually with a transport that returns 3xx responses. Kept as the fallback if `CheckRedirect` cannot be set on the transport produced by `hookClientConfig`.

**Verify**: Build the `http.Client` from the transport that `hookClientConfig` produces, and confirm `CheckRedirect` is reachable. Add a unit test for: same-host redirect (allowed), cross-host redirect (rejected), and a fourth hop (rejected).

**Spike result (T003)**: `ClientManager.HookClient(cc)` returns a `rest.RESTClient` whose exported `Client` has the transport. `redirect.go` builds a separate `http.Client` on that transport with a `CheckRedirect` that allows three redirects to the same host. Verified by reading; the redirect unit test (T054) is not written yet.

---

## R-7: Pause annotation

**Decision**:

- The annotation `admission.k8s.io/paused-until` holds an RFC 3339 time.
- It is validated at create and update. It must parse, be in the future, and be no later than `now + 30m`, using the API server clock. The error states the maximum (FR-029).
- At call time, if the API server's clock is before the pause time, the namespaced webhooks of that configuration are skipped for the covered namespaces. Nothing else is skipped (FR-030, FR-031, A-5).
- Setting or clearing the annotation is an update, so the existing request audit event records the requesting user (FR-032).
- The gauge `apiserver_admission_namespaced_webhook_paused` is set from informer events and refreshed on a periodic resync, so it drops to 0 without a further write.

**Rationale**: Validation at write time keeps the bound a property of the stored object. Call-time evaluation avoids a background timer per configuration.

**Alternatives considered**:
- A pause field in `spec`. Rejected: the spec defines an annotation, and it is not part of the webhook contract.
- Letting a pause skip cluster-level webhooks. Rejected by A-5.

**Note**: A team admin can set a new pause after the old one ends, up to 30 minutes each time. The spec allows this, and it is called out in the review.

---

## R-8: Status and events

**Decision**:

- The `status` subresource holds: `coveredNamespaces` (an integer, A-3), `lastCallTime`, `lastError` (text in the FR-025 / FR-026 form, length-capped), and `teamLabelMissing` (a boolean for the edge case).
- Status writes are throttled. A write happens when the error text changes, or when at least 60 seconds have passed since the last write. This keeps a failing webhook from turning into a write per request.
- Events use `k8s.io/client-go/tools/record` with reasons `WebhookCallFailed` and `WebhookTimeout` on the configuration (FR-028). The recorder's correlator provides the spam filtering.

**Rationale**: Status writes come from the API server's identity and would otherwise dominate write load under failure.

**Alternatives considered**: Writing status on every call. Rejected for the load reason above.

---

## R-9: Audit annotation

**Decision**: Each namespaced call adds one annotation through `audit.AddAuditAnnotation` with key `<namespace>/<configuration>/<webhook>` and value `allowed=<bool>;mutated=<bool>`. The patch is never included (FR-037, A-13). The user in the audit event remains the requester (FR-038).

**Open point**: Under reinvocation the same webhook can run twice for one request. The annotation key is then written twice and the last call wins. FR-037 says "exactly one per call", which the spec key cannot satisfy for reinvocation. The options are to suffix the key with the reinvocation pass (for example `…/reinvoke-1`) or to keep one annotation with the last result. This plan takes the first option, since it keeps every call visible. The spec key form is preserved for the first pass. **Flag for review**.

**Verify**: Audit annotation length and count limits (`audit.AddAuditAnnotation` and the policy's annotation handling).

**Spike result (T007)**: `audit.AddAuditAnnotation` returns nothing and is a no-op when auditing is off. It enforces no length or count limit. A second value for an existing key is dropped with a warning, which is why reinvocations use the `/reinvoke-<n>` suffix. Values are short (`allowed=<bool>;mutated=<bool>`).

---

## R-10: Metrics

**Decision**: Add to `staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics.go`:

- Histogram `apiserver_admission_namespaced_webhook_duration_seconds` with labels `namespace`, `configuration`, `webhook`, `type` (`validating`/`mutating`), `rejected`.
- Counter `apiserver_admission_namespaced_webhook_rejections_total` with labels `namespace`, `configuration`, `reason`.
- Gauge `apiserver_admission_namespaced_webhook_paused` with labels `namespace`, `configuration`.

**Rationale**: The labels are those FR-039 names.

**Risk**: The `namespace` label grows with the number of covered namespaces, so the series count grows with configurations times webhooks times namespaces. This is what FR-039 asks for. It is flagged for the metrics owners, who may want a cap or a review of cardinality before beta.

---

## R-11: Namespace requests

**Decision**: A create or update of a `Namespace` object is a request in that namespace (FR-010). Its team label comes from the incoming object, not from the cache, because the namespace does not exist in the cache yet. The matcher already handles this for the `namespaces` resource (`predicates/namespace/matcher.go`, around line 78). The coverage index in R-3 must use the same source for that request.

**Rationale**: A namespace being created or relabeled is covered on the request that creates or relabels it. Reading labels from the cache would miss the new label.

**Verify**: A test in which a team admin's namespace-create request is checked against a team configuration whose label value matches the new namespace's label. Also confirm that `attr.GetNamespace()` equals the object name for `Namespace` requests.

**Spike result (T007)**: For `namespaces` requests `attr.GetNamespace()` is empty for a cluster-scoped Namespace, so it does not equal the object name. Both namespaced plugins take the coverage namespace from the request name (`coverageNamespace`), and the team from the incoming object's label (`requestTeam`). A test for a team admin creating a namespace is not written yet (T023 area).

---

## R-12: Per-namespace configuration limit

**Decision**: The limit (FR-005, default 10) is checked at create in the REST strategy, counting configurations in the namespace from the informer cache. The check is best-effort: two concurrent creates can both pass and exceed the limit by one or two. This is documented as a known limit.

**Rationale**: An authoritative count needs a list from etcd on every create, which is slow, and it still does not serialize concurrent creates. The limit is a sanity bound, not a security boundary.

**Alternatives considered**: An etcd list with a resource version check on create. Rejected for the cost and the race it leaves.

---

## R-13: Configuration flags

**Decision**: Three kube-apiserver flags in `pkg/kubeapiserver/options/admission.go` (FR-043). The names are proposed and are revisited with the alpha review:

- `--namespaced-admission-team-label-key` (default `team`)
- `--namespaced-admission-excluded-namespaces` (default `kube-system,kube-public,kube-node-lease`)
- `--namespaced-admission-max-configs-per-namespace` (default `10`)

Excluded namespaces are never covered (FR-011), and a configuration in an excluded namespace is rejected at create (A-11).

**Rationale**: These are the operator-configurable values the spec names. They are read once at startup, and the team label key is an API server setting, not a per-configuration one.

---

## R-14: Printing and short names

**Decision**: Printer columns for both kinds go in `pkg/printers/internalversion/printers.go`, next to the existing webhook configuration printers. They show the covered namespace count, the last error and whether the configuration is paused (FR-044). Short names `nvwc` and `nmwc` are declared on the REST storage, the same way existing kinds declare theirs (A-1).

**Verify**: The exact short-name mechanism. The grep for `ShortNames() []string` found the pattern in `pkg/registry/apps/*/storage/storage.go`. Confirm that the admissionregistration storage uses the same mechanism, and that kubectl picks it up from discovery.

**Spike result (T006)**: Short names come from a `ShortNames()` method on the REST storage, as in `pkg/registry/apps/statefulset/storage/storage.go`. The smoke run listed `nvwc` and `nmwc` in `/apis/admissionregistration.k8s.io/v1alpha1` discovery. `kubectl` itself was not run.

---

## R-15: Cross-namespace visibility of covering configurations (FR-034)

**Problem**: FR-034 requires that the admin and view roles of a team namespace `M` can see the configurations that cover `M`, including those stored in another namespace `N`. A RoleBinding only grants access to objects in its own namespace, and cluster-wide read of configurations would expose other teams' endpoints and credential names. Neither option matches the spec.

**Decision**: Serve a read-only, derived view as a custom endpoint, `GET /apis/admissionregistration.k8s.io/v1alpha1/namespaces/{M}/namespacedwebhookcoverage`. It is not a subresource of the core `namespaces` resource, because the route has to sit under the admissionregistration group. The response lists the covering configurations as: namespace, name, scope, webhook names, and the status fields from R-8. It omits `spec`, endpoint URLs, and credential references. The handler authorizes the request as a `get` on that subresource in namespace `M`, so the admin and view roles of `M` get it through the usual RoleBinding. Credential values are never returned (FR-017).

**Rationale**: It satisfies FR-034 without widening read access to other teams' specs, and it uses the authorization model namespaces already have.

**Alternatives considered**:
- Cluster-wide read on the configuration kinds. Rejected: exposes other teams' endpoints and credential names.
- Putting coverage in the status of each covered namespace. Rejected: requires a change to the core `Namespace` object.

**Flag for review**: This is the largest API addition beyond the kinds themselves. It is a new subresource on a namespace-scoped path, and it needs its own contract and tests. It was not in the PRD. Review before the enhancement proposal is filed.

---

## Unresolved items handed to the user

None of the spec's `NEEDS CLARIFICATION` markers remain (the checklist confirms this). The following items are decisions for review, not blockers:

1. R-2: storage served with the gate off (deviation from the `MutatingAdmissionPolicy` pattern).
2. R-9: audit key under reinvocation.
3. R-12: best-effort per-namespace limit.
4. R-13: proposed flag names.
5. Constitution: `.specify/memory/constitution.md` is still the unfilled template.
