# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks`

**Created**: 2026-12-25

**Status**: Draft

**Input**: PRD "Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`)": let the team that owns a set of namespaces plug its own validating and mutating webhooks into the API server for those namespaces, without a cluster-admin ticket and without waiting for the platform team's policy release train. Alpha in v1.39, off by default.

> **Read first**: the PRD's goals and some of its detailed requirements conflict. Where they do, this spec follows the goals (chiefly G2 "platform guardrails are unchanged" and G6 "bounded blast radius"). Every departure is listed in [Deviations from the PRD](#deviations-from-the-prd) and needs PM and API-review sign-off.

## User Scenarios & Testing *(mandatory)*

Terms: a **config** is one object of either new kind. A **covered namespace** is one whose requests a webhook receives. The **home namespace** is the namespace a config lives in. **Platform guardrails** are cluster-level admission webhooks, `ValidatingAdmissionPolicy`, `MutatingAdmissionPolicy`, Pod Security Admission, and built-in admission such as quota.

### User Story 1 - Enforce a team rule in the team's own namespace (Priority: P1)

A team admin registers the team's existing policy service as a validating webhook in a namespace they administer. Non-compliant requests there are rejected, whoever makes them.

**Why this priority**: Smallest slice that removes work from the platform review queue and closes the "CI-only" bypass.

**Independent Test**: As a user with only `admin` in one namespace, create a validating config pointing at a Service in that namespace. Confirm a violating Pod is rejected there and accepted in another namespace.

**Acceptance Scenarios**:

1. **Given** a user with only the `admin` role in `payments-prod`, **When** they create a config with `scope: Namespace`, **Then** it is accepted without any platform-team action.
2. **Given** that config, **When** a user, CI service account, controller or GitOps tool submits a matching request in `payments-prod`, **Then** the webhook is called and its rejection is enforced.
3. **Given** that config, **When** a matching request is made in any other namespace, **Then** the webhook is not called.
4. **Given** a cluster-level webhook or policy that rejects a request, **When** the team's webhook allows it, **Then** the request is still rejected.
5. **Given** a user with only `edit` or `view`, **When** they try to create or change a config, **Then** they are refused; `view` can read it.

---

### User Story 2 - Understand a rejection or failure (Priority: P1)

A developer whose apply was blocked can tell from the error which team webhook was involved, and whether it said no or could not be reached.

**Why this priority**: Without this, self-service just moves tickets from "merge my policy" to "read me the API server logs".

**Independent Test**: Point a config at endpoints that reject, return 404, return 401, return malformed content, present an untrusted certificate, and time out. Each error must be distinguishable.

**Acceptance Scenarios**:

1. **Given** a webhook that denies with a message, **When** a request is rejected, **Then** the requester sees that message prefixed `<namespace>/<config>/<webhook>`.
2. **Given** a webhook endpoint returning a non-2xx status, **When** the call fails closed, **Then** the requester sees the same prefix, the HTTP status and at most the first 1 KiB of the response body.
3. **Given** a TLS, connection or timeout failure, **When** the call fails closed, **Then** the error identifies which of these occurred.
4. **Given** a response that echoes the bearer token, **When** the error is shown, **Then** the token is redacted.
5. **Given** a recent failure, **When** a namespace viewer describes the config, **Then** they see the time, webhook, failure category and HTTP status, but no response body or webhook-supplied message.

---

### User Story 3 - One config for all of a team's namespaces (Priority: P2)

A team with 10-40 namespaces writes a config once. It covers every namespace carrying the team's label, including ones created later.

**Why this priority**: Core ask from partners with many namespaces, but only safe once team identity is established by something better than a self-chosen label.

**Independent Test**: Grant a user team coverage for `payments`, create one `scope: Team` config, add a new `team=payments` namespace and confirm its first request is covered. Repeat as a user without the grant and confirm refusal.

**Acceptance Scenarios**:

1. **Given** the platform team has once granted the payments admins team coverage for `payments`, **When** an admin creates a `scope: Team` config in a `team=payments` namespace, **Then** it covers all non-excluded `team=payments` namespaces.
2. **Given** that config, **When** a new `team=payments` namespace is created, **Then** the first request in it is covered.
3. **Given** a user who self-provisions a namespace labelled `team=payments` but has no grant for `payments`, **When** they create a `scope: Team` config there, **Then** it is refused and no other namespace's requests reach their webhook.
4. **Given** a config authorized for `payments`, **When** its home namespace is relabelled `team=identity`, **Then** its team-scoped webhooks cover neither team until an authorized user re-saves the config.
5. **Given** a namespace in the excluded list, **When** it carries a matching team label, **Then** it is not covered.

---

### User Story 4 - Default and inject into the team's workloads (Priority: P2)

A team registers a mutating webhook that injects its sidecar and sets default resource requests, without undoing anything the platform enforces.

**Why this priority**: The second most common rule type; builds on Stories 1 and 3.

**Independent Test**: Register a team webhook that adds a sidecar and also strips a field that a platform webhook sets. Confirm the sidecar is present and the platform's value prevails.

**Acceptance Scenarios**:

1. **Given** a team mutating webhook, **When** a Pod is created in a covered namespace, **Then** the stored Pod contains the team's changes and platform mutations applied on top.
2. **Given** a platform mutation and a team mutation that set the same field differently, **When** both apply, **Then** the outcome is the same as if the requester had submitted the team's value themselves.
3. **Given** a team mutation that violates Pod Security or a cluster-level policy, **When** the request is validated, **Then** it is rejected.
4. **Given** a platform administrator creating a RoleBinding in a covered namespace, **When** a team mutating webhook matches it, **Then** the RoleBinding is stored unmodified by the team webhook.
5. **Given** a team mutating webhook changed an object, **When** compliance reads the audit event, **Then** it shows which config and webhook changed which field paths, while the event's user remains the requester.

---

### User Story 5 - Use a hosted policy engine, with own or shared credentials (Priority: P2)

A team calls an external HTTPS policy service with a bearer token, either its own or one the platform team shares without disclosing it.

**Why this priority**: Required by three design partners; depends on Story 1.

**Independent Test**: Use a token from the home namespace; use a shared token with its approved destination; then try the shared token with a destination the publisher did not approve and confirm it is never sent.

**Acceptance Scenarios**:

1. **Given** a team admin who can read a Secret in the home namespace, **When** they reference it, **Then** calls carry its value as a bearer token.
2. **Given** a Secret in `platform-policy` whose publisher has approved the claims team and `https://policy.vendor.example/v1/`, **When** a claims config references it with a destination under that prefix, **Then** calls carry the token and no team user can read its value.
3. **Given** the same Secret, **When** a team references it with its own server as destination, **Then** the config is refused and nothing is sent.
4. **Given** a Secret in another namespace with no publisher approval, **When** any team references it, **Then** the config is refused, with the same message whether or not the Secret exists.
5. **Given** an approved endpoint that redirects to a host the publisher did not approve, **When** it is called, **Then** the token is not sent to that host.
6. **Given** the publisher withdraws approval, rotates or deletes the Secret, **When** 5 minutes have passed, **Then** the old value is no longer sent.

---

### User Story 6 - Unblock deploys when a team webhook is down (Priority: P2)

At 03:00, on-call pauses the team's failing config for a few minutes and deploys proceed, with platform guardrails still in force.

**Why this priority**: Teams should not be given a way to break their deploys without a way to recover.

**Independent Test**: Block deploys with a timing-out team webhook, pause the config, and confirm the next deploy succeeds while a cluster-level webhook and Pod Security still reject violations.

**Acceptance Scenarios**:

1. **Given** a timing-out config, **When** a user who can update it runs `kubectl admission pause -n <ns> <config> --for=15m`, **Then** its webhooks are skipped in all covered namespaces until the stated time and then resume unaided.
2. **Given** a paused config, **When** a request violates a platform guardrail or another team config, **Then** it is still rejected.
3. **Given** a pause of more than 30 minutes ahead or a malformed time, **When** it is submitted, **Then** it is refused with the permitted maximum.
4. **Given** a paused config, **When** a request skips its webhook, **Then** the audit event records the skip and the paused metric reports it.
5. **Given** the failing webhook matches every resource, **When** on-call edits, pauses or deletes the config, **Then** that write is not itself sent to any namespaced webhook.

---

### User Story 7 - Stamp approved labels on the team's namespaces (Priority: P3)

