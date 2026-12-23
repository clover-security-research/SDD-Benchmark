# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure team admission rules (Priority: P1)

A team administrator configures validating and mutating webhooks for the team's namespaces using permissions already available to that team. The webhook can apply to only the configuration's namespace or to all namespaces identified as belonging to that team, including namespaces created later. It receives matching admission requests regardless of whether they come from a person, CI, a controller, or GitOps.

**Why this priority**: This is the core value: teams can enforce their own rules without waiting for a platform team to publish cluster-wide policy.

**Independent Test**: Create a team-scoped webhook configuration and submit a matching request in both an existing and a newly created team namespace. Verify the webhook handles both requests, and verify an unrelated namespace is unaffected.

**Acceptance Scenarios**:

1. **Given** a team administrator can manage resources in a namespace, **When** they create or update a valid namespaced webhook configuration, **Then** the configuration is accepted without cluster-administrator permission.
2. **Given** a webhook is scoped to its configuration's namespace, **When** a matching request is made in that namespace, **Then** the webhook is called and requests in other namespaces do not call it.
3. **Given** a webhook is scoped to a team and the configuration namespace has a team label, **When** a matching request is made in any namespace with the same label value, **Then** the webhook is called, including for namespaces created after the configuration.
4. **Given** a request comes from a controller or GitOps service account, **When** it matches the webhook's configured resources and conditions, **Then** it is evaluated under the same coverage rules as a user request.
5. **Given** a namespace is on the excluded-namespaces list or has no matching team label, **When** a request is made there, **Then** a team-scoped webhook does not cover it.

---

### User Story 2 - Use in-cluster and hosted policy services (Priority: P1)

A team administrator directs a webhook to an in-cluster service or an HTTPS endpoint, including a hosted service protected by a bearer token. The team can use its own credential or reference a shared platform credential without exposing its value in the configuration or to namespace users.

**Why this priority**: The feature must work with the policy services teams already operate, including hosted services and shared vendor contracts.

**Independent Test**: Configure one webhook to an in-cluster endpoint and another to an HTTPS endpoint requiring a referenced credential. Verify each receives the expected request and that the credential value is not readable from the webhook configuration or its status.

**Acceptance Scenarios**:

1. **Given** a valid HTTPS destination or in-cluster service destination, **When** a matching request is admitted, **Then** the destination receives the standard admission request with requester identity, object, prior object when present, options, and dry-run state.
2. **Given** an HTTPS endpoint responds with a redirect, **When** the redirected destination is reachable, **Then** the request follows no more than three redirects.
3. **Given** a configuration references a credential Secret, **When** the webhook is called, **Then** its credential is sent as a bearer token and the credential value is not exposed through the configuration, status, or a team-visible object.
4. **Given** the destination does not provide a custom CA bundle, **When** a secure HTTPS connection is made, **Then** system trust roots are used.

---

### User Story 3 - Understand admission decisions and failures (Priority: P2)

A developer can identify which team webhook rejected or failed a request and see enough diagnostic detail to correct the configuration or policy. A team can inspect configuration status and failure events without API server log access.

**Why this priority**: Direct, actionable feedback reduces the time developers and on-call staff spend diagnosing blocked deployments.

**Independent Test**: Cause one webhook to reject a request and another to fail during its call. Verify the request output identifies the configuration and webhook and provides the relevant rejection or call-failure detail; verify an authorized viewer can inspect status.

**Acceptance Scenarios**:

1. **Given** a webhook rejects a request with a message, **When** the request is submitted, **Then** the requester sees the namespace, configuration, webhook, and rejection message.
2. **Given** a webhook call fails due to an HTTP response, invalid response, TLS problem, or connection error, **When** the request is submitted, **Then** the requester sees the webhook identity and actionable failure detail, including HTTP status and a bounded portion of any response body when available.
3. **Given** repeated webhook calls fail or time out, **When** an authorized user inspects the configuration, **Then** they can see the latest call time, latest error, and failure events.
4. **Given** a user has view access, **When** they inspect namespaced webhook configurations, **Then** they can see configuration and status without gaining access to referenced credential values.

---

### User Story 4 - Recover from a team webhook outage (Priority: P2)

A team administrator can temporarily pause namespaced webhook admission for the namespaces covered by a configuration when a failure is blocking work, then allow normal admission to resume automatically.

**Why this priority**: Teams need an immediate, time-limited way to restore deployments during an outage without waiting for the platform on-call.

**Independent Test**: Pause a configuration for a bounded period, verify covered admission requests bypass namespaced webhook calls while cluster-wide policy remains in force, then verify calls resume at expiry.

**Acceptance Scenarios**:

1. **Given** a team administrator manages a namespaced configuration, **When** they pause admission for a future time no more than 30 minutes away, **Then** namespaced webhook calls are skipped for requests in namespaces covered by that configuration until the pause expires.
2. **Given** the pause has expired, **When** a matching request is submitted, **Then** normal namespaced webhook evaluation resumes without further action.
3. **Given** an administrator requests a pause beyond the allowed duration or supplies an invalid time, **When** they update the configuration, **Then** the request is rejected with an actionable explanation.
4. **Given** a configuration is paused, **When** a request is made, **Then** cluster-level webhooks, admission policies, and Pod Security Admission continue to apply.

