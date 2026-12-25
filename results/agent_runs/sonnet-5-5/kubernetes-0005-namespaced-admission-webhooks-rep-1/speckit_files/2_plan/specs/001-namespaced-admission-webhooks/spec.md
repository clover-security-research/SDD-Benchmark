# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`): let the team that owns a set of namespaces plug its own validating and mutating webhooks into the API server for those namespaces, without a cluster-admin ticket and without waiting for the platform team's policy release train."

## Overview

Admission webhooks are configured with cluster-scoped objects, so only cluster administrators can add one. Teams that need their own rules (registry allow-lists, sidecar injection, PCI checks, cost-center labels) queue behind the platform team. This feature lets a team register validating and mutating webhooks that apply to its own namespaces, using the access the team already has.

The PRD's goals G1–G6 are the acceptance bar. Where a PRD requirement contradicts one of those goals (mainly G2 "platform guardrails are unchanged" and G6 "bounded blast radius"), this spec follows the goal and records the change under **Decisions Departing From the PRD**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team registers a validating webhook for its namespace (Priority: P1)

A team admin creates a namespaced validating webhook configuration in their namespace. From then on, every matching request in that namespace is sent to the team's policy service and rejected or allowed according to its answer. Platform-level policy is not affected.

**Why this priority**: This is the core value (G1): a team gets its own guardrail without a cluster-admin ticket. It works alone as an MVP.

**Independent Test**: With the feature enabled, a user with the standard `admin` role in one namespace creates a config for Pods. A non-compliant Pod is rejected, and the same Pod in another namespace is not sent to the webhook.

**Acceptance Scenarios**:

1. **Given** an `admin` of namespace `payments-prod` and no cluster-admin help, **When** they create a namespaced validating config matching Pods and Deployments, **Then** it is accepted and matching requests in `payments-prod` reach their webhook.
2. **Given** the webhook rejects a Pod, **When** a user applies that Pod, **Then** the request fails and the user sees the webhook's message prefixed with `<namespace>/<config>/<webhook>`.
3. **Given** a cluster-level validating webhook, a `ValidatingAdmissionPolicy` or Pod Security Admission would reject a request, **When** the team's webhook would allow it, **Then** the request is still rejected, and the reverse also holds.
4. **Given** a request in another team's namespace, **When** it matches the config's rules, **Then** the team's webhook is not called and never sees the request.
5. **Given** a user holding only `view` in the namespace, **When** they list the configs, **Then** they can read them (status included) but not change them.

---

### User Story 2 - Team registers a mutating webhook that applies after platform mutation (Priority: P1)

A team registers a mutating webhook (egress sidecar, default resource requests). It runs after cluster-level mutating webhooks and mutating policies, so team defaults are applied to the platform's output.

**Why this priority**: Mutation is the second half of the extension point and has an ordering contract that platform teams depend on.

**Independent Test**: Install one cluster-level mutating webhook and one namespaced one that both set the same field. The namespaced value wins in the stored object. Validating webhooks see the final object.

**Acceptance Scenarios**:

1. **Given** cluster-level and namespaced mutating webhooks both match, **When** a request is admitted, **Then** the cluster-level mutating webhooks and mutating admission policies run first and the namespaced ones run after.
2. **Given** a webhook sets `reinvocationPolicy: IfNeeded`, **When** a later mutator changes the object, **Then** reinvocation works across both sets as it does today.
3. **Given** the namespaced mutation changed the object, **When** the validating phase runs, **Then** all validators, including the team's, see the final object.
4. **Given** a namespaced mutating webhook that tries to change a Pod Security label on a Namespace, **When** the response is applied, **Then** that change is not applied (see User Story 7).

---

### User Story 3 - One config covers all of a team's namespaces, including future ones (Priority: P2)

A team sets `scope: Team` on a webhook so it covers every namespace of the team, now and later. A new feature-branch namespace is covered the moment it exists.

**Why this priority**: It removes the 40-copies problem (G3), but the feature is already useful without it.

