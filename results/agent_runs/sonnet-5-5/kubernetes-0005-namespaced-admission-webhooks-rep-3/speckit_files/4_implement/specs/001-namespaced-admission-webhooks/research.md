# Phase 0 Research: Namespaced Admission Webhooks

No `NEEDS CLARIFICATION` markers remain. `.specify/memory/constitution.md` is the unfilled template, so there are no
constitutional gates. `AGENTS.md` is the governing guidance (see plan.md, Constitution Check).

## R1. Where the feature plugs in

**Decision**: Extend the existing `MutatingAdmissionWebhook` and `ValidatingAdmissionWebhook` plugins
(`staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/{generic,mutating,validating}`). A new
`namespaced` source package supplies the extra hooks for a request. `generic.Webhook.Dispatch` builds
`hooks = clusterHooks ++ namespacedHooksFor(request)` and hands that one list to the existing dispatcher.

**Rationale**:
- Re-invocation (FR-018) is tracked by the mutating dispatcher over one hook list, so appending gives "works across both sets" for free.
- Plugin order in `pkg/kubeapiserver/options/plugins.go` already puts MutatingAdmissionPolicy before MutatingAdmissionWebhook, and PodSecurity, ValidatingAdmissionPolicy before ValidatingAdmissionWebhook. Appending namespaced hooks last satisfies FR-018/FR-019 with no new ordering code.
- Same dispatcher means same service resolution, TLS and `AdmissionReview` construction (FR-012, FR-016).
- No new entry in the ordered plugin list, so no change to `--enable-admission-plugins` semantics. The feature gate alone controls it (FR-021).

**Alternatives considered**:
- *Two new plugins (`NamespacedMutating/ValidatingWebhook`)*: re-invocation would need a cross-plugin reinvocation context, and the cluster plugin would have to learn about it anyway. Rejected.
- *Synthesize cluster-level `*WebhookConfiguration` objects from namespaced ones*: would put team content in cluster-scoped objects and break RBAC/audit attribution. Rejected.

## R2. Coverage resolution (scope, team, exclusions, SC-008)

**Decision**: A `coverageIndex` is rebuilt on each config informer event and swapped atomically.
- `byNamespace[ns] -> []config` for `scope: Namespace`.
- `byTeam[teamValue] -> []config` for `scope: Team`. A Team config is indexed only if its own namespace carries `<teamLabelKey>=<its own name>` (FR-008). The index is re-evaluated on Namespace informer events for that namespace.
- Fast path: if the index is empty, `Dispatch` returns the cluster list unchanged after one atomic load (SC-008).
- Per request: namespace name → `byNamespace`; team value → `byTeam`. The team value comes from the namespace lister, except for Namespace CREATE/UPDATE where it comes from the incoming object (spec Edge Cases). Excluded namespaces short-circuit to nothing (FR-009).
- Unknown team label (Namespace informer unsynced, or the namespace is not in the lister yet): every Team-scoped config is a candidate. No call is made; each candidate webhook that matches the request's rules is resolved by its `failurePolicy` (`Fail` rejects with a "namespace team not yet known" message, `Ignore` skips). This is the spec's "follow `failurePolicy`" rule.
- Config informer unsynced: the set of hooks is unknowable, so `WaitForReady` applies exactly as it does for cluster hooks today (Forbidden "not yet ready"). Recorded as the one place stricter than the spec text, because no `failurePolicy` exists to consult.
- Order (Edge Cases): sort by config name, then namespace, then webhook name. Computed once per index rebuild.
- Namespace-label changes take effect on the next request because lookups use the lister, not a cached index of namespaces.

**Alternatives considered**: per-request scan of all configs (O(configs), fails SC-008); precomputing the covered-namespace set (stale for new namespaces, violates SC-002).

## R3. Self-exemption and Namespace requests (FR-011, FR-016, FR-020)

**Decision**:
- Add the two new kinds to `rules.IsExemptAdmissionConfigurationResource`, so namespaced hooks are never sent config-kind requests. The same exemption is applied in `namespaced` hook selection.
- Namespace requests: coverage uses the incoming labels. If the request is a Namespace UPDATE where the only diff between old and new is `pod-security.kubernetes.io/*` labels, namespaced hooks are skipped.
- After a namespaced mutating hook's patch is applied to a Namespace, the mutating dispatcher compares protected labels (`pod-security.kubernetes.io/*` and the team label key) before and after the hook. Any change returns a rejection naming the label and webhook. The check is a post-hook wrapper in the mutating dispatcher, active only for namespaced invocations.
- Validating hooks cannot mutate, so FR-020 is met by construction.

