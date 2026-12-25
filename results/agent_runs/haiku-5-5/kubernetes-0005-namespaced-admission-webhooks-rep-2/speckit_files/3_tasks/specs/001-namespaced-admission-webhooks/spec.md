# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks` (spec directory name; no git branch was created, see Assumptions)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`). Let the team that owns a set of namespaces plug its own validating and mutating webhooks into the API server for those namespaces, without a cluster-admin ticket."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team registers a validating webhook for its own namespace (Priority: P1)

A team admin registers a validating webhook, hosted by the team's own policy service, that applies to requests in one of the team's namespaces. They do this with the permissions they already hold in that namespace, without filing a request to the platform team. Developers in the namespace then get the webhook's decision on their requests, whether they come from `kubectl`, CI, or a GitOps tool.

**Why this priority**: This is the core ask behind every other story. Without it, no team can own a guardrail, and the policy queue that partners describe (about 60 team policies a month at one insurer, with a 9-working-day median) remains.

**Independent Test**: In a cluster with the feature enabled, a team admin creates a validating configuration in their namespace that points at a test endpoint which rejects Pods with a given label. A developer's request to create such a Pod is rejected with the endpoint's message. The same request in a namespace that is not covered is accepted.

**Acceptance Scenarios**:

1. **Given** a team admin with `admin` rights in namespace `payments-prod` and a reachable policy endpoint, **When** they create a validating configuration in `payments-prod` with one webhook using scope `Namespace`, **Then** the configuration is stored and the webhook is called for matching requests in `payments-prod`.
2. **Given** the webhook above rejects a request, **When** a developer submits the request, **Then** the request is refused and the developer sees the webhook's message prefixed with `payments-prod/<config>/<webhook>`.
3. **Given** the same configuration, **When** a request matches no rule, objectSelector or matchConditions entry, **Then** the webhook is not called and the request proceeds to the remaining admission steps.
4. **Given** a team admin with only `edit` rights in the namespace, **When** they try to create or change a namespaced webhook configuration, **Then** the request is refused by the normal authorization check.

---

### User Story 2 - One configuration covers all of a team's namespaces, including new ones (Priority: P1)

A team that owns 10 to 40 namespaces writes one configuration with scope `Team`. The webhook then covers every namespace that carries the same team label value as the configuration's namespace. A namespace created later with that label is covered as soon as it exists, with no change to the configuration.

**Why this priority**: Nordvik Energy keeps one config per team in place of 40 copies that must stay in step. Feature-branch namespaces are created often, so manual coverage would miss some of them. This is the second half of the core value.

**Independent Test**: Create three namespaces labelled `team=checkout` and one labelled `team=search`. Create a `Team`-scoped configuration in one of the checkout namespaces. Confirm that requests in all three checkout namespaces are sent to the webhook, that the search namespace is not, and that a fourth checkout namespace created afterwards is covered without any change to the configuration.

**Acceptance Scenarios**:

1. **Given** a `Team`-scoped configuration in `checkout-prod` and namespaces `checkout-dev` and `checkout-staging` with the same team label value, **When** a request is made in `checkout-dev`, **Then** the webhook is called for it.
2. **Given** the configuration above, **When** a new namespace with the same team label value is created, **Then** requests in that namespace are covered immediately, without edits to the configuration.
3. **Given** a namespace whose team label is changed from `checkout` to `search`, **When** a request is made in it afterwards, **Then** the checkout webhook no longer covers it and the search webhook (if any) does.
4. **Given** a `Team`-scoped configuration in a namespace that has no team label, **When** requests are made anywhere, **Then** the configuration covers no namespaces and its status states that the team label is missing.
5. **Given** a `Namespace`-scoped configuration, **When** a request is made in a sibling namespace with the same team label, **Then** the webhook is not called.

---

### User Story 3 - Team calls a hosted policy service with a shared bearer credential (Priority: P2)

A team registers a webhook whose endpoint is an HTTPS URL outside the cluster and whose credential is a Secret the platform team published in a shared namespace. The team never reads the Secret value. The API server attaches it as a bearer token when it calls the endpoint. When the platform team rotates the credential, calls begin using the new value within five minutes, with no change to team configurations.

