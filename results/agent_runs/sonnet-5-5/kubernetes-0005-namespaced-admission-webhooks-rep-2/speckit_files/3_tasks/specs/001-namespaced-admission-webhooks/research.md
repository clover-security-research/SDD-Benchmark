# Phase 0 Research: Namespaced Admission Webhooks

All decisions below were taken without reviewer input, per the invocation's instructions. Each resolves a planning-level unknown left by the spec.

## R-1: Where the logic lives
- **Decision**: Add a gated second `generic.Source` to the existing `MutatingAdmissionWebhook` and `ValidatingAdmissionWebhook` plugins, with logic in a new `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/` tree.
- **Rationale**: Ordering (namespaced mutating after cluster-level mutating and MAP) and reinvocation across both sets (FR-025) need one dispatcher round state. `generic/composite_webhook_source.go` and the manifest-based source already show sources being composed. Staging is the source of truth for apiserver code.
- **Alternatives**: Separate `NamespacedMutatingWebhook` plugins. Rejected: separate reinvocation contexts and a fragile ordering contract.

## R-2: Feature gate placement and version
- **Decision**: Register `NamespacedAdmissionWebhooks` in `staging/.../apiserver/pkg/features/kube_features.go` (alpha, `Version: 1.39`, default false), as `MutatingAdmissionPolicy` and `ManifestBasedAdmissionControlConfig` are, and reference it from `pkg/features`'s gate map.
- **Rationale**: The plugin is in staging and must not import `k8s.io/kubernetes`; the REST storage in `pkg/` can read the generic gate.
- **Alternatives**: Gate in `pkg/features` only. Rejected: unreachable from staging.

## R-3: Team recognition mechanism (FR-010)
- **Decision**: A namespace is in team T iff label `<teamKey>=T` AND annotation `admission.k8s.io/team-recognized=T`. A new plugin `NamespaceTeamRecognition` denies any write that adds, changes or removes that annotation unless the requester is authorized for the new RBAC verb `recognize-team` on `namespaces/<name>` (`namespaces` resource, cluster-level grant only). Because the annotation records the label value, a later label change makes the namespace unrecognized automatically, and nothing else needs to be revoked. The annotation is also in the protected-key list.
- **Rationale**: Only holders of cluster-level namespace-management authority can grant it, once per namespace, after which team admins self-serve (spec FR-010). It needs no new API kind. It fails closed: no annotation means no coverage. A team's own namespace needs recognition too, because its own Team-scoped config's coverage derives from its own recognition. `scope: Namespace` needs no recognition.
- **Alternatives**: (a) a cluster-scoped `TeamNamespace` CRD or API kind: more surface, needs its own lifecycle. (b) an RBAC-protected label: labels are what self-service flows set, and mixing them would break those flows. (c) Allow-list in plugin config: needs a restart per team.

## R-4: Coverage index and readiness
- **Decision**: One index goroutine fed by config informers (both kinds) and the Namespace informer. It builds an immutable snapshot, `map[namespace][]*namespacedConfig` after resolving scope, recognition, excluded namespaces and per-namespace limits, and swaps it via `atomic.Pointer`. Request path: load the pointer, look up the namespace, return. A nil or empty result skips everything. Dispatch is held until informers and the first snapshot are synced, bounded by the request context (spec edge case on restart). Namespace CREATE/UPDATE use the incoming object's labels and recognition annotation as the governing team value; everything else uses the snapshot.
- **Rationale**: Meets the <1 ms p99 target with no locks and no allocation on the miss path. Eventual consistency of seconds is allowed by the spec; coverage is never granted before recognition because the snapshot only contains recognized namespaces.
- **Alternatives**: Evaluate selectors per request via listers: O(configs) per request and makes the no-config path pay for it.

## R-5: Aggregate bound (FR-021)
- **Decision**: Defaults: 30 s total namespaced-webhook time and 50 namespaced calls per request. Both are configurable. The dispatcher derives a child context with the aggregate deadline; each call's timeout is `min(timeoutSeconds, remaining)`. When the budget is exhausted, the next webhook is treated as failed per its own `failurePolicy` with a message naming the budget. The count cap is applied after the deterministic sort.
- **Rationale**: Spec suggests 30 s. Bounding in the dispatcher is the only place that sees all sets for one request. Teams sharing a Team scope share a budget only within a single request, which is the isolation the spec asks for.

