# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: Detached checkout

**Created**: 2026-12-09

**Status**: Draft

**Input**: PRD for team-managed validating and mutating admission webhooks.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce team rules across namespaces (Priority: P1)

A team admin registers one validating webhook for the team's workloads and sees it apply to newly provisioned team namespaces.

**Why this priority**: Teams can enforce their own rules without waiting for a platform policy release.

**Independent Test**: Register a team webhook and submit matching workload requests in existing, newly provisioned, unrelated, and excluded namespaces.

**Acceptance Scenarios**:

1. **Given** an authorized team admin and two namespaces with the same trusted team assignment, **When** the admin registers a Team-scoped webhook in one namespace, **Then** matching requests in both namespaces are evaluated.
2. **Given** an authorized Namespace creation with that team assignment, **When** the request matches the webhook's Namespace CREATE rule, **Then** the webhook evaluates the creation itself.
3. **Given** an unrelated or excluded namespace, **When** a workload matches the webhook's resource rules, **Then** the webhook receives no call.

---

### User Story 2 - Apply team defaults (Priority: P1)

A team admin registers a mutating webhook that injects a sidecar and supplies resource defaults. The team can also add approved business labels to its Namespace objects.

**Why this priority**: Teams can automate defaults while platform policy continues to govern the outcome.

**Independent Test**: Submit a workload and a covered Namespace update with both platform and team policy enabled.

**Acceptance Scenarios**:

1. **Given** platform mutation and a matching team mutator, **When** a workload is submitted, **Then** the team mutator sees the platform defaults and all validators see the final object.
2. **Given** a Namespace update from GitOps, **When** a team mutator adds an approved cost-center label, **Then** the label can be persisted if platform policy permits it. Changes by team mutators to protected labels or ownership are rejected.

---

### User Story 3 - Use a hosted policy service (Priority: P2)

A team admin configures an HTTPS policy endpoint using a team credential or a platform credential delegated for that endpoint.

**Why this priority**: Teams can use existing hosted policy services and shared subscriptions.

**Independent Test**: Compare a successful authorized request with requests using an unapproved destination, credential binding, or cross-origin redirect.

**Acceptance Scenarios**:

1. **Given** a platform grant binding a shared credential to the team and the verified destination, **When** a matching request reaches that destination, **Then** the endpoint receives the configured bearer authentication.
2. **Given** a destination or credential reference outside the applicable grant, **When** the webhook is configured or called, **Then** the unauthorized call is prevented and the team sees a safe diagnostic.

---

### User Story 4 - Diagnose and recover from a webhook outage (Priority: P2)

A developer can identify a failing webhook from the admission response. The authorized on-call can pause their configuration and retry the deployment.

**Why this priority**: Teams can recover from their own webhook outages without platform intervention.

**Independent Test**: Trigger a denial and a timeout, pause the failing configuration, and verify recovery and automatic resumption.

**Acceptance Scenarios**:

1. **Given** an explicit denial or a failed call under Fail policy, **When** the developer submits a matching request, **Then** the response identifies the configuration and webhook and reports a safe denial reason or failure category.
2. **Given** a team configuration is timing out, **When** an authorized admin pauses it for 15 minutes, **Then** its calls are skipped until expiry while other policy continues to apply.
3. **Given** a paused configuration and audit access, **When** a reviewer inspects admission records, **Then** call outcomes identify the responsible webhook and preserve the identity of the original requester.

### Edge Cases