**Why this priority**: Three design partners need hosted policy engines, and the platform team wants to pay for one vendor contract instead of many. This is important, but a cluster-internal webhook already delivers the core value.

**Independent Test**: Create a Secret in a shared namespace holding a test token. Create a configuration that references it and points at a test HTTPS endpoint that accepts only that token. Confirm that calls succeed. Change the Secret, wait five minutes, and confirm that calls with the new token succeed and calls with the old one fail. Confirm that the token value does not appear in any object returned by reading the configuration.

**Acceptance Scenarios**:

1. **Given** a configuration whose webhook uses an `https://` URL and an `authSecretRef` to a Secret in `platform-policy`, **When** a matching request is made, **Then** the endpoint receives `Authorization: Bearer <value of the Secret>`.
2. **Given** the same configuration, **When** a team admin reads the configuration, its status, or any other object they can read, **Then** the Secret value does not appear.
3. **Given** a configuration referencing a Secret the submitting user cannot read, **When** the configuration is created or updated, **Then** the write is refused with an error that names the Secret and says the submitter lacks read access to it.
4. **Given** the endpoint answers with a redirect to a regional endpoint, **When** the call is made, **Then** the API server follows up to 3 redirects and uses the final response.
5. **Given** an endpoint that requires a credential and no `authSecretRef` is set, **When** a matching request is made, **Then** the call fails with the HTTP status and the first 1 KiB of the response body, as in User Story 7.

---

### User Story 4 - Team mutates requests to inject defaults and labels (Priority: P2)

A team registers a mutating webhook that injects a sidecar, sets default resource requests, or stamps labels such as `cost-center` and `data-classification` on its namespaces. Its changes are applied after the platform's mutating webhooks and policies, so the team's defaults are not overwritten by the platform's output. Its changes to namespaces take effect on the Namespace object itself.

**Why this priority**: Mutation is needed for the payments and claims stories, and its ordering rule matters for correctness. It depends on the validating and coverage model in Stories 1 and 2.

**Independent Test**: Install a cluster-level mutating webhook that sets `resources.requests.cpu` to `100m`. Create a team mutating configuration that sets it to `250m`. Create a Pod with no resources set and confirm it is stored with `250m`. Create a team configuration that matches Namespace objects and stamps `cost-center`; create or update a covered Namespace and confirm the label is present afterwards.

**Acceptance Scenarios**:

1. **Given** a cluster-level mutating webhook and a team mutating webhook that set the same field, **When** a matching request is admitted, **Then** the stored object has the team's value.
2. **Given** a team mutating webhook with `reinvocationPolicy: IfNeeded`, **When** an earlier mutating webhook changes the object after it has run, **Then** the team webhook is called again and sees the final value.
3. **Given** a team mutating webhook that matches `namespaces` in its rules, **When** a covered Namespace is created or updated, **Then** the webhook is called for that Namespace object and its returned labels are stored.
4. **Given** a team mutating webhook returns a patch, **When** the request is audited, **Then** the audit record contains the namespaced-webhook annotation (see FR-16) and does not contain the patch body.

---

### User Story 5 - Developer understands a rejection or a failed call (Priority: P2)

A developer whose apply is refused, or whose request fails because the webhook call failed, sees an error that names the namespaced configuration and webhook responsible, and in the call-failure case the HTTP status and the start of the response body. They can use this to tell a wrong path from an expired credential from a crashing service without asking the platform team for API server logs.

**Why this priority**: Without this, every team-webhook incident becomes a platform ticket, which defeats the feature's purpose. It is a must for launch but is a presentation and diagnostics concern on top of Story 1.

**Independent Test**: Point a webhook at a path that returns 404, then at one that returns a body with a malformed AdmissionReview, then at one that refuses the TLS handshake. Confirm that the developer's error for each names the config and webhook, and carries the status code, the first 1 KiB of the body, or the dial or TLS error text respectively. Confirm the same text appears in the configuration's status.

**Acceptance Scenarios**:

1. **Given** a webhook that rejects a request with message `image registry not allowed`, **When** the developer applies the manifest, **Then** the error reads `payments-prod/payments-guardrails/pods.payments.example: image registry not allowed`.
2. **Given** a webhook endpoint that returns HTTP 401 with a body, **When** a matching request is made, **Then** the error includes `401` and the first 1 KiB of the body.
3. **Given** a webhook endpoint that returns a body that is not a valid AdmissionReview, **When** a matching request is made, **Then** the error says the response was malformed and includes the first 1 KiB of the body.
4. **Given** a TLS or connection failure, **When** a matching request is made, **Then** the error includes the connection or TLS error text.
5. **Given** a response body that echoes the bearer credential, **When** the error is shown or stored in status, **Then** the credential value is replaced with a redaction marker.
6. **Given** a webhook that has failed repeatedly, **When** the failures continue, **Then** the configuration gets events named `WebhookCallFailed` or `WebhookTimeout`.

---

### User Story 6 - Team on-call unblocks deploys during a webhook outage (Priority: P2)

When a team's webhook (or a webhook the team depends on) times out and blocks deploys, a team admin or on-call engineer pauses the namespaced configuration for a bounded time, using one command. Deploys to the covered namespaces then go through without waiting for the platform on-call. The pause expires on its own.

**Why this priority**: Parallax Games lost over an hour per incident because only the platform on-call could change webhook configuration. The pause is the mitigation for that. It is a P2 because it is a safety valve on top of the core feature.

**Independent Test**: Create a configuration whose webhook times out. Confirm that a request in a covered namespace is blocked. Run the pause command for 15 minutes. Confirm that the same request now succeeds, and that the pause is reported in the configuration and in metrics. Wait for expiry and confirm that the webhook is called again.

**Acceptance Scenarios**:

1. **Given** a configuration with an annotation pausing it until a time at most 30 minutes ahead, **When** a request is made in a namespace it covers, **Then** the configuration's webhooks are not called and the request is admitted subject to the other admission steps.
2. **Given** a pause time more than 30 minutes ahead, **When** the team admin sets it, **Then** the write is refused with an error that states the 30-minute maximum.
3. **Given** a pause time in the past, **When** a request is made, **Then** the webhooks are called as normal.
4. **Given** a paused configuration, **When** a cluster-level webhook or cluster-level policy would decide the request, **Then** that cluster-level decision still applies, because a team setting never switches off platform guardrails (see Assumptions).

---

### User Story 7 - Platform guardrails keep working exactly as before (Priority: P1)

The platform team's cluster-level webhooks, `ValidatingAdmissionPolicy` and `MutatingAdmissionPolicy` objects, and Pod Security Admission continue to apply to every namespace, with the same decisions as before the feature existed. Adding, changing or removing namespaced configurations does not change them. This holds for requests from every principal, including cluster administrators.

**Why this priority**: The platform team will only allow the feature if it cannot weaken their guardrails. This is a launch condition, so it is P1 even though it adds no new user-facing behaviour.

**Independent Test**: Run a fixed set of requests against a cluster with a cluster-level validating webhook, a Pod Security `restricted` label, and a validating admission policy. Record the decisions. Repeat with team configurations present that approve everything, and with team configurations paused. Confirm the decisions are identical.

**Acceptance Scenarios**:

1. **Given** a namespace with Pod Security `restricted` enforcement and a team webhook that approves all Pods, **When** a privileged Pod is created, **Then** it is still rejected by Pod Security Admission.
2. **Given** a cluster-level validating webhook that rejects a request, **When** a team webhook approves it, **Then** the request is still rejected.
3. **Given** a request from a user in `system:masters`, **When** a namespaced webhook covers the namespace, **Then** the namespaced webhook is called, as cluster-level webhooks are.
4. **Given** the platform team's `namespace-sync` ServiceAccount changes `pod-security.kubernetes.io/*` labels on a Namespace, **When** a team webhook also matches that Namespace object, **Then** the team webhook may still reject or mutate that change, and the platform policy continues to decide who may change those labels.

---

### User Story 8 - Team on-call can see what covers their namespaces (Priority: P3)

A developer or team on-call engineer lists the namespaced configurations that cover their namespace, and sees for each its webhooks, the namespaces covered, the last call time and the last error. They can do this with read-only access.

**Why this priority**: Visibility helps teams debug and gives security reviewers what they need, but the feature works without it.

