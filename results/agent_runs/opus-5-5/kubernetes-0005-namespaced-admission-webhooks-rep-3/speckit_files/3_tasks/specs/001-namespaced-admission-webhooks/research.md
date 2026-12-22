# Research: Namespaced Admission Webhooks

**Feature**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

Every decision below was made without stakeholder input (nobody was available). Each records what was chosen, why, and what was rejected. Items marked **Spec interpretation** resolve an ambiguity in spec.md; they should be confirmed at API review.

Code paths cited were read in this checkout (`d576041686e`).

---

## R1. Where the dispatch logic lives

**Decision**: A new package `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/` holds the admission plugin. It reuses the existing mutating and validating dispatchers (`.../webhook/mutating/dispatcher.go`, `.../webhook/validating/dispatcher.go`) after a small refactor: the dispatchers stop calling `(*mutating.Plugin).ShouldCallHook` directly and take a `generic.HookMatcher` interface plus an optional `generic.DispatchPolicy` (hooks for pre-call checks, post-patch guard, error decoration, audit-key naming, and a per-phase deadline).

**Rationale**: The dispatchers already implement AdmissionReview v1/v1beta1 conversion, dry-run/side-effects rules, reinvocation bookkeeping, patch application, failure-policy handling, tracing and metrics. Copying ~800 lines would double the maintenance surface for the most security-sensitive code in the feature. Keeping the plugin in staging matches where the cluster-level webhook plugins live and keeps `k8s.io/kubernetes` imports out of staging (AGENTS.md).

**Alternatives considered**:
- Fork the dispatchers into the new package: rejected (duplication, divergence risk).
- Put the plugin in `plugin/pkg/admission/` (k8s.io/kubernetes): rejected, because it needs `generic.Webhook` internals and the dispatchers, which are in staging; exporting them across the staging boundary is worse than the interface refactor.

## R2. One plugin or two, and its position in the chain

**Decision**: One admission plugin, `NamespacedAdmissionWebhook`, implementing both `admission.MutationInterface` and `admission.ValidationInterface`. It is inserted in `pkg/kubeapiserver/options/plugins.go` `AllOrderedPlugins` directly after `validatingwebhook.PluginName` and before `resourcequota.PluginName`, and added to the default-on set. It is a no-op while the `NamespacedAdmissionWebhooks` gate is off.

**Rationale**: The admission chain runs every plugin's `Admit` (in list order) and then every plugin's `Validate` (in list order). At that position, `Admit` runs after `MutatingAdmissionPolicy` and `MutatingAdmissionWebhook` (FR-015), and `Validate` runs alongside PodSecurity, VAP and `ValidatingAdmissionWebhook` on the final object (FR-016) and before `ResourceQuota`, which must stay last because it charges quota. A single plugin shares one config file, one hook index, one credential cache and one HTTP client manager between phases, so the two phases cannot disagree on coverage.

Reinvocation (FR-015, US4-2): `admission.reinvoker` (`staging/src/k8s.io/apiserver/pkg/admission/reinvocation.go`) re-runs the whole mutating chain once when any plugin calls `SetShouldReinvoke()`. The shared dispatcher already does that on change (`mutating/dispatcher.go:195`), and `MutatingAdmissionWebhook` detects an object change since its last run and reinvokes its `IfNeeded` hooks. The namespaced plugin stores its reinvocation state under its own key (`NamespacedAdmissionWebhook`) so the two sets are tracked independently.

**Alternatives considered**:
- Two plugins (`NamespacedMutatingAdmissionWebhook` + `NamespacedValidatingAdmissionWebhook`) like the cluster-level pair: rejected; two config files that must match, and duplicated caches.
- Injecting namespaced hooks into the existing plugins' `Source`: rejected; it mixes trust levels, and mutating hooks would be interleaved with cluster hooks instead of running after them.

## R3. API group, version and kinds

**Decision**: Add `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration` (plus `...List`) to `admissionregistration.k8s.io/v1alpha1`. They are namespaced resources `namespacedvalidatingwebhookconfigurations` (short name `nvwc`) and `namespacedmutatingwebhookconfigurations` (`nmwc`), each with a `status` subresource. Internal types go in `pkg/apis/admissionregistration/types.go`. Storage is installed in `pkg/registry/admissionregistration/rest/storage_apiserver.go` `v1alpha1Storage` only when both the resource is enabled (`--runtime-config`) and the gate is on.

