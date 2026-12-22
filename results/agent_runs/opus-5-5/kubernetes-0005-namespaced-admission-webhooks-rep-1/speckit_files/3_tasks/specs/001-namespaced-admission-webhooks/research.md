# Phase 0 Research: Namespaced Admission Webhooks

**Feature**: `001-namespaced-admission-webhooks` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions, so every open point below was decided here. Each entry is
Decision / Rationale / Alternatives considered. Paths are repository-relative.

---

## R1. Where the runtime lives: two new admission plugins vs. extending the existing webhook plugins

**Decision**: Add two new admission plugins in the generic apiserver,
`NamespacedMutatingAdmissionWebhook` and `NamespacedValidatingAdmissionWebhook`, in a new package tree
`staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/{generic,mutating,validating,...}`.
They reuse (not fork) the existing pieces: `webhook.WebhookAccessor`, `predicates/{rules,object}`,
`matchconditions`, `request` (AdmissionReview construction), `util/webhook.ClientManager`, and the
mutating dispatcher's patch-application helpers. Registered in
`pkg/kubeapiserver/options/plugins.go` with order:

```
... MutatingAdmissionPolicy, MutatingAdmissionWebhook, NamespacedMutatingAdmissionWebhook,
    ValidatingAdmissionPolicy, AuthorizationConditionsEnforcer, ValidatingAdmissionWebhook,
    NamespacedValidatingAdmissionWebhook, ResourceQuota, AlwaysDeny
```

Both are added to the default-on set in `DefaultOffAdmissionPlugins()` and no-op unless the
`NamespacedAdmissionWebhooks` gate is enabled (same pattern as `ValidatingAdmissionPolicy`).

**Rationale**:
- FR-020 (all cluster mutation before namespaced mutation) falls out of plugin ordering for free.
- FR-020 reinvocation: `admission.reinvoker` re-runs the whole mutating chain once when
  `ShouldReinvoke()`; the cluster plugin's dispatcher already compares its last output against the
  current object (`IsOutputChangedSinceLastWebhookInvocation`) and reinvokes `IfNeeded` webhooks. A
  separate plugin with its own reinvocation-context key (its own `PluginName`) therefore gets
  cross-set reinvocation semantics identical to "between cluster-level webhooks today" with no change
  to the cluster plugin.
- FR-021: validation plugins are AND-ed by the chain; a namespaced plugin cannot change a cluster
  decision because it runs as a separate plugin after them and can only add rejections.
- Keeps the cluster-level hot path untouched (SC-007, review risk).

**Alternatives considered**:
- *Extra `Source` merged into the existing `generic.Webhook` (like the static-manifest composite
  source)*: would interleave namespaced hooks into the cluster dispatcher, share the cluster
  `ClientManager` (with kubeconfig credentials — see R6), and make ordering/cap/pause logic leak into
  shared code. Rejected.
- *Out-of-tree aggregator / dispatcher webhook*: does not satisfy FR-010 (`system:masters`) or
  FR-019 (same network path), and needs cluster-admin install. Rejected.

## R2. API shape and version

**Decision**: New kinds `NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`
(+`List`) in `admissionregistration.k8s.io/v1alpha1`, namespaced, with `status` subresource, short names
`nvwc` / `nmwc`, categories `api-extensions`. Prerelease tags
`+k8s:prerelease-lifecycle-gen:introduced=1.39`. New webhook item types
(`NamespacedValidatingWebhook`, `NamespacedMutatingWebhook`, `NamespacedWebhookClientConfig`,
`SecretKeyReference`, `WebhookScope`, status types) are defined in v1alpha1; rule/enum types alias the
v1 ones (`RuleWithOperations`, `FailurePolicyType`, `SideEffectClass`, `ReinvocationPolicyType`,
`MatchCondition`, `ServiceReference`) as v1alpha1 already does for `Rule`/`ScopeType`. Full contract:
[contracts/api-types.md](./contracts/api-types.md).

- No `namespaceSelector` field (FR-002: rejected — absent from the schema; a client sending it on a
  strict-decoding write gets an unknown-field error, on non-strict writes it is dropped with a
  warning, which is the standard Kubernetes behaviour for unknown fields).
- No `matchPolicy` field: fixed to `Equivalent` internally, matching the v1 default. FR-002 does not
  list it and offering `Exact` adds a knob without a use case.
- `failurePolicy` defaults to `Fail`, `timeoutSeconds` to 10 (range 1–30), `sideEffects` is
  required (same as v1), `admissionReviewVersions` must contain `v1` (FR-018 requires a v1 review),
  `reinvocationPolicy` defaults to `Never`, `scope` defaults to `Namespace`.

