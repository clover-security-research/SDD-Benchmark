# Research: Namespaced Admission Webhooks

**Date**: 2026-12-25 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

Findings come from reading this repository at `HEAD` (Kubernetes 1.38 development tree). Nobody was available to answer questions; where a choice had to be made it is recorded as a Decision, and the ones a reviewer may want to reverse are collected at the end.

## What exists today (facts the design depends on)

| Finding | Location | Consequence |
|---|---|---|
| The webhook client resolves credentials per destination through `AuthenticationInfoResolver`. The default wrapper returns the API server's **loopback client config** (superuser) for `kubernetes.default.svc:443` and for Service `default/kubernetes:443`; other hosts get kubeconfig-file credentials (client certs, tokens) when configured. | `staging/src/k8s.io/apiserver/pkg/util/webhook/authentication.go`, `client.go` | A tenant-authored `clientConfig` must never reach this code (FR-016, FR-018). |
| The REST client is built with `rest.HTTPClientFor`, which sets no `CheckRedirect`. Go's default follows up to 10 redirects, and a bearer token installed as a transport wrapper is re-sent on every hop, including to other hosts. | `staging/src/k8s.io/client-go/rest/transport.go` | Redirect handling and credential attachment must be done by this feature's own client (FR-019). `rest.UnversionedRESTClientForConfigAndClient` accepts a caller-built `http.Client`. |
| The service resolver returns `spec.externalName` for ExternalName Services, and kube-apiserver's loopback resolver maps the `kubernetes` Service to the local listener. | `staging/src/k8s.io/apiserver/pkg/util/proxy/proxy.go` | A `service` reference is not automatically "an in-cluster pod of this team"; it needs its own checks. |
| `generic.Webhook.ShouldCallHook` evaluates `matchConditions` with the API server's authorizer, and validation compiles them with `HasAuthorizer: true`. | `.../webhook/generic/webhook.go`, `pkg/apis/admissionregistration/validation/validation.go` | FR-004 needs a separate compile option and a nil authorizer at run time. |
| Mutating and validating dispatchers are unexported and bound to `ClientManager`, name-labelled metrics, and cluster-level audit keys. Call failures become `InternalError` wrapping client-go's error text. | `.../webhook/mutating/dispatcher.go`, `.../validating/dispatcher.go` | See Decision 2. |
| `request.CreateAdmissionObjects`, `request.VerifyAdmissionResponse`, `rules.Matcher`, `object.Matcher`, `matchconditions.NewMatcher`, `webhook.WebhookAccessor` are exported and side-effect free. | `.../webhook/request`, `predicates`, `matchconditions`, `accessors.go` | Reusable as they are. |
| Admission chain order ends `MutatingAdmissionPolicy`, `MutatingAdmissionWebhook`, `ValidatingAdmissionPolicy`, `AuthorizationConditionsEnforcer`, `ValidatingAdmissionWebhook`, `ResourceQuota`, `AlwaysDeny`. Plugins run in list order in both phases; the first rejection ends the phase. `PodSecurity` is validation-only and earlier in the list. | `pkg/kubeapiserver/options/plugins.go` | Position decides FR-026/FR-029. |
| Reinvocation re-runs the whole mutating chain when any plugin calls `SetShouldReinvoke`; the cluster-level webhook plugin reinvokes `IfNeeded` webhooks when the object changed since its last pass. | `.../admission/reinvocation.go`, `.../mutating/reinvocationcontext.go` | A later plugin that mutates and sets the flag gets Story 3 scenario 3 without touching the cluster-level plugin. |
| Write-time authorization in the registry has precedent: VAP checks the author's access to `paramKind`. | `pkg/registry/admissionregistration/validatingadmissionpolicy/authz.go` | Pattern for FR-024. |
| Feature-gated default-role rules have precedent, with their own fixture. | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, `testdata/cluster-roles-featuregates.yaml` | Pattern for FR-006. |
| The `view` role already lets namespace members `get` their own Namespace. `admin`/`edit` cannot write Endpoints or EndpointSlices. | `bootstrappolicy/policy.go` | Relevant to FR-015 and to the Service-target residual risk. |
| A versioned feature gate whose first version is ahead of the binary version is `PreAlpha` and cannot be set. The tree is `1.38`. | `staging/src/k8s.io/component-base/featuregate/feature_gate.go`, `component-base/version/base.go` | See Decision 17. |
| kube-apiserver already takes structured config files via dedicated flags (`--authorization-config`, `--authentication-config`), with the kinds in `apiserver.config.k8s.io`. | `pkg/kubeapiserver/options/authorization.go`, `staging/src/k8s.io/apiserver/pkg/apis/apiserver` | Pattern for FR-038. |

