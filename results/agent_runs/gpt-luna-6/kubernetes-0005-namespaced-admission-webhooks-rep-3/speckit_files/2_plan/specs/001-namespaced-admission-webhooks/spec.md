# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements document for Namespaced Admission Webhooks.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team-Owned Guardrails (Priority: P1)

A team administrator configures validating and mutating webhooks for the namespaces they administer. The webhooks evaluate matching changes made by developers, automation, and controllers, allowing the team to enforce its own rules without a platform-team ticket.

**Why this priority**: Self-service enforcement is the central user need and removes the policy review queue.

**Independent Test**: An administrator with access to a team namespace can create a webhook configuration, make a matching change that the webhook allows, then make one it rejects. Both outcomes apply to requests from a user and an automated account.

**Acceptance Scenarios**:

1. **Given** an administrator has permission to manage a namespace, **When** they create or update a webhook configuration there, **Then** they can manage it without cluster-administrator permission.
2. **Given** a request in a covered namespace matches a webhook's declared resources and conditions, **When** any user or automated identity makes that request, **Then** the webhook's decision is applied.
3. **Given** a namespace has reached its configured limit of webhook configurations or a configuration has reached its webhook limit, **When** an administrator attempts to exceed that limit, **Then** the change is rejected with an actionable explanation.

---

### User Story 2 - One Configuration Across a Team (Priority: P1)

A team administrator configures a webhook once to cover all namespaces with the team's ownership label. The same configuration continues to cover new namespaces assigned to that team.

**Why this priority**: Teams commonly operate many namespaces and need consistent guardrails without maintaining copies.

**Independent Test**: Configure team scope for one namespace, then make matching requests in another namespace with the same team label, including a namespace created after the configuration. Verify all are covered and a namespace with a different label is not.

**Acceptance Scenarios**:

1. **Given** a webhook configuration uses namespace scope, **When** matching requests occur in its own namespace, **Then** those requests are covered and requests in other namespaces are not.
2. **Given** a webhook configuration uses team scope, **When** a matching request occurs in any namespace with the same configured team-label value, **Then** that request is covered.
3. **Given** a new namespace is created with the same team-label value, **When** its first matching request is made, **Then** the team's webhook configuration covers it.
4. **Given** a request is in a configured excluded system namespace, **When** a matching request is made, **Then** namespaced webhooks are not called.

---

### User Story 3 - Platform and Team Policies Work Together (Priority: P1)

A platform team keeps its cluster-wide guardrails in place while teams add their own rules. Team webhooks receive the object after platform mutations, and platform and team validation policies continue to evaluate requests.

**Why this priority**: Delegation must not weaken existing cluster-wide protections or allow team rules to bypass platform decisions.

**Independent Test**: Apply an object that is changed by a platform mutator and then a team mutator, and verify validators see the final object. Verify that a team configuration cannot disable or change a platform policy decision.

**Acceptance Scenarios**:

1. **Given** platform-level mutation changes an object, **When** a team mutating webhook runs, **Then** it receives and may further change the platform-mutated object.
2. **Given** a request is subject to platform-level validation and team-level validation, **When** the request is evaluated, **Then** both continue to apply to the final object.
3. **Given** a team webhook configuration is created, **When** platform-level policies are evaluated, **Then** the team configuration cannot disable or alter their decisions.

---

### User Story 4 - Use Hosted Policy Services Safely (Priority: P2)

A team connects its configuration to an in-cluster policy service or an external HTTPS service. When a service needs a bearer credential, the team can reference a shared credential without exposing its value through the configuration or status.

**Why this priority**: Teams already operate external policy engines and hosted services, and need to use them without copying credentials into team-visible configuration.

**Independent Test**: Configure both an in-cluster destination and an external HTTPS destination; configure a credential reference for the external service and verify the service receives it while the credential value is not shown to team users.

**Acceptance Scenarios**:

1. **Given** a valid in-cluster service or HTTPS endpoint is configured, **When** a matching request is evaluated, **Then** the endpoint receives the standard admission request context, including the requester, current object, prior object when present, options, and dry-run state.
2. **Given** a bearer credential is referenced from a secret, **When** the webhook is called, **Then** the endpoint receives the credential and the credential value is not exposed in configuration, status, or team-visible output.
3. **Given** an HTTPS endpoint redirects to a regional endpoint, **When** it redirects up to three times, **Then** the request can reach the redirected endpoint.
4. **Given** a configured endpoint fails TLS verification or cannot be reached, **When** a matching request is evaluated, **Then** the configured failure behavior is applied.