**Rationale**: Alpha in a group that already serves v1alpha1 (`MutatingAdmissionPolicy`). Separate item
types are required because the field set differs (no `namespaceSelector`, plus `scope`,
`authSecretRef`). Aliasing shared enums keeps conversion trivial and the behaviour identical.

**Alternatives considered**: reuse `v1.ValidatingWebhook` with extra fields (would carry
`namespaceSelector` and need runtime rejection — confusing schema); a single kind with a `type` field
(breaks parity with cluster kinds and RBAC granularity). Rejected.

## R3. Recording the authorized team value (FR-009, Edge "team label changes")

**Decision**: `status.recordedTeam` (string). It is written **only** by the main-resource strategy:
on create/update, if any webhook has `scope: Team`, the strategy reads the config namespace's team
label, runs the team-scope authorization check (R4), and sets `status.recordedTeam` to that value; if no
webhook has `scope: Team`, it is cleared. The status-subresource strategy always copies
`recordedTeam` from the old object, so the status writer (R10) cannot change it. All other status
fields follow the normal rule (main-resource writes preserve old status).

**Rationale**: The value must be server-set, tamper-proof, and survive label changes on the namespace
("coverage uses the team value authorized when the config was last written"). Status is where
server-owned data goes; pinning one field to the main-resource path is a small, testable strategy rule.

**Alternatives considered**: a spec field set by the user and verified (user could set a stale value
on a later write without re-authorization unless we re-verify anyway — no benefit); an annotation
(mutable by anyone with `patch`). Rejected.

## R4. Team-scope grant (FR-009, FR-030)

**Decision**: A cluster-scoped authorization check made by the registry strategy with the request user:

```
verb: register   apiGroup: admissionregistration.k8s.io   resource: webhookteams
resourceName: <team value>   namespace: ""   (cluster-scoped)
```

Granted by the platform with a ClusterRole + ClusterRoleBinding, e.g.
`rules: [{apiGroups: [admissionregistration.k8s.io], resources: [webhookteams], verbs: [register], resourceNames: [checkout]}]`.
`webhookteams` is a virtual authorization resource (no storage), the same pattern as
`certificates.k8s.io/signers` with verb `sign`/`approve`. Checked on create, and on update when the set
of `Team` webhooks goes from empty to non-empty or when the config namespace's current team label
differs from `status.recordedTeam` (a re-record). No built-in namespaced role grants it; because it is
cluster-scoped, a RoleBinding cannot grant it at all. Rejection message:
`user "alice" cannot register team-scoped webhooks for team "checkout": requires verb "register" on resource "webhookteams" (group "admissionregistration.k8s.io") with resourceName "checkout" at cluster scope`.
`rbacregistry.EscalationAllowed(ctx)` (superuser) short-circuits, as in the VAP binding strategy.

**Rationale**: Uses the authorizer the strategy already receives (`RESTStorageProvider.Authorizer`);
per-team granularity via `resourceNames`; follows an established Kubernetes pattern.

**Alternatives considered**: label on the namespace set by platform (team admins can relabel via
self-service — the very hole the spec closes); a new `Team` API object (more API surface for alpha).

## R5. Secret reference authorization and retrieval (FR-014–FR-016)

**Decision**:
- *Write time*: strategy checks `get` on `secrets` `<ns>/<name>` (core group) for the request user when
  any `authSecretRef` is new or changed vs. the old object (VAP-binding `authorizeUpdate` pattern).
  Message: `user "alice" cannot reference Secret "kube-system/foo" in webhook "w1": requires "get" permission on secrets in namespace "kube-system"`.
- *Call time*: a `SecretTokenCache` in the plugin reads Secrets via the loopback client with a
  per-key TTL of 60s (lazy refresh, singleflight per key), never via a cluster-wide Secret informer.
  Missing Secret or key → call failure (`failurePolicy` applies) naming `<ns>/<name>` and `key`.
- Token injected per request as `Authorization: Bearer …` on the outgoing `rest.Request`, never
  placed in `rest.Config`, client-cache keys, errors, logs, events, metrics or audit.

