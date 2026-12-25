# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`): let the team that owns a set of namespaces plug its own validating and mutating webhooks into the API server for those namespaces, without a cluster-admin ticket."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team registers a validating webhook for its namespaces (Priority: P1)

A team admin (for example Quillon payments) registers a validating webhook once, using only the access they already have in their namespaces. Every matching request in the covered namespaces is checked by that webhook, whoever sends it: users, CI service accounts, controllers and GitOps tools.

**Why this priority**: This is the core value: removing the cluster-admin ticket and the platform policy queue.

**Independent Test**: As a user with only namespace-admin rights, create a validating config in one namespace that rejects Pods from an unapproved registry. Confirm a user, a CI service account and a controller are all rejected in that namespace. Confirm an identical Pod in an uncovered namespace is admitted.

**Acceptance Scenarios**:

1. **Given** a namespace admin with no cluster-level rights, **When** they create, update and delete a namespaced validating config in their namespace, **Then** each operation succeeds without any cluster-admin action.
2. **Given** a config whose webhook rejects Pods, **When** any requester (user, service account, controller, GitOps tool, `system:masters`) creates a matching Pod in the covered namespace, **Then** the request is rejected.
3. **Given** a request that does not match the webhook's rules, object selector or match conditions, **When** it is made in the covered namespace, **Then** the webhook is not called.
4. **Given** a namespace with no namespaced configs, **When** requests are made in it, **Then** behavior is unchanged and no measurable latency is added.

---

### User Story 2 - One config covers all of a team's namespaces, including new ones (Priority: P1)

A team (for example Nordvik) writes a webhook once with team scope. It covers every namespace carrying the team's label, including namespaces created afterwards, from the moment they are created.

**Why this priority**: Teams own 10-40 namespaces. Per-namespace copies are not workable.

**Independent Test**: Create a team-scoped config. Create a new namespace labelled for that team. Immediately send a matching request in it and confirm the webhook is called. Relabel a namespace out of the team and confirm it is no longer covered.

**Acceptance Scenarios**:

1. **Given** a config with team scope in namespace `payments`, **When** a request is made in any namespace whose team label value is `payments`, **Then** the webhook is called.
2. **Given** a namespace created after the config, **When** its first request is made, **Then** the webhook is already in effect.
3. **Given** a config with namespace scope (the default), **When** a request is made in another namespace of the same team, **Then** the webhook is not called.
4. **Given** the namespaces `kube-system`, `kube-public` or `kube-node-lease` (the default exclusion list), **When** a team-scoped config would otherwise cover them, **Then** they are never covered.
5. **Given** a team-scoped config, **When** the config's own namespace or its team label does not establish membership of that team (see FR-008), **Then** the config covers nothing beyond what that membership allows.

---

### User Story 3 - Team mutating webhook applies defaults on top of platform output (Priority: P2)

A team registers a mutating webhook that injects a sidecar and sets default resource requests. It runs after the platform's mutation, so platform defaults do not overwrite team defaults, and re-invocation works across both sets.

**Why this priority**: Second half of the feature, but depends on the same coverage mechanism as Story 1.

**Independent Test**: With a cluster-level mutating webhook and a team mutating webhook that set the same field, create an object and confirm the team value wins. Confirm re-invocation happens when a later mutation requires it.

**Acceptance Scenarios**:

1. **Given** cluster-level and namespaced mutating webhooks both match, **When** a request is made, **Then** cluster-level mutating webhooks and mutating admission policies run first and namespaced ones run after.
2. **Given** a webhook with `reinvocationPolicy: IfNeeded`, **When** another webhook in either set modifies the object after it ran, **Then** it is re-invoked as cluster-level webhooks are today.
3. **Given** the validating phase, **When** it runs, **Then** cluster-level validating webhooks, validating admission policies, Pod Security Admission and namespaced validating webhooks all see the same final object.

---

### User Story 4 - Call a hosted policy engine with a credential (Priority: P2)

A team calls an HTTPS policy service anywhere, including with a bearer token. A platform team can share one vendor credential with all teams without teams ever seeing its value.

**Why this priority**: Hosted engines are used by three partners. The credential-sharing flow is the sensitive part of the feature.