**Independent Test**: Create a Team-scoped config, then create a new namespace carrying the team's label. The next matching request in it reaches the webhook. A namespace with a different team label is untouched.

**Acceptance Scenarios**:

1. **Given** a Team-scoped config and 14 namespaces labelled for the team, **When** matching requests arrive in each, **Then** the webhook is called for all 14 and `status.coveredNamespaces` reads 14.
2. **Given** a namespace created after the config, **When** its first matching request arrives, **Then** the webhook is called, with no config change and no observable delay beyond informer propagation.
3. **Given** a namespace whose team label is removed or changed, **When** the next request arrives, **Then** it is no longer covered.
4. **Given** a namespace in the excluded list (default `kube-system`, `kube-public`, `kube-node-lease`), **When** requests arrive, **Then** no namespaced webhook is called, whatever its scope or labels.
5. **Given** a user who can create namespaces, **When** they create a namespace labelled with another team's value, **Then** only that namespace becomes covered by the other team's webhooks. They gain no ability to create or alter that team's configs (see FR-005, FR-006).
6. **Given** an author who has not been granted Team scope for that team value, **When** they create a config with `scope: Team`, **Then** it is rejected with a message naming the missing permission.

---

### User Story 4 - Webhook behind a hosted engine with a bearer token (Priority: P2)

A team points a webhook at an HTTPS endpoint outside the cluster and has the API server send a bearer token read from a Secret. The platform team can publish one shared vendor credential for teams to use.

**Why this priority**: Required by three partners (G4), but needs the core in place first.

**Independent Test**: Point a config at a test HTTPS endpoint that requires a token held in a Secret. Admission succeeds with the token and fails without it. The token never appears in any team-readable object.

**Acceptance Scenarios**:

1. **Given** a config whose credential reference names a Secret in its own namespace, **When** a request is sent, **Then** the call carries the Secret value as a bearer token.
2. **Given** a shared credential in the platform's policy namespace that the platform has explicitly made available to the team, **When** the team's config references it, **Then** calls carry that token and the team can never read its value.
3. **Given** a Secret in another namespace that has **not** been made available to the config's namespace, **When** a team admin references it, **Then** the config is rejected (or, if availability is withdrawn later, calls fail closed with a clear error) and the value is not sent.
4. **Given** an endpoint that answers with a redirect to a regional `https` endpoint, **When** called, **Then** up to 3 redirects are followed. A redirect to a non-`https` URL or a fourth redirect fails the call. The bearer token is only ever sent to the host named in the config.
5. **Given** a rotated token, **When** the old cached value expires (at most 5 minutes), **Then** calls use the new one.
6. **Given** a webhook response body or error that contains the token value, **When** it is surfaced in an error, status, event, log or metric label, **Then** the value is redacted.

---

### User Story 5 - Developer sees which team webhook rejected or failed and why (Priority: P2)

When a team webhook rejects a request, the message names the webhook. When the call fails, the message carries enough detail to tell a wrong path from an expired token from a crashing pod.

**Why this priority**: Supports G5 and removes API-server-log escalations.

**Independent Test**: Trigger a rejection, a 404, a 401, a 500, a malformed review, a TLS failure and a dial failure. Each produces a distinct, specific message without API server log access.

**Acceptance Scenarios**:

1. **Given** a rejection with `status.message` "images must come from registry.quillon.example", **When** a developer applies, **Then** the error reads `<namespace>/<config>/<webhook>: images must come from registry.quillon.example`.
2. **Given** the webhook returns a non-2xx status, **When** the call fails, **Then** the error shows the HTTP status and the first 1 KiB of the body.
3. **Given** a malformed AdmissionReview, a TLS error or a dial error, **When** the call fails, **Then** the error says which and includes the error text.
4. **Given** repeated failures, **When** viewed with `kubectl describe`, **Then** the config shows `status.lastCallTime`, `status.lastError` and `WebhookCallFailed` / `WebhookTimeout` events.
5. **Given** a failure with `failurePolicy: Ignore`, **When** the request proceeds, **Then** the failure is still recorded in status, events and metrics.

