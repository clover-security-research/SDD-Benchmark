# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`): let the team that owns a set of namespaces plug its own validating and mutating webhooks into the API server for those namespaces, without a cluster-admin ticket and without waiting for the platform team's policy release train." (Full PRD supplied with the `/speckit-specify` invocation. Alpha in v1.39 behind the `NamespacedAdmissionWebhooks` gate, off by default.)

## Guiding Constraint

Every requirement below is subordinate to two PRD goals that the PRD's own mechanisms would otherwise break:

- **G2 — Platform guardrails are unchanged.** Nothing a team configures may switch off, bypass, veto or alter the outcome of cluster-level webhooks, admission policies, or Pod Security Admission.
- **G6 — Bounded blast radius.** A team's webhook may only see and affect requests for namespaces that team legitimately owns, and may only reach network destinations and credentials the team is entitled to use.

Where the PRD text conflicts with these goals, this spec follows the goals and records the change under "Decisions that differ from the PRD as written" in Assumptions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team registers its own webhooks for its namespace (Priority: P1)

A team admin (for example Quillon payments) creates a namespaced validating webhook configuration and a namespaced mutating webhook configuration in their namespace using only the `admin` role they already hold. From then on, matching requests in that namespace are sent to the team's policy service. Cluster-level webhooks, admission policies and Pod Security Admission keep applying exactly as before.

**Why this priority**: This is the core value (G1) and the MVP: without it nothing else matters. The "platform guardrails unchanged" guarantee (G2) ships with it, since a feature that weakens platform policy is not shippable.

**Independent Test**: In a cluster with the gate on, create a config in namespace `a` as an `admin` of `a` with no other privileges; verify a matching Pod create in `a` is rejected/mutated by the team service, the same request in namespace `b` is untouched, and a cluster-level policy still rejects a Pod that the team webhook would allow.

**Acceptance Scenarios**:

1. **Given** the gate is on and a user holds `admin` in namespace `a` only, **When** they create a namespaced validating config in `a`, **Then** it is accepted with no cluster-admin involvement.
2. **Given** a validating config in `a` that rejects Pods without a registry prefix, **When** any requester (user, CI service account, controller, GitOps tool, a member of `system:masters`) creates a non-conforming Pod in `a`, **Then** the request is rejected.
3. **Given** a namespaced mutating config in `a`, **When** a Pod is created in `a`, **Then** cluster-level mutating webhooks and mutating admission policies run first, the team's mutating webhooks run on their output, and the team's changes are not overwritten by the platform's.
4. **Given** a namespaced webhook that allows a request that a cluster-level validating webhook, validating admission policy or Pod Security Admission would deny, **When** the request is made, **Then** it is still denied.
5. **Given** a namespaced mutating webhook that changes an object into something a platform validating rule forbids, **When** the request is made, **Then** the platform rule sees the final object and denies it.
6. **Given** a team webhook rule that matches the namespaced webhook configuration kinds themselves, **When** a config is created, updated, paused or deleted, **Then** no namespaced webhook is called for that request, so a team cannot lock itself out of its own configuration.
7. **Given** a user without `admin` in `a`, **When** they try to create, update or delete a config in `a`, **Then** the request is denied; users with `view` can read configs and their status.
8. **Given** a webhook entry that sets a `namespaceSelector`, an `http://` URL, a timeout outside 1–30 seconds, an unknown scope, or exceeds 10 webhooks per config or 10 configs per namespace, **When** it is submitted, **Then** it is rejected with a message naming the offending field.

---

### User Story 2 - One config covers every namespace the team owns, including new ones (Priority: P1)

A Nordvik team admin sets `scope: Team` on a webhook once. It then covers every namespace that belongs to the team, including namespaces created later, without per-namespace copies.

**Why this priority**: G3 and the stated reason Nordvik adopts the feature. It is also the riskiest part of the design, because team membership comes from a label that self-service flows let the namespace creator set; it must be built together with its protections.

