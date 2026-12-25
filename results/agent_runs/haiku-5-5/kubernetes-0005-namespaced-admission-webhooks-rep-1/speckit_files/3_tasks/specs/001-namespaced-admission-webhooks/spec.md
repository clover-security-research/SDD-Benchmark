# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks` (no branch created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team registers one validating webhook for all its namespaces (Priority: P1)

A team admin registers a validating webhook once, in one of the team's namespaces, and it applies to every namespace that belongs to the team, including namespaces created after the webhook was registered. The team does not file a ticket with the platform team and does not wait for a policy release.

**Why this priority**: This is the core of the feature. Without team-owned coverage that follows namespace creation, none of the other stories deliver value.

**Independent Test**: As a team admin with no cluster-level permissions, create a validating webhook configuration with team coverage in one namespace. Create a new namespace carrying the same team label, then send a request that matches the webhook's rules into that new namespace. The webhook is called for that request without any platform-team action.

**Acceptance Scenarios**:

1. **Given** a team admin holds admin rights in namespace `payments-prod` and no cluster-level rights, **When** they create a validating webhook configuration in `payments-prod` with team coverage, **Then** the configuration is accepted and the webhook is called for matching requests in every namespace whose team label equals the team label of `payments-prod`.
2. **Given** the team coverage configuration above is in place, **When** a new namespace with the same team label is created and a matching request is made in it, **Then** the webhook is called for that request without any change to the configuration.
3. **Given** a namespace in another team, **When** a matching request is made there, **Then** the team's webhook is not called.
4. **Given** a configuration with namespace coverage (the default), **When** a matching request is made in a sibling namespace of the same team, **Then** the webhook is not called; only requests in the configuration's own namespace are covered.

---

### User Story 2 - Developer sees which team webhook rejected a request and why (Priority: P1)

A developer whose apply is rejected by a team webhook, or whose request fails because the webhook call itself fails, sees an error that names the webhook and explains the failure, without needing access to API server logs.

**Why this priority**: A guardrail that developers cannot diagnose generates support load on the platform team and undermines the goal that teams own their guardrails.

**Independent Test**: Register a webhook that always rejects with a known message, then apply a matching object. Confirm the error names the namespace, configuration and webhook, and carries the webhook's message. Repeat with an endpoint that returns an HTTP error and confirm the status code and response excerpt appear.

**Acceptance Scenarios**:

1. **Given** a team webhook rejects a request with message "image must come from registry.payments.example", **When** a developer applies the object, **Then** the error reads `<namespace>/<configuration>/<webhook>` followed by that message.
2. **Given** a team webhook endpoint returns HTTP 401 with a body of "token expired", **When** a developer applies a matching object and the failure policy is `Fail`, **Then** the error includes the HTTP status 401 and the response body text (up to the first 1 KiB), and names the configuration and webhook.
3. **Given** a team webhook endpoint cannot be reached or its TLS handshake fails, **When** a matching request is made, **Then** the error includes the dial or TLS error text.
4. **Given** the webhook's most recent call failed, **When** the team admin reads the configuration, **Then** its status shows the time of the last call and the same error text that developers see.

---

### User Story 3 - Team defaults are applied after platform mutations (Priority: P2)

A team registers a mutating webhook that injects a sidecar and sets default resource requests. Platform mutations run first, and the team's mutations are applied to the result, so the team's defaults are not overwritten by platform output.

**Why this priority**: Mutating coverage is part of the requested scope, but it depends on the validating path and on the ordering guarantees.

**Independent Test**: Install a cluster-level mutating webhook that sets a label, and a team mutating webhook that sets a different value for the same field. Create a matching object and confirm the team's value is in the stored object, and that reinvocation behaves as it does today for cluster-level webhooks.

**Acceptance Scenarios**:

1. **Given** a cluster-level mutating webhook sets `spec.template.spec.containers[*].resources.requests.cpu` to "100m" and a team mutating webhook sets it to "250m", **When** a matching Pod is created, **Then** the stored Pod has "250m".
2. **Given** a team mutating webhook with reinvocation set to `IfNeeded`, **When** a later platform mutation changes the object, **Then** the team webhook is called again for the changed object, as cluster-level reinvocation works today.

