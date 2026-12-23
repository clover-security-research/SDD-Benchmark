# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `detached HEAD; no branch hook configured`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements for namespace- and team-scoped validating and mutating admission webhooks, including self-service configuration, hosted endpoints, operational recovery, and preservation of platform policy.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure guardrails for a team (Priority: P1)

A team administrator registers validating and mutating webhook rules for the namespaces they administer. They can choose whether a rule applies only to the configuration's namespace or to all authorized namespaces belonging to the same team, including namespaces created later. Developers' matching requests are evaluated regardless of whether the requester is a person, deployment pipeline, controller, or GitOps system.

**Why this priority**: This is the core self-service outcome and removes the platform team's policy review queue.

**Independent Test**: Create a team configuration and submit matching and non-matching requests from a user and an automated identity. Confirm the expected requests are evaluated and that the configuration can be changed and removed by the namespace administrator.

**Acceptance Scenarios**:

1. **Given** a namespace administrator has permission in a namespace, **When** they create a namespaced webhook configuration there, **Then** the configuration is accepted subject to its documented limits and is visible to users with read access.
2. **Given** a configuration uses namespace scope, **When** matching requests occur in its namespace and another namespace, **Then** only requests in its own namespace are evaluated by it.
3. **Given** a configuration uses team scope and the configured team label value matches in multiple authorized namespaces, **When** a matching request occurs in any of them, **Then** the webhook is evaluated, including in a namespace created after the configuration.
4. **Given** a request in an excluded namespace or a namespace without a matching team label, **When** admission runs, **Then** this feature does not call the team's webhook for that request.
5. **Given** a matching request is made by a controller or GitOps identity, **When** admission runs, **Then** it is evaluated under the same matching rules as a request made by a user.

---

### User Story 2 - Keep platform-wide safeguards in force (Priority: P1)

Platform administrators continue to apply cluster-wide admission policies to all namespaces. Team-level webhooks can add their own decisions or mutations, but cannot suppress or change the outcome of platform safeguards.

**Why this priority**: Delegation is useful only if it preserves the platform's security and compliance boundary.

**Independent Test**: Configure an enforcing platform policy and a team webhook, then submit requests that pass or fail each policy. Confirm platform rules still apply and team mutation does not undo platform decisions.

**Acceptance Scenarios**:

1. **Given** a request is covered by both platform and team policies, **When** the platform policy rejects it, **Then** the request remains rejected regardless of the team webhook response.
2. **Given** a request is admitted by platform mutation and is covered by team mutation, **When** both mutation phases complete, **Then** the team webhook sees the platform-adjusted object and the final validation policies evaluate the resulting object.
3. **Given** the request comes from a highly privileged cluster identity, **When** it matches an applicable webhook, **Then** the feature does not exempt it from admission.

---

### User Story 3 - Use an in-cluster or hosted policy service (Priority: P2)

A team administrator points a configuration at an in-cluster service or an HTTPS endpoint, with optional certificate trust material. If a service requires a bearer credential, the administrator references a credential without exposing its value in the webhook configuration or status.

**Why this priority**: Teams need to use existing policy services, including hosted engines and shared vendor credentials.

**Independent Test**: Configure one webhook for an in-cluster service and another for a hosted HTTPS endpoint requiring a credential. Confirm both receive standard admission information and that the credential is sent only to the endpoint, never returned through team-visible configuration or status.

**Acceptance Scenarios**:

1. **Given** a valid HTTPS endpoint or service reference, **When** a matching request arrives, **Then** the endpoint receives the standard admission review containing requester identity, object, prior object when applicable, request options, and dry-run state.
2. **Given** a configuration references a credential, **When** its webhook is called, **Then** the credential is sent as a bearer token and its value is not exposed in configuration responses, status, or events.
3. **Given** the hosted endpoint redirects to a regional endpoint, **When** it redirects no more than three times, **Then** the request is delivered to the final HTTPS endpoint.
4. **Given** no custom certificate trust material is provided, **When** a valid HTTPS endpoint uses a publicly trusted certificate, **Then** the connection can use system trust roots.

