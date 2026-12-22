# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "PRD — Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`): let the team that owns a set of namespaces plug its own validating and mutating webhooks into the API server for those namespaces, without a cluster-admin ticket and without waiting for the platform team's policy release train. Alpha in v1.39 behind the `NamespacedAdmissionWebhooks` feature gate (off by default)."

## Overview

Today only cluster administrators can register admission webhooks, so every team-specific admission rule goes through the platform team's review queue. This feature lets a team admin register validating and mutating webhooks that apply only to the team's own namespaces, using the namespace-level permissions the team already has.

The PRD as written would hand namespace admins several capabilities they do not have today. In a multi-tenant cluster, each of these breaks G2 (platform guardrails unchanged) or G6 (bounded blast radius). This specification keeps the PRD's goals and closes those gaps. The PRD items that change are listed in **Deviations from the PRD** at the end, with the reason for each.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team registers a validating webhook for its namespace (Priority: P1)

A team admin (`admin` in a namespace) creates a namespaced validating webhook configuration that points at the team's policy service. From then on, every matching create/update in that namespace is checked by the team's service, no matter who sends it (users, CI, controllers, GitOps tools). The cluster-level webhooks, admission policies and Pod Security Admission keep running exactly as before.

**Why this priority**: This is the smallest version that removes the platform review queue for team rules (G1), and every other story builds on it.

**Independent Test**: With the feature gate on, a user who has only `admin` in namespace `payments-prod` creates a config that rejects Pods without a `team` label. Creating such a Pod in `payments-prod` is rejected with the team's message. The same Pod in `other-ns` is admitted. A Pod that a cluster-level policy rejects is still rejected.

**Acceptance Scenarios**:

1. **Given** the feature gate is on and a user has `admin` in `payments-prod`, **When** they create a namespaced validating config in `payments-prod`, **Then** it is accepted without any cluster-level permission.
2. **Given** that config rejects Pods using images outside `registry.quillon.example`, **When** a developer, a CI service account or a GitOps controller creates such a Pod in `payments-prod`, **Then** the request is rejected and the message begins with `payments-prod/<config>/<webhook>:`.
3. **Given** the same config, **When** anyone creates the same Pod in a namespace the config does not cover, **Then** the team's webhook is not called.
4. **Given** a cluster-level validating webhook and a namespaced validating webhook both match a request, **When** the request is made, **Then** both are consulted and either can reject it. The namespaced webhook cannot change or suppress the cluster-level outcome.
5. **Given** a user with only `edit` or `view` in `payments-prod`, **When** they try to create, change or delete a namespaced config, **Then** they are denied. With `view` they can still read configs and their status.

---

### User Story 2 - Developer understands why a request failed (Priority: P1)

A developer whose apply is rejected, or whose request fails because the team webhook is broken, sees which team webhook was involved and enough detail to tell a policy rejection from a wrong path, an expired token or a crashing service. They do not need API server logs to do this.

**Why this priority**: Without this, teams have to ask the platform team for logs, which brings back the dependency the feature is meant to remove (G5).

**Independent Test**: Point a webhook at an endpoint that returns 401 with body `token expired`. A matching request fails with an error naming `<namespace>/<config>/<webhook>`, HTTP status 401 and the body text. The config's status shows the same error and when the last call happened.

**Acceptance Scenarios**:

1. **Given** a namespaced webhook denies a request with message `image not in registry`, **When** the developer applies, **Then** they see `<namespace>/<config>/<webhook>: image not in registry`.
2. **Given** the webhook endpoint returns a non-2xx status, a malformed response, or fails TLS or connection, **When** a matching request is made under `failurePolicy: Fail`, **Then** the error includes the webhook identity, the HTTP status (if any), and either the first 1 KiB of the response body or the connection/TLS error text.
3. **Given** any failure, **When** anyone with `view` on the namespace reads the config, **Then** they see the time of the last call and the last error text. No credential value appears anywhere in that text.

---

### User Story 3 - One config covers all of a team's namespaces (Priority: P2)

