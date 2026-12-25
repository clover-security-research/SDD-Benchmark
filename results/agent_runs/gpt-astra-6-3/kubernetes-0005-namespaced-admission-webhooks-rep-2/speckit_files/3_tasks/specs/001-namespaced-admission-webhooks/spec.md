# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: Detached checkout, feature directory `001-namespaced-admission-webhooks`

**Created**: 2026-12-25

**Status**: Draft

**Input**: Namespaced Admission Webhooks PRD, v1.39 alpha. Teams need to enforce their own deployment rules without waiting for platform releases while retaining cluster protections and tenant isolation.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce a team rule once (Priority: P1)

A payments admin registers a validator for Pods and Deployments across all payments environments. Developers get the same registry checks in CI and interactive deployments.

**Why this priority**: Eliminates the platform review queue and duplicate configurations.

**Independent Test**: Register one rule across two payments namespaces, create a third, and compare identical submissions in an unrelated namespace.

**Acceptance Scenarios**:

1. **Given** a team rule, **When** a user or controller submits a disallowed image in any of the three namespaces, **Then** admission denies it and identifies the rule.
2. **Given** an unrelated or excluded namespace, **When** the same request arrives, **Then** the payments service receives nothing and cannot affect the decision.
3. **Given** a local rule, **When** its admin updates and then deletes it, **Then** only the home namespace observes the revision and enforcement ends on deletion.

### User Story 2 - Apply defaults under platform controls (Priority: P1)

A team injects an egress sidecar, defaults resource requests and stamps cost-center and data-classification labels on its namespaces.

**Why this priority**: Teams need consistent defaults while platform owners retain control over security settings.

**Independent Test**: Submit a Pod and reconcile Namespace labels through the platform GitOps identity with both policy layers enabled.

**Acceptance Scenarios**:

1. **Given** platform defaults, **When** team mutation adds a sidecar, **Then** the team sees those defaults and every applicable validator sees the resulting Pod.
2. **Given** an authorized Namespace creation or update, **When** a team adds business labels, **Then** those labels persist if validation succeeds. Attempts to alter ownership or Pod Security levels through team mutation fail even during privileged reconciliation.
3. **Given** a final Pod that violates platform policy, **When** the team approves it, **Then** the platform denial still wins.

### User Story 3 - Use a hosted policy service (Priority: P2)

Claims admins select their own vendor credential or a shared platform subscription.

**Why this priority**: Teams can reuse existing compliance services without distributing tokens.

**Independent Test**: Exercise both credential sources against a regional service and inspect the review, team-visible diagnostics and audit record.

**Acceptance Scenarios**:

1. **Given** an authorized credential and destination, **When** the vendor redirects to an approved region, **Then** the region receives an authenticated review and its decision applies.
2. **Given** an unauthorized credential or destination, **When** delivery is attempted, **Then** no review or token reaches that destination and the call failure policy applies.

### User Story 4 - Diagnose and recover from outages (Priority: P1)

A developer identifies a failed check. An authorized on-call responder temporarily pauses the affected configuration.

**Why this priority**: Recovery must remain possible while the service is down.

**Independent Test**: Simulate a timeout alongside an independent denial, pause for 15 minutes and retry before and after expiry.

**Acceptance Scenarios**:

1. **Given** repeated timeouts, **When** the developer inspects the error and configuration, **Then** both identify the failing check and the configuration records a timeout event.
2. **Given** a valid pause, **When** a deployment is retried, **Then** the paused check stops blocking immediately, independent denials still apply and the check resumes automatically at expiry.

### Edge Cases