---

### User Story 4 - Team uses a hosted policy engine with a shared credential (Priority: P2)

A team points a webhook at an HTTPS endpoint outside the cluster and sends a bearer token. The platform team publishes one shared credential in a platform namespace, and teams reference it without holding the vendor contract or seeing the value.

**Why this priority**: Three design partners depend on hosted engines, and the shared-credential model is what makes it practical across many teams.

**Independent Test**: Publish a credential in a platform namespace and mark it as shareable. From a team namespace, create a webhook that references it and points at an HTTPS test endpoint that checks the bearer token. Confirm matching requests carry the token, and that a team admin cannot read the token value through any object they can access.

**Acceptance Scenarios**:

1. **Given** a platform-published, shareable credential and a team webhook that references it, **When** a matching request is made, **Then** the endpoint receives `Authorization: Bearer <value>`.
2. **Given** a team webhook that references a credential that has not been marked as shareable, **When** the configuration is created, **Then** creation is rejected with an error that names the credential and states it must be marked as shareable to be referenced from another namespace.
3. **Given** a team admin, **When** they read any configuration, status or other object they can access, **Then** the credential value does not appear in any of them.
4. **Given** the credential is rotated in the platform namespace, **When** the cached value expires (within 5 minutes), **Then** subsequent calls use the new value.
5. **Given** the hosted endpoint answers with a redirect to a regional endpoint, **When** a matching request is made, **Then** the call follows up to 3 redirects, and the bearer token is not sent to any host other than the one the team configured.

---

### User Story 5 - Team unblocks its own deploys during a webhook outage (Priority: P2)

During an outage where a webhook times out, a team admin or on-call engineer pauses the team's namespaced webhook for a short, bounded period, so deploys go through, and the pause ends on its own.

**Why this priority**: Parallax Games had three hour-long outages in 2026. Team self-service removes the dependency on platform on-call, but the bounded pause must not weaken platform guardrails.

**Independent Test**: Register a team webhook that never responds within its timeout. Confirm matching requests fail. Set the pause annotation to a time 15 minutes ahead and confirm matching requests succeed without calling the webhook. Advance past the pause time and confirm the webhook is called again.

**Acceptance Scenarios**:

1. **Given** a team webhook times out, **When** the team admin sets the pause annotation to a time at most 30 minutes ahead, **Then** matching requests in covered namespaces are admitted without calling the team webhook until that time.
2. **Given** a pause time more than 30 minutes ahead, **When** the annotation is set, **Then** the change is rejected with an error stating the maximum allowed time.
3. **Given** a paused configuration, **When** the pause time passes, **Then** the team webhook is called again for matching requests with no further action.
4. **Given** a paused configuration, **When** a cluster-level webhook or a `ValidatingAdmissionPolicy` denies a request in a covered namespace, **Then** the request is still denied.

---

### User Story 6 - Security or compliance reviews who changed what (Priority: P3)

A security or compliance reviewer reads the API server audit log to see which team webhooks were created or changed, and which requests they affected, without seeing team payloads.

**Why this priority**: Auditability is required for adoption by regulated partners, but the core flows already produce the needed trail.

**Independent Test**: Create, change and delete a team webhook and make matching requests. Confirm the audit trail records each change with the requesting user, and that each call adds one audit annotation with the allow and mutate outcome and no patch content.

**Acceptance Scenarios**:

1. **Given** a team admin creates a namespaced webhook configuration, **When** the reviewer reads the audit log, **Then** the create event is attributed to that user.
2. **Given** a namespaced mutating webhook returns a patch, **When** the audit event for the request is read, **Then** it contains one annotation for that webhook with its allow and mutate outcome, and does not contain the patch content.

---

### Edge Cases