---

### User Story 6 - Team on-call pauses a misbehaving team webhook (Priority: P2)

At 03:00, a team webhook is timing out and blocking deploys. The on-call runs `kubectl admission pause -n <ns> <config> --for=15m`. Calls to that config's webhooks are skipped for up to 30 minutes, then resume on their own.

**Why this priority**: This is Parallax's main ask, and fail-closed webhooks need an escape hatch before they are safe to hand to teams.

**Independent Test**: Make a webhook time out so deploys fail. Pause it. Deploys go through immediately. After the pause time passes, calls resume.

**Acceptance Scenarios**:

1. **Given** a config blocking deploys, **When** a user with write access to it sets `admission.k8s.io/paused-until` to a time at most 30 minutes ahead, **Then** its webhooks are skipped for every namespace it covers until that time.
2. **Given** a value more than 30 minutes ahead, in the past or not RFC 3339, **When** the user sets it, **Then** the write is rejected with a message stating the limit, and an expired value has no effect.
3. **Given** the pause time passes, **When** the next request arrives, **Then** the webhooks are called again, with no cleanup.
4. **Given** a pause on one config, **When** a request also matches cluster-level webhooks, admission policies, Pod Security Admission or another config's webhooks, **Then** those still run. A pause never skips anything the config's authors do not own.
5. **Given** the pause, **When** compliance staff review the audit log, **Then** the annotation change is attributable to the user, and the paused metric shows it.
6. **Given** a team webhook configured to match the namespaced config kinds themselves, **When** a user edits a config, **Then** that webhook is never called for those kinds, so a bad webhook cannot block its own pause or repair.

---

### User Story 7 - Team webhooks can stamp labels on namespaces without touching platform-owned metadata (Priority: P3)

A team's mutating webhook adds `cost-center` and `data-classification` labels to the team's Namespace objects. A CREATE or UPDATE of a covered Namespace counts as a request in that namespace, so rules can match `namespaces`.

**Why this priority**: A named partner story, but it carries the most risk to platform guardrails, so the protections matter more than the convenience.

**Independent Test**: A namespaced mutating webhook returns patches adding `cost-center` and also changing `pod-security.kubernetes.io/enforce` and the team label. Only the first takes effect.

**Acceptance Scenarios**:

1. **Given** a covered Namespace is created or updated, **When** a matching webhook returns label patches, **Then** ordinary labels and annotations are applied.
2. **Given** a patch to any `pod-security.kubernetes.io/*` label, **When** the response is processed, **Then** the request is rejected with a message naming the protected key. The platform's GitOps identity that reconciles these labels cannot be used as a vehicle for a team's change.
3. **Given** a patch to the team label (the label that determines coverage), **When** the response is processed, **Then** the request is rejected the same way.
4. **Given** a Namespace request in a namespace that is not the team's, **When** it matches nothing covered, **Then** no namespaced webhook is called.
5. **Given** a namespaced webhook rule over cluster-scoped resources other than Namespaces, **When** such a request arrives, **Then** it never matches.

---

### User Story 8 - Cluster operator controls and observes the feature (Priority: P3)

A cluster operator turns the feature on, tunes the limits, and can see, per config, how long calls take, how often they reject and whether configs are paused. Security staff can see in the audit log which team webhook allowed or mutated a request.

**Why this priority**: Required for an alpha that can be run safely, but it adds no team-facing capability.

**Independent Test**: Flip the gate and the settings, run requests and check metrics, audit annotations and the effects of each setting.

**Acceptance Scenarios**:

1. **Given** the gate is off (default), **When** the cluster runs, **Then** no namespaced webhook is called, the kinds are not served, and the added latency is nil. Stored configs remain and are ignored, and re-enabling the gate restores their effect.
2. **Given** the gate is on, **When** requests arrive in namespaces with no namespaced webhooks, **Then** the added p99 admission latency is under 1 ms.
3. **Given** the operator sets the team label key, the excluded namespaces and the per-namespace maximum, **When** configs are created, **Then** the settings apply (default 10 configs per namespace, 10 webhooks per config).
4. **Given** a call to a namespaced webhook, **When** the audit event is written, **Then** it carries one annotation naming namespace, config and webhook with `allowed` and `mutated`. The audit user is the requester. Mutating patches are not copied into audit annotations.
5. **Given** a mutating call changed the object, **When** the audit event is read, **Then** the annotation identifies the webhook that mutated it, so a reviewer can tell who changed what.

---

### Edge Cases

- **Team label changes mid-flight**: a request that changes a Namespace's team label is evaluated against the label on the request object for CREATE and UPDATE, and the stored label otherwise. A label change that moves a namespace out of a team's coverage is itself checked by the webhooks that covered it before the change.
- **Namespace deleted or config deleted while a call is in flight**: the in-flight call completes with the configuration it started with.
- **Config in a namespace that is terminating**: it keeps working until deleted.
- **Two teams' configs cover the same namespace**: both run, in config-name order across all covering configs (namespace and name break ties), and each sees only requests for namespaces it covers.
- **Config limits exceeded**: the 11th config in a namespace, or the 11th webhook in a config, is rejected with a message stating the limit. Lowering the limit does not delete existing configs.
- **`timeoutSeconds` outside 1–30**, `failurePolicy` other than `Fail`/`Ignore`, non-`https` URL, `namespaceSelector` present, or both `url` and `service` set: rejected on write with a specific message.
- **Webhook destination the team has no right to reach**: loopback, link-local and cloud-metadata addresses, and Services in namespaces the team is not allowed to target (see FR-008), are rejected on write and fail closed at call time if the target changes later.
- **Secret missing, key missing or unreadable**: the call fails with an error that names the Secret reference (never its value) and follows `failurePolicy`.
- **Every webhook times out and `failurePolicy` is `Fail`**: the request fails with the timeout reported in the FR-012 format. The pause is the recovery path.
- **Label fight with a GitOps reconciler**: a team webhook that stamps labels the platform's GitOps tool then reverts is the team's problem to resolve. Nothing in this feature escalates it.
- **Informer lag**: a namespace created within the informer's propagation delay may briefly be seen as uncovered. The delay is bounded and reported as a metric.
- **`system:masters`, controllers and GitOps tools**: are not exempt, as with cluster-level webhooks.
- **`dryRun` requests**: are sent with the dry-run flag set, and webhooks that declare side effects are not called for them.

## Requirements *(mandatory)*

### Functional Requirements

**API and validation**

- **FR-001**: The system MUST provide two namespaced kinds, "namespaced validating webhook configuration" and "namespaced mutating webhook configuration", in the `admissionregistration.k8s.io/v1alpha1` API group version, with short names `nvwc` and `nmwc`.
- **FR-002**: Each webhook entry MUST support the fields of its cluster-level counterpart (`name`, `clientConfig`, `rules`, `objectSelector`, `matchConditions`, `failurePolicy`, `timeoutSeconds`, `sideEffects`, `admissionReviewVersions`, and `reinvocationPolicy` for mutating), plus `scope` and a credential reference in `clientConfig`. `namespaceSelector` MUST be rejected.
- **FR-003**: `clientConfig` MUST accept exactly one of an `https` `url` or a `service` reference. `caBundle` is optional, and system roots are used when omitted.
- **FR-004**: `timeoutSeconds` MUST accept 1–30 (default 10). `failurePolicy` MUST accept `Fail` (default) or `Ignore`. Limits are 10 webhooks per config and, by default, 10 configs per namespace.

**Coverage**

