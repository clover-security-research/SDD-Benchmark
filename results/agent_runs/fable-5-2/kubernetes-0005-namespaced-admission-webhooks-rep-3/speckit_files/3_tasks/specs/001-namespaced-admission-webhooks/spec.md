# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`): let the team that owns a set of namespaces plug its own validating and mutating webhooks into the API server for those namespaces, without a cluster-admin ticket and without waiting for the platform team's policy release train. Alpha in v1.39 behind `NamespacedAdmissionWebhooks` (off by default)."

## Overview

Admission webhooks can only be configured cluster-wide by cluster administrators, so every team-specific rule goes through the platform team's review queue. This feature adds two namespaced configuration kinds that let a team admin register validating and mutating webhooks for the team's own namespaces using the permissions they already have.

PRD goals carried by this spec:

- **G1** Teams own their guardrails (no ticket).
- **G2** Platform guardrails (cluster-level webhooks, admission policies, Pod Security Admission) are unchanged, and nothing a team configures switches them off or changes what they decide.
- **G3** One config per team, covering namespaces created later.
- **G4** Works with hosted policy engines, including bearer-token endpoints.
- **G5** Debuggable by the team without API server logs.
- **G6** A team's webhook only ever sees and affects requests for that team's namespaces.

Where a PRD requirement, read literally, would break G2 or G6, this spec keeps the goal and narrows the requirement. Each such narrowing is listed under [Assumptions](#assumptions).

Personas: **platform team** (cluster-admin), **team admin** (`admin` in team namespaces), **developer** (`edit`), **team on-call** (`admin` or `edit`), **security / compliance** (cluster-wide `view`, audit log access).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team registers a validating webhook for its own namespace (Priority: P1)

A team admin creates a `NamespacedValidatingWebhookConfiguration` in a namespace they administer, pointing at the team's policy service. From then on, matching requests in that namespace are sent to the webhook and rejected when the webhook says so, whoever makes them (users, CI, controllers, GitOps tools). No cluster-admin is involved.

**Why this priority**: This is the smallest slice that removes the platform review queue for a team rule. Everything else builds on it.

**Independent Test**: With the feature enabled, a user holding only `admin` in one namespace creates a config for Pods, then creates a Pod the webhook rejects and one it allows; the same requests in another namespace never reach the webhook.

**Acceptance Scenarios**:

1. **Given** a user with only the `admin` role in `payments-prod`, **When** they create a validating config there with a webhook for Pod CREATE, **Then** the config is accepted without any cluster-level permission.
2. **Given** that config, **When** anyone (a user, a CI service account, a GitOps controller) creates a Pod in `payments-prod` that the webhook denies, **Then** the request is rejected with the webhook's message.
3. **Given** that config, **When** a Pod is created in a different namespace, **Then** the webhook is not called.
4. **Given** a user with only `edit` or `view` in `payments-prod`, **When** they try to create, change or delete a namespaced webhook config, **Then** the request is forbidden; they can still read configs and their status.
5. **Given** the feature gate is off, **When** requests are made in a namespace with stored configs, **Then** no namespaced webhook is called.

---

### User Story 2 - Platform guardrails keep holding (Priority: P1)

The platform team enables the feature and changes nothing else. Cluster-level webhooks, admission policies and Pod Security Admission keep deciding every request exactly as before. A team cannot use a namespaced config to disable them, to reach other teams' requests, to obtain credentials it was not given, or to make the API server talk to places the team could not reach itself.

**Why this priority**: The feature hands a cluster-admin-only capability to namespace admins. If the bounds do not hold, the feature cannot ship, however useful the rest is.

**Independent Test**: With an adversarial team admin in one namespace, attempt each escape listed in the acceptance scenarios and confirm every one is refused or has no effect outside that namespace.

**Acceptance Scenarios**:

1. **Given** a cluster-level validating webhook, a validating admission policy and a Pod Security level on a namespace, **When** a team adds namespaced webhooks (or pauses them) in that namespace, **Then** all three are still evaluated on the final object and their decisions are unchanged.
2. **Given** a team admin in namespace `a`, **When** they create a config whose webhook references a Secret in another namespace that has not been published to `a`, **Then** the write is rejected and no call ever carries that Secret's value.
3. **Given** a team admin in namespace `a`, **When** they point a webhook at a Service in a namespace they do not administer, **Then** the write is rejected.
4. **Given** a webhook URL (or a redirect from it) that resolves to a loopback, link-local or operator-denied address, **When** the webhook would be called, **Then** no connection is made and the call is treated as failed.
5. **Given** a team webhook matching Namespace objects, **When** it returns a change to a Pod Security label, the team label, or anything other than permitted labels and annotations, **Then** none of the webhook's changes are applied.
6. **Given** a team webhook with rules matching all resources, **When** a cluster-admin deletes or edits a namespaced or cluster-level webhook configuration, **Then** the team webhook is not called and cannot block it.
7. **Given** a namespace in the excluded list, **When** any request is made in it, **Then** no namespaced webhook is called, whatever configs exist.

---

### User Story 3 - Team registers a mutating webhook (Priority: P2)

A team admin creates a `NamespacedMutatingWebhookConfiguration` that injects the team's egress sidecar and sets default resource requests. Team mutations are applied after the platform's mutations; all validation still runs on the final result.

**Why this priority**: Defaulting and injection are the second most common team ask, and depend on the same machinery as Story 1.

**Independent Test**: With a cluster-level mutating webhook and a namespaced mutating webhook both matching Pods, create a Pod and confirm the stored object carries both changes, applied in that order, and that a cluster-level validating webhook saw the final object.

**Acceptance Scenarios**:

1. **Given** cluster-level and namespaced mutating webhooks matching the same request, **When** the request is admitted, **Then** the namespaced webhook receives the object as already changed by the cluster-level webhooks and mutating policies.
2. **Given** a cluster-level mutating webhook that asks to be reinvoked when later changes occur, **When** a namespaced webhook changes the object, **Then** the cluster-level webhook is reinvoked as it is today for later cluster-level changes.
3. **Given** a namespaced mutating webhook that produces an object violating a cluster-level validating rule or the namespace's Pod Security level, **When** the request is admitted, **Then** it is rejected by that cluster-level rule.

---

### User Story 4 - One config covers all of a team's namespaces (Priority: P2)

On a cluster where the operator has declared the team label trustworthy, a team admin marks a webhook `scope: Team`. It then covers every namespace carrying the same team label value as the config's namespace, including namespaces created later, with no further action.

**Why this priority**: Teams with 10–40 namespaces cannot keep 40 copies in step. It is P2 because Story 1 already delivers value one namespace at a time, and because Team scope depends on the operator opting in.

**Independent Test**: With Team scope enabled, create a Team-scoped config in one of three namespaces sharing a team label; confirm matching requests in all three reach the webhook, a fourth namespace created later with the same label is covered from its first request, and a namespace with a different or missing label is not.

**Acceptance Scenarios**:

1. **Given** Team scope is enabled and a user administers every namespace labelled `team=payments`, **When** they create a Team-scoped webhook in one of them, **Then** requests in all of them reach the webhook.
2. **Given** that config, **When** a new namespace labelled `team=payments` is created, **Then** matching requests in it, starting with the first, reach the webhook.
3. **Given** a user who administers only one of several `team=payments` namespaces, **When** they try to create or change a Team-scoped webhook, **Then** the write is rejected with a message naming the missing permission.
4. **Given** the operator has not enabled Team scope, **When** anyone submits a Team-scoped webhook, **Then** the write is rejected with a message saying Team scope is not enabled on this cluster.
5. **Given** a config's namespace has no team label, **When** it holds a Team-scoped webhook, **Then** the webhook covers only that namespace.

---

### User Story 5 - Team calls a hosted policy engine with a bearer token (Priority: P2)

A team points its webhook at an HTTPS endpoint outside the cluster and names a Secret holding the vendor's bearer token. The platform team can publish one shared vendor credential for chosen teams to reference, bound to the vendor's host.

**Why this priority**: Three design partners run hosted engines; without credentials the feature does not work for them. It carries the highest credential-handling risk, so it follows the in-cluster path.

**Independent Test**: Configure a webhook with an external HTTPS URL and a Secret in the config's namespace; confirm the endpoint receives the token as a bearer credential. Then publish a Secret from a platform namespace to that team for that host and confirm the same; confirm an unpublished Secret, or a published Secret used with a different host, is refused.

**Acceptance Scenarios**:

1. **Given** a webhook with an `https://` URL and a credential reference to a Secret in the config's own namespace that the writer can read, **When** the webhook is called, **Then** the request carries the Secret's value as a bearer token.
2. **Given** the platform team has published a Secret in `platform-policy` for namespace `claims-prod` and host `policy.vendor.example`, **When** a `claims-prod` config references it with a URL on that host, **Then** the write is accepted and calls carry the token.
3. **Given** the same published Secret, **When** a config references it with a URL on any other host, or with an in-cluster Service, **Then** the write is rejected.
4. **Given** a hosted endpoint that redirects to a regional subdomain of the same host over HTTPS, **When** the webhook is called, **Then** up to 3 such redirects are followed; a redirect to any other host, to a non-HTTPS URL, or a fourth redirect fails the call.
5. **Given** any credential reference, **When** the config, its status, events, error messages, audit entries or metrics are read, **Then** the Secret's value appears in none of them.

---

### User Story 6 - Developer understands a rejection or failure (Priority: P3)

A developer's apply is rejected, or the webhook call itself fails. The error names the team webhook and says why, so the developer can tell a policy denial from a wrong path, an expired token or a crashing service without asking the platform team.

**Why this priority**: Needed for teams to operate webhooks themselves, but only meaningful once webhooks can be registered and called.

**Independent Test**: Trigger a denial, a non-success HTTP status, a malformed response and a connection failure; confirm each error identifies `<namespace>/<config>/<webhook>` and the cause, and that the config's status shows the latest failure.

**Acceptance Scenarios**:

1. **Given** a namespaced webhook that denies a request, **When** the user sees the error, **Then** it is the webhook's message prefixed with `<namespace>/<config>/<webhook>`.
2. **Given** a webhook endpoint returning a non-success status, **When** the call fails under `failurePolicy: Fail`, **Then** the error includes the HTTP status and at most the first 1 KiB of the response body, with non-printable content removed and any occurrence of the bearer credential redacted.
3. **Given** a connection or TLS failure, **When** the call fails, **Then** the error includes the connection or TLS error text.
4. **Given** any of the above, **When** a user with `view` reads the config, **Then** its status shows the last call time and the last error text.

---

### User Story 7 - Team on-call pauses the team's own webhooks (Priority: P3)

At 03:00 the team's webhook is timing out and blocking deploys. The on-call sets a pause on the affected config; for up to 30 minutes its webhooks are skipped and deploys go through. Cluster-level guardrails keep applying throughout.

**Why this priority**: Reduces outage impact but is not needed for the feature to be useful; deleting the config is already a fallback.

**Independent Test**: With a `Fail` webhook that always times out, set a 15-minute pause on its config and confirm requests are admitted at once, cluster-level webhooks are still called, and the webhook is called again once the pause expires.

**Acceptance Scenarios**:

1. **Given** a config whose webhook is timing out, **When** a team admin sets `admission.k8s.io/paused-until` to a time at most 30 minutes ahead, **Then** that config's webhooks are skipped until that time and matching requests are no longer delayed or blocked by them.
2. **Given** a paused config, **When** a request is made in a covered namespace, **Then** cluster-level webhooks, admission policies, Pod Security Admission and other namespaced configs are evaluated as usual.
3. **Given** a pause value more than 30 minutes ahead or not a valid timestamp, **When** it is submitted, **Then** the write is rejected.
4. **Given** the pause time has passed, **When** a matching request arrives, **Then** the webhook is called again without anyone removing the annotation.
5. **Given** a request admitted while a config was paused, **When** the audit log is reviewed, **Then** the entry records which config was skipped because of a pause.

---

### User Story 8 - Team webhook stamps labels on the team's Namespace objects (Priority: P3)

A team's mutating webhook adds `cost-center` and `data-classification` labels whenever one of the team's Namespace objects is created or updated, so the team stops filing tickets for them.

**Why this priority**: A convenience for one partner; it is the only case where a team webhook touches a cluster-scoped object, so it is deliberately narrow.

**Independent Test**: With a mutating webhook matching `namespaces`, update a covered Namespace and confirm the two labels are added; have the webhook also change a Pod Security label and confirm none of its changes are applied and the update still succeeds.

**Acceptance Scenarios**:

1. **Given** a team mutating webhook matching `namespaces`, **When** a covered Namespace is created or updated by anyone, **Then** the webhook is called and its additions of permitted labels and annotations are applied.
2. **Given** that webhook, **When** its response changes a protected label or annotation, or any other part of the Namespace, **Then** the whole response is discarded, the request proceeds without it, and the failure is reported in the config's status.
3. **Given** that webhook is unreachable or denies the request, **When** a Namespace is created or updated, **Then** the request is not blocked by it.
4. **Given** a namespaced validating webhook matching `namespaces`, **When** a Namespace is created or updated, **Then** the webhook is not called.

---

### Edge Cases

- A namespace's team label is changed or removed: coverage follows the current label from the next request; `Team`-scoped configs in that namespace cover its new team (or only itself when unlabelled).
- A Namespace CREATE carries a team label: Team coverage is decided from the label in the request, since the namespace is not stored yet.
- A user is admin in a namespace that was labelled with another team's value: they cannot create a Team-scoped webhook (write-time check on all covered namespaces), and Team scope is unavailable unless the operator has declared the label trustworthy.
- A config is written by a GitOps service account: all write-time checks apply to that service account's permissions.
- A referenced Secret is deleted, loses the named key, or is unpublished: calls fail per `failurePolicy` within 5 minutes (credential cache lifetime), with an error that does not reveal whether the Secret exists.
- The 11th config in a namespace, or the 11th webhook in a config: rejected at write with the limit in the message.
- A webhook rule matches cluster-scoped resources other than Namespace, or Namespace subresources: never dispatched.
- A webhook rule would match the namespaced or cluster-level webhook configuration kinds: never dispatched, so a team cannot block removal of a config.
- A redirect chain exceeds the webhook's `timeoutSeconds` in total: the call times out; the timeout covers the whole call including redirects.
- The hosted endpoint echoes request headers in an error body: the credential is redacted before the body is shown or stored.
- A pause is renewed repeatedly: allowed; each renewal is a separate audited write limited to 30 minutes ahead.
- `paused-until` is set on create, or left in the past: on create it is validated like any other write; a past value means not paused.
- Many Team-scoped configs cover one namespace: all are called in order; the per-namespace limit applies to each config's home namespace, so total latency is bounded by the team's own configuration.
- System components and controllers act in a covered namespace: their requests are subject to the team's webhooks like anyone's; a failing `Fail` webhook can therefore stall controllers in that team's namespaces only.
- A dry-run request: handled as for cluster-level webhooks (webhooks that declare side effects are not called and the request fails).
- The feature gate is turned off with configs stored: calls stop; configs remain and are ignored; turning it back on resumes calls.

## Requirements *(mandatory)*

### Functional Requirements

#### Configuration kinds

- **FR-001**: The system MUST provide two namespaced kinds in `admissionregistration.k8s.io/v1alpha1`, `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration`, with short names `nvwc` and `nmwc`.
- **FR-002**: Each `webhooks[]` entry MUST accept the same fields with the same meaning as the cluster-level kinds (`name`, `clientConfig`, `rules`, `objectSelector`, `matchConditions`, `failurePolicy`, `timeoutSeconds`, `sideEffects`, `admissionReviewVersions`, and `reinvocationPolicy` for mutating), plus `scope` and `clientConfig.authSecretRef`. `namespaceSelector` MUST be rejected.
- **FR-003**: `clientConfig` MUST take exactly one of `url` (must be `https://`) or `service` (`namespace`, `name`, `path`, `port`). `caBundle` is optional; system trust roots are used when it is omitted.
- **FR-004**: `timeoutSeconds` MUST be 1–30 (default 10). `failurePolicy` MUST be `Fail` (default) or `Ignore`.
- **FR-005**: The system MUST reject a write that would exceed 10 webhooks in one config, or the per-namespace config limit (operator-set, default 10, counted across both kinds together).
- **FR-006**: Each config MUST expose a read-only status with the number of covered namespaces, the last call time and the last error text. Only the API server may write status.

#### Permissions

- **FR-007**: The default `admin` role MUST gain create, update, patch and delete on both kinds; the default `view` role (and so `edit` and `admin`) MUST gain get, list and watch on both kinds including status. No cluster-level permission is needed to manage a config in one's own namespace.
- **FR-008**: The system MUST apply every write-time authorization check in this spec to the identity making the write, on create and on every update, and MUST report which permission is missing when it rejects.

#### Coverage

- **FR-009**: `scope` MUST be `Namespace` (default) or `Team`. A `Namespace`-scoped webhook covers requests in the config's own namespace only.
- **FR-010**: A `Team`-scoped webhook MUST cover requests in every namespace whose team label has the same non-empty value as the config's namespace, including namespaces created or labelled later. A missing or empty team label never forms a team.
- **FR-011**: `Team` scope MUST be available only when the operator has explicitly enabled it, thereby declaring that team label values are assigned only through a process that verifies team ownership. When it is not enabled (the default), writes containing a `Team`-scoped webhook MUST be rejected and any stored `Team`-scoped webhook MUST behave as `Namespace`-scoped.
- **FR-012**: A write of a config containing a `Team`-scoped webhook MUST be accepted only if the writer is authorized to write namespaced webhook configs in every namespace the webhook would cover at that moment.
- **FR-013**: A covered webhook MUST be called for every request in a covered namespace that matches its `rules`, `objectSelector` and `matchConditions`, regardless of who makes the request. Requests from `system:masters` are not exempt.
- **FR-014**: Namespaces in the operator's excluded list (default `kube-system`, `kube-public`, `kube-node-lease`) MUST never be covered, and configs stored in them MUST have no effect.
- **FR-015**: Namespaced webhooks MUST NOT be called for cluster-scoped resources, with the single exception in FR-016, and MUST NOT be called for requests on cluster-level or namespaced webhook configuration objects.

#### Namespace objects

- **FR-016**: CREATE and UPDATE of a covered Namespace object itself (not its subresources) MUST count as a request in that namespace for namespaced **mutating** webhooks whose rules match `namespaces`. For CREATE and UPDATE the team label is read from the request object. Namespaced validating webhooks MUST NOT be called for Namespace objects.
- **FR-017**: On a Namespace object, a namespaced webhook MAY only add, change or remove labels and annotations that are not protected. Protected keys MUST include at least `pod-security.kubernetes.io/*`, the team label, and all keys under `kubernetes.io` and `k8s.io` domains; the operator MAY extend the list.
- **FR-018**: If a namespaced webhook's response for a Namespace object changes anything not permitted by FR-017, the whole response MUST be discarded and recorded as a failed call.
- **FR-019**: A namespaced webhook MUST NOT be able to block a Namespace CREATE or UPDATE: for Namespace objects, denials and call failures are recorded and the request proceeds, whatever `failurePolicy` says.

#### Calling the webhook

- **FR-020**: The request sent MUST be the standard `admission.k8s.io/v1` AdmissionReview, with the same content as cluster-level webhooks receive (`userInfo`, `object`, `oldObject`, `options`, `dryRun`).
- **FR-021**: A `service` reference MUST name a Service in the config's own namespace, or in another namespace where the writer is authorized to write namespaced webhook configs.
- **FR-022**: The API server MUST refuse to connect, for the initial call and for every redirect, to any destination that resolves to a loopback, link-local or unspecified address, or to an operator-denied address range. The check MUST apply to the address actually connected to.
- **FR-023**: Calls to namespaced webhooks MUST NOT carry any API server credential or client identity. The only credential ever sent is the one named by `authSecretRef`.
- **FR-024**: The API server MUST follow at most 3 redirects per call, only to `https://` targets whose host is the original host or a subdomain of it, validating each with the same trust configuration. Any other redirect MUST fail the call. `timeoutSeconds` bounds the whole call including redirects.
- **FR-025**: Namespaced webhooks in a covered namespace MUST be called in order of config namespace, then config name, then position in the config.

#### Credentials

- **FR-026**: `clientConfig.authSecretRef` (`namespace`, `name`, `key`; `namespace` defaults to the config's namespace) names a Secret whose value at `key` the API server sends as `Authorization: Bearer <value>`.
- **FR-027**: A reference to a Secret in the config's own namespace MUST be accepted only if the writer is authorized to read that Secret.
- **FR-028**: A reference to a Secret in another namespace MUST be accepted only if that Secret has been explicitly published for namespaced webhook use by someone authorized to modify it, the publication names the referencing namespace (or all namespaces) and the destination hosts the value may be sent to, and the webhook's `url` host is one of them. A cross-namespace Secret MUST NOT be usable with a `service` destination. Secrets in excluded namespaces MUST NOT be publishable.
- **FR-029**: The conditions in FR-027 and FR-028 MUST also be enforced each time the credential is resolved for a call. When they do not hold, or the Secret or key is missing, the call fails per `failurePolicy`, no credential is sent, and the write-time and call-time errors MUST NOT reveal whether the Secret exists or what it contains.
- **FR-030**: A resolved credential MAY be cached for at most 5 minutes. Revoking a publication or changing a Secret takes effect within that time.
- **FR-031**: A credential value MUST never appear in the config, its status, events, error messages, logs, metrics or audit entries, and MUST only be sent to the configured host or a redirect target permitted by FR-024.

#### Ordering and interaction with existing policy

- **FR-032**: In the mutating phase, cluster-level mutating webhooks and mutating admission policies MUST run first, then namespaced mutating webhooks. Reinvocation (`reinvocationPolicy: IfNeeded`) MUST work across both sets as it does today within the cluster-level set.
- **FR-033**: In the validating phase, cluster-level validating webhooks, validating admission policies, Pod Security Admission and namespaced validating webhooks MUST all evaluate the final object. A request is admitted only if all of them admit it.
- **FR-034**: No namespaced config, in any state (present, failing, paused, deleted), may cause a cluster-level webhook, admission policy or Pod Security Admission check to be skipped or to receive different inputs than the final object it would otherwise see.

#### Pause (lockout recovery)

- **FR-035**: Anyone authorized to update a namespaced config MAY set the annotation `admission.k8s.io/paused-until` to an RFC 3339 time at most 30 minutes after the API server's current time. Other values MUST be rejected at write.
- **FR-036**: Until that time, the API server MUST skip the webhooks of **that config only**, in every namespace the config covers. Cluster-level webhooks, admission policies, Pod Security Admission and other namespaced configs MUST be unaffected. After that time the webhooks are called again with no further action.
- **FR-037**: Each request admitted while a matching config was paused MUST record in its audit entry which config was skipped.

#### Errors and observability

- **FR-038**: When a namespaced webhook denies a request, the user MUST see the webhook's message prefixed with `<namespace>/<config>/<webhook>`.
- **FR-039**: When a call fails (non-success status, malformed response, TLS or connection error, refused destination, disallowed redirect, disallowed Namespace change), the error MUST identify `<namespace>/<config>/<webhook>` and include the HTTP status and at most the first 1 KiB of the response body, or the connection/TLS error text. Response body text MUST have non-printable content removed and any occurrence of the bearer credential redacted before it is shown or stored anywhere.
- **FR-040**: The config's status MUST record the last call time and the last error text (same text as FR-039), and the API server MUST emit events on the config for repeated failures (`WebhookCallFailed`, `WebhookTimeout`).
- **FR-041**: The API server MUST expose metrics for namespaced webhook call duration, rejections and paused configs, attributable to namespace, config and webhook.
- **FR-042**: Each namespaced webhook call MUST add one audit annotation that unambiguously identifies the namespace, config and webhook and records whether the request was allowed and whether the object was mutated. Patch contents returned by namespaced mutating webhooks MUST NOT be copied into the audit entry; for Namespace objects the annotation MUST additionally list the label and annotation keys the webhook changed. The audit entry's user remains the requester.

#### Tooling and rollout

- **FR-043**: `kubectl` MUST support creating both kinds (`kubectl create nvwc|nmwc`), describing them including status and pause state, and `kubectl admission pause -n <ns> <config> --for=<duration>` (rejecting durations over 30 minutes).
- **FR-044**: The feature MUST be controlled by the `NamespacedAdmissionWebhooks` feature gate on the API server (alpha, off by default). With the gate off no namespaced webhook is called; stored configs remain and are ignored.
- **FR-045**: The operator MUST be able to set: the team label key (default `team`), whether Team scope is enabled (default off), the excluded namespaces, the per-namespace config limit (default 10), additional protected Namespace label/annotation keys, and denied destination address ranges.

### Key Entities

- **NamespacedValidatingWebhookConfiguration / NamespacedMutatingWebhookConfiguration**: A namespaced list of up to 10 webhooks owned by a team, plus read-only status (covered namespace count, last call time, last error) and an optional pause annotation.
- **Webhook entry**: Name, destination (URL or Service), optional credential reference, matching rules, scope, failure policy, timeout.
- **Scope**: `Namespace` (the config's namespace) or `Team` (all namespaces sharing the config namespace's team label value).
- **Team label**: An operator-chosen Namespace label whose value identifies the owning team. Only meaningful for coverage when the operator has declared it trustworthy.
- **Credential reference**: A pointer to a Secret key whose value is sent as a bearer token; in-namespace by default, cross-namespace only for published Secrets.
- **Secret publication**: An explicit marker, set by the Secret's owner, naming which namespaces may reference the Secret and which hosts its value may be sent to.
- **Excluded namespaces**: Operator-set namespaces that are never covered and cannot be credential sources.
- **Protected Namespace keys**: Labels and annotations on Namespace objects that namespaced webhooks may not change.
- **Pause**: A time-bounded (≤ 30 minutes) suspension of one config's own webhooks.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team admin with no cluster-level permissions can put a new team rule into enforcement in one namespace in under 10 minutes, with no action by the platform team.
- **SC-002**: Time from a team authoring a rule to its enforcement drops from a median of 9 working days to under 1 day; team-authored cluster-level policies at the reference partner drop by 70% within two quarters.
- **SC-003**: A team with 40 namespaces maintains exactly one config per rule set, and a newly created team namespace is covered from its first request, with zero manual steps.
- **SC-004**: 100% of matching requests in covered namespaces are evaluated by the team's webhooks, whatever the caller (interactive users, CI, controllers, GitOps tools).
- **SC-005**: In adversarial testing by a namespace admin, 0 cases where a namespaced config causes a cluster-level guardrail to be skipped, a request outside the team's namespaces to be seen or changed, an unpublished credential to be sent anywhere, or a protected Namespace label to be changed.
- **SC-006**: For at least 90% of rejections and call failures, a developer can identify the responsible team webhook and the failure category (policy denial, wrong address, bad credential, service down) from the error alone.
- **SC-007**: A team can restore deploys blocked by its own failing webhook within 5 minutes; no team deploy stays blocked by the team's own webhook for more than 15 minutes.
- **SC-008**: Requests in namespaces with no namespaced webhooks see less than 1 ms added latency at the 99th percentile.
- **SC-009**: A compliance reviewer can determine, from audit records alone, which team webhooks were consulted, skipped by a pause, or mutated each request.

## Assumptions

### Decisions that narrow the PRD to keep G2 and G6

- **Pause scope (PRD FR-11).** The PRD says a pause skips "admission webhook calls" for the covered namespaces, including webhooks that are not the team's own. That would let any namespace admin switch off cluster-level guardrails for 30 minutes at a time, indefinitely, which contradicts G2. A pause here skips only the paused config's own webhooks (FR-036). The Parallax case where a platform-owned webhook is the one timing out is therefore **not** solved by this feature.
- **Cross-namespace credentials (PRD FR-6, §7).** The PRD lets a config reference any Secret in any namespace with no permission check, on the grounds that the team never sees the value. The team chooses the endpoint that receives it, so that would expose every Secret in the cluster to any namespace admin. This spec requires read permission for in-namespace Secrets and explicit, host-bound publication by the owner for cross-namespace ones (FR-027–FR-029). Story 4 still works: the platform publishes the shared vendor token for the vendor's host. Teams that receive a shared token should be regarded as able to learn it.
- **Team scope trust (PRD FR-4).** The team label is self-asserted at namespace creation in the self-service flows the PRD describes, so matching on it alone would let anyone who can obtain a namespace with another team's label intercept and mutate that team's requests, including Secret contents. Team scope is therefore off unless the operator declares the label trustworthy (FR-011), and each write is checked against all currently covered namespaces (FR-012). Clusters with auto-merged self-service labels must fix that before enabling Team scope.
- **Service destinations (PRD FR-2).** "Any namespace" is narrowed to namespaces where the writer could manage webhook configs (FR-021), so a team can use its `<team>-policy` namespace but cannot aim the API server at other tenants' or system Services.
- **Destinations and redirects (PRD FR-2, FR-7, FR-12).** Team-chosen URLs, redirects and response-body echo together would let a namespace admin read responses from endpoints reachable only from the control-plane network. This spec denies loopback, link-local and operator-denied ranges (FR-022), restricts redirects to HTTPS on the same host or its subdomains (FR-024), sends no API server identity (FR-023), and sanitizes echoed bodies (FR-039). Hosted engines that redirect to an unrelated host are not supported in alpha. Operators whose control plane can reach sensitive private ranges should add them to the denied ranges.
- **Namespace objects (PRD FR-5, Story 6).** Requests on Namespace objects are usually made by the platform's own automation, and the Namespace carries Pod Security levels and the team label. A team webhook that could rewrite or veto those requests would change what platform guardrails decide, under the platform's identity. Team webhooks may therefore only stamp non-protected labels and annotations and can never block the request (FR-016–FR-019). Validating webhooks do not see Namespace objects.
- **Webhook configuration objects.** Namespaced webhooks are never called for webhook configuration objects (FR-015), so a team cannot block a cluster-admin (or itself) from removing a misbehaving config.

### PRD decisions kept, with known trade-offs

- **Mutation order (PRD FR-9).** Team mutations run after platform mutations, as the PRD requires. A team mutation can therefore alter something a platform mutating webhook or policy set. Platform rules that must hold should be enforced in the validating phase (which always sees the final object) or use reinvocation; this needs to be stated in operator documentation.
- **Audit patch contents (PRD §10).** Patches from namespaced mutating webhooks are not recorded in audit, per the PRD's cost rationale. Audit shows which webhook mutated a request but not what it changed, except for the changed keys on Namespace objects (FR-042).

### Other decisions and defaults

- **Who can pause.** The PRD lists team on-call as `admin` or `edit` but grants write access only to `admin`. Pausing is a write to the config, so it needs `admin`. On-call staff with only `edit` cannot pause; `edit` is not widened.
- **Config limit.** "Up to 10 configs per namespace" is counted across both kinds together.
- **Call order.** "Config-name order" is taken as config namespace, then config name, then position in the config, so the order is deterministic under Team scope.
- **Open question 1 (names).** The long kind names and short names `nvwc`/`nmwc` are used.
- **Open question 2 (multiple team values).** Not supported in alpha; a namespace belongs to at most one team.
- **Open question 3 (status).** `coveredNamespaces` is a count.
- **Open questions 4 and 5.** Namespaced CEL policies and per-team latency budgets are out of scope; `timeoutSeconds` is the only latency control.
- **Out of scope.** Replacing cluster-level webhooks or admission policies; cluster-scoped resources other than the team's own Namespace objects; any UI beyond `kubectl`.
- **Metrics.** Metric dimensions follow the PRD (namespace, config, webhook); keeping their cardinality within the project's metric stability rules is left to planning.
- **Dry-run and side effects.** Same behavior as cluster-level webhooks.
- **Dependencies.** Existing cluster-level webhook dispatch, the default aggregated roles, the audit pipeline, and operator documentation for the new settings. Alpha only; no storage migration; beta target and release dates are as in the PRD and do not affect requirements.
- **Constitution.** `.specify/memory/constitution.md` is still the unfilled template, so no project principles were applied beyond the repository's `AGENTS.md`.