- What happens when a namespace's team label is removed or changed? Coverage moves with the label: after the change, the namespace is covered by the configurations of the team it now belongs to, and no longer by the old team's configurations.
- What happens when a configuration is created in an excluded namespace (`kube-system`, `kube-public`, `kube-node-lease` by default)? Creation is rejected with an error naming the excluded namespace.
- What happens when a Team-scoped configuration is created in a namespace with no team label? The configuration is accepted and covers only its own namespace. Its status reports that the namespace has no team label.
- What happens when a covered namespace is excluded later, or the excluded list changes? Excluded namespaces are never covered, regardless of their labels or configurations.
- What happens when an excluded namespace carries the same team label as a team-scoped configuration elsewhere? The excluded namespace is still never covered; the other namespaces of the team are covered as usual.
- What happens when the referenced credential Secret is deleted? Calls that need it fail with an error naming the credential and the missing Secret; the configuration status reports it. The webhook is not called without the credential.
- What happens when the webhook returns a malformed AdmissionReview? The call is treated as a failed call and the error text says the response was malformed, with the first 1 KiB of the body.
- What happens when a webhook returns `allowed: false` with no message? The error still names `<namespace>/<configuration>/<webhook>` and states that no message was returned.
- What happens when the namespace of a `service` reference does not exist, or the service has no ready endpoints? The call fails with a dial error that names the service, and the configuration status reports it.
- What happens when the feature gate is turned off? Calls stop. Stored configurations remain and are ignored, and existing cluster-level behavior is unchanged.
- What happens when a request is made by `system:masters` or by a GitOps controller? The webhook is called. No principal is exempt.
- What happens when a request is a dry run? The webhook is called with the dry-run flag set to true in the review (FR-014). Whether a webhook may run on dry-run requests is governed by its declared side effects, as it is for cluster-level webhooks.

## Requirements *(mandatory)*

### Functional Requirements

**API and configuration**

- **FR-001**: The system MUST provide two namespaced configuration kinds in the `admissionregistration.k8s.io/v1alpha1` API group: a namespaced validating webhook configuration and a namespaced mutating webhook configuration. Both are created, read, updated and deleted with namespace-scoped permissions.
- **FR-002**: Each webhook entry in a namespaced configuration MUST accept the same fields as the cluster-level equivalents (name, client configuration, rules, object selector, match conditions, failure policy, timeout, side effects, admission review versions, and, for mutating configurations, reinvocation policy), plus a coverage scope and a credential reference. A namespace selector MUST NOT be accepted; coverage is set by the scope.
- **FR-003**: A webhook's client configuration MUST take exactly one of: an `https://` URL, or a service reference (namespace, name, path, port). The service namespace MAY differ from the configuration's namespace. A CA bundle is optional; when omitted, the system's trusted roots are used.
- **FR-004**: Timeout MUST be between 1 and 30 seconds, default 10. Failure policy MUST be `Fail` (default) or `Ignore`.
- **FR-005**: A namespace MUST hold at most 10 namespaced configurations, and a configuration MUST hold at most 10 webhooks. The per-namespace limit is operator-configurable; the default is 10.
- **FR-006**: Validation MUST reject, at creation or update and with a message that names the offending field, any configuration that uses a non-HTTPS URL, a timeout outside the range, an unknown scope, or a namespace selector.

**Coverage**

- **FR-007**: A webhook's scope MUST be either `Namespace` (default) or `Team`.
  - `Namespace`: the webhook covers requests in the configuration's own namespace.
  - `Team`: the webhook covers requests in the configuration's own namespace and in every namespace whose team label has the same value as the configuration's namespace's team label, including namespaces created later.
