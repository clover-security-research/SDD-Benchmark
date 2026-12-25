# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: Detached checkout at `d576041686e`

**Created**: 2026-12-24

**Status**: Draft for SIG API Machinery and WG Multi-Tenancy review

**Input**: Namespaced Admission Webhooks PRD. Teams that operate policy services should be able to enforce their own deployment rules without waiting for a platform policy release. Cluster operators retain control of platform policy and tenant boundaries.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce a team's rules across its namespaces (Priority: P1)

The payments admin registers one validator for Pods and Deployments. A developer gets the same policy decision from CI and from an interactive deployment.

**Why this priority**: Team ownership removes the platform review queue only if every deployment path enforces the rule.

**Independent Test**: Register a team validator, create a new payments namespace through self-service and submit the same workload in payments and another team's namespace.

**Acceptance Scenarios**:

1. **Given** trusted payments membership, **when** a user or controller creates a matching workload in either payments namespace, **then** the validator receives the request and its denial prevents persistence.
2. **Given** the same rule, **when** a workload goes to an unrelated or excluded namespace, **then** the payments service receives no review.
3. **Given** a validator with default scope, **when** another payments namespace receives the same workload, **then** that validator receives no review.

### User Story 2 - Apply team defaults and ownership metadata (Priority: P1)

A team injects its sidecar and resource requests into workloads and stamps cost-center and data-classification labels on its Namespace objects.

**Why this priority**: Shared defaults save per-workload maintenance while preserving platform decisions.

**Independent Test**: Apply a workload with platform and team defaults enabled, then reconcile a covered Namespace through platform GitOps.

**Acceptance Scenarios**:

1. **Given** a platform default, **when** a matching team mutator runs, **then** it sees that default and all validators evaluate the resulting workload. A platform denial prevents admission.
2. **Given** a Namespace reconciliation by an authorized platform identity, **when** the team hook adds delegated business labels, **then** those labels can persist. A response that also changes a protected Pod Security label fails as a whole, including when the original requester may edit that label.

### User Story 3 - Use a hosted policy service (Priority: P2)

Claims uses its own vendor contract or a platform-provided subscription. Both paths let the vendor authenticate admission calls.

**Why this priority**: Teams can bring existing policy services and share a subscription without distributing its token.

**Independent Test**: Configure a hosted validator with a platform-approved credential and endpoint, then rotate the credential.

**Acceptance Scenarios**:

1. **Given** an approved binding, **when** the service issues an approved regional redirect, **then** it receives the authenticated review and its decision applies.
2. **Given** a rotated token, **when** five minutes have elapsed, **then** subsequent calls use the replacement. An unapproved destination receives neither a review nor a token.

### User Story 4 - Diagnose a rejection and recover from an outage (Priority: P1)

A developer identifies the rejecting rule from deployment output. The team's on-call admin can temporarily suspend a failing team configuration.

**Why this priority**: A fail-closed rule needs a recovery path that works during the outage itself.

**Independent Test**: Make the team service time out, pause its configuration and retry an otherwise admissible deploy before and after expiry.

**Acceptance Scenarios**:

1. **Given** an explicit denial, **when** a developer deploys, **then** the error identifies the team configuration, webhook and reason.
2. **Given** an unavailable team service, **when** an authorized admin pauses its configuration for 15 minutes, **then** the next deploy skips that configuration. Other applicable policy still runs, and the configuration resumes automatically at expiry.
3. **Given** a failing platform webhook, **when** a team pauses its own configuration, **then** platform failure handling still applies and diagnostics distinguish the source.

### Edge Cases