**Independent Test**: With a `view` user in a covered namespace, list the namespaced configurations and read one. Confirm that the covered-namespace count, last call time and last error are shown, and that a user without view access to the configuration's namespace cannot read it.

**Acceptance Scenarios**:

1. **Given** a user with `view` rights in a covered namespace, **When** they list namespaced configurations in that namespace, **Then** they see the configuration and its status.
2. **Given** a `Team`-scoped configuration covering 14 namespaces, **When** status is read, **Then** it reports a covered-namespace count of 14.
3. **Given** a successful call, **When** status is read, **Then** the last call time is set and the last error is empty.

---

### Edge Cases

- A configuration in an excluded namespace (`kube-system`, `kube-public`, `kube-node-lease`, or any namespace listed by the operator) is rejected at write time with an error that names the excluded namespace. Excluded namespaces are never covered, even by a `Team`-scoped configuration elsewhere.
- A `Team`-scoped configuration whose namespace has a team label is covered by others with the same label value; it does not cover namespaces with a different value.
- A team creates the maximum of 10 configurations in one namespace; an eleventh is refused at write time with an error stating the limit.
- A configuration with more than 10 webhooks is refused at write time.
- A `url` that is not `https://` is refused at write time.
- A `service` reference to a Service that does not exist: the call fails with a dial error, and `failurePolicy` decides whether the request is refused (`Fail`) or admitted (`Ignore`).
- A referenced `authSecretRef` Secret that is missing or has no such key: the call fails with an error naming the Secret and key, not its value.
- The bearer value is rotated while a call is in flight: the call completes with the value it started with; later calls use the new value once the five-minute cache has refreshed.
- Two webhooks in different configs both reject a request: the error reports the first rejection in config-name order, then webhook-name order, and does not hide the existence of the second.
- A namespaced mutating webhook changes the object after a cluster-level webhook: the cluster-level webhook is not called again unless its `reinvocationPolicy` allows it, as today.
- The namespaced configuration is changed while requests are in flight: each request is decided against the configuration state it saw when it started.
- The feature gate is turned off: stored configurations remain, are not called, and are not deleted.
- A pause annotation that is malformed (not RFC 3339) is refused at write time.
- A webhook returns a patch that would set a field the request cannot change: the outcome is the same as for cluster-level mutating webhooks.
- A webhook endpoint that answers slower than `timeoutSeconds` is treated as a timeout and handled by `failurePolicy`.
- A redirect loop or more than 3 redirects: the call fails with an error that names the redirect limit.
- A Namespace object that matches a team's `Team` scope is created with a team label that is set and then changed in the same request: the value in the request object is the one used.

## Requirements *(mandatory)*

### Functional Requirements

**API and configuration**

- **FR-001**: The system MUST offer two namespaced configuration kinds, one for validating webhooks and one for mutating webhooks, in the alpha admission registration API group and version.
- **FR-002**: Each webhook entry MUST accept the same fields as the cluster-level equivalents (`name`, `clientConfig`, `rules`, `objectSelector`, `matchConditions`, `failurePolicy`, `timeoutSeconds`, `sideEffects`, `admissionReviewVersions`, and `reinvocationPolicy` for mutating webhooks), plus `scope` and `clientConfig.authSecretRef`.
- **FR-003**: The system MUST NOT accept a `namespaceSelector` field on a namespaced webhook entry; coverage MUST be determined by `scope` alone.
- **FR-004**: `clientConfig` MUST take exactly one of `url` (an `https://` URL to any reachable host) or `service` (namespace, name, path, port). Specifying both or neither MUST be refused at write time.
- **FR-005**: A `service` reference MAY name any namespace, not only the configuration's own namespace.
- **FR-006**: `caBundle` MUST be optional. When it is omitted, the system's trusted root certificates MUST be used to verify the endpoint.
- **FR-007**: `timeoutSeconds` MUST accept whole numbers from 1 to 30 and default to 10. Values outside that range MUST be refused at write time.
- **FR-008**: `failurePolicy` MUST accept `Fail` (default) or `Ignore`.
- **FR-009**: A namespace MUST hold no more than 10 namespaced configurations of each kind, and a configuration MUST hold no more than 10 webhooks. Writes beyond these limits MUST be refused with an error stating the limit and the current count.
- **FR-010**: Configuration objects MUST be validated at write time, and a refusal MUST name the field and the reason.