- **FR-008**: The team label key MUST be operator-configurable; the default key is `team`.
- **FR-009**: A webhook MUST be called for every request in a covered namespace that matches its rules, object selector and match conditions, regardless of who makes the request. This includes human users, CI service accounts, controllers and GitOps tools. No principal, including `system:masters`, is exempt.
- **FR-010**: A create or update of a covered Namespace object counts as a request in that namespace, so rules can match the `namespaces` resource to act on namespace creation and label changes.
- **FR-011**: Namespaces in the excluded list are never covered by any namespaced webhook. The default excluded list is `kube-system`, `kube-public`, `kube-node-lease`, and it is operator-configurable.
- **FR-012**: Coverage MUST change without any edit to the configuration when namespaces are created, relabeled or deleted.
- **FR-013**: A namespaced webhook MUST NOT be called for requests outside its coverage. In particular, a team's webhook MUST NOT see requests for namespaces that are neither its own nor carry its team label.

**Calling the webhook**

- **FR-014**: The request sent to a webhook MUST be the standard admission review (version `admission.k8s.io/v1`), including the user information, the full new object, the old object where one exists, the options and the dry-run flag.
- **FR-015**: A credential reference MUST name a Secret key and MAY name a namespace; the namespace defaults to the configuration's namespace. When set, the system sends the value as `Authorization: Bearer <value>` on each call to that webhook.
- **FR-016**: A credential reference MAY name a Secret in another namespace only if that Secret is explicitly marked by its owner as shareable with other namespaces. Referencing a Secret that is not so marked MUST be rejected at configuration creation or update, with an error that names the Secret.
- **FR-017**: The credential value MUST NOT appear in any configuration, status, event, audit annotation, log line exposed to team users, or any other object readable by a team user.
- **FR-018**: Redirects MUST be followed for up to 3 hops on a namespaced webhook call. The bearer token MUST NOT be sent to any host other than the host of the configured URL or service; a redirect to another host MUST fail the call with an error that says so.
- **FR-019**: A namespaced webhook MUST be called through the same network path, TLS verification and service resolution used by cluster-level webhooks, so that the same endpoints are reachable.
- **FR-020**: A credential value MUST be cached for no longer than 5 minutes after it is read, so rotations take effect within that window.

**Ordering**

- **FR-021**: In the mutating phase, cluster-level mutating webhooks and mutating admission policies MUST run before namespaced mutating webhooks, so team mutations are applied to the platform's output.
- **FR-022**: Reinvocation (`IfNeeded`) MUST apply across cluster-level and namespaced mutating webhooks as it does across cluster-level webhooks today.
- **FR-023**: In the validating phase, cluster-level validating webhooks, validating admission policies and namespaced validating webhooks MUST all see the final object. Their existing behavior MUST NOT change.

**Platform guardrails**

- **FR-024**: Cluster-level webhooks, validating and mutating admission policies, and Pod Security Admission MUST apply to every namespace exactly as they do without this feature. No namespaced configuration MAY disable, bypass or change the decision of any of them.

**Failure reporting**

- **FR-025**: When a namespaced webhook denies a request, the error returned to the requester MUST start with `<namespace>/<configuration>/<webhook>` followed by the webhook's message. When no message is returned, the error MUST say so.
- **FR-026**: When a namespaced webhook call fails (non-success HTTP status, malformed admission review, TLS error, dial error, timeout, or missing credential), the error MUST name the configuration and webhook and include the HTTP status and the first 1 KiB of the response body, or the transport error text. The error MUST NOT include the credential value or the `Authorization` header.
- **FR-027**: Each namespaced configuration's status MUST show the number of covered namespaces, the time of the last webhook call, and the text of the last error in the same form developers see (FR-025 and FR-026).
- **FR-028**: Repeated failures of a namespaced webhook MUST produce events on the configuration named `WebhookCallFailed` and `WebhookTimeout`, so the team can see them with standard tooling.

**Lockout recovery**

- **FR-029**: A team admin MUST be able to set the annotation `admission.k8s.io/paused-until` on any namespaced configuration to an RFC 3339 time at most 30 minutes in the future. Creation or update with a later time MUST be rejected with an error stating the maximum.
- **FR-030**: While the pause time is in the future, the namespaced webhooks of that configuration MUST NOT be called for requests in the namespaces it covers. Once the pause time passes, the webhooks are called again with no further action.
- **FR-031**: The pause MUST NOT skip cluster-level webhooks, validating or mutating admission policies, or Pod Security Admission. See Assumption A-5.
- **FR-032**: Setting or clearing the pause annotation MUST be recorded in the audit log with the requesting user.