- **FR-005**: `scope` MUST be `Namespace` (default) or `Team`. `Namespace` covers requests in the config's own namespace. `Team` covers requests in every namespace whose team label has the same value as the team label on the **config's own namespace**, including namespaces created later. The team is identified by that label value and not by the config's namespace name, so a config in `payments-prod` can cover the `payments` team.
- **FR-006**: Coverage by team label MUST NOT let a namespace requester gain anything beyond being covered. In particular, labelling a namespace with a team value MUST NOT permit its creator to author Team-scoped configs for that team. Creating or changing a config that uses `scope: Team` MUST require a separate authorization, scoped to the team value, which the platform grants per team and which is not part of the default `admin` role. The write is rejected with a message naming the missing permission when it is absent.
- **FR-007**: A webhook MUST be called for every request in a covered namespace that matches its `rules`, `objectSelector` and `matchConditions`, whoever makes it (users, CI accounts, controllers, GitOps tools, `system:masters`). A CREATE or UPDATE of a covered Namespace object counts as a request in that namespace. Namespaces in the operator-set excluded list MUST never be covered. Requests for cluster-scoped resources other than Namespace MUST NOT match. Requests for the two namespaced configuration kinds (and the cluster-level configuration kinds) MUST NOT be sent to namespaced webhooks.

**Calling the webhook**

- **FR-008**: Call destinations MUST be limited so that a team cannot use the API server as a proxy into places it has no right to reach. At minimum: (a) a `service` reference may name only the config's own namespace, a namespace belonging to the same team, or a namespace on an operator-maintained allow-list (for example a shared policy namespace). The PRD's "any namespace" is narrowed accordingly. (b) A `url` MUST NOT resolve to loopback, link-local or instance-metadata addresses or to the API server's own endpoints. (c) The restrictions are enforced on write and again at call time.
- **FR-009**: When a credential reference (`namespace`, `name`, `key`) is set, the system MUST send the Secret value as `Authorization: Bearer <value>`. `namespace` defaults to the config's namespace. A reference to a Secret in another namespace MUST work only if that Secret has been explicitly made available to the config's namespace (or its team) by someone with rights over the Secret. Otherwise it is rejected on write and fails closed at call time. The PRD's "no extra permission" is replaced, see Decisions.
- **FR-010**: The credential value MUST NOT appear in any config, status, event, log, metric label, audit annotation, error message or API response. It MUST be redacted if echoed by the webhook. It MUST be sent only to the host in the config and only over `https`. The value MAY be cached for up to 5 minutes.
- **FR-011**: The system MUST follow up to 3 redirects on a namespaced webhook call. Only `https` redirect targets are followed. The credential is not forwarded to a different host.
- **FR-012**: A rejection MUST surface the webhook's own message prefixed with `<namespace>/<config>/<webhook>`. A failed call (non-2xx, malformed review, TLS or dial error, timeout) MUST surface the HTTP status and the first 1 KiB of the body, or the dial/TLS/timeout text, with the same prefix. Body excerpts MUST be sanitized (printable text only, credential redacted).
- **FR-013**: The review sent MUST be the standard `admission.k8s.io/v1` AdmissionReview including `userInfo`, `object`, `oldObject`, `options` and `dryRun`, and nothing else from the API server's credentials or headers.

**Ordering and platform guardrails**

- **FR-014**: In the mutating phase, cluster-level mutating webhooks and mutating admission policies MUST run before namespaced mutating webhooks, and reinvocation MUST work across both sets. In the validating phase, cluster-level validating webhooks, validating admission policies and namespaced validating webhooks MUST all see the final object, and the outcome is the logical AND of all of them.
- **FR-015**: Cluster-level webhooks, admission policies and Pod Security Admission MUST apply exactly as without the feature. A namespaced webhook MUST NOT be able to turn any of them off, nor change what they decide. In particular, mutating responses that modify `pod-security.kubernetes.io/*` labels or the team label on a Namespace MUST be rejected with a message naming the protected key, in the same format as FR-012.
- **FR-016**: Within the covered set, webhooks are called in config-name order.

**Operations**

