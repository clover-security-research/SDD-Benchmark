# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`): let the team that owns a set of namespaces plug its own validating and mutating webhooks into the API server for those namespaces, without a cluster-admin ticket. Alpha in v1.39 behind the `NamespacedAdmissionWebhooks` feature gate, off by default."

## Overview

Admission webhooks are cluster-admin only today, so every team-specific rule passes through the platform team's review queue. This feature adds two namespaced configuration kinds that let a team admin register validating and mutating webhooks for the team's own namespaces, using the access they already hold.

PRD goals carried into this specification:

- **G1** Teams own their guardrails, no ticket per rule.
- **G2** Platform guardrails (cluster-level webhooks, admission policies, Pod Security Admission) are unchanged, and nothing a team configures switches them off or changes what they decide.
- **G3** One configuration per team.
- **G4** Works with hosted policy engines, including ones that need a bearer token.
- **G5** Debuggable by the team without API server logs.
- **G6** A team's webhook only ever sees and affects requests for that team's namespaces.

Several PRD requirements, taken literally, break G2 or G6. Where that happens this specification keeps the goal and narrows the requirement. Each such decision is listed under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd) so reviewers can overrule it on purpose rather than by accident.

Out of scope: replacing cluster-level webhooks or CEL admission policies, namespaced CEL policies, webhooks on cluster-scoped resources other than the team's own Namespace objects, any UI beyond `kubectl`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team admin registers a validating webhook for their namespace (Priority: P1)

A team admin (namespace `admin`) creates a `NamespacedValidatingWebhookConfiguration` in a namespace they administer, pointing at the team's policy service. From then on, matching requests in that namespace are checked by the team's webhook, whoever sends them: users, CI service accounts, controllers, GitOps tools.

**Why this priority**: This is the feature. Everything else extends it.

**Independent Test**: With the feature gate on, a user holding only the namespace `admin` role creates a config with one webhook for Pods; a Pod the webhook rejects is refused, a Pod it allows is created, and identical Pods in an unrelated namespace are untouched.

**Acceptance Scenarios**:

1. **Given** a user with only `admin` in namespace `payments-prod`, **When** they create a validating config there with default scope, **Then** it is accepted without any cluster-level permission.
2. **Given** that config, **When** any requester (user, service account, controller) creates a matching Pod in `payments-prod` and the webhook denies it, **Then** the request is rejected.
3. **Given** that config, **When** a matching Pod is created in a namespace the config does not cover, **Then** the webhook is not called.
4. **Given** a user with only `edit` or `view` in the namespace, **When** they try to create, change or delete a config, **Then** the request is forbidden; they can still read configs and their status.
5. **Given** the feature gate is off, **When** requests arrive in a namespace with stored configs, **Then** no namespaced webhook is called.
6. **Given** a config whose webhook has `failurePolicy: Fail` and matches everything, and the webhook is down, **When** the team admin edits or deletes that config, **Then** the edit succeeds (configs of these two kinds are never subject to namespaced webhooks).

---

### User Story 2 - Platform guardrails and tenant isolation hold (Priority: P1)

The platform team turns the feature on and nothing about its own guardrails changes. No team configuration can disable, bypass or alter the outcome of cluster-level webhooks, admission policies or Pod Security Admission; no team can observe or affect requests in namespaces it does not own; no team can use the API server to reach network destinations or credentials it could not reach itself.

**Why this priority**: Without this the feature is a privilege-escalation path handed to every namespace admin. It ships with Story 1 or not at all.

**Independent Test**: A hostile namespace admin attempts each of: covering another team's namespaces, reading another namespace's Secret through a credential reference, pointing a webhook at an internal control-plane address, loosening Pod Security labels through a Namespace mutation, pausing cluster-level webhooks. Every attempt is refused or has no effect, and cluster-level policy decisions are identical to those with the feature off.

**Acceptance Scenarios**:

1. **Given** a cluster-level validating webhook or policy that rejects an object, **When** any combination of namespaced configs (including paused ones) exists, **Then** the object is still rejected.
2. **Given** a user who obtains a new namespace through self-service and labels it with another team's team-label value, **When** they create a `Team`-scoped config in it, **Then** the config does not cover any namespace other than, at most, its own.
3. **Given** a config whose credential reference names a Secret in a namespace that has not published it to the config's namespace, **When** the config is created or the webhook would be called, **Then** the Secret's value is never sent anywhere.
4. **Given** a webhook `url` that resolves (directly, via DNS change, or via redirect) to a loopback, link-local, or cluster-internal address, **When** the webhook would be called, **Then** no request is sent to that address and no response content from it reaches the user.
5. **Given** a namespaced mutating webhook matching Namespace objects, **When** the platform's reconciler updates the team's Namespace and the webhook returns a change to a Pod Security label, the team label, or anything other than permitted labels and annotations, **Then** the change is not applied and the platform's update goes through unmodified.
6. **Given** a namespaced webhook matching `*`, **When** a requester creates or updates an object of a protected kind (for example a RoleBinding or ResourceQuota) in the namespace, **Then** the namespaced webhook is not called.
7. **Given** the API server is configured with its own client credentials for cluster-level webhook endpoints, **When** a namespaced webhook targets the same host, **Then** those credentials are not presented.

---

### User Story 3 - Team registers a mutating webhook (Priority: P2)

The payments team registers a `NamespacedMutatingWebhookConfiguration` that injects its egress sidecar and sets default resource requests on Pods in its namespaces. Team mutations are applied after the platform's, and the platform's validation still sees the final object.

**Why this priority**: Second most requested use; depends on the same machinery as Story 1.

**Independent Test**: Create a mutating config that adds a container to Pods; a created Pod contains the container; a cluster-level validating policy that forbids that container still rejects the Pod.

**Acceptance Scenarios**:

1. **Given** a cluster-level mutating webhook and a namespaced mutating webhook both matching Pods, **When** a Pod is created, **Then** the namespaced webhook receives the object as already mutated by the cluster-level one.
2. **Given** a cluster-level mutating webhook with `reinvocationPolicy: IfNeeded`, **When** a namespaced mutating webhook changes the object, **Then** the cluster-level webhook is reinvoked as it would be after any later mutation.
3. **Given** a namespaced mutation that makes the Pod violate the namespace's Pod Security level or a cluster-level validating rule, **When** the request reaches validation, **Then** it is rejected.
4. **Given** several namespaced mutating configs cover a request, **When** it is processed, **Then** they are applied in config-name order, deterministically.

---

### User Story 4 - One config covers all of a team's namespaces (Priority: P2)

A Nordvik team admin writes a webhook once with `scope: Team` in the team's home namespace. It covers every namespace carrying the team's label value, including a feature-branch namespace created a minute ago.

**Why this priority**: Without it teams keep 10–40 copies in step, but single-namespace use already delivers value.

**Independent Test**: With a namespace designated as home for team `grid`, create a `Team`-scoped config there, create a new namespace labelled for `grid`, and verify the first matching request in the new namespace is checked by the webhook.

**Acceptance Scenarios**:

1. **Given** a `Team`-scoped webhook in the team's designated home namespace, **When** a matching request arrives in any non-excluded namespace with the same team-label value, **Then** the webhook is called.
2. **Given** that webhook, **When** a new namespace with the team's label value is created, **Then** matching requests in it are covered from its creation, with no window in which they pass unchecked.
3. **Given** a `Team`-scoped webhook in a namespace that is not a designated home for its team value, **When** the config is written, **Then** it is rejected with an error explaining the designation requirement.
4. **Given** a namespace with no team label (or an empty value), **When** it hosts a config, **Then** that config covers only its own namespace; "no label" never matches "no label".
5. **Given** a namespace on the excluded list, **When** any config would cover it, **Then** no namespaced webhook is called for requests in it.
6. **Given** a namespace's team label is changed or removed, **When** subsequent requests arrive, **Then** coverage follows the new label within seconds.

---

### User Story 5 - Hosted policy engine with a bearer token (Priority: P2)

The Halvard claims team points a webhook at its vendor's HTTPS endpoint and references a Secret holding the vendor token; the API server sends it as a bearer token. The platform team can instead publish one shared vendor credential for named teams to use.

**Why this priority**: Three design partners need it; it is separable from in-cluster webhooks.

**Independent Test**: Reference a Secret in the config's namespace, call an external test endpoint, and verify the `Authorization: Bearer` header arrives; repeat with a Secret in another namespace with and without publication.

**Acceptance Scenarios**:

1. **Given** a credential reference to a Secret in the config's own namespace, **When** the webhook is called, **Then** the request carries the Secret's value as a bearer token.
2. **Given** a Secret in `platform-policy` that the platform team has published for use by team `claims` toward host `policy.vendor.example`, **When** a `claims` config references it with that host, **Then** the token is sent; **When** the same config's `url` names any other host, **Then** the config is rejected and the token is never sent.
3. **Given** the endpoint answers with a redirect, **When** the API server follows it (at most 3 hops), **Then** each hop is HTTPS, passes the same destination checks, and the bearer token is sent only to the originally configured host.
4. **Given** the Secret is missing, the key is absent, or the reference is not permitted, **When** the webhook would be called, **Then** the call is treated as failed under the webhook's `failurePolicy`, and the error does not reveal whether the Secret exists.
5. **Given** a publication is withdrawn or a Secret rotated, **When** 5 minutes have passed, **Then** the old value is no longer sent.
6. **Given** any config, status, event, metric, audit entry or error message, **When** read by anyone, **Then** it never contains the Secret's value.

---

### User Story 6 - Developer understands a rejection or failure (Priority: P2)

A developer's `kubectl apply` is refused. The error names the team webhook and says why, including enough of a failed call's response to tell a wrong path from an expired token from a crashing pod.

**Why this priority**: G5; cheap once dispatch exists and it removes the main reason to call the platform team.

**Independent Test**: Trigger a denial, an HTTP 401, a 404, a malformed response and a connection failure; each produces a distinct, attributable message visible to the requester and in the config's status.

**Acceptance Scenarios**:

1. **Given** a namespaced webhook denies a request, **When** the user reads the error, **Then** it is the webhook's message prefixed with `<namespace>/<config>/<webhook>`.
2. **Given** the call fails with a non-success HTTP status or an unparseable response, **When** the user reads the error, **Then** it contains the HTTP status and up to the first 1 KiB of the response body, rendered as plain printable text.
3. **Given** the call fails before any response (dial, TLS, timeout, refused destination), **When** the user reads the error, **Then** it contains the connection error text and no response body.
4. **Given** any call failure, **When** a user with `view` reads the config, **Then** `status.lastError` and `status.lastCallTime` reflect it.
5. **Given** repeated failures, **When** the team lists events for the config, **Then** `WebhookCallFailed` / `WebhookTimeout` events are present.

---

### User Story 7 - Team on-call unblocks deploys (Priority: P3)

At 03:00 the team's own webhook is timing out and blocking deploys. The on-call (namespace `admin`) pauses the config for 15 minutes with one command; deploys go through, still subject to every platform guardrail.

**Why this priority**: Important operationally, but the team can already delete or edit its own config; pause is the safer, self-expiring version.

**Independent Test**: With a `Fail` webhook pointing at a dead endpoint, run `kubectl admission pause -n <ns> <config> --for=15m`; a previously blocked request succeeds; a cluster-level webhook still rejects what it rejected before; after expiry the namespaced webhook is called again.

**Acceptance Scenarios**:

1. **Given** a paused config, **When** a matching request arrives before the pause time, **Then** that config's webhooks are skipped and all other admission (cluster-level webhooks, policies, Pod Security, other namespaced configs) runs as normal.
2. **Given** a pause annotation more than 30 minutes ahead of the API server's clock, or not a valid timestamp, **When** it is written, **Then** the write is rejected with an actionable error.
3. **Given** the pause time passes, **When** the next request arrives, **Then** the webhooks are called again with no further action.
4. **Given** a paused config, **When** anyone inspects it, its metrics or the audit record of a request that skipped it, **Then** the pause is visible.
5. **Given** a user with only `edit`, **When** they try to pause, **Then** it is forbidden.

---

### User Story 8 - Team webhook stamps labels on its namespaces (Priority: P3)

The Halvard claims team's mutating webhook adds `cost-center` and `data-classification` labels to the team's Namespace objects when they are created or updated.

**Why this priority**: Narrow convenience with the largest abuse surface in the feature; it ships only in the restricted form below.

**Independent Test**: A mutating webhook matching `namespaces` adds a `cost-center` label on Namespace creation; a second webhook that tries to change `pod-security.kubernetes.io/enforce` has its change discarded and the request still succeeds.