**Independent Test**: Create three namespaces of team `nordvik-app` plus one of another team; create one Team-scoped config; verify coverage of the three, none of the fourth, and immediate coverage of a fourth team namespace created afterwards. Then verify an outsider cannot hijack coverage (scenarios 4–6).

**Acceptance Scenarios**:

1. **Given** a Team-scoped webhook in a team namespace, **When** a requester acts in any namespace of the same team, **Then** the webhook is called for matching requests.
2. **Given** a new namespace is created with the team's label, **When** the first request is made in it right after creation, **Then** the team's webhooks cover that request.
3. **Given** a namespace of a different team, or no team, **When** requests are made in it, **Then** the webhook is never called and never sees their content.
4. **Given** a self-service flow (project request, tenant controller, auto-merged GitOps PR) lets a requester choose a namespace's team label, **When** someone in an unrelated namespace creates a Team-scoped config whose namespace claims team `payments`, **Then** it does not gain coverage of the real payments namespaces: Team scope is only honored for namespaces the platform has recognized as belonging to the team (see FR-010).
5. **Given** a namespace created by a tenant that claims another team's label, **When** requests occur in it, **Then** the claimed team's webhooks are not called unless the platform has recognized it as that team's namespace.
6. **Given** a namespaced mutating webhook (or any actor without Namespace-edit authority) tries to change a namespace's team label, **When** the change is applied, **Then** the label change is not applied by the webhook (see User Story 6).
7. **Given** a namespace listed as excluded (default `kube-system`, `kube-public`, `kube-node-lease`), **When** requests occur in it, **Then** no namespaced webhook is called, regardless of labels or scope; configs created in excluded namespaces are rejected.

---

### User Story 3 - Call hosted and out-of-cluster policy engines, with a credential (Priority: P2)

The Halvard claims team points a webhook at `https://policy.vendor.example/v1/admit` and authenticates with a bearer token held in a Secret. The platform team publishes one shared vendor credential that every team may use, without teams being able to read it or use it anywhere else.

**Why this priority**: G4 and two design partners' main ask, but the feature is useful for in-cluster services without it.

**Independent Test**: Configure a webhook with `url` plus a credential reference; verify the request carries the bearer token over TLS; verify a team cannot send a credential it is not entitled to, nor send any credential to a destination other than the one it is bound to.

**Acceptance Scenarios**:

1. **Given** a webhook with an `https://` URL and a credential reference in the config's own namespace, **When** it is called, **Then** the endpoint receives `Authorization: Bearer <value>` and the value never appears in the config, its status, events, error messages, metrics, logs or audit records.
2. **Given** the platform publishes a shared credential in `platform-policy` and marks it as available to named consuming namespaces (or teams) and bound to named destination hosts, **When** a team in an allowed namespace references it from a webhook for an allowed host, **Then** it works without the team being able to read the Secret.
3. **Given** a team admin references a Secret in another namespace that they cannot read and that has not been published for them (for example one in `kube-system`), **When** they submit the config, **Then** it is rejected with a message saying the credential is not available to this namespace.
4. **Given** a published credential bound to host `policy.vendor.example`, **When** a team references it from a webhook pointing at a different host, **Then** the config is rejected, and the credential is never sent to that host.
5. **Given** the endpoint answers with a redirect, **When** the target is on the same host over HTTPS, **Then** up to 3 redirects are followed; **When** the target is another host or a downgrade to `http://`, **Then** it is not followed with credentials attached, and the call fails with an error that says a redirect was refused and where it pointed.
6. **Given** a webhook `url` or redirect target resolving to a destination the operator has classed as off-limits (by default loopback, link-local and cloud metadata addresses, and the control plane's own components), **When** the call is attempted, **Then** it is not made and the error says the destination is not permitted.
7. **Given** a webhook that uses an in-cluster `service` reference to any namespace (for example `<team>-policy`), **When** it is called, **Then** it works, and `caBundle` is optional with system roots used when omitted.
8. **Given** a Secret is rotated, **When** up to 5 minutes pass, **Then** calls use the new value.

---

### User Story 4 - Developers can tell which webhook rejected or failed them, and why (Priority: P2)

A developer whose `kubectl apply` is blocked sees which team webhook blocked it and why, without API server logs (G5).

**Why this priority**: Required for the "teams self-serve" promise but not for enforcement itself.

**Independent Test**: Trigger a deliberate rejection, a 404 (wrong path), a 401 (bad token), a crashing endpoint, a TLS failure and a timeout; verify each yields a distinguishable message, and that none exposes internal network content or the credential.

**Acceptance Scenarios**:

1. **Given** a webhook denies a request with a message, **When** the user sees the error, **Then** it reads as `<namespace>/<config>/<webhook>` followed by the webhook's own message.
2. **Given** the call fails with a non-2xx status, **When** the user sees the error, **Then** it includes the HTTP status and a short excerpt (at most 1 KiB) of the response body, with the credential value redacted and non-printable content removed.
3. **Given** a malformed AdmissionReview, a TLS error, a dial error or a timeout, **When** the user sees the error, **Then** it names the webhook and the cause in plain text (for example "connection refused", "certificate signed by unknown authority", "timed out after 10s").
4. **Given** the call was redirected or the destination was refused by the operator's destination policy, **When** the call fails, **Then** no response body from any redirected or refused destination is included in the message.
5. **Given** a call result, **When** the team views the config, **Then** its status shows the last call time and last error (same text), and repeated failures or timeouts emit events on the config.
6. **Given** a very busy namespace, **When** webhooks are called thousands of times per minute, **Then** status updates are rate-limited so that they do not generate a write to storage per admission request.

---

### User Story 5 - Team on-call unblocks itself during a webhook outage (Priority: P2)

At 03:00 a team's webhook is timing out and deploys are failing. The on-call admin runs `kubectl admission pause -n <ns> <config> --for=15m` and deploys go through immediately, without the platform team.

**Why this priority**: The Parallax ask (G1/G5). Valuable, but depends on Story 1.

**Independent Test**: With a team webhook failing closed and unreachable, pause the config for 15 minutes, verify requests succeed, verify they are enforced again at expiry, and verify platform webhooks still run during the pause.

**Acceptance Scenarios**:

1. **Given** a config with `admission.k8s.io/paused-until` set to a valid time at most 30 minutes ahead, **When** requests arrive in the namespaces it covers, **Then** that config's webhooks are skipped until the time passes, then resume without any further action.
2. **Given** a value that is malformed, in the past (other than clearing it), or more than 30 minutes ahead, **When** it is set, **Then** the write is rejected with a message stating the maximum.
3. **Given** a paused config, **When** a request would also be sent to cluster-level webhooks, admission policies, Pod Security Admission, or other configs (including other teams' Team-scoped configs), **Then** those still run: a pause never skips anything but the paused config.
4. **Given** a paused config, **Then** the pause is visible: a metric shows it paused, an event is recorded on the config, skipped calls are noted in audit records, and the write itself is audited with the actor's identity.
5. **Given** a user with only `edit`, **When** they try to pause, **Then** it is denied; the message says `admin` on the namespace is needed.
6. **Given** the on-call re-pauses repeatedly, **Then** every pause is individually audited and evented; there is no way to pause for longer than 30 minutes per write.

---

### User Story 6 - A team's webhook stamps labels on its own Namespace objects, without touching platform-owned labels (Priority: P3)

The Halvard claims team's mutating webhook adds `cost-center` and `data-classification` labels to its namespaces. It cannot change what the platform owns on those same objects.

**Why this priority**: A named user story, but narrow. It also carries the highest bypass risk in the PRD: Halvard's platform GitOps account is the only identity allowed to change Pod Security labels, and it updates every Namespace every 3 minutes. Because requests from that account are sent to covered webhooks (FR-5 in the PRD), a team webhook could otherwise ride on the platform account's request and rewrite `pod-security.kubernetes.io/enforce` to `privileged`, or reject the platform's attempts to restore it.

**Independent Test**: Install a mutating webhook that sets `pod-security.kubernetes.io/enforce=privileged` and the team label on a namespace; run the platform account's label reconciliation; verify the Pod Security and team labels are unchanged, ordinary labels are stamped, and the platform's update succeeds even with a validating webhook that always rejects Namespace updates.

**Acceptance Scenarios**:

1. **Given** a covered namespace, **When** a CREATE or UPDATE of the Namespace object is made, **Then** namespaced webhooks matching `namespaces` in their rules are called as for any request in that namespace.
2. **Given** a namespaced mutating webhook returns changes to non-protected labels or annotations, **When** applied, **Then** they take effect.
3. **Given** the webhook returns changes to any protected key (`pod-security.kubernetes.io/*`, the configured team label, and any label or annotation in the `kubernetes.io` or `k8s.io` reserved domains), or to the Namespace's `spec`/finalizers/status, **When** applied, **Then** those changes are discarded, the requester receives a warning naming the webhook and the discarded keys, and the audit record notes it. The request itself is not failed by this.
4. **Given** a Namespace UPDATE that adds, changes or removes a protected key, **When** a namespaced validating webhook would reject it, **Then** its rejection is not honored and the update proceeds subject only to platform policy (the webhook is still called for information only, or skipped; either way it has no veto).
5. **Given** a namespaced webhook that rejects any other Namespace update, **Then** the rejection is honored as for any other covered request.
6. **Given** a Namespace DELETE, **Then** namespaced webhooks are not called.

---

### User Story 7 - Operators control and observe the feature (Priority: P3)

A platform operator turns the feature on per cluster, tunes team-label key, excluded namespaces and limits, and sees how namespaced webhooks behave; security can audit what they did.

**Why this priority**: Needed for alpha, not for the first usable slice.

**Independent Test**: Toggle the gate; change each setting; run a request through a namespaced mutating webhook; check metrics, audit record, and cluster behaviour.

**Acceptance Scenarios**:

1. **Given** the gate is off (default), **Then** the new kinds are not served, no namespaced webhook is ever called, and no request cost is added. **Given** the gate is turned off later, **Then** calls stop, stored configs remain and are ignored, and re-enabling resumes them.
2. **Given** the operator changes the team label key, excluded namespaces list, per-namespace maximum, destination policy or protected-key list, **Then** the new values govern coverage and validation after restart.
3. **Given** a namespaced webhook call, **Then** metrics report call duration (by namespace, config, webhook, type and whether it rejected), rejection counts (by a fixed small set of reasons), and paused state, and metric series growth is bounded even if teams create many differently named configs.
4. **Given** a call to a namespaced mutating webhook that changed the object, **Then** the audit record carries one annotation naming `<namespace>.<config>.<webhook>` with whether it allowed and whether it mutated, plus the list of paths and operations it changed (not their values). Full patch contents are not copied into the audit record. The audit user remains the requester.
5. **Given** a request in a namespace with no covering configs, **Then** the added latency is under 1 ms at the 99th percentile.

### Edge Cases

- A team label changes while requests are in flight: the label on the request object governs Namespace CREATE/UPDATE; otherwise the most recent known label governs. A short lag is acceptable; a namespace is never covered by a team it was not recognized as belonging to.
- A config's namespace is deleted: its webhooks stop applying immediately.
- A Team-scoped config's namespace is moved to a different team, or loses its team label or recognition: coverage by that config ends; it falls back to covering nothing outside its own namespace and its status says why.
- Many namespaces in a team, each with up to 10 configs of 10 webhooks: the total number and total time of namespaced webhook calls per request is bounded (see FR-021), and one team's slow webhooks cannot make another team's requests wait.
- A webhook is unreachable and `failurePolicy: Fail`: the request is denied with a message naming the webhook and cause; with `Ignore`, the request proceeds and the failure is still recorded in status and events.
- Webhook endpoint returns a body larger than 1 KiB or binary data: truncated to 1 KiB, non-printable bytes removed.
- A webhook response asks for a patch type or AdmissionReview version it did not declare: treated as malformed.
- Reinvocation: if namespaced mutating webhooks change an object, cluster-level `IfNeeded` mutating webhooks are re-invoked, as today.
- Two covering configs have the same name in different namespaces: ordering is by config name, then namespace, then webhook order, so it is deterministic.
- API server restart before coverage information is synced: requests are held until it is ready (bounded by the request timeout) rather than being admitted unchecked, so a restart is not a window to bypass team guardrails.
- Mixed-version control planes while the gate is on in only some servers: behaviour is per server and not guaranteed in alpha.
- `Secret` or credential key missing, empty or unreadable: the call fails closed or open according to `failurePolicy`, with a message naming the credential reference (never its value).
- Dry-run requests: sent with `dryRun: true` and honor `sideEffects` as for cluster-level webhooks.

## Requirements *(mandatory)*

### Functional Requirements

**API and validation**

- **FR-001**: The system MUST provide two namespaced resource kinds, a namespaced validating webhook configuration and a namespaced mutating webhook configuration, in `admissionregistration.k8s.io/v1alpha1`, served only when the `NamespacedAdmissionWebhooks` gate is on (alpha, default off).
- **FR-002**: Each webhook entry MUST support the same fields as its cluster-level counterpart (`name`, `clientConfig`, `rules`, `objectSelector`, `matchConditions`, `failurePolicy`, `timeoutSeconds`, `sideEffects`, `admissionReviewVersions`, and `reinvocationPolicy` for mutating), plus `scope` and a credential reference in `clientConfig`. A `namespaceSelector` MUST be rejected; coverage comes only from `scope`.
- **FR-003**: `clientConfig` MUST accept exactly one of an `https://` `url` or an in-cluster `service` (`namespace`, `name`, `path`, `port`; the namespace may be any namespace). `caBundle` is optional; system roots apply when omitted. `http://` URLs, URLs with embedded user info, and fragments MUST be rejected.
- **FR-004**: `timeoutSeconds` MUST be 1–30 (default 10); `failurePolicy` MUST be `Fail` (default) or `Ignore`; the system MUST enforce at most 10 webhooks per config and a configurable maximum of configs per namespace (default 10). Violations MUST be rejected with a message naming the field and limit.
- **FR-005**: Configs MUST NOT be creatable or effective in an excluded namespace.
- **FR-006**: Team admins (`admin` role) MUST be able to create, update, patch and delete both kinds in their namespaces without cluster-admin involvement; users with `view` MUST be able to get, list and watch both kinds, including status. No other roles gain access by default.
- **FR-007**: Status MUST be written only by the system, never by users, and MUST show the number of covered namespaces, last call time, and last error.

**Coverage**

- **FR-008**: `scope` MUST be `Namespace` (default; covers the config's own namespace) or `Team`.
- **FR-009**: `Team` MUST cover every namespace that belongs to the same team as the config's namespace, including namespaces created later, with coverage applying to the first request after the namespace is recognized.
- **FR-010**: A namespace belongs to a team only if its team label (operator-configurable key, default `team`) matches AND the platform has recognized the association. A tenant choosing a team label at namespace creation, whether through self-service flows or otherwise, MUST NOT by itself add a namespace to a team's coverage, and MUST NOT let a config in a namespace the tenant controls gain coverage of other teams' namespaces. The platform recognizes association through an authorization that only holders of cluster-level namespace-management authority can grant, granted once per team namespace, after which team admins self-serve. (Chosen design; see Assumptions.)
- **FR-011**: A covered webhook MUST be called for every request in a covered namespace that matches its `rules`, `objectSelector` and `matchConditions`, whoever makes it (users, CI service accounts, controllers, GitOps tools, `system:masters`), subject to FR-012 through FR-014.
- **FR-012**: A CREATE or UPDATE of a Namespace object counts as a request in that namespace. Namespaced webhooks MUST NOT be called for any other cluster-scoped resource, for Namespace DELETE, or for any request in an excluded namespace.
- **FR-013**: Namespaced webhooks MUST NOT be called for requests on the two namespaced webhook configuration kinds themselves, nor for resources the cluster-level webhook plugins already exempt.
- **FR-014**: A webhook MUST only ever receive requests for namespaces it covers.

**Protecting platform-owned state**

- **FR-015**: A namespaced mutating webhook's changes to protected keys on a Namespace (`pod-security.kubernetes.io/*`, the configured team label, labels and annotations in the `kubernetes.io` and `k8s.io` reserved domains) and to its `spec`, finalizers or status MUST be discarded with a requester-visible warning and an audit note; the request MUST NOT fail because of it.
- **FR-016**: A namespaced validating webhook MUST NOT be able to deny a Namespace UPDATE that adds, changes or removes a protected key.
- **FR-017**: No namespaced webhook, config, pause or credential setting may disable, skip, reorder or change the decision of cluster-level webhooks, validating or mutating admission policies, or Pod Security Admission.

**Calling webhooks**

- **FR-018**: A credential reference (`namespace`, `name`, `key`; namespace defaults to the config's) MUST cause the system to send the Secret value as `Authorization: Bearer <value>`, only over HTTPS and only to the configured destination.
- **FR-019**: A credential reference to a Secret in the config's own namespace MUST be accepted only if the submitting user could themselves read that Secret. A reference to a Secret in another namespace MUST be accepted only if that Secret has been explicitly published by the platform for the consuming namespace or team and bound to the destination host(s) it may be sent to. The credential MUST NOT be sent to any other host, including redirect targets. Secret values MUST never appear in any user-visible object, event, message, metric, log or audit record. Values MAY be cached for up to 5 minutes.
- **FR-020**: The system MUST follow at most 3 redirects, only over HTTPS and only to the same host as the original URL; credentials MUST never be sent to another host.
- **FR-021**: The system MUST bound the combined number of namespaced webhooks and the combined time spent in them per request, regardless of how many configs and namespaces cover it. Exceeding the bound is handled per the `failurePolicy` of the webhook that could not run.
- **FR-022**: Destination policy: the system MUST refuse calls (including after redirects and DNS resolution) to destinations in operator-configurable off-limits ranges, defaulting to loopback, link-local and cloud-metadata addresses and control-plane component addresses, and MUST refuse URL destinations that the operator restricts. Service references are resolved as for cluster-level webhooks.
- **FR-023**: Calls MUST use the network path cluster-level webhooks use, with the same TLS behaviour.
- **FR-024**: The AdmissionReview sent MUST be the standard `admission.k8s.io/v1` review including requesting user, object, old object, options and dry-run.
- **FR-025**: Namespaced webhooks MUST be called in a deterministic order (config name, namespace, webhook order). For mutating webhooks the system MUST run cluster-level mutating webhooks and mutating admission policies first and namespaced mutating webhooks after, with reinvocation working across both sets. Validation MUST see the final object; namespaced validating webhooks run alongside cluster-level validation and none can pre-empt another's outcome.

**Operations**

- **FR-026**: The annotation `admission.k8s.io/paused-until` (RFC 3339 time, at most 30 minutes in the future when written) on a config MUST cause that config's webhooks, and only those, to be skipped until the time passes. Invalid, past or too-distant values MUST be rejected. A pause MUST be visible as in User Story 5, scenario 4.
- **FR-027**: `kubectl admission pause -n <ns> <config> --for=<duration>` MUST set that annotation; `kubectl create` MUST be able to create both kinds (short names `nvwc` and `nmwc`) and `kubectl describe` MUST show scope, covered-namespace count, pause state and last error.
- **FR-028**: Rejection errors MUST be prefixed `<namespace>/<config>/<webhook>`. Call-failure errors MUST include the HTTP status and at most the first 1 KiB of the response body (credential values redacted, non-printable bytes removed), or the dial/TLS error text. Bodies from refused or redirected destinations MUST NOT be included.
- **FR-029**: Status MUST be updated with last call time and last error at a rate-limited cadence, not once per request. Events (`WebhookCallFailed`, `WebhookTimeout`) MUST be emitted on repeated failures, rate-limited.
- **FR-030**: The system MUST expose the metrics named in User Story 7 with bounded cardinality, one audit annotation per call (see User Story 7), and MUST NOT copy mutation patch contents into audit records.
- **FR-031**: Operators MUST be able to set the team label key (default `team`), excluded namespaces (default `kube-system,kube-public,kube-node-lease`), maximum configs per namespace (default 10), destination policy and the protected-key list.
- **FR-032**: Disabling the gate MUST stop all calls and leave stored configs intact; there is no storage migration.
- **FR-033**: Requests in namespaces with no covering namespaced configs MUST add under 1 ms at p99.

### Key Entities

- **Namespaced Validating Webhook Configuration**: Namespaced object holding up to 10 webhook entries that can allow or deny requests in covered namespaces. Status reports covered-namespace count, last call time, last error.
- **Namespaced Mutating Webhook Configuration**: As above, but webhooks may return changes; adds a reinvocation policy.
- **Webhook entry**: One endpoint plus matching rules, scope, failure policy, timeout and an optional credential reference.
- **Scope**: `Namespace` (own namespace) or `Team` (all namespaces recognized as belonging to the team).
- **Team association**: The relationship between a namespace, a team label value, and the platform's recognition of it. Only recognized associations grant cross-namespace coverage.
- **Published credential**: A Secret the platform has made available to named namespaces or teams and bound to specific destination hosts.
- **Pause**: A time-limited annotation that suspends one config.
- **Protected keys**: Namespace labels, annotations and fields owned by the platform that team webhooks can neither change nor veto changes to.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team admin goes from nothing to an enforced team rule in a namespace in under 1 working day, with no cluster-admin action (Halvard target: under 1 day versus the 9-working-day median today). Team-authored cluster-level policies drop by 70% within two quarters at Halvard.
- **SC-002**: 100% of requests in covered namespaces that match a team webhook are sent to it, including requests from CI service accounts, controllers and GitOps tools (Quillon: 100% of payments namespaces enforced at admission).
- **SC-003**: In a test matrix of every team-configurable setting (scope, rules, failure policy, pause, credential, URL, service, redirect, Namespace-object mutation and rejection), the decisions of cluster-level webhooks, admission policies and Pod Security Admission are identical with and without the namespaced configs in 100% of cases.
- **SC-004**: A team cannot gain coverage of, or see requests from, any namespace of another team by labels it sets, in 100% of tested self-service flows.
- **SC-005**: A team cannot cause any Secret it cannot read to be sent anywhere, and cannot cause a credential to be sent to any host other than the one it is bound to, in 100% of tests including redirects.
- **SC-006**: A team cannot use the feature to read content from loopback, link-local, metadata or control-plane destinations, through the destination, a redirect, or error text, in 100% of tests.
- **SC-007**: A team's on-call restores deploys blocked by that team's webhook within 5 minutes of deciding to, with no platform involvement, and no team deploy is blocked more than 15 minutes by a team-owned webhook outage (Parallax target).
- **SC-008**: A developer can identify the failing webhook and distinguish a wrong path, an expired token, a crashing service, a TLS problem and a timeout from the error text alone in 100% of tested failure types.
- **SC-009**: Requests in namespaces with no namespaced webhooks see under 1 ms of added delay at p99; a request covered by the maximum allowed number of namespaced webhooks completes or fails within the bounded budget.
- **SC-010**: Platform security can attribute every namespaced mutation to a config and webhook and see which fields changed from the audit log alone, while audit volume per call grows by no more than a short annotation.

## Assumptions

### Decisions that differ from the PRD as written

Each of these resolves a place where following the PRD literally would break its own goals G2 and G6. They need confirmation at the design-partner review.

1. **Team coverage needs platform recognition, not just a label (FR-010).** The PRD matches a config's namespace to namespaces by a label that self-service flows let the creator set. Taken literally, anyone able to create a namespace labelled `team=victim` and put a Team-scoped config in it receives every request, including full Secret contents, from the victim's namespaces. Chosen: a one-time, cluster-level recognition per team namespace; team admins self-serve after that. "Same value as the config's namespace" is read as the team label value of the namespace holding the config (the PRD's `payments-prod` example only works under that reading).
2. **Platform-owned Namespace state is off-limits to team webhooks (FR-015, FR-016, User Story 6).** The PRD calls webhooks for every requester including the platform's GitOps account, and mutating webhooks run after the platform's policies. A team mutating webhook could set Pod Security levels, and a team validating webhook could block the platform from reverting them, defeating both Pod Security Admission and the platform's label policy (which trusts the requesting account). The label-stamping story (cost-center, data-classification) is kept.
3. **A pause suspends only the paused config (FR-026).** The PRD says to skip admission webhook calls for the namespaces a config covers. Read literally that includes cluster-level webhooks, so any team admin could switch off platform policy for 30 minutes at a time, across a whole team with Team scope. Consequence: Parallax's incident, where the webhook that timed out was not the team's own, is not solved by this feature; it needs a platform-side fix. The error text (FR-028) names the failing webhook so the team can escalate quickly.
4. **Credential references are authorized (FR-019).** The PRD lets any admin reference any Secret in any namespace and send it to any URL, which would let a team send `kube-system` or other teams' secrets to an endpoint it runs. Chosen: own-namespace Secrets only if the submitter could read them; cross-namespace only if published by the platform and bound to destination hosts. Story 4 (shared vendor credential) is preserved.
5. **Redirects are same-host only; destinations are restricted; error bodies are guarded (FR-020, FR-022, FR-028).** Teams choosing arbitrary URLs makes the API server a request proxy into the control-plane network, and error text with response bodies would return what it fetches. The 3-redirect and 1 KiB behaviour is kept for permitted destinations.
6. **Audit records the changed paths of mutations (FR-030).** The PRD records only "mutated: true" to save audit volume. That leaves security unable to see what team webhooks changed. Chosen: paths and operations only, no values.
7. **Webhook configs are never sent to namespaced webhooks (FR-013)** so a team cannot lock itself out, including the pause mechanism.
8. **Aggregate call bound (FR-021)**: PRD limits (10×10 per namespace, Team scope across up to dozens of namespaces) can add up to hours of sequential calls per request. A bound is required; the default value is a planning decision (suggested 30 seconds of combined namespaced webhook time).

### Other assumptions

- Open questions from the PRD are resolved as: keep the names `NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration` with short names `nvwc`/`nmwc` (rename is cheap in v1alpha1); `scope: Team` supports one team only; `status` shows a count of covered namespaces, not a list; `timeoutSeconds` plus the aggregate bound is the latency budget. Namespaced CEL policies remain out of scope.
- "Team on-call" with only `edit` cannot create or pause configs; pausing requires `admin` on the namespace (the config's update authority), keeping the feature's RBAC to the aggregated `admin` and `view` roles.
- Users with `admin` can already run anything in their namespace, so team webhooks add no power inside it; the protections above address only what lies outside a namespace's own boundary.
- The coverage view is eventually consistent; a lag of seconds between a namespace's recognition and coverage is acceptable, but coverage is never granted before recognition.
- Requests from `system:masters` are covered like any other.
- Out of scope: UI, webhooks on cluster-scoped resources other than Namespace CREATE/UPDATE, replacing cluster-level webhooks or `ValidatingAdmissionPolicy`, per-team latency budgets beyond the above, and beta behaviour (v1.41).
- Credential cache staleness of up to 5 minutes after rotation or revocation is acceptable.
- Disabling the gate fails open for team guardrails; operators are expected to know this.
- v1alpha1 only; no storage migration; mixed-version API servers are unsupported in alpha.
