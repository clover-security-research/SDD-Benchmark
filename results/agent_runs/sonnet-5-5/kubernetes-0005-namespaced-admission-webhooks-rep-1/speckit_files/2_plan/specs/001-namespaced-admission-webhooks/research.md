# Research: Namespaced Admission Webhooks

All Technical Context items resolved; no `NEEDS CLARIFICATION` remains. Decisions made without an available reviewer are marked **(assumed)**.

## R1. Where the runtime lives
- **Decision**: Two new plugins, `NamespacedMutatingAdmissionWebhook` and `NamespacedValidatingAdmissionWebhook`, under `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/`, reusing `generic`, `predicates/{rules,object}`, `matchconditions`, `request` and `util.ClientManager`.
- **Rationale**: Existing plugins take a cluster-wide `Source`, evaluate `namespaceSelector`, and are the platform's trust anchor. A separate stage makes FR-014/FR-015 ordering and "gate off = zero effect" structural.
- **Alternatives**: Extend the existing sources with namespaced configs (rejected: mixes trust domains, risks changing existing behavior); an out-of-tree aggregated server (rejected: cannot sit inside the admission chain).

## R2. Ordering and reinvocation
- **Decision**: In `AllOrderedPlugins`, put the namespaced mutating plugin directly after `MutatingAdmissionWebhook` (which already follows `MutatingAdmissionPolicy`), and the namespaced validating plugin directly after `ValidatingAdmissionWebhook`, before `ResourceQuota`.
- **Rationale**: Mutation runs strictly after platform mutation; validation sees the final object. `admission/reinvocation.go` reruns the whole mutating chain when a plugin requests reinvocation, so reinvocation across both sets needs no new mechanism. Pod Security runs earlier in the chain as a validator on the object as mutated so far; the protected-key check (R7) covers its only gap.
- **Alternatives**: Run both validators inside one plugin (rejected: doubles the blast radius of a bug and breaks per-plugin enable/disable).
- **Note to verify during implementation**: `PodSecurity` is registered before the webhook block; confirm it does not need to re-evaluate namespace labels changed by a namespaced mutator. R7 makes that change impossible, so no re-evaluation is needed.

## R3. Coverage resolution and the latency budget
- **Decision**: A `coverage` index keyed by namespace, rebuilt from informers on NamespacedValidating/Mutating configs and Namespaces. Fast path: if the request's namespace maps to no webhooks, return immediately after one atomic load. Team scope resolves the team value from the **config namespace's** label and matches namespaces with equal label value (FR-005). Excluded namespaces are removed from the index.
- **Rationale**: Meets the 1 ms p99 budget without per-request lists. Informer lag is observable via a metric (spec edge case).
- **Alternatives**: Per-request label lookup (rejected: allocation and lock cost on every request); `namespaceSelector` reuse (rejected by FR-002).
- **Namespace-object requests**: attribute namespace is the Namespace's own name for CREATE/UPDATE only, resolved from the request object's labels (edge case: label changes). DELETE and other cluster-scoped kinds never match (FR-007).
- **Self-reference exclusion**: both config kinds (namespaced and cluster-level) are dropped at match time for namespaced webhooks (FR-007, Story 6.6).

## R4. API shape
- **Decision**: One internal and one v1alpha1 type per kind, `Webhooks []NamespacedWebhook`, where `NamespacedWebhook` is the cluster-level webhook fields minus `namespaceSelector`, `matchPolicy` kept (**assumed**, needed for subresource/version equivalence), plus `Scope` and `ClientConfig.CredentialRef`. Status subresource with `coveredNamespaces`, `lastCallTime`, `lastError`. Pause is the annotation `admission.k8s.io/paused-until`.
- **Rationale**: Lets `generic.WebhookAccessor` be implemented by a thin adapter over the existing accessor logic. Status as a subresource keeps team writes to spec separate from server writes.
- **Alternatives**: Embedding `v1.ValidatingWebhook` (rejected: would carry `namespaceSelector` and be hard to reject cleanly); pause as a spec field (rejected: spec mandates annotation).

## R5. Authorization for Team scope and cross-namespace Secrets
- **Decision**: Registry strategies perform authorization checks in the same style as `validatingadmissionpolicybinding/authz.go`, using the request's `authorizer`:
  - Team scope requires verb `use` on a virtual subresource-like resource: `admissionregistration.k8s.io`, resource `namespacedwebhookteams`, `resourceName=<team value>` **(assumed name)**. Not in the default `admin` role.
  - A Secret reference outside the config's namespace is accepted only when a `SecretAvailability`-style grant exists: the Secret owner holds the authority, expressed as the Secret carrying the annotation `admission.k8s.io/available-to-namespaces` (comma list) or `.../available-to-teams` **(assumed)**, settable only by those who can update the Secret. Annotation on the Secret avoids a new kind for alpha.
  - Write-time checks are repeated at call time from informers (fail closed).
- **Rationale**: Satisfies FR-006/FR-009 without new kinds; SAR-based checks follow existing conventions.
- **Alternatives**: A new `SecretAccess` kind (rejected for alpha: more API surface); RBAC `get` on the Secret by the config author (rejected: contradicts Story 4.2, team must not read the value).
- **Risk**: Anyone who can update a Secret can broaden its availability. That is the Secret owner's authority by definition.

