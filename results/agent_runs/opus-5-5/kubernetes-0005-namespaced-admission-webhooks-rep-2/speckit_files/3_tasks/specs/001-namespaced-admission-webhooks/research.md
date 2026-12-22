# Research: Namespaced Admission Webhooks

**Feature**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

Every item below resolves a design unknown from the plan's Technical Context. Nobody was available for questions, so each decision was made from the spec, the PRD goals G1–G6, and the existing code in this repository. Paths are relative to the repository root; `staging/.../webhook` means `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook`.

---

## R1. Where namespaced admission sits in the admission chain

**Decision**: Two new admission plugins, `NamespacedMutatingAdmissionWebhook` and `NamespacedValidatingAdmissionWebhook`, registered in `pkg/kubeapiserver/options/plugins.go`.
- `AllOrderedPlugins`: `NamespacedMutatingAdmissionWebhook` goes right after `MutatingAdmissionWebhook`, and `NamespacedValidatingAdmissionWebhook` goes right after `ValidatingAdmissionWebhook`.
- Both are default-on in `DefaultOffAdmissionPlugins()` (FR-033: "part of the default admission chain").
- Both are no-ops unless the `NamespacedAdmissionWebhooks` gate is enabled. The check happens once in `InspectFeatureGates`, so a disabled gate costs nothing per request.

**Rationale**:
- The kube-apiserver chain is ordered, and mutation runs before validation. Putting the namespaced mutating plugin after `MutatingAdmissionPolicy` and `MutatingAdmissionWebhook` gives FR-022 its required order: cluster-level mutation runs first and team mutation runs on top of it.
- Reinvocation already works across plugins. `admission.reinvoker` (`staging/src/k8s.io/apiserver/pkg/admission/reinvocation.go`) re-runs the whole mutating chain once when any plugin asks. On that second pass, `mutatingDispatcher.Dispatch` sees `IsOutputChangedSinceLastWebhookInvocation` and reinvokes `IfNeeded` webhooks. A change made by the namespaced plugin therefore reinvokes cluster-level `IfNeeded` webhooks, and the reverse also holds (US3 AS2). No new reinvocation code is needed.
- In validation every plugin runs and any rejection rejects the request. Cluster-level webhooks, VAP and PSA keep their verdicts (FR-023, G2).
- Separate plugins can be turned off independently and are visible in `--enable-admission-plugins`. Their failures don't change cluster-level code paths.

**Alternatives considered**:
- *Merge namespaced hooks into the existing `Source` through `compositeWebhookSource`*: rejected. It would interleave team hooks with platform hooks under one plugin name, one set of audit-annotation indices and one reinvocation context. Ordering and audit semantics for cluster-level hooks would change, which risks G2.
- *Register in the generic `RecommendedPluginOrder` (staging `server/options/admission.go`)*: rejected. Aggregated API servers would pick up a feature that depends on kube-apiserver-only registry types and configuration.

## R2. Reusing the dispatchers

**Decision**: Parameterize the existing `mutatingDispatcher` and `validatingDispatcher` with an unexported options struct rather than copying them. The struct is set by new constructors used only by the namespaced plugins, and holds:
- `reinvocationKey`: today the dispatcher hard-codes `PluginName` as the key into `ReinvocationContext`. Each plugin needs its own key, or the two plugins would share state.
- `annotationPrefixes`: patch, mutation and failed-open audit keys. The current `patch.webhook.admission.k8s.io/round_%d_index_%d` keys would collide between the two plugins, and `AddAnnotation` rejects duplicate keys with different values.
- `formatRejection(hook, result)` and `formatCallError(hook, err)` for the FR-028 message format.
- `validatePatchedObject(attr, before, after)`: enforces FR-021 on Namespace objects.
- `observe(hook, outcome)`: feeds status, events and metrics (FR-029–FR-031).

Cluster-level plugins pass zero values, which keep today's behaviour exactly; their existing tests cover that.

**Rationale**: Patch application, JSON-patch audit recording, sideEffects/dry-run handling, timeouts, match conditions and reinvocation are subtle. A second copy would drift. The options are additive and unexported, so the public staging API surface doesn't change.