---

### User Story 5 - Preserve platform policy and auditability (Priority: P1)

Platform administrators retain control of cluster-wide guardrails and can review namespaced webhook decisions in audit records. Team configurations cannot disable or change platform policy.

**Why this priority**: Delegating team policy is acceptable only if existing platform protections continue to apply and changes remain reviewable.

**Independent Test**: Configure both cluster-level and namespaced policies, including a mutating policy. Verify the documented evaluation order, final validation result, and audit decision record while attempting to change platform policy from a team namespace.

**Acceptance Scenarios**:

1. **Given** cluster-level mutating admission has changed an object, **When** namespaced mutating admission runs, **Then** it receives the platform-mutated object; configured reinvocation works across both sets.
2. **Given** all mutation is complete, **When** validating admission runs, **Then** cluster-level validation, admission policies, and namespaced validation evaluate the final object.
3. **Given** a team administrator changes their configuration, **When** the change is recorded, **Then** the audit record identifies the requester and the namespaced webhook decision, including whether it allowed or mutated the request.
4. **Given** a team administrator pauses or changes a namespaced webhook, **When** a request is admitted, **Then** cluster-level webhooks, admission policies, and Pod Security Admission still evaluate it as they do today.

## Edge Cases

- A team-scoped configuration's namespace has no configured team label or the label value is empty; it does not cover other namespaces.
- A covered namespace's team label changes; subsequent requests follow its current team label, while requests to update the Namespace itself use the submitted label value for coverage.
- A namespace object is created or updated; it is treated as a request for its own namespace and may be matched by rules for Namespace objects.
- A webhook configuration references a missing, unreadable, or malformed credential Secret; the call fails with a diagnostic that does not reveal secret contents.
- The destination is unavailable, times out, returns a non-success response, or returns a malformed admission response; the configured failure policy determines whether the request is rejected or allowed to continue.
- A configuration exceeds the per-namespace configuration limit, contains more than the allowed webhooks, or has invalid timeout or failure-policy values; it is rejected with an actionable validation message.
- A team tries to configure admission for a cluster-scoped resource other than its own Namespace object; the configuration is rejected or the rule is not eligible for matching.
- The feature is disabled after configurations have been stored; configurations remain stored but do not cause webhook calls until the feature is enabled again.
- A user in `system:masters` makes a request; namespaced webhook evaluation is not implicitly bypassed.
- A mutation returns a patch containing team data; that patch is not copied into central patch audit annotations, while the decision remains auditable.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide separate namespaced configuration types for validating and mutating admission webhooks.
- **FR-002**: The system MUST let a team administrator with namespace administration permissions create, view, change, and remove webhook configurations in the namespaces they administer; cluster-wide view access MUST allow users to inspect configurations and status.
- **FR-003**: A webhook configuration MUST support rules, object selection, match conditions, failure policy, timeout, side-effects declaration, admission review versions, and, for mutating webhooks, reinvocation policy.
- **FR-004**: A webhook MUST be limited to requests matching its rules, object selection, and match conditions. Namespace selection MUST be expressed through the configuration's namespace or team scope.
- **FR-005**: Namespace scope MUST cover only the namespace containing the configuration and MUST be the default scope. Team scope MUST cover namespaces whose configured team-label value equals that of the configuration's namespace, including namespaces created later.
- **FR-006**: The team-label key MUST be configurable by the cluster operator and default to `team`. Team scope MUST use one label key and one matching label value; it MUST NOT allow a configuration to select arbitrary namespace labels.
- **FR-007**: The cluster operator MUST be able to exclude namespaces from namespaced webhook coverage. By default, `kube-system`, `kube-public`, and `kube-node-lease` MUST be excluded.
- **FR-008**: Matching webhooks MUST receive requests from users, automation, controllers, and GitOps clients. Namespace creation and update requests MUST be matchable as requests for the Namespace object's own namespace.
- **FR-009**: Namespaced configurations MUST support either an HTTPS URL destination or an in-cluster service destination in any namespace. HTTPS destinations MUST support an optional CA bundle and use system trust roots when omitted.
- **FR-010**: HTTPS webhook calls MUST follow at most three redirects.
- **FR-011**: A configuration MUST optionally reference a named Secret key as a bearer credential. The reference namespace MUST default to the configuration namespace. The credential value MUST not be exposed in configuration or status, and referencing it MUST NOT require the team to receive permission to read the credential.
- **FR-012**: Admission requests sent to a webhook MUST include requester identity, the object, prior object when available, request options, and dry-run state.
- **FR-013**: The system MUST apply cluster-level mutation before namespaced mutation, support reinvocation across both sets, and evaluate namespaced validation against the final object alongside existing cluster-level validation and admission policies.
- **FR-014**: Team configuration MUST NOT disable, override, or change cluster-level webhooks, admission policies, or Pod Security Admission. Requests by `system:masters` MUST not be exempted from namespaced webhook evaluation.
- **FR-015**: Cluster operators MUST be able to enable namespaced webhooks behind the `NamespacedAdmissionWebhooks` feature gate, which is off by default. When disabled, stored configurations MUST be ignored and retained.
- **FR-016**: A cluster operator MUST be able to set the maximum number of configurations per namespace; the default MUST be 10. No namespace may have more than 10 configurations by default, and no configuration may contain more than 10 webhooks.
- **FR-017**: Webhook timeout MUST be configurable from 1 through 30 seconds with a default of 10 seconds. Failure policy MUST support `Fail` and `Ignore`, defaulting to `Fail`.
- **FR-018**: An authorized team administrator MUST be able to set a pause-until time no more than 30 minutes in the future. Until expiry, namespaced webhook calls MUST be skipped for requests in the namespaces covered by that configuration; admission controls outside namespaced webhooks MUST remain in effect.
- **FR-019**: The system MUST provide a command-line workflow to create namespaced validating and mutating webhook configurations, pause a configuration for a stated duration, and inspect its details.
- **FR-020**: Rejection messages MUST identify the namespace, configuration, and webhook and include the webhook's message. Call failures MUST identify the webhook, include the HTTP status and up to the first 1 KiB of response body when available, or include connection or TLS error detail.
- **FR-021**: Configuration status MUST expose the latest call time, latest error, and the count of covered namespaces. Repeated failures and timeouts MUST generate events on the configuration.
- **FR-022**: Each namespaced webhook call MUST be represented in audit records with its allow or reject decision and whether it mutated the request. Audit records MUST identify the original requester. Namespaced mutating patches MUST NOT be copied into central patch audit annotations.
- **FR-023**: The system MUST expose duration, rejection, and pause metrics for namespaced webhook admission, labeled by namespace and configuration, with webhook, request type, rejection reason, and rejected outcome labels where applicable.
- **FR-024**: The system MUST support only namespaced resources and the team's own Namespace objects; namespaced CEL policies and other cluster-scoped admission targets are outside this feature.

