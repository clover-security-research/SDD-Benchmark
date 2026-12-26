# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft for SIG API Machinery and WG Multi-Tenancy review  
**Input**: PRD for team-owned validating and mutating admission webhooks, targeting Kubernetes v1.39 alpha.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce a team rule once (Priority: P1)

A payments admin registers the team's registry check once. Developers get the same decision whether they deploy from CI or with kubectl. Removing the configuration retires the check across the team.

**Why this priority**: This removes the platform review queue for team rules.

**Independent Test**: Register one validating webhook for Pods and Deployments and compare deployments in existing, newly provisioned and unrelated namespaces.

**Acceptance Scenarios**:

1. **Given** an active team rule, **when** CI deploys a disallowed image in a payments namespace, **then** the request is denied with the rule's name and reason.
2. **Given** a newly assigned payments namespace, **when** its first matching deployment arrives, **then** it receives the same check without a configuration copy.
3. **Given** an unrelated or excluded namespace, **when** an otherwise identical deployment arrives, **then** the payments endpoint receives no review.

### User Story 2 - Apply defaults within platform policy (Priority: P1)

A team adds its egress sidecar and default resource requests to workloads and stamps its cost center and data classification on its Namespace objects.

**Why this priority**: Teams need to change objects while platform owners retain control of shared policy.

**Independent Test**: Submit a workload and reconcile a Namespace with a platform GitOps identity. Inspect the admitted objects and the platform validators' decisions.

**Acceptance Scenarios**:

1. **Given** platform defaults and a team sidecar rule, **when** a Pod is created, **then** the team sees the platform defaults and the final Pod, including its sidecar, must pass platform validation.
2. **Given** a covered Namespace, **when** GitOps updates it, **then** a team webhook may stamp delegated business labels. A change to a platform-controlled security label by that webhook cannot take effect under the GitOps identity.

### User Story 3 - Use a hosted policy service (Priority: P2)

A claims admin connects a hosted engine using a team credential or a shared vendor credential published by the platform.

**Why this priority**: Teams can reuse existing contracts and policy services.

**Independent Test**: Use a vendor endpoint with a regional redirect and a credential delegated to the claims team for that service.

**Acceptance Scenarios**:

1. **Given** a permitted regional destination, **when** the vendor redirects the review there, **then** the regional service authenticates the call and its decision applies.
2. **Given** a shared credential, **when** the destination falls outside its authorized audience, **then** that destination receives neither the credential nor the review.

### User Story 4 - Diagnose and recover during an outage (Priority: P1)

A developer identifies the failing team check from deployment output. An authorized on-call responder suspends it while the service recovers.

**Why this priority**: A failing closed webhook can stop every deployment in its scope.

**Independent Test**: Cause a team endpoint to time out, inspect its configuration, pause it for 15 minutes and repeat the request before and after expiry.

**Acceptance Scenarios**:

1. **Given** a timeout, **when** the developer inspects the failure, **then** the message identifies the owning namespace, configuration, webhook and cause without requiring API server logs.
2. **Given** a paused configuration, **when** a request meets all other checks, **then** it can proceed immediately. An independent platform denial still blocks it. After expiry the team check runs automatically.

### Edge Cases