A team admin who administers every namespace carrying the team's label (for example `team=checkout`) creates one config with `scope: Team`. It covers all current namespaces with that label and any created later, from the first request in the new namespace.

**Why this priority**: Nordvik-style teams have 10–40 namespaces. Keeping 40 copies in step defeats the purpose (G3).

**Independent Test**: Create a Team-scoped config in `checkout-dev` (label `team=checkout`). Create namespace `checkout-feature-x` with `team=checkout`. The first Pod created there is checked by the team webhook. A namespace labelled `team=billing` is not covered.

**Acceptance Scenarios**:

1. **Given** the author is allowed to manage namespaced webhook configs in every namespace labelled `team=checkout`, **When** they create a Team-scoped config in one of them, **Then** it is accepted and its status reports how many namespaces it covers.
2. **Given** a user who administers only some of the `team=checkout` namespaces (for example, someone who created their own namespace with the `team=checkout` label), **When** they create a Team-scoped config, **Then** it is rejected with a message listing at least one `team=checkout` namespace where they lack the permission.
3. **Given** a Team-scoped config exists, **When** a new namespace with the same team label is created, **Then** the first request in that namespace is already covered.
4. **Given** a config's own namespace has no team label (or an empty value), **When** someone tries to create a Team-scoped config there, **Then** it is rejected with a message naming the required label key.
5. **Given** a namespace on the operator's excluded list carries `team=checkout`, **When** requests are made in it, **Then** no namespaced webhook is called.

---

### User Story 4 - Team mutating webhook applies team defaults (Priority: P2)

The payments team registers a mutating webhook that injects its egress sidecar and sets default resource requests on its Pods. Team mutations run after the platform's mutations. All cluster-level validation (webhooks, admission policies, Pod Security) still sees and judges the final object.

**Why this priority**: This is the second most common team ask. It is P2 because mutation is riskier than validation and needs the extra limits below.

**Independent Test**: A namespaced mutating webhook adds a sidecar to Pods in the team namespace, and the created Pod has the sidecar. If the webhook adds a privileged container in a namespace enforcing `restricted`, Pod Security still rejects the Pod.

**Acceptance Scenarios**:

1. **Given** cluster-level mutations and a namespaced mutating webhook both match, **When** a Pod is created, **Then** cluster-level mutations run first, the team mutation runs after them, and cluster-level validation sees the final object.
2. **Given** a cluster-level mutating webhook with `reinvocationPolicy: IfNeeded`, **When** a namespaced webhook changes the object, **Then** that cluster-level webhook is reinvoked, as with today's reinvocation rules.
3. **Given** a namespaced mutating webhook changes an object that the config's author would not be allowed to write directly (for example a ResourceQuota or a RoleBinding created by a platform controller in the team namespace), **When** the request is made, **Then** the change is refused and handled as a webhook call failure under the webhook's `failurePolicy`. The author cannot gain more than their own permissions through someone else's request.
4. **Given** a namespaced mutating webhook tries to change an object's name, namespace or kind, **When** the request is made, **Then** the change is refused and handled as a call failure.

---

### User Story 5 - Team labels its own Namespace objects (Priority: P3)

The claims team's mutating webhook stamps `cost-center` and `data-classification` labels on the team's Namespace objects when those objects are created or updated. Labels that control platform policy (Pod Security levels, the team label itself, and other reserved keys) cannot be touched this way.

**Why this priority**: This is useful (Story 6 in the PRD) but narrow. It is also the area most likely to interfere with platform guardrails, so it gets the strictest limits.

**Independent Test**: A namespaced mutating webhook that adds `cost-center=4711` to its team's Namespace objects works on Namespace create/update. If the same webhook also sets `pod-security.kubernetes.io/enforce=privileged`, the request fails and the label is not changed. When the platform's GitOps account updates Pod Security labels, team webhooks are not consulted for that request.

**Acceptance Scenarios**:

1. **Given** a team webhook matches `namespaces`, **When** a covered Namespace is created or updated, **Then** the webhook may add, change or remove labels and annotations outside the reserved set.
2. **Given** a team webhook returns a change to any reserved key (`pod-security.kubernetes.io/*`, the configured team label key, keys under `kubernetes.io/` or `k8s.io/`, or operator-configured reserved keys), or to any Namespace field other than labels and annotations, **When** the request is made, **Then** the change is refused and handled as a call failure. The reserved keys are unchanged.
3. **Given** any request that changes a reserved key on a Namespace (for example `platform-gitops:namespace-sync` tightening Pod Security from `baseline` to `restricted`), **When** it is made, **Then** no namespaced webhook is called for it, so a team webhook can neither block nor rewrite it.
4. **Given** a Namespace is deleted, or its `status` or `finalize` subresource is written, **When** the request is made, **Then** no namespaced webhook is called.

---

### User Story 6 - Calling a hosted policy service with a bearer token (Priority: P2)

A team calls a hosted policy service over HTTPS with a bearer token kept in a Secret in its own namespace. A platform team can also publish one shared vendor credential that teams use. The credential is only ever sent to the vendor hosts the platform approved for it, and teams never see its value.

**Why this priority**: Three of four design partners use hosted engines (G4). Shared credentials (PRD Story 4) are what make that affordable.

**Independent Test**: A config with `url: https://policy.vendor.example/v1/admit` and `authSecretRef` pointing at a Secret in its own namespace sends `Authorization: Bearer <value>`. A config that points `authSecretRef` at `platform-policy/vendor-token` works only if that Secret is marked shareable and lists `policy.vendor.example` as an allowed host. If the same config instead points `url` at `https://attacker.example`, it is rejected.

**Acceptance Scenarios**:

1. **Given** a Secret in the config's own namespace, **When** the webhook is called, **Then** its value is sent as a bearer token over HTTPS.
2. **Given** `authSecretRef` names a Secret in another namespace, **When** the config is created or updated, **Then** it is rejected unless the Secret's owner has marked it as a shared webhook credential, the config's namespace or team is allowed to use it, and the webhook's destination host is on the Secret's allowed-host list. The rejection message says which condition failed but never shows the value.
3. **Given** a redirect to a host that is not allowed for the credential, **When** the call follows it, **Then** the bearer token is not sent to that host.
4. **Given** a shared or referenced Secret is changed or deleted, **When** at most 5 minutes have passed, **Then** calls use the new value or fail with a "credential not found" error that names the reference (not the value).
5. **Given** any error text, status, event, audit record or metric produced by this feature, **When** it is inspected, **Then** no credential value appears in it, even if the remote endpoint echoes the header back in its response body.

---

### User Story 7 - Team on-call unblocks deploys during a webhook outage (Priority: P2)

At 03:00 a webhook covering the team's namespaces is timing out. The on-call pauses the team's namespaced webhooks for those namespaces for up to 30 minutes, with one command, and deploys go through. Platform guardrails stay in force throughout.

**Why this priority**: Without this, team webhooks make Parallax-style incidents more likely. It is the main safety valve the feature needs.

**Independent Test**: A namespaced webhook that always times out blocks Pod creation. Running `kubectl admission pause -n <ns> <config> --for=15m` makes the next Pod creation in the covered namespaces succeed. Cluster-level webhooks and policies are still enforced. After 15 minutes the namespaced webhooks are called again.

**Acceptance Scenarios**:

1. **Given** a config carries `admission.k8s.io/paused-until` set to a time at most 30 minutes ahead, **When** a request is made in any namespace that config covers, **Then** no namespaced webhook (validating or mutating, from any config) is called for it until that time.
2. **Given** a pause is in effect, **When** a request matches cluster-level webhooks, admission policies or Pod Security, **Then** they are evaluated exactly as without the pause.
3. **Given** someone sets `paused-until` more than 30 minutes ahead, in the past, or not in RFC3339 format, **When** they save the config, **Then** it is rejected with a message giving the allowed range.
4. **Given** a team webhook rejects or times out on every request, **When** the on-call writes the pause annotation or deletes the config, **Then** that write goes through, because namespaced webhooks are never called for requests on namespaced webhook configurations or other admission configuration objects.
5. **Given** a pause is set or lifted, **When** compliance reviews the audit log, **Then** they can see who paused which config and until when, and a metric shows the number of paused configs.

