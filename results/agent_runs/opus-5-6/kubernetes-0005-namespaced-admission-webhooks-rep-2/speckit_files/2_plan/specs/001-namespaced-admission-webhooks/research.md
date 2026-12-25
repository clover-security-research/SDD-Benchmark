# Research: Namespaced Admission Webhooks

Decisions behind [plan.md](./plan.md). Code references are to this checkout. No NEEDS CLARIFICATION items remain; choices made without a reviewer are marked **(assumed)**.

## R1. Where mutation runs in the chain

- **Decision**: A new plugin, `NamespacedMutatingAdmissionWebhook`, placed in `AllOrderedPlugins` directly after `NamespaceExists`, ahead of every other in-tree plugin. It returns immediately when `IsReinvoke()` is true, never calls `SetShouldReinvoke()`, and runs its own single extra round for `IfNeeded`.
- **Rationale**: FR-017 needs platform mutation to treat team output as user input. In-tree plugins matter as much as webhooks: `NodeRestriction` checks only in `Admit`, and `LimitRanger`, `ServiceAccount`, `Priority` and `AlwaysPullImages` mutate there. Running before all of them means injected sidecars get platform defaults, with no extra pass. `MutatingAdmissionWebhook` detects changes by comparing its own last output, so its reinvocation behaviour is untouched.
- **Alternatives considered**: Just before `MutatingAdmissionPolicy`: satisfies the letter of FR-017, but bypasses admit-only built-ins unless a chain reinvoke is forced, which changes when platform webhooks rerun. Extending `MutatingAdmissionWebhook`: shares its client cache, identity and reinvocation state, all of which must be separate.

## R2. Where validation runs

- **Decision**: `NamespacedValidatingAdmissionWebhook`, after `ValidatingAdmissionWebhook` and before `ResourceQuota`.
- **Rationale**: All validators see the final object. Platform rejections return first, so rejected objects are not sent to teams, and quota stays last because it reserves usage.
- **Alternatives considered**: Before platform validators: needless calls and disclosure.

## R3. Package location and reuse

- **Decision**: Implement in `plugin/pkg/admission/namespacedwebhook`, registered only by kube-apiserver. Extract `ShouldCallHook` from `generic.Webhook` into an exported `generic.HookMatcher` that `Webhook` embeds. Reuse `webhook.New*WebhookAccessor`, `request.CreateAdmissionObjects` and `request.VerifyAdmissionResponse`. Do not reuse `ClientManager` or the existing dispatchers.
- **Rationale**: Rule, object-selector, equivalence and match-condition semantics must stay identical to cluster-level webhooks. Transport, errors, audit and enforcement must not. Kube-only plugins already live in `plugin/pkg/admission`.
- **Detail**: Accessors get a converted `v1` webhook with an empty namespace selector, `admissionReviewVersions: ["v1"]` (FR-016; otherwise a list starting with `v1beta1` would send v1beta1) and the constant name `namespaced`. The constant matters: match-condition metrics use the webhook name as a label and never delete series. Real identity lives in our wrapper.
- **Custom resources**: apiextensions-apiserver copies kube-apiserver's `genericConfig`, including `AdmissionControl` (`pkg/controlplane/apiserver/apiextensions.go`), so CRs are covered by the same plugin instance.
- **Alternatives considered**: Register in `staging/.../server/plugins.go`: every aggregated API server would then need to read configs, namespaces and Secrets. **Requests served by aggregated API servers are therefore not covered in alpha (assumed)**; document it.

## R4. Coverage lookup

- **Decision**: An immutable snapshot built from the two config informers holds `byHome[namespace]` and `byTeam[value]`. Per request: skip excluded namespaces; read the namespace label only if `byTeam` is non-empty; for each team hook, require the home namespace's *current* label to equal `authorizedTeam`. Use `namespace.Matcher`'s lister with live-GET fallback, so a just-created namespace is covered (FR-006). For Namespace CREATE/UPDATE, read the label from the submitted object; subresources and DELETE are not dispatched.
- **Not ready or lookup failed**: return a retryable `ServerTimeout`, never skip. Excluded namespaces and cluster-scoped requests are decided before waiting for sync, so kube-system can always start.
- **Caching**: Accessors, with their compiled CEL, are cached by `(UID, generation)`. Status writes arrive up to twice a minute per config and must not trigger recompilation.
- **Alternatives considered**: Evaluating a label selector per config: O(all configs) per request, breaks SC-008.