A team webhook sets `cost-center` and `data-classification` on the team's Namespace objects.

**Why this priority**: Valuable to one partner; Namespace labels also steer security controls, so it needs the tightest limits.

**Independent Test**: Allow `cost-center`, then have a team webhook set it and also lower the Pod Security level. Confirm the latter never takes effect, including when the platform's sync account is the requester.

**Acceptance Scenarios**:

1. **Given** the operator allows teams to set `cost-center`, **When** a covered Namespace is created or updated, **Then** the team webhook's `cost-center` value is stored.
2. **Given** a team webhook that returns any change outside the allowed label keys, **When** `platform-gitops:namespace-sync` updates the Namespace, **Then** none of that webhook's changes apply, the platform's update succeeds, and the violation is reported.
3. **Given** a team webhook that denies or times out on a Namespace, **When** the platform raises its Pod Security level, **Then** the update succeeds and the denial or failure is surfaced as a warning and in audit.

### Edge Cases

- **Policy service blocks its own restart**: the service's namespace is covered and the service is down with `failurePolicy: Fail`. On-call pauses the config, then restarts it.
- **Slow webhooks stack up**: many slow webhooks cover one namespace. The total time budget (FR-027) caps the delay; exhausting it is a call failure under each uncalled webhook's `failurePolicy`.
- **Dry-run requests**: webhooks not declaring themselves free of side effects follow existing cluster-level dry-run behavior.
- **DELETE requests**: the existing object is sent; no patch may be applied. Deletion of a Namespace object itself is not sent to namespaced webhooks.
- **Terminating namespace**: a team-scoped webhook elsewhere can still block content deletion; pausing or deleting that config resolves it, and platform admins can do either.
- **Label missing or empty**: a namespace without a non-empty team label belongs to no team; `scope: Team` is refused there.
- **Coverage data unavailable**: if the server cannot yet determine coverage (for example just after start), it refuses the affected request as retryable rather than skipping webhooks.
- **DNS changes after creation**: a hostname that later resolves to a forbidden address is refused at call time.
- **Unrelated edit with an expired pause**: accepted; an expired pause has no effect.
- **Two configs with the same webhook name**: kept distinct everywhere by namespace, kind, config and webhook name.

## Requirements *(mandatory)*

### Functional Requirements

**Configuration**

- **FR-001**: The system MUST offer two namespaced kinds in `admissionregistration.k8s.io/v1alpha1`, `NamespacedValidatingWebhookConfiguration` (`nvwc`) and `NamespacedMutatingWebhookConfiguration` (`nmwc`), whose webhook entries carry the same fields and validation as the cluster-level kinds, plus `scope` and `clientConfig.authSecretRef`. `namespaceSelector` MUST be rejected with a message pointing to `scope`.
- **FR-002**: `timeoutSeconds` MUST be 1-30 (default 10); `failurePolicy` MUST be `Fail` (default) or `Ignore`. A config MUST hold at most 10 webhooks. A namespace MUST hold at most 10 configs across both kinds, operator-adjustable.
- **FR-003**: The built-in `admin` role MUST gain create, update, patch and delete, and the built-in `view` role get, list and watch, on both kinds. Users MUST NOT be able to write status through these grants.
- **FR-004**: Platform guardrails MUST apply to writes of the new kinds, so platform teams can govern them with existing policy. Namespaced webhooks MUST NOT be called for writes of the new kinds.

**Coverage**

- **FR-005**: `scope: Namespace` (default) MUST cover only the home namespace.
- **FR-006**: `scope: Team` MUST cover every non-excluded namespace whose team label value equals the home namespace's, including namespaces created later, from their first request.
- **FR-007**: Creating a config with a `scope: Team` webhook, or changing the webhooks of such a config, MUST require that the requester holds an explicit permission for that team value, separate from any namespace role. The platform team grants it once per team; carrying the label MUST NOT be sufficient. The refusal MUST name the missing permission.
- **FR-008**: The authorized team value MUST be recorded by the system, not the user. Team coverage MUST stop while the home namespace's label differs from it.
- **FR-009**: Webhooks MUST be called for all matching requests in covered namespaces regardless of requester, including `system:masters`, subject only to pausing (FR-028) and the limits in FR-017 to FR-021.
- **FR-010**: Namespaces in the operator's excluded list (default `kube-system`, `kube-public`, `kube-node-lease`) MUST never be covered. Requests on cluster-scoped resources MUST never be sent, except CREATE and UPDATE of a covered Namespace object, for which the team label is read from the submitted object.