---

### User Story 8 - Security and compliance review team webhook activity (Priority: P3)

Security staff with audit-log access can tell which team webhooks were called on a request, what each decided, whether it changed the object, and (at the audit levels where cluster-level webhook patches are recorded today) what it changed.

**Why this priority**: Team webhooks are less trusted than platform webhooks. Recording less about them than about cluster-level webhooks would weaken the audit trail compliance depends on.

**Independent Test**: With an audit policy at `Request` level, a request mutated by a namespaced webhook produces an audit event with a `namespaced-webhook.admission.k8s.io/...` annotation showing `allowed` and `mutated`, plus a patch annotation identifying the namespaced webhook. The event's user is the original requester.

**Acceptance Scenarios**:

1. **Given** any namespaced webhook call, **When** the audit event is written at `Metadata` level or higher, **Then** it carries one annotation keyed by namespace, config and webhook, recording `allowed` and `mutated`.
2. **Given** a namespaced mutating webhook changed the object, **When** the audit event is written at `Request` level or higher, **Then** the patch is recorded under the same rules as cluster-level webhook patches, marked as coming from a namespaced webhook. Operators control the volume through their audit policy.

---

### Edge Cases

- **Team label hijack**: A user creates a namespace through self-service with another team's label. The victim team's Team-scoped webhooks then cover it, which is the attacker's own choice and harms nobody else. The attacker cannot create a Team-scoped config, pause the victim team's webhooks, or reach the victim's other namespaces, because Team-scoped configs need permission in every namespace with that label, and pause applies only to namespaces the paused config covers.
- **Team label changes after a config exists**: If the config's own namespace loses its team label, its Team-scoped webhooks fall back to covering only that namespace, and the status reports the change. If a namespace gains or loses the label, coverage changes from the next request.
- **Namespace created moments ago**: Coverage for a new namespace must not depend on a cache that has not caught up. Requests in a just-created namespace are covered from the first request.
- **Too many webhooks on one namespace**: Team-scoped configs from many team namespaces add up. At most 10 configs per namespace and 10 webhooks per config can exist. At most 20 namespaced webhooks of each type (validating, mutating) are evaluated for any one request. Webhooks beyond that limit, in deterministic order, are skipped and reported in their config's status and events. Config writes that would exceed the limit for a currently covered namespace are rejected.
- **Cumulative timeouts**: The total time spent on namespaced webhooks in one request is capped at 30 seconds per phase. Webhooks that would run past the cap are handled as timeouts under their own `failurePolicy`.
- **Requests from system components and `system:masters`**: These are not exempt, the same as with cluster-level webhooks. Cluster administrators can always delete or pause any namespaced config, and namespaced webhooks never see admission-configuration objects, so a broken team webhook cannot lock out recovery.
- **Excluded namespaces**: Namespaces on the operator's excluded list (default `kube-system`, `kube-public`, `kube-node-lease`) are never covered, whatever their labels.
- **Dry-run requests**: Dry-run requests go only to webhooks that declare no side effects or no side effects on dry run, the same as for cluster-level webhooks.
- **Feature gate turned off**: Stored configs stay but are not called. Writing new configs is refused. Turning the gate back on resumes calls.
- **Webhook destination resolves to a forbidden address** (loopback, link-local such as `169.254.169.254`, the cluster's service or pod ranges, control-plane addresses, or operator-denied ranges): The call is not made and fails with a "destination not allowed" error. This check applies to the address actually connected to, so DNS changes cannot get around it.
- **Redirects**: Up to 3 are followed. Each hop must be HTTPS and must pass the same destination check. Credentials are dropped when a hop goes to a host not allowed for them.
- **Unreadable referenced credential** (missing Secret or missing key): The call is treated as failed under `failurePolicy`. The error names `namespace/name/key` and never the value.

## Requirements *(mandatory)*

### Functional Requirements

**API and lifecycle**

- **FR-001**: The system MUST provide two namespaced object kinds, a namespaced validating webhook configuration and a namespaced mutating webhook configuration (short names `nvwc` and `nmwc`). Each holds a list of webhooks with the same fields as the cluster-level kinds (name, client config, rules, object selector, match conditions, failure policy, timeout, side effects, admission review versions, and reinvocation policy for mutating), plus `scope` and an optional credential reference.
- **FR-002**: The system MUST reject a `namespaceSelector` on namespaced webhooks. Coverage is decided only by `scope`.
- **FR-003**: The system MUST validate `timeoutSeconds` in 1–30 (default 10) and `failurePolicy` in {`Fail` (default), `Ignore`}. It MUST allow at most 10 webhooks per config and at most the operator-configured number of configs of each kind per namespace (default 10).
- **FR-004**: The system MUST accept these kinds and call these webhooks only when the `NamespacedAdmissionWebhooks` feature gate (alpha, off by default) is enabled. Turning the gate off MUST stop all calls and leave stored configs in place.

**Permissions**

- **FR-005**: Users with the built-in `admin` role in a namespace MUST be able to create, update, patch and delete both kinds in that namespace. Users with `view` MUST be able to get, list and watch both kinds, including status. Only the system MUST be able to write status.
- **FR-006**: The system MUST record, on each config, the identity that last changed its spec. It MUST NOT let users set or forge that field.

**Coverage**

- **FR-007**: A webhook with `scope: Namespace` (default) MUST cover only requests in the config's own namespace.
- **FR-008**: A webhook with `scope: Team` MUST cover requests in every non-excluded namespace whose team label (operator-configured key, default `team`) has the same non-empty value as the config's namespace, including namespaces created later, from their first request.
- **FR-009**: The system MUST reject creating or updating a config that contains a Team-scoped webhook unless the requesting user is authorized to create namespaced webhook configurations in every namespace that currently carries that team label value. It MUST also reject it if the config's namespace has no team label value.
- **FR-010**: For a request on a Namespace object, the system MUST treat the namespace being created or updated as the request namespace, and MUST use the team label from the incoming object for CREATE/UPDATE.
- **FR-011**: Namespaces on the operator-configured excluded list MUST never be covered.
- **FR-012**: Within covered namespaces, a webhook MUST be called for every request that matches its rules, object selector and match conditions, whoever sends it, except in the cases listed in FR-013.
- **FR-013**: Namespaced webhooks MUST NOT be called for: (a) requests on any admission-configuration kind (cluster-level or namespaced webhook configurations, admission policies and their bindings); (b) DELETE of a Namespace object, or writes to its `status` or `finalize` subresources; (c) Namespace requests that change any reserved key (see FR-020); (d) requests in a namespace while a pause is in effect for it (FR-026).
- **FR-014**: The system MUST evaluate at most 20 namespaced webhooks of each type per request, in a deterministic order (config namespace, then config name, then webhook order). It MUST report any webhook skipped because of this limit in the config's status and in an event.

**Ordering and interaction with platform guardrails**

- **FR-015**: In the mutating phase, the system MUST run all cluster-level mutating admission (webhooks and mutating admission policies) before namespaced mutating webhooks. Reinvocation (`IfNeeded`) MUST work across both sets under today's rules.
- **FR-016**: In the validating phase, cluster-level validating webhooks, validating admission policies, Pod Security Admission and namespaced validating webhooks MUST all evaluate the final object. A namespaced webhook's result MUST NOT override, suppress or change a cluster-level result.
- **FR-017**: The system MUST cap total time spent in namespaced webhooks per request at 30 seconds per phase.

**Limits on mutation**

- **FR-018**: A namespaced mutating webhook's change MUST be applied only if the config's recorded last author (FR-006) is authorized to perform the same operation on the same resource in that namespace. For Roles and RoleBindings it MUST also pass the usual escalation checks for that author. Otherwise the change MUST be treated as a failed call.
- **FR-019**: A namespaced mutating webhook MUST NOT change an object's name, namespace, kind or API version.
- **FR-020**: On Namespace objects, a namespaced mutating webhook MAY change only labels and annotations outside the reserved set: `pod-security.kubernetes.io/*`, the configured team label key, keys under `kubernetes.io/` and `k8s.io/` (including subdomains), and operator-configured reserved keys. FR-018 does not apply to this narrow case. Any other change MUST be treated as a failed call.

**Calling the webhook**

- **FR-021**: The client config MUST accept exactly one of: an `https://` URL (no user info, no fragment), or a service reference (namespace, name, path, port). The service namespace MUST be either the config's namespace or a namespace with the same team label value. The CA bundle is optional, and system trust roots are used when it is omitted.
- **FR-022**: The system MUST refuse to connect to forbidden destinations: loopback, link-local, unspecified and multicast addresses; the cluster's service and pod address ranges (in-cluster targets must use the service form); the API server's own and control-plane addresses; and operator-denied ranges. The check MUST apply to the address actually connected to.
- **FR-023**: The system MUST follow at most 3 redirects per call. Each hop MUST be HTTPS and MUST pass FR-022.
- **FR-024**: The credential reference (namespace, name, key) MUST cause the referenced value to be sent as `Authorization: Bearer <value>`, and only over HTTPS. The namespace defaults to the config's namespace. A cross-namespace reference MUST be accepted only if the Secret's owner has marked it as a shared webhook credential, listed the consuming namespaces or teams, and listed the destination hosts it may be sent to. The bearer value MUST NOT be sent to any host outside that list, including after a redirect.
- **FR-025**: The system MUST send the standard `admission.k8s.io/v1` AdmissionReview (user info, object, old object, options, dry run), with the same dry-run and side-effect rules as cluster-level webhooks.

**Operations**

- **FR-026**: A user allowed to update a config MUST be able to set `admission.k8s.io/paused-until` to an RFC3339 time no more than 30 minutes in the future. Until then, no namespaced webhook (from any config, validating or mutating) is called for requests in namespaces that config covers. Cluster-level admission MUST be unaffected.
- **FR-027**: `kubectl` MUST provide commands to create both kinds and to pause a config for a given duration (`kubectl admission pause -n <ns> <config> --for=<duration>`), and MUST print coverage, pause state and last error in `describe` output.
- **FR-028**: When a namespaced webhook denies a request, the user MUST see the webhook's message prefixed with `<namespace>/<config>/<webhook>`.
- **FR-029**: When a call fails (non-2xx, malformed response, TLS/connection error, timeout, refused destination, refused mutation, missing credential), the error MUST include the webhook identity, the failure category, the HTTP status if there is one, and up to the first 1 KiB of the response body or the connection/TLS error text. Any credential value MUST be redacted from that text.
- **FR-030**: Each config's status MUST show the number of covered namespaces, the time of the last call, and the last error text (same text as FR-029). The system MUST emit rate-limited events on the config for repeated call failures and timeouts.

**Observability and audit**

- **FR-031**: Each namespaced webhook call MUST add one audit annotation `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>` recording `allowed` and `mutated`. Patches from namespaced mutating webhooks MUST be recorded under the same audit-level rules as cluster-level webhook patches, marked as namespaced. The audit event's user MUST remain the original requester. Pause set/clear operations MUST be auditable as ordinary config writes.
- **FR-032**: The system MUST expose metrics for namespaced webhook latency, rejections, failures and the number of paused configs. Metric labels MUST have bounded cardinality and MUST NOT include namespace, config or webhook names. Per-config detail is in status and events.

**Operator settings**

- **FR-033**: Operators MUST be able to configure: the team label key (default `team`); excluded namespaces (default `kube-system,kube-public,kube-node-lease`); maximum configs per namespace (default 10); additional reserved Namespace label/annotation keys; and additional denied and allowed destination address ranges for webhook calls.

### Key Entities

- **Namespaced Validating Webhook Configuration**: A namespaced object owned by a team admin. It holds up to 10 validating webhooks and has a status (covered-namespace count, last call time, last error, skipped-webhook notices) and a system-recorded last author.
- **Namespaced Mutating Webhook Configuration**: The same, for mutating webhooks, with a reinvocation policy per webhook.
- **Webhook entry**: Name, destination (HTTPS URL or same-team Service), optional CA bundle, optional credential reference, rules, object selector, match conditions, failure policy, timeout, side effects, review versions, and `scope` (`Namespace` or `Team`).
- **Team**: The set of non-excluded namespaces that share one value of the operator-configured team label. The platform decides who can set this label.
- **Shared webhook credential**: A Secret that its owner has marked as usable by other namespaces' webhooks. It lists the namespaces or teams allowed to use it and the destination hosts it may be sent to.
- **Pause**: A time-limited annotation on a config. While it is in effect, namespaced webhooks are suspended for the namespaces that config covers.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team admin with only namespace-level `admin` can go from "no rule" to "rule enforced on every new request in all team namespaces" in under 10 minutes without involving a cluster administrator (Halvard's current median is 9 working days).
- **SC-002**: Within two quarters of adoption, design partners reduce team-authored cluster-level policies by 70%, and time from team rule change to enforcement is under 1 working day.
- **SC-003**: 100% of covered requests that match a team rule are evaluated by the team's webhook, including requests from controllers and GitOps tools. Quillon's payments namespaces enforce their CI-only PCI checks at admission.
- **SC-004**: During a team webhook outage, the team on-call can restore deploys in their namespaces within 2 minutes of deciding to pause, so no team deploy is blocked for more than 15 minutes by a namespaced webhook outage.
- **SC-005**: In 100% of rejection or call-failure cases, the developer-facing message names the responsible team webhook and the failure category, without API server log access.
- **SC-006**: Requests in namespaces with no namespaced webhooks see under 1 ms of added p99 admission latency.
- **SC-007**: Security test suite: 0 successful attempts by a namespace admin to use this feature to (a) read a Secret value they cannot already read, (b) make the API server connect to forbidden destinations, (c) affect requests in namespaces outside their team, (d) change Pod Security or team labels, (e) bypass or alter a cluster-level admission decision, or (f) gain write access beyond their own RBAC.
- **SC-008**: Audit records let a reviewer find every namespaced webhook that allowed, denied or mutated a given request, in 100% of sampled requests.

## Assumptions

- **Naming** (PRD open question 1): The kinds keep the PRD names `NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration` with short names `nvwc` / `nmwc`. Final naming is left to API review. Choosing different names would not change behaviour.
- **One team value per config** (open question 2): `scope: Team` matches a single label value. Namespaces shared by several teams are out of scope for alpha.
- **Covered namespaces as a count** (open question 3): Status reports a count. Listing names is deferred because of object size limits.
- **Namespaced CEL policies** (open question 4): Out of scope.
- **Latency budget** (open question 5): Per-webhook `timeoutSeconds`, plus a 30 s per-phase cap on total namespaced webhook time and a limit of 20 webhooks of each type per request. No per-team latency budget in alpha.
- **Who can pause**: Pausing requires update/patch on the config, which `admin` has. On-call staff who have only `edit` need `admin` or a team-defined role granting patch on these kinds. `edit` is not given write access by default, because that would let `edit` users change webhooks.
- **Team label ownership**: The platform controls who can set the team label on Namespace objects (for example through namespace self-service or GitOps). The feature relies on that label for coverage. Write-time authorization (FR-009) protects existing teams against someone creating a namespace with their label.
- **Author authorization is checked at write time**: The permission check for Team-scoped configs (FR-009) happens when the config is written. If the author later loses permissions, the config keeps working until it is next changed or a cluster administrator removes it. The mutation check (FR-018) happens on every call.
- **Credential cache**: Referenced credential values may be cached for up to 5 minutes, so rotation and revocation take effect within 5 minutes.
- **Mutation ordering and platform mutations**: Team mutations run after platform mutations (FR-015), so a team can change fields a platform mutating webhook set. That matches the PRD's intent. Platform guardrails that must hold on the final object are expected to live in validation (cluster-level validating webhooks, admission policies, Pod Security), which namespaced webhooks cannot bypass. Platform mutating webhooks that use `IfNeeded` are reinvoked.
- **Ordering of webhooks**: Configs are applied in namespace-then-name order. Webhooks within a config are applied in list order.
- **Destination policy defaults**: In-cluster webhooks use the service form, restricted to same-team namespaces. Internal "policy-as-a-service" endpoints in other networks are reachable by URL unless they fall in a denied range. Operators can allow specific ranges.
- **Release scope**: Alpha in v1.39 (`admissionregistration.k8s.io/v1alpha1`), with no storage migration. Beta is targeted at v1.41 and is not specified here.

## Deviations from the PRD

These changes keep the PRD's goals (especially G2 and G6) and close gaps that would otherwise let a namespace admin go beyond their current permissions. They should be raised at the 2027-01-12 design-partner call and in API review.

| PRD item | Problem as written | Decision in this spec |
|---|---|---|
| FR-6 / §7: `authSecretRef` to any namespace, "needs no extra permission" | Any team could point the reference at any Secret in the cluster (such as kube-system tokens or other teams' credentials) and have the API server send it to a URL the team controls, letting them read any Secret. The same applies to shared vendor tokens sent to a team-chosen host. | Same-namespace Secrets by default. Cross-namespace only for Secrets the owner marked as shared, with consumer and destination-host allow-lists (FR-024). Token never sent to other hosts, including after redirects. |
| FR-2: `service.namespace` any namespace; `url` any host; FR-7 redirects; FR-12 1 KiB body echo | Together these let anyone make the API server send requests from its control-plane network position to internal services and cloud metadata, and read the response back (SSRF with response read-back). | Service must be in the same team (FR-021). URL and redirect destinations are checked against a denied-address policy at connect time (FR-022, FR-023). The body excerpt is kept, but only from allowed destinations and with credentials redacted. |
| FR-4: Team scope from a label anyone with namespace self-service can set | A user could create a namespace with another team's label and register Team-scoped webhooks (or pauses) that see and change that team's objects in all its namespaces. | Creating a Team-scoped config requires permission in every namespace with that label (FR-009). Pause only reaches namespaces the paused config covers. |
| FR-5 / Story 6: team webhooks on Namespace CREATE/UPDATE from any requester | A team mutating webhook could rewrite the platform GitOps account's update to set `pod-security.kubernetes.io/enforce: privileged`. Platform Kyverno would allow it because the requester is the allowed service account, so Pod Security is bypassed (breaks G2). A team webhook could also change the team label to move namespaces between teams, or block namespace deletion and finalization. | Team mutations on Namespaces are limited to non-reserved labels and annotations (FR-020). Requests that change reserved keys, Namespace DELETE, and `status`/`finalize` writes are never sent to namespaced webhooks (FR-013). |
| FR-9 / FR-5: team mutations apply to requests from any requester | Authorization is checked against the requester, so a team webhook could rewrite a platform-created ResourceQuota, LimitRange or RoleBinding in its namespace and gain rights the team admin does not have. | Mutations are applied only if the config's last author could make that change directly (FR-018). Name, namespace and kind cannot be changed (FR-019). |
| FR-11: pause "skips admission webhook calls" in covered namespaces, motivated by non-team webhooks timing out | If pause also skips cluster-level webhooks, any namespace admin can turn off platform guardrails for 30 minutes, renewable indefinitely, which contradicts G2 directly. | Pause applies only to namespaced webhooks (FR-026). Cluster-level webhook outages remain the platform on-call's responsibility. Namespaced webhooks never see admission-configuration objects, so pause and delete always work (FR-013). |
| §10: patches from namespaced webhooks excluded from audit | Leaves compliance unable to see what less-trusted webhooks changed, while trusted cluster-level webhooks are fully recorded. | Patches are recorded under the same audit-level rules as cluster-level patches. Operators control volume with their audit policy (FR-031). |
| §10: metrics labelled by namespace/config/webhook | Unbounded label cardinality in the API server (2,300 namespaces × 10 configs × 10 webhooks). | Bounded labels only. Per-config detail goes in status and events (FR-032). |
| FR-3: limits per namespace only | Team scope multiplies configs across namespaces, so one request could fan out to hundreds of webhook calls with 30 s timeouts each. | At most 20 webhooks of each type per request, and a 30 s total per phase (FR-014, FR-017). |