## R-6: Ordering (FR-025)
- **Decision**: Sort namespaced accessors by `(config name, namespace, webhook index)`. In the mutating plugin they are appended after cluster-level mutating accessors. Cluster-level `IfNeeded` reinvocation is untouched and includes the namespaced set in the reinvocation round. The validating plugin appends namespaced validating accessors to its existing parallel fan-out; any denial still denies, and none can short-circuit cluster-level validation.
- **Rationale**: Namespaced mutating changes are visible to all cluster-level validation (which runs after mutation). A namespaced allow cannot flip a cluster-level deny.
- **Open detail for tasks**: confirm where MAP mutation runs relative to `MutatingAdmissionWebhook` in `plugin/pkg/admission` ordering, and add a test pinning MAP, then cluster webhooks, then namespaced webhooks.

## R-7: Exclusions (FR-005, FR-012, FR-013)
- **Decision**: Reuse the existing virtual-resource and exemption logic used by the cluster webhook plugins (`ExcludeAdmissionWebhookVirtualResources`). Add: skip the two namespaced kinds; skip excluded namespaces; for cluster-scoped requests only call webhooks for Namespace CREATE/UPDATE, treating the Namespace name as the covered namespace; skip Namespace DELETE. Validation at the registry rejects creating configs in excluded namespaces.
- **Rationale**: Keeps one exemption list, so cluster-level and namespaced behavior stay aligned.

## R-8: Protecting Namespace state (FR-015, FR-016)
- **Decision**: Package `protect`. For mutating: after a namespaced webhook patch, compute the diff on the Namespace; revert any protected label or annotation key (default list: `pod-security.kubernetes.io/*`, the team label key, `*.kubernetes.io/*`, `kubernetes.io/*`, `*.k8s.io/*`, `k8s.io/*`, plus the recognition annotation), and revert `spec`, finalizers and status. Record discarded keys as an admission warning and an audit annotation. For validating: if the old/new Namespace objects differ on any protected key, a namespaced validating result is recorded as informational (never denies). Ordinary-key rejections are honored.
- **Rationale**: Matches User Story 6. Reverting post-hoc at the accessor boundary needs no cooperation from the webhook.
- **Alternatives**: Refusing to call webhooks for platform-account requests. Rejected: breaks FR-011 (called whoever makes the request).

## R-9: Credentials (FR-018, FR-019)
- **Decision**:
  - Create/update time (registry `authz.go`, same pattern as VAP `authz.go`): for an own-namespace Secret, a `SubjectAccessReview`-style check that the user can `get` that Secret; for another namespace, require publication. Failure messages name the credential reference and say it is not available to this namespace.
  - Publication is expressed as Secret annotations: `admission.k8s.io/published-to` (comma list of `ns:<name>` / `team:<value>`) and `admission.k8s.io/published-hosts` (comma list of hosts). Those annotations are only meaningful on cross-namespace use; a tenant can only publish Secrets it can already edit, so publishing exposes nothing new.
  - Call time (authoritative): the credentials resolver re-checks publication and host binding on every cache fill, reads via the loopback client, and caches the value for at most 5 min. It fails per `failurePolicy` and names the reference (never the value). Host comparison is on the final dialed URL host.
- **Rationale**: Create-time checks are UX; call-time checks are the security boundary, since publication can be revoked and the creator's permissions can change.
- **Alternatives**: A dedicated `PublishedCredential` kind. Rejected: more API surface for alpha.