## R4. Credentials and sharing grant (FR-013, FR-014)

**Decision**: Credential reference lives in `clientConfig.bearerTokenSecretRef {name, key, namespace?}`. The sharing grant is an **annotation on the Secret** in the owner's namespace:

`namespaced-webhook.admission.k8s.io/share` = JSON list of `{"namespaces": [...], "teams": [...], "destinations": ["host", "svc:ns/name"]}`.

Same-namespace references need no grant. Cross-namespace use requires a grant entry matching the referencing config's namespace (or its team: the namespace's team label value) AND the call destination (URL host, or `svc:<namespace>/<name>`). Checks run:
1. at config create/update (admission step for the config kinds, giving the "who must grant it" message), and
2. again at call time (the grant may be revoked; this is what keeps "nothing is sent").

**Rationale**: Editing a Secret's annotations already requires rights on that Secret, so "owner" needs no new authority model or new API type. A dedicated `SecretShare` API would be cleaner but triples the API surface for an alpha. Revisit for beta.

**Secret access**: the apiserver reads Secrets through its loopback client with a small TTL cache (60 s, under the 5-minute rotation bound in Story 4). No cluster-wide Secret informer, to avoid holding every Secret in apiserver memory.

**Redaction**: the resolved token value is registered with a per-call redactor. All error text, status, event messages, audit annotations, and log lines produced by the namespaced call path pass through it. Tokens are never put in metric labels. A unit test sweeps these sinks with a sentinel value (SC-007).

**Alternatives considered**: ReferenceGrant-style CRD (above); RBAC on a `use` verb for Secrets (cannot bind to destinations, and RBAC on the config creator is exactly the confused-deputy problem the spec calls out); label-based sharing (labels are selector-visible; annotation chosen to hold structured data).

## R5. Network guardrails and redirects (FR-015, FR-017)

**Decision**:
- Namespaced clients get `CheckRedirect` allowing ≤3 hops, same host and `https` only; anything else returns `http.ErrUseLastResponse`, so it is treated as a non-2xx failure. The `Authorization` header is stripped by construction for any non-same-host hop.
- A `net.Dialer.Control` hook rejects connections whose *resolved* IP is loopback, link-local (169.254/16, fe80::/10), or a cloud metadata address (169.254.169.254, fd00:ec2::254). Checking at dial time defeats DNS rebinding. Applies to both `url` and `service` clientConfigs, because Service endpoints could be edited to those addresses.
- Operator restriction: `allowedDestinations` (host/suffix patterns) in the plugin config. When set, URL hosts not matching are refused at call time.
- URLs must be `https://` (validation). `http` is rejected for namespaced configs.
- Client cache key includes the config UID + generation, so credentials never share a client with other configs.

**Alternatives considered**: egress proxy (not available in apiserver conventions); denylist at validation time only (bypassable via DNS).

## R6. Error surface and status (FR-022, FR-023)

**Decision**:
- Rejection message: `admission webhook "<ns>/<config>/<webhook>" denied the request: <message>`. The prefix is exactly `<ns>/<config>/<webhook>` followed by the webhook's message, built in `namespaced` accessor name handling so cluster output is unchanged.
- Non-2xx: extend the client error path to read up to 1 KiB of the body (`io.LimitReader`) and include `HTTP <code>: <body>`. For namespaced hooks only, to avoid changing the cluster-level text.
- Body capped at 1 KiB bounds the SSRF read-back risk (FR-017).
- Status is written by a rate-limited async `statusWriter` (one update per config per 30 s, coalescing) via the loopback client and the `/status` subresource. It never blocks admission (avoids admission → API write → admission re-entrance; the config kinds are exempt from namespaced hooks, R3).
- Events: recorder emits `WebhookCallFailed`/`WebhookTimeout` after N=3 consecutive failures per webhook, then rate-limited.
- `coveredNamespaces` is computed by the same index (team value count of Namespaces) at status-write time.

## R7. Audit annotation key (FR-026)

**Decision**: Key `namespaced-webhook.admission.k8s.io/<ns>.<config>.<webhook>`. `audit.AddAuditAnnotation` requires a qualified-name style key where the name part is ≤63 characters, and `ns.config.webhook` can reach 63+253+... characters. When over 63, the name part is truncated and suffixed with an 8-char hash of the full triple. This is documented in the contract. Value: `allowed=<bool>;mutated=<bool>`. Patches are never added.

## R8. Pause (FR-024, US6)