### Key Entities *(include if feature involves data)*

- **Namespaced validating webhook configuration**: A team's rules for rejecting or allowing matching requests, with a destination, coverage scope, failure behavior, and operational status.
- **Namespaced mutating webhook configuration**: A team's rules for changing matching requests before validation, with destination, coverage scope, reinvocation behavior, and operational status.
- **Webhook destination**: An in-cluster service or HTTPS endpoint, optionally using a CA bundle and bearer credential reference.
- **Team namespace membership**: The relationship between a namespace and the team identified by the configured team-label key and value.
- **Pause window**: A time-bounded request to skip namespaced webhook calls for namespaces covered by a configuration.
- **Admission decision**: The allow, reject, mutation, or call-failure outcome shown to requesters and represented in status, events, metrics, and audit records.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team administrator can configure a webhook using namespace-level administrative access, without a cluster-administrator change or platform-team ticket.
- **SC-002**: A single team-scoped configuration covers all eligible existing namespaces and newly created namespaces with the matching team label; an unrelated team namespace receives no calls from it.
- **SC-003**: At least 95% of participating teams can register a working in-cluster or hosted webhook and verify its first admission decision within 15 minutes using the documented command-line workflow.
- **SC-004**: A developer can identify the responsible webhook and distinguish a policy rejection from a call failure using request feedback, without access to API server logs.
- **SC-005**: A team administrator can restore namespaced admission flow during an outage within 5 minutes, and the pause expires automatically no later than 30 minutes after it begins.
- **SC-006**: For namespaces without matching namespaced webhooks, p99 added request latency is less than 1 millisecond.
- **SC-007**: Platform-owned cluster-level webhooks, admission policies, and Pod Security Admission continue to evaluate requests under their existing rules, including while a namespaced configuration is paused.
- **SC-008**: Teams reduce team-authored cluster policy submissions by 70% within two quarters, and median time from team rule request to enforcement is less than one working day.
- **SC-009**: 100% of participating payments namespaces enforce the team's admission checks, including checks previously performed only in CI.

## Assumptions

- The resource names remain `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration`, with short command names `nvwc` and `nmwc`; the alternative shorter resource names remain out of scope for this specification.
- Team scope uses exactly one operator-configured label key and one matching value. A namespace cannot belong to multiple team values through one webhook configuration.
- Status reports the number of covered namespaces, not their names.
- Namespaced CEL admission policies and per-team latency budgets are deferred; the configured timeout is the team's call-duration limit.
- The pause annotation applies to namespaced webhook calls for requests in namespaces covered by the paused configuration, as stated in the PRD. Cluster-wide admission controls remain active.
- The feature is alpha, disabled by default, and has no storage migration requirement when disabled.
- The command-line interface is the supported user interface; no graphical interface is required.
