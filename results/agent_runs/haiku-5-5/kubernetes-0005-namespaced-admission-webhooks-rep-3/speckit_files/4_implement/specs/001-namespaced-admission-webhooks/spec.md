# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks` (directory name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team covers all of its namespaces with one guardrail (Priority: P1)

A team admin registers a validating webhook once, in one of the team's namespaces, and it applies to every namespace that belongs to the team, including namespaces created after the webhook was registered. The team's rules (for example, "our Pods must use our registry") then apply to every request in those namespaces, whoever makes the request: developers, CI service accounts, controllers and GitOps tools.

**Why this priority**: This is the core value of the feature. Without it, teams stay in the platform team's policy review queue and the feature delivers nothing else.

**Independent Test**: As a team admin, create one namespaced validating webhook in a team namespace with `Team` scope. Create a second namespace carrying the same team label and then a Pod that violates the rule in that second namespace. The Pod is rejected, the rejection names the team webhook, and the webhook is called only for requests in namespaces of that team.

**Acceptance Scenarios**:

1. **Given** a team admin has a namespace `payments-prod` with team label `payments`, **When** they create a namespaced validating webhook with `Team` scope in `payments-prod`, **Then** requests in every namespace labelled `team=payments` that match the webhook's rules are sent to that webhook.
2. **Given** the webhook above is in place, **When** a new namespace labelled `team=payments` is created and a non-compliant Pod is applied to it, **Then** the Pod is rejected by the team webhook without the team editing the webhook configuration.
3. **Given** a webhook with `Namespace` scope in `payments-prod`, **When** a request is made in `payments-staging`, **Then** the webhook is not called.
4. **Given** a team admin is the only person with write access to the webhook configuration, **When** a developer with edit access in the team's namespaces creates a matching Pod, **Then** the webhook is still called, because coverage applies regardless of who makes the request.

---

### User Story 2 - Developer understands why a request was rejected or failed (Priority: P1)

A developer whose apply is rejected by a team webhook, or whose request fails because the webhook call itself failed, can see from the normal command output which webhook was involved and why, without asking the platform team for API server logs.

**Why this priority**: Without actionable errors, every rejection becomes a support ticket and the feature shifts the review queue rather than removing it.

**Independent Test**: Point a namespaced webhook at an endpoint that returns a rejection, then at one that returns HTTP 401, then at one that cannot be reached. Each failure is visible to the developer with the information described below, and the team admin can read the same information from the webhook's status.

**Acceptance Scenarios**:

1. **Given** a team webhook named `pods` in config `payments-guardrails` in namespace `payments-prod` rejects a request with message "image must come from registry.payments.example", **When** the developer applies the Pod, **Then** the error shows `payments-prod/payments-guardrails/pods` followed by that message.
2. **Given** the team webhook endpoint returns HTTP 401 with the body `token expired`, **When** the developer applies a matching Pod, **Then** the error includes the status 401 and the response body text (up to the first 1 KiB), so the developer can tell that an expired credential is the cause.
3. **Given** the team webhook endpoint cannot be reached or its TLS certificate is invalid, **When** the developer applies a matching Pod, **Then** the error includes the dial or TLS error text.
4. **Given** the webhook has failed repeatedly, **When** the team admin reads the webhook configuration status, **Then** they see the time of the last call and the same error text the developer saw.

---

### User Story 3 - Platform guardrails keep working exactly as before (Priority: P1)

A platform team's cluster-wide policies (cluster-level webhooks, validating and mutating admission policies, and Pod Security admission) continue to apply to every namespace with the same decisions as today, regardless of what any team configures. A team's namespaced webhook cannot turn them off, cannot change their decisions, and cannot make the platform's policies see a different object.

**Why this priority**: Platform teams will not adopt a feature that weakens their guardrails. This is the condition for the feature being shipped at all.

**Independent Test**: Run the existing admission test suite with the feature gate on and no namespaced configurations, then with team configurations present. Decisions from platform policies are identical in both runs. Add a team webhook that allows everything and confirm that a platform policy still rejects the same request.

**Acceptance Scenarios**:

1. **Given** a cluster-level validating webhook rejects Pods without a cost-center label, **When** a team webhook allows the same Pod, **Then** the Pod is still rejected.
2. **Given** a Pod Security admission level of `restricted` on a namespace, **When** a team mutating webhook adds a privileged setting, **Then** the Pod is still rejected by Pod Security admission.
3. **Given** a request from a user in the `system:masters` group, **When** it matches a team webhook, **Then** the team webhook is called, as it would be for cluster-level webhooks.

---

### User Story 4 - Team defaults are applied after platform defaults (Priority: P2)

A team registers a mutating webhook that injects its egress sidecar and sets its default resource requests. The team's changes are applied after the platform's mutating policies and webhooks have run, so the team's defaults are not overwritten by the platform's output. A later mutation by the platform can still trigger a second call to the team's webhook when the team's configuration asks for that.

**Why this priority**: Mutation order decides which defaults win. It matters for correctness but a team can still get value from validating-only coverage.

**Independent Test**: Configure a platform mutating policy that sets a memory request of 256Mi, and a team mutating webhook that sets 512Mi. A Pod created in the team's namespace has 512Mi. With `reinvocationPolicy: IfNeeded` on the team webhook and a later platform mutation that changes the Pod, the team webhook is called again.

**Acceptance Scenarios**:

1. **Given** a platform mutating policy sets a label `cost-center=platform` and a team mutating webhook sets `cost-center=payments`, **When** a Pod is created in a team namespace, **Then** the stored Pod has `cost-center=payments`.
2. **Given** a team mutating webhook has `reinvocationPolicy: IfNeeded`, **When** a later mutating step in the platform chain changes the object, **Then** the team webhook is called again for that request.
3. **Given** a team mutating webhook returns a patch, **When** the request completes, **Then** the patch content is not recorded in the audit log (only the call outcome is).

---

### User Story 5 - Team uses a hosted policy service with a shared credential (Priority: P2)

A team calls a hosted policy service over HTTPS with a bearer token. The platform team publishes the shared vendor credential once, and teams refer to it without ever seeing its value. The hosted service may answer with a redirect to a regional endpoint, and the webhook still works.

**Why this priority**: Three design partners depend on hosted engines, and shared credentials avoid one vendor contract per team. It is a P2 because in-cluster services already satisfy the first two stories.

**Independent Test**: Publish a credential Secret in the platform namespace. Create a team webhook referring to an HTTPS URL and to that Secret. Requests are sent to the URL with the bearer token. The team admin cannot read the token value through any object they can access. Rotating the Secret takes effect within 5 minutes.

**Acceptance Scenarios**:

1. **Given** a published credential Secret in `platform-policy` with key `token`, **When** a team webhook refers to it and to `https://policy.vendor.example/v1/admit`, **Then** each call carries `Authorization: Bearer <value>`.
2. **Given** a team admin, **When** they read the webhook configuration, its status, its events or any other object they can access, **Then** the credential value does not appear.
3. **Given** the hosted service redirects the call to a regional endpoint on the same host, **When** the call is made, **Then** the redirect is followed (up to 3 redirects) and the call succeeds.
4. **Given** the Secret the webhook refers to does not exist or does not contain the named key, **When** a matching request is made, **Then** the call fails with an error naming the missing Secret or key, and the webhook's failure policy decides the outcome.

---

### User Story 6 - Team unblocks its own deploys during a webhook outage (Priority: P2)

When a webhook covering the team's namespaces is timing out and blocking deploys, a team admin or on-call engineer can temporarily pause the team's namespaced webhook for the namespaces it covers, without waiting for the platform on-call. The pause is time-limited and visible.

**Why this priority**: Parallax Games had repeated hour-long outages. Self-service recovery is the main operational benefit, but it has a security trade-off, so it is scoped and time-limited.

**Independent Test**: Make a team webhook time out. Without a pause, a matching Pod is blocked. The team admin sets a pause of 15 minutes on that config. The Pod is admitted, the pause is visible on the config and in metrics, and after 15 minutes the webhook is called again.

**Acceptance Scenarios**:

1. **Given** a namespaced webhook that times out, **When** a team admin pauses its config for 15 minutes, **Then** matching requests in the namespaces that config covers are admitted without calling that config's webhooks until the pause expires.
2. **Given** a pause is requested with a time more than 30 minutes ahead, **When** it is submitted, **Then** it is rejected with a message stating the maximum allowed time.
3. **Given** a pause is active, **When** the platform's cluster-level webhooks and admission policies run, **Then** they still run for the paused requests.
4. **Given** a pause is set, **When** the time expires, **Then** the webhook is called again for new requests with no further action by the team.

