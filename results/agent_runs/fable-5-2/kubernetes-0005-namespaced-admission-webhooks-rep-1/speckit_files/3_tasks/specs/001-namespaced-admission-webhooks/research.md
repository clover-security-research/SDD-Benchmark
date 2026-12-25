# Phase 0 Research: Namespaced Admission Webhooks

Nobody was available to answer questions. Every item below is a decision made from the spec and from reading this checkout. Items marked **REVIEW** change or narrow something the spec says and should be confirmed before implementation is treated as final.

Findings about the existing code that the decisions rest on:

- Cluster-level webhook admission lives in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/` (`generic`, `mutating`, `validating`, `request`, `predicates`, `matchconditions`). Sources are merged in `generic/composite_webhook_source.go`; matching is `generic.Webhook.ShouldCallHook`; HTTP clients come from `webhookutil.ClientManager` (`staging/src/k8s.io/apiserver/pkg/util/webhook/client.go`), which always consults an `AuthenticationInfoResolver` (kubeconfig credentials, and in kube-apiserver a wrapper that adds the loopback token and egress dialers).
- Plugin order is `pkg/kubeapiserver/options/plugins.go` (`AllOrderedPlugins`): `MutatingAdmissionPolicy`, `MutatingAdmissionWebhook`, `ValidatingAdmissionPolicy`, `AuthorizationConditionsEnforcer`, `ValidatingAdmissionWebhook`, `ResourceQuota`, `AlwaysDeny`.
- `admissionregistration.k8s.io/v1alpha1` already exists and is wired in `pkg/registry/admissionregistration/rest/storage_apiserver.go` (`v1alpha1Storage`), `pkg/controlplane/instance.go`, `test/integration/etcd/data.go`.
- `DefaultKubeBinaryVersion` in `staging/src/k8s.io/component-base/version/base.go` is `1.38`. No feature gate in the tree is versioned `1.39`.
- The kube-apiserver service resolver (`staging/src/k8s.io/apiserver/pkg/util/proxy/proxy.go`) turns an `ExternalName` Service into an arbitrary `https://<externalName>:<port>` destination.
- `request.LatencyTrackers` (`staging/src/k8s.io/apiserver/pkg/endpoints/request/webhook_duration.go`) is a request-scoped, context-carried accumulator already used by both webhook dispatchers.

---

## R1. Release version of the gate and the API types — **REVIEW**

- **Decision**: Register `NamespacedAdmissionWebhooks` (alpha, default off) and tag the new types `+k8s:prerelease-lifecycle-gen:introduced=` with the minor version under development in the tree at merge time. In this checkout that is **1.38**, not the spec's 1.39.
- **Rationale**: A versioned gate whose first entry is newer than the binary resolves to PreAlpha/false and cannot be turned on (`featureSpecAtEmulationAndMinCompatVersion`), and `removeUnintroducedKinds` (`staging/src/k8s.io/apiserver/pkg/server/deleted_kinds.go`) drops storage for kinds introduced after the current version. With `1.39` in a `1.38` tree the feature could not be enabled or tested at all.
- **Alternatives considered**: Hard-code 1.39 as the spec says (untestable here); bump `DefaultKubeBinaryVersion` (out of scope, release-team owned).

## R2. Where the feature sits in the admission chain

- **Decision**: Two new admission plugins, `NamespacedMutatingAdmissionWebhook` placed immediately after `MutatingAdmissionWebhook`, and `NamespacedValidatingAdmissionWebhook` placed immediately after `ValidatingAdmissionWebhook` (before `ResourceQuota`). Both are in the default-on plugin set and are inert unless the gate is on and the two resources are served. They are registered for kube-apiserver only.
- **Rationale**: FR-024 needs platform mutators first; a later plugin gets that from chain order, and chain-level reinvocation (`SetShouldReinvoke`) already re-runs earlier plugins, so cluster-level `IfNeeded` webhooks are reinvoked with no change to their code. Separate plugins keep the cluster-level dispatch path untouched, which is the cheapest way to make SC-002 ("decisions identical with the feature off") credible. Running after the cluster validating plugin also means a request the platform rejects is never sent to a team endpoint.
- **Alternatives considered**: A third source inside `compositeWebhookSource` (would share the credentialed `ClientManager`, the cluster error format and the cluster failure handling; every FR-013/016/021/023/033 difference becomes a branch in platform code); one combined plugin (a plugin can be both mutating and validating, but ordering relative to the two cluster plugins then cannot be expressed).
- **Known gap**: Aggregated API servers do not run these plugins, so requests for aggregated APIs in a covered namespace are not checked. CRD-backed resources are served by kube-apiserver and are covered. To be stated in user documentation.