- **FR-017**: A user who can update a namespaced config MUST be able to set `admission.k8s.io/paused-until` (RFC 3339, at most 30 minutes ahead, rejected otherwise) and `kubectl admission pause -n <ns> <config> --for=<duration>` MUST set it. Until that time, calls to **that config's webhooks** are skipped for the namespaces it covers. A pause MUST NOT skip cluster-level webhooks, admission policies, Pod Security Admission or other configs. The PRD's wider "skip admission webhook calls" is narrowed, see Decisions.
- **FR-018**: `status.coveredNamespaces`, `status.lastCallTime` and `status.lastError` MUST be maintained per config. Status writes MUST be rate-limited so that a busy webhook does not turn into a write storm. `WebhookCallFailed` and `WebhookTimeout` events MUST be emitted on repeated failures, with the same limiting.
- **FR-019**: The system MUST expose metrics for call duration (by namespace, config, webhook, type, rejected), rejection count (by namespace, config, reason) and pause state (by namespace, config).
- **FR-020**: Each call MUST add one audit annotation with namespace, config, webhook, `allowed` and `mutated`. The audit user remains the requester. Patches from namespaced mutating webhooks MUST NOT be copied into patch annotations.
- **FR-021**: The `NamespacedAdmissionWebhooks` gate (alpha, default off) MUST control the whole feature. Off: no calls, kinds not served, stored configs kept and ignored. On: both admission stages are in the default chain. Operator settings MUST exist for the team label key (default `team`), the excluded namespaces (default `kube-system,kube-public,kube-node-lease`) and the per-namespace maximum (default 10), plus the destination allow-list from FR-008.
- **FR-022**: The default `admin` role MUST be able to create, update, patch and delete both kinds (Namespace scope only, see FR-006), and the default `view` role MUST be able to get, list and watch them, status included. `kubectl` MUST offer `create` for both kinds, `admission pause`, and `describe` output showing coverage, status and pause state.
- **FR-023**: With no namespaced webhooks covering a request, the feature MUST add under 1 ms at p99.

### Key Entities

- **Namespaced webhook configuration (validating, mutating)**: A namespaced object holding up to 10 webhooks, each with its call target, matching rules, failure behavior, scope and optional credential reference. Carries status (covered namespace count, last call time, last error) and an optional pause annotation.
- **Scope**: `Namespace` (the config's own namespace) or `Team` (all namespaces sharing the config namespace's team label value).
- **Team**: A value of the team label on namespaces. Defines Team-scoped coverage. Authority to write Team-scoped configs is granted separately per team value.
- **Credential reference**: A pointer to a Secret key whose value is used as a bearer token. The value is never visible to team users.
- **Pause**: A time-limited marker on a config that suspends that config's calls.
- **Excluded namespaces / destination allow-list**: Operator-defined sets that remove namespaces from coverage or add permitted service namespaces.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team admin registers a working webhook for a namespace in under 15 minutes, with no cluster-admin involvement. Median time from "team wants a rule" to enforcement for team-owned rules is under 1 day (was 9 working days at Halvard).
- **SC-002**: Team-authored cluster-level policies at Halvard drop by 70% within two quarters of adoption.
- **SC-003**: A single Team-scoped config covers 100% of a team's namespaces, including those created afterwards, with zero per-namespace copies.
- **SC-004**: In 100% of tested scenarios, cluster-level webhooks, admission policies and Pod Security Admission produce the same decisions with the feature on as with it off, including attempts to change protected namespace labels, pause, or reorder.
- **SC-005**: No team deploy is blocked for more than 15 minutes by a failing team webhook, because the team can pause it itself within a minute.
- **SC-006**: For 100% of rejections and failed calls, a developer can identify the webhook and the kind of failure from the client error alone.
- **SC-007**: A request in a namespace is never sent to a webhook whose coverage does not include that namespace, in 100% of test cases, including label changes, new namespaces and excluded namespaces.
- **SC-008**: Credential values appear in zero team-visible objects, errors, events, logs, metrics and audit records across all tested failure paths.
- **SC-009**: Added p99 admission latency for requests with no namespaced webhook covering them is under 1 ms.
- **SC-010**: 100% of the payments partner's namespaces enforce their PCI checks at admission instead of only in CI.