**Independent Test**: Configure a webhook with a URL and a credential reference. Confirm the service receives `Authorization: Bearer <value>`. Confirm no team-visible object contains the value. Confirm a reference to a credential its owner has not shared is refused.

**Acceptance Scenarios**:

1. **Given** a config with an `https://` URL and a reference to a Secret in its own namespace, **When** the webhook is called, **Then** the service receives the Secret's value as a bearer token.
2. **Given** a Secret in a platform namespace whose owner has explicitly shared it with a team's namespace and a named destination, **When** the team's config references it with that destination, **Then** the call succeeds and the team cannot read the value.
3. **Given** a Secret whose owner has not shared it with the referencing namespace or destination, **When** a config references it or the webhook is called, **Then** the reference is refused with a message saying who must grant it, and nothing is sent.
4. **Given** the service answers with a redirect, **When** the redirect target is on the same host and uses `https://`, **Then** up to 3 redirects are followed; a redirect to a different host or to plain `http://` is not followed and the bearer value is never sent to it.
5. **Given** the Secret is rotated, **When** up to 5 minutes pass, **Then** calls use the new value.

---

### User Story 5 - Developer understands a rejection or failure (Priority: P2)

A developer whose apply is rejected sees which team webhook rejected it and why. When the call itself fails, they see enough detail to tell a wrong path from an expired token from a crashing service, without asking for API server logs.

**Why this priority**: Without this the platform team still becomes the debugging queue.

**Independent Test**: Trigger a rejection, a 404, a 401, a malformed response and a dial/TLS error. Check each message and the config status.

**Acceptance Scenarios**:

1. **Given** a webhook rejects a request, **When** the user sees the error, **Then** it is the webhook's message prefixed with `<namespace>/<config>/<webhook>`.
2. **Given** a call fails with a non-2xx status, **When** the user sees the error, **Then** it contains the HTTP status and the first 1 KiB of the response body.
3. **Given** a call fails with a malformed response or a dial/TLS error, **When** the user sees the error, **Then** it contains the failure text.
4. **Given** any failure, **When** a viewer reads the config status, **Then** the last call time and last error (same text) are shown, and neither contains a credential value.

---

### User Story 6 - Team on-call unblocks deploys during a webhook outage (Priority: P2)

At 03:00 a webhook is timing out. The team on-call pauses the team's namespaced webhooks for up to 30 minutes with one command, and deploys go through.

**Why this priority**: Fail-closed webhooks otherwise make a team's outage a platform ticket.

**Independent Test**: Make a webhook time out. Confirm deploys fail. Pause the config. Confirm deploys pass at once, then resume when the pause expires.

**Acceptance Scenarios**:

1. **Given** a config with a valid pause time at most 30 minutes ahead, **When** a request is made in a namespace the config covers, **Then** the namespaced webhooks of that config are skipped.
2. **Given** a pause time more than 30 minutes ahead, in the past, or malformed, **When** it is set, **Then** it is rejected with a message stating the limit.
3. **Given** an active pause, **When** a request is made, **Then** cluster-level webhooks, admission policies and Pod Security Admission still apply exactly as without the pause (see FR-020).
4. **Given** a namespaced webhook that matches the config objects themselves, **When** the admin edits or pauses the config, **Then** the edit is never blocked by any namespaced webhook.
5. **Given** the team admin runs the pause command with a duration, **When** it completes, **Then** the annotation is set to now plus that duration, and a duration over 30 minutes is refused.

---

### User Story 7 - Webhook stamps labels on team Namespace objects (Priority: P3)

A team's webhook adds `cost-center` and `data-classification` labels to the team's Namespace objects, so teams stop filing tickets for them.

**Why this priority**: Nice to have, and it touches the platform-controlled Namespace object, so it needs guard rails.

**Independent Test**: Create a Namespace in a covered team. Confirm the webhook can add team-owned labels. Confirm it cannot change Pod Security labels or the team label.

**Acceptance Scenarios**:

1. **Given** a covered Namespace is created or updated, **When** a namespaced webhook matches `namespaces`, **Then** it is called, with the Namespace treated as a request in itself.
2. **Given** a namespaced mutating webhook returns a change to a `pod-security.kubernetes.io/*` label or to the team label, **When** the response is applied, **Then** the request is rejected with a message naming the label and webhook.
3. **Given** a platform ServiceAccount updates only Pod Security labels, **When** the request is made, **Then** namespaced webhooks neither see nor can block it (see FR-016).

---

### Edge Cases

- A webhook with `failurePolicy: Fail` that is unreachable blocks matching requests in covered namespaces. Recovery is Story 6. Cluster-level webhooks are not affected by the team's configuration.
- A team-scoped config whose namespace is deleted: it is deleted with the namespace, so coverage ends with it.
- A namespace's team label is changed or removed: coverage follows the new label on the next request.
- Namespace CREATE/UPDATE: the label in the incoming object decides coverage for that request. For other requests, the stored label does.
- Two configs, in different namespaces, cover the same request: webhooks are called in a documented, deterministic order (by config name, ties broken by namespace, then webhook name).
- A namespace reaches its config limit: further creates are refused with a message stating the limit.
- A config references a Secret or key that does not exist: calls fail with a failure naming the missing reference (not the value) and follow the webhook's `failurePolicy`.
- A webhook returns patches that fail to apply: handled like cluster-level webhooks.
- The feature gate is turned off: no namespaced calls are made, stored configs remain and are ignored; turning it on again restores them.
- A webhook response body contains the credential value (an echo): it must be redacted from the user-visible error and the status.
- The API server cannot yet determine a namespace's team label (state not synced): requests are not admitted by default-allow; they follow each webhook's `failurePolicy`.

## Requirements *(mandatory)*

### Functional Requirements

**API**

- **FR-001**: The system MUST provide two namespaced kinds, `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration`, in `admissionregistration.k8s.io/v1alpha1`, with short names `nvwc` and `nmwc`. Each webhook entry MUST support `name`, `clientConfig`, `rules`, `objectSelector`, `matchConditions`, `failurePolicy`, `timeoutSeconds`, `sideEffects`, `admissionReviewVersions`, and (mutating only) `reinvocationPolicy`, plus `scope` and an optional credential reference in `clientConfig`. A namespace selector MUST NOT be accepted.
- **FR-002**: `clientConfig` MUST take exactly one of an `https://` `url` or a `service` (namespace, name, path, port). `caBundle` MUST be optional, with system trust roots used when omitted.
- **FR-003**: `timeoutSeconds` MUST accept 1-30 (default 10). `failurePolicy` MUST be `Fail` (default) or `Ignore`. The limits are 10 webhooks per config and 10 configs per namespace (operator-adjustable, see FR-021).
- **FR-004**: A config MUST be rejected at creation if it is invalid, with a message naming the field.

**Coverage**

- **FR-005**: `scope` MUST be `Namespace` (default), covering the config's own namespace, or `Team`.
- **FR-006**: `Team` scope MUST cover every namespace whose team label value equals the config's namespace name, including namespaces created later. The team label key is operator-configurable (default `team`).
- **FR-007**: A webhook MUST be called for every request in a covered namespace that matches its rules, object selector and match conditions, regardless of requester, including `system:masters`. A CREATE or UPDATE of a covered Namespace object counts as a request in that namespace.
- **FR-008**: `Team` scope MUST only take effect if the config's own namespace carries the team label with a value equal to its own name. This stops a user who creates an arbitrarily named namespace from claiming a team name that belongs to another group. The way namespaces are created and labelled remains the operator's responsibility (see Assumptions).
- **FR-009**: The namespaces on the operator's excluded list (default `kube-system`, `kube-public`, `kube-node-lease`) MUST never be covered.
- **FR-010**: A webhook MUST only ever receive requests for namespaces it covers.
- **FR-011**: Requests that create, update or delete the namespaced configs themselves, and the cluster-level webhook configuration kinds, MUST NOT be sent to namespaced webhooks, so a team cannot lock itself out of fixing its configuration.

**Calling a webhook**