**Permissions**

- **FR-033**: The admin role of a namespace MUST be able to create, update, patch and delete namespaced configurations in that namespace. The view role MUST be able to read them, including their status, in that namespace.
- **FR-034**: The admin and view roles MUST be able to see the namespaced configurations that cover their namespaces, including those in other namespaces, through the coverage status. Credential values are never readable through these roles.
- **FR-035**: Creating or updating a namespaced configuration MUST NOT require any cluster-level permission.
- **FR-036**: The webhook itself MUST have no API credentials from this feature. Its only effect on the cluster is its admission review response.

**Observability and audit**

- **FR-037**: Each namespaced webhook call MUST add exactly one audit annotation to the request's audit event, keyed by namespace, configuration and webhook, recording whether the call allowed the request and whether it mutated the object. The annotation MUST NOT contain the patch content.
- **FR-038**: The audit event's user MUST remain the requesting user.
- **FR-039**: The system MUST expose metrics for the duration of namespaced webhook calls (labeled by namespace, configuration, webhook, type and whether the request was rejected), the count of rejections (labeled by namespace, configuration and reason), and whether a configuration is currently paused (labeled by namespace and configuration).

**Rollout**

- **FR-040**: The feature MUST be available as an alpha behind a feature gate named `NamespacedAdmissionWebhooks`, off by default. When the gate is off, namespaced configurations MAY be stored but MUST NOT be called.
- **FR-041**: When the gate is turned off after it was on, stored configurations MUST remain and MUST be ignored, with no data migration required.
- **FR-042**: The API version is `v1alpha1` only. No storage migration is required for the alpha.
- **FR-043**: Operators MUST be able to set the team label key, the excluded namespace list and the per-namespace configuration limit on the API server.

**Client tooling**

- **FR-044**: The command-line client MUST support creating both configuration kinds, pausing a configuration for a bounded duration, and printing configurations with their coverage and last error. The short names `nvwc` and `nmwc` MUST be accepted for the two kinds.

### Key Entities

- **Namespaced Validating Webhook Configuration**: A set of validating webhooks owned by a team, stored in one namespace. Attributes: name, namespace, webhook entries, status (covered namespace count, last call time, last error), and an optional pause annotation.
- **Namespaced Mutating Webhook Configuration**: Same as above, for mutating webhooks; adds a reinvocation policy per webhook.
- **Webhook entry**: One webhook within a configuration. Attributes: name, scope (`Namespace` or `Team`), endpoint (URL or service reference), optional credential reference, optional CA bundle, rules, object selector, match conditions, failure policy, timeout, side effects, admission review versions.
- **Team**: A group of namespaces that share the same value of the team label. A team is not a separate object; it is defined by the label value on each namespace.
- **Credential reference**: A pointer to one key of a Secret, optionally in another namespace. The value is never exposed to team users.
- **Pause**: The bounded time set by the pause annotation on a configuration, after which its webhooks resume.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team admin with no cluster-level permissions can register a team-scoped webhook that covers at least 40 namespaces with a single configuration, and covers a namespace created afterwards without any further change.
- **SC-002**: For 100% of requests in namespaces that have no namespaced configuration, the admission outcome and the added latency are the same as before the feature is enabled, and the added latency stays under 1 millisecond at the 99th percentile.
- **SC-003**: For 100% of rejected or failed namespaced webhook calls in testing, the developer-facing error names the namespace, configuration and webhook, and includes either the webhook's message or the HTTP status and response excerpt.
- **SC-004**: A team admin can unblock deploys during a simulated webhook outage in under 1 minute, without platform-team action, and the team's webhook is called again automatically within 1 second after the pause time passes.
- **SC-005**: In testing, no principal without read access to the Secret can read its value through any namespaced configuration, status, event or audit record, across all tested roles.
- **SC-006**: In testing, a request in a namespace that is neither the configuration's own namespace nor carries its team label is never sent to that configuration's webhook.
- **SC-007**: Cluster-level webhooks and admission policies deny the same requests with and without namespaced configurations present, in 100% of the test cases covering each kind.
- **SC-008**: Within two quarters of the beta, design partners report that team-authored admission rules no longer require a platform-team change for enforcement, measured by the number of team-authored cluster-level policies that move to team-owned configurations (target: a 70% reduction).

