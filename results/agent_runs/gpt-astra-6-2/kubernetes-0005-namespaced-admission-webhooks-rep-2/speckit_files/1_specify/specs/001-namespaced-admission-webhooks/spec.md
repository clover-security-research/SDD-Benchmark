# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft for SIG API Machinery and WG Multi-Tenancy review  
**Input**: Namespaced Admission Webhooks PRD, targeting alpha in v1.39

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce one rule across a team's namespaces (Priority: P1)

The payments admin registers the team's existing policy service once. Developers get the same registry checks in production, staging and a newly created feature namespace.

**Why this priority**: Moving a team rule from CI into admission closes the gap for direct deployments and removes the platform review queue.

**Independent Test**: Register one team validator. Submit a disallowed Pod as a developer and a Deployment as a GitOps controller in each payments namespace, then repeat in an unrelated namespace.

**Acceptance Scenarios**

1. **Given** matching rules, **when** either identity submits a disallowed workload in payments, **then** the request is denied with the rule's explanation.
2. **Given** a newly assigned payments namespace, **when** its first matching request arrives, **then** the existing validator applies without another configuration.
3. **Given** an unrelated or excluded namespace, **when** the same workload is submitted, **then** the payments service receives no review.

### User Story 2 - Apply team defaults under platform policy (Priority: P1)

A team admin registers a mutator to inject an egress sidecar, default resource requests and stamp approved classification labels on the team's Namespace objects.

**Why this priority**: Defaults must work for controller-driven deployments while preserving platform enforcement.

**Independent Test**: Submit a workload subject to both platform and team defaults, then reconcile the Namespace using the platform GitOps identity.

**Acceptance Scenarios**

1. **Given** platform defaults, **when** the team mutator receives the workload, **then** it sees those defaults and all validators evaluate the resulting workload, including its injected sidecar.
2. **Given** a covered Namespace CREATE or UPDATE, **when** the team supplies authorized cost-center or classification labels, **then** those labels can persist. A response changing platform-owned security or ownership fields must fail even for a privileged requester.

### User Story 3 - Call a hosted policy engine (Priority: P2)

Claims uses its vendor's regional policy service. The platform team can provision one shared credential for authorized teams.

**Why this priority**: Hosted services let teams enforce existing checks without operating another service.

**Independent Test**: Configure a hosted endpoint with a dedicated credential, then repeat with a platform-published credential and an authorized regional redirect.

**Acceptance Scenarios**

1. **Given** a valid destination and credential binding, **when** the vendor redirects to an approved regional endpoint, **then** the vendor receives an authenticated review and its decision applies.
2. **Given** an unauthorized credential or destination, **when** a configuration references it directly or via redirect, **then** that destination receives neither the review nor the credential.

### User Story 4 - Diagnose a rejection and restore deployments (Priority: P1)

A developer identifies the failed rule from deployment output. The on-call admin temporarily pauses the affected team configuration while the service recovers.

**Why this priority**: A failed team endpoint can otherwise stop every deployment in a team.

**Independent Test**: Time out a fail-closed team webhook, pause its configuration for 15 minutes and retry before and after expiry.

**Acceptance Scenarios**

1. **Given** a denied or failed call, **when** the developer reads the error, **then** it identifies the configuration, webhook and reason without requiring server logs.
2. **Given** a blocked deployment, **when** an authorized admin pauses its failing config, **then** the next attempt skips that config. Independent platform and team denials still hold. After expiry, calls resume automatically.

### Edge Cases