## Decisions

### 1. One admission plugin, placed after `ValidatingAdmissionWebhook`

- **Decision**: A single plugin `NamespacedAdmissionWebhook` implementing both `MutationInterface` and `ValidationInterface`, inserted in `AllOrderedPlugins` directly after `validatingwebhook.PluginName` and before `resourcequota`. On by default in the plugin list; a no-op unless the gate is on and the v1alpha1 resources are served.
- **Rationale**: In the mutating phase the plugins between `MutatingAdmissionWebhook` and this position do not mutate, so team mutation runs immediately after cluster-level mutation (FR-026). In the validating phase it runs after VAP, Pod Security and cluster-level validating webhooks, so a team rejection can never pre-empt, and so skip, a platform control (FR-029, SC-002). It stays ahead of `ResourceQuota`, which must be last so rejected requests are not charged. One plugin means one copy of the index, credential cache and status recorder.
- **Readiness**: if the gate is on but `admissionregistration.k8s.io/v1alpha1` is not enabled in `--runtime-config`, informers for the config kinds would never sync and a naive readiness check would fail every request. The manager checks `APIResourceConfig`; when the resources are not served the plugin is inert and logs once.
- **Alternatives**: two plugins mirroring the cluster-level pair (duplicated state or package-level singletons); merging namespaced hooks into the existing plugins' `Source` (inherits credentials, authorizer and metrics behaviour, and puts tenant hooks in the same parallel fan-out as platform hooks).

### 2. Own dispatchers; do not modify the cluster-level webhook path

- **Decision**: Implement mutating (sequential) and validating (parallel) dispatch inside the new plugin. Wrap each v1alpha1 webhook in a `webhook.WebhookAccessor` (built from an equivalent `v1` webhook struct, nil `NamespaceSelector`) so the exported request/response helpers work unchanged. No edits under `.../webhook/{generic,mutating,validating}` or `pkg/util/webhook`.
- **Rationale**: see Complexity Tracking in the plan. A zero-line diff in the cluster-level path is the strongest available argument for FR-029.
- **Alternatives**: export and parameterise the existing dispatchers (branches in the platform hot path); copy nothing and call `generic.Webhook` (cannot change client, authorizer, metrics, error text).

### 3. Hardened call path (`hookclient` + `destination`)

- **Decision**: Build each REST client with `rest.UnversionedRESTClientForConfigAndClient` over an `http.Client` this feature constructs:
  - **No inherited identity**: fresh `rest.Config` with only `Host`, `APIPath`, TLS CA data and server name. No `AuthenticationInfoResolver`, no client certificate, no kubeconfig, `Proxy: nil`.
  - **Checked dial**: the dialer resolves the hostname itself, evaluates every candidate address against the address policy, and dials the approved IP literal (through the egress-selector dialer when one is configured, so the proxy never does its own resolution). TLS still verifies the original hostname. Because the check is on the address dialled, a name that resolves differently later is re-checked on every new connection (FR-017, edge case "resolves differently").
  - **Address policy**: always refused, not overridable: loopback, link-local, unspecified, multicast, broadcast, the `kubernetes` Service ClusterIP and its EndpointSlice addresses, the API server's advertise/bind addresses, and any extra `apiServerAddresses` the operator lists. Refused unless the operator allows: RFC 1918, RFC 6598, IPv6 ULA, NAT64 well-known prefix, the configured Service CIDRs, and operator-added `reservedCIDRs`. IPv4-mapped IPv6 is unmapped before checking. `allowedCIDRs` and `allowedHosts` carve exceptions out of the second group only.
  - **Service targets**: resolved by the existing `ServiceResolver`, then: reject `default/kubernetes`; require a non-ExternalName Service with a non-empty selector; namespace must be the config's own or, with team scoping on, a non-excluded namespace with the same team value **at call time**; the resolved address passes the "always refused" group. Reserved ranges do not apply (pod and Service networks are where the target legitimately lives).
  - **Redirects**: `CheckRedirect` allows at most 3 hops, only 307/308 (the only codes that preserve the POST body), only `https`, each hop through the same checked dialer and the same root pool. Anything else is a call failure. A Service-targeted call never follows redirects.
  - **Credential**: a round-tripper adds `Authorization: Bearer` only when the request's scheme/host/port equal the configured endpoint's. It is not a `rest.Config.BearerToken`, so redirect hops to other hosts never carry it (FR-019).
  - **Excerpt**: for non-2xx responses the round-tripper reads at most 1 KiB + (credential length − 1) bytes, redacts the credential, truncates to 1 KiB and renders non-printable bytes as escapes. The excerpt is kept only when the response came from the configured host; after a redirect only the status is reported (FR-033, Story 2 scenario 5).
