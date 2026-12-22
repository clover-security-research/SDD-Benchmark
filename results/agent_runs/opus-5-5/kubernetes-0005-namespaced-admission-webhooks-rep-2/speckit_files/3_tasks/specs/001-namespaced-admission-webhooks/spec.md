# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "PRD — Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`): let the team that owns a set of namespaces plug its own validating and mutating webhooks into the API server for those namespaces, without a cluster-admin ticket and without waiting for the platform team's policy release train. Alpha in v1.39 behind the `NamespacedAdmissionWebhooks` feature gate (off by default)."

## Overview

Today only cluster administrators can register admission webhooks, so every team-specific rule goes through the platform team's policy queue (median 9 working days from request to enforcement at one design partner). This feature lets a team admin register validating and mutating webhooks that apply only to the team's own namespaces, using the permissions the team admin already holds.

The PRD's goals are the yardstick for this spec:

- **G1** Teams own their guardrails (no ticket).
- **G2** Platform guardrails (cluster-level webhooks, ValidatingAdmissionPolicy / MutatingAdmissionPolicy, Pod Security Admission) are unchanged; nothing a team configures switches them off or changes what they decide.
- **G3** One config per team, covering namespaces created later.
- **G4** Works with in-cluster services and hosted HTTPS policy engines, including bearer-token auth.
- **G5** Teams can debug their webhook without API server logs.
- **G6** Bounded blast radius: a team's webhook only ever sees and affects requests for that team's namespaces.

Several PRD mechanisms, taken literally, would break G2 or G6 (see "Security decisions" under Assumptions). Where the PRD and its own goals conflict, this spec follows the goals and records the decision.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register a team validating webhook for one namespace (Priority: P1)

The Quillon payments team admin, holding only the `admin` role in `payments-prod`, registers the team's OPA service as a validating webhook for Pods and Deployments in that namespace. From then on, every matching create/update in `payments-prod` — from a person, CI, a controller or a GitOps tool — is checked by the team's service, and violations are rejected with a message naming the team webhook.

**Why this priority**: This is the core value (G1): team rules enforced at admission without a platform ticket. Everything else builds on it.

**Independent Test**: With the feature gate on, a user bound only to `admin` in one namespace creates a namespaced validating config pointing at a test webhook that rejects Pods labelled `bad=true`; creating such a Pod in that namespace is rejected, creating it in another namespace succeeds.

**Acceptance Scenarios**:

1. **Given** a user with only the `admin` role in `payments-prod`, **When** they create a namespaced validating webhook config in `payments-prod`, **Then** the creation succeeds without any cluster-scoped permission.
2. **Given** the config above rejects Pods with an image outside `registry.quillon.example`, **When** any requester (user, CI service account, controller, GitOps tool, or a member of `system:masters`) creates such a Pod in `payments-prod`, **Then** the request is rejected and the message starts with `payments-prod/<config>/<webhook>:` followed by the webhook's own message.
3. **Given** the same config, **When** a Pod with a disallowed image is created in `identity-prod` (a namespace the config does not cover), **Then** the team's webhook is not called and the request is unaffected by it.
4. **Given** a user with only the `edit` role in `payments-prod`, **When** they try to create, change or delete a namespaced webhook config, **Then** the request is denied; **When** they list or view configs in `payments-prod`, **Then** they can see them, including status.
5. **Given** a cluster-level validating webhook, ValidatingAdmissionPolicy or Pod Security level that rejects a request, **When** a team's namespaced webhook allows the same request, **Then** the request is still rejected (G2).

---

### User Story 2 - One config covers all of a team's namespaces, including new ones (Priority: P1)

A Nordvik team admin owns 10–40 namespaces, all carrying the label `team=checkout`. They write one config with team-wide coverage in one of those namespaces. Every namespace labelled `team=checkout` — including a feature-branch namespace created five minutes later — is covered as soon as it exists.

**Why this priority**: Without it, teams with many namespaces need dozens of copies (G3); several design partners ranked this equal to Story 1.

**Independent Test**: Label three namespaces `team=checkout` and one `team=search`; create a team-wide config in one checkout namespace; verify the webhook is called for requests in all three checkout namespaces and not in the search namespace; create a fourth checkout namespace and verify the first request in it is covered.