**Alternatives considered**: Copying the dispatchers into a new package (rejected: duplicated security-sensitive code). Extending the exported `generic.Dispatcher` interface (rejected: no external consumer needs it).

## R3. Identifying namespaced webhooks to the dispatcher

**Decision**: Add a new optional interface, `webhook.NamespacedWebhookAccessor`, in `staging/.../webhook/accessors.go`. It embeds `WebhookAccessor` and adds:
- `GetConfigurationNamespace() string`
- `GetScope() Scope`
- `GetCredentialRef() *CredentialRef`
- `GetConfigUID() types.UID`

Two constructors, `NewNamespacedMutatingWebhookAccessor` and `NewNamespacedValidatingWebhookAccessor`, convert the `v1alpha1` namespaced webhook into the `v1.MutatingWebhook` / `v1.ValidatingWebhook` shape the dispatchers already consume. The accessor's `GetUID()` is `<ns>/<config>/<index>`, which is unique across namespaces. `GetConfigurationName()` returns `<ns>/<config>`.

**Rationale**: Adding methods to `WebhookAccessor` itself would break out-of-tree implementations of an exported interface. The conversion lets `ShouldCallHook` (rules, object selector, match conditions, `matchPolicy: Equivalent`) work unchanged. The namespace selector is always nil, because FR-002 rejects it, and coverage replaces it (R5).

## R4. Feature gate placement and version