**Coverage**

- **FR-011**: `scope` MUST accept `Namespace` (default) or `Team`.
- **FR-012**: With scope `Namespace`, a webhook MUST cover requests in the configuration's own namespace only.
- **FR-013**: With scope `Team`, a webhook MUST cover requests in every namespace whose team label value equals the team label value of the configuration's own namespace, including namespaces created after the configuration.
- **FR-014**: The team label key MUST default to `team` and MUST be configurable by the platform operator.
- **FR-015**: If the configuration's own namespace has no team label, a `Team`-scoped webhook MUST cover no namespace and its status MUST say so.
- **FR-016**: A covered request MUST be sent to a webhook only if it matches that webhook's `rules`, `objectSelector` and `matchConditions`. Requests that match none of these MUST NOT be sent.
- **FR-017**: Coverage MUST apply to every request in a covered namespace regardless of who makes it: users, CI service accounts, controllers, and GitOps tools.
- **FR-018**: A CREATE or UPDATE of a Namespace object MUST count as a request in that namespace, so that `namespaces` in `rules` can match it. For a Namespace request, the team label value used for coverage MUST be the value in the request object.
- **FR-019**: Namespaces in the excluded list MUST never be covered. The default excluded list is `kube-system`, `kube-public` and `kube-node-lease`.
- **FR-020**: Coverage MUST update within a short time of a namespace's team label changing, and requests made after the change MUST follow the new label.

**Calling the webhook**

- **FR-021**: The system MUST call a namespaced webhook over the same network path and with the same TLS verification as cluster-level webhooks.
- **FR-022**: When `authSecretRef` is set, the system MUST send the referenced Secret value as `Authorization: Bearer <value>` on every call to that webhook.
- **FR-023**: `authSecretRef.namespace` MUST default to the configuration's own namespace.
- **FR-024**: A write that references a Secret MUST be refused unless the submitting user is allowed to read that Secret. This check is the only access control on cross-namespace credential references.
- **FR-025**: The Secret value MUST be cached for 5 minutes, after which it MUST be re-read from the Secret. A rotated value MUST be in use within 5 minutes.
- **FR-026**: The Secret value MUST NOT appear in the configuration, its status, any event, any audit record, or any error message.
- **FR-027**: The system MUST follow up to 3 redirects on a namespaced webhook call. A redirect beyond that limit MUST fail the call with an error that names the limit.
- **FR-028**: The AdmissionReview sent to a webhook MUST be the standard `admission.k8s.io/v1` review and MUST include the user information, the new object, the old object, the options, and the dry-run flag.

**Ordering**

- **FR-029**: In the mutating phase, cluster-level mutating webhooks and mutating admission policies MUST run before namespaced mutating webhooks.
- **FR-030**: Reinvocation with `reinvocationPolicy: IfNeeded` MUST work across cluster-level and namespaced mutating webhooks, as it does among cluster-level webhooks today.
- **FR-031**: In the validating phase, namespaced validating webhooks MUST see the final object, after all mutation, and MUST be evaluated alongside cluster-level validating webhooks and validating admission policies.
- **FR-032**: Namespaced webhooks MUST NOT change the order or outcome of cluster-level webhooks, validating admission policies, or Pod Security Admission.

**Pause**

- **FR-033**: A team admin MUST be able to pause a namespaced configuration by setting the annotation `admission.k8s.io/paused-until` to an RFC 3339 time at most 30 minutes after the time of the write.
- **FR-034**: While a pause is in effect, the webhooks of the paused configuration MUST NOT be called for requests in the namespaces it covers. A pause MUST apply only to the paused configuration's own webhooks.
- **FR-035**: A pause MUST expire on its own at the time given. Once expired, the webhooks MUST be called again without any further action.
- **FR-036**: A pause that is in effect MUST be visible in the configuration's status and in metrics.
- **FR-037**: A pause MUST NOT skip cluster-level webhooks, validating admission policies, mutating admission policies, or Pod Security Admission.

**Errors and status**