## R5. Team authority

- **Decision**: Cluster-scoped virtual permission: verb `cover`, group `admissionregistration.k8s.io`, resource `webhookteams`, `resourceNames: [<team value>]`. The check has an empty namespace, so only a ClusterRoleBinding satisfies it and a namespace admin with `*` in their namespace cannot. Same pattern as `signers` (`pkg/certauthorization`).
- **Recording**: Top-level `authorizedTeam`, written only by the main-resource strategy; user input is overwritten and the field is in `GetResetFields`. Precedent: CSR `spec.username`. Not in `status`, because status writers could then forge authority.
- **When it is evaluated**:
  1. Create, or update that changes `webhooks`: if the home namespace has a non-empty label and the requester holds the permission, record it; otherwise record `""`. If a `scope: Team` webhook then has no recorded team, refuse and name the permission.
  2. Update that changes nothing the user controls (a pure re-save): record the current label if the requester holds the permission; otherwise leave it.
  3. Update of metadata only (pause, labels, finalizers): never touch it.
- **Rationale for 3**: Otherwise a cluster-admin pausing a relabelled config would silently authorize it for the new team, a confused deputy.
- **Consequence**: client-side `kubectl apply` sends nothing for an identical manifest, so re-saving means `kubectl replace` or `kubectl apply --server-side`. Document it.

## R6. Write-time reference checks

- **Decision**: In the registry strategies, following `validatingadmissionpolicybinding/authz.go`, whenever `webhooks` changes:

| Reference | Requirement |
|---|---|
| Service in home namespace | none |
| Service elsewhere | `create` on `services/proxy`, that name and namespace |
| Secret in home namespace | `get` on that Secret |
| Secret elsewhere | publisher declaration matches consumer and URL (R9) |

- **Rationale**: Strategies run after mutating admission, so they check the object actually stored, and apply even if the admission plugin is disabled. All webhooks in the config are rechecked, not only changed ones.
- **Alternatives considered**: Checks in the validating plugin: could be turned off with `--disable-admission-plugins`.

## R7. Outbound client

- **Decision**: A dedicated `net/http` client. From the existing `AuthenticationInfoResolverWrapper` (called with an anonymous delegate) copy **only** `Dial`; discard every other field. Redirects are followed manually.
- **Rationale**: The existing path cannot meet the spec: `NewDefaultAuthenticationInfoResolverWrapper` returns the loopback client config for `kubernetes.default.svc`; rest clients follow up to 10 redirects and Go forwards `Authorization` to subdomains; response reads are unbounded; the client LRU (200 entries) is shared with platform webhooks (FR-027).
- **Fixed properties**: `Proxy: nil` (an environment proxy would hide the real address; use an egress selector instead), HTTP/1.1, compression disabled, response capped at 8 MiB, TLS 1.2+, no insecure option.

## R8. Destination safety

- **URL destinations**: resolve DNS in the API server, reject the call if **any** returned address is forbidden, then dial the checked IP literal through the control-plane egress dialer with the original host as TLS server name. This closes rebinding, and holds for proxying egress selectors that would otherwise resolve remotely.
- **Always forbidden**: loopback, link-local, unspecified, multicast, reserved/broadcast, and cloud metadata addresses outside link-local (`fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`, `192.0.0.192`). IPv4 embedded in IPv6 (mapped, NAT64 `64:ff9b::/96`, 6to4) is unwrapped first.
- **Forbidden unless allowed**: RFC 1918, ULA `fc00::/7`, CGNAT `100.64.0.0/10`.
- **Service destinations**: re-read the Service per connection and refuse `ExternalName`. `proxy.ResolveCluster` happily returns the external name, which would bypass every rule above. Resolved addresses must also pass the always-forbidden list; private ranges are expected.
- **API server as destination (FR-013)**: refuse `default/kubernetes`, `kubernetes.default*` names, addresses in the `default/kubernetes` EndpointSlices and Service, and `deniedHosts`. Also, before sending any bytes, refuse a peer whose leaf certificate carries the exact DNS name `kubernetes.default.svc` or equals this server's serving certificate. That catches load-balancer names and team Services with hand-written endpoints. A load balancer that terminates TLS with another certificate must be listed in `deniedHosts` or `deniedCIDRs`; that is the one form the server cannot discover.
- **Redirects**: at most 3, 307/308 only, each re-running every check; none for Services.