## R6. Calls: destinations, redirects, credentials
- **Decision**:
  - `guard` resolves a `url` host and rejects loopback, link-local, metadata (169.254.169.254, fd00:ec2::254, `metadata.google.internal`) and the API server's own endpoints, at write time and again at dial time via a custom `DialContext` check on the resolved IP, which also defeats DNS rebinding. Service references are checked against own namespace, same-team namespaces, or the operator allow-list.
  - Dedicated `http.Client` per webhook, built from the shared `ClientManager` TLS settings, with `CheckRedirect` allowing at most 3 hops, https only, and stripping `Authorization` when the host changes (FR-011 also says never forward, so the header is only attached by a custom RoundTripper bound to the configured host).
  - Bearer token attached by that RoundTripper, read from a lister-backed Secret getter with a 5-minute cache.
  - Redaction helper replaces the token (and any prefix of length ≥ 8 **(assumed)**) in errors, statuses, events, logs and metric labels.
- **Rationale**: Dial-time validation is the only check that holds against DNS changes.
- **Alternatives**: Write-time-only validation (rejected: FR-008c); following redirects with the stock client (rejected: forwards `Authorization` on same-host-only by default, but allows http downgrade).

## R7. Protected keys on Namespace mutation
- **Decision**: After a namespaced mutating webhook returns patches, the dispatcher applies them to a copy, diffs labels, and if any `pod-security.kubernetes.io/*` key or the team label key changed, rejects the request with `<namespace>/<config>/<webhook>: label "<key>" is protected` (FR-015, same format as FR-012). The object is not modified.
- **Rationale**: Closes the "last mutator wins past Pod Security" gap.
- **Alternatives**: Silently drop the patch (rejected: spec says reject with message naming the key).

## R8. Status, events, pause, audit, metrics
- **Decision**:
  - Status writer: per-config in-memory aggregator flushing at most once per 30 s **(assumed)** with `status` subresource patches; events through the `events.k8s.io` recorder with an `EventAggregator`/spam filter and per-config 1/min limit **(assumed)**. `coveredNamespaces` is recomputed by the controller loop in the plugin when the index changes.
  - Pause: validated on write (≤ 30 min ahead, RFC 3339, not in the past) in the strategy; evaluated at call time as `now < paused-until`; per-config, no cleanup.
  - Audit: `audit.AddAuditAnnotation` with key `namespacedwebhook.admission.k8s.io/<namespace>/<config>/<webhook>` and value `allowed=<bool>,mutated=<bool>`. No `patch` annotation.
  - Metrics: three families in `component-base/metrics` (duration histogram, rejection counter, paused gauge) labelled by namespace/config/webhook as in FR-019. Cardinality is bounded by the per-namespace limits **(accepted risk, alpha)**.
- **Rationale**: Re-uses existing audit and metrics registries; limits prevent write storms (FR-018).

## R9. Operator settings
- **Decision**: Three kube-apiserver flags plus one allow-list flag, wired through `pkg/kubeapiserver/options` (gate-gated registration), passed to plugins via plugin initializer: `--namespaced-webhook-team-label-key` (default `team`), `--namespaced-webhook-excluded-namespaces` (default `kube-system,kube-public,kube-node-lease`), `--namespaced-webhook-max-configs-per-namespace` (default 10), `--namespaced-webhook-service-namespace-allowlist` (default empty) **(assumed flag names)**.
- **Rationale**: AGENTS/`plugins.go` comments say new plugins should not use legacy plugin flags. Flags on the server options are the standard route for operator settings; an admission plugin config file was considered but is not available to the validation strategy in `pkg/registry`.
- **Alternatives**: Admission configuration file for the plugin (rejected: the registry strategy needs the same limits at write time).
- **Limit enforcement**: "11th config in a namespace" is enforced in the strategy via a lister count (racy by nature, same as other soft limits; accepted for alpha).

## R10. kubectl and RBAC
- **Decision**: `kubectl create nvwc|nmwc` follow `create_*.go` style; `kubectl admission pause -n <ns> <name> --for=<duration>` is a new command group under `staging/src/k8s.io/kubectl/pkg/cmd/admission` that patches the annotation (kind inferred by trying both resources; `--kind` flag optional **(assumed)**); `describe` additions in `kubectl/pkg/describe`. Bootstrap policy: `admin` gets write on both resources (feature-gated rule list), `view` gets read including `/status`; `edit` unchanged **(assumed)**.
- **Rationale**: Gated RBAC uses the existing `cluster-roles-featuregates.yaml` fixture path.

## R11. Gate and versioning
- **Decision**: `NamespacedAdmissionWebhooks` defined in `k8s.io/apiserver/pkg/features` (alpha, default false, version 1.39) and mirrored in `pkg/features` versioned map. Kinds served only when on (`storage_apiserver.go` checks the gate), so stored data stays in etcd while off. Plugins check the gate in `ValidateInitialization`/`InspectFeatureGates` and no-op when off.
- **Rationale**: Mirrors `MutatingAdmissionPolicy` and `ConditionalAuthorization`.