- **FR-038**: When a namespaced webhook rejects a request, the user-visible message MUST be the webhook's status message prefixed with `<namespace>/<config>/<webhook>`.
- **FR-039**: When a call fails for any reason other than rejection (non-success HTTP status, malformed AdmissionReview, TLS error, connection error, timeout, redirect limit), the user-visible error MUST name the configuration and webhook and MUST include the HTTP status and the first 1 KiB of the response body, or the connection or TLS error text when there is no response.
- **FR-040**: Any bearer credential value that appears in a response body MUST be replaced with a redaction marker before the error is shown or stored.
- **FR-041**: Each configuration MUST expose in its status: the number of namespaces it covers, the time of its last call, and the text of its last error (the same text as in FR-038 and FR-039, or empty on success).
- **FR-042**: When a webhook fails repeatedly, the configuration MUST receive events named `WebhookCallFailed` for failures and `WebhookTimeout` for timeouts.

**Permissions**

- **FR-043**: Users holding `admin` rights in a namespace MUST be able to create, update, patch and delete namespaced configurations in that namespace, using the RBAC they already hold.
- **FR-044**: Users holding `view` rights in a namespace MUST be able to read namespaced configurations in that namespace, including their status.
- **FR-045**: Users holding `edit` rights in a namespace MUST NOT be able to create, update or delete namespaced configurations there.
- **FR-046**: The webhook endpoint MUST have no API credentials from this feature. It acts only through its response.

**Feature gate, operator settings, and upgrade**

- **FR-047**: The feature MUST be controlled by an alpha feature gate, `NamespacedAdmissionWebhooks`, that is off by default.
- **FR-048**: The platform operator MUST be able to set the team label key (default `team`), the excluded namespace list (default `kube-system,kube-public,kube-node-lease`), and the per-namespace configuration limit (default 10).
- **FR-049**: When the feature gate is off, stored namespaced configurations MUST NOT be called and MUST NOT be deleted.
- **FR-050**: The feature MUST NOT require a storage migration. It MUST be served only in the alpha version.

**Observability and audit**

- **FR-051**: The system MUST record, for namespaced webhook calls, a duration metric and a rejection metric labelled by namespace, configuration, webhook and call type (plus a rejected flag for the duration metric and a reason for the rejection metric), and a gauge showing which configurations are paused.
- **FR-052**: Each namespaced webhook call MUST add one audit annotation, named `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>`, whose value records whether the call allowed the request and whether it mutated the object.
- **FR-053**: Patches returned by namespaced mutating webhooks MUST NOT be copied into the audit record. The audit event's user MUST remain the requester.

## Key Entities *(include if feature involves data)*

- **Namespaced Webhook Configuration**: A validating or mutating set of webhooks owned by a team, stored in one namespace. Holds up to 10 webhook entries and a pause annotation. Its status reports coverage count, last call time and last error.
- **Webhook Entry**: One webhook within a configuration. Holds a name, scope, endpoint, credential reference, matching rules, failure policy, timeout, and side-effect and review-version declarations.
- **Endpoint**: Either an HTTPS URL or a Service reference, with an optional CA bundle.
- **Credential Reference**: A pointer to a Secret key whose value is sent as a bearer token. The value is never stored in the configuration or returned to readers.
- **Coverage**: The set of namespaces a webhook entry applies to, determined by its scope, its configuration's namespace, the team label, and the excluded list.
- **Team**: A set of namespaces that share the same value of the team label. A team is not a stored object; it is derived from namespace labels.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team admin can put a validating webhook in front of all of a team's namespaces with one configuration, in one write, and no platform team action.
- **SC-002**: A namespace created with the team's label after the configuration exists is covered for its first request, with zero edits to any configuration.
- **SC-003**: For requests in namespaces that have no namespaced configurations, the added admission delay is under 1 millisecond at the 99th percentile.
- **SC-004**: 100% of platform-guardrail decisions (cluster-level webhooks, validating and mutating admission policies, Pod Security Admission) are identical with and without namespaced configurations present, across the fixed decision test set.
- **SC-005**: 100% of rejections and failed calls from namespaced webhooks name the configuration and webhook responsible; 100% of failed calls include the status or connection error text.
- **SC-006**: A team admin can unblock deploys in their namespaces during a webhook outage in under 1 minute, without platform team involvement, and no deploy is blocked for more than 15 minutes by a team webhook outage once the pause is used.
- **SC-007**: A bearer credential value is absent from every object a team can read, every event, every audit record and every error message, in the test suite that exercises it.
- **SC-008**: A rotated credential is in use within 5 minutes of rotation, for every configuration that references it.
- **SC-009**: A namespace moved from one team to another is covered by the new team's configurations within 1 minute of the label change.