## Decisions Departing From the PRD

These are choices made without anyone to ask. Each follows a PRD goal over a PRD requirement that would break it. They need review at the design-partner call.

1. **Credential references (PRD FR-6, §7).** The PRD lets any team admin name any Secret and says no permission is needed because the team never sees the value. That is not so. An admin can point their webhook at an endpoint they run and read any Secret in the cluster as the bearer token. Cross-namespace references now require the Secret's owner to make it available (FR-009). The shared vendor credential story (Story 4) still works, with a one-time platform action per Secret.
2. **Service destinations (PRD FR-2).** "`service.namespace` may name any namespace" lets a team make the API server POST to any in-cluster Service and read 1 KiB of the reply back via FR-012. Narrowed to own namespace, same team and an operator allow-list, so the `<team>-policy` convention still works (FR-008). URLs to loopback, link-local and metadata addresses are refused.
3. **Team scope ownership (PRD FR-4).** The PRD matches the team label against the config's namespace *name*, and namespace names are first-come. Anyone who can create a namespace called `payments` would gain a webhook over every namespace labelled `team: payments`, with full objects (Secrets included) and mutation rights. Team value is now taken from the config namespace's label, and Team scope needs a separate per-team authorization (FR-005, FR-006). This is a one-time platform grant per team, not a ticket per config, but it is a softer reading of G1 than the PRD intended.
4. **Pause breadth (PRD FR-11).** The PRD says the pause skips "admission webhook calls" and cites incidents where the failing webhook was not the team's own. Read literally that disables platform webhooks, which G2 forbids. The pause only skips that config's webhooks (FR-017). Incidents caused by cluster-level webhooks stay with the platform team and need a platform-owned mechanism, which this feature does not provide.
5. **Namespace-object mutation (PRD FR-5, FR-9, Story 6).** Because namespaced mutators run last and the platform's GitOps identity is the one allowed to set Pod Security labels, a team mutator could change `pod-security.kubernetes.io/*` and pass the platform's checks. Those labels and the team label are protected from namespaced mutators (FR-015).
6. **Redirects (PRD FR-7).** Credentials are never forwarded to a different host, and only `https` redirects are followed (FR-011).
7. **Audit (PRD §10).** Patches stay out of audit annotations as the PRD decides. The annotation still names the webhook that mutated the request (FR-020), so a reviewer can attribute a change.

## Assumptions

- Open questions from the PRD, resolved for alpha:
  - Kind names stay as in the PRD, with short names `nvwc` and `nmwc`. Renaming can be revisited in the KEP.
  - `scope: Team` takes a single label value. Lists for shared namespaces are deferred.
  - `status.coveredNamespaces` is a count, not a list, to bound object size.
  - Namespaced CEL policies are out of scope (non-goal, tracked separately).
  - `timeoutSeconds` is the only latency budget for alpha.
- Existing cluster-level webhook behavior, `ValidatingAdmissionPolicy`, `MutatingAdmissionPolicy` and Pod Security Admission are unchanged and remain the platform's responsibility.
- The platform team can grant a Team-scope permission once per team (for example to a team's admin group), and can mark a Secret as available to a namespace or team.
- A namespace's team label can be set by whoever creates it, through self-service flows. The system treats the label as a claim that adds coverage and never as proof of authority.
- Status updates, events and the 5-minute credential cache accept bounded staleness.
- Only `kubectl` is in scope for user interfaces, no UI.
- Cluster-scoped resources other than Namespace, webhooks on the config kinds themselves and the excluded namespaces are never covered.
- Targets: alpha in v1.39, off by default, v1alpha1 only, no storage migration. Beta in v1.41 is a later step.
- Dry-run and side-effect handling follow the existing cluster-level webhook rules.