---

### User Story 4 - Recover from a failing team webhook (Priority: P2)

A team administrator can temporarily pause namespaced webhook admission affecting the namespaces covered by an authorized configuration, so deploys can proceed during an outage and the team can restore enforcement afterward.

**Why this priority**: A webhook outage should not require a cluster administrator to unblock a team's work.

**Independent Test**: Cause a covered webhook call to time out, apply a bounded pause, verify covered requests proceed without namespaced webhook calls during the pause, and verify calls resume after expiry.

**Acceptance Scenarios**:

1. **Given** a namespace administrator sets a pause time no more than 30 minutes ahead, **When** a request occurs in a namespace covered by that configuration during the pause, **Then** namespaced webhook calls for that request are skipped while cluster-wide admission safeguards continue to apply.
2. **Given** a pause time is in the past, more than 30 minutes ahead, or not a valid timestamp, **When** the administrator attempts to set it, **Then** the pause is rejected with an actionable explanation.
3. **Given** the pause expires, **When** the next covered request is admitted, **Then** applicable namespaced webhooks are called again.

---

### User Story 5 - Diagnose admission outcomes (Priority: P2)

A developer can identify which team webhook rejected a request and understand the reason from the response. A team on-call can inspect recent status and failure signals; auditors can review changes and decisions without seeing credential values or sensitive mutation payloads in the central audit record.

**Why this priority**: Teams need enough information to fix policy or endpoint failures without access to API server logs, while platform operators retain a useful audit trail.

**Independent Test**: Exercise a rejection and endpoint failures including an HTTP error and a timeout. Confirm developer-facing errors identify the configuration and webhook and include useful failure details, and confirm audit records identify the decision without recording returned mutation payloads.

**Acceptance Scenarios**:

1. **Given** a webhook rejects a request, **When** the requester receives the admission response, **Then** the message identifies namespace, configuration, webhook, and the webhook's reason.
2. **Given** a webhook call fails, **When** the request fails admission or is ignored according to its failure policy, **Then** any reported failure identifies the HTTP status and at most the first 1 KiB of response content, or the relevant connection or TLS error.
3. **Given** a configuration has been called or failed, **When** an authorized user reads its status, **Then** they can see its covered namespace count, last call time, and most recent error without seeing credential values.
4. **Given** a namespaced webhook call is recorded for audit, **When** the audit event is reviewed, **Then** it identifies the namespace, configuration, webhook, allow or reject result, and whether mutation occurred, while leaving the requester as the audit user and omitting mutation payloads.

---

### User Story 6 - Maintain namespace ownership metadata (Priority: P3)

A team webhook may apply matching rules to the team's own Namespace objects, allowing it to enforce or add team-owned metadata such as cost center and data classification.

**Why this priority**: This reduces operational tickets for team-specific metadata but is secondary to admission coverage and platform-policy preservation.

**Independent Test**: Configure a rule for Namespace creation or update, submit a matching Namespace change in an authorized team scope, and confirm the webhook can validate or mutate it while platform-controlled labels remain protected by existing controls.

**Acceptance Scenarios**:

1. **Given** a Namespace create or update matches a webhook's rules and coverage, **When** the Namespace request is admitted, **Then** the webhook can validate or mutate that request.
2. **Given** platform controls reserve particular namespace labels, **When** a team webhook attempts to change those labels, **Then** the existing platform controls continue to determine whether the change is allowed.

### Edge Cases