---

### User Story 7 - Security and compliance can see what changed and what was called (Priority: P3)

A security or compliance reviewer can see from the API server audit log who created or changed a namespaced webhook configuration, and for each namespaced webhook call, whether it allowed or mutated the request. The contents of team webhook responses are not copied into the central audit trail.

**Why this priority**: Required for compliance, but the feature works without it and it does not block team adoption.

**Independent Test**: Create, change and delete a namespaced configuration and make a few calls. The audit log shows each configuration change with its requester. Each call has one audit annotation with the call outcome and no patch content.

**Acceptance Scenarios**:

1. **Given** a team admin creates a namespaced webhook configuration, **When** a reviewer searches the audit log, **Then** the change is recorded with the team admin as the requester.
2. **Given** a namespaced webhook call allowed a request, **When** the audit event is read, **Then** it has one annotation for that namespace, configuration and webhook with `allowed` set and `mutated` set to whether the webhook changed the object.

---

### Edge Cases

- A `Team`-scoped config is created in a namespace that has no team label. It covers only its own namespace.
- A namespace's team label is changed so that it moves between teams. Coverage follows the new label on the next request. Namespace objects are cluster-scoped, so this requires the cluster-level permission to update Namespaces, not a team namespace role.
- A namespace in the excluded list (default `kube-system`, `kube-public`, `kube-node-lease`) is labelled with a matching team value. It is never covered.
- A team webhook's service runs in a namespace it covers, with `failurePolicy: Fail`, so the webhook's own Pods cannot be created. The team recovers by pausing the config or by changing the failure policy, and the pause must be usable for this case.
- A pause is set with a time in the past, or with a time that is not valid RFC 3339. The write is rejected with the reason.
- A pause is set again immediately after expiry. Each pause is accepted on its own 30-minute cap and each is recorded in audit and metrics.
- The number of namespaced configs or webhooks in a namespace exceeds the limit (default 10 configs per namespace, 10 webhooks per config). The write is rejected and the message states the limit and the current count.
- A webhook response is malformed (not a valid AdmissionReview, wrong API version, or missing required fields). The call is treated as a call failure, and the error includes the first 1 KiB of the response body.
- A webhook call takes longer than its `timeoutSeconds`. It is treated as a timeout and the failure policy decides the outcome.
- The hosted service redirects to a different host while a credential is attached. The credential is not sent to that host and the call fails with a message telling the team to configure the regional endpoint directly.
- The redirect chain exceeds 3 hops or loops. The call fails with a message naming the redirect limit.
- A redirect points to a non-HTTPS URL. The call fails.
- A credential Secret is rotated. The new value is used within 5 minutes; calls in that window may use the old value.
- A credential Secret exists but is not shared with the team's namespace (see Assumptions). The config is rejected at write time, or, if the Secret was unshared later, calls fail with a message naming the Secret.
- The feature gate is switched off after configurations exist. Stored configurations remain but no calls are made, and re-enabling the gate restores them.
- A config is deleted while a call is in flight. The in-flight call completes; later requests are not covered by it.
- A Namespace is deleted while a `Team`-scoped config elsewhere still matches its label. Its requests no longer occur, and the count of covered namespaces in status decreases.

## Requirements *(mandatory)*

### Functional Requirements

**Configuration API**

- **FR-001**: The system MUST provide two namespaced configuration kinds, one for validating webhooks and one for mutating webhooks, in the existing admission registration API group at the alpha version. Each entry in their webhook list MUST accept the same fields as the existing cluster-level webhook kinds, plus a coverage scope and a credential reference. A coverage selector by namespace labels MUST NOT be accepted; coverage is set only by the scope.
- **FR-002**: A webhook's callback target MUST be specified either as an HTTPS URL or as an in-cluster service reference (namespace, name, path, port). A service reference MAY name any namespace. A CA bundle is optional; when omitted, the system's trusted roots are used.
- **FR-003**: The timeout MUST be between 1 and 30 seconds, default 10. The failure policy MUST be `Fail` (default) or `Ignore`. A namespace MUST hold at most 10 namespaced configurations by default, and a configuration MUST hold at most 10 webhooks. Writes that exceed these limits MUST be rejected with a message stating the limit and the current count.
- **FR-004**: Configuration writes that are invalid (unknown field, malformed URL, timeout outside range, unsupported scope, both or neither callback target) MUST be rejected with a message that names the field and the reason.