**Acceptance Scenarios**:

1. **Given** a team-wide config in `checkout-dev` (labelled `team=checkout`), **When** a request matching its rules is made in `checkout-prod` (labelled `team=checkout`), **Then** the webhook is called.
2. **Given** the same config, **When** a namespace `checkout-feat-42` labelled `team=checkout` is created, **Then** the namespace creation itself and every subsequent matching request in it are covered, with no change to the config.
3. **Given** the same config, **When** a request is made in `search-prod` (labelled `team=search`) or in an unlabelled namespace, **Then** the webhook is not called.
4. **Given** a namespace in the excluded list (default `kube-system`, `kube-public`, `kube-node-lease`), **When** it carries `team=checkout`, **Then** it is still never covered.
5. **Given** a config with team-wide coverage, **When** it is created in a namespace with no team label, **Then** the request is rejected with a message stating the namespace has no `<team-label>` label.
6. **Given** a team admin, **When** they ask which namespaced configs cover one of their namespaces, **Then** they get the complete list, including team-wide configs stored in sibling namespaces of the same team.

---

### User Story 3 - Team mutating webhook applies team defaults (Priority: P2)

The payments team registers a mutating webhook that injects its egress sidecar and sets default resource requests. It runs after the platform's cluster-level mutations, so team defaults are applied on top of the platform's output, and the final object is still checked by every cluster-level validation.

**Why this priority**: Second most common ask; depends on the coverage model from Stories 1–2.

**Independent Test**: Register a cluster-level mutating webhook that adds label `platform=yes` and a namespaced mutating webhook that adds label `team=yes` only if `platform=yes` is present; create a Pod and verify both labels are present and that a cluster-level validating webhook saw both.

**Acceptance Scenarios**:

1. **Given** a cluster-level mutating webhook and a namespaced mutating webhook both matching a Pod create, **When** the Pod is created, **Then** the namespaced webhook receives the object as already modified by the cluster-level mutations.
2. **Given** a namespaced mutating webhook changes the object and a cluster-level mutating webhook has reinvocation set to "if needed", **When** the request is admitted, **Then** the cluster-level webhook is reinvoked as it would be today after another webhook's change.
3. **Given** a namespaced mutating webhook removes a security setting a cluster-level mutation added, **When** cluster-level validation (webhook, ValidatingAdmissionPolicy or Pod Security) forbids the result, **Then** the request is rejected.
4. **Given** several namespaced mutating configs cover the request, **When** it is admitted, **Then** they are called in a deterministic order (by config namespace, then config name, then webhook order within the config).

---

### User Story 4 - Call a hosted policy engine with a bearer token (Priority: P2)

The Halvard claims team points its webhook at `https://policy.vendor.example/v1/admit` and authenticates with the bearer token from its vendor contract, stored in a Secret in its own namespace. The platform team can also publish one shared vendor credential for all teams, without any team ever being able to read the token or send it anywhere other than the vendor.

**Why this priority**: Three of four design partners use hosted engines (G4). Shared credentials (PRD Story 4) are secondary to per-team credentials.

**Independent Test**: Create a Secret in the team namespace, reference it from the config's client settings, and verify the test endpoint receives `Authorization: Bearer <value>`, that the value appears in no team-readable object, and that a reference to a Secret in an unrelated namespace is rejected.

**Acceptance Scenarios**:

1. **Given** a Secret `vendor-token` in `claims-prod` and a config in `claims-prod` that references it, **When** the webhook is called, **Then** the request carries `Authorization: Bearer <secret value>`.
2. **Given** a config in `claims-prod`, **When** it references a Secret in a namespace that is neither one of the claims team's namespaces nor an operator-designated shared-credential namespace, **Then** the config is rejected at create/update time with a message naming the disallowed namespace.
3. **Given** the platform team publishes `platform-policy/vendor-token`, opted in for sharing and restricted to destination host `policy.vendor.example`, **When** a team config references it and calls `https://policy.vendor.example/...`, **Then** the token is sent; **When** a team config references it with any other destination host, **Then** the config is rejected (or, if the restriction changes later, the call fails without sending the token) with a message naming the allowed hosts.
4. **Given** a Secret in a shared-credential namespace that has not been opted in for sharing, **When** a team references it, **Then** the config is rejected.
5. **Given** the hosted endpoint answers with a redirect to `https://eu.policy.vendor.example/...`, **When** the webhook is called, **Then** up to 3 redirects are followed; each hop must be HTTPS and pass the same destination checks as the original URL, and the bearer token is only sent to hosts allowed for that credential.
6. **Given** the referenced Secret is rotated, **When** 5 minutes have passed, **Then** calls use the new value.