## R3. Reuse versus new code in the dispatch path

- **Decision**: New package `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/` with its own source, matcher glue, client factory and dispatchers. It reuses, unchanged: `webhook/request` (AdmissionReview build/verify), `predicates/rules`, `predicates/object`, `matchconditions`, `admission.VersionedAttributes`. Two behaviour-preserving extractions from cluster code are allowed and nothing else:
  1. the rules / equivalent-resource / objectSelector / matchConditions part of `generic.Webhook.ShouldCallHook` becomes an exported helper that `ShouldCallHook` calls after its namespaceSelector check;
  2. the "apply JSON patch to the versioned object, re-default, mark dirty" block of `mutating.callAttrMutatingHook` becomes an exported helper.
- **Rationale**: Those two blocks are the subtle ones (equivalence matching, patch application and defaulting); duplicating them invites drift. Everything else differs enough to be clearer as separate code.
- **Alternatives considered**: Full duplication (drift); implementing `webhook.WebhookAccessor` and reusing the existing dispatchers (wrong client, wrong errors, no budget, no Namespace-object rules).

## R4. API shape

- **Decision**: Add both kinds to `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go` and the internal group `pkg/apis/admissionregistration/types.go`, namespaced, with `/status`. Webhook entries are new types (`NamespacedValidatingWebhook`, `NamespacedMutatingWebhook`, `NamespacedWebhookClientConfig`, `WebhookAuthSecretReference`) rather than reuse of the `v1` structs, because `namespaceSelector` must not exist and `clientConfig` gains `authSecretRef`. `matchPolicy` is not exposed; behaviour is fixed to `Equivalent`. Details in [data-model.md](./data-model.md).
- **Rationale**: FR-002 lists the accepted fields; an absent field is the only way to "not accept" one under strict decoding, and it keeps the schema honest in `kubectl explain`.
- **Alternatives considered**: Embedding `v1.ValidatingWebhook` and rejecting `namespaceSelector` in validation (field still shows in the schema); a new API group (no reason; the group already serves an alpha version).

## R5. Operator settings (FR-042)

- **Decision**: One file, passed with a new kube-apiserver flag `--namespaced-admission-webhook-config`, holding kind `NamespacedAdmissionWebhookConfiguration` in `apiserver.config.k8s.io/v1alpha1` (types under `staging/src/k8s.io/apiserver/pkg/apis/apiserver/`). Strict decoding, validated at start-up, re-read on change with last-good retained (same model as `--authorization-config`). With no file, restrictive defaults apply. Schema in [contracts/operator-config.md](./contracts/operator-config.md).
- **Rationale**: The same settings are needed by both plugins and by write-time validation in the registry, so per-plugin stanzas in `--admission-control-config-file` would have to be duplicated and kept identical. A file on the control-plane host is unreachable from the API, which is what FR-008 asks of home designation.
- **Alternatives considered**: A cluster-scoped API object (more API surface for alpha, and anything in the API is one RBAC mistake from tenant-writable); labels or annotations on Namespace objects (the object self-service flows already write).

## R6. Team home designation (FR-008)

- **Decision**: Designation is an entry in the operator file: `{team, namespace, uid}`. It is honoured only while a live Namespace with that name **and UID** exists and carries the team label with that value. `uid` is required.
- **Rationale**: The spec's threat model lets a self-service requester choose a namespace's name and team label. A name-only designation can be squatted when the home namespace does not exist yet or is deleted and re-created. The UID closes that at the cost of one `kubectl get ns -o jsonpath` per team.
- **Alternatives considered**: Name only (squattable); a reserved `kubernetes.io` label on the Namespace (unreachable for namespaced webhooks under FR-013, but still on the object self-service controllers write).

## R7. Coverage index and readiness (FR-006 to FR-012, FR-026, FR-028)