- A namespace has no configured team label, or the label value changes: team-scoped coverage applies only while the namespace has the matching authorized value; namespace-scoped configurations remain unaffected.
- Two or more configurations cover the same namespace: each matching webhook is evaluated in configuration-name order, subject to pause state and the per-namespace configuration limit.
- A configuration has no matching rules, selector, or match conditions: its webhook is not called for that request.
- A webhook returns a malformed admission response, a non-success HTTP response, an invalid certificate, or a connection error: the configured failure policy determines whether the admission request is rejected or allowed, and any reported failure is actionable.
- A webhook exceeds its configured timeout: the configured failure policy applies; the timeout is between 1 and 30 seconds.
- A configuration references a missing credential, key, service, or endpoint: admission reports a specific failure according to the failure policy without exposing credential contents.
- A request is a dry run: the webhook receives the dry-run state and its declared side-effect behavior is respected.
- A team's configuration limit or webhook-count limit is reached: further configurations or webhooks are rejected with a clear limit error.
- Team label values are shared or changed by an unauthorized actor: coverage must not expand beyond namespaces whose team ownership is authorized by platform namespace provisioning controls.
- The feature is disabled during upgrade or downgrade: stored configurations remain intact but are not invoked until the feature is enabled again.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration` resources in `admissionregistration.k8s.io/v1alpha1` that namespace administrators can create, inspect, update, and delete according to their existing namespace permissions. Users MUST be able to manage and describe them with kubectl.
- **FR-002**: Each webhook MUST support a name, endpoint, resource and operation rules, object selector, match conditions, failure policy, timeout, side-effect declaration, and admission review versions. Mutating webhooks MUST also support reinvocation behavior. Each webhook MUST receive the standard admission review content available to existing admission webhooks.
- **FR-003**: Each webhook MUST support namespace scope, which limits coverage to the configuration's own namespace, and team scope, which covers authorized namespaces with the same configured team-label value, including namespaces created later.
- **FR-004**: The team label key MUST default to `team` and be configurable by the cluster operator. The cluster operator MUST be able to exclude namespaces from namespaced webhook coverage; the defaults are `kube-system`, `kube-public`, and `kube-node-lease`.
- **FR-005**: The system MUST restrict team scope to namespaces whose team ownership label is authorized by the platform's namespace ownership controls; an untrusted label change MUST NOT let one team extend its admission reach into another team's namespaces.
- **FR-006**: The webhook endpoint MUST be either an HTTPS URL or a service reference. HTTPS endpoints MUST support optional custom certificate trust material and system trust roots when none is supplied. Service references MUST be allowed to point to a service namespace other than the configuration namespace.
- **FR-007**: A webhook MUST optionally reference a credential by namespace, name, and key. If no credential namespace is specified, the configuration namespace MUST be used. When configured, the credential MUST be sent as a bearer token and MUST NOT be exposed in configuration, status, event, or error responses.
- **FR-008**: An HTTPS webhook call MUST follow up to three redirects.
- **FR-009**: Webhook timeout MUST be configurable from 1 through 30 seconds, defaulting to 10 seconds. Failure policy MUST be either `Fail` or `Ignore`, defaulting to `Fail`.
- **FR-010**: The system MUST allow no more than 10 namespaced webhook configurations per namespace by default and no more than 10 webhooks per configuration. The per-namespace limit MUST be configurable by the cluster operator.
- **FR-011**: A matching webhook MUST be evaluated for requests from users and automated identities alike. Namespace create and update requests MUST be eligible for matching when the configuration's rules include Namespace resources. Excluded namespaces MUST never be covered.
- **FR-012**: Matching namespaced mutating webhooks MUST run after cluster-level mutating webhooks and mutating admission policies, and reinvocation MUST work across both sets when requested. Cluster-level validating webhooks, validating admission policies, and namespaced validating webhooks MUST evaluate the final object without changing existing cluster-level validation behavior.
- **FR-013**: A namespace administrator MUST be able to pause namespaced webhook admission for covered requests using a configuration annotation with a valid RFC3339 expiry no more than 30 minutes ahead. The `kubectl admission pause` command MUST set this pause for a requested duration. While paused, no namespaced webhook call affecting those covered requests is made; cluster-level admission policies and safeguards continue to apply. Admission MUST resume after expiry.
- **FR-014**: Rejection messages MUST identify the namespace, configuration, and webhook and include the webhook's rejection reason. Reported call failures MUST include the HTTP status and no more than the first 1 KiB of response body, or relevant connection or TLS error details.
- **FR-015**: Authorized readers MUST be able to see the number of covered namespaces, last call time, and most recent failure for each configuration. The system MUST emit events for repeated webhook failures and timeouts.
- **FR-016**: The system MUST record each namespaced webhook decision in the audit trail with its namespace, configuration, webhook, allow or reject result, and whether mutation occurred. It MUST NOT add namespaced mutation payloads to central audit annotations.
- **FR-017**: Cluster-level webhooks, validating and mutating admission policies, and Pod Security Admission MUST continue to apply as they do today and MUST NOT be disabled or overridden by namespaced webhook configuration or pause state.
- **FR-018**: The feature MUST be available only when the `NamespacedAdmissionWebhooks` alpha feature gate is enabled; it is off by default. When disabled, stored configurations are retained and ignored.
- **FR-019**: The API MUST reject unsupported namespace selectors and configurations exceeding the documented limits with actionable validation messages.

### Key Entities

- **Namespaced webhook configuration**: A namespace-owned set of validating or mutating rules, endpoint settings, matching criteria, failure behavior, and optional operational pause state.
- **Webhook rule**: A named admission decision or mutation with resource and operation matching, optional object and condition filters, timeout, failure policy, and endpoint reference.
- **Team namespace coverage**: The set of authorized namespaces belonging to the same team-label value as a team-scoped configuration, excluding operator-designated namespaces.
- **Webhook credential reference**: A reference to a specific key in a stored secret whose value is forwarded as a bearer token without being returned to the team.
- **Pause window**: A temporary, bounded interval during which namespaced webhook calls are skipped for requests covered by a paused configuration.
- **Admission decision record**: An audit-visible record of which namespaced webhook evaluated a request and whether it allowed, rejected, or mutated it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team administrator can configure or update a team webhook without a cluster administrator or platform policy change, using existing namespace permissions.
- **SC-002**: A single team-scoped configuration covers all authorized namespaces with the same team label, including a namespace created after configuration, without requiring copied configurations.
- **SC-003**: In a test covering platform and team policies together, every platform rejection remains enforced and every matching request receives the expected team webhook evaluation.
- **SC-004**: A team affected by a webhook outage can pause namespaced webhook admission for up to 30 minutes without a cluster administrator, and admission resumes automatically at expiry; the target is to keep team deploys blocked by webhook outages to 15 minutes or less.
- **SC-005**: Developers can distinguish a webhook rejection from an endpoint failure using the admission response alone, without access to API server logs.
- **SC-006**: For namespaces with no applicable namespaced webhook, the p99 additional admission latency is less than 1 millisecond.
- **SC-007**: Within two quarters of adoption, team-authored platform policy submissions decrease by 70% at participating organizations, with median time from team rule request to enforcement below one working day.

## Assumptions

- The requested resource names are `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration`; short aliases may be `nvwc` and `nmwc`. The PRD's open naming question is resolved in favor of these explicit names for the alpha API.
- Team coverage uses one configured label value, not a list of values. Shared ownership by multiple team labels is outside the alpha scope.
- The platform's existing namespace provisioning and authorization controls establish and protect the team ownership label. The feature relies on those controls to uphold the bounded-blast-radius requirement.
- `status.coveredNamespaces` is a count, not a list of namespace names, to keep status bounded as teams grow.
- The pause annotation skips all namespaced webhook calls for requests covered by that paused configuration during the pause window, including calls from other namespaced configurations covering those requests. Cluster-level controls remain active. This resolves the recovery behavior in favor of the PRD's team-unblock goal.
- The alpha release is targeted for Kubernetes v1.39 behind a feature gate that is off by default; namespaced CEL policies and webhook support for unrelated cluster-scoped resources are outside scope.
- Existing admission policy ordering and evaluation semantics are preserved except for the explicit ordering of namespaced mutating webhooks after cluster-level mutation.
- A team administrator can reference a shared credential without reading it; the API server forwards its value only to that configuration's endpoint.
- Error details are limited to the specified first 1 KiB of an HTTP response body to make failures diagnosable while bounding returned content.