- **Rationale**: every item closes a specific path named in the spec's Assumptions 4 and 5.
- **Alternatives**: wrap `ClientManager` with a filtering `AuthenticationInfoResolver` (still couples tenant calls to the credential resolver; a future change there would silently re-open the hole); validate the URL only at write time (DNS rebinding, redirects).
- **Residual risk**: someone who already holds EndpointSlice write access in a team namespace can aim a selector-backed Service at an arbitrary pod IP. That is the existing CVE-2021-25740 class and not reachable with default `admin`. Stated in the contract.
- **Alpha limitation**: `HTTP(S)_PROXY` is ignored for these calls, since a forward proxy does its own resolution and would defeat the address check. Egress selector (konnectivity) is supported.

### 4. Coverage index

- **Decision**: An in-memory, atomically swapped map `namespace → {validating hooks, mutating hooks}` rebuilt lazily when config, Namespace or settings inputs change (same lazy-rebuild pattern as the existing webhook managers). Rules:
  - A config in an excluded namespace covers nothing.
  - `Namespace` scope: the config's namespace.
  - `Team` scope: honoured only when a team label is configured and the config's namespace has a non-empty value; covers every non-excluded namespace with an equal value. Otherwise it degrades to the config's own namespace (spec edge case).
  - Per-namespace cap: only the first N configs of a kind in a namespace by `(creationTimestamp, name)` are honoured. Per-team cap: only the first N configs per kind per team value that contain a `Team` webhook, by `(creationTimestamp, namespace, name)`, have their `Team` webhooks honoured. Oldest-first means a newcomer cannot displace an established config. Ignored configs get a status condition.
  - Dispatch order within a namespace: `(config name, config namespace, webhook index)` (FR-026).
- **Pause is not baked into the index**; it is time-dependent and evaluated per request from the parsed annotation.
- **Rationale**: a miss is one map read (SC-009); a new namespace is covered as soon as the Namespace informer sees it, and for the Namespace CREATE itself coverage is computed from the object's own label.
- **Alternatives**: label-selector matching per request (cost grows with config count for uncovered namespaces); per-namespace informers.

### 5. Team label is an authorized assignment (FR-014)

- **Decision**: With team scoping on, the plugin's validating step compares the team label on every Namespace CREATE/UPDATE (any subresource) against the stored object. For each non-empty value added, removed or replaced it requires the requester to be authorized for verb `assign` on virtual cluster-scoped resource `namespaceteams.admissionregistration.k8s.io` with `resourceName` = the value. No default role grants it; `cluster-admin` has it through its wildcard.
- **Rationale**: runs on the final object, so it also catches a label introduced by a cluster-level mutating webhook or policy. A named-resource verb lets operators grant "may assign team `payments`" to their namespace-provisioning automation without cluster-admin. Same shape as `bind`/`escalate`/`approve`.
- **Alternatives**: require cluster-admin outright (breaks self-service provisioning the PRD relies on); a ValidatingAdmissionPolicy shipped as a manifest (can be deleted independently of the feature).
- **Operator note**: labels already present when team scoping is switched on were not authorized by this check. Documented in the quickstart.

### 6. Credentials and grants (FR-023–FR-025)