**Decision**: Annotation `admission.k8s.io/paused-until` is validated in the create/update strategy: RFC3339, in the future, ≤ 30 min ahead of `time.Now()`. On update, validation runs only if the value changed (so an existing expired annotation does not block unrelated edits). At dispatch the accessor checks `now < pausedUntil` and skips that config's hooks only. Skipping happens in hook selection, before the dispatcher, so cluster hooks, VAP/MAP and PSA are untouched (FR-020). The paused gauge is derived from the same check on a timer.

The `kubectl admission pause` command sets the annotation by PATCH; it refuses durations over 30 m client-side and the server enforces it regardless.

## R9. Operator configuration (FR-021)

**Decision**: Extend `WebhookAdmissionConfiguration` (`.../webhook/config/apis/webhookadmission`, v1) with an optional `namespacedWebhooks` block: `teamLabelKey` (default `team`), `excludedNamespaces` (default the three kube namespaces), `maxConfigsPerNamespace` (default 10), `allowedDestinations`. The block is read by both webhook plugins. Both plugins must be given consistent values; the apiserver already loads the file per plugin, and a mismatch is documented as unsupported.

Feature gate `NamespacedAdmissionWebhooks` (alpha, default false) in `staging/src/k8s.io/apiserver/pkg/features` and wired in `pkg/features`. The `v1alpha1` resources are served only when the gate and `--runtime-config=admissionregistration.k8s.io/v1alpha1=true` are both on. Gate off: no hooks selected, objects remain in etcd.

**Config limit** (Edge Cases): enforced in the validating webhook plugin's `Validate` step for CREATE of the two config kinds (count from the config informer). It is eventually consistent. Concurrent creates can briefly exceed the limit by the number of in-flight requests; documented as alpha behaviour. A registry strategy cannot count peers, and a separate plugin is not justified.

## R10. Storage, API, kubectl, RBAC

- **API**: new types in `staging/src/k8s.io/api/admissionregistration/v1alpha1`, internal types in `pkg/apis/admissionregistration`, validation in `pkg/apis/admissionregistration/validation`. They reuse `v1` webhook sub-types (`RuleWithOperations`, `MatchCondition`, `FailurePolicyType`, `SideEffectClass`) by value-conversion where possible. `scope` and `bearerTokenSecretRef` are new. A namespace selector field is absent (FR-001). Generated code comes from `make update` (never hand-edited, per AGENTS.md).
- **Registry**: `pkg/registry/admissionregistration/namespaced{validating,mutating}webhookconfiguration/{strategy.go,storage}`. Namespace-scoped, with `/status` subresource, short names `nvwc`/`nmwc`, registered in `rest/storage_apiserver.go` behind the gate.
- **RBAC**: add the verbs to the aggregated `admin` (write + read) and `view`/`edit` (read) roles in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, with `testdata` fixtures regenerated (FR-027). `edit` gets read only.
- **kubectl** (`staging/src/k8s.io/kubectl`): `pkg/cmd/admission/pause.go` (`kubectl admission pause`), `pkg/cmd/create/create_namespacedwebhook.go` (`create nvwc|nmwc` with `--url|--service`, `--rule`, `--scope`), and a describer in `pkg/describe` showing coverage and status.
- **Pod Security labels**: a reserved-name check at Namespace creation (spec Assumptions) is **out of scope for alpha**. FR-008 plus documentation is the alpha mitigation; recorded as a follow-up.
- **Metrics** (alpha stability) in `admission/metrics`: `apiserver_admission_namespaced_webhook_admission_duration_seconds{namespace,config,webhook,type,rejected}`, `..._rejection_count{namespace,config,reason}`, `..._paused{namespace,config}`.
  Cardinality is bounded by the 10×10 limits per namespace, and series are deleted when a config is removed.

## R11. Testing strategy

- Unit: coverage index, scope/FR-008, ordering, pause parsing, grant matching, redirect policy, dial guard, redaction sweep, error text, audit key truncation, strategy validation, defaults/roundtrip fuzz.
- API machinery: roundtrip/fuzz (`pkg/api/testing`, `pkg/apis/admissionregistration/fuzzer`), `staging/src/k8s.io/api/testdata` fixtures via `make update`, `test/integration/etcd/data.go` storage entries.
- Integration (`test/integration/apiserver/admissionwebhook/`): US1–US7 against a real apiserver with the gate on. These cover SC-003/004 (identical cluster decisions with and without feature), SC-008 (latency micro-benchmark).
- kubectl: `pkg/cmd/admission`, create command, describe unit tests.
- e2e: one conformance-free alpha e2e (`test/e2e/apimachinery/namespaced_webhook.go`, `[Feature:NamespacedAdmissionWebhooks]`) for SC-001/002.