**Destinations**

- **FR-011**: A destination MUST be either an `https://` URL or a Service. Calls MUST always verify the server's TLS certificate, against `caBundle` if given and system roots otherwise.
- **FR-012**: A Service in the home namespace MUST be accepted. A Service in another namespace MUST be accepted only if the requester is already permitted to send requests to that Service through the API server (create on `services/proxy`), which `admin` in a `<team>-policy` namespace provides. This MUST be checked whenever a config's webhooks are created or changed.
- **FR-013**: Calls MUST NOT carry the API server's own identity or any operator-configured webhook client credentials. The cluster's own API endpoint MUST be refused as a destination in every form, including `kubernetes.default.svc`.
- **FR-014**: For URL destinations, connections to loopback, link-local (including cloud metadata), unspecified and multicast addresses MUST always be refused. Private address ranges MUST be refused unless the operator allows the range. The check MUST apply to the address actually connected to, on every call and redirect.
- **FR-015**: The system MUST follow at most 3 redirects, only to `https://` destinations that pass FR-013 and FR-014, and only where the redirect preserves the method and body (307, 308). Service destinations MUST NOT be redirected. Any other redirect is a call failure.
- **FR-016**: The review sent MUST be the standard `admission.k8s.io/v1` AdmissionReview, sent only to webhooks covering the request's namespace.

**Limits that keep platform guardrails intact**

- **FR-017**: Namespaced mutating webhooks MUST run before all cluster-level mutating policies and webhooks, so those process the team's output exactly as they would a user's submission. `reinvocationPolicy: IfNeeded` on a namespaced webhook MUST apply only to changes by other namespaced webhooks; namespaced webhooks MUST NOT run again after cluster-level mutation. Existing cluster-level reinvocation MUST be unchanged.
- **FR-018**: Namespaced mutating webhooks MUST NOT change ResourceQuotas, LimitRanges, Roles, RoleBindings, or any resource type the operator adds to that list. Namespaced validating webhooks may still examine these objects.
- **FR-019**: On Namespace objects, a namespaced mutating webhook MUST be able to change only labels whose keys the operator has allowed (default: none). The team label and all `kubernetes.io` and `k8s.io` label keys, including subdomains, MUST NOT be allowable. A response with any other change MUST be discarded whole.
- **FR-020**: On Namespace, ResourceQuota and LimitRange objects, a denial, invalid change or call failure from a namespaced webhook MUST NOT block the request, regardless of `failurePolicy`. It MUST be reported as a warning to the requester and in audit.
- **FR-021**: Operators MUST be able to list requester identities whose requests namespaced mutating webhooks do not alter, for identities that platform guardrails exempt or trust. Validating webhooks MUST still apply to them.
- **FR-022**: Validating webhooks at both levels, and all validating policies, MUST evaluate the final object. No namespaced config, response or pause may skip a platform guardrail or alter its decision.

**Credentials**

- **FR-023**: `authSecretRef` MUST send the referenced value as `Authorization: Bearer <value>`. A Secret in the home namespace MUST be accepted only if the requester may read that Secret, checked whenever the webhooks are created or changed.
- **FR-024**: A Secret in another namespace MUST be usable only if its publisher has declared, on the Secret itself, both which namespaces or team values may use it and which HTTPS URL prefixes may receive it. Team-value approval MUST only match configs whose home namespace holds a recorded authorization for that team (FR-007, FR-008). Approval MUST be checked on write and again before use. A refusal MUST NOT reveal whether the Secret exists.
- **FR-025**: For such a shared credential, server verification MUST use system roots or a CA the publisher declares, never the team's `caBundle`. On redirect, any credential MUST be sent only to the original host or, for shared credentials, another approved prefix.
- **FR-026**: Credential values MUST NOT appear in configs, status, events, errors, logs, metrics or audit. Changes to or removal of a Secret or its approval MUST take effect within 5 minutes. A missing or unapproved credential is a call failure; the call MUST NOT be made without it.

