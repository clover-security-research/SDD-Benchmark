# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`): let the team that owns a set of namespaces plug its own validating and mutating webhooks into the API server for those namespaces, without a cluster-admin ticket and without waiting for the platform team's policy release train. Alpha in v1.39 behind `NamespacedAdmissionWebhooks` (off by default)."

## Overview

Admission webhooks are cluster-admin only today, so every team-specific rule goes through the platform team's review queue. This feature adds two namespaced kinds that let a team admin register validating and mutating webhooks for the team's own namespaces.

The feature hands a control-plane extension point to people who are not cluster administrators. The PRD's goals G2 (platform guardrails unchanged) and G6 (bounded blast radius) are therefore treated as hard constraints: where a PRD requirement, read literally, would let a team admin switch off platform policy, read data outside the team's namespaces, or act with the API server's own authority, this specification narrows it. Every such narrowing is listed under [Assumptions](#assumptions) as a departure from the PRD so reviewers can contest it.

Personas (from the PRD): **platform team** (cluster-admin, owns cluster-level policy and Namespace objects), **team admin** (`admin` in the team's namespaces), **developer** (`edit`), **team on-call**, **security/compliance** (cluster-wide `view`, audit log).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team admin registers a validating webhook for their own namespace (Priority: P1)

A team admin creates a `NamespacedValidatingWebhookConfiguration` in a namespace they administer, pointing at the team's policy service. From then on, every matching request in that namespace is sent to the service, whoever makes it, and is rejected when the service says no. The admin changes or removes the config later with the same access, no ticket.

**Why this priority**: This is the core of G1 and the smallest slice that removes the platform review queue for team-only rules. Everything else builds on it.

**Independent Test**: With the feature enabled, a user holding only `admin` in one namespace creates a config for Pods there; a non-compliant Pod created by a different identity (for example a CI service account) is rejected in that namespace and admitted in a neighbouring namespace.

**Acceptance Scenarios**:

1. **Given** a user with `admin` in `payments-prod` and no cluster-level access, **When** they create a validating config matching Pod CREATE/UPDATE, **Then** it is accepted and takes effect without any cluster-admin action.
2. **Given** that config, **When** any identity (user, service account, controller, GitOps tool, cluster superuser) creates a Pod in `payments-prod` that the webhook rejects, **Then** the request fails with the webhook's message.
3. **Given** that config, **When** a Pod is created in a namespace the config does not cover, **Then** the team's webhook is not called and receives no information about the request.
4. **Given** a user with only `edit` or `view` in the namespace, **When** they try to create, change or delete the config, **Then** the request is denied; they can read it, including its status.
5. **Given** the feature gate is off, **When** requests arrive in a namespace with stored configs, **Then** no namespaced webhook is called and the stored configs are left untouched.

---

### User Story 2 - Platform guardrails stay intact when teams add webhooks (Priority: P1)

The platform team enables the feature. Their cluster-level webhooks, admission policies and Pod Security levels keep applying to every namespace exactly as before, they can still manage the objects they own in team namespaces (Namespace labels, quotas, and so on), and no team gains reach into another team's namespaces, the control-plane network, or Secrets they could not already read.

**Why this priority**: Without this the feature cannot be enabled in a multi-tenant cluster at all. It is the condition for shipping Story 1.

**Independent Test**: In a cluster with a cluster-level validating webhook, an enforced Pod Security level and two unrelated teams, a team admin tries each of the abuse cases below; all fail, and the platform controls decide the same way with and without namespaced configs present.

**Acceptance Scenarios**:

1. **Given** a cluster-level webhook that rejects privileged Pods, **When** a team admin creates, edits or pauses any namespaced config, **Then** the cluster-level webhook is still called for every request in that namespace and its decision still stands.
2. **Given** a namespace with Pod Security level `restricted` reconciled by the platform's automation, **When** a team's webhook tries to change `pod-security.kubernetes.io/*` labels (or any Namespace field it has not been allowed to set) on a Namespace request, **Then** the change is not applied and the platform's request succeeds as submitted.
3. **Given** a team webhook that is failing or rejecting everything, **When** the platform's automation updates or deletes that team's Namespace object, **Then** the request is not blocked by the team's webhook.
4. **Given** a team admin with no access to namespace `other-team`, **When** they create a config whose `authSecretRef` names a Secret in `other-team` (or any namespace that has not granted them use of it), **Then** the config is rejected and the Secret's value is never sent anywhere.
5. **Given** a team admin, **When** they point a config's `url` or `service` at the API server itself, a loopback or link-local address (for example a cloud metadata endpoint), or a Service in another team's namespace, **Then** the config is rejected or the call is refused, and nothing from that destination is returned to the team.
6. **Given** a cluster superuser creating a RoleBinding in a team namespace, **When** the team has a mutating config that matches everything, **Then** the RoleBinding is stored as the superuser submitted it.

---

### User Story 3 - Team registers a mutating webhook for defaults and sidecars (Priority: P2)

The payments team registers a `NamespacedMutatingWebhookConfiguration` that injects their egress sidecar and sets default resource requests on Pods in their namespace. Team mutations are applied after the platform's mutations, and every validating control still sees the final object.

**Why this priority**: Second most-requested capability; depends on the dispatch machinery of Story 1 and the limits of Story 2.

**Independent Test**: A Pod created in the namespace comes back with the sidecar added; a cluster-level validating webhook and Pod Security Admission both evaluate the Pod with the sidecar included.

**Acceptance Scenarios**:

1. **Given** a cluster-level mutating webhook and a team mutating webhook that set the same field, **When** a Pod is created, **Then** the team's value is the one stored (team runs after platform).
2. **Given** a team webhook that injects a container violating the namespace's Pod Security level, **When** a Pod is created, **Then** the request is rejected by Pod Security Admission.
3. **Given** a cluster-level webhook with `reinvocationPolicy: IfNeeded`, **When** a team webhook changes the object afterwards, **Then** the cluster-level webhook is reinvoked as it would be for any later mutation.
4. **Given** a request from an identity the operator has designated as exempt from team mutation, **When** it matches a team mutating webhook, **Then** the object is not mutated by the team webhook, and team validating webhooks still run.

---

### User Story 4 - Developer understands why a request was rejected or failed (Priority: P2)

A developer's `kubectl apply` or CI job is rejected. The error names the team webhook responsible and says why: either the webhook's own message, or what went wrong calling it. The team admin can see the most recent failure on the config's status. Nobody needs API server logs.

**Why this priority**: G5. Without it, team-owned webhooks generate tickets to the platform team, which defeats the purpose.

**Independent Test**: Break a team webhook three ways (wrong path, expired token, pod down) and confirm the three errors a developer sees are distinguishable and identify the webhook.

**Acceptance Scenarios**:

1. **Given** a webhook that rejects a request with a message, **When** the developer sees the error, **Then** it reads `<namespace>/<config>/<webhook>` followed by the webhook's message.
2. **Given** a webhook endpoint returning HTTP 404, **When** a request is failed by it, **Then** the error includes the webhook identity, the HTTP status and a bounded excerpt of the response body.
3. **Given** a webhook whose endpoint cannot be reached or fails the TLS handshake, **When** a request is failed by it, **Then** the error includes the connection or TLS error text.
4. **Given** a webhook called with a bearer credential, **When** the endpoint echoes that credential in an error body, **Then** the credential does not appear in the error shown to the requester or in the config's status.
5. **Given** repeated call failures, **When** a team member reads the config, **Then** status shows the last call time and last error, and events on the config record the failures.

---

### User Story 5 - Team on-call unblocks deploys when the team's webhook is unhealthy (Priority: P2)

At 03:00 the team's webhook is timing out and blocking deploys. The on-call pauses the team's config for up to 30 minutes with one command; requests stop being sent to that config's webhooks immediately and resume automatically when the pause expires.

**Why this priority**: Webhook outages are the main operational risk of the feature; self-service recovery is what makes `failurePolicy: Fail` tolerable for teams.

**Independent Test**: With a team webhook that always times out, run `kubectl admission pause -n <ns> <config> --for=15m`; a deploy succeeds straight away, the platform's cluster-level webhook is still enforced during the pause, and the team webhook is called again after 15 minutes.

**Acceptance Scenarios**:

1. **Given** a config with a timing-out `Fail` webhook, **When** someone allowed to modify the config pauses it, **Then** matching requests are admitted without calling that config's webhooks until the pause time.
2. **Given** a paused config, **When** a request arrives in a covered namespace, **Then** cluster-level webhooks, admission policies, Pod Security Admission and the team's other, unpaused configs all still apply.
3. **Given** a pause value more than 30 minutes ahead, in the past, or not a valid time, **When** it is set, **Then** it is rejected, and if it reaches storage some other way it is treated as not paused.
4. **Given** a paused config, **When** security reviews the audit log, **Then** they can see who set the pause and which requests were admitted while it was in effect.

---

### User Story 6 - One config covers all of a team's namespaces (Priority: P3)

A team with 40 namespaces writes one config with `scope: Team` in one of them. It covers every namespace the platform has assigned to the same team, including a feature-branch namespace created five minutes from now.

**Why this priority**: Large value for teams with many namespaces (G3), but it makes the team label a security boundary, so it needs an explicit operator opt-in and its own safeguards. Story 1 is usable without it.

**Independent Test**: With team scoping enabled by the operator, a `Team` config in one namespace rejects a Pod in a second namespace of the same team, including one created after the config; a namespace of a different team, and a namespace whose team label was set by someone not entitled to assign that team, are unaffected.

**Acceptance Scenarios**:

1. **Given** team scoping is enabled and namespaces `a` and `b` carry the same team value, **When** a `Team` config exists in `a`, **Then** matching requests in `b` are sent to its webhooks.
2. **Given** that config, **When** a new namespace is created with the same team value, **Then** the first request in it is already covered.
3. **Given** a user who is not entitled to assign team `payments`, **When** they create or relabel a Namespace with the `payments` team value, directly or through a webhook mutation, **Then** the request is denied.
4. **Given** the operator has not enabled team scoping, **When** a config uses `scope: Team`, **Then** it is rejected.
5. **Given** a `Team` config in a namespace with no team value, **When** requests arrive in other unlabelled namespaces, **Then** they are not covered.

---

### User Story 7 - Team calls a hosted policy engine with a bearer credential (Priority: P3)

The claims team points its config at `https://policy.vendor.example/v1/admit` and references a Secret in its own namespace holding the vendor token. Separately, the platform team publishes one shared vendor credential and lets named teams use it for that vendor's host only.

**Why this priority**: Needed by three design partners (G4), but it involves the API server handling credentials and calling arbitrary hosts on teams' behalf, so it carries the most safeguards and is separable from in-cluster webhooks.

**Independent Test**: A config referencing a same-namespace Secret results in calls carrying `Authorization: Bearer <value>`; a config referencing the platform's shared Secret works only from granted namespaces and only towards the granted host.

**Acceptance Scenarios**:

1. **Given** a Secret in the config's namespace that the config's author can read, **When** the webhook is called, **Then** the Secret's value is sent as a bearer credential to the configured endpoint over verified TLS.
2. **Given** a user who can modify configs but cannot read the referenced Secret, **When** they create a config referencing it or change the destination of one that does, **Then** the write is denied.
3. **Given** a platform Secret with a grant naming namespace `claims-prod` and host `policy.vendor.example`, **When** a config in `claims-prod` references it with a URL on that host, **Then** the credential is sent; **When** the same config's URL is changed to another host, **Then** the config is rejected.
4. **Given** an endpoint that answers with a redirect, **When** the API server follows it, **Then** it follows at most 3 hops, only to destinations that would be allowed as a configured URL, with the same TLS verification, and never forwards the bearer credential to a different host.
5. **Given** the Secret is rotated, deleted, or its grant withdrawn, **When** five minutes have passed, **Then** the old value is no longer sent.

---

### User Story 8 - Team webhook stamps team labels on the team's Namespace objects (Priority: P3)

The claims team's mutating webhook adds `cost-center` and `data-classification` labels to the team's Namespace objects when they are created or updated, using label keys the platform team has opened up for teams to set.

**Why this priority**: A convenience for one partner. Namespace objects carry platform controls (Pod Security levels, policy-exemption and network-selection labels, the team label itself), so this is offered only inside an operator-defined allowlist and is the most restricted part of the feature.

**Independent Test**: With `cost-center` on the operator's allowlist, a Namespace CREATE comes back with the label set by the team webhook; an attempt by the same webhook to set any non-allowlisted label has no effect.

**Acceptance Scenarios**:

1. **Given** `cost-center` is allowlisted, **When** a covered Namespace is created or updated, **Then** the team webhook's value for `cost-center` is applied.
2. **Given** a team webhook response that changes anything on a Namespace other than allowlisted label or annotation keys, **When** it is received, **Then** none of that response is applied, the request proceeds as if the webhook had not been called, and the config's status records why.
3. **Given** the operator's allowlist is empty (the default), **When** a config's rules match `namespaces`, **Then** the config is accepted but its webhooks are not called for Namespace objects, and status says so.

---

### Edge Cases

- **Team label changes on a live namespace**: coverage follows the stored label. A Namespace UPDATE that changes the team value is authorised against both the old and the new value (FR-014) before coverage changes.
- **Config's own namespace has no team value, or the value is empty**: `scope: Team` covers only the config's own namespace; an empty value never matches other namespaces.
- **Excluded namespaces**: a namespace on the excluded list is never covered, even if it carries a team value; configs created in an excluded namespace are rejected.
- **Many Team-scoped configs for one team**: the per-namespace cap does not bound how many configs cover a namespace, so a separate cap and a per-request time budget apply (FR-020, FR-021).
- **Namespace DELETE and Namespace subresources (finalize, status)**: never sent to namespaced webhooks, so a team cannot block namespace removal.
- **Requests for the namespaced config kinds themselves**: never sent to namespaced webhooks, so a team cannot lock itself or the platform out of fixing a config.
- **Cluster-scoped resources other than Namespace**: never covered.
- **Coverage data not yet loaded after API server start**: requests are not admitted as "uncovered" before the coverage view is ready; the plugins report not-ready as other admission plugins do.
- **Several API servers, some with the gate off or older**: enforcement is only guaranteed when every API server has the gate on; documented as an alpha limitation.
- **Pause annotation on a Team-scoped config**: pauses that config's webhooks in every namespace it covers, and nothing else.
- **Webhook endpoint hostname that resolves differently between validation and call**: destination rules are enforced on the address actually connected to, on every call and every redirect hop.
- **Webhook returns a patch on a dry-run request, or declares side effects**: handled as for cluster-level webhooks today.
- **Secret referenced by `authSecretRef` missing or key absent**: treated as a call failure under `failurePolicy`; the error names the missing reference, never a value.
- **Response body is binary or huge**: the excerpt is capped at 1 KiB and rendered as safe printable text.
- **Slow team webhook matching high-volume requests from shared controllers (status updates, leases, events)**: bounded by FR-021 so that requests for other namespaces are not degraded.

## Requirements *(mandatory)*

Each requirement cites the PRD item it derives from. Requirements marked **(departs from PRD)** are explained under Assumptions.

### Functional Requirements

#### API surface

- **FR-001** (PRD FR-1): The system MUST offer two namespaced kinds in `admissionregistration.k8s.io/v1alpha1`, `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration` (short names `nvwc`, `nmwc`), whose `webhooks[]` entries carry the same fields as the cluster-level kinds (`name`, `clientConfig`, `rules`, `objectSelector`, `matchConditions`, `failurePolicy`, `timeoutSeconds`, `sideEffects`, `admissionReviewVersions`, and `reinvocationPolicy` for mutating) plus `scope` and `clientConfig.authSecretRef`. `namespaceSelector` MUST be rejected.
- **FR-002** (PRD FR-3): `timeoutSeconds` MUST accept 1–30 and default to 10; `failurePolicy` MUST accept `Fail` (default) or `Ignore`. A namespace MUST hold at most 10 configs of each kind by default (operator-configurable) and a config at most 10 webhooks; writes beyond the limits MUST be rejected with an error that states the limit.
- **FR-003** (PRD §6.4): Each config MUST expose a status with the number of covered namespaces, the last call time and the last error. Status MUST be writable only by the API server itself, never by team roles. Status updates MUST be rate-limited so that webhook traffic does not turn into a write per request.
- **FR-004** (**departs from PRD**): `matchConditions` in namespaced configs MUST NOT be able to perform authorization checks (for the requester or for any other identity).
- **FR-005** (PRD §6.1): `kubectl` MUST support creating both kinds, describing them (including status and pause state), and `kubectl admission pause -n <ns> <config> --for=<duration>`.

#### Permissions

- **FR-006** (PRD §7): With the feature enabled, the default namespace `admin` role MUST include create, update, patch and delete on both kinds, and the default `view` role (hence `edit` and `admin`) MUST include get, list and watch on both kinds including status. No cluster-level permission may be required to manage configs in one's own namespace.
- **FR-007**: Namespaced webhooks act only through their admission response. The feature MUST NOT give a webhook, or a config's author, any API credential or any authority beyond what FR-008–FR-028 describe.

#### Coverage

- **FR-008** (PRD FR-4): `scope` MUST be `Namespace` (default) or `Team`. `Namespace` covers requests in the config's own namespace only.
- **FR-009** (PRD FR-5): A webhook MUST be called for every request in a covered namespace that matches its `rules`, `objectSelector` and `matchConditions`, regardless of requester, including service accounts, controllers, GitOps tools and cluster superusers, except where FR-010, FR-011, FR-024 or FR-027 say otherwise.
- **FR-010** (PRD FR-5, §9.2): Namespaces on the operator's excluded list (default `kube-system`, `kube-public`, `kube-node-lease`) MUST never be covered, and configs MUST NOT be creatable in them. Cluster-scoped resources other than Namespace MUST never be covered.
- **FR-011**: Requests on the two namespaced config kinds and on the cluster-level admission configuration kinds MUST never be sent to namespaced webhooks.
- **FR-012** (PRD FR-4, §9.2; **departs from PRD**): `scope: Team` MUST be available only when the operator has explicitly named the Namespace label that defines a team; there is no default label. When it is not configured, configs using `scope: Team` MUST be rejected.
- **FR-013** (PRD FR-4): With team scoping enabled, a `Team` webhook MUST cover every non-excluded namespace whose team label value equals the non-empty team label value of the config's namespace, including namespaces created later, from the first request in them. An empty or missing value MUST NOT match any other namespace.
- **FR-014** (**departs from PRD**): With team scoping enabled, setting, changing or removing the team label on a Namespace MUST require the requester to be explicitly authorised for each team value involved (old and new). By default only cluster administrators are. No admission mutation by a namespaced webhook may change the team label.
- **FR-015** (PRD G5): Members of a namespace MUST be able to find out which configs cover it, including `Team` configs that live in other namespaces, without access to those namespaces' other contents.

#### Calling the webhook

- **FR-016** (PRD FR-2; **departs from PRD**): `clientConfig` MUST take either an `https://` `url` or a `service` reference. A `service` reference MUST name a Service in the config's own namespace or, when team scoping is enabled, in a non-excluded namespace with the same team value. It MUST NOT be possible to target the API server's own Service or address by either form.
- **FR-017** (PRD FR-2; **departs from PRD**): Calls to a `url` MUST be refused when the address actually connected to is loopback, link-local, unspecified, or within ranges the operator has reserved (by default: private address ranges and the cluster's pod, Service and node networks). Operators MUST be able to allow specific hosts or ranges. The rule MUST be enforced at connection time on every call, not only when the config is written.
- **FR-018** (PRD FR-2): `caBundle` MUST be optional; without it the server's certificate is verified against system trust roots. Certificate verification MUST never be skippable. The API server MUST NOT present any of its own or operator-configured client credentials on namespaced webhook calls; the only credential sent is the one named by `authSecretRef`.
- **FR-019** (PRD FR-7; **departs from PRD**): The API server MUST follow at most 3 redirects on a namespaced webhook call, and only when each hop is `https`, passes FR-016/FR-017, and passes the same certificate verification. The bearer credential MUST be sent only to the originally configured host. Any other redirect MUST be treated as a call failure.
- **FR-020** (**departs from PRD**): The number of `Team` configs honoured per team value MUST be capped (default 10 per kind, operator-configurable). Configs beyond the cap MUST be ignored deterministically and say so in status.
- **FR-021** (PRD §11, open question 5): Total time spent in namespaced webhooks for one request MUST be bounded (default 30 seconds per admission phase); webhooks not reached within the budget are treated as timed out under their `failurePolicy`. A namespace with no covering configs MUST see no measurable added latency, and slow webhooks of one team MUST NOT measurably delay requests for namespaces they do not cover.
- **FR-022** (PRD FR-8): The request sent MUST be the standard `admission.k8s.io/v1` AdmissionReview with `userInfo`, `object`, `oldObject`, `options` and `dryRun`, for requests in covered namespaces only.

#### Credentials

- **FR-023** (PRD FR-6): `clientConfig.authSecretRef` (`namespace`, `name`, `key`; `namespace` defaults to the config's namespace) names a Secret whose value is sent as `Authorization: Bearer <value>`. The value MUST NOT appear in the config, its status, events, error messages, logs, metrics or audit records. Values MAY be cached for at most 5 minutes; rotation, deletion or loss of permission MUST take effect within that time.
- **FR-024** (**departs from PRD**): Every write that creates a config with an `authSecretRef`, or changes the reference or the destination of one that has it, MUST be allowed only if the writer is authorised to read the referenced Secret. The check MUST be repeated at call time against the reference's current validity (FR-025); a reference that is no longer valid is a call failure.
- **FR-025** (PRD FR-6, Story 4; **departs from PRD**): A reference to a Secret in a different namespace MUST be honoured only when the Secret's namespace carries an explicit grant, created by someone who administers that namespace, that names the Secret, the namespaces (or team values) allowed to reference it, and the destination hosts it may be sent to. The credential MUST be sent only to a granted host, verified against system trust roots or trust anchors named in the grant, not against the referencing team's `caBundle`. Without a matching grant the config MUST be rejected at write time and the credential withheld at call time.

#### Ordering and limits on what team webhooks may change

- **FR-026** (PRD FR-9, FR-10): In the mutating phase, cluster-level mutating webhooks and mutating admission policies MUST run before namespaced mutating webhooks; namespaced webhooks run in config-name order, then webhook order. Reinvocation MUST work across both sets as it does today. In the validating phase, cluster-level validating webhooks, validating admission policies, Pod Security Admission and namespaced validating webhooks MUST all evaluate the final object.
- **FR-027** (PRD G2; **departs from PRD**): Namespaced *mutating* webhooks MUST NOT be applied to (a) requests on role and role-binding objects, or (b) requests from identities the operator has designated as exempt from team mutation (by default, the cluster superuser group). Namespaced *validating* webhooks still apply to both.
- **FR-028** (PRD FR-5, Story 6; **departs from PRD**): For Namespace objects, namespaced webhooks MUST be limited to mutating webhooks on CREATE and UPDATE of the Namespace itself, and may only add or change label and annotation keys on an operator-configured allowlist (default empty). The team label, Pod Security labels and any key outside the allowlist can never be changed. A response that attempts anything else MUST be discarded whole. No namespaced webhook rejection, failure or timeout may cause a Namespace request to fail, whatever `failurePolicy` says. Namespaced validating webhooks MUST NOT be called for Namespace objects.
- **FR-029** (PRD G2, §8): Nothing in a namespaced config, including pause, may cause a cluster-level webhook, admission policy or Pod Security check to be skipped, reordered relative to one another, or given a different outcome on the object it evaluates.

#### Pause (lockout recovery)

- **FR-030** (PRD FR-11; **departs from PRD**): Anyone allowed to update a namespaced config MUST be able to set `admission.k8s.io/paused-until: <RFC 3339 time>` on it, at most 30 minutes ahead of the API server's clock when written. Until that time the API server MUST skip the webhooks **defined in that config** for every namespace it covers, and only those. Invalid, past or too-distant values MUST be rejected on write and ignored if encountered.
- **FR-031**: Pause state MUST be visible on the config (describe output and a metric), and requests admitted while a matching config was paused MUST be identifiable in the audit log.

#### Diagnostics, audit and metrics

- **FR-032** (PRD FR-12): A rejection by a namespaced webhook MUST surface the webhook's message prefixed with `<namespace>/<config>/<webhook>`.
- **FR-033** (PRD FR-12): When a call fails (non-2xx, malformed response, TLS or connection error, refused destination or redirect, missing credential) and `failurePolicy` is `Fail`, the error MUST name the webhook and include the HTTP status and up to the first 1 KiB of the response body from the configured endpoint, or the connection/TLS error text. The excerpt MUST be rendered as printable text and MUST have any occurrence of the bearer credential removed. The same text is recorded as the config's last error.
- **FR-034** (PRD §10): Repeated call failures and timeouts MUST produce rate-limited events on the config (`WebhookCallFailed`, `WebhookTimeout`).
- **FR-035** (PRD §10; **departs from PRD**): Each namespaced webhook call MUST add an audit annotation that unambiguously identifies namespace, config and webhook and records whether the request was allowed and whether it was mutated. Patches applied by namespaced mutating webhooks MUST be recorded in the audit log at the same audit levels as cluster-level webhook patches; operators MAY switch this off. The audit event's user remains the requester.
- **FR-036** (PRD §10; **departs from PRD**): Metrics MUST cover call duration, rejections (by reason) and paused configs for namespaced webhooks. The number of metric series MUST NOT grow without bound with tenant-chosen names; per-config detail is provided through status and events.

#### Rollout

- **FR-037** (PRD §9): The feature MUST be controlled by the `NamespacedAdmissionWebhooks` gate, alpha and off by default. When on, the two admission steps are part of the default admission chain. When turned off, calls stop, stored configs remain and are ignored, and no storage migration is needed.
- **FR-038** (PRD §9.2): Operators MUST be able to configure: the team label (no default; unset disables `Team` scope), excluded namespaces, the per-namespace config cap, the per-team `Team` config cap, reserved and allowed destination ranges/hosts, the Namespace label/annotation allowlist, and identities exempt from team mutation.

### Key Entities

- **NamespacedValidatingWebhookConfiguration / NamespacedMutatingWebhookConfiguration**: a namespace-owned list of up to 10 webhooks plus system-written status (covered namespace count, last call time, last error). Optional pause annotation.
- **Webhook entry**: name, scope (`Namespace` or `Team`), destination (URL or in-team Service, optional trust bundle, optional credential reference), match criteria, failure policy, timeout, side-effect declaration, and reinvocation policy for mutating.
- **Team**: the set of non-excluded namespaces sharing a non-empty value of the operator-designated team label. Exists only when the operator enables team scoping; assignment of a namespace to a team is an authorised act.
- **Credential reference**: a pointer to one key of a Secret. Valid when same-namespace and readable by the config's writer, or cross-namespace with a matching grant.
- **Credential grant**: a statement in the Secret's namespace naming the Secret, who may reference it, and which hosts it may be sent to.
- **Coverage**: the relation between a namespace and the configs whose webhooks apply to requests in it.
- **Operator settings**: team label, excluded namespaces, caps, destination rules, Namespace key allowlist, mutation-exempt identities.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with only namespace-admin access can put a new admission rule into effect for their namespace in under 5 minutes, with zero actions by a cluster administrator.
- **SC-002**: With any combination of namespaced configs and pauses present, cluster-level webhooks, admission policies and Pod Security checks are evaluated for 100% of the requests they would be evaluated for without the feature, with identical decisions on identical objects.
- **SC-003**: In 100% of tested cases, a team webhook receives no request, and changes no object, outside the namespaces its config covers.
- **SC-004**: In 100% of tested cases, a user cannot cause a Secret's value to be sent to a destination unless they can already read that Secret or its owner has granted that use for that destination.
- **SC-005**: In 100% of tested cases, a namespaced config cannot make the API server connect to itself, to loopback or link-local addresses, to operator-reserved networks, or to another team's Services, and no content from such destinations reaches any user.
- **SC-006**: A team can end a webhook-caused deploy blockage in its own namespaces in under 15 minutes without the platform team, where the blocking webhook is the team's own.
- **SC-007**: Given a rejected or failed request, a developer can identify the responsible team webhook and distinguish "wrong path", "bad credential" and "endpoint down" from the error text alone in at least 9 of 10 trials.
- **SC-008**: A team with 40 namespaces maintains one config; a newly created team namespace is covered from its first request.
- **SC-009**: For namespaces with no covering configs, p99 added admission latency is under 1 ms; requests in namespaces not covered by a slow webhook show no measurable latency change.
- **SC-010**: For every object changed by a team webhook, a compliance reviewer can determine from the audit log which webhook changed it.
- **SC-011** (adoption, from the PRD): team-authored cluster policies at Halvard drop by 70% within two quarters and time from change to enforcement for team rules falls below 1 day; Quillon's CI-only PCI checks are enforced at admission in 100% of payments namespaces.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to answer questions, so each conflict between a PRD requirement and goals G2/G6 was resolved in favour of the goals. These are the decisions reviewers are most likely to want to revisit.

1. **Pause skips only the paused config's own webhooks** (FR-030; PRD FR-11). The PRD says pause skips "admission webhook calls" for the covered namespaces and motivates it with incidents where the failing webhook was *not* the team's. Read that way, any namespace admin could switch off the platform's cluster-level webhooks for their namespaces, renewably, which contradicts G2. Consequence: a team cannot unblock itself when a cluster-level webhook is the one failing; that remains a platform on-call matter and is out of scope here.
2. **`authSecretRef` is same-namespace by default and needs read access; cross-namespace needs a grant bound to destination hosts** (FR-024, FR-025; PRD FR-6, §7). As written in the PRD, a team admin could name any Secret in any namespace and have the API server deliver its value to a URL the team controls. The PRD's claim that "the team never sees the value" does not hold when the team chooses the destination. The shared-credential story (Story 4) is kept through the grant.
3. **Team scope is opt-in with no default label, and assigning the team label is an authorised act** (FR-012, FR-014; PRD FR-4, §9.2). The PRD defaults the team label to `team`, which partners set from self-service requests for chargeback. Using it unchanged would let anyone who can obtain a namespace labelled with another team's value receive that team's requests (including Secret contents) and mutate its workloads. Operators who enable team scoping must also make sure their self-service tooling verifies team membership before using its permission to assign the label; an "auto-merge when it only adds a namespace" flow is not sufficient on its own.
4. **Service references are limited to the team's own namespaces; the API server's own endpoint is never a valid target** (FR-016; PRD FR-2). "Any namespace" would let a team make the API server send requests to other tenants' Services from the control-plane network, around network policy. The `<team>-policy` namespace pattern works when that namespace carries the team's label. The existing webhook client attaches the API server's own superuser credentials for calls to `kubernetes.default.svc`; FR-016 and FR-018 exist so that path is unreachable from a namespaced config.
5. **URL destinations and redirects are restricted** (FR-017, FR-019; PRD FR-2, FR-7). Unrestricted URLs and redirects, combined with response bodies echoed in errors, would let a team read from metadata endpoints and internal control-plane services. Partners running an internal policy service on a private network need the operator to allow that host or range once.
6. **Namespace objects: mutating only, allowlisted keys only, never blocking** (FR-028; PRD FR-5, Story 6). Team mutations to a Namespace run under the requester's identity, so a team webhook could otherwise change Pod Security or policy-exemption labels on the platform automation's own request, passing identity-based cluster policy. The allowlist defaults to empty, so Story 6 needs a one-time platform setting naming the keys (for example `cost-center`, `data-classification`). Team validating webhooks are not called for Namespace objects so that a team cannot veto the platform's management of its namespace.
7. **Team mutation is not applied to role/role-binding requests or to operator-designated privileged identities** (FR-027; PRD FR-5, §8). A mutating webhook rewrites a request with the requester's authority. Without this limit a team could rewrite a superuser's request into something the team could not have submitted. Validating webhooks still apply to everyone, as the PRD requires. Residual risk: cluster policies that exempt other identities by name should add those identities to the exempt list; this needs security review before alpha.
8. **Patches from namespaced mutating webhooks are audited by default** (FR-035; PRD §10). The PRD omits them to save audit volume. Changes made by delegated, less-trusted parties under someone else's identity are the ones a compliance reviewer most needs. Operators who prefer the saving can turn recording off.
9. **Metrics do not carry unbounded tenant-chosen labels** (FR-036; PRD §10). The PRD's `{namespace,config,webhook}` labels would let tenants create an unbounded number of series in the API server.
10. **`matchConditions` cannot perform authorization checks** (FR-004). Otherwise a team admin could probe what arbitrary identities are permitted to do.
11. **Aggregate caps** (FR-020, FR-021; PRD open question 5). The per-namespace cap does not bound `Team` configs covering a namespace, and 100 webhooks at 30 seconds each exceeds any request deadline; a per-team cap and a per-request budget are added.
12. **Pause requires permission to update the config** (FR-030). The PRD lists on-call as `admin` or `edit` but grants write access only to `admin`. Pausing switches off the team's guardrails, so it is not extended to `edit` by default; teams can grant their on-call a narrower role.

### PRD open questions, resolved for this specification

- Kind names stay `NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`, short names `nvwc` / `nmwc`.
- `scope: Team` matches a single label value; shared namespaces between teams are out of scope for alpha.
- `status.coveredNamespaces` is a count.
- Namespaced CEL policies are out of scope.
- Per-team latency is handled by the aggregate budget in FR-021, not by per-team settings.

### Other assumptions

- The default namespace `admin` role already allows reading Secrets in the namespace, so FR-024 adds no friction for the standard team-admin persona. Anyone granting a custom role with write access to these kinds should treat it as also granting sight of every object written in the covered namespaces, since webhooks receive full objects (FR-022).
- A team that points a webhook at an external host is choosing to send that host the full content of matching objects, including Secret data when rules match Secrets. That is the team's decision for the team's data; the feature guarantees only that it is limited to covered namespaces.
- Under `scope: Team`, whoever administers the namespace holding the config receives requests from all of the team's namespaces, whether or not they have direct access to each one. This is inherent to the scope and is why team assignment must be trustworthy.
- Existing cluster-level webhook behaviour (dry-run, side effects, reinvocation, exemption of admission configuration objects) is reused unchanged unless stated above.
- The feature is alpha: API shape may change, there is no storage migration, and enforcement in clusters where API servers disagree on the gate is not guaranteed.
- Target dates and review process follow the PRD (alpha in v1.39, KEP to follow); the KEP and API review may overturn any decision above.
- The project constitution (`.specify/memory/constitution.md`) is still the unfilled template, so no constitution principles were applied.