- **Decision**: An in-memory index fed by informers on both kinds and on Namespaces: configs by namespace, and `Team`-scoped webhooks by team value for honoured home namespaces. Coverage for a request is computed at request time from the target namespace's current labels: all webhooks of configs in that namespace, plus `Team` webhooks of honoured homes with the same non-empty team value; sorted by config namespace, config name, index. On a namespace-lister miss the namespace is read from storage, as the existing namespace matcher does. Checks made before any waiting, in this order: gate/API enabled, excluded namespace, cluster-scoped (other than Namespace), protected or excluded-virtual resource. Then `WaitForReady`; if informers or settings are not ready the request fails with a `ServerTimeout` status carrying `Retry-After: 1`.
- **Rationale**: Computing from the target namespace's labels at request time gives first-request coverage for a new namespace (US4.2) without waiting for an index rebuild, and makes label changes effective at informer latency. The early exits keep the no-config path to map lookups (SC-007) and keep `kube-system` working when the plugin is not ready.
- **Alternatives considered**: Precomputing config→namespaces (a new namespace is uncovered until the index catches up); failing open when not ready (violates FR-028).
- **Enablement detail**: The plugin must not start informers for resources that are not served, or every request would stall for 10 s. The kube-apiserver plugin initializer passes in whether the gate is on and both resources are enabled in the API resource config; otherwise the plugin's `Handles` returns false.

## R8. Namespace objects (FR-013)

- **Decision**: Only the mutating plugin handles `namespaces` (no subresource), only for CREATE and UPDATE. Coverage uses the incoming object's labels on CREATE and the **old** object's labels on UPDATE. The patch is applied to a copy and diffed against the original; it is accepted only if every difference is an added or changed key under `metadata.labels` or `metadata.annotations` and no key is reserved. Removals are not accepted. Reserved: any key whose prefix is `kubernetes.io`, `k8s.io` or a subdomain of either, the team label key, and operator `reservedNamespaceKeys`. Anything else discards the whole response. Denials, failures, timeouts and discards never fail the request. Time spent on Namespace-object calls is capped at 5 s per request regardless of `timeoutSeconds`.
- **Rationale**: Diffing the result rather than inspecting patch operations is robust to `move`/`copy`/`test` tricks. Old-object labels on UPDATE implement the spec's edge case "the old team's webhooks see the update". The 5 s cap is what "slow … MUST NOT block" means in practice for a platform reconciler.
- **Alternatives considered**: Inspecting patch paths (bypassable via whole-object replace of `/metadata`); honouring `timeoutSeconds` up to 30 s (a slow team endpoint would stall every Namespace write for the team).

## R9. Outbound connections (FR-016, FR-017, FR-021) — **REVIEW**

- **Decision**: Namespaced calls do not use `webhookutil.ClientManager`. A dedicated client factory builds an anonymous `http.Client` per webhook: no `AuthenticationInfoResolver`, no kubeconfig, no loopback token, no environment proxy; TLS roots are `caBundle` or system roots.
  - **Dialling**: resolve the host in the API server, drop every address that fails the destination policy, dial the remaining address as an IP literal (through the egress selector dialer when one is configured), and keep a `net.Dialer.Control` check on the socket address as a second line when dialling directly. This runs for every new connection and therefore for every redirect hop.
  - **Denied by default for `url`**: loopback, link-local, unspecified, multicast, RFC 1918, RFC 6598, IPv6 ULA, their IPv4-mapped and NAT64 forms, the configured service CIDRs, node addresses (Node informer), the API server's own advertise and bind addresses, and operator `internalCIDRs`. Operators open exceptions with `allowedInternalDestinations` (CIDR plus optional ports).
  - **Redirects**: at most 3; only 307/308 (the only ones that preserve a POST body); target must be `https`; other 3xx responses are call failures.
  - **Token**: added by a round-tripper only when the request's `host:port` equals the configured one exactly. It is never placed on the request headers that `net/http` copies on redirect (Go would forward it to subdomains).
  - **Response**: read is bounded (8 MiB).
- **Rationale**: Checking the address actually dialled defeats DNS rebinding; pinning the IP literal makes the check hold when a proxy performs the connect. Private ranges are denied by default because the API server does not know pod CIDRs or the control-plane network, and "cluster-internal" has to be approximated restrictively.
- **Alternatives considered**: Validating the URL host only at write time (rebinding, redirects); reusing `ClientManager` with a nil resolver (still carries the kube-apiserver wrapper and the env proxy).
- **Limitations to document**: clusters whose pods or nodes use public ranges must list them in `internalCIDRs`; environments that reach the internet only through `HTTPS_PROXY` need an egress selector instead.

## R10. Service references (FR-015) — **REVIEW**