- **FR-012**: Calls MUST use the same service resolution, TLS handling and network path as cluster-level webhook calls.
- **FR-013**: A credential reference MUST name a Secret, a key, and optionally a namespace (default: the config's namespace). The Secret value MUST be sent as `Authorization: Bearer <value>` and MUST NOT appear in any config, status, event, metric, audit annotation, error message or log.
- **FR-014**: A Secret in a namespace other than the config's MUST be usable only if its owner has explicitly shared it, naming the referencing namespaces (or teams) and the destinations (hosts or services) it may be sent to. Otherwise the reference MUST be refused, with a message stating who can grant it. Mere permission to create a config MUST NOT grant use of any Secret outside the config's own namespace.
- **FR-015**: The API server MUST follow at most 3 redirects, only to `https://` targets on the same host as the configured URL. It MUST NOT send the bearer value to any other host.
- **FR-016**: The review sent MUST be the standard `admission.k8s.io/v1` review, including user info, object, old object, options and dry-run. Namespace requests that change only `pod-security.kubernetes.io/*` labels MUST NOT be sent to namespaced webhooks and MUST NOT be blockable by them.
- **FR-017**: By default, calls to loopback, link-local and cloud metadata addresses MUST be refused for namespaced webhooks, and the operator MUST be able to restrict destinations further. Error output MUST NOT turn a team into a way to read arbitrary internal endpoints beyond the bounded text in FR-022.

**Ordering and platform guardrails**

- **FR-018**: In the mutating phase, cluster-level mutating webhooks and mutating admission policies MUST run first, then namespaced mutating webhooks. Re-invocation MUST work across both sets.
- **FR-019**: In the validating phase, cluster-level validating webhooks, validating admission policies, Pod Security Admission and namespaced validating webhooks MUST all evaluate the final object, with none able to disable or alter another's decision.
- **FR-020**: Nothing a team configures, including a pause, MUST change what cluster-level webhooks, admission policies or Pod Security Admission decide. A namespaced mutation that changes a Pod Security label or the team label on a Namespace MUST be rejected.

**Operations**

- **FR-021**: The operator MUST be able to set the team label key, the excluded namespaces and the per-namespace config limit, and MUST be able to enable the feature with a single alpha feature gate (default off). Disabling it MUST stop all calls and keep stored configs.
- **FR-022**: A rejection MUST show the webhook's message prefixed with `<namespace>/<config>/<webhook>`. A failed call MUST show the HTTP status and the first 1 KiB of the response body, or the dial/TLS error text.
- **FR-023**: A config MUST expose in its status the number of covered namespaces, the last call time and the last error (same text as FR-022). Repeated failures and timeouts MUST emit events on the config.
- **FR-024**: A team admin MUST be able to set `admission.k8s.io/paused-until` (RFC3339, at most 30 minutes ahead) on a config. Until then, the namespaced webhooks of that config MUST be skipped in the namespaces it covers. A convenient command, `kubectl admission pause -n <ns> <config> --for=<duration>`, MUST set it. Creating configs MUST also be possible with `kubectl create nvwc|nmwc`, and `describe` MUST show the config's coverage and status.
- **FR-025**: The system MUST emit the metrics: admission duration (by namespace, config, webhook, type, rejected), rejection count (by namespace, config, reason) and paused state (by namespace, config).
- **FR-026**: Each namespaced webhook call MUST add one audit annotation of the form `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>` recording whether it allowed and whether it mutated. Patches MUST NOT be copied into the audit annotations. The audit event's user MUST remain the requester.

**Permissions**

- **FR-027**: Namespace admins MUST get create, update, patch and delete on both kinds, and namespace viewers MUST get get, list and watch (including status), through the standard aggregated roles. Namespace editors get read access only.

### Key Entities

- **Namespaced webhook configuration** (validating, mutating): a namespaced object holding up to 10 webhook entries and a status. Annotated with an optional pause time.
- **Webhook entry**: name, endpoint, match rules, failure policy, timeout, scope, optional credential reference.
- **Scope**: namespace-only or team-wide.
- **Team**: a set of namespaces sharing a team label value, identified by the namespace named like that value.
- **Credential reference**: pointer to a Secret value, subject to the owner's sharing grant.
- **Sharing grant**: the owner's statement of which namespaces and destinations may use a Secret.
- **Pause**: time-limited skip of a config's own namespaced webhooks.
- **Coverage status**: covered namespace count, last call time and last error.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin with no cluster-level rights can go from nothing to an enforced team webhook in under 15 minutes, with no ticket.
- **SC-002**: A new namespace carrying a team's label is covered by that team's webhooks on its first request, in 100% of tests.
- **SC-003**: In tests with a team webhook that rejects everything, requests from users, service accounts, controllers, GitOps tools and `system:masters` are all rejected in covered namespaces, and none are in uncovered ones.
- **SC-004**: With every kind of team configuration, including an active pause, the decisions of cluster-level webhooks, admission policies and Pod Security Admission are identical to those without the feature, in 100% of tests.
- **SC-005**: A team can unblock its own deploys within 2 minutes of a namespaced webhook outage starting, and no team deploy is blocked for more than 15 minutes by its own namespaced webhook.
- **SC-006**: A developer can tell a rejection, a wrong path, an expired token and an unreachable service apart from the error alone in at least 95% of reviewed cases, without API server logs.
- **SC-007**: The credential value is never found in any API object, event, metric, audit event, log or error output in security tests, and a team cannot make a call that uses a credential its owner did not share, in 100% of tests.
- **SC-008**: For namespaces with no namespaced configs, the added admission latency is under 1 ms at the 99th percentile.
- **SC-009**: One team config covers 40 namespaces with no per-namespace copies.

## Assumptions

- Alpha only; the API is `v1alpha1`, disabled by default, no storage migration. Disabling the gate leaves stored configs in place.
- Out of scope: namespaced CEL policies, webhooks on cluster-scoped kinds other than the team's own Namespace objects, and any UI.
- The PRD's open questions are resolved for alpha as follows: the long kind names and `nvwc`/`nmwc` short names stay; `Team` scope takes one label value; `coveredNamespaces` is a count; per-team latency budgets are not added and `timeoutSeconds` is the only bound.
- **Deviation from the PRD: credential references.** The PRD allowed any config to reference any Secret with no permission check. That would let anyone who can create a config point the URL at a server they control and read any Secret in the cluster. This spec requires a sharing grant from the Secret's owner for other namespaces, bound to destinations (FR-014). The exact grant format is a planning decision.
- **Deviation from the PRD: pause scope.** The PRD described the pause as skipping admission webhook calls generally. That would let a team admin switch off platform webhooks, contradicting the goal that platform guardrails are unchanged. This spec limits the pause to the config's own namespaced webhooks. The Parallax cases where a platform webhook is the one that times out remain a platform-team action. Teams cannot fix that and this feature does not claim to.
- **Deviation from the PRD: team claim.** Matching only on the namespace name allows a user to claim a team value by creating a namespace of that name. FR-008 requires the config's namespace to carry the label itself. This narrows but does not eliminate the problem: if self-service namespace creation (ProjectRequest, Capsule, GitOps) lets requesters pick both name and label freely, they can still claim unused team names. Operators must gate that. A reserved-name check at namespace creation is a candidate for plan or clarify.
- **Deviation from the PRD: Namespace objects.** Pod Security labels and the team label are protected from namespaced webhooks (FR-016, FR-020). Otherwise a team's webhook could override platform policy on those labels, which the platform's own cluster policy deliberately restricts to one ServiceAccount, or block the platform's GitOps sync.
- **Deviation from the PRD: destination and redirects.** Same-host, HTTPS-only redirects and a default block on loopback, link-local and metadata addresses replace "any host, up to 3 redirects", to avoid credential forwarding and internal-network probing through the API server.
- The `edit` role gets read access only. The on-call persona therefore needs `admin` to pause; Story 8 of the PRD said "admin or edit" and is narrowed to match FR-027.
- The audit trade-off stands as in the PRD: patches are not copied into audit annotations, so the audit trail records that a namespaced webhook mutated a request, but not the change. Compliance reviewers can use request-response level audit for the final object.
- When the API server cannot yet determine coverage (state not synced), requests follow each webhook's `failurePolicy` rather than being silently admitted.
- Success metrics from the PRD about partner policy counts and PR times are business outcomes tracked outside this spec; SC-001 to SC-009 cover what can be verified in the product.