- **Decision**:
  - Same-namespace reference: at write time the registry authorizes the **writer** for `get` on that Secret, whenever a webhook is new or its `clientConfig` differs from the same-named webhook in the stored object.
  - Cross-namespace reference: allowed only with a matching `WebhookCredentialGrant` in the Secret's namespace; the grant stands in for read permission (SC-004 is an "or"). Requires a `url` destination whose host is listed in the grant; TLS is verified against system roots or the grant's `caBundle`, and the config's own `caBundle` must be empty.
  - Call time: grants are read from an informer on every call, so withdrawal is immediate. Secret values are fetched with a live GET through the loopback client and cached per `(secret, key)` for 60 s (negative results 10 s), single-flighted. No cluster-wide Secret informer.
  - The value is trimmed of trailing whitespace and must be a valid header value; otherwise the call fails with a message naming the reference, never the value.
- **Rationale**: 60 s keeps rotation well inside the 5-minute bound at one GET per Secret per minute. A cluster-wide Secret informer would hold every Secret in API server memory for a feature most namespaces will not use.
- **Interpretation recorded**: FR-023/FR-024 mention "loss of permission" taking effect at call time. The writer's identity is not stored with the config, so at call time "permission" is taken to mean the grant (cross-namespace) and the Secret's existence (same-namespace). A writer who later loses Secret read access cannot retarget the credential, because any `clientConfig` change is re-authorized.
- **Alternatives**: grant as a Secret annotation (unvalidated; anyone who can edit the Secret can grant); storing the author on the config and re-authorizing per call (identity may no longer exist; one SubjectAccessReview-equivalent per call).

### 7. Where write-time rules are enforced

- **Decision**: Stateless shape rules in `pkg/apis/admissionregistration/validation`. Rules needing operator settings, listers, the clock or the authorizer in the registry strategies (`strategy.go`, `authz.go`), given the shared manager: excluded namespace, `scope: Team` without a team label, per-namespace cap, Service namespace eligibility, grant match, `authSecretRef` authorization, pause value bounds (only when the annotation is added or changed, so an expired pause does not block unrelated updates).
- **Rationale**: registry checks apply whenever the API is served, including with the gate off or the plugin disabled, so there is no window in which unchecked configs can be stored and later become live. Every write-time rule that matters for safety is also enforced at call time (index or client), so a config that predates a settings change is still contained.
- **Alternatives**: all checks in the admission plugin (skipped when the gate is off).

### 8. Operator settings (FR-038)

- **Decision**: New kube-apiserver flag `--namespaced-admission-webhook-config=<file>` loading kind `NamespacedAdmissionWebhookConfiguration` in `apiserver.config.k8s.io/v1alpha1`. Absent flag means defaults: team scoping off, default excluded namespaces, caps 10/10, built-in reserved ranges, empty Namespace allowlist, `system:masters` exempt from team mutation, patch auditing on. Setting the flag with the gate off is a startup error.
- **Rationale**: the settings are needed by the plugin, the registry and the coverage REST endpoint. A per-plugin admission config file is only visible to the plugin; a dedicated file is the same pattern as `--authorization-config` and lets one manager be built in `pkg/controlplane/apiserver/config.go` and injected everywhere.
- **Alternatives**: `--admission-control-config-file` stanza (not reachable from the registry without a global); individual flags (lists of CIDRs and label keys are unpleasant as flags, and `plugins.go` says new plugins should not use flags).

### 9. What team mutation may not touch (FR-027, FR-028)

- **Decision**: Team mutating hooks are skipped for `roles` and `rolebindings` in `rbac.authorization.k8s.io`, and for requesters matching the settings' exempt users/groups. For Namespace objects only mutating hooks run, only on CREATE/UPDATE of the main resource, only if the allowlist is non-empty; the response is applied to a copy and accepted only if the sole differences are added or changed label/annotation keys on the allowlist. The team label key and `pod-security.kubernetes.io/*` are refused even if an operator lists them (settings validation rejects such a list at startup). Any other outcome, including denial, error, timeout or an out-of-policy patch, leaves the request untouched and is recorded in status, audit and a metric. Namespace requests get a 5 s total budget rather than 30 s.
- **Rationale**: filtering the result rather than parsing the patch means JSON-patch tricks (`move`, `copy`, replacing `/metadata`) are judged by effect. The shorter budget keeps platform automation from waiting half a minute on a dead tenant endpoint.
- **Alternatives**: validating the patch operations syntactically (bypassable); honouring `failurePolicy` on Namespace requests (lets a team veto platform management).

### 10. Budget and isolation (FR-021)

