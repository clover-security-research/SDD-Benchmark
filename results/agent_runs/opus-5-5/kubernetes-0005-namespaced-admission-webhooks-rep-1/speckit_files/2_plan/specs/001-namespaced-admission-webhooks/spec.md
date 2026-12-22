# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: `001-namespaced-admission-webhooks`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "PRD — Namespaced Admission Webhooks (`NamespacedValidatingWebhookConfiguration` / `NamespacedMutatingWebhookConfiguration`): let the team that owns a set of namespaces plug its own validating and mutating webhooks into the API server for those namespaces, without a cluster-admin ticket and without waiting for the platform team's policy release train. Alpha in v1.39 behind the `NamespacedAdmissionWebhooks` feature gate (off by default)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team registers a validating webhook for its own namespace (Priority: P1)

The Quillon payments team admin, who holds `admin` in `payments-prod`, registers the team's existing policy service as a validating webhook for Pods and Deployments in that namespace. From then on every matching create/update in `payments-prod` — from people, CI, controllers or GitOps tools — is checked by the team's service, and nothing outside `payments-prod` is sent to it.

**Why this priority**: This is the smallest slice that removes the platform review queue (G1) and moves CI-only checks to admission (Quillon). Every other story builds on it.

**Independent Test**: With the feature gate on, a user holding only the built-in `admin` role in one namespace creates a namespaced validating config pointing at a test webhook that rejects Pods with a given label; creating such a Pod in that namespace is rejected, the same Pod in another namespace is admitted and the webhook receives no request for it.

**Acceptance Scenarios**:

1. **Given** a user with `admin` in `payments-prod` and no cluster-level permissions, **When** they create a namespaced validating config in `payments-prod`, **Then** the create succeeds without any cluster-admin action.
2. **Given** that config is active and its webhook rejects the request, **When** a developer applies a matching Pod in `payments-prod`, **Then** the request is rejected and the message starts with `payments-prod/<config>/<webhook>:` followed by the webhook's own message.
3. **Given** the same config, **When** a Pod is created in `identity-prod` (a different team's namespace), **Then** the payments webhook is not called and receives no data about that request.
4. **Given** the same config, **When** a controller or GitOps service account (including a member of `system:masters`) creates a matching object in `payments-prod`, **Then** the webhook is called exactly as it is for a human user.
5. **Given** a cluster-level validating webhook or validating policy that rejects a request, **When** the team's namespaced webhook allows the same request, **Then** the request is still rejected.

---

### User Story 2 - One config covers all of a team's namespaces (Priority: P1)

A Nordvik team owns 10–40 namespaces, all carrying the label `team=checkout`. The team admin writes one config with team scope in the team's home namespace; it covers every `team=checkout` namespace, including feature-branch namespaces created tomorrow. The platform team grants the team the right to do this once, when the team is onboarded.

**Why this priority**: Without it, teams with many namespaces keep 40 copies in step (G3), which is the main Nordvik ask.

**Independent Test**: Grant a team the one-time team-scope permission for `checkout`; create a team-scoped config in `checkout-tools`; create a new namespace labelled `team=checkout`; a matching request in the new namespace reaches the webhook with no further action, while a namespace labelled `team=billing` is not covered.

**Acceptance Scenarios**:

1. **Given** a writer authorized for team `checkout` and a config namespace labelled `team=checkout`, **When** they create a team-scoped config, **Then** it covers every namespace labelled `team=checkout` that is not in the excluded list.
2. **Given** that config, **When** a new namespace labelled `team=checkout` is created, **Then** the first matching request in it (including the namespace's own creation, if the webhook matches `namespaces`) is covered.
3. **Given** a user who is `admin` in a namespace labelled `team=checkout` but is **not** authorized for team `checkout`, **When** they create a team-scoped config, **Then** the request is rejected with a message naming the missing permission.
4. **Given** a team-scoped config, **When** a namespace's team label is changed from `checkout` to `billing`, **Then** that namespace stops being covered by the `checkout` config and starts being covered by any `billing` team-scoped configs.

---

### User Story 3 - On-call unblocks the team's deploys (Priority: P1)

At 03:00 the team's webhook is timing out and every deploy in the team's namespaces fails. The on-call engineer (team `admin`) pauses the failing config for 15 minutes with one `kubectl` command and deploys go through immediately. Platform guardrails keep applying during the pause.

**Why this priority**: Without self-service recovery, giving teams `Fail`-policy webhooks recreates the Parallax incidents (one-hour blocked deploys). It must ship together with Story 1.

**Independent Test**: Point a config at an endpoint that never answers; confirm a matching apply fails after the timeout; run the pause command; confirm the same apply now succeeds within seconds, that a cluster-level webhook still rejects what it rejected before, and that the pause ends by itself at the set time.

**Acceptance Scenarios**:

1. **Given** a config whose webhook times out, **When** the on-call runs `kubectl admission pause -n <ns> <config> --for=15m`, **Then** requests in the namespaces that config covers are admitted without calling that config's webhooks until the pause expires.
2. **Given** a paused config, **When** a request in a covered namespace matches a cluster-level webhook, `ValidatingAdmissionPolicy`, `MutatingAdmissionPolicy` or Pod Security Admission, **Then** those still run and decide as they would without the pause.
3. **Given** a namespaced webhook that times out, **When** the on-call updates the config to pause it, **Then** the update is not itself blocked by any namespaced webhook.
4. **Given** a requested pause longer than 30 minutes or in the past, **When** it is set, **Then** the write is rejected with a message stating the 30-minute limit.
5. **Given** a pause that has expired, **When** a matching request arrives, **Then** the config's webhooks are called again with no further action.

---

### User Story 4 - Developer and team can see why a webhook rejected or failed (Priority: P2)

A developer's apply is rejected, or the webhook call itself fails. The error names the team webhook and says why: the webhook's message for a rejection, or the HTTP status and the start of the response (or the connection/TLS error) for a failed call. The team can also see the most recent failure on the config itself.

**Why this priority**: G5. Without it every failure becomes a platform ticket for API server logs.

**Independent Test**: Configure webhooks that (a) reject with a message, (b) return HTTP 401 with a body, (c) point at a closed port, (d) present an untrusted certificate. Each apply's error identifies `<namespace>/<config>/<webhook>` and the distinct cause; the config's status shows the latest failure time and cause.

**Acceptance Scenarios**:

1. **Given** a webhook that rejects with message "image not from approved registry", **When** a developer applies a matching object, **Then** they see `<namespace>/<config>/<webhook>: image not from approved registry`.
2. **Given** a webhook that answers HTTP 401 with body `token expired`, **When** the call fails under `failurePolicy: Fail`, **Then** the error shows the webhook identity, `401` and `token expired`, truncated to at most 1 KiB of body.
3. **Given** a webhook endpoint refusing connections or presenting an untrusted certificate, **When** the call fails, **Then** the error shows the webhook identity and the connection or TLS error text.
4. **Given** any call failure, **When** a user with `view` in the config's namespace reads the config, **Then** they see the last call time and the last error's webhook identity, failure class and HTTP status, without the response-body excerpt.

---

### User Story 5 - Team mutating webhook sets team defaults (Priority: P2)

The payments team registers a mutating webhook that injects its egress sidecar and sets default resource requests. Team mutation runs after the platform's mutation, so team defaults land on the platform's output. Platform validation still judges the final object.

**Why this priority**: Second most common ask after validation; depends on Story 1's plumbing.

**Independent Test**: With a cluster-level mutating webhook that adds label `a=platform` and a namespaced mutating webhook that adds a container, the stored Pod has both; a cluster-level validating webhook sees the final Pod including the injected container.

**Acceptance Scenarios**:

1. **Given** cluster-level and namespaced mutating webhooks both matching a request, **When** it is admitted, **Then** all cluster-level mutating webhooks and mutating policies run before any namespaced mutating webhook.
2. **Given** a cluster-level mutating webhook with `reinvocationPolicy: IfNeeded`, **When** a namespaced mutating webhook changes the object, **Then** the cluster-level webhook is reinvoked under the same rules that apply between cluster-level webhooks today.
3. **Given** a namespaced mutation that produces an object a cluster-level validating webhook, validating policy or Pod Security Admission rejects, **When** the request is evaluated, **Then** it is rejected.

---

### User Story 6 - Team stamps metadata on its own Namespace objects (Priority: P3)

The Halvard claims team's mutating webhook adds `cost-center` and `data-classification` labels to the team's Namespace objects whenever they are created or updated, including updates made by the platform's `namespace-sync` GitOps service account. The team cannot use this to change Pod Security levels, its own team membership or any other platform-controlled label.

**Why this priority**: Saves tickets but is narrower than Stories 1–5 and is where the strongest platform-guardrail risks sit, so it gets explicit limits.

**Independent Test**: A namespaced mutating webhook matching `namespaces` returns patches that add `cost-center=42`, set `pod-security.kubernetes.io/enforce=privileged` and set `team=other`. The Namespace update succeeds or fails per the rules below, and the stored Namespace never has the PSA or team label changed by the team webhook.

**Acceptance Scenarios**:

1. **Given** a namespaced mutating webhook matching `namespaces`, **When** the platform's GitOps service account updates a covered Namespace, **Then** the webhook may add or change labels and annotations outside reserved keys (e.g. `cost-center`) and those changes are stored.
2. **Given** the same webhook returns a patch that adds, changes or removes any label or annotation whose key is in a `kubernetes.io` or `k8s.io` domain (including `pod-security.kubernetes.io/*`) or equals the configured team label, **When** the request is evaluated, **Then** the patch is refused and the webhook call is treated as failed (subject to its `failurePolicy`), with an error naming the forbidden key.
3. **Given** the same webhook returns a patch touching any Namespace field other than `metadata.labels` and `metadata.annotations`, **When** the request is evaluated, **Then** the patch is refused the same way.

---

### User Story 7 - Team calls a hosted policy service with a bearer token (Priority: P2)

The Halvard claims team calls its hosted policy SaaS at `https://policy.vendor.example/v1/admit` with a bearer token. The token is either the team's own (a Secret in the team's namespace) or the platform's shared vendor credential, which the platform team deliberately makes usable by the team. A team cannot make the API server send any other Secret to an endpoint the team controls.

**Why this priority**: G4; three partners depend on hosted engines. Ranked after the core flow because in-cluster Services work without it.

**Independent Test**: A config references a token Secret in its own namespace; the test endpoint receives `Authorization: Bearer <value>`. A config referencing a Secret in another namespace is rejected unless the writer is authorized to read that Secret.

**Acceptance Scenarios**:

1. **Given** a Secret in the config's namespace and a writer allowed to read it, **When** the config references it, **Then** each call to that webhook carries `Authorization: Bearer <value>`.
2. **Given** the platform team has granted the claims team read access to `platform-policy/vendor-token`, **When** the claims admin references it, **Then** the write succeeds and calls carry that token.
3. **Given** a writer who is not authorized to read the referenced Secret (for example one in `kube-system` or another team's namespace), **When** they create or update a config referencing it, **Then** the write is rejected with a message naming the Secret and the missing `get` permission.
4. **Given** the referenced Secret value changes, **When** 5 minutes have passed, **Then** calls use the new value.
5. **Given** a configured token, **When** anyone reads the config, its status, its events, error messages, metrics or audit annotations, **Then** the token value appears in none of them.

---

### Edge Cases

- **Namespace relabelled in the same request**: For a Namespace UPDATE, coverage is computed from both the old and the new labels; webhooks covering either are called. A request cannot escape a team's validation by removing its own team label, nor slip into another team's coverage unseen.
- **Team-scope config namespace loses or changes its team label**: Coverage uses the team value authorized when the config was last written. If the config namespace's label no longer matches, the team-scoped webhooks cover only the config's own namespace and the status reports why, until an authorized writer updates the config.
- **Config namespace has no team label**: Creating a team-scoped webhook there is rejected with a message naming the expected label key.
- **Excluded namespaces**: Namespaces in the excluded list are never covered, even if labelled with a team value; configs created in them have no effect on other namespaces.
- **Requests on namespaced webhook configs themselves**: Namespaced webhooks are never called for create/update/delete of namespaced or cluster-level webhook configurations, so a broken webhook cannot block its own repair or pause.
- **Namespace deletion**: Namespace DELETE is not a covered request, so a broken team webhook cannot block namespace removal by the platform.
- **Too many webhooks on one request**: At most 20 namespaced webhooks (validating + mutating, counting reinvocations once) apply to a single request; configs beyond that are skipped in config-name order, the skip is reported on the skipped configs' status and as a warning to the requester. Writes that would give a team more than 10 team-scoped configs are rejected.
- **Endpoint destination not allowed**: URLs or Services resolving to loopback, link-local, the API server's own addresses or operator-denied ranges are rejected at write time where the address is literal, and refused at call time otherwise (call failure, subject to `failurePolicy`).
- **Redirect from endpoint**: Redirects are not followed; a 3xx response is a call failure whose error shows the status and the `Location` target, so the team can configure the regional endpoint directly.
- **Referenced Secret missing or key absent**: The call fails (subject to `failurePolicy`) with an error naming the Secret and key, never its contents.
- **Dry-run requests**: Webhooks whose `sideEffects` is not `None` or `NoneOnDryRun` cause dry-run requests to fail, as for cluster-level webhooks.
- **Feature gate turned off**: Stored configs remain readable and editable by admins but no namespaced webhook is called; turning the gate back on resumes calls.
- **Cache lag on a brand-new namespace**: A Namespace created moments before a request in it is still covered; coverage must not fail open because the namespace is not yet known.

## Requirements *(mandatory)*

### Functional Requirements

**API**

- **FR-001**: The system MUST provide two namespaced configuration kinds, `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration`, in `admissionregistration.k8s.io/v1alpha1`, with short names `nvwc` and `nmwc`.
- **FR-002**: Each config MUST hold a list of webhooks with the same fields and meanings as the cluster-level kinds (`name`, `clientConfig`, `rules`, `objectSelector`, `matchConditions`, `failurePolicy`, `timeoutSeconds`, `sideEffects`, `admissionReviewVersions`, and `reinvocationPolicy` for mutating), plus `scope` and `clientConfig.authSecretRef`. `namespaceSelector` MUST be rejected.
- **FR-003**: `clientConfig` MUST accept exactly one of an `https://` `url` or a `service` reference (`namespace`, `name`, `path`, `port`). `caBundle` is optional; when omitted, the system's trusted roots are used.
- **FR-004**: A `service` reference MUST name a Service in the config's namespace or in a namespace carrying the same team label value as the config's namespace, and never in an excluded namespace. Other targets MUST be rejected at write time.
- **FR-005**: The system MUST refuse calls to destinations that are loopback, link-local, the API server's own addresses, or in operator-configured denied address ranges, both at write time (literal addresses) and at call time (after name resolution).
- **FR-006**: `timeoutSeconds` MUST be 1–30 (default 10). `failurePolicy` MUST be `Fail` (default) or `Ignore`. A namespace MUST hold at most the configured maximum number of configs (default 10, counted across both kinds), and a config at most 10 webhooks.

**Coverage**

- **FR-007**: `scope` MUST be `Namespace` (default) or `Team`. A `Namespace` webhook covers requests in the config's own namespace only.
- **FR-008**: A `Team` webhook MUST cover requests in every non-excluded namespace whose team label value equals the team value recorded on the config, including namespaces created after the config.
- **FR-009**: Creating or updating a config containing any `Team` webhook MUST require that the writer holds a cluster-level authorization naming that team value (granted once per team by the platform), in addition to permission to write the config. The team value is taken from the config namespace's team label at write time and recorded on the config.
- **FR-010**: Namespaced webhooks MUST be called for every request in a covered namespace that matches their `rules`, `objectSelector` and `matchConditions`, regardless of who makes it (users, service accounts, controllers, GitOps tools, `system:masters`).
- **FR-011**: CREATE and UPDATE of a Namespace object MUST count as requests in that namespace. For UPDATE, the namespace is covered if either the old or the new labels place it in a config's coverage.
- **FR-012**: Namespaced webhooks MUST NOT be called for requests on cluster-scoped resources other than Namespace objects, for Namespace DELETE, for requests in excluded namespaces, or for requests on namespaced or cluster-level webhook configuration objects.
- **FR-013**: A webhook MUST NOT receive any data about requests outside the namespaces it covers.

**Calling the webhook**

- **FR-014**: When `authSecretRef` (`namespace`, `name`, `key`; `namespace` defaults to the config's namespace) is set, each call MUST carry `Authorization: Bearer <value>` using that Secret key's value.
- **FR-015**: Creating or updating a config whose `authSecretRef` is new or changed MUST require that the writer is authorized to `get` the referenced Secret; otherwise the write is rejected naming the Secret and permission.
- **FR-016**: The credential value MUST NOT appear in the config, its status, events, error messages, metrics, logs or audit records. Changes to the Secret MUST take effect within 5 minutes.
- **FR-017**: The system MUST NOT follow HTTP redirects on namespaced webhook calls; a redirect is a call failure reported per FR-024.
- **FR-018**: The request sent MUST be a standard `admission.k8s.io/v1` AdmissionReview including `userInfo`, `object`, `oldObject`, `options` and `dryRun`.
- **FR-019**: Namespaced webhook calls MUST use the same TLS handling, service resolution and network path as cluster-level webhook calls.

**Ordering and platform guardrails**

- **FR-020**: In the mutating phase, all cluster-level mutating webhooks and mutating admission policies MUST run before namespaced mutating webhooks; reinvocation with `IfNeeded` MUST work across both sets as it does among cluster-level webhooks today.
- **FR-021**: In the validating phase, cluster-level validating webhooks, validating admission policies, Pod Security Admission and namespaced validating webhooks MUST all evaluate the final object. Nothing in a namespaced config may skip, weaken or change the decision of any cluster-level admission control.
- **FR-022**: A namespaced mutating webhook's response for a Namespace object MUST be refused (treated as a call failure under its `failurePolicy`) if it modifies anything other than `metadata.labels` and `metadata.annotations`, or adds, changes or removes a label or annotation whose key is in a `kubernetes.io` or `k8s.io` domain or equals the configured team label.

**Operations**

- **FR-023**: Users who can update a config MUST be able to pause it by setting the annotation `admission.k8s.io/paused-until` to an RFC 3339 time no more than 30 minutes ahead; writes with a later or unparseable time MUST be rejected. While paused, that config's webhooks MUST NOT be called. Pausing MUST NOT affect cluster-level webhooks, admission policies, Pod Security Admission or other namespaced configs.
- **FR-024**: A rejection MUST be shown to the requester as `<namespace>/<config>/<webhook>: <webhook message>`. A failed call (non-2xx, redirect, malformed response, timeout, TLS or connection error) MUST be shown with the webhook identity, the HTTP status if any, and either the first 1 KiB of the response body or the connection/TLS error text.
- **FR-025**: Each config MUST report in its status the number of covered namespaces, last call time and last error (webhook identity, failure class and HTTP status, excluding response-body text), plus the recorded team value and any reason a webhook is not in effect (e.g. team label mismatch, skipped by per-request limit).
- **FR-026**: The system MUST emit events on the config for repeated call failures (`WebhookCallFailed`, `WebhookTimeout`).
- **FR-027**: The system MUST publish metrics for namespaced webhook call duration (by namespace, config, webhook, type, rejected), rejections (by namespace, config, reason) and paused configs (by namespace, config).
- **FR-028**: Each namespaced webhook call MUST add one audit annotation `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>` recording whether it allowed and whether it mutated. Patches from namespaced mutating webhooks MUST be recorded in audit the same way, and at the same audit levels, as patches from cluster-level mutating webhooks. Setting or clearing a pause MUST be visible in audit as a normal config update.
- **FR-029**: `kubectl` MUST support creating both kinds (`kubectl create nvwc|nmwc`), `kubectl admission pause -n <ns> <config> --for=<duration>`, and describe output showing coverage, pause state and last error.

**Permissions and rollout**

- **FR-030**: The built-in `admin` aggregated role MUST gain create/update/patch/delete on both kinds; the built-in `view` aggregated role MUST gain get/list/watch on both kinds including status. The team-scope authorization in FR-009 MUST NOT be granted by any built-in namespaced role.
- **FR-031**: The feature MUST be behind the `NamespacedAdmissionWebhooks` gate (alpha, default off). When on, the two admission plugins join the default admission chain. When off, stored configs are kept and ignored.
- **FR-032**: Operators MUST be able to set the team label key (default `team`), excluded namespaces (default `kube-system,kube-public,kube-node-lease`), the per-namespace config maximum (default 10) and denied destination address ranges.
- **FR-033**: At most 20 namespaced webhooks MUST apply to a single request; excess configs are skipped deterministically in config-name order with a warning to the requester and a status reason on the skipped config.

### Key Entities

- **Namespaced webhook configuration (validating / mutating)**: Namespaced object owned by a team admin; holds up to 10 webhooks, an optional pause annotation, the recorded team value (for team scope) and a status (covered-namespace count, last call time, last error, not-in-effect reasons).
- **Namespaced webhook**: One entry in a config: endpoint (URL or Service), optional credential reference, matching rules, scope, failure policy, timeout, side-effect class, review versions, reinvocation policy (mutating).
- **Team**: The set of non-excluded namespaces sharing one value of the operator-configured team label. Defines `Team` scope coverage.
- **Team-scope grant**: Cluster-level authorization, given by the platform team once per team value, allowing a principal to write team-scoped configs for that team.
- **Credential reference**: Pointer to a Secret key whose value is sent as a bearer token; the writer must be able to read the Secret.
- **Pause**: Time-bounded (≤30 minutes) suspension of one config's webhooks.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A team admin with only built-in namespace `admin` can put a new validating webhook into effect for their namespace in under 5 minutes with no platform involvement; a team-scoped webhook needs only a one-time platform grant per team.
- **SC-002**: At Halvard, team-authored cluster-wide policies drop by 70% within two quarters of adoption, and time from a team writing a rule to it being enforced drops from 9 working days to under 1 day.
- **SC-003**: Quillon enforces its PCI checks at admission in 100% of payments namespaces.
- **SC-004**: No team deploy is blocked for more than 15 minutes by a failing team webhook: from the moment the on-call pauses it, matching requests are admitted within 10 seconds.
- **SC-005**: A new namespace carrying a team's label is covered by that team's team-scoped webhooks for its very first request, in 100% of test runs.
- **SC-006**: In isolation tests, 0 requests from namespaces outside a webhook's coverage reach it, 0 namespaced configurations change a decision made by cluster-level admission controls, and 0 credential values appear in any team-visible object, error, metric or audit record.
- **SC-007**: For namespaces with no namespaced webhooks, admission latency increases by less than 1 ms at p99.
- **SC-008**: In usability tests, developers identify which team webhook failed and the cause class (rejection, auth error, wrong path, unreachable, TLS) from the error alone in at least 90% of cases.

## Assumptions

Decisions made without stakeholder input. Several deliberately depart from the PRD where its literal wording would let a team affect other teams or bypass platform guardrails (contradicting its own G2 and G6); these are marked **[PRD change]** for the KEP review.

- **[PRD change] Team scope needs a one-time platform grant (FR-009).** The PRD keys team coverage solely on a Namespace label, and team admins create namespaces with a self-chosen `team` label through auto-merged self-service. Without a grant, anyone able to create a namespace labelled `team=payments` could install a webhook that sees and mutates all payments traffic, including Secrets. A per-team grant is a one-time onboarding step, not a per-policy queue, so G1 still holds in substance.
- **[PRD change] Pause affects only the paused config's own webhooks (FR-023).** The PRD says a pause skips all admission webhook calls in covered namespaces. That would let any team admin switch off cluster-level guardrails for 30 minutes at a time, renewably, contradicting G2. Outages of cluster-level webhooks remain the platform's to handle (e.g. `failurePolicy`, their own on-call).
- **[PRD change] Referencing a Secret requires permission to read it (FR-015).** The API server reads Secrets with its own privileged identity; with no check, a team could name any Secret in the cluster and receive it at an endpoint it controls. Being able to send a credential to your own endpoint is equivalent to reading it, so the check is `get` on that Secret. Story 4 (shared vendor credential) is met by the platform granting `get` on that one Secret.
- **[PRD change] No redirect following (FR-017).** Following redirects would forward the AdmissionReview and bearer token to hosts never named in the config and would allow reaching denied destinations. Teams configure the regional endpoint directly.
- **[PRD change] Destination restrictions and same-team Service targets (FR-004, FR-005).** Team-controlled endpoints are reached from the control-plane network, and failed-call errors echo response bodies; unrestricted targets would make the API server a probe into internal services. The PRD's `<team>-policy` pattern is still supported when that namespace carries the team's label.
- **[PRD change] Namespace mutation is limited to non-reserved labels/annotations (FR-022).** Team webhooks run on the platform GitOps account's Namespace updates (FR-010); unrestricted they could set `pod-security.kubernetes.io/enforce=privileged` on the platform's own write, passing platform policies that trust that account, or change the team label to move namespaces between teams.
- **[PRD change] Namespaced mutation patches are audited like cluster-level ones (FR-028).** Security/compliance must be able to see what changed what. Audit volume is controlled through the existing audit policy levels, not by exempting team mutations.
- **[PRD change] Response-body excerpts are shown to the requester but not stored in status (FR-024, FR-025).** Status is readable by `view`, which deliberately excludes Secrets; a webhook echoing request content could otherwise expose Secret data to viewers.
- **Namespace UPDATE coverage uses old or new labels (FR-011)**, unlike the existing `namespaceSelector` matcher which uses only the new labels, so a request cannot remove itself from team validation.
- **Webhook configs and Namespace DELETE are never covered (FR-012)**, matching the existing rule that webhooks do not intercept webhook configuration writes, and so a broken team webhook cannot block its own repair or the platform's namespace cleanup.
- **Per-request cap of 20 namespaced webhooks and 10 team-scoped configs per team (FR-033)**, so team scope cannot multiply per-request calls without bound (10 configs × 40 namespaces × 10 webhooks).
- **Open question resolutions:** kind names stay as in the PRD with short names `nvwc`/`nmwc`; team scope takes a single label value in alpha; `status.coveredNamespaces` is a count; namespaced CEL policies are out of scope; `timeoutSeconds` plus the per-request cap suffice for alpha latency control.
- **Out of scope:** replacing `ValidatingAdmissionPolicy` or cluster-level webhooks, namespaced CEL policies, cluster-scoped resources other than the team's Namespace objects, any UI beyond `kubectl`.
- **Dependencies:** reuses the existing webhook client, service resolution, egress and TLS handling of cluster-level webhooks; relies on the authorizer for the FR-009 and FR-015 checks; the team label is assumed to be maintained by the platform's namespace tooling.