**Coverage**

- **FR-005**: The scope MUST be `Namespace` (default) or `Team`. With `Namespace`, the webhook covers requests in the configuration's own namespace. With `Team`, the webhook covers requests in its own namespace and in every namespace whose team label has the same value as the configuration's own namespace, including namespaces created after the configuration was written.
- **FR-006**: The team label key MUST be configurable by the cluster operator, with `team` as the default. A `Team`-scoped configuration in a namespace with no team label covers only its own namespace.
- **FR-007**: A namespaced webhook MUST be called for every request in a covered namespace that matches its rules, object selector and match conditions, whoever makes the request (users, CI service accounts, controllers and GitOps tools).
- **FR-008**: A create or update of a covered Namespace object MUST count as a request in that namespace, so rules can match the `namespaces` resource.
- **FR-009**: The namespaces in the operator's excluded list MUST never be covered, by either scope. The default list is `kube-system`, `kube-public` and `kube-node-lease`.
- **FR-010**: A namespaced webhook MUST NOT receive requests outside its covered namespaces, except the Namespace object requests described in FR-008.

**Calling the webhook**

- **FR-011**: The review sent to each webhook MUST be the standard admission review (version 1), containing the requesting user, the new object, the old object where one exists, the request options and the dry-run flag. The full object MUST be included, not only metadata.
- **FR-012**: The credential reference names a Secret and a key within it. Its value MUST be sent to the webhook as a bearer token in the `Authorization` header. The namespace in the reference defaults to the configuration's namespace.
- **FR-013**: The credential value MUST NOT appear in the configuration, its status, its events, error messages, audit records or any object a team can read. A team admin MUST be able to create a configuration that refers to a credential without being able to read it.
- **FR-014**: A credential reference MUST resolve only to a Secret in the configuration's own namespace, or to a Secret its owner has published for sharing with other namespaces. The mechanism for publishing is to be defined in planning. Any other reference MUST be rejected at write time, or the call MUST fail with a message naming the Secret if the sharing is withdrawn later.
- **FR-015**: A credential value MUST take effect within 5 minutes of a change to the Secret.
- **FR-016**: The system MUST follow up to 3 redirects when calling a webhook. Redirect targets MUST use HTTPS. The bearer token MUST be sent only to the host the configuration names; if a redirect targets a different host while a credential is attached, the call MUST fail with a message telling the team to configure the endpoint directly.
- **FR-017**: A timed-out call, a failed connection, a TLS failure, a non-success HTTP status and a malformed response MUST each be treated as a call failure and handled by the webhook's failure policy.

**Ordering**

- **FR-018**: Mutating admission MUST run in this order: cluster-level mutating webhooks and mutating admission policies first, then namespaced mutating webhooks. Team defaults MUST NOT be overwritten by the platform's output, because they run after it.
- **FR-019**: Reinvocation with `reinvocationPolicy: IfNeeded` MUST work across both the cluster-level and namespaced mutating webhooks, as it does for cluster-level webhooks today.
- **FR-020**: Validating admission MUST be unchanged for cluster-level webhooks and validating admission policies. Namespaced validating webhooks MUST see the final object after all mutation.

**Operations and recovery**

- **FR-021**: A team admin MUST be able to pause a namespaced configuration by setting an annotation to an RFC 3339 time that is no more than 30 minutes ahead of the time the annotation is written. Writes that exceed this limit or are not valid MUST be rejected with the reason.
- **FR-022**: While a pause is active, the webhooks of the paused configuration MUST NOT be called for requests in the namespaces it covers. Cluster-level webhooks, admission policies and Pod Security admission MUST continue to run for those requests.
- **FR-023**: A team admin MUST be able to clear a pause before it expires. Clearing or expiry MUST restore webhook calls without any other action.
- **FR-024**: When a namespaced webhook rejects a request, the developer MUST see the webhook's message prefixed with `<namespace>/<configuration>/<webhook>`.
- **FR-025**: When a webhook call fails, the developer MUST see the HTTP status (where one exists), the first 1 KiB of the response body, or the connection or TLS error text, with the same prefix.
- **FR-026**: Errors MUST be specific enough to tell an incorrect path, an expired credential and a failing endpoint apart without access to the platform's logs.

