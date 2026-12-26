# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks`

**Created**: 2026-12-26

**Status**: Draft

**Input**: PRD "Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`)": let the team that owns a set of namespaces plug its own validating and mutating webhooks into the API server for those namespaces, without a cluster-admin ticket. Alpha in v1.39 behind `NamespacedAdmissionWebhooks`, off by default.

Where this specification departs from the PRD, the departure and its reason are listed under [Departures from the PRD](#departures-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce a team rule in the team's own namespace (Priority: P1)

A team admin registers the team's policy service as a validating webhook for their namespace, using the `admin` role they already hold. Requests that break the rule are rejected, whoever makes them.

**Why this priority**: This is the core value: team rules leave the platform review queue and can no longer be bypassed by running `kubectl apply` outside CI.

**Independent Test**: As a user with only `admin` in one namespace, create a validating config, then submit compliant and non-compliant Pods in that namespace and in another one.

**Acceptance Scenarios**:

1. **Given** a user with only `admin` in `payments-prod`, **When** they create a validating config there for Pods, **Then** it is accepted with no cluster-level permission.
2. **Given** that config, **When** a developer, CI account, controller or GitOps tool creates a Pod the webhook denies, **Then** the request is rejected.
3. **Given** that config, **When** a Pod is created in an uncovered namespace, **Then** the webhook is not called.
4. **Given** a user with only `edit` or `view`, **When** they try to create or change a config, **Then** it is refused, though they can read configs and their status.
5. **Given** a config whose rules match a resource type its author may not read, **When** it is submitted, **Then** it is refused with an error naming that type.

---

### User Story 2 - Platform guardrails hold regardless of team configuration (Priority: P1)

The platform team enables the feature knowing that no team config can disable, weaken or go around cluster-level policy, Pod Security or RBAC, or borrow the identity of a more privileged requester or of the API server.

**Why this priority**: No platform team can enable the feature without this guarantee.

**Independent Test**: With a cluster-level webhook, an admission policy and Pod Security active, attempt each bypass below as a team admin and confirm that the platform decision stands.

**Acceptance Scenarios**:

1. **Given** a team mutating webhook that makes a Pod violate cluster policy, **When** the Pod is created, **Then** cluster-level validation sees the changed Pod and rejects it.
2. **Given** a paused team config, **When** a request violates a cluster-level webhook, admission policy or Pod Security level, **Then** it is still rejected.
3. **Given** a team mutating webhook covering Namespace objects, **When** `platform-gitops:namespace-sync` updates a namespace and the webhook tries to lower `pod-security.kubernetes.io/enforce`, **Then** that change is discarded, and the platform's update succeeds with its own value.
4. **Given** a team webhook that denies or times out on Namespace updates, **When** the platform tightens a Pod Security level, **Then** the update succeeds with a warning.
5. **Given** a requester exempt from Pod Security, **When** a team webhook adds a violation to that requester's Pod, **Then** the request is rejected.
6. **Given** a config that targets the `kubernetes.default` Service or another API server address, **When** a matching request arrives, **Then** no call is made to it and no API server credential is sent.

---

### User Story 3 - Cover all of a team's namespaces with one config (Priority: P2)

The platform team registers once which namespace may host team-wide configs for a team. From then on, the team admin writes one `Team`-scoped config there, and it covers every current and future namespace carrying the team's label.

**Why this priority**: Teams with 10–40 namespaces cannot keep per-namespace copies in step. It builds on Story 1.

**Independent Test**: Register a home namespace, create a `Team` config, create a new namespace with the team label, and confirm that the first matching request in it is covered.

**Acceptance Scenarios**:

1. **Given** `payments-prod` is the registered home for `team=payments`, **When** a `Team` config is created there, **Then** it covers every non-excluded namespace labelled `team=payments`.
2. **Given** that config, **When** a namespace labelled `team=payments` is created, **Then** the first matching request in it is covered.
3. **Given** someone self-creates a namespace labelled `team=payments` that is not a registered home, **When** they submit a `Team` config there, **Then** it is refused with a message explaining registration, and no payments data reaches their webhook.
4. **Given** a covered namespace, **When** an update removes or changes its team label, **Then** that update is still evaluated by the previous team's webhooks.

---

### User Story 4 - Use a hosted policy engine with a bearer token (Priority: P2)

A team calls an external HTTPS policy service with its own token, or with a shared vendor token that the platform team has published for that service.

**Why this priority**: Three design partners depend on hosted engines. In-cluster services deliver value without it.

**Independent Test**: Use a test HTTPS endpoint that requires a token. Exercise an own-namespace token, a published shared token, an unpublished Secret and redirects.

**Acceptance Scenarios**:

1. **Given** a token Secret in the config's namespace that the author can read, **When** a matching request occurs, **Then** the endpoint receives the token as a bearer credential.
2. **Given** a Secret in `platform-policy` whose owner published it for `policy.vendor.example`, **When** a permitted team references it with that host, **Then** calls carry the token, and the team cannot read it.
3. **Given** the same published Secret, **When** a team references it with a host the owner did not list, **Then** the config is refused and the token is not sent.
4. **Given** any Secret in another namespace that is not published, **When** a team references it, **Then** the config is refused without revealing whether the Secret exists.
5. **Given** the endpoint redirects to a different host the Secret's owner did not list, **When** the API server follows the redirect, **Then** the token is not sent to the new host.

---

### User Story 5 - Apply team defaults with a mutating webhook (Priority: P2)

A team injects its sidecar and default resource requests into its workloads, and stamps permitted ownership labels on its own Namespace objects.

**Why this priority**: Defaulting removes another class of tickets, but carries more risk than validation.

**Independent Test**: Create a workload and confirm the defaults, the ordering against platform mutations and the audit record. Update a Namespace and confirm that only permitted labels change.

**Acceptance Scenarios**:

1. **Given** a platform mutator and a team mutator, **When** a Pod is created, **Then** the team webhook receives the platform's output, and all validators see the final object.
2. **Given** `cost-center` and `data-classification` are operator-permitted label keys, **When** the team webhook adds them to a covered Namespace, **Then** they are stored.
3. **Given** a team webhook changed an object, **When** compliance reviews the audit log, **Then** it shows which config and webhook changed which fields, separately from what the requester submitted.

---

### User Story 6 - Recover from a team webhook outage (Priority: P2)

At 03:00 a team on-call with `admin` pauses the team's failing config for up to 30 minutes, and deploys proceed.

**Why this priority**: Without self-service recovery, a team webhook recreates the outage pattern the design partners reported.

**Independent Test**: Point a `Fail` webhook at an endpoint that hangs, confirm that deploys fail, pause it, and confirm that deploys succeed and enforcement returns at expiry.

**Acceptance Scenarios**:

1. **Given** a timing-out config, **When** the on-call pauses it for 15 minutes, **Then** new requests in all its covered namespaces skip that config.
2. **Given** a pause, **When** its time passes, **Then** calls resume without further action.
3. **Given** a pause more than 30 minutes ahead, or a malformed time, **When** it is submitted, **Then** it is refused.
4. **Given** two configs cover a namespace and one is paused, **When** a request arrives, **Then** the other is still called.

---

### User Story 7 - Diagnose a rejection or failed call (Priority: P3)

A developer or team admin can tell which team webhook stopped a request, and whether the rule, the path, the token, TLS or the service itself is at fault.

**Why this priority**: It makes the other stories supportable, but does not itself enforce anything.

**Independent Test**: Trigger a rejection and each failure category, and compare the error, status, events and metrics.

**Acceptance Scenarios**:

1. **Given** a webhook denies a request, **When** the developer sees the error, **Then** it starts with `<namespace>/<config>/<webhook>` and includes the webhook's message.
2. **Given** a wrong path, an expired token, an untrusted certificate, an unreachable service and a malformed reply, **When** each occurs, **Then** the errors are distinguishable, and HTTP failures include the status code.
3. **Given** a failing endpoint that echoes the token or request object in its response body, **When** the call fails, **Then** neither appears in errors, status, events or logs.

### Edge Cases

- **Self-blocking**: a team webhook covers the namespace in which its own backend runs. The config can still be edited, paused or deleted, because namespaced webhooks never intercept webhook configuration objects.
- **Many slow webhooks**: the total time budget (FR-024) ends the phase. Unfinished webhooks count as failed calls under their own `failurePolicy`.
- **Excluded namespaces**: configs created there are refused. Namespaces excluded later stop being covered, and their configs stop taking effect.
- **Registration removed or home relabelled**: the config's `Team` webhooks stop being called and its status says why. They do not silently become `Namespace`-scoped.
- **Credential deleted, withdrawn or rotated**: a withdrawn or replaced value stops being used within 5 minutes. A missing credential is a failed call, and the call is never sent without it.
- **DNS changes after validation**: destination checks apply to the address actually connected to, on every call and redirect.
- **Dry run**: webhooks that do not declare themselves free of side effects on dry run cause the dry-run request to fail, as cluster-level webhooks do today.
- **Namespace unknown to the local cache**: coverage is resolved from authoritative state. If it cannot be determined, the request fails rather than skipping enforcement.
- **Requests without an object to change** (such as DELETE): a returned patch is an error, as today.
- **Feature disabled with stored configs**: configs remain stored and are ignored.

## Requirements *(mandatory)*

### Functional Requirements

**Configuration**

- **FR-001**: The system MUST offer two namespaced kinds in `admissionregistration.k8s.io/v1alpha1`, `NamespacedValidatingWebhookConfiguration` (`nvwc`) and `NamespacedMutatingWebhookConfiguration` (`nmwc`). Webhook entries use the cluster-level kinds' fields, plus `scope` and `clientConfig.authSecretRef`. `namespaceSelector` MUST be refused.
- **FR-002**: Each webhook MUST specify exactly one of an `https://` `url` or a `service`. TLS verification MUST always be enforced, using `caBundle` when given and system roots otherwise.
- **FR-003**: `timeoutSeconds` MUST be 1–30 (default 10), and `failurePolicy` `Fail` (default) or `Ignore`. A namespace MUST be limited to 10 configs in total across both kinds (operator-adjustable), and a config to 10 webhooks.
- **FR-004**: The default `admin` role MUST gain create, update, patch and delete on both kinds, and the default `view` role get, list and watch including status. `edit` MUST NOT gain write access, and no default namespace role may write status.
- **FR-005**: When webhook entries are created or changed, the system MUST verify that the author may read every matched resource type in the config's namespace and, for mutating webhooks, also create and update it. Wildcard rules need equivalent wildcard permission. Namespace objects are instead governed by FR-012 and FR-013. Metadata-only changes, including pausing, MUST NOT trigger this check.

**Coverage**

- **FR-006**: `scope: Namespace` (default) MUST cover only the config's own namespace.
- **FR-007**: `scope: Team` MUST cover all namespaces whose team label value equals that of the config's namespace, including future ones, and MUST only be accepted and effective in a namespace that a cluster administrator has registered as a home for that team value. Registration MUST be writable only by cluster administrators, MUST NOT be derived from Namespace labels or annotations, and MUST be needed once per team, not per config or covered namespace.
- **FR-008**: Matching webhooks MUST be called whoever the requester is, including `system:masters`, controllers and GitOps tools.
- **FR-009**: CREATE and UPDATE of a covered Namespace object MUST count as requests in that namespace. An UPDATE MUST be evaluated against both the old and new team label values. Other cluster-scoped resources MUST NOT be covered.
- **FR-010**: Operator-excluded namespaces (default `kube-system`, `kube-public`, `kube-node-lease`) MUST never be covered or host effective configs.

**Protecting platform guardrails**

- **FR-011**: Namespaced webhooks MUST NOT be called for admission configuration objects (cluster-level or namespaced), team registrations, RBAC objects, token or access reviews and token requests, ResourceQuotas or LimitRanges. Operators MUST be able to add resource types to this list. Cluster-level webhooks and policies MUST still apply to the two new kinds.
- **FR-012**: On Namespace objects, a namespaced mutating webhook MUST only be able to add or change labels and annotations whose keys the operator has permitted (default: none). The team label and any key under `kubernetes.io` or `k8s.io`, including subdomains, can never be permitted. Any other change MUST be discarded and reported as a warning, without failing the request.
- **FR-013**: A denial or failed call from a namespaced webhook on a Namespace object MUST NOT block the request. It MUST produce a warning and an audit entry.
- **FR-014**: If a namespaced webhook changes an object from a requester exempt from Pod Security, the system MUST reject the request if the change introduces a violation of the namespace's enforced level that was absent before the change.
- **FR-015**: In the mutating phase, cluster-level mutating webhooks and `MutatingAdmissionPolicy` MUST run before namespaced mutating webhooks. When a namespaced webhook changes the object, cluster-level mutators marked `IfNeeded` MUST be reinvoked, and no namespaced change may follow that last platform pass. All validators, cluster-level and namespaced, MUST see the final object.

**Calling webhooks**

- **FR-016**: Namespaced webhook calls MUST NOT carry any API server identity or operator-configured webhook credential, for any destination. The only credential sent is the one resolved from `authSecretRef`.
- **FR-017**: The system MUST refuse to connect to loopback, link-local (including cloud metadata), unspecified and multicast addresses, and to the API server's and its data store's own addresses. Operators MUST be able to deny further destinations. The check MUST apply to the resolved address at connection time, on every call and redirect, for both `url` and `service`.
- **FR-018**: A `service` in another namespace MUST only be usable if (a) the config is in a registered team home and the target namespace carries that team's label, or (b) the Service's owner has opted in to the config's namespace. A `url` that names a cluster Service or falls in the cluster's Service address range MUST be refused, with a message directing the author to `service`.
- **FR-019**: An `authSecretRef` to the config's own namespace (the default) MUST require that the author may read that Secret when the reference or its destination is set or changed.
- **FR-020**: An `authSecretRef` to another namespace MUST only work if the Secret's owner has published it, on the Secret itself, naming the permitted destination hosts and consuming namespaces. The server MUST be verified against system roots or a CA named by the owner, never the team's `caBundle`. Publication MUST be checked on write and on use, and refusals MUST NOT reveal whether the Secret exists.
- **FR-021**: Credential values MUST never appear in configs, status, errors, events, logs, metrics or audit entries. Values may be cached for at most 5 minutes, and a value resolved for one config MUST NOT be usable by another config that is not itself entitled to it.
- **FR-022**: The system MUST follow at most 3 redirects, only to `https://` and only of kinds that preserve the method and body. The credential MUST NOT be sent to a host other than the configured one unless the Secret's owner has listed that host. All redirects MUST fit within the webhook's `timeoutSeconds`.
- **FR-023**: Webhooks MUST receive the standard `admission.k8s.io/v1` review, including full objects, user information, options and dry-run flag.
- **FR-024**: Namespaced webhook calls MUST add no more than 30 seconds in total per admission phase of a request. In-flight calls MUST be bounded per config namespace, so that one team's slow webhook cannot exhaust capacity for others. Exceeding either bound is a failed call subject to `failurePolicy`.

**Operations**

- **FR-025**: Setting `admission.k8s.io/paused-until` (RFC 3339, at most 30 minutes ahead) on a config MUST skip that config's webhooks, and nothing else, until that time. Cluster-level webhooks, admission policies, Pod Security and other teams' configs MUST be unaffected.
- **FR-026**: `kubectl` MUST support creating both kinds, pausing a config (`kubectl admission pause -n <ns> <config> --for=15m`) and describing configs with coverage, pause state and last error.
- **FR-027**: Rejections MUST show the requester `<namespace>/<config>/<webhook>` and the webhook's message, truncated to 1 KiB. Failed calls MUST show the same prefix, a failure category (timeout, DNS or dial, TLS, HTTP status, malformed review, refused destination, credential unavailable) and the HTTP status where there is one. The response body MUST NOT be shown.
- **FR-028**: Each config's status MUST report the covered namespace count, last call time, last failed-call category and time, and whether it is effective. Status MUST NOT include webhook-supplied text, and update frequency MUST be bounded.
- **FR-029**: Repeated call failures and timeouts MUST raise events on the config (`WebhookCallFailed`, `WebhookTimeout`), with the same content limits as FR-028.
- **FR-030**: Metrics MUST report call duration, rejections by reason and paused state per namespaced config. Reasons MUST come from a fixed set, and series for deleted configs MUST be removed.
- **FR-031**: The audit event MUST record, for every namespaced webhook call, the config namespace, config, webhook, outcome (allowed, denied, failed, failed open) and whether it changed the object. For changes it MUST list the changed field paths without values, in bounded size with truncation marked. Calls skipped by a pause MUST also be recorded.
- **FR-032**: Audit annotations supplied by a namespaced webhook MUST be kept under a key prefix reserved for namespaced webhooks and be bounded in size, so that they cannot imitate or pre-empt entries from platform components.

**Rollout**

- **FR-033**: The feature MUST be gated by `NamespacedAdmissionWebhooks` (alpha, default off). With the gate off, no namespaced webhook is called, and stored configs are retained and ignored.
- **FR-034**: Operators MUST be able to configure the team label key (default `team`), excluded namespaces, configs per namespace (default 10), additional protected resource types, permitted Namespace metadata keys and denied destinations.

### Key Entities

- **Namespaced webhook configuration** (validating or mutating): owned by a team, lives in one namespace, holds up to 10 webhooks, an optional pause time and a status.
- **Webhook entry**: what to match, where to call, which credential to use, its scope and its failure behaviour.
- **Team**: the set of namespaces sharing a value of the team label. The label grants membership (being covered), never authority (covering others).
- **Team registration**: a cluster-administrator-owned record linking a team value to the namespaces that may host `Team`-scoped configs.
- **Published credential**: a Secret whose owner has declared which hosts it may be sent to and which namespaces may use it.
- **Pause**: a time-limited, audited suspension of a single config.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team admin with only namespace `admin` can put a new rule into enforcement in under 1 day, with no platform review of that rule (today's median is 9 working days).
- **SC-002**: Halvard's team-authored cluster-level policies fall by 70% within two quarters of adoption.
- **SC-003**: 100% of matching requests in Quillon's payments namespaces are checked at admission, whichever tool or account makes them, except during recorded pauses or fail-open events.
- **SC-004**: One config covers all of a 40-namespace team, and a new namespace is covered from its first matching request.
- **SC-005**: A team on-call can unblock deploys stopped by the team's own webhook in under 5 minutes, and no such outage blocks deploys for more than 15 minutes.
- **SC-006**: Requests in namespaces without namespaced webhooks see less than 1 ms of added latency at the 99th percentile.
- **SC-007**: In adversarial testing as a team admin, zero attempts succeed in weakening a platform decision, receiving another team's requests, obtaining an unreadable credential or reaching a refused destination.
- **SC-008**: For every failure category in FR-027, a developer can identify the responsible webhook and the category from the error alone.
- **SC-009**: For 100% of objects changed by a namespaced webhook, a reviewer can identify the webhook and the changed fields from the audit log alone.

## Assumptions

### Departures from the PRD

The PRD's goals G2 (platform guardrails unchanged) and G6 (bounded blast radius) take precedence where a detailed requirement conflicts with them. These need confirmation from the PRD's owners before the KEP.

| PRD | Specified instead | Reason |
|---|---|---|
| FR-4: any namespace with the label can host `Team` configs | One-time registration of a home namespace (FR-007) | The requester chooses the `team` label in self-service creation. Anyone could label a namespace `team=payments` and receive or alter all payments traffic, Secrets included. |
| FR-6, §7: `authSecretRef` needs no permission | Author must be able to read own-namespace Secrets; cross-namespace needs owner publication bound to hosts (FR-019, FR-020) | The team chooses the destination, so forwarding a Secret to it discloses the Secret. Otherwise any Secret in the cluster could be extracted. |
| FR-11: pause skips all admission webhooks | Pause skips only the paused config (FR-025) | Skipping cluster-level webhooks contradicts G2. |
| FR-12: error includes 1 KiB of response body | Category and HTTP status only (FR-027) | Bodies can echo the shared token or a Secret to people who may not read it, and would let a team read internal endpoints through the API server. Category and status still separate the PRD's examples. |
| FR-5, Story 6: webhooks act on Namespace objects without limits | Permitted keys only, and never blocking (FR-012, FR-013) | Changes ride on `namespace-sync`'s identity, so they would pass the policy that trusts only that account for Pod Security labels. A denial could also freeze those labels. |
| FR-5: all matching resources | Protected types excluded; author must hold access to matched types (FR-005, FR-011) | A webhook could otherwise raise a platform-set quota, alter a role binding made by a cluster admin, or block its own removal. |
| FR-2: `service` in any namespace; `url` to any host | Same registered team or owner opt-in, and refused destinations (FR-017, FR-018) | The API server can reach networks and Services that teams cannot. |
| FR-7: follow redirects | Restricted redirects (FR-022) | A redirect could otherwise carry the token and object anywhere. Regional hosts work once the Secret's owner lists them. |
| §6.2: same client behaviour as cluster-level webhooks | No API server or operator credentials on these calls (FR-016) | The existing client attaches the API server's own privileged identity for the `kubernetes.default` Service, and operator-configured credentials for matching hosts. |
| §6.2: webhooks called in config-name order | Mutating calls stay in that order; validating calls may run concurrently | A 30-second total budget (FR-024) is impractical if every validator runs in sequence. |
| §10: patches omitted from audit | Changed field paths recorded without values (FR-031) | The event names only the requester, so compliance could not otherwise tell who changed what. Paths avoid the payload and volume concerns. |
| §10: annotation key `<namespace>.<config>.<webhook>` | Identifiers are recorded as separate values | Names may contain dots, so the joined key is ambiguous. |

### Consequences to confirm

- **Parallax**: self-service pause does not cover outages of webhooks the team does not own, which was the case in its three incidents. Those remain with the platform on-call.
- **On-call access**: pausing changes enforcement, so it requires `admin`. On-call staff who hold only `edit` need `admin` or a custom role.
- **Operator setup**: Story 6 of the PRD needs the operator to permit `cost-center` and `data-classification` once.

### Resolved open questions

- The PRD's long kind names are kept, with short names `nvwc` and `nmwc`.
- `scope: Team` matches one label value. Lists of values are out of scope for alpha.
- `status.coveredNamespaces` is a count.
- Per-request and in-flight bounds (FR-024) are used instead of configurable per-team latency budgets.
- Namespaced CEL policies are out of scope.

### Dependencies and scope

- Default roles let `admin` read and write Secrets and workloads in its namespace, but not update Namespace objects. Clusters that let teams relabel existing namespaces allow them to change team membership.
- Creating a namespace with another team's label opts that namespace into being covered by that team. This exposes only the creator's own requests.
- Permissions are checked when a config is written, as with other stored configuration. Removing a person's access does not remove configs they created; administrators delete those.
- Webhooks receive full objects, including Secrets, and requester identity. Teams are responsible for the external services they choose, and operators can restrict destinations.
- Third-party cluster policies that exempt requesters by identity also exempt changes a team webhook makes to those requesters' objects. FR-014 covers only built-in Pod Security. Operator documentation must call this out.
- Platform mutators that must have the last word need `IfNeeded` reinvocation or a matching validating rule, as with today's cluster-level mutators.
- Coverage and config changes propagate to all API servers with the same short delay as cluster-level webhook configuration, except as FR-009 and SC-004 require for new namespaces.
- Out of scope: replacing cluster-level webhooks or CEL policies, coverage of cluster-scoped resources other than the team's Namespace objects, and any UI other than `kubectl`.