- Missing or empty team labels never group namespaces. A change of owner ends previous coverage before subsequent requests. Reusing a namespace name grants no inherited membership.
- Equal configuration names in different namespaces remain independently identifiable. Mixed scopes apply per entry.
- A fourth redirect, invalid review, missing credential or timeout is a call failure. An explicit denial remains binding even under Ignore.
- An invalid or excessive pause leaves enforcement unchanged. A failing team hook cannot prevent its own authorized pause or removal.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Offer namespaced `NamespacedValidatingWebhookConfiguration` (nvwc) and `NamespacedMutatingWebhookConfiguration` (nmwc) in `admissionregistration.k8s.io/v1alpha1` only. The alpha gate `NamespacedAdmissionWebhooks` defaults off. Enabling activates both admission stages. Disabling stops calls and hides the resources while retaining stored configurations for re-enablement without migration.
- **FR-002**: Aggregate create, update, patch and delete into admin and get, list and watch including status into view within existing grants. Support `kubectl create nvwc|nmwc` and describe for both. Read access alone grants no changes or pauses.
- **FR-003**: Accept the corresponding cluster webhook fields and validation for name, clientConfig, rules, matchPolicy, objectSelector, matchConditions, failurePolicy, timeoutSeconds, sideEffects and admissionReviewVersions, with reinvocationPolicy only for mutation. Add per-entry scope and optional clientConfig.authSecretRef. Reject namespaceSelector, unsupported scopes and entries unable to accept v1 reviews.
- **FR-004**: Reject more than ten entries per configuration or creations exceeding the combined namespace limit. Accept 1–30 seconds inclusive (default 10) and Fail (default) or Ignore. Fail blocks on call failure, Ignore continues with remaining checks. Neither overrides a rejection.
- **FR-005**: Namespace scope defaults to the home namespace alone. Team scope covers every current and future namespace with the same verified nonempty ownership label as the home namespace. Excluded namespaces neither supply nor receive team rules. Count distinct covered namespaces across entries.
- **FR-006**: Match rules, object selectors and conditions for all callers including CI, controllers, GitOps and system:masters. For Namespace CREATE and UPDATE use the proposed object's name and verified proposed membership. Exclude all other cluster-scoped operations. Order matching configurations by name, breaking ties by namespace then kind, preserving entry order.
- **FR-007**: Accept exactly one HTTPS URL or Service reference (namespace, name, path, port), including cross-namespace Services and external hosts. Verify destination identity using caBundle or system roots when omitted. Follow at most three HTTPS redirects within the original timeout, checking destination authorization at each hop.
- **FR-008**: Resolve authSecretRef by namespace (default home), name and key. Send the value as a bearer token only to authorized recipients. Support shared credentials in platform-policy without granting teams Secret read access. Reflect rotation within five minutes. Never expose credentials through configuration, status, errors, events or audit. Grant the service no API credentials.
- **FR-009**: Deliver standard admission.k8s.io/v1 reviews including userInfo, full object and oldObject where applicable, options and dryRun. Honor existing dry-run and side-effect rules. Full Secret contents require authorization for the recipient to receive that data.
- **FR-010**: Run cluster mutating webhooks and MutatingAdmissionPolicy before team mutations on the first pass. Honor IfNeeded reinvocation across both groups. Cluster and team validators and ValidatingAdmissionPolicy evaluate the final object. Preserve Pod Security Admission and all platform enforcement. Team changes cannot modify protected Namespace labels or override a platform denial.
- **FR-011**: Accept `admission.k8s.io/paused-until` as an RFC3339 timestamp at most 30 minutes ahead via authorized patch or `kubectl admission pause -n <ns> <config> --for=15m`. Skip only that configuration across its coverage until removal or expiry. Reject ambiguous names unless the kind is specified. Keep recovery subject to platform controls.
- **FR-012**: Prefix denials with `<namespace>/<config>/<webhook>` and show the safe status.message. For non-2xx or malformed responses show status and up to the first 1 KiB of safe response text. For connection, TLS and timeout failures identify the cause. Suppress sensitive content and provide a failure category when safe text is unavailable.
- **FR-013**: Expose status.coveredNamespaces as a count, lastCallTime and lastError using FR-012 diagnostics, clearing the error on subsequent success. Emit WebhookCallFailed or WebhookTimeout on consecutive failures of the same entry beginning with the second.
- **FR-014**: Publish metrics under `apiserver_admission_namespaced_webhook_` for `admission_duration_seconds` (namespace, config, webhook, type, rejected), `rejection_count` (namespace, config, reason) and `paused` (namespace, config).
- **FR-015**: Preserve requester identity and record allowed and mutated outcomes for each call under `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>`. Distinguish repeated calls without overwriting earlier outcomes. Omit team patches from audit annotations.
- **FR-016**: Operators can set `--namespaced-webhook-team-label` (team), `--namespaced-webhook-excluded-namespaces` (kube-system,kube-public,kube-node-lease) and `--namespaced-webhook-max-per-namespace` (10). Verify overrides replace defaults and lowering the limit preserves existing configurations while blocking further additions.

### Key Entities

- **Configuration** belongs to one namespace and groups validating or mutating entries, a shared pause deadline and observed status.
- **Webhook entry** defines coverage, matching criteria, destination, optional credential reference and failure behavior.
- **Team membership** links namespaces through one platform-recognized ownership value.
- **Admission review** represents one caller's proposed action. Its response permits, denies or proposes changes. Audit outcomes identify each participating check.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within two quarters Halvard reduces team-authored cluster policy submissions by at least 70% against the preceding two quarters and median submission-to-enforcement time falls below one working day.
- **SC-002**: Quillon enforces its former CI-only checks in 100% of payments namespaces. A 40-namespace trial requires one configuration and covers the first matching request in each new namespace.
- **SC-003**: At Parallax no deployment remains blocked by a webhook outage for over 15 minutes. Track platform incidents separately to identify cases requiring platform intervention.
- **SC-004**: For namespaces without applicable team hooks, added admission latency at the 99th percentile stays below 1 ms against a comparable disabled baseline.
- **SC-005**: In acceptance trials developers distinguish a denial, wrong path, expired credential and timeout without server logs. On-call admins recover from every simulated team outage without a platform ticket.
- **SC-006**: Isolation trials produce zero out-of-team deliveries, protected-label changes or bypassed platform denials across all tested caller types.

## Assumptions

- Where the PRD conflicts with G2 and G6, platform enforcement and tenant isolation take precedence. FR-011 narrows the proposed blanket pause. Platform outages still require a platform responder. Edit alone does not grant pause authority.
- Self-service labels express requested membership. Provisioning must confirm ownership independently before Team coverage applies, including on creation. The platform reserves ownership and Pod Security labels and authorizes team-wide administration through membership.
- Platform destination and data-sharing rules and credential-owner grants are prerequisites for delegated delivery. Grants bind the team, credential and approved recipients, including regional redirects. This narrows unrestricted forwarding and raw error disclosure while allowing preauthorized shared subscriptions without per-rule tickets.
- Retain long kind names and short aliases, one team value, a count instead of a namespace list, and per-call timeouts without a team latency budget. Limits combine both kinds. Repeated failures mean two consecutive failures.
- Alpha excludes a UI, namespaced CEL policies, multi-team lists and replacement of cluster policies. Beta timing and further policy types are separate decisions.