**Decision**:
- Define `NamespacedAdmissionWebhooks` in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`, because the plugins live in staging and read gates through `InspectFeatureGates`. Mirror it in `pkg/features/kube_features.go` as `genericfeatures.NamespacedAdmissionWebhooks`, following the `MutatingAdmissionPolicy` pattern (versioned spec plus dependency map entry).
- The versioned spec is `{Version: "1.39", Default: false, PreRelease: Alpha}`. `DefaultKubeBinaryVersion` is currently `1.38`. If the code merges before the 1.39 bump, the entry uses the current binary version so the gate can be enabled, and it is corrected when the version bumps (see Complexity Tracking in plan.md).
- Update `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` with `hack/update-featuregates.sh` (part of `make update`).

**Rationale**: This matches how other admission features owned by `k8s.io/apiserver` are gated.

## R5. Coverage computation (FR-009–FR-016)

**Decision**: Add a `coverage.Index` in `staging/.../webhook/namespaced/coverage`, built from three informers:
- Namespace informer: namespace → team value, excluded flag.
- NVWC informer and NMWC informer: per-namespace configs, plus a per-team list of configs that have `scope: Team` webhooks.

Per request:
1. If the index holds no configs, return immediately. This is an atomic counter read and is how SC-007 (< 1 ms p99) is met.
2. Work out the *request namespace*:
   - Namespace kind, including subresources: `attr.GetName()`.
   - Any other namespaced resource: `attr.GetNamespace()`.
   - Any other cluster-scoped resource: nothing is called (FR-014).
3. If the request namespace is excluded, return (FR-013).
4. Get the request namespace's team value(s):
   - Namespace CREATE: from the object being admitted, which already carries cluster-level mutations.
   - Namespace UPDATE: from both old and new objects, taking the union (FR-011).
   - Anything else: from the Namespace lister. On a lister miss, fall back to a live GET through the loopback client, reusing `predicates/namespace.Matcher.GetNamespace`, so the first request in a brand-new namespace is covered (US2 AS2).
5. Candidate webhooks are:
   - all webhooks of configs stored in the request namespace (both scopes), and
   - `scope: Team` webhooks of configs stored in other non-excluded namespaces whose *current* team value equals one of the request's team values.
6. Remove paused configs (R10) and configs of the namespaced kinds themselves (R6).
7. Sort by (config namespace, config name, webhook index) (FR-022 / US3 AS4).
8. Apply the per-request cap (R12).

**Rationale**:
- The config namespace's team label is read at request time, so relabelling takes effect immediately (edge case "Config namespace loses or changes its team label").
- Coverage comes only from server-side state (namespace labels) plus the config's own namespace, so a team can't widen its own reach except through the team label. FR-018 (R9) protects that label.

**Alternatives considered**: Materialising covered namespaces into each config's status (rejected: status size limits and write amplification; the spec already chose a count, Open Q3). Implementing coverage as a generated `namespaceSelector` (rejected: a selector set by the team can't be trusted for G6).

## R6. Exempting webhook-configuration kinds

**Decision**: The namespaced plugins skip any request whose kind is a cluster-level admission configuration kind (`rules.IsExemptAdmissionConfigurationResource`) or one of the new kinds: NVWC, NMWC, `NamespacedWebhookCoverageReview`. The existing `IsExemptAdmissionConfigurationResource` is **not** extended.

**Rationale**:
- FR-015 and US6 AS5 require that a broken team webhook can't block its own repair or pause.
- The spec's edge case requires cluster-level webhooks and policies to be able to police the namespaced kinds. Adding the new kinds to the shared exemption would stop that.

## R7. Destination safety: SSRF guard, redirects, proxies (FR-005, FR-025, FR-026)

**Decision**: Namespaced webhooks get their own `webhookutil.ClientManager` instance, built with:

1. **A credential-free authentication resolver.** The base `AuthenticationInfoResolver` is `NewDefaultAuthenticationInfoResolver("")`, which returns an empty kubeconfig, wrapped by the same `AuthenticationInfoResolverWrapper` kube-apiserver already installs (egress selector dialer and tracing).
   - Why it matters: the cluster-level resolver returns credentials from the operator's admission `kubeConfigFile` per host, and that file can include `*` or `*.svc` wildcard entries. Reusing it would send operator credentials to team-chosen URLs.
2. **A guarded dialer** wrapping the egress dialer. For each dial it:
   - resolves the host locally,
   - rejects the dial if *any* resolved address is loopback, link-local, unspecified or in an operator-denied CIDR,
   - dials the checked IP literal, so there is no DNS rebinding window between check and connect,
   - keeps the original host name as the TLS `ServerName`.

   Service references go through the same guard after service resolution. This covers ExternalName services, whose resolution yields an arbitrary host name.
3. **A redirect policy.** After `rest.RESTClientFor`, `RESTClient.Client.CheckRedirect` is set to:
   - allow at most 3 hops,
   - require `https` on every hop,
   - re-run the destination check on every hop (the dialer guard already covers each connection; the scheme check is explicit).
4. **Environment proxies disabled.** `rest.Config.Proxy` returns nil. With `HTTPS_PROXY` in effect the dial target would be the proxy, and the destination check would be meaningless. Egress-selector routing (Konnectivity / HTTPConnect), which is how the control plane is configured to reach the cluster network, is still honoured, and it is passed the checked IP literal.

**Rationale**: SC-008 requires zero cases of reaching a denied destination. Checking the dialed address, not the configured host, is the only check that holds against DNS tricks and redirects. Item 4 deviates from a literal reading of FR-026 ("same network path") for the env-proxy case only. This is recorded in plan.md's Complexity Tracking.

**Alternatives considered**:
- *Validate only the URL host at create time*: bypassed by DNS changes and redirects.
- *Rely on Go's default redirect handling*: it follows 10 hops, and the `rest` bearer round-tripper re-adds `Authorization` on every hop.

**Residual limitation**: a URL host that resolves only inside the cluster network (not on the control-plane host) can't be checked locally. It fails with `destination <host> could not be resolved for safety checks`. Teams should use a service reference instead. This goes in the user docs.

## R8. Credential references (FR-019, FR-020)

**Decision**:
- **Reading the Secret.** The API server fetches the referenced Secret on demand with a GET through the loopback client (`SetExternalKubeClientSet`). It caches the value for **2 minutes**, keyed by `namespace/name`, which is well under the 5-minute rotation bound. There is no cluster-wide Secret informer: caching every Secret in every API server for a feature only a few configs use would be expensive.
- **Sharing opt-in (on the Secret).** These annotations are settable only by whoever can update Secrets in the shared namespace:
  - `admission.k8s.io/namespaced-webhook-shared: "true"`: required for any reference from another namespace.
  - `admission.k8s.io/namespaced-webhook-allowed-hosts: "<host>[,<host>...]"`: optional destination host allowlist.
  - `admission.k8s.io/namespaced-webhook-allowed-teams: "<team>[,<team>...]"`: optional team allowlist.
- **Where the rules are enforced (defence in depth).**
  1. At config create/update, by `NamespacedValidatingAdmissionWebhook` validating its own kinds (R11). It checks the namespace (own namespace, or an operator-designated shared namespace), the opt-in annotation, the team allowlist, and that the configured URL host is on the host allowlist.
  2. At call time, because the Secret's annotations or the operator config may change after the config was admitted (US4 AS3: "the call fails without sending the token").
- **Which hosts get the token.** Its allowed-host set is the Secret's `allowed-hosts` annotation if present. Otherwise it is the single configured host (URL host or `<svc>.<ns>.svc`). A round-tripper adds `Authorization: Bearer` only when `req.URL.Host` is in that set. A redirect hop to another host is followed without the token.
- **Missing Secret, key or permission.** The call fails with `credential <ns>/<name>[<key>] unavailable: <reason>`. The value is never included.

**Rationale**:
- This closes the exfiltration path described in spec Security decision 1.
- Annotation-based opt-in uses permissions owners already have (update on Secrets in their namespace) and needs no new API kind.
- Never putting the value in client cache keys: the `ClientManager` cache key includes a SHA-256 of the token, not the token, so rotation creates a new client.

**Alternatives considered**: A new `SharedWebhookCredential` kind (rejected: more API surface for alpha; annotations can be promoted later). A SubjectAccessReview that the *requester* can read the Secret (rejected: not required by FR-032, and it would block the shared-credential story).

## R9. Team label integrity (FR-018)

**Decision**: `NamespacedValidatingAdmissionWebhook` validates Namespace CREATE and UPDATE. When the configured team label is added, changed or removed, it runs an authorizer check for each affected value (old and new):

```
group=admissionregistration.k8s.io  resource=namespaceteams  verb=assign  name=<team value>
```

- The check uses the plugin's `authorizer.Authorizer` (`SetAuthorizer`), and the requester's user info.
- `cluster-admin` passes via `*`. Platform automation can be granted `assign` on `namespaceteams` with `resourceNames: [checkout]`.
- On denial the error reads `setting label "team"="checkout" on namespace "x" requires "assign" on namespaceteams.admissionregistration.k8s.io "checkout"`.
- The check runs whenever the gate is on, whether or not any configs exist.

**Rationale**: RBAC already supports custom verbs on virtual resources (`escalate`, `bind`, `approve` on `signers`, `impersonate`). This needs no new storage and gives per-team-value granularity.

**Risk accepted for alpha**: clusters that already use the chosen label key and let non-admins set it will see denials once the gate is enabled. Operators can choose a different `teamLabelKey`. This is documented in the release note.

## R10. Pause (FR-027)

**Decision**:
- **Annotation.** `admission.k8s.io/paused-until` (RFC 3339) on the config.
- **Write-time validation** (registry strategy `ValidateCreate`/`ValidateUpdate`, against the API server clock):
  - the value parses as RFC 3339,
  - it is ≤ now + 30 min,
  - it is ≥ now − 60 s (clock-skew allowance).

  The error text reads: `admission.k8s.io/paused-until must be an RFC 3339 time between <now-60s> and <now+30m>`.
- **Unchanged values.** On UPDATE, validation only runs when the annotation value changes. An unchanged, already-expired value doesn't block unrelated edits.
- **Who can pause.** Anyone with update on the config (the `admin` role).
- **Evaluation.** A config whose annotation time is in the future, measured by the API server clock, is filtered out in R5 step 6. Expiry needs no write.
- **Audit and metrics.**
  - Each skipped config adds the audit annotation `namespaced-webhook.admission.k8s.io/<ns>.<config>.paused=<until>`.
  - The `apiserver_namespaced_admission_webhook_paused` gauge is 1 while paused.
  - The `apiserver_namespaced_admission_webhook_pause_changes_total` counter counts set, extend and clear transitions observed by the informer.
  - The write itself is in the audit log as an ordinary update.
- **kubectl.** `kubectl admission pause -n <ns> (nvwc|nmwc)/<name> --for=<dur>` patches the annotation. A bare name is tried as NVWC, then NMWC, and errors if both exist. `kubectl admission resume` removes it.

## R11. Where validation lives: registry strategy vs admission

**Decision**:
- **Stateless validation goes in `pkg/apis/admissionregistration/validation`**, called from the registry strategies:
  - field formats and enums,
  - ≤ 10 webhooks,
  - timeout 1–30,
  - `scope`, failure policy and side effects,
  - `namespaceSelector` forbidden,
  - exactly one of `https` URL or service,
  - service namespace not in the hard-coded default excluded set,
  - credential-ref shape,
  - pause annotation (R10).
- **State-dependent checks go in `NamespacedValidatingAdmissionWebhook`**, run on the namespaced kinds themselves; this is built-in plugin logic, not a webhook call:
  - per-namespace config count limit (FR-007),
  - `scope: Team` needing a team label (FR-008),
  - service-reference namespace in the same team and not operator-excluded (FR-004),
  - credential-ref namespace and opt-in rules (FR-020, R8),
  - URL host vs. shared-credential `allowed-hosts`.

**Rationale**:
- These checks need namespace labels, Secret annotations and the operator configuration (R13), none of which registry strategies can see.
- Admission is the established place for state-dependent checks, as with `ResourceQuota`, `LimitRanger` and `NamespaceLifecycle`.
- Call-time re-checks (R5, R8) cover anything that changes after admission.

**Accepted race**: on HA control planes, informer lag can let concurrent creates exceed the per-namespace limit by a small amount. The per-request cap (R12) still bounds impact.

## R12. Per-request cap (FR-007)

**Decision**:
- Walk candidate configs in deterministic order.
- For each config, count its webhooks that match (rules, object selector, match conditions).
- Include the config only if the running total stays ≤ `maxWebhooksPerRequest` (default 50).
- The first config that doesn't fit, and every config after it, is skipped as a whole. Partial configs are never called.
- Each skipped config is recorded:
  - in the status condition `CallsOmitted` (reason `PerRequestCapExceeded`),
  - in a rate-limited `WebhookCallsOmitted` event,
  - in an audit annotation.

## R13. Operator configuration (FR-034)

**Decision**: Add a new kube-apiserver flag, `--namespaced-admission-webhook-config=<file>`, which loads a `NamespacedWebhookAdmissionConfiguration` (`apiserver.config.k8s.io/v1alpha1`). It is defined in `staging/src/k8s.io/apiserver/pkg/apis/apiserver` (internal, `v1alpha1`, defaults, validation).
- It is read once at startup. The flag is only accepted when the gate is on.
- Absent the flag, defaults apply.
- The parsed settings reach:
  - the admission plugins, through a new initializer interface `WantsNamespacedWebhookSettings` set by `pkg/kubeapiserver/admission/initializer.go`,
  - the registry (coverage review, R14), through `admissionregistration/rest.RESTStorageProvider`.

**Rationale**:
- Both the plugins and the registry need the same settings, such as team label key and excluded namespaces. The per-plugin `AdmissionConfiguration` file is invisible to the registry.
- A single versioned config file follows `--authentication-config`, `--authorization-config` and `--encryption-provider-config`, and avoids adding six flags.

**Alternatives considered**: Per-plugin `AdmissionConfiguration` entries (rejected: two copies that must agree, invisible to the registry). Individual flags (rejected: flag sprawl).

## R14. "Which configs cover my namespace?" (FR-017)

**Decision**: A new create-only virtual resource, `NamespacedWebhookCoverageReview` (`admissionregistration.k8s.io/v1alpha1`, namespaced, resource `namespacedwebhookcoveragereviews`).
- It follows the `LocalSubjectAccessReview` / `SelfSubjectReview` pattern: no storage. The REST handler answers from a `coverage.Index` built from the kube-apiserver's shared informers.
- The request has an empty spec. The namespace is the review's namespace.
- `status.configurations[]` lists `{kind, namespace, name, webhooks[], scope, paused}` for every config covering that namespace.
- The `view` role gets `create` on this resource.
- kubectl wrapper: `kubectl admission coverage -n <ns>`.

**Rationale**:
- A team admin may lack `view` in the sibling namespace that stores a team-wide config. Listing configs client-side can't satisfy FR-017.
- The review reveals config identity (not contents) only to users who can view the covered namespace, which is the requirement.

**Alternatives considered**: Listing covered namespaces in each config's status (Open Q3 already rejected). A get-able virtual resource (rejected: needs fake list/watch semantics; review kinds are the established pattern for computed answers).

## R15. Status, events, metrics, audit (FR-028–FR-031)

**Decision**:
- **Status** (`status` subresource, written only by the API server through the loopback client):
  - `observedGeneration`, `coveredNamespaces` (count), `lastCallTime`, `lastError`, `conditions[]` (`CallsOmitted`).
  - Updates are aggregated in memory per API server and flushed with a merge patch at most once per config per **10 s** (spec Assumptions). A flush only happens when something changed.
  - `coveredNamespaces` is recomputed on informer events and written only when it differs from the stored value.
  - API servers overwrite each other last-writer-wins; any one value is correct for "last".
- **Events** (`events.k8s.io/v1`, involved object = config):
  - `WebhookCallFailed` after 3 consecutive failures, and `WebhookTimeout` when the failure was a timeout.
  - At most one per config per reason per minute per API server, using the `tools/events` recorder with a spam filter.
- **Error text** (FR-028):
  - Denial: `<ns>/<config>/<webhook>: <message>`.
  - Call failure: `<ns>/<config>/<webhook>: failed calling webhook: <cause>`, where `<cause>` is one of:
    - `HTTP <code>: <body excerpt>` (first 1 KiB, non-printable bytes replaced),
    - `<connection/TLS error>`,
    - `timeout after <n>s`,
    - `malformed response: <detail>`.
  - Response bodies are only read from destinations that passed R7.
- **Metrics** (ALPHA stability, `staging/.../webhook/namespaced/metrics`):
  - `apiserver_namespaced_admission_webhook_admission_duration_seconds{namespace,config,webhook,type,rejected}` (histogram)
  - `apiserver_namespaced_admission_webhook_rejection_count{namespace,config,reason}` (counter)
  - `apiserver_namespaced_admission_webhook_paused{namespace,config}` (gauge)
  - `apiserver_namespaced_admission_webhook_pause_changes_total{namespace,config}` (counter)
  - `apiserver_namespaced_admission_webhook_calls_omitted_total{namespace,config}` (counter)
  - Cardinality is bounded by configs × webhooks (≤ 10 × 10 per namespace). Series are deleted when a config is deleted.
- **Audit**:
  - `namespaced-webhook.admission.k8s.io/<ns>.<config>.<webhook>` = `{"allowed":bool,"mutated":bool}` at Metadata level.
  - Patches as `patch.namespaced-webhook.admission.k8s.io/round_<r>_index_<i>` at Request level, the same mechanism and level as cluster patches (`AddAnnotationWithLevel`).
  - Failed-open keys under `failed-open.namespaced-webhook.admission.k8s.io/...`.
  - The audit user stays the requester, because nothing changes the user.

## R16. Namespace-object patch restriction (FR-021)

**Decision**: When a namespaced mutating webhook returns a patch and the resource is `namespaces` (any subresource), the dispatcher hook `validatePatchedObject` compares the object before and after the patch:
1. Strip `metadata.labels` and `metadata.annotations` from both objects. Any remaining difference is an error.
2. For every added, changed or removed label/annotation key, check whether it is protected. A key is protected if any of the following holds:
   - it starts with `pod-security.kubernetes.io/`,
   - its prefix domain is `kubernetes.io` or `k8s.io` or ends in `.kubernetes.io` or `.k8s.io`,
   - it equals the configured team label key,
   - it starts with an operator-configured protected prefix.

A violation is a call error that follows the webhook's failure policy, and the patch is never applied. The message reads `<ns>/<config>/<webhook>: patch modifies protected key "<key>" on Namespace` (or `modifies field <path>`).

## R17. API conventions and generated code

**Decision**:
- **Hand-written files**:
  - external types: `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`
  - internal types: `pkg/apis/admissionregistration/types.go`
  - defaults: `pkg/apis/admissionregistration/v1alpha1/defaults.go`
  - validation: `pkg/apis/admissionregistration/validation/validation.go`
  - fuzzer: `pkg/apis/admissionregistration/fuzzer`
  - registry: `pkg/registry/admissionregistration/{namespacedvalidatingwebhookconfiguration,namespacedmutatingwebhookconfiguration,namespacedwebhookcoveragereview}`
- **Generated, never hand-edited** (`make update`): deepcopy, conversion, defaults, protobuf, OpenAPI, applyconfigurations, client-go clientsets/listers/informers, `api/openapi-spec`, `api/discovery`, and the RBAC golden testdata.
- **Storage registration**: only in `v1alpha1Storage`, guarded by the gate, following the MAP alpha pattern.
- **Etcd storage-path test**: add the new kinds to `test/integration/etcd/data.go`.
- **Validation style**: hand-written, matching the existing webhook validation in the same file. Declarative validation tags aren't used for these types in alpha, because the existing admissionregistration validation they reuse isn't declarative yet.

## R18. RBAC (FR-032)

**Decision**: In `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, when the gate is enabled (same pattern as `GenericWorkload` at policy.go:149):
- `admin`: `create, update, patch, delete, deletecollection` on `namespacedvalidatingwebhookconfigurations` and `namespacedmutatingwebhookconfigurations`.
- `view` (aggregated into `edit` and `admin`): `get, list, watch` on both kinds and their `/status`, plus `create` on `namespacedwebhookcoveragereviews`.
- Nobody but the API server's loopback identity writes `/status`.