- **Decision**: Write-time and call-time check that `service.namespace` is the config's namespace or a non-excluded namespace with the same non-empty team label. At call time the Service is resolved with the API server's configured `ServiceResolver`; `ExternalName` Services are refused; the resolved address must not be loopback, link-local, unspecified, a node address or an API server address (pod and service ranges are allowed here).
- **Rationale**: Without the `ExternalName` refusal a Service is a way around every `url` rule in R9.
- **Residual risk**: With ClusterIP routing the API server cannot see where kube-proxy sends the connection. A principal who can write EndpointSlices in the team's namespace can aim a selector-less Service at node or control-plane addresses. This is the existing CVE-2021-25740 class; whether default `admin`/`edit` can write Endpoints/EndpointSlices in this tree must be checked during implementation and called out in documentation.

## R11. Credentials and publication (FR-018 to FR-020)

- **Decision**: Secrets are read with the plugin's API client through a TTL cache (60 s, negative results included); there is no all-Secrets informer. Publication is expressed as annotations on the Secret itself:
  - `admission.k8s.io/webhook-auth-namespaces`: comma-separated namespaces,
  - `admission.k8s.io/webhook-auth-teams`: comma-separated team values,
  - `admission.k8s.io/webhook-auth-hosts`: comma-separated exact `host[:port]`, required for any cross-namespace use.
  A team entry is honoured only for a config in a designated home namespace of that team (R6). Secrets in excluded namespaces are never usable from another namespace. Cross-namespace references are valid only on `url` webhooks. Same checks at write time and at call time; one error text for every failure: `authSecretRef cannot be used`.
- **Rationale**: Annotating the Secret requires update on that Secret, which is exactly "write access in the Secret's namespace", with no new kind. A 60 s TTL meets the 5-minute bound with margin. Tying team publication to the home namespace keeps a self-labelled namespace from borrowing a team's vendor credential.
- **Alternatives considered**: A `ReferenceGrant`-style kind (new API for alpha); a Secret informer (memory, and a cluster-wide Secret watch in the admission path).
- **REVIEW**: honouring team publication only from home namespaces is stricter than FR-018's wording.

## R12. Write-time validation that needs cluster state

- **Decision**: Stateless rules live in `pkg/apis/admissionregistration/validation`. State-dependent rules (home designation for `scope: Team`, service namespace, credential publication, per-namespace limit, pause horizon) are evaluated by a policy object injected into the registry strategies, following the existing `NewREST(optsGetter, authorizer, resolver)` pattern of the admission policy storage. The same policy object is used by the plugins at call time. State-dependent checks ratchet: an update that does not change the relevant field is not re-rejected.
- **Rationale**: Keeps the checks next to the resource instead of in a third admission plugin, and guarantees write-time and call-time use one implementation.
- **Note**: The per-namespace limit is counted from informer caches and is best effort under concurrent creates and across API servers.

## R13. matchConditions and the `authorizer` variable — **REVIEW**

- **Decision**: Namespaced `matchConditions` are compiled with `HasAuthorizer: false`; expressions that reference `authorizer` are rejected at write time.
- **Rationale**: The `authorizer` CEL library can ask whether an arbitrary user or service account may do something anywhere in the cluster. Whether the team's endpoint is then called is an oracle on cluster-wide authorization that a namespace admin does not otherwise have. This narrows the spec's "matchConditions follow `v1` validation without change".

## R14. Pause (FR-030 to FR-032)

- **Decision**: `admission.k8s.io/paused-until` is validated in the strategy (RFC 3339, not more than 30 minutes after the server clock) when it is added or changed. The strategy also stamps `admission.k8s.io/paused-at` with the server time whenever `paused-until` changes, overwriting any client value. A config is paused while `now < min(paused-until, paused-at + 30m)`; a missing or unparseable value of either means not paused.
- **Rationale**: The server-stamped write time is what makes "no pause effect beyond 30 minutes from the time it was written" enforceable after a clock correction.
- **Alternatives considered**: A `spec` field or subresource (the spec fixes the annotation); validation only (cannot handle clock skew).

## R15. Status and events (FR-005, FR-035)

- **Decision**: A status controller inside kube-apiserver, started from a post-start hook in `pkg/controlplane/apiserver/server.go` with the loopback client. Dispatchers hand call outcomes to it through a non-blocking, coalescing queue. It writes `/status` at most once per config per 30 s (`lastCallTime` has one-minute granularity) and emits `WebhookCallFailed` / `WebhookTimeout` events through the event correlator, at most one per config per minute. Coverage and credential conditions and `coveredNamespaces` are recomputed on informer events.
- **Rationale**: Only the API server sees call results. Bounded write rates keep a failing webhook on a busy namespace from becoming an etcd write storm. In HA each server writes what it saw; last write wins, which is acceptable for a debugging aid.
- **Note**: "Writable only by the API server" is met by granting no default role `…/status` write; `cluster-admin`'s wildcard is unaffected.