**Operations**

- **FR-027**: Namespaced webhook calls MUST add at most 30 seconds in total to one request, across both phases and any reinvocation. Load or failure of namespaced webhooks MUST NOT consume capacity reserved for calling cluster-level webhooks.
- **FR-028**: Setting `admission.k8s.io/paused-until` (RFC 3339, at most 30 minutes ahead) on a config MUST skip that config's webhooks, and nothing else, until that time. Pausing MUST require only ordinary update permission on the config, not the team permission of FR-007.
- **FR-029**: Rejections MUST show the webhook's message, and call failures the HTTP status with up to 1 KiB of response body or the connection/TLS error, each prefixed `<namespace>/<config>/<webhook>`. Remote text MUST have control characters and credential values removed.
- **FR-030**: Each config's status MUST show the covered-namespace count, last call time, and last error as time, webhook, category and HTTP status. Status and events MUST NOT include remote response text. Status MAY lag by up to 1 minute to limit write load.
- **FR-031**: Repeated failures MUST produce `WebhookCallFailed` or `WebhookTimeout` events on the config. Metrics MUST cover call duration, rejections by reason, and paused state, with series removed when their config is deleted.
- **FR-032**: Every namespaced webhook call or skip MUST produce an audit annotation, at metadata level, giving namespace, kind, config, webhook, round, outcome (allowed, denied, failed closed, failed open, not enforced, paused, or mutation withheld), and whether the object was mutated. For mutations it MUST also list the changed field paths, without values, truncated visibly at 4 KiB. The audit event's user MUST remain the requester.
- **FR-033**: Audit annotations MUST be recorded for every valid config name; identity belongs in the value, since a key built from the three names exceeds the platform's key length limit. Annotations supplied by a namespaced webhook in its response MUST NOT be copied into the audit event.
- **FR-034**: `kubectl` MUST support creating both kinds, describing them (coverage, pause, last error), and `kubectl admission pause`.
- **FR-035**: The feature MUST be controlled by the `NamespacedAdmissionWebhooks` gate, alpha and off by default. When off, stored configs MUST be retained and have no effect. The team label key (default `team`) and the limits, exclusions and allowances above MUST be operator settings.

### Key Entities

- **Namespaced webhook config** (validating or mutating): belongs to a namespace; holds up to 10 webhooks, an optional pause, a system-recorded authorized team value, and status.
- **Webhook entry**: name, scope, destination, optional credential reference, match rules, failure policy, timeout.
- **Team**: the set of namespaces sharing a team label value. The label gives membership (being covered), never authority (covering others).
- **Team coverage permission**: platform-issued, once per team; lets its holders write configs that cover that team.
- **Shared credential**: a Secret plus its publisher's declaration of allowed consumers and destinations.
- **Audit record**: per call or skip, who intervened and what was changed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin can go from no config to an enforced rule in their namespace in under 15 minutes with no platform-team action.
- **SC-002**: After one-time team onboarding, 100% of a team's new namespaces are covered from their first request with no config change.
- **SC-003**: In adversarial testing, 0 requests from a namespace reach a webhook of a team it does not belong to, and 0 credentials reach a destination their publisher or reader did not approve.
- **SC-004**: For an identical submitted object, every platform guardrail that rejects without the feature also rejects with it, under any combination of team configs, responses and pauses that leaves the object unchanged.
- **SC-005**: On-call can restore deploys blocked by their own team's webhook within 5 minutes, without platform help.
- **SC-006**: In a test of six failure types (wrong path, expired token, crashing service, untrusted certificate, unreachable host, timeout), developers identify the cause from the error alone in at least 90% of cases.
- **SC-007**: From the audit log alone, reviewers can attribute 100% of namespaced-webhook mutations to a config and webhook and list the fields changed (or see that the list was truncated).
- **SC-008**: Namespaces with no namespaced webhooks see less than 1 ms added request latency at the 99th percentile.
- **SC-009**: Halvard's team-authored cluster policies fall 70% within two quarters, and median time to enforcement for team rules falls from 9 working days to under 1 day.
- **SC-010**: All of Quillon's payments namespaces enforce at admission the PCI checks that run only in CI today.

## Assumptions

### Deviations from the PRD