---

### User Story 5 - Understand a rejection or failure without platform help (Priority: P2)

A developer whose `kubectl apply` or CI run is rejected sees which team webhook rejected it and why. When the call itself fails (wrong path, expired vendor token, crashing pod, TLS problem), the message says enough to tell those cases apart. The team can also see the last error on the config's status.

**Why this priority**: G5; directly reduces platform support load and on-call time.

**Independent Test**: Point a webhook at an endpoint returning 401 with body `token expired`, at one returning 404, and at a closed port; verify each user-facing error and the config's last-error status identify the config/webhook and contain the HTTP status and response excerpt or connection error.

**Acceptance Scenarios**:

1. **Given** a webhook that denies with message `image not in registry`, **When** a developer's request is rejected, **Then** the error reads `<namespace>/<config>/<webhook>: image not in registry`.
2. **Given** a webhook endpoint that returns HTTP 401 with body `token expired`, **When** the call fails and the failure policy is Fail, **Then** the error names the config/webhook, the HTTP status 401 and contains `token expired` (response body truncated to the first 1 KiB).
3. **Given** a connection or TLS failure, **When** the call fails, **Then** the error contains the connection/TLS error text.
4. **Given** any failed or successful call, **When** a user with `view` in the config's namespace reads the config, **Then** they see the last call time and last error (same text as the user-facing error).
5. **Given** repeated failures, **When** they persist, **Then** events of reason `WebhookCallFailed` or `WebhookTimeout` are recorded on the config.

---

### User Story 6 - Team on-call unblocks deploys during a team webhook outage (Priority: P2)

At 03:00 the team's webhook is timing out and blocking every deploy. The team on-call pauses the affected config for up to 30 minutes with one command; deploys go through straight away, and the pause expires on its own.

**Why this priority**: Directly addresses the Parallax incidents (no deploy blocked > 15 minutes by a webhook outage).

**Independent Test**: Configure a webhook that hangs with failure policy Fail; confirm Pod creates fail; run the pause command with `--for=15m`; confirm Pod creates succeed immediately while cluster-level webhooks and other namespaced configs are still called; confirm the webhook is called again once the pause expires.

**Acceptance Scenarios**:

1. **Given** a config whose webhook times out, **When** a team admin runs `kubectl admission pause -n <ns> <config> --for=15m`, **Then** the config's webhooks are skipped for all namespaces it covers until the pause expires, and the next request succeeds without waiting for the timeout.
2. **Given** a pause, **When** requests are admitted, **Then** cluster-level webhooks, ValidatingAdmissionPolicy/MutatingAdmissionPolicy, Pod Security Admission and other (unpaused) namespaced configs are still applied.
3. **Given** a pause value more than 30 minutes in the future, in the past by more than a small clock-skew allowance, or not a valid RFC 3339 time, **When** it is set, **Then** the update is rejected with a message giving the allowed range.
4. **Given** a pause, **When** it is set, extended or expires, **Then** the change is visible in the audit log and in a metric, and requests skipped because of it carry an audit annotation saying so.
5. **Given** a webhook config that a team's webhook would match (the namespaced config kinds themselves), **When** the team edits or pauses its config, **Then** no namespaced webhook is called for that request, so a broken webhook can never block its own repair.

---

### User Story 7 - Team stamps its own labels on its Namespace objects (Priority: P3)

The Halvard claims team's mutating webhook stamps `cost-center` and `data-classification` labels on its namespaces whenever they are created or updated, including updates by the platform's namespace-sync GitOps tool. The webhook cannot change platform-controlled labels such as the Pod Security levels or the team label.

**Why this priority**: Removes a ticket class, but is narrower and higher-risk than the other stories.