## R9. Shared credential declaration

- **Decision**: One annotation on the Secret, `admission.k8s.io/webhook-credential-policy`, holding strict JSON: `namespaces`, `teams`, `urlPrefixes`, optional `caKey`. Anything unparsable or unknown means "not approved".
- **Rationale**: One value is atomic; separate annotations can be half-updated. Changing it requires write access to the Secret, which is the publisher's authority.
- **URL matching**: compare scheme, lower-cased host, effective port, then path on segment boundaries. Refuse URLs whose path contains dot segments, backslashes, or percent-encoded `/`, `\` or `.`.
- **Constraints**: shared credentials need a `url` destination, and refuse a team `caBundle` rather than ignoring it.
- **Alternatives considered**: `ReferenceGrant`-style CRD: not in core and cannot state destinations. RBAC `get` on the Secret: discloses the value.

## R10. Reading Secrets

- **Decision**: Live GET through the loopback client on first use, cached 1 minute, singleflight, negative results cached 10 seconds. If refresh fails, keep the old value until 4 minutes after its last successful read, then fail calls. Approval is re-evaluated on every call from the cached Secret.
- **Rationale**: Gives a hard bound under the 5 minutes in FR-026. An informer has no staleness bound when its watch stalls.
- **Token handling**: trim one trailing newline; refuse values with characters invalid in a header.

## R11. The 30-second budget and per-request state

- **Decision**: A `NamespacedWebhookState` in the request context, installed by a small filter next to `WithLatencyTrackers` in `DefaultBuildHandlerChain` when the gate is on. It accumulates wall-clock time while at least one call is active, and hands out audit sequence numbers.
- **Rationale**: Attributes and reinvocation context cannot carry it: `NewAttributesRecord` is called separately for admit and validate, and again on each conflict retry. Wall-clock union, not a sum, is what "adds at most 30 seconds" means for parallel validators.
- **Counted**: DNS, credential reads, queueing and redirects.
- **Known effect**: a `deletecollection` shares one budget across all items. Namespace deletion retries and makes progress each time.
- **Objects that must not be blocked (FR-020)**: their budget is also capped at one third of the time left before the request deadline, so slow webhooks cannot veto by using up the client's timeout.

## R12. Isolation and load

- **Decision**: Own transports, plus at most 50 in-flight calls per home namespace (constant in alpha). Waiting counts against the budget; expiry is a call failure.
- **Limit**: A slow webhook still holds the requester's API Priority and Fairness seat, as cluster webhooks do today, bounded by the 30 seconds.

## R13. Audit

- **Decision**: Call `AddAnnotation` with key `namespaced-webhook.admission.k8s.io/call_<seq>` and a JSON value (see contract). `seq` comes from R11, unique per request.
- **Rationale**: `addAuditAnnotationLocked` drops a second, different value for an existing key. With index-based keys, a conflict retry would leave the first attempt's record in place and break SC-007. `attempt` in the value identifies the final one.
- **Changed paths**: a structural diff of the object before and after, not the patch operations, which can describe no-ops and moves. Response audit annotations are discarded.

## R14. Errors and remote text

- **Decision**: Build `Status` ourselves; do not use `ToStatusErr`, which copies the webhook's whole Status. Keep the message, a 4xx code (else 400) and reason; drop details. Failed-closed calls return 500 as today.
- **Sanitizing order**: read limit plus token length, redact, strip control characters, then truncate. Truncating first could leave half a token. Redact raw, base64, URL-escaped and JSON-escaped forms.
- **Limits**: failure body 1 KiB, denial message 8 KiB, warnings 1 KiB per request in total, so team warnings cannot crowd platform warnings out of the 4 KiB header allowance.

## R15. Protected objects

- **Never dispatched**: both new kinds with all subresources, and `exclusion.Excluded()` (including the namespaced `localsubjectaccessreviews`). The latter is unconditional, not tied to `ExcludeAdmissionWebhookVirtualResources`: a team that can rewrite an access review can change an authorization answer. This narrows FR-009's "all matching requests" **(assumed)** and matches current defaults.
- **Mutation withheld**: for FR-018 types (plus subresources and equivalent resources) and FR-021 identities, matching mutating webhooks are not called at all; audit says `MutationWithheld`.
- **Namespace objects**: apply the patch to a copy, restore allowed label keys, require deep equality with the original; otherwise discard the whole response.
- **Platform guardrails on the new kinds (FR-004)**: `IsExemptAdmissionConfigurationResource` lists kinds explicitly, so leaving the new ones out is sufficient. A test must pin that.

## R16. Status and events

- **Decision**: Written by the API servers through the loopback client. Each batches observations and writes at most every 30 seconds with jitter, only if newer than what is stored, merging on conflict. Coverage count is written only on change.
- **Rationale**: Call outcomes exist only in API servers, and the count needs the operator's label key and exclusions, which kube-controller-manager lacks.
- **Events**: after 3 failures within 5 minutes, at most one per config, reason and 5 minutes. The event is itself admitted in the home namespace, so a failing webhook matching events may block it; status still works because writes to the new kinds are never intercepted.

## R17. Operator settings

- **Decision**: `--namespaced-admission-webhook-config` naming a `NamespacedAdmissionWebhookConfiguration` file (`apiserver.config.k8s.io/v1alpha1`), read at startup; defaults apply if unset.
- **Rationale**: The registry strategy and both plugins need the same values. Per-plugin admission configuration cannot reach the registry. Matches `--authorization-config`.

## R18. Gate, API enablement and version

- **Decision**: Gate in `staging/src/k8s.io/apiserver/pkg/features`, alpha at 1.39, default off. Storage registered only if the gate is on (as for `PodCertificateRequest`). If the gate is on but `admissionregistration.k8s.io/v1alpha1` is not served, startup fails with a message giving the `--runtime-config` value; otherwise informers never sync and namespaced writes are refused forever.
- **Prerequisite**: `DefaultKubeBinaryVersion` is still `1.38` here. A gate introduced at 1.39 is pre-alpha and cannot be set until the release team's version bump lands. Do not include that bump in this work, and do not register at 1.38 to work around it. Unit tests can use an emulated version; integration tests and the quickstart need the bump.

## R19. Per-namespace config limit

- **Decision**: On create, list both kinds in the namespace from storage under an in-process per-namespace lock.
- **Limit**: Simultaneous creates on different API servers can overshoot by at most the number of servers minus one, because storage has no transaction across kinds. This is a load limit, not a security boundary. Existing configs are never disabled if the setting is lowered.

## R20. API shape

- **Decision**: Hand-written `v1alpha1` types with declarative validation tags. Keep a `namespaceSelector` field that is always refused.
- **Rationale**: If it were absent from the schema, default field validation would drop it with only a warning, and the webhook would run with wider matching than its author wrote. FR-001 requires refusal.
- **Review versions**: `admissionReviewVersions` must include `v1`.

## R21. kubectl

- **Decision**: New `kubectl admission pause`, describers for both kinds, and `v1alpha1` in kubectl's scheme. "Create" means `kubectl create -f` and `apply`; no flag-based generator, as cluster-level kinds have none **(assumed)**.
- **Ambiguity**: accept `NAME`, `nvwc/NAME` or `nmwc/NAME`; if a bare name exists in both kinds, fail and list both.