**Rationale**: The spec's Assumptions put alpha in `admissionregistration.k8s.io/v1alpha1`. That version already exists (MutatingAdmissionPolicy), so no new group version wiring is needed. Not installing storage with the gate off gives FR-004's "writes refused, stored objects kept" behaviour for free: etcd data stays, and the endpoints return 404.

**Alternatives considered**: a new group `namespacedadmission.k8s.io`: rejected, more wiring for no benefit, and API review will want these next to their cluster-level twins.

## R4. Feature gate

**Decision**: `NamespacedAdmissionWebhooks` in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`, alpha, default off. The versioned spec entry uses the minor version of the release the code ships in. The spec names v1.39. This checkout reports `DefaultKubeBinaryVersion = "1.38"` (`staging/src/k8s.io/component-base/version/base.go:63`). The implementer MUST use the value of `DefaultKubeBinaryVersion` at merge time and update `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`.

**Rationale**: A gate whose only spec is newer than the binary version resolves to pre-alpha and cannot be enabled, which would break every test. The gate is in the apiserver library because the plugin is in staging (same as `ManifestBasedAdmissionControlConfig`).

**Alternatives considered**: hard-coding `1.39` now: rejected for the reason above.

## R5. Operator settings (FR-033)

**Decision**: The plugin reads its own config file through the standard `AdmissionConfiguration` (`--admission-control-config-file`), kind `NamespacedWebhookAdmissionConfiguration`, `apiserver.config.k8s.io/v1alpha1`. Types go in `.../webhook/namespaced/config/apis/namespacedwebhookadmission/{,v1alpha1}` with generated deepcopy/conversion/defaults, modelled on `.../webhook/config/apis/webhookadmission`. Schema: [contracts/plugin-config.md](./contracts/plugin-config.md).

**Rationale**: This follows the existing pattern for webhook plugin settings. No new kube-apiserver flags, so nothing to deprecate when the API graduates.

**Alternatives considered**: kube-apiserver flags (`--namespaced-webhook-team-label`, ...): rejected; flag sprawl, and flags are harder to version.

## R6. Write-time checks that need cluster state

The checks are FR-003 (configs per namespace), FR-009 (Team scope authorization and the label requirement), FR-014 (per-request limit at write time), FR-021 (service namespace in the same team) and FR-024 (cross-namespace credential sharing).

**Decision**: These checks live in the plugin's `Validate` as an in-tree "configuration guard" that runs on CREATE/UPDATE of `nvwc`/`nmwc`. It uses a live LIST of namespaces with the team label selector, a live GET of the referenced Secret, and the unconditional authorizer (`SetUnconditionalAuthorizer`, already wired for `generic.Webhook`). Static, state-free validation (field ranges, URL shape, the 10 webhooks per config limit, the pause annotation format and range) lives in `pkg/apis/admissionregistration/validation` and the registry strategy.

To make sure the guard cannot be silently missing, kube-apiserver options validation (`pkg/kubeapiserver/options/admission.go`) fails startup when the gate is on and `NamespacedAdmissionWebhook` is disabled.

**Rationale**: Cross-object checks in Kubernetes are done in admission (NamespaceLifecycle, OwnerReferencesPermissionEnforcement, ResourceQuota). Registry strategies have no informers. The guard has the requester's `UserInfo` from `attr.GetUserInfo()`, which FR-009 needs. Live LIST/GET at write time avoids the stale-cache hole where someone creates a namespace with a victim's label and immediately writes a config.

**Alternatives considered**: registry strategy with injected listers (as `validatingadmissionpolicy/authz.go` does with the authorizer): rejected; strategies would need informers and the namespace cache, which is not the registry's job.

**Spec interpretation (FR-009 on UPDATE)**: The every-namespace authorization check runs on CREATE, and on UPDATE only when `spec` changes (`metadata.generation` bump). Metadata-only updates, including setting the pause annotation, do not re-run it. Otherwise an on-call user with `admin` in one namespace could not pause a Team-scoped config there, which contradicts FR-026 ("a user allowed to update a config MUST be able to set paused-until").

## R7. Recording the last author (FR-006)

**Decision**: `status.lastSpecAuthor` (`authenticationv1.UserInfo`-shaped: username, uid, groups, extra). The main-resource strategy sets it from `genericapirequest.UserFrom(ctx)` on CREATE, and on UPDATE when `spec` changes. The status strategy always copies it from the old object. Any incoming value on the main resource is overwritten.

**Rationale**: `status` is not writable through the main resource, and the status strategy preserves the field, so users cannot set or forge it even with status-write RBAC. The plugin needs groups and extra (not only the username) to run the FR-018 authorizer check against the author.

**Alternatives considered**: an annotation (forgeable); `managedFields` (records a field manager, not a user identity).

## R8. Coverage computation and the "first request" guarantee (FR-007, FR-008, FR-010, FR-011)

**Decision**:
- Config index: a shared informer on both kinds (internal loopback informer factory), indexed by config namespace. It is rebuilt into an immutable snapshot `map[configNamespace][]hookEntry` when the informer changes, with entries pre-sorted by (config namespace, config name, webhook index).
- Namespace → team value: the existing `namespace.Matcher` path (`predicates/namespace/matcher.go`). It reads the lister and falls back to a live GET when the namespace is not cached. This is how cluster-level `namespaceSelector` already guarantees coverage for a just-created namespace.
- Team → namespaces: a namespace informer indexer `byTeamLabel` on the configured key.
- For a request in namespace `N` with team value `t`: covered hooks = hooks of configs in `N` (any scope) ∪ Team-scope hooks of configs in namespaces `M ≠ N` whose *current* team value is `t`. Excluded namespaces short-circuit to "none".
- For requests on a `Namespace` object (CREATE/UPDATE), `N` is the object's name and `t` comes from the incoming object's labels (FR-010).
- If a config's namespace has lost its team label, its Team-scope hooks cover only that namespace, and the status condition `TeamScopeDegraded` is set.

**Rationale**: SC-006 (under 1 ms p99 when a namespace has no hooks): the fast path is "snapshot empty" or "no configs in N and none in team t", which is two map lookups. Config objects come from a cache (consistent with cluster-level webhook configs). Only namespace labels need the live fallback, because a new namespace is the case the spec names.

**Alternatives considered**: a live LIST of configs per request: rejected (latency). A controller writing a materialized coverage object: rejected (extra API object, lag on new namespaces).

## R9. Per-request limits and budget (FR-014, FR-017)

**Decision**: After coverage and before matching, the plugin caps the candidate list at 20 hooks per type, in (config namespace, config name, webhook index) order. Hooks beyond the cap are skipped and recorded as a status notice plus a rate-limited `TooManyWebhooks` event. Each phase gets a `context.WithTimeout(ctx, 30s)` shared by every namespaced call in that phase. Each call's timeout is `min(timeoutSeconds, remaining)`. A call that cannot start or finish in budget is a timeout under its own `failurePolicy`.

**Spec interpretation (write-time limit, Edge Cases)**: "Config writes that would exceed the limit for a currently covered namespace are rejected" is enforced like this. A *Team-scoped* write is rejected if the team's Team-scoped hooks of that type would exceed 20. A *Namespace-scoped* write in `N` is rejected if `N`'s own hooks plus the team's Team-scoped hooks of that type would exceed 20. A user who labels their own namespace with another team's label therefore cannot block that team's config writes by filling their own namespace (a DoS that the literal reading would allow). Over-limit can still happen in that namespace at request time, and it is handled by the deterministic skip.

## R10. Exemptions (FR-013)

**Decision**: The plugin returns early (no namespaced call) when any of these hold:
- (a) `rules.IsExemptAdmissionConfigurationResource(attr)`, or the kind is `NamespacedValidatingWebhookConfiguration`/`NamespacedMutatingWebhookConfiguration`. The latter are checked inside the namespaced plugin only.
- (b) Resource `namespaces` with DELETE, or subresource `status`/`finalize`.
- (c) Namespace UPDATE where any reserved key differs between old and new labels/annotations.
- (d) a valid pause covers `N`.

**Decision (cluster-level hooks on namespaced configs)**: `IsExemptAdmissionConfigurationResource` is **not** extended to the new kinds. Cluster-level webhooks and admission policies can therefore police `nvwc`/`nmwc` writes (for example, a platform rule restricting URL hosts), which supports G2. There is no circular-dependency risk, because cluster hooks are not configured by these objects.

**Spec interpretation (FR-013(c) on CREATE)**: The reserved-key exemption applies to UPDATE only. On CREATE there is no prior value to protect. A Namespace CREATE that carries the team label would otherwise always be exempt, which makes US5's "stamps labels when those objects are created" impossible. FR-020 still stops a mutating hook from touching reserved keys on CREATE.

## R11. Mutation guard (FR-018, FR-019, FR-020)

**Decision**: The dispatcher calls `DispatchPolicy.ValidatePatchedObject(ctx, hook, attr, before, after)` after applying a namespaced patch and before committing it to `attr`. A non-nil error is treated as a call failure (category `MutationRefused`) under the hook's `failurePolicy`; with `Ignore`, the patch is discarded.
- FR-019: compare `apiVersion`, `kind`, `metadata.name`, `metadata.namespace` (and `generateName` on CREATE).
- FR-020 (Namespace objects): deep-compare everything except `metadata.labels`/`metadata.annotations`, then check every changed key against the reserved set (`pod-security.kubernetes.io/*`, the team label key, any key whose prefix domain is `kubernetes.io`/`k8s.io` or a subdomain, and configured extras).
- FR-018 (other objects): `authorizer.Authorize` as the recorded `lastSpecAuthor` for the request's verb on the resource/subresource/name in `N`. The result is cached per (author UID+groups hash, verb, GVR, subresource, namespace) for 10 s.
- Roles/RoleBindings: kube-apiserver injects an `EscalationChecker` through a plugin initializer (`pkg/kubeapiserver/admission/initializer.go`) that reuses `pkg/registry/rbac/validation.ConfirmNoEscalation` and the bind check from the RBAC registry. Staging cannot import that code (AGENTS.md). Without an injected checker (generic servers), namespaced mutations of `rbac.authorization.k8s.io` objects are refused, which fails safe.

**Rationale**: Authorizing as the author is the only way to keep a team from gaining permissions through someone else's request. Running the check after the patch is applied lets one code path cover JSONPatch and future patch types.

## R12. Read-side hardening (supports SC-007(a))

**Decision**: Before a namespaced hook is called, the plugin also checks that `lastSpecAuthor` may `get` the target resource in `N` (CONNECT requests use the `create` verb on the subresource, as RBAC models them). If not, the hook is skipped and the reason is recorded in status (`AuthorCannotRead`). Decisions are cached with the FR-018 cache.

**Rationale**: A Team or Namespace hook otherwise receives full objects (for example CRDs that are not aggregated to `admin`) that the author cannot read. Skipping, rather than failing, keeps an author's missing read permission from blocking other people's writes. This goes beyond the spec. It closes a read path the spec's threat model (SC-007a) is aimed at and blocks none of the user stories.

## R13. Destination policy and redirects (FR-021, FR-022, FR-023)

**Decision**: Namespaced hooks get their own `webhookutil.ClientManager`-like factory (`namespaced/client.go`) that builds an `http.Client` and wraps it with `rest.RESTClientForConfigAndClient`:
- `DialContext` resolves the host itself (`net.Resolver`), normalizes every IP (IPv4-mapped IPv6 → IPv4), rejects any IP in the deny set, and dials the first allowed IP literal through the configured egress dialer (`AuthenticationInfoResolverWrapper`/egress selector). The check therefore applies to the address actually connected to, DNS rebinding cannot get around it, and it still works behind Konnectivity because the proxy receives an already-checked IP literal. TLS SNI and `Host` still use the original hostname.
- Deny set = loopback, link-local (incl. `169.254.0.0/16`, `fe80::/10`), unspecified, multicast; service CIDRs (from `--service-cluster-ip-range` plus `ServiceCIDR` objects); pod CIDRs (config `podCIDRs`, otherwise derived from `Node.spec.podCIDRs`); the control-plane addresses (advertise address and the `default/kubernetes` EndpointSlice addresses); and config `deniedDestinationCIDRs`. Config `allowedDestinationCIDRs` overrides operator-denied ranges only, never the built-in ones.
- Service form: the service is resolved by the existing `ServiceResolver`. The dialer accepts only the IP produced by that resolution, carried as a context value for the first hop. Redirect hops are always checked.
- `CheckRedirect`: at most 3 hops, `https` only, each hop dialed through the same guard. `Authorization` is stripped when the hop host is not in the credential's allowed-host set. For a same-namespace credential, that set is the original URL host.
- No proxy from the environment (`Proxy: nil`), so `HTTPS_PROXY` cannot route around the check.

**Alternatives considered**: checking the URL host before the call: rejected, it is open to DNS rebinding (the spec requires a connect-time check).

## R14. Credentials (FR-024, US6)

**Decision**:
- API: `clientConfig.authSecretRef {namespace?, name, key}`. **Spec interpretation**: the spec puts the credential on the "webhook entry" without saying where. It goes in `clientConfig` because it describes how to call the destination.
- Values are fetched with a live GET through the loopback client and held in an in-memory TTL cache (5 min, keyed by namespace/name/key, with negative caching for 30 s). There is no Secret informer, because watching all Secrets in kube-apiserver costs too much memory.
- Shared marking on the Secret (all owned by whoever can write that Secret):
  - label `admission.k8s.io/shared-webhook-credential: "true"`
  - annotation `admission.k8s.io/webhook-credential-consumers`: comma-separated `namespace:<ns>` / `team:<value>` entries
  - annotation `admission.k8s.io/webhook-credential-hosts`: comma-separated hostnames (exact match, lowercase, no wildcards in alpha)
- These are checked at write time by the guard (R6) and again at call time against the cached Secret. An owner who revokes sharing therefore takes effect within 5 minutes.
- The header is sent only over HTTPS, only to the allowed hosts, and attached by a per-hook `RoundTripper` that reads the cache.

## R15. Error text, redaction and status (FR-028, FR-029, FR-030)

**Decision**:
- Deny: `Status.Message = "<ns>/<config>/<webhook>: <webhook message>"`, with the code from the webhook result (default 403).
- Failure: `"<ns>/<config>/<webhook>: <Category>: [HTTP <code>: ]<detail>"`. Categories: `HTTPStatus`, `MalformedResponse`, `TLS`, `Connection`, `Timeout`, `DestinationNotAllowed`, `MutationRefused`, `CredentialNotFound`, `CredentialNotAllowed`.
- Body excerpt: read up to `1024 + len(token)` bytes, replace every occurrence of the token (raw and `Bearer <token>`) with `[REDACTED]`, then truncate to 1 KiB. Redacting before truncating stops a partial token surviving at the cut. The same redactor is applied to TLS and connection error strings.
- Status: an async `statusRecorder` (one per apiserver) aggregates per-webhook observations in memory and flushes each changed config at most once every 10 s via `UpdateStatus` with conflict retry. It merges by newest timestamp across HA apiservers and prunes entries for webhooks no longer in the spec.
- Events: `k8s.io/client-go/tools/events` broadcaster with the default spam filter, plus a per-(config, reason) rate limit of 1 per minute. Reasons: `WebhookCallFailed`, `WebhookTimeout`, `TooManyWebhooks`, `AuthorCannotRead`.

**Alternatives considered**: writing status inline on the request path: rejected (write amplification, and it adds latency to user requests).

## R16. Pause (FR-026, US7)

**Decision**: Annotation `admission.k8s.io/paused-until` (RFC3339). Strategy validation on CREATE/UPDATE: parseable, `> now`, `≤ now + 30m` (60 s clock-skew allowance), otherwise the error gives the allowed range. Removing the annotation is always allowed. At request time a pause is honoured only while `now < pausedUntil ≤ now + 30m + skew`, so a stale or clock-skewed value cannot become a long pause. A pause on config C covers exactly the namespaces C covers, as computed in R8. Gauge: `apiserver_admission_namespaced_webhook_paused_configurations{type}`.

**Spec note**: a past timestamp is rejected on write. "Lifting" a pause means removing the annotation (`kubectl annotate ... admission.k8s.io/paused-until-`). The `kubectl admission pause` command handles this with `--for=0`.

## R17. Audit (FR-031, US8)

**Decision**:
- Per call: `namespaced-webhook.admission.k8s.io/<ns>.<config>.<webhook>` = `{"allowed":bool,"mutated":bool}` at `Metadata` level. If the key would exceed the 316-character qualified-name limit (63 + 253), the `<ns>.<config>.<webhook>` part is replaced with `sha256` (first 16 hex chars) and the full identity goes in the value.
- Patch: `patch.namespaced-webhook.admission.k8s.io/round_<r>_index_<i>` at `Request` level, value `{"namespace","configuration","webhook","patch","patchType","namespaced":true}`. This reuses `webhookAnnotator` with a namespaced key prefix.
- Failed-open: `failed-open.namespaced-webhook.admission.k8s.io/...` mirrors the cluster-level key.
- The audit user is unchanged because the plugin never impersonates.

## R18. Metrics (FR-032)

**Decision**: These go in `staging/src/k8s.io/apiserver/pkg/admission/metrics/metrics.go`, ALPHA stability, with no namespace/config/webhook labels:
- `apiserver_admission_namespaced_webhook_admission_duration_seconds{type,operation,rejected}` (histogram)
- `apiserver_admission_namespaced_webhook_rejection_count{type,operation,error_type}` where `error_type` is a bounded enum of the R15 categories plus `Denied`
- `apiserver_admission_namespaced_webhook_fail_open_count{type}`
- `apiserver_admission_namespaced_webhook_skipped_total{type,reason}` with `reason ∈ {limit,budget,paused,author_cannot_read}`
- `apiserver_admission_namespaced_webhook_paused_configurations{type}` (gauge)

## R19. RBAC (FR-005)

**Decision**: In `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`:
- `system:aggregate-to-view` gets `get/list/watch` on both resources and their `/status`. This flows up to `edit` and `admin`.
- `system:aggregate-to-admin` gets `create/update/patch/delete/deletecollection` on both resources.
- `edit` gets no write access.

No role is given write access to `/status`. Status is written by the kube-apiserver loopback identity.

Testdata `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles.yaml` is regenerated.

## R20. kubectl (FR-027)

**Decision**:
- `kubectl create namespacedvalidatingwebhookconfiguration|nvwc NAME` and `... namespacedmutatingwebhookconfiguration|nmwc NAME` with flags `--url | --service=<ns>/<name>[:port][/path]`, `--rule=<ops>:<group>/<version>/<resources>` (repeatable), `--scope=Namespace|Team`, `--failure-policy`, `--timeout`, `--auth-secret=[<ns>/]<name>:<key>`, `--ca-bundle-file`, `--webhook-name`.
- `kubectl admission pause -n <ns> (nvwc|nmwc)/<name> --for=<duration>` (≤ 30m, `0` clears). A bare `<name>` tries both kinds and errors if it is ambiguous.
- Describers for both kinds show webhooks, scope, covered namespace count, pause state, last author, and per-webhook last call/error.

Server-side table columns (`pkg/printers/internalversion/printers.go`): `NAME, WEBHOOKS, SCOPE, PAUSED-UNTIL, AGE`. Details: [contracts/kubectl.md](./contracts/kubectl.md).

## R21. `namespaceSelector` rejection (FR-002)

**Decision**: The namespaced webhook types do not have a `namespaceSelector` field. With server-side strict field validation (kubectl's default `--validate=strict`), a manifest that sets it is rejected (`unknown field "webhooks[0].namespaceSelector"`). With `Warn` or `Ignore` it is dropped and never affects coverage. The accessor's `GetNamespaceSelector()` returns `labels.Everything()`, because coverage has already been decided by scope.

**Rationale**: A field that exists only to be forbidden is poor API design, and dropping it can never broaden coverage. **Spec interpretation**: "reject" holds under kubectl defaults. Non-strict clients get a warning instead.

## R22. Scope of servers covered

**Decision**: Alpha covers requests served by kube-apiserver's admission chain. That includes built-in resources and CRDs (apiextensions shares the chain). Aggregated API servers are not covered, because the plugin is not added to `staging/src/k8s.io/apiserver/pkg/server/plugins.go` defaults in alpha. This is documented as a known limitation against SC-003.

## R23. Testing strategy

**Decision**:
- Unit tests next to each new or changed package (dispatcher refactor regressions, coverage index, guard, mutation guard, dial guard, redaction, pause parsing, validation, strategy, RBAC bootstrap testdata).
- Integration tests in `test/integration/apiserver/admissionwebhook/namespaced_*_test.go` with a real apiserver and local TLS webhook servers. They use `testcerts` from `.../webhook/testcerts`, run with the gate on, and set `allowedDestinationCIDRs` to permit `127.0.0.1` only for those tests. Built-in loopback denial is relaxed through a test-only hook, not a config field.
- e2e: `test/e2e/apimachinery/namespaced_webhook.go` with `framework.WithFeatureGate(features.NamespacedAdmissionWebhooks)`.
- Storage round-trip: `test/integration/etcd/data.go`, `staging/src/k8s.io/api/testdata/HEAD/*`.
- Security tests for SC-007 (a)–(f) as table-driven integration cases.