- A missing or empty team label grants no team coverage. An excluded namespace can neither originate team coverage nor receive calls.
- Self-service namespace names and proposed labels alone cannot establish membership. On ownership transfer neither tenant receives the other's Namespace contents. The new team covers subsequent requests after the authorized transfer.
- At the configuration limit, concurrent creates cannot exceed the limit. An existing configuration can still be edited, paused or deleted.
- A fourth redirect, an unauthorized redirect, an unavailable credential or an invalid review is a call failure. An explicit denial remains a denial under either failure policy.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Serve the namespaced kinds `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration` at `admissionregistration.k8s.io/v1alpha1`, with short names `nvwc` and `nmwc`. Support kubectl create by short name, get, describe, patch and delete subject to authorization.
- **FR-002** Entries support the corresponding cluster webhook fields for name, clientConfig, rules, objectSelector, matchConditions, failurePolicy, timeoutSeconds, sideEffects and admissionReviewVersions, plus scope and clientConfig.authSecretRef. Only mutators accept reinvocationPolicy. Reject namespaceSelector. Accept timeouts of 1–30 seconds (default 10), Fail (default) or Ignore, at most ten entries per configuration, and by default ten configurations total per namespace.
- **FR-003** Aggregate create/update/patch/delete on both kinds to admin, and get/list/watch including status to view. Namespace grants apply within their binding. Only authorized writers can pause. Admission responses convey no API credentials or additional authority to the service.
- **FR-004** Default each entry to Namespace scope. Team scope covers all namespaces sharing the origin's single nonempty, platform-verified team label value, including future namespaces. For Namespace CREATE/UPDATE evaluate authorized membership from the proposed object before persistence. For namespaced resources use current membership. Exclude configured namespaces throughout. Reject attempts by tenants to claim or change membership outside their entitlement.
- **FR-005** Match rules, object selectors and match conditions for users, CI, GitOps, controllers and system:masters alike. Only Namespace CREATE/UPDATE may match cluster-scoped resources. Use config-name order, breaking ties by origin namespace, and preserve entry order within a configuration.
- **FR-006** Require exactly one HTTPS URL or Service reference (namespace, name, optional path and port). Support Services in other namespaces and external hosts through operator-authorized egress. Use the supplied caBundle or system trust roots and verify the destination identity. Follow at most three HTTPS redirects within the original timeout, verifying authorization and trust at each hop before sending any review.
- **FR-007** Resolve authSecretRef by namespace (default configuration namespace), name and key. Support shared credentials without granting users access to their contents. Require authorization to use the credential for the team and receiving destination, including redirect destinations. Observe credential changes within five minutes. Never publish credential values in configuration, status, events, audit annotations or errors.
- **FR-008** Send the standard admission.k8s.io/v1 AdmissionReview, including userInfo, object, oldObject, options and dryRun as applicable. Full objects, including Secret data for authorized Secret rules, are available to entitled policy services. Delegation must cover the data sent and destination, including for requests submitted by a more privileged identity. Honor existing side-effect and dry-run semantics.
- **FR-009** Run platform mutating webhooks and MutatingAdmissionPolicy before the first team mutation. Honor IfNeeded reinvocation across both sets. Preserve platform mutation requirements and Pod Security Admission. Cluster validating webhooks, ValidatingAdmissionPolicy and team validators evaluate the final object. Team responses cannot override a platform denial or change protected Namespace fields under the requester's identity.
- **FR-010** Accept admission.k8s.io/paused-until as an RFC3339 timestamp up to 30 minutes ahead. Skip only entries of that configuration until expiry or annotation removal across their normal coverage. Support `kubectl admission pause -n <ns> <config> --for=15m`. Team hooks cannot block an authorized recovery edit or deletion of a team configuration. Platform admission and authorization continue to apply.
- **FR-011** Prefix denials and call failures with `<namespace>/<config>/<webhook>`. Show the denial's status.message. On non-2xx or malformed replies show HTTP status and up to the first 1 KiB of response text safe for the reader. Show actionable TLS, dial or timeout detail when no HTTP response exists. Suppress sensitive or unverifiable text and preserve a diagnostic category. Apply failurePolicy to call failures only.
- **FR-012** Expose status.coveredNamespaces as the distinct covered namespace count, status.lastCallTime and status.lastError using the same safe diagnostic format. Describe shows coverage, pause and call status. Emit WebhookCallFailed and WebhookTimeout events on the owning configuration for repeated failures.
- **FR-013** Expose apiserver_admission_namespaced_webhook_admission_duration_seconds by namespace/config/webhook/type/rejected, apiserver_admission_namespaced_webhook_rejection_count by namespace/config/reason and apiserver_admission_namespaced_webhook_paused by namespace/config. Audit each call with the original requester and a namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook> annotation recording allowed and mutated outcomes. Preserve each invocation's outcome on reinvocation. Omit team patches from patch.webhook.admission.k8s.io annotations.
- **FR-014** Target alpha in v1.39 with NamespacedAdmissionWebhooks off by default. Enabling it enables both team admission plugins by default. Disabling it stops team calls and ignores stored configurations while preserving them for re-enablement. Alpha uses v1alpha1 only and requires no storage migration.
- **FR-015** Operators can set --namespaced-webhook-team-label (default team), --namespaced-webhook-excluded-namespaces (default kube-system,kube-public,kube-node-lease) and --namespaced-webhook-max-per-namespace (default 10).

### Key Entities

| Entity | Meaning |
| --- | --- |
| Team | A platform-recognized owner of one or more namespaces. |
| Webhook configuration | A namespaced collection of validating or mutating entries with an owner, pause deadline and observed status. |
| Webhook entry | A named policy service, its matching rules, coverage, call limits and failure behavior. |
| Credential reference | A Secret key made available for authenticated calls to an authorized destination. |
| Admission review | The request context and object data a matching service receives to decide admission or propose changes. |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within two quarters Halvard reduces monthly team-authored cluster policies by at least 70% against its pre-rollout baseline of approximately 60. Median time from team policy submission to enforcement falls below one working day.
- **SC-002** Quillon enforces its previously CI-only PCI checks at admission in 100% of payments namespaces, including the first applicable request in a newly provisioned namespace.
- **SC-003** In Parallax outage exercises, no otherwise admissible team deployment remains blocked by a team webhook outage for more than 15 minutes. Track platform webhook outages separately against the partner's broader 15-minute goal.
- **SC-004** In namespaces with no applicable team hooks, p99 added admission latency stays below 1 ms against the same workload with the feature disabled.
- **SC-005** In acceptance exercises a team admin registers and recovers a policy and a developer identifies the rejecting rule without platform intervention or access to control-plane logs.

## Assumptions

- Alpha retains the long kind names, single team value and coverage count. Per-team latency budgets, shared multi-team membership, a UI and namespaced CEL policies are outside alpha. Beta in v1.41 is a target.
- Trusted provisioning establishes membership and policy delegation. During a change of team ownership, only platform policy reviews the transfer. Namespace mutations are restricted to platform-delegated business labels. This preserves ownership and Pod Security controls even during platform reconciliation.
- An operator can delegate destinations, data access and shared credential use ahead of time. The Secret reference alone cannot authorize forwarding it. Regional endpoints need the same authorization as initial endpoints. These qualifications reconcile hosted engine support with tenant isolation and credential confidentiality.
- Recovery is bounded by ownership. The PRD's broader pause would conflict with the requirement that platform guardrails always apply. Platform-owned failures therefore require platform recovery. An on-call user with only edit needs an explicit recovery grant.
- Error output and status have different audiences. If an upstream body or denial reason cannot safely be shown to that audience, use a diagnostic category instead. Status counts coverage even while paused.