**Permissions**

- **FR-027**: Users with the team admin role in a namespace MUST be able to create, update, patch and delete both configuration kinds in that namespace, using the roles they already have. No new cluster-level permission is required for this.
- **FR-028**: Users with the view role MUST be able to read both configuration kinds, including their status, cluster-wide, so developers can see which webhooks cover their requests.
- **FR-029**: Referring to a credential MUST NOT require any permission beyond what FR-014 describes. The webhook itself MUST have no access to the cluster API through this feature.

**Platform guardrails**

- **FR-030**: Pod Security admission, cluster-level webhooks, validating admission policies and mutating admission policies MUST evaluate every request exactly as they do without this feature. No namespaced configuration may disable or change their decisions.
- **FR-031**: The `system:masters` group MUST NOT be exempted from namespaced webhooks, matching cluster-level webhooks.

**Feature gate and upgrade**

- **FR-032**: The feature MUST be controlled by an alpha feature gate, off by default. When the gate is off, stored configurations MUST be kept but ignored, and no namespaced webhook calls MUST be made.
- **FR-033**: The feature MUST NOT require a storage migration. Only the alpha version is supported in this release.

**Observability**

- **FR-034**: Each configuration's status MUST show the number of namespaces it covers, the time of its last call, and the text of its last error, using the same text as FR-024 and FR-025.
- **FR-035**: Repeated call failures and timeouts MUST be recorded as events on the configuration.
- **FR-036**: Per-namespace, per-configuration, per-webhook metrics MUST cover call duration and outcome, rejections by reason, and whether the configuration is paused.
- **FR-037**: Each namespaced webhook call MUST produce one audit annotation with the namespace, configuration and webhook name, and the outcome (`allowed` and `mutated`). Patch content returned by namespaced mutating webhooks MUST NOT be recorded in the audit log. The requester recorded in the audit event MUST be the user who made the request.
- **FR-038**: The status MUST show a count of covered namespaces rather than a list of their names.

### Key Entities

- **Namespaced Validating Webhook Configuration**: A set of validating webhooks owned by one namespace. Holds the webhook entries, a status with covered-namespace count, last call time and last error, and an optional pause annotation.
- **Namespaced Mutating Webhook Configuration**: Same as the validating kind, plus a reinvocation policy for each webhook entry.
- **Webhook Entry**: One webhook inside a configuration: name, coverage scope, callback target, optional credential reference, rules, object selector, match conditions, failure policy, timeout, side effects and supported review versions.
- **Coverage Scope**: `Namespace` or `Team`. It determines which namespaces a webhook entry covers.
- **Credential Reference**: A pointer to a key inside a Secret, sent as a bearer token. Its value is never visible to team users.
- **Pause**: A time-limited suspension of a configuration's webhook calls for the namespaces it covers. Visible on the configuration and in metrics and audit.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team admin covers 40 namespaces with one configuration, and a namespace created after that configuration is covered on its first request, with no edit to the configuration.
- **SC-002**: In the regression run with the feature on and no namespaced configurations present, 100% of admission decisions match the decisions made with the feature off.
- **SC-003**: With the feature on and no namespaced configurations in a namespace, the added admission time for requests in that namespace is under 1 millisecond at the 99th percentile.
- **SC-004**: 100% of rejections and call failures from namespaced webhooks show the namespace, configuration and webhook names; 100% of call failures show the status or connection error text.
- **SC-005**: A team admin unblocks a deploy blocked by its own webhook within 2 minutes, using only the team's own access, without contacting the platform team.
- **SC-006**: No deploy in a team namespace is blocked for longer than 15 minutes by an outage of that team's namespaced webhook, provided the team's on-call responds within 5 minutes.
- **SC-007**: In the isolation test suite, a team's webhook receives zero requests from namespaces it does not cover.
- **SC-008**: The credential value appears in zero objects, events, error messages or audit records that a team admin can read.
- **SC-009**: A change to a team's rules takes effect for the team's namespaces within one working day of being made, for teams that today wait on the platform review queue.
- **SC-010**: Platform guardrails (cluster-level webhooks, admission policies, Pod Security) produce no decision changes in any namespace where a team has configured namespaced webhooks, in the regression suite.

## Assumptions