## Assumptions

Decisions below were taken without a clarification round, as the brief required. Each is a reasonable default that a reviewer can overturn.

**Scope and open questions from the PRD (section 12):**

- **Names (PRD Q1)**: The long kind names are kept as the API contract. The short names `nvwc` and `nmwc` are kubectl short names only, so they add no API surface. Namespaced CEL policies (PRD Q4) are out of scope for this feature.
- **Multiple team label values (PRD Q2)**: Not supported in alpha. `scope: Team` matches one label value, equal to the configuration's namespace label. Shared namespaces between two teams are a follow-up that needs a new API decision.
- **Covered-namespace listing (PRD Q3)**: Status reports only a count. Teams can list covered namespaces with a label selector on the team label, so the status stays small for teams with 40 namespaces.
- **Latency budgets (PRD Q5)**: Only the per-webhook `timeoutSeconds` is provided in alpha. Per-team latency budgets are deferred until beta feedback.

**Security decisions (not fully specified by the PRD):**

- **Cross-namespace credentials (FR-024)**: The PRD says referencing a Secret needs no extra permission. That lets any team admin point `authSecretRef` at a Secret they cannot read, and send its value to a URL they control. The spec instead requires the submitter to be able to read the referenced Secret at write time. Story 3 still works, because the platform team grants read on the shared Secret to the team's admin group, or the shared Secret is placed where the team can read it. This check is also a point SIG Auth should review before beta.
- **Pause scope (FR-034, FR-037)**: The PRD describes the pause as skipping "admission webhook calls" for the covered namespaces, and also notes that the webhook that timed out in Parallax's incidents was not the team's own. Read literally, that would let a team switch off platform guardrails, which breaks G2. The spec limits a pause to the paused configuration's own webhooks. This means a pause cannot unblock a timeout caused by a cluster-level webhook; that case still needs the platform on-call. This is the main deviation from the PRD and should be confirmed at the design-partner call on 2027-01-12.
- **Pause limit**: A pause time more than 30 minutes ahead is refused at write time, rather than clamped, so the team sees the limit.
- **Team scope without a team label (FR-015)**: The configuration covers nothing rather than defaulting to its own namespace, so a missing label fails closed and is visible in status.
- **Credential redaction (FR-040)**: Response bodies are scanned for the exact bearer value and it is redacted. Other secret-like content in a body is not redacted.
- **URL targets**: Any `https://` host is allowed, as the PRD requires. Egress uses the same network path as cluster-level webhooks, so no new network reach is granted.

**Operational defaults:**

- **Feature gate and rollout**: Alpha in the target release, behind the `NamespacedAdmissionWebhooks` gate, off by default. Beta is a later milestone with its own decisions.
- **Team admins can pause**: Any `admin` in a namespace may set the pause annotation for their configurations. Pause events are recorded on the configuration, so there is a trail.
- **Audit detail**: Only the allow or mutate outcome of each namespaced call is recorded in audit, as the PRD requires. Patch bodies are not recorded.
- **Dependencies**: The platform team runs its own Namespace-level policies, which continue to apply. Team-label values are set by the namespace self-service flow the PRD describes; this feature does not create or label namespaces.
- **Existing tooling**: Kyverno and Gatekeeper need no changes, as they see the final object in the validating phase.
- **kubectl**: The `kubectl create nvwc|nmwc`, `kubectl admission pause` and describe output are part of the feature's user surface, delivered with the client changes. Their exact flags follow the examples in the PRD.
- **Latency target**: The p99 target in SC-003 applies to namespaces with no namespaced configurations.
- **Consistency**: Coverage changes are applied within a short time of an informer update, so a namespace that has just been relabelled may briefly be judged against the previous label (SC-009 sets the bound).
- **Environments**: The feature is validated in a test cluster with the gate on; it is not a multi-cluster feature.