- **Decision**: one `context.WithTimeout` per phase (30 s; 5 s for Namespace objects) around all namespaced hooks. Mutating: before each call, an exhausted budget is treated as that webhook timing out. Validating: all calls share the budget context. Plus an in-flight limiter per **owning namespace** (default 50 concurrent calls, configurable): calls beyond it fail fast as `overloaded` under `failurePolicy`.
- **Rationale**: the budget bounds one request; the limiter bounds how many request goroutines and priority-level seats one team's slow endpoint can hold, which is what protects other namespaces when shared controllers generate volume in a covered namespace.
- **Alternatives**: budget only (a hung endpoint matching high-volume traffic can pin seats for 30 s each); circuit breaker (more state and tuning than alpha needs).

### 11. Match conditions without authorizer (FR-004)

- **Decision**: validation compiles namespaced `matchConditions` with `OptionalVariableDeclarations{HasAuthorizer: false}`, so `authorizer` and `authorizer.requestResource` are undeclared and rejected with a compile error. The accessor's `GetCompiledMatcher` uses the same option and the plugin passes a nil authorizer.
- **Alternatives**: runtime-only denial (confusing: accepted at write, fails closed at admission).

### 12. Errors, status, events (FR-003, FR-032–FR-034)

- **Decision**: message formats are fixed in [contracts/admission-behavior.md](./contracts/admission-behavior.md). Rejections keep the webhook's status code; call failures under `Fail` return 500 as cluster-level webhooks do. A `status.Recorder` keeps the latest call time, error and conditions per config in memory; a post-start-hook controller writes `/status` at most once per config per 30 s and only when something changed (call time is coarsened to the minute), and emits `WebhookCallFailed` / `WebhookTimeout` events limited to one per config, reason and minute. `coveredNamespaces` is written when the index changes.
- **Rationale**: per-request status writes would turn webhook traffic into etcd writes. With several API servers each writes its own view; last writer wins, acceptable for alpha.
- **Alternatives**: conditions only, no `lastError` (fails Story 4 scenario 5); status from the request path (unbounded writes).

### 13. Audit (FR-031, FR-035)

- **Decision**: per call, one annotation `namespacedwebhook.admission.k8s.io/round_<r>_index_<i>` with JSON `{namespace, configuration, webhook, type, allowed, mutated, annotations}` at Metadata level. Patches at Request level under `patch.namespacedwebhook.admission.k8s.io/...`, unless `auditPatches: false`. `paused.namespacedwebhook.admission.k8s.io/configurations` lists paused configs whose rules matched the request. Writes that add or change the pause annotation get `namespacedwebhook.admission.k8s.io/pause-set`.
- **Webhook-supplied audit annotations** are nested inside the JSON value (size-capped) instead of being written as `<webhook name>/<key>` as the cluster-level dispatcher does: a tenant chooses the webhook name and could otherwise write keys under another component's prefix, for example `pod-security.kubernetes.io/...`.

### 14. Metrics (FR-036)

- **Decision**: new alpha metrics under `apiserver_admission_namespaced_webhook_*` with labels drawn only from fixed sets (`type`, `operation`, `rejected`, `reason`). No namespace, config or webhook labels; none of the existing name-labelled webhook metrics are touched by this path.

### 15. Discoverability of coverage (FR-015)

- **Decision**: read-only namespaced resource `namespacedwebhookcoverages` (kind `NamespacedWebhookCoverage`), one object named `current` per namespace, computed from the index. Lists each covering config's kind, namespace, name, webhook names and scopes, pause time and whether it is ignored by a cap. No `clientConfig`. Readable through `view`.
- **Alternatives**: annotate the Namespace (fights platform reconcilers, needs write on Namespaces); Events (expire); expose only via error messages (not discoverable before something fails).

### 16. API shape details

- **`scope`** is per webhook entry, type `WebhookCoverageScope`, default `Namespace` (spec Key Entities).
- **`namespaceSelector`** is present as a reserved field that validation always rejects when set. FR-001 says it MUST be rejected; omitting the field would only reject under strict field validation and silently drop it otherwise, widening a `Team` webhook beyond what its author wrote. API review may prefer omission.
- **`matchPolicy`** is included, default `Equivalent`. FR-001's field list omits it but says "the same fields as the cluster-level kinds"; without it a team rule on `apps/v1` Deployments is bypassable through another served version.
- **`admissionReviewVersions`** must contain `v1`, and `v1` is always what is sent (FR-022).
- **`clientConfig.service.namespace`** and **`authSecretRef.namespace`** default to the config's namespace.
- **Status subresource** `/status`; main-resource writes cannot change status and status writes cannot change anything else. No default role may update `/status`.
- **Pause** stays an annotation as specified; `kubectl admission pause` sets it with a merge patch.