## R-10: Outbound client (FR-018–FR-023, FR-028)
- **Decision**: Package `namespaced/client` wraps the network path the cluster-level `ClientManager` uses (egress selector, proxy transport, TLS rules identical, FR-023) with:
  - a `net.Dialer.Control` hook that checks the resolved IP, and so applies after DNS and on every redirect, against the off-limits ranges (default loopback, link-local, `169.254.169.254` and cloud metadata ranges, and control-plane component addresses learned from the apiserver's own bind/advertise addresses and config) and an optional operator URL allow-list;
  - `CheckRedirect` allowing at most 3 redirects, same host, `https` only; on refusal it returns an error that names the target host and never reads the body;
  - an `Authorization: Bearer` RoundTripper that attaches the token only when the request host equals the credential's bound host, and strips it otherwise;
  - an error sanitizer that reads at most 1 KiB, strips non-printable bytes, redacts the token value and omits any body from redirected or refused destinations.
  - `service` references resolve exactly as cluster-level webhooks do and skip the destination policy (FR-022).
- **Rationale**: IP checks in the dial hook defeat DNS-rebinding and redirect tricks that URL-string checks miss.

## R-11: Status, events, rate limiting (FR-007, FR-029)
- **Decision**: Calls record `(lastCallTime, lastError)` in memory. A single status writer goroutine, started by a post-start hook with the loopback client, flushes dirty configs at most once per 60 s each, and writes only to the `status` subresource. Events (`WebhookCallFailed`, `WebhookTimeout`) use an `EventRecorder` with a spam filter, emitted after repeated failures. Users cannot write status because the aggregated roles grant the main resource only, not `/status`; the strategy also resets user-supplied status on create and update.
- **Rationale**: No storage write per admission request (User Story 4, scenario 6).

## R-12: Metrics and audit (FR-030)
- **Decision**: New metrics in `namespaced/metrics`: `apiserver_admission_namespaced_webhook_duration_seconds{namespace,config,webhook,type,rejected}`, `apiserver_admission_namespaced_webhook_rejection_count{type,reason}` (fixed reasons: `webhook_denied`, `call_failed`, `timeout`, `budget_exceeded`, `credential_error`, `destination_refused`), and `apiserver_admission_namespaced_webhook_paused{namespace,config}`. High-cardinality labels pass through a limiter that admits the first 500 distinct `(namespace,config,webhook)` tuples and maps the rest to `other`. Audit: one annotation per call, key `<namespace>.<config>.<webhook>` form (extension of the existing `mutation.webhook.admission.k8s.io/round_N_index_M` pattern), value JSON with `allowed`, `mutated`, and `paths` (path and op only, no values). The existing `webhookAnnotator` patch annotation is not used.
- **Rationale**: Bounded cardinality (User Story 7, scenario 3); the existing patch annotation copies patch values and so is excluded.

## R-13: Operator settings (FR-031)
- **Decision**: A new plugin config type `NamespacedWebhookConfiguration` (v1alpha1) in `AdmissionConfiguration` for both webhook plugins, with: `teamLabelKey` (default `team`), `excludedNamespaces`, `maxConfigsPerNamespace` (10), `destinationPolicy{denyCIDRs, allowedURLPrefixes}`, `protectedKeys`, `aggregateTimeout` (30 s), `maxCallsPerRequest` (50). Validation rejects unsafe values (for example removing loopback from the deny list is allowed only explicitly, but an empty team label key is not). Applied at start-up only ("after restart").
- **Rationale**: Existing admission plugins (PodSecurity, EventRateLimit) are tuned this way; no new apiserver flags.
- **Alternatives**: Command-line flags: they would need new options plumbing in `pkg/controlplane/apiserver/options`.

## R-14: Delivery slicing and generated code
- **Decision**: Tasks should deliver in PR-sized layers: (1) gate, API types, validation and registry with generated code; (2) RBAC bootstrap roles; (3) coverage index and namespaced source, with the Namespace-scope MVP (User Story 1); (4) recognition plugin and Team scope (User Story 2); (5) client, credentials and destination policy (User Story 3); (6) errors, status, events (User Story 4); (7) pause and kubectl (User Story 5); (8) Namespace protection (User Story 6); (9) config, metrics and audit (User Story 7). Generated code comes from `make update` only.

## R-15: Pause semantics
- **Decision**: Validation in the registry strategy: `admission.k8s.io/paused-until` must parse as RFC 3339, be after `now`, and be at most `now+30m` on write. Clearing (deleting the annotation) is always allowed. The dispatch-time check compares against the current clock so expiry needs no write. Update authority is the config's own update verb, which is `admin` only; `edit` stays denied. The skip affects only that config's accessors.
