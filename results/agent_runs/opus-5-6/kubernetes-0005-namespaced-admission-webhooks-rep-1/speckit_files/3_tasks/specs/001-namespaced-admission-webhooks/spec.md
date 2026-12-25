# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks`

**Created**: 2026-12-25

**Status**: Draft

**Input**: PRD "Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`)": let the team that owns a set of namespaces plug its own validating and mutating webhooks into the API server for those namespaces, without a cluster-admin ticket and without waiting for the platform team's policy release train. Alpha in v1.39 behind `NamespacedAdmissionWebhooks`, off by default.

## Overview

Admission webhooks are configurable only by cluster administrators today, so every team-specific rule queues behind the platform team. This feature lets a team admin register webhooks for the team's own namespaces.

Three properties bound everything below:

- **Platform guardrails are unchanged.** Nothing a team configures disables, skips or outranks cluster-level policy.
- **Bounded blast radius.** A team's webhook sees and affects only requests for namespaces that team is authorized to cover.
- **No borrowed authority.** The API server makes calls, reads credentials and applies patches on a team's behalf. None of that may give the team something it could not obtain with its own permissions.

Where the PRD's mechanism conflicts with these properties, this spec keeps the goal and changes the mechanism. Each such change is listed under [Deviations from the PRD](#deviations-from-the-prd).

**Terms**: a *config* is an object of either new kind. A *namespaced webhook* is one entry in a config. The *config writer* is the authenticated user creating or updating a config. The *team value* is the value of a namespace's team label.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce a team rule in one namespace (Priority: P1)

A team admin registers the team's policy service as a validating webhook for Pods and Deployments in a namespace they administer, using the `admin` role they already have.

**Why this priority**: This is the smallest slice that removes the policy queue. Everything else extends it.

**Independent Test**: With only `admin` in one namespace, create a validating config pointing to a Service there. Confirm that violating requests are rejected in that namespace and unaffected elsewhere.

**Acceptance Scenarios**:

1. **Given** a user with `admin` in `payments-prod`, **When** they create a validating config there, **Then** it is accepted and applies to later matching requests without platform involvement.
2. **Given** that config, **When** any requester (user, CI account, controller or GitOps tool) submits a matching violating object in `payments-prod`, **Then** the request is rejected.
3. **Given** that config, **When** the same object is submitted in a namespace the config does not cover, **Then** the webhook is not called.
4. **Given** a user with only `edit` or `view`, **When** they try to create, change or delete a config, **Then** they are denied; both can read it.
5. **Given** a cluster-level policy that rejects an object, **When** the team's webhook allows it, **Then** the request is still rejected.
6. **Given** a config writer who cannot read Secrets in the namespace, **When** they create a config whose rules match Secrets, **Then** the write is denied and names the missing permission.

---

### User Story 2 - Cover all of a team's namespaces with one config (Priority: P1)

A team admin writes one config with `scope: Team`. It covers every namespace carrying the team's label value, including namespaces created later.

**Why this priority**: Teams own 10–40 namespaces, and per-namespace copies are the main usability objection. It is also the largest isolation risk, because the team label is supplied in self-service namespace requests.

**Independent Test**: Grant a user the right to act for team `payments`, create one Team-scoped config, then create a new `payments` namespace and confirm coverage of its first request. Repeat as a user without the grant and confirm refusal.

**Acceptance Scenarios**:

1. **Given** a config writer authorized for team `payments`, **When** they create a Team-scoped config in a `payments` namespace, **Then** it covers all namespaces labelled `team: payments`.
2. **Given** that config, **When** a new `payments` namespace is created, **Then** the namespace creation itself and the first request inside it are covered.
3. **Given** a user who self-serves a new namespace labelled `team: payments` and is `admin` only there, **When** they create a Team-scoped config, **Then** the write is denied, and no request from any other `payments` namespace reaches their webhook.
4. **Given** an accepted Team-scoped config, **When** its own namespace is relabelled from `payments` to `identity`, **Then** it does not cover any `identity` namespace until a writer authorized for `identity` updates it.
5. **Given** a namespace on the operator's excluded list that carries a team label, **When** a request is made in it, **Then** no namespaced webhook is called.

---

### User Story 3 - Default and inject with a team mutating webhook (Priority: P2)

A team registers a mutating webhook that injects its egress sidecar and sets default resource requests.