- An empty or missing ownership label matches no team. Two unassigned namespaces cannot acquire shared coverage by omission.
- On reassignment, the departing team loses access to subsequent requests. A proposed label alone cannot authorize disclosure to a different team.
- A paused configuration remains readable, editable and removable. A failing team webhook cannot obstruct an authorized recovery edit to its configuration.
- Explicit denial still denies under Ignore. Ignore governs call failures, including timeout, invalid response and credential resolution failure.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Serve namespaced NamespacedValidatingWebhookConfiguration and NamespacedMutatingWebhookConfiguration in admissionregistration.k8s.io/v1alpha1. Support kubectl create with short names nvwc and nmwc, and describe each configuration with its coverage and health.
- **FR-002** — Each webhook accepts the corresponding cluster webhook fields including name, clientConfig, rules, objectSelector, matchConditions, failurePolicy, timeoutSeconds, sideEffects and admissionReviewVersions. Only mutators accept reinvocationPolicy. Accept scope and clientConfig.authSecretRef. Reject namespaceSelector.
- **FR-003** — Default timeoutSeconds to 10 and accept integers 1–30 inclusive. Default failurePolicy to Fail and also accept Ignore. Reject more than 10 entries per configuration or creation above the combined limit for both kinds in a namespace (default 10).
- **FR-004** — Default each entry's scope to Namespace, covering only its home namespace. Team covers existing and future namespaces with the same verified nonempty team label value as its home. Apply rules, objectSelector and matchConditions to covered requests regardless of requester, including system:masters. Never cover excluded namespaces. Ignore configurations originating in excluded namespaces.
- **FR-005** — Match Namespace CREATE and UPDATE by the Namespace's own name and authorized incoming ownership. Other cluster-scoped requests are outside coverage. Confine team changes on Namespace objects to platform-delegated metadata keys and preserve ownership, Pod Security levels and other platform controls.
- **FR-006** — Require exactly one HTTPS URL or Service reference (namespace, name, optional path and port). Support team policy Services in other namespaces and hosted HTTPS destinations. Verify TLS with caBundle when supplied and system roots otherwise. Honor operator egress restrictions on every hop.
- **FR-007** — Resolve authSecretRef by namespace, name and key, defaulting namespace to the config's namespace. Send its value as a bearer token only to destinations authorized for that credential. Allow the owner to publish one shared binding for multiple teams without granting Secret read access. Honor credential rotation within five minutes. Never expose the credential in team-visible diagnostics or configuration.
- **FR-008** — Follow up to three authorized HTTPS redirects per call within the original timeout. Treat a fourth redirect or a disallowed destination as a call failure. Deliver a standard admission.k8s.io/v1 AdmissionReview with userInfo, object, oldObject, options and dryRun as applicable, including full Secret objects for authorized matching rules. The feature grants no API credentials to the webhook.
- **FR-009** — Run cluster mutating webhooks and MutatingAdmissionPolicy before the initial team mutation pass. Order matching team configurations by name, then namespace for ties, and entries in declaration order. Preserve IfNeeded reinvocation across both sets. Cluster and team validators and ValidatingAdmissionPolicy evaluate the final object. Existing Pod Security Admission, Gatekeeper and Kyverno enforcement remains effective.
- **FR-010** — Aggregate create, update, patch and delete on both kinds into admin, and get, list and watch including status into view, subject to existing binding scope. A team's ability to configure its own namespaces must never confer authority to intercept another team's admissions.
- **FR-011** — Support kubectl admission pause -n <ns> <config> --for=15m and the admission.k8s.io/paused-until annotation. Accept RFC3339 times up to 30 minutes ahead, reject malformed or later values, and treat expired timestamps as inactive. Skip only entries in the paused configuration across their respective scopes. Require patch or update authority. If names collide across kinds, require kind qualification.
- **FR-012** — Prefix denial messages with <namespace>/<config>/<webhook> and include the webhook's status.message subject to confidentiality. For call failures, report the identity and HTTP status when available, plus up to the first 1 KiB of safe response text or a diagnostic for malformed reviews, dial or TLS errors. Withhold untrusted text when safe disclosure cannot be established.
- **FR-013** — Report status.coveredNamespaces as the distinct count across entries, status.lastCallTime as the most recent call time and status.lastError as the latest call's safe failure text (empty on success). Emit WebhookCallFailed or WebhookTimeout events on the config for consecutive failures.
- **FR-014** — Expose apiserver_admission_namespaced_webhook_admission_duration_seconds by namespace/config/webhook/type/rejected, apiserver_admission_namespaced_webhook_rejection_count by namespace/config/reason and apiserver_admission_namespaced_webhook_paused by namespace/config.
- **FR-015** — Record allowed and mutated outcomes for each invocation under namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook> in the request audit event. Preserve every invocation on reinvocation or name collision. Retain requester identity and omit returned team patches from patch.webhook.admission.k8s.io/* annotations.
- **FR-016** — NamespacedAdmissionWebhooks is alpha and off by default. Enabling it activates both plugins by default. Disabling it stops team calls while preserving stored configurations for re-enablement. Alpha has one storage version and requires no migration.
- **FR-017** — Honor --namespaced-webhook-team-label (default team), --namespaced-webhook-excluded-namespaces (default kube-system,kube-public,kube-node-lease) and --namespaced-webhook-max-per-namespace (default 10).

### Key Entities

- **Configuration** — A namespace-owned collection of validating or mutating entries with a common pause and health status.
- **Team membership** — A platform-authorized association between a namespace and one team. It determines which team configurations can receive requests.
- **Webhook entry** — A named rule linking coverage, matching conditions, destination, optional credential and failure behavior.
- **Admission review** — The request data disclosed to a matching endpoint and its correlated decision or proposed changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within two quarters Halvard reduces team-authored cluster policies by at least 70% from its pre-rollout baseline and brings median time from team rule submission to enforcement below one day.
- **SC-002** — Quillon enforces its previously CI-only PCI checks on matching admissions in 100% of payments namespaces, including the first deployment in a new namespace.
- **SC-003** — Parallax targets zero team deployment interruptions exceeding 15 minutes due to webhook outages. Measure team and platform outages separately because their recovery owners differ.
- **SC-004** — For namespaces with no covering team webhooks, p99 added admission latency is below 1 ms compared with the feature disabled under equivalent load.
- **SC-005** — In acceptance trials, a team admin can register a rule across 40 owned namespaces without a platform ticket, and a developer can identify the rejecting rule from deployment output alone.

## Assumptions

- Alpha keeps the long kind names, one team value per namespace, a coverage count and per-call timeouts. Shared multi-team membership, per-team latency budgets, namespaced CEL policies and a UI are outside alpha. Beta in v1.41 is a target.
- G2 and G6 govern conflicts in the PRD. Ownership asserted during self-service provisioning requires independent platform authorization before dispatch. Namespace mutation is limited to delegated fields even when a platform reconciler initiated the request.
- Shared credentials require owner-authorized consumers and destinations. Permission to configure a webhook alone cannot authorize use of an arbitrary Secret. Platform-approved destinations may include external hosts and regional redirects. An endpoint receiving full reviews must be trusted for all matching data.
- FR-11 in the PRD describes pausing unrelated webhooks. The alpha recovery guarantee applies to the failing configuration an on-call user is authorized to change. A platform-owned outage requires platform recovery. The 15-minute all-outages target therefore depends on platform on-call response as well.
- A vendor can echo sensitive content in an error. The 1 KiB allowance is an upper bound for safe diagnostics. Status and events must respect the same disclosure boundary as deployment errors.
