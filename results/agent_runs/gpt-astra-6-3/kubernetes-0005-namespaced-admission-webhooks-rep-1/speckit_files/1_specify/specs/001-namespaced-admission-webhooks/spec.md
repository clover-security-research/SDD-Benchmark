# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: Detached checkout, feature directory `001-namespaced-admission-webhooks`  
**Created**: 2026-12-24  
**Status**: Draft for SIG API Machinery and WG Multi-Tenancy review  
**Input**: Namespaced Admission Webhooks PRD, Kubernetes v1.39 alpha

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce team rules once (Priority: P1)

A payments admin registers the team's policy Service once so deployments must pass the same registry checks inside and outside CI.

**Why this priority**: Self-service enforcement removes the platform review queue. Isolation makes delegation possible.

**Independent Test**: Submit allowed and disallowed Pods and Deployments in two payments namespaces and an unrelated namespace. Compare decisions and the service's call records.

**Acceptance Scenarios**:

1. **Given** local scope, **When** an admin creates, changes and deletes a rule, **Then** only the home namespace follows each change and deletion restores the previous behavior.
2. **Given** Team scope, **When** a verified branch namespace joins payments, **Then** its first matching deployment is checked without another configuration. After reassignment no further requests reach payments.
3. **Given** an unrelated or excluded namespace, **When** a user supplies the payments label without authority, **Then** the label alone grants no coverage and payments receives no review.

### User Story 2 - Apply team defaults safely (Priority: P1)

A team adds sidecars and resource requests to workloads and stamps cost-center and data-classification labels on its Namespace objects.

**Why this priority**: Automated defaults must preserve platform controls even during privileged reconciliation.

**Independent Test**: Apply a workload and reconcile a Namespace with platform restrictions enabled. Inspect saved objects and validation decisions.

**Acceptance Scenarios**:

1. **Given** a platform default, **When** team mutation adds a sidecar, **Then** the team sees the default and all validators see the sidecar. A prohibited sidecar prevents persistence.
2. **Given** verified ownership, **When** GitOps updates a Namespace, **Then** permitted business labels can be added and a team patch changing Pod Security levels or ownership is rejected even for this privileged caller.

### User Story 3 - Diagnose and recover from failures (Priority: P1)

A developer identifies the blocking rule and an authorized on-call responder temporarily pauses the failing configuration.

**Why this priority**: Teams must be able to recover during an outage without disabling independent protections.

**Independent Test**: Make one endpoint time out, pause its configuration for 15 minutes, retry and repeat at expiry.

**Acceptance Scenarios**:

1. **Given** a denial or failed call, **When** the developer reads the error, **Then** it identifies the source and distinguishes a policy decision from a transport or response failure without server logs.
2. **Given** a failing closed webhook, **When** its admin pauses it, **Then** the next otherwise valid deployment succeeds, other configurations and platform denials remain effective, and calls resume automatically at expiry.
3. **Given** a viewer, **When** they inspect status and attempt a pause, **Then** inspection succeeds and the write is denied.

### User Story 4 - Use a hosted policy engine (Priority: P2)

Claims uses a vendor endpoint with either its own token or a shared subscription published by the platform team.

**Why this priority**: Hosted checks extend self-service to teams without an in-cluster service.

**Independent Test**: Exercise both credential sources against a vendor endpoint that redirects to an approved region and verify the authenticated decision.

**Acceptance Scenarios**:

1. **Given** a published credential, **When** an authorized team references it, **Then** the approved vendor receives an authenticated review and the team can inspect the configuration without seeing the token.
2. **Given** an unpublished key or unapproved regional destination, **When** delivery is attempted, **Then** no review or token reaches that destination and the configured failure policy applies.

### Edge Cases