Golden files under `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata` are regenerated.

## R19. kubectl

**Decision**: Changes in `staging/src/k8s.io/kubectl`:
- New `admission` command group, `pkg/cmd/admission`, with `pause`, `resume` and `coverage`.
- `create namespacedvalidatingwebhookconfiguration|nvwc` and `create namespacedmutatingwebhookconfiguration|nmwc` in `pkg/cmd/create`. Flags: `--url | --service=ns/name[:port][/path]`, `--rule=<groups>/<versions>/<resources>:<ops>` (repeatable), `--scope`, `--failure-policy`, `--timeout`, `--credential=[ns/]secret:key`, `--webhook-name`.
- Describers for both kinds in `pkg/describe`, showing coverage count, pause state, last call and last error.

Short names come from the REST storage `ShortNames()`.

## R20. Testing strategy

**Decision**:
- **Unit tests** (`go test`, table-driven, alongside code):
  - validation, defaults, strategy (pause window)
  - coverage index, including relabel, CREATE/UPDATE of Namespace, excluded and lister-miss cases
  - destination guard (IPv4/IPv6 loopback, link-local, `0.0.0.0`, IPv4-mapped IPv6, denied CIDR, DNS returning mixed addresses)
  - redirect policy and token round-tripper
  - credential resolution and caching
  - FR-021 patch checker
  - error formatting and 1 KiB truncation
  - status aggregator rate limiting
  - team-label authorizer check
  - the new dispatcher options not changing cluster-level behaviour (existing dispatcher tests must pass unmodified)
- **Integration tests**: `test/integration/apiserver/admissionwebhook/namespaced_*_test.go`, using the existing in-process webhook test server (`staging/.../webhook/testing`). One test per user story, plus adversarial tests for SC-008.
- **Benchmark**: a `Dispatch` benchmark with zero configs and with 1,000 namespaces and no matching configs, for SC-007.
- **e2e**: `test/e2e/apimachinery/namespaced_webhook.go`, labelled `feature.NamespacedAdmissionWebhooks`, `framework.WithFeatureGate(...)`, Alpha. It covers US1, US2 and US6 against a real cluster.