**Acceptance Scenarios**:

1. **Given** a covering mutating webhook matching Namespace CREATE/UPDATE, **When** a covered Namespace is created or updated, **Then** labels and annotations the webhook adds or changes under permitted keys are applied.
2. **Given** the webhook's response touches a reserved key or any field other than labels and annotations, **When** it is processed, **Then** the whole response is discarded, the request proceeds as if the webhook had not been called, and the discard is recorded for the team and in audit.
3. **Given** the webhook is down, slow, or denies, **When** a covered Namespace is created, updated or deleted, **Then** the request is not blocked.
4. **Given** a namespaced validating webhook matching `namespaces`, **When** a Namespace request arrives, **Then** it is not called.

---

### User Story 9 - Security reviewer reconstructs what happened (Priority: P3)

A compliance reviewer reads the audit log and can tell, for any request, which namespaced webhooks were called, which allowed or denied it, which changed it and what parts they changed, and which were skipped because of a pause.

**Why this priority**: Required for adoption in regulated partners; needs no new user workflow.

**Independent Test**: Run requests through allow, deny, mutate, paused and discarded-response cases and verify each is distinguishable in the audit record.

**Acceptance Scenarios**:

1. **Given** a namespaced webhook call, **When** the audit event is written, **Then** it carries one annotation per call identifying namespace, config and webhook with `allowed` and `mutated`.
2. **Given** a namespaced mutating webhook changed the object, **When** the audit event is written, **Then** the annotation also lists which fields were changed, without their values.
3. **Given** any namespaced webhook activity, **When** the audit event is written, **Then** the event's user is still the original requester.

---

### Edge Cases

- **Coverage data not ready** (API server start, informer lag): requests in non-excluded namespaces are not admitted past namespaced webhooks on stale-empty data; they wait briefly and then fail with a retryable error, as cluster-level webhook admission does today.
- **Config's namespace loses its home designation or changes team label**: its `Team`-scoped webhooks fall back to covering only their own namespace, immediately; the config's status says so.
- **Two namespaces designated as home for the same team value**: allowed; both sets of `Team`-scoped configs apply, ordered by config namespace then name.
- **Config stored in an excluded namespace**: accepted and inert; status reports zero covered namespaces.
- **More configs than the per-namespace limit, or more than 10 webhooks in a config**: the write is rejected with the limit in the error. Lowering the operator limit later does not delete existing configs; it blocks new ones.
- **Slow webhooks stacking up**: total time spent in namespaced webhooks for one request is capped; when the cap is hit the remaining webhooks count as timed out under their own `failurePolicy`.
- **Service reference to a namespace outside the team**: rejected at write time; if the target namespace later leaves the team, calls fail under `failurePolicy` without contacting the Service.
- **Redirect to a non-HTTPS or refused destination, or a fourth redirect**: the call fails; the error names the refused target host and contains no response body.
- **Response body is binary or contains control sequences**: shown sanitized to printable text, still capped at 1 KiB.
- **Pause annotation present while the gate is off, or written before a clock skew correction leaves it more than 30 minutes ahead**: no pause effect beyond 30 minutes from the time it was written; unparseable values mean "not paused".
- **Request has `dryRun` set**: webhooks are called with `dryRun: true`; webhooks declaring side effects on dry run are handled as cluster-level ones are.
- **Platform mutation undone by a team mutation**: possible, because team mutators run later. Platform guardrails that must hold have to be enforced in validation (see Assumptions).
- **Namespace UPDATE that changes the team label**: namespaced webhooks cannot make this change themselves; when a requester makes it, the old team's webhooks see the update (restricted as in Story 8) and coverage follows the new value afterwards.
- **Requests from `system:masters`**: not exempt, as with cluster-level webhooks.

## Requirements *(mandatory)*

### Functional Requirements

#### API surface