---

### User Story 5 - Diagnose and Recover from Webhook Failures (Priority: P2)

A developer can identify which team webhook rejected or failed a request. A team administrator can temporarily pause namespaced webhook admission for covered namespaces to restore deployments during an outage.

**Why this priority**: Clear errors reduce dependence on platform operators, and a time-limited recovery action bounds disruption during outages.

**Independent Test**: Cause a webhook to reject and then to return an error, verify the requester sees the configuration and webhook identity with useful details, then pause the configuration and verify calls are skipped only for the permitted interval.

**Acceptance Scenarios**:

1. **Given** a webhook rejects a request, **When** the requester receives the rejection, **Then** the message identifies the namespace, configuration, and webhook and includes the webhook's reason.
2. **Given** the webhook call fails, **When** the requester receives the error, **Then** it identifies the webhook and includes the HTTP status and up to 1 KiB of response body, or the relevant connection or TLS error.
3. **Given** an authorized administrator pauses a configuration for a permitted duration, **When** requests in the configuration's covered namespaces are evaluated during that interval, **Then** namespaced webhook admission calls are skipped for those requests and resume automatically when the pause expires.
4. **Given** an administrator requests a pause longer than 30 minutes or an invalid end time, **When** the pause is submitted, **Then** it is rejected with the allowed duration and time format explained.

## Edge Cases

- A namespace has no team label, or its team-label value changes. Team-scoped coverage applies only where the configured label has a matching non-empty value; after a label change, coverage follows the namespace's current value.
- A namespace is both covered by its own namespace-scoped configuration and by one or more team-scoped configurations. All matching, unpaused configurations are evaluated in configuration-name order.
- A webhook times out or returns a non-success response. The configured failure behavior determines whether the request is rejected or allowed, and the requester receives actionable failure details.
- A webhook response is malformed or uses an unsupported review version. The request is treated as a webhook call failure and follows the configured failure behavior.
- The referenced credential or key does not exist or cannot be read. The webhook call fails with an actionable error, and no credential value is exposed.
- A request creates or updates a Namespace object. Its own namespace name and the team label on the request object determine coverage for that request.
- A configuration is paused while a request is in progress. The pause applies to calls that begin while the pause is active; it does not change the result of an already completed call.
- The feature is disabled after configurations have been created. The configurations remain stored but are not used until the feature is enabled again.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST be disabled by default and MUST be available only when the cluster operator enables it.
- **FR-002**: An administrator with namespace-level administrative rights MUST be able to create, change, and remove validating and mutating webhook configurations for that namespace without cluster-administrator permission. Users with view access MUST be able to inspect configurations and their status.
- **FR-003**: The system MUST allow no more than 10 webhook configurations per namespace and no more than 10 webhook definitions in each configuration.
- **FR-004**: Each webhook MUST support namespace scope, covering only its configuration's namespace, or team scope, covering namespaces with the same configured team-label value as its configuration's namespace.
- **FR-005**: The team-label key MUST default to `team` and MUST be configurable by the cluster operator. Team scope MUST use one exact label key and value; it MUST NOT support a list of team values.
- **FR-006**: Namespaced webhooks MUST NOT cover the default excluded namespaces `kube-system`, `kube-public`, and `kube-node-lease`. The cluster operator MUST be able to configure the excluded namespace list.
- **FR-007**: A webhook MUST be selectable by its declared resource rules, object selectors, and match conditions. Namespace selector-based coverage MUST NOT be accepted; coverage MUST be determined by namespace or team scope.
- **FR-008**: Matching webhooks MUST apply to matching requests from people, service accounts, controllers, and deployment automation. Requests to create or update a covered Namespace object MUST be eligible for matching by namespace resource rules.
- **FR-009**: A webhook MUST be configurable to call either a service endpoint or an HTTPS endpoint. HTTPS destinations MUST support a provided certificate authority bundle or system trust roots when no bundle is provided. External destinations MUST be able to use up to three redirects.
- **FR-010**: A webhook MUST support an optional reference to a credential secret and key. The credential namespace MUST default to the configuration namespace, and the reference MAY name a secret in another namespace. When configured, the system MUST send the value as a bearer credential, MUST NOT expose its value in team-visible configuration or status, and MUST NOT require the team to have permission to read that secret.
- **FR-011**: The webhook MUST receive a standard admission request with requester identity, object, prior object when present, request options, and dry-run state.
- **FR-012**: Webhooks MUST support a timeout from 1 to 30 seconds, defaulting to 10 seconds, and a failure choice of fail or ignore, defaulting to fail.
- **FR-013**: Mutating team webhooks MUST run after cluster-level mutating webhooks and mutating admission policies. They MUST support reinvocation when further changes require another mutation pass.
- **FR-014**: Validating team webhooks MUST evaluate the final object. Cluster-level webhooks, validating admission policies, and pod security enforcement MUST continue to apply as they do without this feature. Team configurations MUST NOT change or disable those decisions, and requests from cluster administrators MUST NOT be exempted.
- **FR-015**: An authorized team administrator MUST be able to pause namespaced webhook admission for the namespaces covered by a configuration until a specified time no more than 30 minutes ahead. Admission MUST resume automatically at that time.
- **FR-016**: A rejection message MUST identify the namespace, configuration, and webhook and include the webhook's rejection message. A failed call MUST identify the webhook and provide the HTTP status and first 1 KiB of response body, or the relevant connection or TLS error.
- **FR-017**: Configuration status MUST report the count of covered namespaces, the last call time, and the latest error. Repeated failures MUST be visible to namespace users and MUST produce an event associated with the configuration.
- **FR-018**: Each webhook call MUST be represented in the audit record with its allow or reject outcome and whether it mutated the object. The audit record MUST retain the requesting user's identity and MUST NOT include the mutation patch contents.
- **FR-019**: Users MUST be able to create and inspect configurations and pause admission using kubectl. Short names `nvwc` and `nmwc` MUST be available for the validating and mutating configuration kinds, respectively.

