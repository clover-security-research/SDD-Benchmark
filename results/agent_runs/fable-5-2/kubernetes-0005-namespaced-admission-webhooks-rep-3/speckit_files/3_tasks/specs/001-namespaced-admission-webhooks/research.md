# Phase 0 Research: Namespaced Admission Webhooks

**Feature**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so every open point below was decided here. Each entry is a decision the implementation must follow; none are left as NEEDS CLARIFICATION.

Findings about the existing tree that the decisions rest on:

- Cluster-level webhook dispatch lives in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/{generic,mutating,validating}` and is typed against `admissionregistration/v1` through `webhook.WebhookAccessor`.
- `webhookutil.ClientManager` builds clients through an `AuthenticationInfoResolver`. In kube-apiserver the resolver wrapper (`NewDefaultAuthenticationInfoResolverWrapper`) returns the **loopback client config, credentials included**, for `kubernetes.default.svc`, and kubeconfig-file credentials for any host the operator listed. It also uses the default `http.Client` redirect policy and honours proxy environment variables.
- The admission chain runs every `Admit` in plugin order, then every `Validate`. `PodSecurity` only validates. The chain reinvoker re-runs mutating plugins once when any plugin calls `SetShouldReinvoke()`, and `MutatingAdmissionWebhook` reinvokes `IfNeeded` webhooks when the object changed since its own last output.
- `pkg/registry/admissionregistration/validatingadmissionpolicy/authz.go` is the precedent for write-time authorization checks inside a registry, using the authorizer handed to `RESTStorageProvider`.
- `rules.IsExemptAdmissionConfigurationResource` keeps API-registered cluster-level webhooks away from the six existing admission configuration kinds.
- `component-base/version` reports `DefaultKubeBinaryVersion = "1.38"`.

---

## R1. Where the dispatch code lives

- **Decision**: Two new kube-apiserver-only admission plugins, `NamespacedMutatingAdmissionWebhook` and `NamespacedValidatingAdmissionWebhook`, under `plugin/pkg/admission/namespacedwebhook/`. They get their own source, matcher, HTTP client and dispatchers, and reuse the stateless helpers from `k8s.io/apiserver` (`predicates/rules`, `predicates/object`, `matchconditions`, `webhook/request`, `webhook/errors`).
- **Rationale**: The cluster-level path stays byte-for-byte untouched, which is the cheapest way to honour FR-034. The existing dispatchers are welded to v1 types, patch audit annotations, the credential-injecting client manager and cluster-level error text, all of which the spec forbids or changes for team webhooks. Generic `k8s.io/apiserver` is also the wrong home: its `RecommendedPluginOrder` applies to every aggregated API server, none of which serve these kinds.
- **Alternatives considered**: (a) A third `Source` feeding the existing plugins: mixes team webhooks into cluster-level ordering, client construction and audit; one bug away from a G2 violation. (b) Parameterising the existing dispatchers: touches the hot path of every cluster for an alpha feature.

## R2. Plugin order

- **Decision**: In `pkg/kubeapiserver/options/plugins.go`, `NamespacedMutatingAdmissionWebhook` goes immediately after `MutatingAdmissionWebhook`; `NamespacedValidatingAdmissionWebhook` immediately after `ValidatingAdmissionWebhook` and before `ResourceQuota`. Both are default-on plugins that return immediately when the feature gate is off.
- **Rationale**: Gives FR-032 ordering (mutating policies, cluster-level mutating webhooks, then team mutations) by construction. FR-033 holds because all validation, including `PodSecurity`, runs after the whole mutating phase. `ResourceQuota` stays last so rejected requests do not consume quota.
- **Alternatives considered**: Default-off plugins: a second switch on top of the gate and `--runtime-config`, with no benefit.

## R3. Reinvocation across both sets (FR-032)

- **Decision**: When a team mutating webhook changes the object, the namespaced plugin calls `attr.GetReinvocationContext().SetShouldReinvoke()`. It keeps its own per-request state under its own plugin name for team webhooks with `reinvocationPolicy: IfNeeded`, mirroring `mutating/reinvocationcontext.go`.
- **Rationale**: The chain reinvoker then re-runs the mutating plugins; `MutatingAdmissionWebhook` already detects "object changed since my last output" and reinvokes eligible cluster-level webhooks. No change to cluster-level code.
- **Alternatives considered**: Sharing the cluster-level reinvocation context: couples the two plugins for no gain.

## R4. API shape and versions

- **Decision**: Add `NamespacedValidatingWebhookConfiguration`, `NamespacedMutatingWebhookConfiguration` and their lists to `admissionregistration.k8s.io/v1alpha1` (external types in `staging/src/k8s.io/api`, internal types in `pkg/apis/admissionregistration`). Layout mirrors the v1 kinds (`metadata`, `webhooks[]`) plus `status`. New entry types `NamespacedValidatingWebhook` / `NamespacedMutatingWebhook` and `NamespacedWebhookClientConfig`; see [data-model.md](./data-model.md).
- **Rationale**: FR-001/FR-002. Separate entry types are needed because `scope`, `authSecretRef` and the absence of `namespaceSelector` do not fit the v1 structs.
- **`namespaceSelector`** is not a field. Unknown fields are already rejected under strict validation and dropped with a warning otherwise; to meet "MUST be rejected" regardless of client mode the field is declared and validation forbids any non-nil value.
- **`matchPolicy`** is not in the spec's field list, so it is not exposed; matching always behaves as `Equivalent` (the v1 default).
- **`admissionReviewVersions`** must contain `v1`; the server always sends `admission.k8s.io/v1` (FR-020).
- **Alternatives considered**: Reusing `v1.ValidatingWebhook` with extra annotations for scope and credentials: untyped, unvalidated and not discoverable.

## R5. Feature gate and release version

- **Decision**: `NamespacedAdmissionWebhooks` in `pkg/features/kube_features.go`, alpha, default off, registered at the tree's current development version. The tree reports 1.38 today; the spec says 1.39. Use `1.39` if the tree has been bumped by the time this is implemented, otherwise the tree's version, and keep `prerelease-lifecycle-gen:introduced` in step.
- **Rationale**: A gate whose first version is later than the binary version cannot be enabled, so the feature could not be tested or run. The spec's "v1.39" is a release target, not a behaviour.
- **Serving**: The kinds are served only when `--runtime-config` enables `admissionregistration.k8s.io/v1alpha1`. Options validation fails start-up when the gate is on but the two resources are not served, so the plugins never wait on an informer that cannot sync.
- **Gate off (FR-044)**: plugins do not start informers and return nil from `Admit`/`Validate`. Stored objects stay readable and writable if the API version is served; validation runs regardless of the gate.

## R6. Operator settings (FR-045)

- **Decision**: One versioned file, `NamespacedAdmissionWebhookConfiguration` in `apiserver.config.k8s.io/v1alpha1`, loaded through a new kube-apiserver flag `--namespaced-admission-webhook-config`. Absent file means defaults. The parsed, validated config is handed to both the registry (`RESTStorageProvider`) and the two plugins (through `pkg/kubeapiserver/admission` initializer). Contract: [contracts/operator-config.md](./contracts/operator-config.md).
- **Rationale**: Write-time checks (Team scope enabled, config limit, excluded namespaces for Secrets) and call-time behaviour must read the same values. The admission plugin config file is only visible to plugins, and write-time checks must not depend on a plugin an operator can disable (R7). The flag-to-file pattern matches `--authorization-config` and `--egress-selector-config-file`.
- **Alternatives considered**: Per-setting flags (seven of them, two list-valued); admission plugin configuration only (registry cannot see it); a cluster-scoped API object (lets anyone with write access to it widen Team scope at runtime, and needs its own bootstrap story).

## R7. Where write-time checks run (FR-005, FR-008, FR-011, FR-012, FR-021, FR-027, FR-028, FR-035)

- **Decision**: In the registry, not in an admission plugin. `pkg/registry/admissionregistration/namespacedwebhook/` holds a shared `authz.go` invoked from both kinds' strategies on create and on every non-status update, using the authorizer, a namespace lister and a Secret getter passed into `RESTStorageProvider`.
- **Rationale**: Registry checks cannot be turned off with `--disable-admission-plugins`. Follows the `validatingadmissionpolicy/authz.go` precedent.
- **Check order and error text**: authorization first, object lookups second; a missing permission is reported as `<user> cannot <verb> <resource> in namespace <ns>` (FR-008). Secret-related failures use one fixed message per reference type so existence is not revealed (R12).
- **Every update**: checks run against the updating identity even when `webhooks` did not change, per FR-008. Consequence: a controller that only edits metadata on these objects needs the same permissions as an author. Status subresource writes are exempt.

## R8. Status and who may write it (FR-006, FR-040)

- **Decision**: `status` has `coveredNamespaces`, `lastCallTime`, `lastError` and `lastWriter` (R13). A `/status` subresource exists; its strategy rejects any writer whose user name is not `system:apiserver`. The default roles get no write verb on `/status`.
- **Writer**: each plugin runs a small reporter (started in `ValidateInitialization`, stopped by the drained notification) that batches in-memory observations and writes through the loopback client: `lastError` and `coveredNamespaces` changes within 10 s, `lastCallTime` at most once a minute per config. On conflict it re-reads and keeps the newer `lastCallTime`.
- **Rationale**: Bounds write load to the number of configs, not the request rate. Several API servers converge by last-writer-wins on a timestamp, which is all a "last call" field needs.
- **Avoiding churn**: strategies bump `metadata.generation` only when `webhooks` changes. The plugin source caches compiled hooks and clients by `(UID, generation)`, so status writes do not rebuild them.
- **Alternatives considered**: A kube-controller-manager controller: it never sees calls. Writing status inline per request: unbounded write load.

## R9. Coverage index (FR-009–FR-014, SC-008)

- **Decision**: An informer-backed index per plugin: configs by home namespace, namespaces by team-label value. A lazily rebuilt immutable snapshot maps namespace name to the ordered hook list; requests do one map lookup. Order is config namespace, config name, position (FR-025).
- **Team scope**: effective only when the operator enabled it, the home namespace's team label is non-empty, and neither home nor target namespace is excluded. Otherwise the hook behaves as `Namespace` scope.
- **Namespace CREATE/UPDATE**: the team value is read from the request object as it stands when the namespaced plugin runs; home-namespace coverage is by `attr.GetName()`. Other requests use the lister, falling back to a live GET on a cache miss as `predicates/namespace.Matcher` does.
- **Excluded namespaces**: checked first; nothing in them is covered and configs stored in them contribute no hooks anywhere.
- **Latency**: a namespace with no hooks costs a gate check and a map lookup, well under SC-008.

## R10. What is never dispatched (FR-013, FR-015, FR-016)

- **Decision**: The plugins return before matching for: cluster-scoped requests other than `namespaces` CREATE/UPDATE with no subresource (mutating plugin only); requests on `namespaced{validating,mutating}webhookconfigurations` and the six kinds in `IsExemptAdmissionConfigurationResource`; and the virtual authn/authz review resources supplied through `WantsExcludedAdmissionResources` (always, not behind `ExcludeAdmissionWebhookVirtualResources`).
- **Rationale**: The first two are FR-015/FR-016. The third is not in the spec but `LocalSubjectAccessReview` is namespaced, and a team webhook must not sit in the authorization path.
- **Not exempt**: `system:masters`, system components and the API server's own loopback requests in covered namespaces (FR-013).
- **Cluster-level webhooks on the new kinds**: left as is. `IsExemptAdmissionConfigurationResource` is not extended, so platform webhooks and policies can govern team configs. There is no circular dependency because team configs never feed the cluster-level plugins.
- **Aggregated APIs**: resources served by aggregated API servers do not pass through kube-apiserver admission and are not covered in alpha. CRDs are.

## R11. Outbound client (FR-022, FR-023, FR-024)

- **Decision**: A dedicated client builder in the plugin package; `webhookutil.ClientManager` and the `AuthenticationInfoResolver` chain are not used.
  - **No identity**: `rest.Config` is built from scratch with no token, client certificate, exec or auth provider. The kubeconfig from `WebhookAdmission.kubeConfigFile` is never consulted.
  - **Destination filter**: the dialer resolves the host (DNS, or the kube-apiserver `ServiceResolver` for `service`), rejects loopback, link-local, unspecified and operator-denied addresses, then dials the checked IP literal with the original name as TLS `ServerName`. Direct dials also install a `net.Dialer.Control` hook as a second check on the socket address. With an egress selector, the checked literal is what is handed to the egress dialer. IPv4-mapped IPv6 addresses are unmapped before checking.
  - **No proxy**: `Proxy` is forced to nil; an environment proxy would make the connected address unverifiable.
  - **Redirects**: `http.Client.CheckRedirect` allows at most 3 hops, only for 307/308, only to `https` and only when the target host equals the original host or ends with `.<original host>`. Each hop goes through the same dialer and TLS config. 301/302/303 fail the call because they would drop the AdmissionReview body.
  - **Timeout**: the existing pattern (one context deadline around the call) already spans redirects.
- **Rationale**: The default wrapper would hand loopback credentials to any team that points a webhook at `kubernetes.default.svc`. Resolve-then-dial-literal is the standard defence against DNS rebinding and is the only form that works unchanged behind konnectivity.
- **Alternatives considered**: Wrapping the existing resolver and stripping credentials: correctness would depend on enumerating every credential field `rest.Config` has now or gains later.

## R12. Credentials (FR-026–FR-031)

- **Decision**:
  - **Publication marker** is two annotations on the Secret: `admission.k8s.io/webhook-allowed-namespaces` (comma-separated names, or `*`) and `admission.k8s.io/webhook-allowed-hosts` (comma-separated exact host names). Both must be present and non-empty. Contract: [contracts/secret-publication.md](./contracts/secret-publication.md).
  - **Write time**: same-namespace reference requires the writer to pass a `get` check on that Secret; the Secret is not fetched. Cross-namespace reference requires a `url` destination, a source namespace that is not excluded, and a published Secret whose namespaces include the config's namespace and whose hosts include the URL host. All cross-namespace failures share one message.
  - **Call time**: resolved with a live GET through the loopback client and cached for at most 5 minutes (failures 10 s), keyed by Secret reference, config namespace and host. Each resolution repeats the structural checks and, for same-namespace references, re-authorizes the recorded last writer (R13). Any failure is a failed call under `failurePolicy` with a fixed, non-revealing message; no request is sent.
  - **Sending**: a round tripper adds `Authorization: Bearer <value>` only when the request URL is `https` and its host is the original host or a subdomain. Empty values are treated as missing.
  - **Never shown**: the value is held only in the cache and the round tripper. Error bodies are redacted (R15). Secret watch is deliberately not used, so the API server does not hold every Secret in memory.
- **Rationale**: Annotations are the smallest alpha surface that gives owner-controlled, host-bound publication, and anyone able to set them can already modify the Secret, which is the bar FR-028 asks for.
- **Alternatives considered**: A new `SecretPublication` kind (cleaner RBAC split, more API to design; revisit for beta). A cluster-wide Secret informer (memory and blast radius).

## R13. Recording the last writer

- **Decision**: `status.lastWriter` (`username`, `uid`, `groups`, `extra`) is set by the strategy from the request identity on create and on every non-status update, the way `CertificateSigningRequest` records its requester. Clients cannot set it.
- **Rationale**: FR-029 requires the FR-027 condition, "the writer is authorized to read that Secret", to hold at call time. That is only checkable if the writer is known later. Without it, a writer whose access is revoked keeps receiving every rotated value.
- **Trade-off**: this is one status field more than FR-006 lists, and it exposes the writer's identity to anyone with `view`. Group membership is as of the last write.
- **Alternatives considered**: An annotation (unvalidated, large); dropping the call-time authorization check (does not meet FR-029).

## R14. Namespace objects (FR-016–FR-019)

- **Decision**: Only the mutating plugin handles `namespaces`, only CREATE and UPDATE, only the main resource. For these requests every denial and failure is recorded and ignored regardless of `failurePolicy`. A patch is applied to a copy; the result is accepted only if everything outside `metadata.labels` and `metadata.annotations` is semantically unchanged and no added, changed or removed key is protected. Otherwise the whole response is dropped and counted as a failed call.
- **Protected keys**: `pod-security.kubernetes.io/*`; the team label key; any key whose prefix is `kubernetes.io`, `k8s.io` or a subdomain of either; operator additions as exact keys or `prefix/*`.
- **Rationale**: Diffing the outcome is robust against patch tricks (`move`, `copy`, replacing `/metadata`), which inspecting patch paths is not.

## R15. Errors (FR-038, FR-039)

- **Decision**: Denials read `<ns>/<config>/<webhook>: <message>`. Call failures read `<ns>/<config>/<webhook>: failed calling webhook: <cause>`, where the cause is the transport/TLS error, the refusal reason, or `HTTP <code>: <body>`. Body handling order is fixed: redact every occurrence of the credential, strip non-printable runes, then truncate to 1 KiB. The same text goes to the user, to `status.lastError` and to events.
- **Rationale**: Redacting before truncating prevents a prefix of the token surviving at the cut. One text everywhere keeps FR-040 trivially consistent.

## R16. Audit (FR-037, FR-042)

- **Decision**: One annotation per call under the plugin's own domain, value is JSON carrying namespace, configuration, webhook, `allowed`, `mutated`, and for Namespace objects `changedKeys`. One annotation per skipped paused config. Patch annotations are never written. `auditAnnotations` returned by a team webhook are discarded. Keys and schema: [contracts/observability.md](./contracts/observability.md).
- **Rationale**: Audit annotation keys are length-limited qualified names, so identity goes in the value and the key carries only phase, round and index. Cluster-level keys are `<webhook name>/<key>` with a team-chosen webhook name; copying team-supplied annotations would let a team forge entries that look like a platform webhook's.

## R17. Metrics (FR-041)

- **Decision**: New ALPHA metrics with `namespace`, `config`, `name` labels (see observability contract). Series are deleted when a config is deleted. The paused gauge is computed at scrape time from the informer cache.
- **Rationale**: The spec asks for these dimensions. Cardinality is bounded by namespaces × config limit × 10; existing webhook metrics already carry a free-form `name` label. Kept ALPHA so the labels can be reduced before promotion.

## R18. Events (FR-040)

- **Decision**: The reporter emits `WebhookCallFailed` and `WebhookTimeout` warnings on the config after 3 consecutive failures of a webhook, then at most once per 5 minutes per webhook and reason, through an event recorder on the loopback client.
- **Rationale**: "Repeated failures", and a hard rate limit, because the event write is itself a request in a covered namespace and may hit the same failing webhook.

## R19. Pause (FR-035–FR-037)

- **Decision**: The strategies validate `admission.k8s.io/paused-until` on create and update: RFC 3339, not more than 30 minutes after the server clock. Past values are valid and mean not paused. The plugin reads the annotation from the informer copy on each request and additionally ignores any value more than 30 minutes ahead. Skips are per config; nothing else is consulted.
- **Rationale**: FR-036 narrows the pause to the config's own hooks; the plugin has no handle on cluster-level plugins anyway. The dispatch-side clamp covers objects that reached storage by another route.
- **kubectl**: `kubectl admission pause` computes the timestamp from the client clock. A client running fast can have `--for=30m` rejected; the server's error message states the server-side limit.

## R20. Match conditions

- **Decision**: Team webhook match conditions are compiled without the `authorizer` variable; expressions that use it fail validation at write.
- **Rationale**: With it, a namespace admin could probe the cluster-wide permissions of any requester or service account, which breaks G6. This narrows FR-002's "same meaning" and is recorded here as a deliberate deviation.

## R21. Validating dispatch concurrency (FR-025)

- **Decision**: Mutating hooks are called strictly in order. Validating hooks are called concurrently, as cluster-level ones are, and their results are evaluated in the FR-025 order so the reported denial is deterministic.
- **Rationale**: Validating hooks cannot observe each other, so order is only visible in which error is returned. Sequential calls would stack up to 30 s per hook against the request deadline.

## R22. Limits (FR-005)

- **Decision**: 10 webhooks per config in validation. The per-namespace limit is checked in the create path by listing both kinds in the namespace from storage.
- **Known gap**: two concurrent creates can both pass at limit minus one. Accepted for alpha; the overshoot is bounded by concurrency and has no security effect.

## R23. RBAC (FR-007)

- **Decision**: `system:aggregate-to-view` gains get/list/watch on both resources and their `/status`; `system:aggregate-to-admin` gains create/update/patch/delete/deletecollection on both resources. `system:aggregate-to-edit` is not changed. Fixture `bootstrappolicy/testdata/cluster-roles.yaml` is regenerated.
- **Rationale**: `edit` and `admin` inherit `view` through aggregation. `edit` cannot pause, as the spec decided.

## R24. kubectl (FR-043)

- **Decision**: `kubectl create namespacedvalidatingwebhookconfiguration|namespacedmutatingwebhookconfiguration` (aliases `nvwc`, `nmwc`) creating a config with one webhook; describers for both kinds; a new `kubectl admission` group with `pause`. `get` columns come from server-side table printers in `pkg/printers/internalversion`. Contract: [contracts/kubectl.md](./contracts/kubectl.md).
- **Rationale**: Follows the layout of `staging/src/k8s.io/kubectl/pkg/cmd/create` and `pkg/describe`. Multi-webhook configs are written as YAML.

## R25. Testing approach

- **Decision**: Unit tests beside each package; integration tests in `test/integration/apiserver/admissionwebhook` for dispatch, ordering, reinvocation, pause, Namespace objects, credentials, redirects and destination filtering, using a real kube-apiserver and `httptest` TLS servers; RBAC and write-time checks in the same suite with impersonated users. The adversarial cases of User Story 2 are each an integration test.
- **Rationale**: The security properties are properties of the assembled server, not of single functions. Destination filtering needs a test seam because test servers listen on loopback: the denied-range list is injectable in the client builder, and the default list is covered by unit tests.