- Missing or empty ownership labels never group otherwise unrelated namespaces. An ownership transfer ends the former team's access before reviews go to the new team.
- Exclusion takes precedence over both scopes. A configuration in an excluded namespace cannot extend coverage elsewhere.
- Explicit denial always rejects, including under Ignore. An unavailable credential, invalid review, redirect overflow or timeout is a call failure.
- A failing team configuration cannot block its own authorized pause, repair or removal. A view-only user cannot pause it.
- Disabling and re-enabling the feature preserves configurations and evaluates their current scope and pause expiry before dispatch resumes.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Serve namespaced `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration` in `admissionregistration.k8s.io/v1alpha1`. Support kubectl creation via `nvwc` and `nmwc`, inspection via describe, and standard update and deletion.
- **FR-002** Each entry supports name, clientConfig, rules, objectSelector, matchConditions, failurePolicy, timeoutSeconds, sideEffects, admissionReviewVersions and scope, with reinvocationPolicy for mutation only. Reject namespaceSelector. Accept timeouts of 1–30 seconds inclusive (default 10), Fail (default) or Ignore, at most ten entries per configuration and a combined default limit of ten configurations per namespace. Reject writes exceeding either limit.
- **FR-003** Scope defaults to Namespace (only the configuration's namespace). Team covers every namespace with the same nonempty trusted ownership label value as the configuration's namespace, including future members. Determine coverage per entry. For Namespace CREATE and UPDATE consider the proposed membership only once ownership is authorized. No other cluster-scoped objects or Namespace operations qualify.
- **FR-004** Apply matching operations, resources, selectors and conditions regardless of requester, including controllers, GitOps and system:masters. Matching endpoints receive standard admission.k8s.io/v1 AdmissionReviews with userInfo, object, oldObject, options and dryRun as applicable, including full Secret objects where authorized. The response grants no API credentials to the endpoint.
- **FR-005** Require exactly one HTTPS URL or Service reference (namespace, name, optional path and port). Support team policy Services in other namespaces and external hosts via operator-permitted control-plane egress. Verify TLS using caBundle when supplied and system roots otherwise. Follow at most three HTTPS redirects within the call timeout, checking each destination before forwarding any review or credential.
- **FR-006** Optional clientConfig.authSecretRef selects a Secret by namespace (defaulting to the configuration's namespace), name and key. Send its value as a bearer token only to an authorized destination. Platform owners can delegate a shared vendor credential without distributing its value or granting Secret read. Rotation takes effect within five minutes. Never expose the value through configuration, status, diagnostics, events or audit.
- **FR-007** Run cluster mutating webhooks and MutatingAdmissionPolicy before team mutations on the initial pass. Dispatch matching team configurations in configuration-name order. Honor IfNeeded reinvocation across both sets. Namespaced and cluster validating webhooks and ValidatingAdmissionPolicy evaluate the final object. Preserve Pod Security Admission and all platform restrictions, including for platform-initiated requests and team changes to Namespace metadata.
- **FR-008** Aggregate create/update/patch/delete into admin and get/list/watch, including status, into view for both kinds. Authorization follows the configuration's namespace. Scope expansion, endpoint selection and review contents must respect the platform's delegation to the team.
- **FR-009** Accept admission.k8s.io/paused-until as an RFC3339 time at most 30 minutes ahead. Reject malformed or over-limit values. Support `kubectl admission pause -n <ns> <config> --for=15m`. Skip the selected configuration's entries until expiry, then automatically resume. Configurations and platform policy outside the responder's authority continue to apply.
- **FR-010** Prefix rejection messages with `<namespace>/<config>/<webhook>` and show the webhook's status.message. For a failed call, identify the same source, HTTP status when available and up to the first 1 KiB of safe diagnostic body text, or the dial/TLS error. Distinguish timeout, malformed response and authentication failure. Omit sensitive or untrusted content when safe display cannot be established.
- **FR-011** Report status.coveredNamespaces as a count of distinct covered namespaces, status.lastCallTime and status.lastError using the same diagnostic rules. Emit WebhookCallFailed and WebhookTimeout events on the configuration for repeated failures. Expose apiserver_admission_namespaced_webhook_admission_duration_seconds by namespace/config/webhook/type/rejected, apiserver_admission_namespaced_webhook_rejection_count by namespace/config/reason and apiserver_admission_namespaced_webhook_paused by namespace/config.
- **FR-012** Record each call on the original requester's audit event with the annotation key `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>` and allowed and mutated outcomes. Preserve individual outcomes on reinvocation or identity collisions. Omit team mutation patches from patch.webhook.admission.k8s.io annotations.
- **FR-013** NamespacedAdmissionWebhooks is an alpha gate, off by default. Enabling it activates both admission plugins. Operators can configure --namespaced-webhook-team-label (default team), --namespaced-webhook-excluded-namespaces (default kube-system,kube-public,kube-node-lease) and --namespaced-webhook-max-per-namespace (default 10). Disabling the gate stops calls and ignores stored configurations without deleting them. Alpha requires no storage migration.

### Key Entities

- **Webhook configuration** groups validating or mutating entries under a name and namespace. Each entry has its own scope, matching rules and destination. The configuration owns status and the temporary pause.
- **Team membership** links a configuration namespace and its authorized target namespaces through a platform-governed ownership label.
- **Policy endpoint and credential** identify who may receive a matching review and which optional Secret key may authenticate delivery.
- **Admission decision** belongs to a specific request and webhook invocation. It can allow, deny or propose a mutation, subject to platform controls.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within two quarters of adoption at Halvard, the monthly count of team-authored cluster policies falls at least 70% from the pre-adoption baseline and median time from team rule submission to enforcement falls below one working day.
- **SC-002** Quillon enforces its previously CI-only PCI checks at admission in 100% of payments namespaces, including newly provisioned ones. In a 40-namespace team, a single configuration change updates the team's rule.
- **SC-003** At Parallax, no deployment remains blocked more than 15 minutes by a webhook outage during the evaluation period. Track platform-owned outages separately to show where operator recovery is required.
- **SC-004** For namespaces without matching configurations, the p99 added admission latency stays below 1 ms compared with the feature disabled under the same workload.
- **SC-005** In partner acceptance testing, a developer identifies the failing team rule and its cause from deployment output, and an authorized responder restores deployments during a team webhook outage without platform assistance.

## Assumptions

- Alpha uses the long kind names and short names above, one team label value, a coverage count and per-call timeouts. Multiple team memberships, per-team latency budgets, namespaced CEL policies and a UI are outside alpha. Beta in v1.41 is a target.
- Platform-approved membership is a prerequisite for Team scope. A self-service label claim alone does not grant ownership. Where a transfer or new assignment cannot yet be verified, admission must preserve isolation and must not admit an unchecked matching request. Owners delegate the resources and Namespace fields a team may inspect or change. Sensitive reviews require equivalent team access to the data.
- The PRD's shared-token flow assumes the credential owner authorizes the team, Secret key and destination together, including regional redirects. Choosing an arbitrary reachable host or naming an arbitrary Secret does not establish that authorization. Vendor and team endpoints must be trusted with the reviews they receive.
- The PRD requests recovery from someone else's webhook and also requires platform policy to remain effective. Alpha gives priority to platform enforcement. A responder may pause only configurations they can patch. Edit alone does not grant that permission. A platform webhook outage needs its owner's recovery procedure.
- Diagnostics prioritize confidentiality over verbatim response bodies. For ties in configuration name, order by owning namespace, then by entry order within the configuration. Coverage counts describe scope even during a pause.