**Rationale**: 60s TTL is well inside the 5-minute requirement and bounds Secret GET volume to
(#referenced secrets × #apiservers)/min. Watching all Secrets would cost memory proportional to every
Secret in the cluster.

**Alternatives considered**: informer on Secrets (memory/cost); filtered informer per referenced
Secret (complex lifecycle churn); reading on every call (load).

## R6. HTTP client: credentials, network path, redirects, destination denylist (FR-005, FR-017, FR-019)

**Decision**: The namespaced plugins own a **separate** `webhookutil.ClientManager` whose
`AuthenticationInfoResolver` returns an empty `rest.Config` (no kubeconfig credentials), but which is
wrapped by the **same** `AuthenticationInfoResolverWrapper` the cluster plugins get (egress selector
dialer, tracing) and uses the same `ServiceResolver`. Added transport behaviour (in a new
`util/webhook` helper, opt-in so cluster webhooks are unaffected):

1. **No redirects**: a `RoundTripper` wrapper converts any 3xx response into a typed
   `ErrRedirectNotFollowed{StatusCode, Location}` so the `http.Client` never follows it.
2. **Destination guard**: a `Dial` wrapper resolves the host itself, rejects if *any* resolved IP is
   loopback, link-local (unicast/multicast), unspecified, one of the API server's own addresses
   (advertise address, bind address, `kubernetes` Service ClusterIP), or inside operator-denied CIDRs;
   otherwise it dials the checked IP literal through the delegate dialer (so DNS rebinding between
   check and dial is impossible and the egress selector still applies). TLS `ServerName` stays the
   original host. For `service` references, the endpoint IP returned by the `ServiceResolver` is
   checked the same way.
3. **Write-time literal check**: validation rejects `url` hosts that are IP literals in the denied set
   or `localhost`.

**Rationale**: The cluster `ClientManager` resolves credentials from the admission kubeconfig per
host (including `*` wildcards); sharing it would let a team point a URL at a host and receive the
platform's credentials. Redirect and denylist logic must live below `http.Client`, hence transport and
dialer wrappers.

**Alternatives considered**: reuse cluster `ClientManager` (credential leak); `http.Client.CheckRedirect`
(not reachable through `rest.Config`); denylist only at write time (DNS can change).

## R7. Coverage index and the hot path (FR-007–FR-013, SC-005, SC-007)

**Decision**: A `CoverageIndex` built from informers on both namespaced kinds plus the shared
Namespace informer:
- `byNamespace map[string][]*configEntry` — `Namespace`-scope webhooks keyed by config namespace.
- `byTeam map[string][]*configEntry` — `Team`-scope webhooks keyed by `status.recordedTeam`, only while
  the config namespace's current team label equals `recordedTeam` and the config namespace is not
  excluded; otherwise the entry is demoted to `byNamespace` and flagged `TeamLabelMismatch`.
- Immutable snapshot swapped atomically on informer events (copy-on-write), so the request path does
  two map lookups and no locking.

Per request: if the request is on a cluster-scoped resource other than `namespaces`, a webhook config
kind (cluster or namespaced, R11), Namespace DELETE, or in an excluded namespace → return immediately.
Otherwise team label(s): from `attr.Object` for Namespace CREATE; union of `attr.Object` and
`attr.OldObject` for Namespace UPDATE (FR-011); else namespace lister with the existing
`namespace.Matcher` live-GET fallback on NotFound (no fail-open on cache lag — edge case). If the
snapshot is empty, skip the label lookup entirely (SC-007 fast path).

**Rationale**: Namespaces with no namespaced configs pay one atomic load + an empty-map check.

**Alternatives considered**: translate team scope into a synthesized `namespaceSelector` and reuse the
cluster matcher (doesn't do old∪new labels; per-webhook selector evaluation is O(webhooks)).

## R8. Per-request cap (FR-033) and per-team / per-namespace limits (FR-006)

**Decision**:
- *Per request*: both plugins compute the same deterministic ordering from the snapshot: all
  applicable **mutating** configs sorted by `<namespace>/<name>`, then all applicable **validating**
  configs sorted the same way. Walk the list counting webhooks whose `rules` match the request
  (cheap; `matchConditions`/`objectSelector` are not evaluated for counting). A config whose count
  would push the total over 20 is skipped whole, and later configs are still considered (a smaller
  one may fit). Skips produce one `warning.AddWarning` per skipped config and a status condition (R10).
  Because the ordering is a pure function of the snapshot and the request, the two plugins agree
  without shared state. Reinvocations are not re-counted.
- *Per namespace*: max configs (default 10, both kinds combined) and per-team max 10 configs with any
  `Team` webhook are enforced at create time in the strategy via a loopback-client list.
  Concurrent creates can race past the limit by a small amount; accepted for alpha (documented), the
  per-request cap is the hard runtime bound.

**Alternatives considered**: ResourceQuota object-count (per-kind, not across kinds, and not
per team); hard atomic counting (needs a new storage primitive).

## R9. Pause (FR-023)

**Decision**: Annotation `admission.k8s.io/paused-until` (RFC 3339). Strategy validation applies only
when the annotation is added or its value changes: must parse, must be `> now` and `<= now + 30m`
(small clock-skew allowance of 5s on the upper bound). Message:
`annotation admission.k8s.io/paused-until: must be an RFC 3339 time no more than 30 minutes in the future (got "…")`.
Unchanged stale values do not block unrelated edits. Removing the annotation is always allowed. The
plugin treats a config as paused while `now < pausedUntil`; the snapshot keeps the parsed time, so
expiry needs no event (scenario 5). SC-004's 10 s: pause takes effect as soon as the informer
delivers the update — normally sub-second; integration test asserts ≤10 s.

Pause writes are never intercepted by namespaced webhooks (R11). `kubectl admission pause` is a thin
client wrapper that issues a JSON merge patch of the annotation (R13).

## R10. Status, events, metrics, audit (FR-024–FR-028)

**Decision**:
- **Status writer** inside the plugins (per API server): records per config `lastCallTime`,
  `lastError {webhook, class, httpStatus, time}`, `coveredNamespaces`, and conditions; coalesces in
  memory and flushes at most once per 10 s per config via a status-subresource merge patch with the
  loopback client. With multiple API servers the last writer wins; values are "latest observed",
  which is all FR-025 asks. `coveredNamespaces` is recomputed by the index on namespace/config events.
  Condition type `Ready` (True/False) with reasons `TeamLabelMismatch`, `ConfigNamespaceExcluded`,
  `SkippedByRequestLimit`, `Paused`, `FeatureDisabled`; the message names affected webhooks.
- **Failure classes** (`lastError.class`, metric `reason`, error text): `Rejected`, `HTTPError`,
  `Redirect`, `Timeout`, `ConnectionError`, `TLSError`, `MalformedResponse`, `CredentialUnavailable`,
  `DestinationDenied`, `PatchForbidden`.
- **Events**: event recorder on the loopback client, `involvedObject` = the config. `WebhookTimeout`
  for timeouts, `WebhookCallFailed` for other failures; emitted when a webhook fails ≥3 times within
  60 s, then at most once per 60 s per webhook per API server.
- **Metrics** (ALPHA, in `staging/src/k8s.io/apiserver/pkg/admission/metrics`):
  `apiserver_admission_namespaced_webhook_admission_duration_seconds{namespace,config,webhook,type,rejected}` (histogram),
  `apiserver_admission_namespaced_webhook_rejection_count{namespace,config,reason}` (counter),
  `apiserver_admission_namespaced_webhook_paused{namespace,config}` (gauge).
  Cardinality is bounded by max configs × namespaces × 10 webhooks; series are deleted when a config
  is deleted.
- **Audit**: one annotation per call
  `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>` =
  `{"allowed":bool,"mutated":bool}` at Metadata level. Patches use the existing mutating annotator
  logic with namespaced key prefixes `mutation.namespaced-webhook.admission.k8s.io/round_<r>_index_<i>`
  (Metadata) and `patch.namespaced-webhook.admission.k8s.io/round_<r>_index_<i>` (Request level) —
  same levels as cluster patches, distinct prefix so indices never collide with cluster webhook keys
  in the same request.

**Alternatives considered**: a kube-controller-manager status controller (it cannot see call
outcomes, which only exist in the API server); per-call status writes (write amplification).

## R11. Exemptions

**Decision**: Namespaced plugins never intercept: all `admissionregistration.k8s.io` webhook-config
and policy kinds (the existing `rules.IsExemptAdmissionConfigurationResource` list plus the two new
kinds), Namespace DELETE, cluster-scoped resources other than `namespaces`, `namespaces` subresources
other than none (e.g. `namespaces/status`, `namespaces/finalize` are excluded), excluded namespaces,
and the virtual-resource exclusion list (`WantsExcludedAdmissionResources`).
Cluster-level webhooks are **not** exempted from intercepting the two new kinds — the platform may
police team configs with its own webhooks/policies (G2); cluster-level outages remain the platform's
(spec Assumptions).

## R12. Operator configuration (FR-032)

**Decision**: kube-apiserver flags, bound in a new `pkg/kubeapiserver/options/namespacedwebhooks.go`
and validated in the existing options `Validate()`:

| Flag | Default |
|---|---|
| `--namespaced-admission-webhook-team-label` | `team` |
| `--namespaced-admission-webhook-excluded-namespaces` | `kube-system,kube-public,kube-node-lease` |
| `--namespaced-admission-webhook-max-configs-per-namespace` | `10` |
| `--namespaced-admission-webhook-denied-cidrs` | empty (loopback/link-local/self always denied) |

The settings struct lives in staging
(`k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/config`) so the plugins (staging) and the
registry (`pkg/registry`) share one type; it reaches the plugins through a new
`WantsNamespacedWebhookSettings` initializer in `pkg/kubeapiserver/admission/initializer.go`, and
the registry through `RESTStorageProvider`.

**Alternatives considered**: a plugin config kind in the `AdmissionConfiguration` file — the registry
(write-time limits, team label, excluded namespaces) needs the same values and has no access to the
admission config; reading it twice invites drift.

## R13. kubectl (FR-029)

**Decision**:
- `kubectl create namespacedvalidatingwebhookconfiguration|nvwc NAME` and
  `kubectl create namespacedmutatingwebhookconfiguration|nmwc NAME` in
  `staging/src/k8s.io/kubectl/pkg/cmd/create/`, creating one webhook per invocation from flags.
- New command group `staging/src/k8s.io/kubectl/pkg/cmd/admission/` with `pause` (`--for` duration ≤30m,
  `--type=validating|mutating` required only when both kinds share the name). Registered in
  `cmd.go` under "Advanced Commands". Clearing a pause is `kubectl annotate … admission.k8s.io/paused-until-`
  (documented in `pause --help`); no `resume` verb in alpha.
- Describers in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`; table printers in
  `pkg/printers/internalversion/printers.go`.
Full contract: [contracts/kubectl.md](./contracts/kubectl.md).

## R14. Feature gate and storage enablement (FR-031)

**Decision**: `NamespacedAdmissionWebhooks` defined in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`
(alpha 1.39, default false) and re-listed in `pkg/features/kube_features.go` via `genericfeatures`;
`test/compatibility_lifecycle/reference/versioned_feature_list.yaml` updated. REST storage for the
two kinds is registered in `v1alpha1Storage` when the resources are enabled through `--runtime-config`
(alpha API off by default), **independent of the gate**, so stored configs remain readable/editable
when the gate is turned off (spec edge case). The plugins check the gate and do nothing when off;
the status writer sets condition `Ready=False, reason=FeatureDisabled` once.

## R15. Namespace object mutation limits (FR-022)

**Decision**: In the namespaced mutating dispatcher, for `namespaces` CREATE/UPDATE, after applying a
webhook's patch compare pre/post objects: the only allowed differences are in `metadata.labels` and
`metadata.annotations`, and any added/changed/removed key that equals the configured team label or
whose prefix domain is `kubernetes.io`, `k8s.io` or a subdomain of either is forbidden. Violation →
discard the patch, treat as call failure class `PatchForbidden` with message naming the key/field, then
apply `failurePolicy`.

## R16. Error formats (FR-024)

**Decision**: New helpers in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/errors`:
- Rejection: `<ns>/<config>/<webhook>: <message>` (code from webhook, clamped ≥400 like `ToStatusErr`).
- Failure: `<ns>/<config>/<webhook>: failed calling webhook: <class>: HTTP <code>: <first 1 KiB of body>`
  or `…: <class>: <error text>` for connection/TLS/timeout. Redirect: `…: Redirect: HTTP 302 to "<Location>"`.
  Body bytes are truncated at 1024 bytes (UTF-8 safe) and control characters escaped.
  The dispatcher reads the raw response (`rest.Result.Raw()`, `StatusCode()`) rather than relying on
  client-go's generic error formatting so the excerpt is exact.

## R17. Testing strategy

**Decision**: Unit tests next to each new package (index, cap ordering, pause parsing, error format,
redirect/denylist transport, Namespace patch guard, strategies incl. authz); integration tests in a new
`test/integration/apiserver/admissionwebhook/namespaced/` package using the existing
`webhook/testing` servers; API round-trip/fuzz via `pkg/api/testing` and `staging/src/k8s.io/api/testdata/HEAD`
(generated); etcd storage path in `test/integration/etcd/data.go`; e2e (alpha, `[Feature:NamespacedAdmissionWebhooks]`)
in `test/e2e/apimachinery/namespaced_webhook.go`. Latency (SC-007) via a Go benchmark on the plugin's
no-config path. SC-002/SC-003/SC-008 are adoption/usability outcomes, not testable in-repo.