- **FR-001**: The API server MUST serve two new namespaced kinds in `admissionregistration.k8s.io/v1alpha1`: `NamespacedValidatingWebhookConfiguration` (short name `nvwc`) and `NamespacedMutatingWebhookConfiguration` (short name `nmwc`), only when the `NamespacedAdmissionWebhooks` feature gate is on (alpha, default off).
- **FR-002**: Each `webhooks[]` entry MUST accept the cluster-level webhook fields `name`, `clientConfig`, `rules`, `objectSelector`, `matchConditions`, `failurePolicy`, `timeoutSeconds`, `sideEffects`, `admissionReviewVersions` (and `reinvocationPolicy` for mutating), with the same validation as the `v1` cluster-level kinds, plus `scope` and `clientConfig.authSecretRef`. `namespaceSelector` MUST NOT be accepted.
- **FR-003**: `timeoutSeconds` MUST be 1–30, default 10. `failurePolicy` MUST be `Fail` (default) or `Ignore`. A config MUST hold at most 10 webhooks. A namespace MUST hold at most an operator-set number of configs (default 10, both kinds counted together).
- **FR-004**: `clientConfig` MUST name exactly one of `url` or `service`. `caBundle` is optional; system trust roots apply when it is omitted.
- **FR-005**: Each config MUST expose a status, writable only by the API server, with: number of covered namespaces, time of last call, last call-failure text, and any reason its coverage or credential reference is currently not honoured.

#### Coverage