### Key Entities *(include if feature involves data)*

- **Webhook configuration**: A namespaced set of validating or mutating webhook definitions, with namespace or team coverage, ownership permissions, operational status, and an optional temporary pause.
- **Webhook definition**: A rule set that selects requests, identifies a policy service, defines failure and timeout behavior, and may reference a bearer credential.
- **Namespace and team label**: A namespace is the boundary for namespace-scoped coverage; a configured label key and value define team-scoped coverage.
- **Credential secret**: A secret value and key referenced by a configuration and forwarded to the policy service without being exposed to team users.
- **Admission request and decision**: A requested change with requester and object context, evaluated by applicable platform and team rules and recorded as allowed, rejected, or mutated.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team administrator can register, update, and remove a team webhook using existing namespace-level administrative rights, without a cluster-administrator ticket.
- **SC-002**: One team-scoped configuration covers all matching existing namespaces and the first matching request to each newly created namespace with the same team label.
- **SC-003**: In acceptance scenarios, 100% of matching requests—including requests from automation—are evaluated, while requests in non-matching and excluded namespaces are not evaluated by that configuration.
- **SC-004**: In acceptance scenarios, enabling team webhooks does not change any cluster-level webhook, admission policy, or pod security decision.
- **SC-005**: For every rejected request and every call failure that blocks a request, the requester can identify the responsible webhook and the reason or failure detail without consulting API server logs. Failures configured to be ignored remain visible in the configuration's status.
- **SC-006**: An authorized administrator can restore namespaced admission for covered requests within 30 minutes of pausing, without platform-team intervention.
- **SC-007**: For namespaces with no applicable namespaced webhooks, the p99 added admission latency is less than 1 millisecond.
- **SC-008**: Within two quarters of adoption, team-authored cluster policy submissions at the design-partner platform are reduced by 70%, and median time from team policy request to enforcement is under one working day.
- **SC-009**: All namespaces in the design-partner payments team are covered by admission enforcement for its PCI rules.

## Assumptions

- The alpha release uses the full names `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration`; the `nvwc` and `nmwc` short names are provided for command-line use.
- Configuration status reports the number of covered namespaces, not their names.
- Team scope is based on one configurable label key and one exact value. A namespace cannot belong to multiple teams for coverage in this release.
- The default team-label key is `team`. The default excluded namespace list is `kube-system`, `kube-public`, and `kube-node-lease`.
- The namespaced feature provides HTTPS endpoints only; HTTP endpoints are not supported.
- Pausing a configuration temporarily skips namespaced webhook admission for requests in that configuration's covered namespaces, as described in the PRD. The pause is limited to 30 minutes and then expires automatically.
- The feature covers namespaced resources and create or update requests for the namespace objects themselves. Other cluster-scoped resources, namespaced CEL policies, and a user interface are outside this release.
- The per-webhook timeout is the latency control for this release; separate per-team latency budgets are not required.
- If the feature is disabled, stored configurations remain but are ignored. The alpha release does not require a storage migration.
- Existing platform policies remain authoritative and continue to apply independently of team configurations.