- Missing or empty team labels yield no Team coverage. Namespace scope still works in an eligible home namespace.
- Exclusion applies to both the configuration's home namespace and the request namespace. A change to trusted ownership takes effect when the new assignment becomes effective. An ownership transition cannot expose the old team's request data to the new team.
- Expired pauses resume automatically. Invalid timestamps and pauses more than 30 minutes ahead are rejected.
- Missing or revoked credentials, denied destinations, excessive redirects, invalid responses, and timeouts follow the configured failure policy for calls. An explicit webhook denial still denies the request.
- Authorized operators can manage webhook configurations during an outage. Team webhook matching excludes both configuration kinds, including their status.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The alpha API MUST expose namespaced `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration` resources in `admissionregistration.k8s.io/v1alpha1`. Namespaced admin receives create, update, patch, and delete permissions through the existing aggregate role. Namespaced view receives get, list, and watch including status. An on-call user needs configuration patch permission to pause.
- **FR-002**: Entries MUST support name, client configuration, rules, object selector, match conditions, failure policy, timeout, side effects, AdmissionReview versions, scope, and mutating reinvocation policy. Reject namespace selectors, more than 10 entries in a configuration, and creation above the configured combined namespace quota. Default the quota to 10, timeout to 10 seconds within 1–30 seconds, and failure policy to Fail. Ignore allows admission to proceed past call failures subject to remaining policy.
- **FR-003**: Scope MUST default to Namespace and cover only the home namespace. Team scope MUST cover eligible namespaces with the same nonempty trusted team assignment as the home namespace. Operators choose the assignment label key, default `team`, and exclusions, default `kube-system,kube-public,kube-node-lease`. Assignment changes require platform-authorized identity and policy enforcement independent of team webhooks.
- **FR-004**: Covered requests MUST match rules, object selector, and match conditions, regardless of requester identity. Coverage includes eligible Namespace CREATE and UPDATE and excludes other cluster-scoped requests. Namespace creation uses the authorized proposed assignment. Updates that change ownership are reserved for platform policy. Team webhooks MUST preserve platform-controlled Namespace fields, including Pod Security labels and team assignment.
- **FR-005**: Each entry MUST accept exactly one HTTPS URL or Service reference with namespace, name, optional path, and optional port. Destinations in another namespace or outside the cluster are supported when authorized. Destination authorization MUST apply to resolved destinations and every hop. Verify TLS using the supplied CA bundle or system roots. Support up to three HTTPS redirects within the same authorized origin.
- **FR-006**: An optional Secret reference MUST select namespace, name, and key, defaulting namespace to the configuration namespace. Use requires explicit permission to use the credential for the verified destination. Platform owners can delegate shared credentials by team and destination. Credential revocation MUST take effect before another use after revocation is effective. Credentials MUST be kept out of team-visible configuration status, diagnostics, and audit records.
- **FR-007**: Eligible endpoints MUST receive a standard `admission.k8s.io/v1` AdmissionReview, including requester, current and old objects, options, and dry-run indication as applicable. Existing dry-run and side-effect constraints apply. Delivery authorizes disclosure of matching request data only within the granted team scope. Webhook responses confer no Kubernetes API credentials.
- **FR-008**: Initial cluster mutating webhooks and mutating admission policies MUST precede team mutation, with normal IfNeeded reinvocation semantics. Team mutation order MUST be deterministic by configuration name, then namespace on name ties, then entry order. Validating webhooks and validating admission policies MUST see the final object. Platform admission controls, including Pod Security Admission, MUST retain enforcement and the ability to deny.
- **FR-009**: Authorized admins MUST be able to set `admission.k8s.io/paused-until` to an RFC3339 deadline up to 30 minutes ahead, including through `kubectl admission pause -n <namespace> <config> --for=15m`. The pause affects entries of that configuration across their covered namespaces. Expiry or clearing the annotation restores eligibility. CLI creation and inspection MUST support `nvwc` and `nmwc`, and describe MUST show scope and available status.
- **FR-010**: Rejections MUST identify `<namespace>/<config>/<webhook>` and report a safe denial message. Call failures MUST identify the webhook and a safe failure category, distinguishing HTTP status, malformed response, timeout, TLS, connection, and authorization failures as applicable. Team-visible output MUST omit raw transport errors and upstream failure response bodies.
- **FR-011**: Configurations MUST expose a distinct covered-namespace count, last completed call time, and most recent call error using the same safe diagnostic rules. A successful call clears the call error. Repeated failures MUST surface `WebhookCallFailed` or `WebhookTimeout` events. Operators MUST be able to observe admission duration by namespace, configuration, webhook, type, and rejection outcome, rejection count by namespace, configuration and reason, and pause state by namespace and configuration.
- **FR-012**: Each call MUST record an audit summary identifying its namespace, configuration, and webhook, including allow and mutation outcomes when known. Audit records MUST keep the original requester identity and omit team patch bodies from webhook patch annotations.
- **FR-013**: The `NamespacedAdmissionWebhooks` feature gate MUST default off. Enabling it adds team admission to the default chain. Disabling it stops team calls and retains stored alpha records for re-enablement without a storage migration.

### Key Entities *(include if feature involves data)*

- **Webhook configuration** — Namespaced resource containing ordered validating or mutating entries, pause deadline, and operational status.
- **Team assignment** — Platform-controlled Namespace membership used to determine eligible requests.
- **Destination and credential authorization** — Permission to deliver matching request data and, where configured, use a specific credential at a verified endpoint.
- **Admission outcome** — Allow, deny, mutation, or call failure associated with the requester and webhook.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Halvard reduces team-authored cluster policies by at least 70% within two quarters and brings median time from rule submission to enforcement below one working day.
- **SC-002**: Quillon enforces the selected PCI rules at admission in 100% of payments namespaces, including newly provisioned namespaces.
- **SC-003**: Parallax restores deployments blocked solely by a team webhook outage within 15 minutes of detection, measured in recovery drills and eligible incidents.
- **SC-004**: At matched workload and request mix, the 99th-percentile admission latency increases by less than 1 ms for namespaces with no applicable team webhooks.
- **SC-005**: In acceptance testing, all unrelated and excluded namespace requests produce zero team webhook calls, and all platform denials remain enforced during a team pause.

## Assumptions

- Alpha targets v1.39. The longer resource names and short names are selected for alpha. Each namespace has one team assignment, status reports counts, and per-call timeouts are the alpha latency control. Shared membership, namespaced CEL policies, per-team budgets, and a GUI are outside alpha scope.
- The namespace provisioning workflow supplies trusted ownership on creation. The platform defines protected Namespace fields and authorizes reachable webhook destinations and shared credential use.
- Platform authority takes precedence where the PRD's recovery, sharing, or mutation goals conflict with tenant isolation. Team pauses are configuration-specific. Platform outages require platform recovery. Credential delegation and redirects are destination-bound. Namespace mutation is limited to operator-approved fields.
- Team-visible diagnostics use safe messages and failure categories. Status counts the union of currently covered namespaces across entries, independent of pause state. A valid admission denial updates call time but is not a call error.
- Namespace ownership transitions use a platform-controlled path. Configuration resources are exempt from team webhook calls so recovery remains available.