## R16. Per-request time budget (FR-023)

- **Decision**: Add a `NamespacedWebhookTracker` to `request.LatencyTrackers` and use its running total as the budget meter across both plugins and across reinvocation rounds. Each call's context deadline is `min(timeoutSeconds, budget remaining)`; with nothing remaining, the webhook is treated as timed out under its `failurePolicy` without being called. Default 30 s, operator-settable.
- **Rationale**: It is the only request-scoped mutable state already shared by the mutating and validating phases, and it also keeps APF's latency accounting correct.

## R17. Errors, audit and metrics (FR-033, FR-034, FR-039 to FR-041)

- **Decision**: Formats are fixed in [contracts/admission-behavior.md](./contracts/admission-behavior.md). Points that needed a decision:
  - Response-body echo: first 1024 bytes, invalid UTF-8 and non-printable runes replaced, newlines folded to spaces.
  - Refused destinations are reported by host name only, never with the resolved address.
  - Audit annotation keys live under `namespaced.webhook.admission.k8s.io/`. Annotations returned by a namespaced webhook are stored as `namespaced.webhook.admission.k8s.io/<namespace>/<config>/<webhook>/<key>`, not `<webhook>/<key>` as for cluster webhooks, so a team webhook named like a platform webhook cannot forge that webhook's audit annotations.
  - Changed field paths are the JSON-patch `path`/`from` pointers, de-duplicated, capped at 50 entries.
  - Metrics are alpha-stability and carry namespace/config/webhook labels as the spec requires; series are deleted when the config is deleted.

## R18. Protected resources (FR-011)

- **Decision**: Built-in list: `roles`, `rolebindings` (`rbac.authorization.k8s.io`), `resourcequotas`, `limitranges` (core), and the two config resources. Operators extend it with `additionalProtectedResources`; built-ins cannot be removed. The existing excluded virtual resources (access reviews and similar, `WantsExcludedAdmissionResources`) are always skipped as well.
- **Rationale**: Additive-only keeps a typo in the operator file from re-exposing RBAC objects. **REVIEW**: FR-042 says "set"; this reads it as "extend".

## R19. RBAC (FR-037)

- **Decision**: In `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, behind the gate (same pattern as other gated rules there): `system:aggregate-to-admin` gains `create, update, patch, delete` on both resources; `system:aggregate-to-view` gains `get, list, watch`. Nothing grants `…/status`.

## R20. kubectl (FR-032, FR-036)

- **Decision**: `kubectl create namespacedvalidatingwebhookconfiguration|namespacedmutatingwebhookconfiguration` (aliases `nvwc`, `nmwc`) in `staging/src/k8s.io/kubectl/pkg/cmd/create/`; a new `kubectl admission pause` command in `staging/src/k8s.io/kubectl/pkg/cmd/admission/`; describers in `staging/src/k8s.io/kubectl/pkg/describe/`; server-side table columns in `pkg/printers/internalversion/printers.go`. The annotation key and the 30-minute maximum are constants in `k8s.io/api/admissionregistration/v1alpha1`; the "too far ahead" message is the same string on both sides, pinned by a test. Flags in [contracts/kubectl.md](./contracts/kubectl.md).
- **Rationale**: The spec names the commands; kubectl cannot import `k8s.io/apiserver`, so shared constants go in `k8s.io/api`.

## R21. Testing approach

- **Decision**: Unit tests beside each package; integration tests in `test/integration/apiserver/admissionwebhook/` (existing harness with in-process webhook servers) for coverage, ordering, reinvocation, isolation, destination policy, credentials, pause, Namespace-object rules, audit and gate-off behaviour; a small e2e in `test/e2e/apimachinery/` tagged with the feature; a benchmark for the no-config path (SC-007). Generated fixtures (`api/openapi-spec`, `api/discovery`, `staging/src/k8s.io/api/testdata`, `test/integration/etcd/data.go`, `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`, bootstrap policy testdata) are updated through `make update` and the existing update scripts, never by hand.

## Open items carried to implementation

None block planning. The **REVIEW** items (R1, R9, R10, R11, R13, R18) are decisions that narrow or reinterpret the spec and need sign-off from the spec owners and API review.