| PRD | Conflict | Decision |
|-----|----------|----------|
| FR-4, §7: matching team label is enough to cover a team | Label values are chosen in self-service, auto-merged requests. Anyone could label a namespace `team=payments` and receive or alter all payments requests, Secrets included (breaks G6). | One-time, per-team platform grant (FR-007, FR-008). Not a per-policy queue. `scope: Namespace` still needs no grant. |
| FR-6, §7: any Secret, "no extra permission" | The API server would read any Secret in the cluster and send it to a server the team controls. | Requester must be able to read local Secrets; publisher approves consumers and destinations for shared ones (FR-023 to FR-026). |
| FR-11: a pause skips all admission webhooks | Lets a team turn off platform guardrails (breaks G2). | Pause affects only the annotated config (FR-028). **Parallax's need is not fully met**: their outages came from webhooks they did not own, and those still need the platform team. The "no deploy blocked > 15 minutes" metric is therefore limited to team-owned webhooks (SC-005). |
| FR-9: team mutations run after platform mutations | Teams could overwrite platform mutations, and one-shot platform webhooks would not run again (breaks G2). | Team mutations run first (FR-017). Teams' webhooks will not see platform-injected content while mutating, but validating webhooks will. |
| Story 6, FR-5: webhooks may change and block any Namespace write | Changes inherit the requester's identity. A change made during `namespace-sync` would pass Halvard's "only this account may change Pod Security labels" policy; a denial would veto platform tightening. | Operator-approved label keys only, and no veto over platform control objects (FR-018 to FR-020). |
| §7: a team webhook "adds no power they don't have" | Mutations run with the requester's authority, so a team could rewrite an administrator's RoleBinding or a request from an exempted account. | Protected resource types and operator-listed requesters (FR-018, FR-021). |
| FR-2: `service.namespace` may name any namespace, any URL host | Exposes other teams' services and control-plane-only addresses, with 1 KiB of the response returned. Existing client code also attaches the API server's own highly privileged identity for `kubernetes.default.svc`. | FR-012 to FR-014. Private-network policy services need one operator allowance. |
| FR-7: follow up to 3 redirects | Redirects can bypass destination checks and leak credentials and object contents. | FR-015, FR-025. |
| §10: `lastError` has the same text as FR-12 | Response text can echo Secret contents to `view` users, who cannot read Secrets, including across namespaces. | Structured cause only in status; full text to the requester (FR-029, FR-030). |
| §10: patches absent from audit, key built from names | Compliance could not see what changed under another user's name; long keys are silently dropped. | Field paths without values, identity in the value (FR-032, FR-033). Keeps payloads out of the pipeline Halvard pays for. |
| §6.2: URL calls use the `cluster` network path | In this repository only Service calls do; URL calls use the control-plane path. | Existing routing is kept, which makes FR-014 essential. |

### Open questions resolved

- **Names**: the long kind names stay for alpha, with short names `nvwc` and `nmwc`; API review may rename before beta.
- **Multiple team values per config**: out of scope for alpha.
- **Covered namespaces**: reported as a count, not names.
- **Latency budgets**: a fixed 30-second total per request (FR-027); no per-team budgets.
- **Namespaced CEL policies**: out of scope, as are a UI and letting teams pause cluster-level webhooks.

### Other assumptions and dependencies

- On-call engineers who hold only `edit` need `admin`, or a narrower role allowing config updates, to pause. `edit` is not widened, because the same right would let its holders redirect webhook traffic.
- Permission checks on destinations, local Secrets and team coverage happen when webhooks are written. Revoking a person's permission does not disable configs they already wrote; platform or team admins delete those. Shared-credential approval is rechecked continuously.
- GitOps accounts that apply configs need the same permissions as a human author.
- Whoever creates a namespace with a team's label opts that namespace into the team's webhooks. The platform's existing control over changing Namespace labels remains in place.
- Operators list in FR-021 any identities their policy engine exempts; the system cannot discover those itself.
- Teams' webhooks receive full objects, including Secret data, and standard requester information. Sending this to a hosted vendor is the team's data-handling decision.
- Existing admission, authorization, audit and egress mechanisms are reused. Exact field names, permission names, declaration format and operator setting names not given in the PRD are left to planning and API review.