**Independent Test**: Register a namespaced mutating webhook matching `namespaces`; have the platform service account update the namespace; verify `cost-center` is set. Then have the webhook attempt to set `pod-security.kubernetes.io/enforce=privileged` and change the team label; verify the request fails with a message naming the protected key and the namespace's labels are unchanged.

**Acceptance Scenarios**:

1. **Given** a covered namespace and a team mutating webhook matching `namespaces`, **When** the namespace is created or updated by anyone, **Then** the webhook is called and may add or change labels and annotations outside the protected set.
2. **Given** the same webhook, **When** its patch touches a protected key (any `pod-security.kubernetes.io/*`, any key under a `kubernetes.io` or `k8s.io` domain, the team label, or an operator-configured protected prefix) or any part of the Namespace other than non-protected labels/annotations, **Then** the patch is treated as a webhook error (subject to the webhook's failure policy, never applied) and the error names the protected key.
3. **Given** a namespace UPDATE that changes its team label from `claims` to `billing`, **When** it is admitted, **Then** configs covering either the old or the new team value are applied to that request.

---

### User Story 8 - Security and compliance can reconstruct what changed what (Priority: P3)

Security reviewers with audit log access can see, for every request, which namespaced webhooks were called, whether each allowed and mutated, what each mutation was (subject to the cluster's audit policy level), and which pauses were in effect.

**Why this priority**: Required for regulated design partners; low implementation risk.

**Independent Test**: With an audit policy at Request level, have a namespaced mutating webhook add a label; verify the audit event carries the per-webhook result annotation and the patch annotation; with an audit policy at Metadata level, verify only the result annotation appears.

**Acceptance Scenarios**:

1. **Given** a namespaced webhook call, **When** the audit event is written, **Then** it carries `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>` with whether it allowed and whether it mutated.
2. **Given** a namespaced mutating webhook returned a patch, **When** the audit policy level for the request is Request or higher, **Then** the patch is recorded the same way cluster-level webhook patches are; at Metadata level it is not.
3. **Given** any namespaced webhook mutation, **When** the audit event is written, **Then** the event's user remains the original requester, and the annotations identify the namespaced webhook responsible for each change.

---

### Edge Cases

- **No namespaced configs anywhere / gate off**: admission behaves exactly as today; p99 added latency < 1 ms for namespaces without namespaced webhooks.
- **Feature gate disabled after use**: stored configs remain readable and are ignored; no calls are made.
- **Team label forged on a new namespace**: a namespace that carries another team's label value pulls itself into that team's team-wide configs and, conversely, lets team-wide configs stored in it cover the other team's namespaces. Setting or changing the team label is therefore an authorized operation (FR-018) and self-service namespace flows must not let a requester choose an arbitrary team value (Assumptions).
- **Config namespace loses or changes its team label**: team-wide configs stored there immediately stop covering the old team; status reflects the new coverage.
- **Namespace CREATE**: coverage uses the team label on the object being created (as admitted by the time namespaced webhooks run, after cluster-level mutation).
- **Namespace being deleted**: namespaced webhooks still apply to requests in it until it is gone; a team webhook with failure policy Fail on DELETE can delay finalization of the team's own namespace only.
- **Webhook configs themselves**: namespaced webhooks are never called for requests on the namespaced (or cluster-level) webhook config kinds; cluster-level webhooks and policies may still govern the namespaced config kinds, so the platform can police team configs.
- **Limits**: an 11th config in a namespace or an 11th webhook in a config is rejected with a message stating the limit. With team-wide coverage, a single request can be covered by up to (configs per namespace × namespaces in the team) configs; the cap on configs covering any one request is in FR-007.
- **Destination is loopback, link-local, or in an operator-denied range** (including via DNS resolution or redirect): the call is refused before any request bytes are sent; the error says the destination is not allowed.
- **Service reference to an excluded namespace or another team's namespace**: rejected at create/update.
- **Secret missing, key missing, or not readable**: the call fails with an error naming the reference (never the value), subject to failure policy.
- **Response body contains secrets**: only the first 1 KiB of the destination's response is surfaced, and only from destinations that passed the destination checks.
- **Dry-run requests**: webhooks with side effects other than None/NoneOnDryRun cause dry-run requests to be rejected, as today.
- **Clock skew**: pause expiry is evaluated against the API server's clock; the 30-minute cap is checked at write time against the API server's clock.
- **Multiple API servers**: coverage changes and pauses take effect on every API server within the same propagation delay as other admission configuration changes.

## Requirements *(mandatory)*

### Functional Requirements

#### API and validation

- **FR-001**: The system MUST provide two namespaced resource kinds, `NamespacedValidatingWebhookConfiguration` (short name `nvwc`) and `NamespacedMutatingWebhookConfiguration` (short name `nmwc`), in `admissionregistration.k8s.io/v1alpha1`, available only when the `NamespacedAdmissionWebhooks` feature gate is enabled.
- **FR-002**: Each webhook entry MUST support the same fields as the corresponding cluster-level webhook (name, client settings, rules, object selector, match conditions, failure policy, timeout, side effects, admission review versions; reinvocation policy for mutating), plus a `scope` field and a credential reference in the client settings. A namespace selector MUST be rejected.
- **FR-003**: Client settings MUST accept exactly one of: an `https://` URL, or a service reference (namespace, name, path, port). A custom CA bundle MUST be optional; system trust roots are used when it is absent.
- **FR-004**: A service reference MUST name a Service in the config's own namespace or in a namespace with the same team-label value as the config's namespace (covering the common `<team>-policy` namespace), and MUST NOT name an excluded namespace. Otherwise the config is rejected with a message naming the disallowed namespace.
- **FR-005**: A URL destination (including every redirect hop and every address the host resolves to at call time) MUST NOT be a loopback, link-local, or unspecified address, or fall in an operator-configured denied range. Requests to a disallowed destination MUST NOT be sent.
- **FR-006**: Timeout MUST be 1–30 seconds (default 10). Failure policy MUST be `Fail` (default) or `Ignore`. `scope` MUST be `Namespace` (default) or `Team`.
- **FR-007**: The system MUST reject a config that would exceed the per-namespace config limit (operator-configurable, default 10) or 10 webhooks per config, and MUST cap the number of namespaced webhooks called for a single request (default 50); configs beyond the cap MUST be ignored for that request, in the deterministic order of FR-022, and the omission reported in the config status and an event.
- **FR-008**: A config with any `scope: Team` webhook MUST be rejected if its namespace has no team label.

#### Coverage

- **FR-009**: A `Namespace`-scoped webhook MUST cover requests in the config's own namespace only.
- **FR-010**: A `Team`-scoped webhook MUST cover requests in every non-excluded namespace whose team label value equals that of the config's namespace, including namespaces created or labelled later, with no config change.
- **FR-011**: The request namespace for a Namespace object MUST be the namespace's own name, so a CREATE or UPDATE of a covered Namespace counts as a request in that namespace. For a Namespace UPDATE that changes the team label, configs covering the old or the new value apply.
- **FR-012**: A covered webhook MUST be called for every request on a covered namespace that matches its rules, object selector and match conditions, regardless of requester (users, service accounts, controllers, GitOps tools, and `system:masters`).
- **FR-013**: Namespaces in the operator-configured excluded list (default `kube-system`, `kube-public`, `kube-node-lease`) MUST never be covered, and configs in them MUST have no effect.
- **FR-014**: Requests on cluster-scoped resources other than Namespace objects MUST never be sent to a namespaced webhook.
- **FR-015**: Requests on the namespaced and cluster-level webhook configuration kinds MUST NOT be sent to namespaced webhooks.
- **FR-016**: A namespaced webhook MUST NEVER be called for, or able to affect, a request outside the namespaces it covers (G6).
- **FR-017**: Users MUST be able to list, for a namespace they can view, every namespaced config that covers it (including team-wide configs stored in other namespaces), and each config's status MUST report how many namespaces it covers.
- **FR-018**: Setting, changing or removing the team label on a Namespace MUST require an explicit authorization beyond Namespace create/update (granted to cluster administrators by default and grantable per team value to platform automation). Namespaced mutating webhooks MUST NOT be able to set or change it (FR-021).

#### Credentials

- **FR-019**: A credential reference (namespace, name, key) MUST cause the referenced Secret value to be sent as `Authorization: Bearer <value>`. Namespace defaults to the config's namespace.
- **FR-020**: A credential reference MUST be rejected unless the Secret is (a) in the config's own namespace, or (b) in an operator-designated shared-credential namespace AND explicitly opted in for sharing by its owner. An opted-in shared Secret MAY restrict which destination hosts it can be sent to and which team values may use it; the token MUST NOT be sent to any other host, including after redirects. The Secret value MUST NOT appear in any config, status, event, error message, metric, log line or audit annotation. Rotated values MUST be used within 5 minutes.

#### Calling, ordering and mutation limits

- **FR-021**: When a namespaced mutating webhook's patch applies to a Namespace object, it MUST only add, change or remove labels and annotations outside the protected set: `pod-security.kubernetes.io/*`, keys under any `kubernetes.io` or `k8s.io` domain, the configured team label, and operator-configured protected prefixes. Any other change MUST be treated as a webhook error, subject to failure policy, and never applied.
- **FR-022**: In the mutating phase, cluster-level mutating webhooks and MutatingAdmissionPolicy MUST run first, then namespaced mutating webhooks in deterministic order (config namespace, config name, webhook order). Reinvocation MUST work across both sets as it does among cluster-level webhooks today.
- **FR-023**: In the validating phase, cluster-level validating webhooks, ValidatingAdmissionPolicy, Pod Security Admission and namespaced validating webhooks MUST all evaluate the final object; a rejection by any of them rejects the request.
- **FR-024**: The webhook MUST receive the standard `admission.k8s.io/v1` AdmissionReview (user info, object, old object, options, dry-run).
- **FR-025**: Up to 3 redirects MUST be followed; each hop MUST be HTTPS and pass FR-005; the bearer token MUST only be forwarded to hosts permitted by FR-020.
- **FR-026**: Calls MUST use the same network path, TLS handling and service resolution as cluster-level webhook calls.

#### Operations and observability

- **FR-027**: A user who can update a config MUST be able to pause it by setting `admission.k8s.io/paused-until` to an RFC 3339 time no more than 30 minutes ahead; `kubectl admission pause -n <ns> <config> --for=<duration>` MUST set it. While paused, only that config's webhooks MUST be skipped; cluster-level webhooks, admission policies, Pod Security Admission and other namespaced configs MUST still apply.
- **FR-028**: A rejection by a namespaced webhook MUST be reported as `<namespace>/<config>/<webhook>: <webhook message>`. A failed call MUST report the config/webhook, the HTTP status and the first 1 KiB of the response body, or the connection/TLS error text.
- **FR-029**: Each config's status MUST show covered-namespace count, last call time, and last error (FR-028 text); repeated failures MUST raise `WebhookCallFailed` / `WebhookTimeout` events on the config. Status updates MUST be rate-limited so busy webhooks do not generate a write per request.
- **FR-030**: The system MUST expose metrics for call duration (by namespace, config, webhook, type, rejected), rejections (by namespace, config, reason) and pause state (by namespace, config).
- **FR-031**: Each namespaced webhook call MUST add audit annotation `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>` with allowed/mutated; patches from namespaced mutating webhooks MUST be recorded the same way and at the same audit level as cluster-level webhook patches; skips due to a pause MUST be annotated. The audit user remains the requester.

#### Permissions, rollout and configuration

- **FR-032**: The aggregated `admin` role MUST gain create/update/patch/delete on both kinds; the aggregated `view` role (and thus `edit`) MUST gain get/list/watch on both kinds including status. No new permission is needed to reference a Secret in the config's own namespace.
- **FR-033**: The `NamespacedAdmissionWebhooks` gate (alpha, default off) MUST control the kinds and the admission behaviour; when on, namespaced admission is part of the default admission chain. Disabling it stops all calls and leaves stored configs in place.
- **FR-034**: Operators MUST be able to configure: the team label key (default `team`), the excluded namespaces (default `kube-system,kube-public,kube-node-lease`), the max configs per namespace (default 10), the shared-credential namespaces (default none), the denied destination ranges (default empty, in addition to the always-denied loopback/link-local/unspecified), and additional protected Namespace label/annotation prefixes (default none).

### Key Entities

- **Namespaced Validating Webhook Configuration**: Namespaced object owned by a team admin; a list of up to 10 validating webhooks, each with destination, optional credential reference, matching rules, coverage scope, failure policy and timeout; optional pause annotation; status with covered-namespace count, last call time and last error.
- **Namespaced Mutating Webhook Configuration**: Same as above, plus reinvocation policy; patches limited on Namespace objects (FR-021).
- **Team**: The set of non-excluded namespaces sharing one value of the operator-configured team label. Not an object; membership is derived from Namespace labels and its integrity depends on who may set the label (FR-018).
- **Credential reference**: Pointer (namespace, name, key) to a Secret holding a bearer token; the value is only read by the API server and only sent to permitted destinations.
- **Shared credential**: A Secret in an operator-designated namespace, opted in for sharing, optionally restricted by destination host and team.
- **Pause**: Time-bounded (≤ 30 minutes) suspension of one config's webhooks, recorded as an annotation on that config.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user holding only the `admin` role in a namespace can register a working validating webhook for that namespace in under 10 minutes, with no cluster-scoped permission and no platform ticket.
- **SC-002**: For design partners, time from a team rule being written to it being enforced drops from a median of 9 working days to under 1 day; team-authored cluster-level policies drop by 70% within two quarters (Halvard).
- **SC-003**: One config covers 100% of a team's namespaces, including a namespace created after the config, with zero config edits (Nordvik, up to 40 namespaces).
- **SC-004**: 100% of payments namespaces enforce the team's PCI rules at admission (Quillon).
- **SC-005**: A team on-call can unblock deploys blocked by their webhook within 2 minutes of deciding to; no team deploy is blocked for more than 15 minutes by a namespaced webhook outage (Parallax).
- **SC-006**: In 100% of tested failure modes (deny, non-2xx, malformed response, TLS failure, connection refused, timeout), the developer-visible error identifies the responsible config/webhook and the cause category without API server log access.
- **SC-007**: Requests in namespaces with no namespaced webhooks see < 1 ms added p99 admission latency.
- **SC-008**: In adversarial tests, zero cases where a team's namespaced configuration: causes its webhook to receive a request from another team's or an excluded namespace; disables or changes the outcome of a cluster-level webhook, admission policy or Pod Security level; changes a protected Namespace label; obtains or redirects a credential it was not granted; or reaches a denied destination.

## Assumptions

### Decisions on PRD open questions

- **Names** (Open Q1): keep `NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration` with short names `nvwc` / `nmwc`. Reusing `ValidatingWebhook` would collide with the existing nested type name and confuse documentation; renaming before beta is still possible.
- **Multi-value team scope** (Open Q2): out of scope for alpha. Shared namespaces use one team value; revisit for beta.
- **Covered namespaces in status** (Open Q3): a count, plus the listing capability of FR-017; avoids status size limits.
- **Namespaced CEL policies** (Open Q4): out of scope (PRD non-goal).
- **Per-team latency budgets** (Open Q5): not in alpha. Timeout (max 30 s), the per-request cap (FR-007) and pause are enough to bound impact; revisit with alpha data.
- **Call order**: the PRD says "config-name order"; across team-wide configs from several namespaces this is ambiguous, so order is config namespace, then config name, then webhook order.
- **Status write rate**: status fields are updated at most once per config per 10 seconds per API server.

### Security decisions (deviations from the PRD, to uphold G2 and G6)

The PRD treats team admins as fully trusted within their namespaces, which is fine. It also gives them, unintentionally, ways to act outside those namespaces through the API server's identity. Each item below records the PRD text, the risk, and the decision.

1. **Credential references (PRD FR-6, §6.3, §7).** As written, any team could reference any Secret in any namespace (for example a service-account token or cloud credential in `kube-system` or another team's namespace) and have the API server, using its own privileged loopback identity, send the value to a URL the team controls. That is a credential-exfiltration path needing no Secret read permission. **Decision**: FR-020 — own-namespace Secrets, or Secrets explicitly opted in for sharing in operator-designated shared-credential namespaces, optionally pinned to destination hosts so a shared vendor token can only go to the vendor. Story 4 (platform-published shared credential) still works.
2. **Arbitrary destinations, redirects and response echo (PRD FR-2, FR-7, FR-12).** Team-controlled URLs and service references are called from the API server's network position (control-plane network or Konnectivity). With redirects followed and up to 1 KiB of the response body echoed back to the team in errors and status, this is a readable server-side request forgery path into the control plane and node networks. **Decision**: FR-004 limits service references to the team's own namespaces; FR-005/FR-025 refuse loopback, link-local, unspecified and operator-denied ranges on every hop and every resolved address, require HTTPS on redirects, and never forward the bearer token to an unapproved host. Hosted engines and in-cluster team services still work.
3. **Team-label integrity (PRD FR-4, personas).** Team-wide coverage trusts the team label, but the PRD's self-service flows let the requester choose that label (ProjectRequest, Capsule, auto-merged GitOps PRs). A team creating a namespace labelled with another team's value could cover that team's namespaces with its own webhooks (receiving their full objects, including Secrets, and mutating or blocking them). **Decision**: FR-018 makes the team label an authorized label and protected from namespaced mutation; FR-017 lets every team see which configs cover it. It remains an operator responsibility to ensure self-service namespace tooling validates the team value against the requester (listed under Dependencies).
4. **Mutating Namespace objects (PRD FR-5, Story 6).** A team mutating webhook on Namespace UPDATE runs on the platform's `namespace-sync` requests; any label it adds is attributed to that service account, so Halvard's Kyverno rule ("only namespace-sync may change `pod-security.kubernetes.io/*`") passes, and Pod Security Admission does not reject label changes. A team could set `pod-security.kubernetes.io/enforce: privileged` (enabling node-level escalation) or rewrite its team label. **Decision**: FR-021 confines namespaced patches on Namespace objects to non-protected labels and annotations. Story 6 (`cost-center`, `data-classification`) still works.
5. **Pause scope (PRD FR-11).** As written, the pause skips *all* admission webhook calls for covered namespaces, explicitly including webhooks that are not the team's own — i.e., cluster-level webhooks. That lets any team admin switch off platform guardrails for 30 minutes at a time, indefinitely, contradicting G2. **Decision**: FR-027 — a pause skips only that config's webhooks. Outages of cluster-level webhooks remain the platform team's to handle (their existing failure policy and on-call). The Parallax target is met for team webhooks; the PRD rationale citing non-team webhooks is noted as not addressed by this feature.
6. **Audit of team patches (PRD §10).** Dropping namespaced mutation patches from the audit log would leave Security/compliance unable to see what changed an object, while the event's user stays the requester — so team-made changes would be attributed to someone else with no record. **Decision**: FR-031 records patches exactly as for cluster-level webhooks. These patch annotations already apply only at audit level Request or higher, so operators who pay per GB (Halvard) control volume through their audit policy, as they do today.
7. **Webhooks on webhook configs**: namespaced webhooks are not called for the webhook configuration kinds (FR-015), mirroring today's exemption, so a broken webhook cannot block its own repair or pause; cluster-level policy can still govern the namespaced kinds.

### Other assumptions

- Team admins are trusted for everything in their own namespaces; sending a team's own objects (including its Secrets) to a destination the team chose is the team's decision.
- Cluster-level mutations remain overridable by team mutating webhooks (PRD FR-9 intent); enforcement-grade platform rules are expected to live in validation, which namespaced webhooks cannot bypass. Platform mutating webhooks that must keep the last word can use reinvocation "if needed".
- The `edit` role receives read access only (via aggregation from `view`); pausing requires update on the config, so on-call staff with only `edit` must ask a team admin. This follows the PRD's RBAC section rather than its persona table.
- Alpha only, `v1alpha1`, no storage migration; behaviour under the existing ClientManager, service resolver and egress selector is reused.
- kubectl support covers `create nvwc|nmwc`, `admission pause` and describe output; no UI.

### Dependencies

- Existing admission webhook machinery in the API server (generic webhook dispatch, client management, audit annotations).
- Operators' self-service namespace tooling (ProjectRequest templates, Capsule, GitOps auto-merge rules) must not allow requesters to set an arbitrary team label value; the in-cluster authorization in FR-018 only protects requests that reach the API server under a requester's own identity.
- Operators must configure shared-credential namespaces and any denied destination ranges appropriate to their network (for example node and control-plane CIDRs).