- A missing or empty team label matches no team, including other unlabeled namespaces. Local coverage still applies.
- A Namespace changing owners cannot expose the former owner's data to the incoming team during transfer. Suspend team dispatch on the transfer itself.
- A namespace matching both local and team criteria receives each eligible entry once per round. Identical configuration names in different namespaces remain distinguishable.
- A fourth redirect, expired certificate, missing token key, malformed response or exhausted timeout counts as a failed call. An explicit denial always stands, even under Ignore.
- Reject malformed pauses and deadlines more than 30 minutes ahead. An expired annotation has no effect. Reject ambiguous short-name pause targets with instructions to specify the kind.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Operators MUST opt into `NamespacedAdmissionWebhooks` (default off). Enabling it activates both admission types by default and serves namespaced `NamespacedValidatingWebhookConfiguration` (nvwc) and `NamespacedMutatingWebhookConfiguration` (nmwc) in `admissionregistration.k8s.io/v1alpha1` only. Disabling stops calls and hides the resources while retaining stored configurations for reactivation without migration.
- **FR-002**: Namespace admins MUST gain create, update, patch and delete through aggregated admin permissions. Aggregated view MUST grant get, list and watch including status within existing role boundaries. Support `kubectl create nvwc`, `kubectl create nmwc` and describe for both kinds.
- **FR-003**: Entries MUST follow corresponding cluster webhook semantics for name, clientConfig, rules, objectSelector, matchConditions, matchPolicy, failurePolicy, timeoutSeconds, sideEffects and admissionReviewVersions. Accept reinvocationPolicy only for mutation. Reject namespaceSelector, unsupported scopes and entries unable to receive v1 reviews.
- **FR-004**: Enforce 1–30 seconds per call (default 10), Fail or Ignore (default Fail), at most ten entries per configuration and ten configurations across both kinds per namespace by default. Operators can change the latter with `--namespaced-webhook-max-per-namespace`. Reject excess writes without disturbing existing rules.
- **FR-005**: Per entry, Namespace (default) MUST cover only its home namespace. Team MUST automatically cover all verified namespaces sharing the home's nonempty value for `--namespaced-webhook-team-label` (default `team`). Apply `--namespaced-webhook-excluded-namespaces` (default `kube-system,kube-public,kube-node-lease`) before matching. Excluded namespaces can neither originate nor receive these calls.
- **FR-006**: Match rules, object selectors and conditions for all callers including controllers, CI, GitOps and system:masters. Include verified Namespace CREATE and UPDATE using the proposed labels subject to ownership checks. Exclude all other cluster-scoped requests. Team mutation MUST preserve platform-controlled fields and cannot acquire the requester's privileged permissions.
- **FR-007**: Require exactly one HTTPS URL or Service reference (namespace, name, optional path and port). Support external hosts and Services in any namespace subject to destination authorization. Verify TLS with caBundle or system roots when omitted. Follow at most three authorized HTTPS redirects within the original timeout, preserving the review. Never forward ambient control-plane credentials.
- **FR-008**: Optional clientConfig.authSecretRef MUST select a Secret by namespace (default home), name and key for bearer authentication. Require authorized use for the team and destination, including every redirect. Allow platform publication from platform-policy without granting Secret read access. Reflect rotation within five minutes. Never expose token values through configuration, diagnostics, events or audit annotations.
- **FR-009**: Deliver standard admission.k8s.io/v1 AdmissionReviews including userInfo, object, oldObject, options and dryRun as applicable. Support full object checks including Secret data within authorized coverage. Honor dry-run side-effect constraints.
- **FR-010**: Cluster mutating webhooks and MutatingAdmissionPolicy MUST precede initial team mutation. Dispatch matching namespaced entries by configuration name, then namespace, then declaration order within each phase. Honor IfNeeded reinvocation across both sets. Cluster and team validating webhooks and ValidatingAdmissionPolicy evaluate the final object. Preserve Pod Security Admission and all platform decisions.
- **FR-011**: Support `kubectl admission pause -n <ns> <config> --for=15m` via `admission.k8s.io/paused-until` with an RFC3339 deadline up to 30 minutes ahead. Authorized pause, removal and deletion MUST remain possible despite failure of the affected webhook. Skip only that configuration across its coverage until removal or expiry. Retain normal authorization and platform checks.
- **FR-012**: Prefix denials with `<namespace>/<config>/<webhook>` and include status.message. For call failures identify the same source and show HTTP status with up to the first 1 KiB of safe response text or the dial, timeout or TLS reason. Withhold sensitive or unsafe content. Fail blocks on errors, Ignore proceeds subject to remaining checks and records the failure.
- **FR-013**: Describe and read MUST expose status.coveredNamespaces (distinct count across entries independent of pause), lastCallTime and lastError using the same safe diagnostics, cleared on successful allowance. Emit WebhookCallFailed or WebhookTimeout events on the configuration for consecutive failures starting with the second.
- **FR-014**: Expose metrics under `apiserver_admission_namespaced_webhook_` for `admission_duration_seconds{namespace,config,webhook,type,rejected}`, `rejection_count{namespace,config,reason}` and `paused{namespace,config}`. Audit each call under `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>` with allowed and mutated outcomes, retaining repeated outcomes in order and the original requester. Omit team patches from audit annotations.

### Key Entities *(include if feature involves data)*

- **Configuration** — A namespaced collection of validating or mutating entries sharing pause state and operational status.
- **Webhook entry** — A named rule with coverage, matching criteria, destination, optional credential reference and failure behavior.
- **Team membership** — A verified ownership relationship tying the configuration's home to eligible namespaces.
- **Credential publication** — Permission from a credential owner for specified teams to use a key with designated destinations.
- **Admission review** — One request and its decision, optional mutation and attributable operational outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within two quarters Halvard reduces monthly team-authored cluster policies by at least 70% from 60 to 18 or fewer and median proposal-to-enforcement time falls below one working day.
- **SC-002**: Quillon enforces its PCI checks on 100% of matching submissions across all payments namespaces, including submissions outside CI.
- **SC-003**: One Nordvik configuration covers 40 team namespaces including the first matching deployment in a newly created namespace. Isolation trials yield zero unrelated reviews or bypassed platform denials.
- **SC-004**: In Parallax outage drills no otherwise valid deployment remains blocked by a team-managed webhook for more than 15 minutes. Responders correctly identify the failing rule and recover without platform assistance or server logs.
- **SC-005**: At matched load, the 99th percentile of added admission time for requests in namespaces with no applicable configuration stays below 1 ms compared with disabled operation.

## Assumptions

- Alpha retains the long kind names and short aliases, one team value per namespace, a count for coverage and per-call timeouts only. Shared ownership lists, team latency budgets, namespaced CEL policies, a UI and replacement of cluster policy are outside scope.
- Platform enforcement and tenant isolation take precedence over conflicting PRD examples. Platform provisioning must verify membership and delegation across the team before label-based coverage applies. Self-service labels alone cannot grant access. Team admins are trusted to receive full reviews within that delegated boundary.
- Credential owners preauthorize use and approved destinations, including regional hosts. Referencing a shared key needs no separate read grant. Platform network restrictions still apply. Diagnostic confidentiality takes precedence over verbatim response excerpts.
- Pause requires configuration patch rights. Edit alone does not grant recovery rights. Outages of independently controlled webhooks still require their owners, so the 15-minute self-service target covers team-managed failures only.
- The configuration quota is combined across kinds. Repeated failures mean two consecutive call errors for the same entry. For audit key collisions, retain all outcomes with kind and invocation order.