**Why this priority**: High demand, but teams get value from validation alone first.

**Independent Test**: Register a mutating config, create a Pod, and confirm that the stored Pod has the team's changes and that cluster-level validation judged the changed Pod.

**Acceptance Scenarios**:

1. **Given** both cluster-level and namespaced mutating webhooks, **When** a matching Pod is created, **Then** cluster-level mutation runs first and the team webhook receives its output.
2. **Given** a namespace enforcing the `restricted` Pod Security level, **When** a team webhook makes a compliant Pod privileged, **Then** the request is rejected as it would be if submitted that way directly.
3. **Given** a requester on the operator's mutation-exempt list, **When** they create an object in a covered namespace, **Then** namespaced mutating webhooks are not called and namespaced validating webhooks are.
4. **Given** a team webhook that changed another user's request, **When** a compliance reviewer reads the audit event, **Then** they can see which config and webhook changed it and which fields changed, without the values.
5. **Given** a rule matching ResourceQuota, LimitRange, Role or RoleBinding, **When** the config is created, **Then** it is rejected with a message naming the protected resource.

---

### User Story 4 - Call a hosted policy engine with a credential (Priority: P2)

A team points its webhook at a vendor's HTTPS endpoint and references a Secret holding the bearer token. The platform team can also share one vendor credential with many teams.

**Why this priority**: Three design partners use hosted engines and cannot adopt without this. It also carries the most sensitive data.

**Independent Test**: Call an authenticated endpoint with a Secret from the config's namespace, then with a shared Secret from another namespace. Confirm that the shared credential cannot be sent to any destination its owner did not approve.

**Acceptance Scenarios**:

1. **Given** a Secret in the config's namespace that the writer may read, **When** a matching request arrives, **Then** the webhook receives the Secret value as a bearer token.
2. **Given** a shared Secret whose owner approved destination `policy.vendor.example` for all namespaces, **When** a team references it with that destination, **Then** calls succeed without the team having read access to the Secret.
3. **Given** the same shared Secret, **When** a team references it with its own server as the destination, **Then** the credential is not sent and the error says the destination is not approved.
4. **Given** a Secret in another namespace with no sharing approval, **When** a config references it, **Then** the credential is not sent and the error does not reveal whether the Secret exists.
5. **Given** a hosted endpoint that redirects to a regional endpoint, **When** the redirect target is an allowed HTTPS destination, **Then** the review is delivered there intact, and the credential goes with it only if that host is approved for the credential.
6. **Given** a config whose URL, redirect or Service resolves to a loopback, link-local, cloud metadata or API server address, **When** a matching request arrives, **Then** no connection is made to it.

---

### User Story 5 - Recover from a team webhook outage (Priority: P2)

At 03:00 the team's webhook is timing out and deploys are blocked. A team admin pauses that config for 15 minutes, deploys, and fixes the webhook.

**Why this priority**: Without self-service recovery, teams trade a policy queue for an incident queue.

**Independent Test**: Make a fail-closed webhook unreachable, pause its config, and confirm the next deploy succeeds while a cluster-level webhook covering the same request is still called.

**Acceptance Scenarios**:

1. **Given** a fail-closed namespaced webhook that times out, **When** a team admin pauses its config, **Then** matching requests stop calling it within 5 seconds.
2. **Given** a paused config, **When** a request also matches cluster-level webhooks, cluster-level policies, Pod Security or another namespaced config, **Then** all of those still apply.
3. **Given** a pause that expires, **When** the next matching request arrives, **Then** the webhook is called again with no further action.
4. **Given** a pause time more than 30 minutes ahead or not a valid time, **When** it is submitted, **Then** the write is rejected with the permitted format and range.
5. **Given** a namespaced webhook that would reject everything, **When** a team admin edits, pauses or deletes a config, **Then** no namespaced webhook can block that action.

---

### User Story 6 - Understand a rejection or failure (Priority: P2)

A developer whose apply is rejected learns which team webhook was responsible and why, without API server logs.

**Why this priority**: Without attribution, every rejection becomes a platform-team question.

**Independent Test**: Trigger a rejection, a wrong path, an expired token, a malformed response, a TLS failure and a refused connection. Confirm that each is distinguishable from the client error alone.

**Acceptance Scenarios**:

1. **Given** a webhook rejection, **When** the developer sees the error, **Then** it starts with `<namespace>/<config>/<webhook>` followed by the webhook's message.
2. **Given** a non-2xx or malformed response, **When** the call fails closed, **Then** the requester sees the HTTP status and at most the first 1 KiB of the body.
3. **Given** a connection or TLS failure, **When** the call fails closed, **Then** the requester sees the connection or TLS error text.
4. **Given** a response body that echoes the bearer token, **When** the error is produced, **Then** the token is redacted.
5. **Given** a user with only `view`, **When** they read the config's status, **Then** they see the failure category, HTTP status, webhook and time, but no response body or object content.

---

### User Story 7 - Stamp ownership labels on the team's namespaces (Priority: P3)

A team's webhook sets `cost-center` and `data-classification` on its Namespace objects.

**Why this priority**: Valuable to one design partner. Namespace labels also select platform policy, so the safe version is deliberately narrow.

**Independent Test**: Approve the two label keys, register a mutating config matching `namespaces`, and update a covered namespace. Confirm that those labels are set and that any other change is discarded.

**Acceptance Scenarios**:

1. **Given** the operator approved both keys, **When** a covered namespace is created or updated, **Then** the webhook's values for them are stored.
2. **Given** the platform's label-sync account updates a namespace, **When** a team webhook also returns a change to `pod-security.kubernetes.io/enforce`, the team label or a finalizer, **Then** none of that webhook's changes are applied, the platform's update succeeds, and the discard is reported as a warning and audited.
3. **Given** a team webhook that is down or denies the request, **When** the platform updates a covered Namespace object, **Then** the update succeeds.
4. **Given** no approved keys, **When** a config matching `namespaces` is created, **Then** it is rejected with a message naming the operator setting.

---

### Edge Cases

- **Team label missing or empty**: a Team-scoped config cannot be created in such a namespace. Namespaces without the label are never matched, not even with each other.
- **Team label changed on a namespace**: the update is covered if either the old or the new value is covered, so relabelling cannot evade a guardrail. Later requests use the new value.
- **Namespace just created**: if coverage cannot be read from local state, it is confirmed against current stored state. If it still cannot be determined, the request fails with a retriable error and is not silently admitted.
- **Webhook backend runs in a covered namespace**: a fail-closed webhook can block its own recovery. Pause, edit and delete always remain available.
- **Namespace being deleted**: deletions inside a terminating namespace do not call namespaced webhooks, so a dead webhook cannot strand the namespace.
- **DNS answer changes between write and call**: destination checks apply to the address actually connected to.
- **ExternalName Service**: held to the same destination rules as a URL.
- **`service: default/kubernetes`**: rejected. Cluster-level webhooks use the API server's own identity for this target today; namespaced webhooks must never do so.
- **Webhook named like a platform component** (e.g. `pod-security.kubernetes.io`): audit entries it supplies cannot take or suppress that component's audit keys.
- **Shared GitOps account applies configs for many teams**: write-time checks evaluate that account. Platforms running a cluster-admin GitOps tool must restrict who can submit configs through it.
- **Config writer later loses access**: existing configs keep working, as with other objects. Removing the config is the remedy.
- **Shared Secret deleted, rotated or no longer approved**: takes effect within 5 minutes. After that, calls fail according to `failurePolicy`.
- **Pause annotation later than the limit reaches storage some other way**: the config is treated as not paused.
- **Feature disabled, then re-enabled**: stored configs are ignored while off and apply again when on.

## Requirements *(mandatory)*

### Functional Requirements

#### Configuration objects

- **FR-001**: The system MUST provide two namespaced kinds in `admissionregistration.k8s.io/v1alpha1`, `NamespacedValidatingWebhookConfiguration` (short name `nvwc`) and `NamespacedMutatingWebhookConfiguration` (`nmwc`), available only when `NamespacedAdmissionWebhooks` is enabled.
- **FR-002**: Webhook entries MUST support the cluster-level fields `name`, `clientConfig`, `rules`, `objectSelector`, `matchConditions`, `failurePolicy`, `timeoutSeconds`, `sideEffects`, `admissionReviewVersions` and, for mutating, `reinvocationPolicy`, with the same meaning and validation unless stated here. They add `scope` and `clientConfig.authSecretRef`. `namespaceSelector` MUST NOT be accepted.
- **FR-003**: `clientConfig` MUST contain exactly one of `url` (HTTPS only; no user info, query or fragment) or `service`. `caBundle` is optional; system roots apply when omitted. TLS verification MUST NOT be possible to disable.
- **FR-004**: `timeoutSeconds` MUST be 1–30 (default 10). `failurePolicy` MUST be `Fail` (default) or `Ignore`.
- **FR-005**: The system MUST allow at most 10 configs per namespace, counting both kinds together (operator-adjustable), and at most 10 webhooks per config. Team-scoped configs MUST additionally be limited to the same number per team value across all namespaces. A write over a limit MUST be rejected naming the limit.
- **FR-006**: Every change to a config's `webhooks` MUST re-evaluate all write-time authorization in this spec against the user making the change. Changes to metadata only, including pausing, MUST NOT require it.