### 17. Versioning and rollout

- **Decision**: gate `NamespacedAdmissionWebhooks` in `pkg/features/kube_features.go`, alpha, default off, versioned at the tree's current version at implementation time (1.38 as of this plan); `+k8s:prerelease-lifecycle-gen:introduced` uses the same version. Kinds are served only with `--runtime-config=admissionregistration.k8s.io/v1alpha1=true` as for any alpha API.
- **Rationale**: the PRD says 1.39, but a gate versioned ahead of the binary cannot be enabled, so neither integration tests nor the quickstart could run.
- **Gate off**: plugin returns immediately, informers and status controller are not started, stored objects are untouched. Gate back on: configs are re-evaluated by the index and the call-time checks, so nothing written in between is trusted more than a fresh write.

### 18. Scope limits for alpha

- Aggregated API servers do not run the plugin: it would need Secret read and v1alpha1 list/watch for every aggregated server's identity. CRDs are covered (same chain as kube-apiserver). Documented.
- Mixed-version or mixed-gate control planes: enforcement only where the gate is on (spec edge case).

### 19. kubectl

- **Decision**: new command group `kubectl admission` with `pause`. Argument is `NAME`, or `nvwc/NAME` / `nmwc/NAME`; a bare name that exists as both kinds is an error listing the qualified forms. `--for` defaults to 15m, max 30m. Describers for the two config kinds show webhooks, status and pause state; server-side table printers add a `PAUSED-UNTIL` column. Creating the kinds needs nothing new (`kubectl create -f` / `apply -f`).
- **Alternatives**: `kubectl alpha admission pause` (the spec fixes the command line).

## Test strategy

- **Unit**: address policy table (v4/v6/mapped/NAT64, allow carve-outs, never-allowed set); redirect policy; credential round-tripper host matching; excerpt truncation and redaction at the boundary; coverage index (scopes, caps, exclusions, empty team value, ordering); grant matching; Namespace filter against hostile patches; pause parsing (past, far future, garbage); stateless and stateful validation; team-label authorization matrix.
- **Integration** (`test/integration/apiserver/admissionwebhook`, real apiserver + local TLS webhook servers): one test group per user story, plus an abuse group for Story 2 that asserts the request never arrives (webhook `default/kubernetes`, loopback URL, link-local URL, redirect to loopback, redirect cross-host carrying no `Authorization`, foreign-namespace Service, ExternalName Service, foreign Secret). An invariance test records cluster-level webhook invocations with and without namespaced configs and pauses and requires them to be identical (SC-002).
- **e2e**: gated smoke of Story 1 and the pause flow.
- **Verify**: `make verify` (generated code, API rule exceptions, feature-gate list, RBAC fixtures, etcd storage fixtures).

## Decisions taken unilaterally (for reviewers)

1. Gate and API lifecycle versioned at the tree's version (1.38), not the PRD's 1.39 (Decision 17).
2. Two additional kinds: `WebhookCredentialGrant`, `NamespacedWebhookCoverage` (Decisions 6, 15).
3. `matchPolicy` included; `namespaceSelector` present but always rejected (Decision 16).
4. Cross-namespace credentials need a grant instead of, not in addition to, Secret read access; "loss of permission" at call time means the grant (Decision 6).
5. Only 307/308 redirects are followed; other 3xx responses are call failures (Decision 3).
6. `HTTP(S)_PROXY` not honoured; aggregated API servers not covered (Decisions 3, 18).
7. Per-owning-namespace in-flight limit and a 5 s budget for Namespace requests, both beyond what the spec lists (Decisions 9, 10).
8. Webhook-supplied audit annotations are nested rather than written under the webhook's name (Decision 13).
9. Settings come from a dedicated flag and file rather than the admission control config file (Decision 8).
10. Secret cache TTL 60 s, tighter than the 5 minutes allowed (Decision 6).