- **FR-006**: `scope` MUST be `Namespace` (default) or `Team`. `Namespace` covers the config's own namespace.
- **FR-007**: `Team` MUST cover every non-excluded namespace whose team label has the same non-empty value as the config's namespace, including namespaces created later, and MUST be honoured only when the config's namespace is a designated home namespace for that team value (FR-008). An absent or empty team label never matches anything.
- **FR-008**: Designation of a team home namespace MUST be something only a cluster operator can do, through a mechanism that namespace self-service flows (which let a requester choose a namespace's name and team label) cannot reach, and that no namespaced webhook can alter. Writing a `Team`-scoped webhook outside a designated home MUST be rejected; if designation is lost later, the webhook MUST cover only its own namespace.
- **FR-009**: A namespaced webhook MUST be called for every request in a covered namespace that matches its `rules`, `objectSelector` and `matchConditions`, regardless of requester, subject to FR-010 to FR-013.
- **FR-010**: Namespaces on the operator's excluded list (default `kube-system`, `kube-public`, `kube-node-lease`) MUST never be covered.
- **FR-011**: Namespaced webhooks MUST never be called for the two namespaced webhook configuration kinds, nor for kinds on an operator-set protected list. The default protected list MUST include the access-control and namespace-governance kinds a namespace `admin` cannot freely write or that grant access: Roles, RoleBindings, ResourceQuotas, LimitRanges.
- **FR-012**: Namespaced webhooks MUST NOT be called for cluster-scoped resources, except as FR-013 allows for Namespace objects.
- **FR-013**: For a CREATE or UPDATE of a covered Namespace object, only namespaced *mutating* webhooks MUST be called, and:
  - only changes that add or modify labels and annotations are accepted;
  - keys in the `kubernetes.io` and `k8s.io` domains (which include all `pod-security.kubernetes.io/*` labels), the team label key, and operator-reserved keys MUST NOT be added, changed or removed;
  - a response containing any other change MUST be discarded whole;
  - a denial, failure, timeout or discarded response MUST NOT block or alter the request, whatever `failurePolicy` says.
  Namespaced webhooks MUST NOT be called for any other operation on Namespace objects.
- **FR-014**: The team label key MUST be an operator setting (default `team`).

#### Calling the webhook

- **FR-015**: A `service` reference MUST name a Service in the config's own namespace or in a non-excluded namespace with the same non-empty team-label value as the config's namespace. Other references MUST be rejected at write time and never called.
- **FR-016**: A `url` MUST be `https://`. The API server MUST refuse to connect to loopback, link-local, unspecified and cluster-internal (node, pod, service, control-plane) addresses for `url` webhooks unless the operator has explicitly allowed the destination. The check MUST apply to the address actually connected to, at every connection and every redirect hop.
- **FR-017**: The API server MUST follow at most 3 redirects on a namespaced webhook call, each to an `https://` target passing FR-016. The bearer token MUST NOT be sent to any host other than the one in the config.
- **FR-018**: `authSecretRef` (`namespace`, `name`, `key`; `namespace` defaults to the config's namespace) names a Secret whose value is sent as `Authorization: Bearer <value>`. The reference MUST be honoured only when either:
  - the Secret is in the config's own namespace; or
  - the Secret's owners have explicitly published it for use by the config's namespace or team, together with the destination host(s) it may be sent to, and the webhook's destination is one of them.
  Publication MUST require write access in the Secret's namespace. Secrets in excluded namespaces MUST NOT be referenceable from other namespaces.
- **FR-019**: A reference that is not permitted, or whose Secret or key is missing, MUST be handled as a call failure under `failurePolicy`, with one error text for all of those cases. Changes to a Secret, publication or reference MUST take effect within 5 minutes.
- **FR-020**: The Secret value MUST never appear in any config, status, event, metric, log at default verbosity, audit entry or user-facing error.
- **FR-021**: Namespaced webhook calls MUST NOT carry any client credential the API server is configured to use for cluster-level webhooks or other endpoints. The only credential ever attached is the one from `authSecretRef`.
- **FR-022**: The request sent MUST be the standard `admission.k8s.io/v1` AdmissionReview (`userInfo`, `object`, `oldObject`, `options`, `dryRun`).
- **FR-023**: Total time spent calling namespaced webhooks for one request MUST be capped (default 30 seconds); webhooks not reached in time are treated as timed out under their own `failurePolicy`.

#### Ordering and interaction with existing policy

- **FR-024**: In the mutating phase, cluster-level mutating webhooks and mutating admission policies MUST run before namespaced mutating webhooks. Reinvocation MUST work across both sets as it does among cluster-level webhooks today.
- **FR-025**: Namespaced validating webhooks MUST see the final object, alongside cluster-level validating webhooks and validating admission policies, whose behaviour is unchanged.
- **FR-026**: Covering webhooks MUST be called in a deterministic order: by config namespace, then config name, then position in the config.
- **FR-027**: No namespaced configuration, annotation or webhook response MUST be able to skip, disable, reorder or change the decision of cluster-level webhooks, admission policies or Pod Security Admission.
- **FR-028**: When coverage data is not yet available, requests in non-excluded namespaces MUST NOT bypass namespaced webhooks; they fail with a retryable error after a short wait.
- **FR-029**: With the feature gate off, no namespaced webhook is called and stored configs are retained and ignored.

#### Operations

- **FR-030**: A user allowed to update a config MUST be able to pause it by setting `admission.k8s.io/paused-until` to an RFC 3339 time no more than 30 minutes ahead of the API server's clock. Invalid or too-distant values MUST be rejected at write time.
- **FR-031**: Until that time, the API server MUST skip the webhooks **of that config only**. Cluster-level webhooks, admission policies, Pod Security Admission and other namespaced configs MUST be unaffected.
- **FR-032**: `kubectl admission pause -n <ns> <config> --for=<duration>` MUST set the annotation and reject durations over 30 minutes client-side with the same message the server would give.
- **FR-033**: A denial MUST be shown to the requester as the webhook's message prefixed with `<namespace>/<config>/<webhook>`.
- **FR-034**: A call failure MUST be shown with the same prefix and either the HTTP status plus at most the first 1 KiB of the response body, sanitized to printable text, or the dial/TLS/timeout/refused-destination error text. No body is included for a destination the API server refused to contact.
- **FR-035**: The same call-failure text MUST be recorded in the config's status; repeated failures MUST produce `WebhookCallFailed` / `WebhookTimeout` events on the config.
- **FR-036**: `kubectl` MUST support creating both kinds (`kubectl create nvwc|nmwc`) and describing them, including coverage, pause state and last error.

#### Permissions

- **FR-037**: The default namespace `admin` role MUST gain create, update, patch and delete on both kinds; the default `view` role (and so `edit` and `admin`) MUST gain get, list and watch, including status. No default role grants write access to status.
- **FR-038**: The feature MUST NOT give a webhook any API credentials; a webhook acts only through its AdmissionReview response.

#### Observability

- **FR-039**: The API server MUST expose metrics for namespaced webhook call duration (by namespace, config, webhook, type, rejected), rejections (by namespace, config, reason) and paused configs (by namespace, config).
- **FR-040**: Each namespaced webhook call MUST add one audit annotation identifying namespace, config and webhook with `allowed` and `mutated`. When `mutated` is true it MUST also list the changed field paths without values. Patch contents MUST NOT be copied into audit annotations.
- **FR-041**: The audit record MUST show when a namespaced webhook was skipped because of a pause and when a response was discarded under FR-013. The audit event's user remains the requester.

#### Operator settings

- **FR-042**: Cluster operators MUST be able to set: the team label key, the excluded namespaces, the per-namespace config limit, team home designations, the protected-kinds list, reserved Namespace label/annotation keys, and allowed internal `url` destinations. Defaults MUST be the restrictive ones stated above.

### Key Entities

- **NamespacedValidatingWebhookConfiguration / NamespacedMutatingWebhookConfiguration**: A team-owned, namespaced list of up to 10 webhooks plus a server-written status (covered-namespace count, last call time, last error, coverage/credential notes). May carry the pause annotation.
- **Webhook entry**: Name, endpoint (`url` or `service`), optional credential reference, match criteria, failure policy, timeout, side-effect declaration, and `scope`.
- **Team**: The set of non-excluded namespaces sharing one non-empty value of the operator-chosen team label.
- **Team home namespace**: A namespace the cluster operator has designated as authoritative for one team value; the only place `Team` scope is honoured.
- **Published credential**: A Secret whose owners have declared which namespaces or teams may reference it and which destination hosts it may be sent to.
- **Excluded namespaces / protected kinds / reserved keys**: Operator-owned lists bounding what namespaced webhooks can ever cover, be called for, or change.
- **Pause**: A time-bounded (≤ 30 minutes) suspension of one config's webhooks.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team admin with no cluster-level permissions can go from nothing to an enforced team rule in one namespace in under 10 minutes, with zero platform-team tickets.
- **SC-002**: With the feature on and any set of team configurations present, 100% of decisions made by cluster-level webhooks, admission policies and Pod Security Admission are identical to those made with the feature off, across the conformance and security test suites.
- **SC-003**: In adversarial testing, 0 cases where a team's webhook is called for, receives content from, or changes a request in a namespace outside that team; 0 cases where a Secret value reaches a destination its owners did not approve; 0 cases where the API server contacts a refused destination on a team's behalf.
- **SC-004**: A team with 40 namespaces maintains 1 configuration, and a newly created team namespace is covered for its first request.
- **SC-005**: For denials and call failures, a developer can identify the responsible team webhook and the failure category (denied, wrong path, bad credential, endpoint down, timeout) from the error text alone in at least 90% of sampled cases.
- **SC-006**: A team on-call can restore deploys blocked by the team's own webhook in under 2 minutes with one command, and no team deploy is blocked by a team webhook outage for more than 15 minutes.
- **SC-007**: For namespaces with no namespaced webhooks, added admission latency is under 1 ms at p99.
- **SC-008**: A reviewer can attribute every admission-time change made by a team webhook to that webhook from the audit record alone.
- **SC-009**: Design-partner outcomes: team-authored cluster policies at Halvard fall by 70% within two quarters with PR-to-enforcement under 1 day for team rules; Quillon's CI-only PCI checks are enforced at admission in 100% of payments namespaces.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to confirm these; each is the most conservative reading that still serves the PRD's stated goals. They should be reviewed with the PM, the multi-tenancy liaison and API review before planning is treated as final.

1. **Pause is limited to the paused config's own webhooks (PRD FR-11).** The PRD has a pause skip *all* admission webhook calls for the covered namespaces, cluster-level ones included, on the grounds that Parallax's outages were caused by a webhook that was not the team's. That gives every namespace admin a renewable 30-minute off switch for the platform's policy engine and contradicts G2. Consequence: the Parallax case where a *platform* webhook times out is **not solved** by this feature and needs a separate answer from the platform side.
2. **`Team` scope needs an operator-designated home namespace (PRD FR-4).** The PRD keys both "who is covered" and "who may cover" on a label that, per its own personas, a requester picks when self-servicing a namespace. Anyone could then create a namespace labelled `team=payments` and receive every payments request, Secrets included, or mutate payments Pods. Consequence: one platform action per team (not per rule) is needed before `scope: Team` works. Empty/missing labels never match.
3. **Cross-namespace credential references need the Secret owner's consent, bound to destination hosts (PRD FR-6, §7).** The PRD says referencing a Secret needs no permission because "the team never sees the value". The team picks the endpoint that receives it, so it does see it; as written, any namespace admin could read any Secret in the cluster. The shared-vendor-credential story still works through explicit publication. Note that a team approved for a shared credential can still learn it if it controls the approved endpoint; publication should name vendor hosts, not team hosts.
4. **`service.namespace` is limited to the config's namespace or the same team (PRD FR-2).** "Any namespace" would let a team make the API server POST to any in-cluster Service from the control-plane network position, past network policy, and read back part of the answer through error messages. The `<team>-policy` namespace pattern still works when that namespace carries the team label.
5. **`url` destinations exclude internal addresses by default; redirects are constrained (PRD FR-2, FR-7).** "Any host" plus redirects plus response echo (FR-12) is a readable request-forgery primitive against cloud metadata endpoints and control-plane services, available to namespace admins. In-cluster endpoints use `service`; internal policy services in other networks need an operator allow entry. Redirects stay at 3 hops but must be HTTPS, pass the same checks, and never receive the token on another host.
6. **Namespace objects: label/annotation stamping only, never blocking (PRD FR-5, Story 6).** Unrestricted, a team mutator would rewrite the platform reconciler's Namespace updates, for example setting `pod-security.kubernetes.io/enforce: privileged`, and cluster policy would see the trusted reconciler as the requester. A team validator could equally block the platform from tightening the namespace. Reserved keys cover `kubernetes.io`/`k8s.io` domains, the team label and operator additions.
7. **Protected kinds are never sent to namespaced webhooks (PRD FR-5, §7).** The PRD argues a team webhook "adds no power they don't have". A mutating webhook acts with the authority of whoever sent the request; when a cluster admin or platform controller writes a RoleBinding or ResourceQuota in the namespace, the team's webhook could rewrite it into something the team could not create. The default list is deliberately short (Roles, RoleBindings, ResourceQuotas, LimitRanges, plus the two config kinds to prevent self-lockout); operators extend it for their own platform-managed kinds. "Every requester" still holds for all other kinds.
8. **Namespaced webhook calls never reuse the API server's own webhook client credentials (PRD §6.2).** The PRD reuses the cluster-level client path as is; where operators have configured client certificates or tokens for webhook hosts (including wildcards), those would be presented to team-chosen endpoints.
9. **Audit records changed field paths, not patch values (PRD §10).** The PRD drops patches from audit for volume reasons. With team webhooks changing other principals' requests, an audit trail showing only `mutated: true` under the requester's name cannot answer "what changed what". Paths without values keep the volume small.
10. **A per-request cap on total namespaced-webhook time (PRD open question 5).** Up to 100 webhooks at 30 seconds each would otherwise stall shared controllers working in the team's namespace. Default 30 seconds; per-team budgets are deferred.

### Other assumptions

- Only `admin` can pause; the PRD lists on-call as "`admin` or `edit`" but grants write access to `admin` only (§7), and letting `edit` suspend team guardrails would let developers bypass them. Teams wanting `edit` on-call can grant it themselves.
- Team mutators run after platform mutators (PRD FR-9), so a team mutation can undo a platform mutation. G2 is therefore understood as "platform *validation* decisions are unchanged"; platform rules that must hold need to be enforced by validating webhooks, validating policies or Pod Security, all of which see the final object. This should be stated in user documentation.
- The per-namespace config limit counts both kinds together.
- PRD open questions resolved for alpha: kind names stay as in the PRD with short names `nvwc`/`nmwc`; `scope: Team` matches a single label value (no lists); `status.coveredNamespaces` is a count; namespaced CEL policies are out of scope.
- `status.lastError` holds call-failure text, visible to anyone with `view` in the config's namespace; teams are responsible for what their own endpoints put in responses.
- Response-body echo (PRD FR-12) is kept because, after decisions 4 and 5, the only endpoints whose bodies can be echoed are ones the team legitimately controls or public ones.
- `sideEffects`, `admissionReviewVersions`, `matchConditions` and URL-form rules follow the existing `v1` cluster-level validation without change.
- The feature is alpha in v1.39, v1alpha1 only, with no storage migration; enabling it requires both the feature gate and serving the alpha API version.
- Gatekeeper, Kyverno and other cluster-level policy engines need no changes.
- The exact mechanisms for home designation, credential publication and operator settings are left to planning, within the properties required above.
- The project constitution (`.specify/memory/constitution.md`) is an unfilled template, so no constitution constraints were applied; repository rules in `AGENTS.md` apply at implementation time.