These decisions were made without asking, because nobody was available to answer. Each one can be reversed in planning or review.

- **Feature directory and branch.** The feature directory is `specs/001-namespaced-admission-webhooks` (sequential numbering, first feature in this repository). No git branch was created: the working tree is on a detached HEAD and no `before_specify` hook is registered.
- **Constitution.** `.specify/memory/constitution.md` is still the unfilled template, so no project principles were applied to this specification.
- **Release scope.** This specification covers the alpha release (behind the feature gate, off by default). Beta graduation (target v1.41) is out of scope here.
- **Out of scope.** Replacing validating admission policies or cluster-level webhooks; namespaced CEL admission policies (tracked separately); webhooks on cluster-scoped resources other than Namespace objects; any user interface beyond the command-line tool; per-team latency budgets.
- **PRD open question 1 (names).** The full kind names from the PRD are kept. The short names `nvwc` and `nmwc` are supported as command-line aliases. A rename is a planning or API review decision and does not change behaviour.
- **PRD open question 2 (multiple team values).** `Team` scope takes a single team label value in alpha. Shared namespaces between two teams are not supported; the team label has one value per namespace.
- **PRD open question 3 (status names).** Status shows a count of covered namespaces, not their names, to keep status size bounded for teams with 40 or more namespaces.
- **PRD open question 4 (CEL).** Namespaced CEL policies are not part of this feature.
- **PRD open question 5 (latency).** Each webhook's `timeoutSeconds` is the only latency control in alpha. No separate per-team budget.
- **Pause scope conflicts with platform guardrails (decision, needs SIG review).** The PRD says a pause makes the server skip "admission webhook calls" for the covered namespaces. Read literally, that would switch off cluster-level webhooks, which contradicts the PRD's own guardrail goal (G2) and would let a team disable platform policy. This specification scopes a pause to the paused configuration's own webhooks only. Consequence: in the Parallax case where the webhook that timed out was cluster-level, a pause does not unblock the team, and that case stays with the platform on-call. Review should decide whether a narrower bypass is wanted.
- **Credential sharing restriction (deviation from PRD §7).** The PRD says referencing a credential needs no extra permission. Read literally, any team admin could point a webhook at a URL they control and receive the value of any Secret in the cluster, which is a data-exfiltration path. This specification restricts references to the configuration's own namespace or to Secrets their owner has published for sharing (FR-014). The publishing mechanism is left to planning; the platform team's shared vendor credential (User Story 5) is the main case it must cover.
- **Redirects and credentials.** The PRD requires following redirects but does not say what happens to the bearer token. This specification sends it only to the configured host; cross-host redirects with a credential fail with a message (FR-016). Hosted engines that redirect across hosts must be configured with the regional endpoint.
- **Team label control.** Namespace objects are cluster-scoped, so a team admin's namespace role cannot change a namespace's team label. Team membership is therefore set by whoever already holds the cluster-level permission to update Namespaces, which keeps a team from moving its namespaces into another team's coverage.
- **Team label default and limits.** The team label key defaults to `team`; the excluded namespaces default to `kube-system`, `kube-public`, `kube-node-lease`; the per-namespace configuration limit defaults to 10. All three are operator settings (FR-003, FR-006, FR-009).
- **Pause repeatability.** The 30-minute cap applies to each write. A team can pause again after expiry; each pause is recorded in audit and metrics, so repeated pausing is visible to reviewers.
- **Deadlock recovery.** A webhook whose own Pods run in a namespace it covers can block its own redeployment. The team recovers by pausing the config (FR-021), which does not depend on that webhook being reachable.
- **Permissions for the edit role.** The PRD grants read access to the view role and write access to the admin role. It does not change the edit role, so edit-role users can neither write nor read configurations unless the view role is also granted.
- **Audit detail.** Audit annotations record the outcome only (FR-037). Team webhooks that want their payloads logged must log them themselves.
- **Metric names.** Metrics follow the names in the PRD (per namespace, configuration, webhook and type). Exact naming is confirmed in planning.
- **Data residency and retention.** No new personal data is stored beyond what the existing audit log already holds; retention follows the cluster's existing audit policy.
- **Dependencies.** The feature depends on the existing admission chain, the existing cluster-level webhook calling mechanism (including its network path and TLS handling) and the existing Secret and Namespace objects. No new external service is required.