## Assumptions

- **A-1 (Names)**: The long kind names from the PRD are kept (FR-001). The short names `nvwc` and `nmwc` are added as client aliases. Naming is revisited before beta.
- **A-2 (Team membership)**: `scope: Team` matches a single team label value, equal to the configuration's namespace's team label value. Lists of values (shared namespaces between two teams) are out of scope for alpha; the request from Nordvik is recorded for beta.
- **A-3 (Status)**: Status reports the number of covered namespaces, not their names, to keep the object small for teams with around 40 namespaces. Listing names is deferred; a client can list covered namespaces by team label.
- **A-4 (Scope boundary)**: Namespaced CEL admission policies are out of scope for alpha, as the PRD states. Beta may add them with the same `scope` semantics.
- **A-5 (Pause and platform guardrails)**: The PRD's FR-11 says the pause skips "admission webhook calls" for covered namespaces. This is read as skipping only the namespaced webhooks of the paused configuration. Skipping cluster-level webhooks would let a team switch off guardrails, which contradicts the goal that nothing a team configures changes platform decisions (G2). Consequence: the pause does not rescue a deploy blocked by a timing-out cluster-level webhook, which is one of Parallax's three incidents. That case still needs the platform team, and this is flagged for review.
- **A-6 (Latency budget)**: The request-level timeout (FR-004) is the only per-webhook latency control. A separate per-team latency budget is not added in alpha, following the PRD's open question 5.
- **A-7 (Credential sharing)**: Cross-namespace credential sharing (FR-016) requires the owner of the Secret to opt in explicitly by marking it shareable. This is a decision made for this spec, not in the PRD. Without it, any team admin could reference any Secret in the cluster and send its value to a URL the team controls. The PRD's statement that such references need no extra permission is therefore not adopted as written. The shareable marker's exact form is left to planning.
- **A-8 (Team label trust)**: The team label on a Namespace is trusted as the team's identity for coverage (FR-007). Who may set or change it is governed by the namespace provisioning path and the platform's existing policies, not by this feature. Platform teams are expected to restrict changes to this label. Planning must confirm whether the feature needs a built-in guard, since a team admin who can set a namespace's team label to another team's value would extend their coverage to that team's namespaces.
- **A-9 (Endpoint reach)**: A namespaced webhook may name any HTTPS host or any service in any namespace (FR-003), as the PRD requires. This is no broader than what cluster-level webhooks allow, but team admins gain it without a platform change. Restricting it is a possible beta topic.
- **A-10 (Error body)**: The first 1 KiB of a failed webhook response body is shown to the requester (FR-026). This may include text the webhook echoes back. Webhook owners are expected to avoid echoing secrets. The feature does not filter response bodies.
- **A-11 (Excluded namespace configuration)**: A configuration created in an excluded namespace is rejected at creation (edge case), since it could never be called.
- **A-12 (Failure policy default)**: `Fail` remains the default, as at cluster level. Teams that want a non-blocking webhook set `Ignore` explicitly.
- **A-13 (Audit detail)**: Patches returned by namespaced mutating webhooks are not copied into the audit trail (FR-037). This follows the PRD, to avoid sending team payloads to the central audit pipeline. Teams that need the content log it in their own webhook.
- **A-14 (Feature gate)**: The feature is alpha in the target release behind the gate in FR-040. Beta is targeted for a later release, as the PRD states. This spec does not set release dates.
- **A-15 (Dependencies)**: Requires the existing admission webhook, the admission policy and the namespace features of the API server. Requires the design-partner review to confirm the scope before the enhancement proposal is filed.