#### Coverage

- **FR-007**: `scope` MUST be `Namespace` (default; covers only the config's namespace) or `Team` (covers namespaces with the same non-empty team value).
- **FR-008**: Writing a Team-scoped webhook MUST require the config writer to hold a dedicated permission for that specific team value. The platform grants it once per team through normal RBAC. Holding `admin` in a namespace that carries the label MUST NOT be sufficient.
- **FR-009**: The system MUST record the team value that was authorized. Team coverage MUST apply only while the config's namespace still carries that value. Users MUST NOT be able to set or alter the record.
- **FR-010**: A Team-scoped config MUST cover a new namespace from its creation request onward, with no per-namespace action.
- **FR-011**: Coverage MUST NOT depend on who makes the request, except for FR-024. Requests from `system:masters` are not exempt.
- **FR-012**: Namespaces on the operator's excluded list (default `kube-system`, `kube-public`, `kube-node-lease`) MUST never be covered, and configs MUST NOT be creatable in them.
- **FR-013**: Cluster-scoped resources other than Namespace objects (FR-025) MUST never be sent to a namespaced webhook.
- **FR-014**: Config writers MUST be authorized, in the config's namespace, to `get` every resource their rules match and, for mutating webhooks, also to `create` and `update` it. A wildcard rule requires the equivalent wildcard permission. `namespaces` is governed by FR-025 instead.
- **FR-015**: Namespaced webhooks MUST NOT be called for these protected resources, and rules naming them MUST be rejected: `admissionregistration.k8s.io` kinds, authentication and authorization reviews, service account token requests, Roles, RoleBindings, ResourceQuotas and LimitRanges. Operators MUST be able to add to this list but not remove from it.
- **FR-016**: Deletions within a terminating namespace MUST NOT call namespaced webhooks.
- **FR-017**: If coverage cannot be determined, the request MUST fail with a retriable error and MUST NOT proceed uncovered.

#### Interaction with platform policy

- **FR-018**: Cluster-level webhooks, `ValidatingAdmissionPolicy`, `MutatingAdmissionPolicy` and Pod Security MUST apply to every request as they do without this feature. No config, annotation, response or failure of a namespaced webhook may skip or disable them.
- **FR-019**: Cluster-level mutation MUST run before namespaced mutation. `reinvocationPolicy: IfNeeded` MUST work across both sets, so a cluster-level webhook with that policy is reinvoked after a team change.
- **FR-020**: All validation, cluster-level and namespaced, MUST see the final object after all mutation.
- **FR-021**: Configs MUST themselves be subject to cluster-level admission, so that platform teams can restrict what teams register (for example, allowed destinations).

#### Limits on mutation

- **FR-022**: Namespaced mutation MUST NOT change an object's name, namespace, kind or UID, and MUST NOT change status subresources.
- **FR-023**: A patch that violates a mutation limit MUST be discarded whole and treated as a failed call under `failurePolicy`, except on Namespace objects (FR-027).
- **FR-024**: Operators MUST be able to list requesters (users and groups) whose requests namespaced webhooks may validate but not mutate. Documentation MUST tell operators to list every identity that cluster policy or Pod Security treats as exempt or specially trusted, because a team patch would otherwise be judged under that identity.

#### Namespace objects

- **FR-025**: Mutating configs MAY match CREATE and UPDATE of `namespaces`. Validating configs MUST NOT. Namespace subresources and deletion MUST never be sent.
- **FR-026**: On Namespace objects, a namespaced webhook MUST be able to change only labels whose keys are on an operator-approved list (default empty). The list MUST NOT accept the team label key or any key in the `kubernetes.io` or `k8s.io` domains, including subdomains. Documentation MUST warn against approving keys used by policy selectors.
- **FR-027**: A denial, failure or disallowed change from a namespaced webhook MUST NOT block a request on a Namespace object. The webhook's whole change is discarded, the requester receives a warning, and the outcome is audited.

#### Calling the webhook

- **FR-028**: Calls MUST NOT carry any API server credential or client identity, nor any credential configured for cluster-level webhooks. The only credential sent is the one named by `authSecretRef`. The API server's own Service MUST be rejected as a target.
- **FR-029**: A `service` in another namespace MUST require the config writer to be authorized to reach Services there through the API server (`create` on `services/proxy`), a permission `admin` in that namespace already includes.
- **FR-030**: The system MUST refuse to connect to loopback, link-local (including cloud metadata), unspecified, multicast and API server addresses. These MUST NOT be possible to allow.
- **FR-031**: For `url` targets, redirects and ExternalName Services, the system MUST also refuse private, cluster Service, Pod and node addresses unless the operator has allowed the range. Public addresses are allowed by default.
- **FR-032**: Destination checks MUST apply to the address actually connected to, on every connection and every redirect. If the address cannot be verified, the connection MUST be refused.
- **FR-033**: The system MUST follow at most 3 redirects, only to HTTPS and only those that preserve the method and body (307 and 308). Any other redirect is a failed call. `timeoutSeconds` MUST cover the whole chain.
- **FR-034**: The webhook MUST receive the standard `admission.k8s.io/v1` review, including full objects and `userInfo`. Documentation MUST state that rules matching Secrets send their contents to the endpoint.
- **FR-035**: Responses MUST be size-limited. An oversized response is a failed call.
- **FR-036**: Total time spent in namespaced webhooks MUST be capped at 30 seconds per request, across all configs and both phases. Webhooks not completed by then are treated as timed out under their `failurePolicy`.
- **FR-037**: Concurrent namespaced webhook calls MUST be limited per team (per namespace where there is no team value), so that one team's slow webhook cannot exhaust capacity serving others. Calls over the limit are treated as failed under `failurePolicy`.

#### Credentials

- **FR-038**: `authSecretRef` MUST name a Secret and key, defaulting to the config's namespace. The value is sent as `Authorization: Bearer <value>`.
- **FR-039**: For a Secret in the config's namespace, the config writer MUST be authorized to `get` that Secret.
- **FR-040**: A Secret in any other namespace MUST be usable only if its owner has declared on the Secret which namespaces may use it (named, or all) and which HTTPS hosts and ports may receive it. Without that declaration it MUST NOT be sent, even if the config writer can read it.
- **FR-041**: The sharing declaration MUST be enforced on every call, not only at write time. A team-supplied `caBundle` MUST NOT be accepted with a shared credential; the Secret's owner may declare a CA instead.
- **FR-042**: On a redirect to a different host or port, the credential MUST be dropped unless the Secret's declaration lists that destination. This applies to Secrets in the config's namespace too.
- **FR-043**: Credential values, sharing declarations and approvals MAY be cached for at most 5 minutes. A missing, unreadable or unapproved Secret is a failed call; the webhook MUST NOT be called without its credential.
- **FR-044**: Credential values MUST NOT appear in configs, status, events, errors, audit entries, metrics or logs, including when an endpoint echoes them. Errors about Secrets in other namespaces MUST NOT distinguish "missing" from "not shared".

#### Recovery

- **FR-045**: A team admin MUST be able to pause a config with the annotation `admission.k8s.io/paused-until` (RFC 3339, at most 30 minutes ahead at the time of writing). Until then, that config's webhooks are not called. Nothing else is skipped.
- **FR-046**: Invalid or out-of-range pause times MUST be rejected at write. Pauses MUST expire without action, and removing the annotation MUST end one early.
- **FR-047**: Each request that would have matched a paused config MUST record in its audit event that the config was skipped.
- **FR-048**: `kubectl admission pause -n <ns> <config> --for=<duration>` MUST set the pause and print its expiry. `kubectl create nvwc|nmwc` and readable `kubectl describe` output MUST be provided.

#### Errors, status and observability

- **FR-049**: Rejections and call failures shown to the requester MUST be prefixed `<namespace>/<config>/<webhook>`. Failures MUST include the HTTP status and at most the first 1 KiB of response body, or the connection or TLS error text. Non-printable content MUST be escaped.
- **FR-050**: Config status MUST show the count of covered namespaces, the last call time and the last error. The last error MUST contain only the webhook, failure category, HTTP status, connection or TLS error text, and time. It MUST NOT contain response bodies, webhook messages or object content. Events (`WebhookCallFailed`, `WebhookTimeout`) MUST follow the same rule.
- **FR-051**: Status updates MUST be rate-limited so that admission traffic does not cause a stored write per request.
- **FR-052**: Every namespaced webhook call MUST be recorded in the request's audit event at metadata level with namespace, config, webhook, whether it allowed, whether it mutated, and whether it failed open.
- **FR-053**: When a namespaced webhook mutates an object, the audit entry MUST also list the changed field paths, without values, up to a bounded size with truncation marked. Patch values MUST NOT be recorded.
- **FR-054**: Audit entries from this feature, including annotations returned by a webhook, MUST stay under a prefix reserved for namespaced webhooks, be attributed to the config, and be size-bounded. They MUST NOT collide with or suppress any other component's entries, and MUST be recordable for all valid object name lengths.
- **FR-055**: Metrics MUST report call duration, rejections and paused state per config. Series for deleted configs MUST be removed.

#### Permissions and rollout

- **FR-056**: The aggregated `admin` role MUST gain create, update, patch and delete on both kinds. The aggregated `view` role MUST gain get, list and watch. Neither may write status, and `admin` MUST NOT include the per-team permission from FR-008.
- **FR-057**: `NamespacedAdmissionWebhooks` MUST default to off. When off, no namespaced webhook is called and admission behaves exactly as before. Stored configs MUST survive disabling and re-enabling.
- **FR-058**: Operators MUST be able to set the team label key (default `team`), excluded namespaces, maximum configs, additional protected resources, mutation-exempt requesters, approved Namespace label keys and allowed private destination ranges.

### Key Entities

- **Namespaced validating / mutating config**: owned by a team and living in one of its namespaces. Holds up to 10 webhook entries, an optional pause time, and server-maintained status including the authorized team value.
- **Webhook entry**: what to match, where to call, coverage scope, failure behaviour and an optional credential reference.
- **Team**: the set of namespaces sharing a team label value. The label describes membership; it does not prove the right to act for the team.
- **Team permission**: a one-time RBAC grant from the platform allowing a subject to write Team-scoped webhooks for one team value.
- **Shared credential**: a Secret plus its owner's declaration of which namespaces may use it and which destinations may receive it.
- **Audit entry**: a per-call record of which webhook ran, its decision and which fields it changed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After one-time team onboarding, a team admin can put a new rule into force across all the team's namespaces in under 10 minutes with no action by anyone outside the team.
- **SC-002**: Design partners' time from proposal to enforcement for team rules falls from a median of 9 working days to under 1 day, and team-authored cluster policies fall by 70% within two quarters.
- **SC-003**: 100% of matching requests in covered namespaces are checked, including the first request in a newly created namespace.
- **SC-004**: In isolation testing, zero requests, objects or credentials from one team reach a webhook controlled by a user not authorized for that team, including when the attacker labels their own namespace with the victim's team value.
- **SC-005**: For every tested combination of team configuration, pause and webhook failure, an object that platform validation or Pod Security would reject is still rejected.
- **SC-006**: A team admin can unblock deploys stopped by the team's own webhook in under 2 minutes, and no team is blocked for more than 15 minutes by its own webhook's outage.
- **SC-007**: Developers can tell a policy rejection, wrong path, expired credential, crashed service and connection failure apart from the error alone in 100% of tested cases.
- **SC-008**: Compliance reviewers can identify the responsible webhook and the changed fields for 100% of team-made mutations, using only the audit log.
- **SC-009**: Requests in namespaces with no namespaced webhooks see less than 1 ms of added latency at the 99th percentile.
- **SC-010**: A team webhook that always times out causes no measurable increase in failed requests for other teams.

## Assumptions

### Deviations from the PRD

These change something the PRD states explicitly. Each needs confirmation from the PRD owners before the KEP; the spec is written as if confirmed.

| # | PRD says | This spec says | Why |
|---|----------|----------------|-----|
| D1 | FR-11: a pause skips admission webhook calls for the covered namespaces, whoever owns the webhook | A pause skips only the paused config (FR-045) | Otherwise a team admin could turn off platform guardrails at will, contradicting G2. **Consequence**: Parallax's three incidents involved webhooks the team did not own, and this feature does not solve those. |
| D2 | FR-4, §7: a matching team label is enough for `scope: Team` | A per-team grant is also required, given once (FR-008, FR-009) | The label is self-asserted in auto-merged namespace requests. Anyone could label a namespace `payments` and receive that team's Secrets. The grant is per team, not per policy, so it does not recreate the queue. |
| D3 | §7: `authSecretRef` needs no extra permission because the team never sees the value | Own-namespace Secrets need read access; others need the owner's declaration of consumers and destinations (FR-039 to FR-042) | The team chooses the URL, so it can have any Secret in the cluster sent to its own server. |
| D4 | FR-2: any URL host, any Service namespace | Internal addresses need operator approval, some are never allowed, and cross-namespace Services need existing access there (FR-029 to FR-032) | The API server can reach networks teams cannot, and FR-12 returns response bodies to the caller. Together they would let teams read internal endpoints. |
| D5 | FR-5, Story 6: webhooks may match and change Namespace objects freely | Only operator-approved labels can change, results never block, and validating configs are excluded (FR-025 to FR-027) | A team patch on the label-sync account's update could set the Pod Security level under that account's authority. A denial could stop the platform from tightening it. |
| D6 | §7: a webhook adds no power the team lacks | Rules are limited to resources the writer can access, plus a protected list and mutation-exempt requesters (FR-014, FR-015, FR-024) | Patches ride on other people's requests, including privileged ones, and are judged under the requester's identity. |
| D7 | §10: audit records only allowed/mutated | Changed field paths, pauses and fail-open are also recorded, still without values (FR-047, FR-052, FR-053) | The audit event names the requester as author. Without this, a reviewer would attribute the team's change to the wrong person. Omitting values keeps the PRD's volume and payload goals. |
| D8 | §6.4: `status.lastError` has the same text as the requester's error | Status omits response bodies and webhook messages (FR-050) | `view` can read status but deliberately cannot read Secrets, and those texts can echo object content. |
| D9 | §10: audit key `<namespace>.<config>.<webhook>` | Same information under a reserved prefix, exact key format left to planning (FR-054) | Audit key names are limited to 63 characters and dots make the PRD's format ambiguous. |
| D10 | §6.2: reuse the cluster-level client as is | Same TLS and service resolution, but no API server identity (FR-028) | That client uses the API server's own identity for the `kubernetes` Service and any credentials configured for cluster-level webhooks. |

### Known limitations to accept or revisit

- **Team mutation runs after platform mutation** (FR-019, as the PRD requires). A team webhook can therefore override a value set by a cluster-level *mutating* webhook that is not reinvoked. This is already true between cluster-level webhooks; anything mandatory must also be enforced by validation, which always sees the final object. Rollout documentation must say so.
- **The mutation-exempt list starts empty.** Until operators fill it in, a team patch to a specially trusted requester's object is judged under that requester's exemptions. Operators should set it before enabling the feature.
- **On-call staff with only `edit` cannot pause.** The PRD's on-call persona includes `edit`, but its permission model gives writes to `admin`. Pausing disables a guardrail, so it stays with `admin`; teams can bind a narrower role to on-call.

### Decisions on open questions

- **Names**: the PRD's kind names and short names are kept, subject to API review.
- **Multiple team values per config**: out of scope for alpha. Each value would need its own grant.
- **`status.coveredNamespaces`**: a count, which avoids size limits and disclosing namespace names.
- **Namespaced CEL policies**: out of scope.
- **Latency budgets**: `timeoutSeconds` plus the 30-second total cap (FR-036). No per-team budget in alpha.

### Other assumptions

- The PRD's non-goals apply: no replacement for cluster-level policy, no other cluster-scoped resources, no UI.
- Granting the per-team permission is part of existing team onboarding and can be automated by the platform.
- Changing the team label on an existing namespace remains a platform-controlled action; namespace `admin` does not include it.
- All calls, `url` and `service`, use the cluster network path as the PRD states. Cluster-level `url` webhooks use the control-plane path today, so planning must handle this difference.
- The alpha API version must be enabled along with the feature gate, as for other alpha APIs.
- The exact name of the team permission, the form of the sharing declaration, new setting names, the concurrency limit and the response size limit are left to planning and API review.
- The project constitution is an unfilled template, so repository contributor guidelines (`AGENTS.md`) are the governing constraints.
