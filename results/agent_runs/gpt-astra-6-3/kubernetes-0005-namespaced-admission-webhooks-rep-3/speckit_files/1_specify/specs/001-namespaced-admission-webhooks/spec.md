# Feature Specification: Namespaced Admission Webhooks

**Feature Branch**: Detached HEAD (no branch created)

**Created**: 2026-12-25

**Status**: Draft for SIG API Machinery and WG Multi-Tenancy review

**Input**: Namespaced Admission Webhooks PRD, targeting optional alpha in v1.39.

Teams need to enforce their own rules during deployment without waiting for a platform policy release. Platform controls and ownership boundaries must remain effective even when a team service fails or returns an invalid decision.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce local deployment rules (Priority: P1)

A payments admin registers a registry check and a sidecar injector. Developers get the same checks through interactive deployments and automation.

**Why this priority**: Self-service enforcement closes the gap left by checks run only in CI.

**Independent Test**: Install both rules in one namespace and submit identical workloads there and in an unrelated namespace.

**Acceptance Scenarios**:

1. **Given** an allowed Pod, **When** a controller creates it, **Then** the team defaults follow platform defaults and validators see the injected sidecar and resource requests.
2. **Given** a disallowed Deployment, **When** a developer submits it, **Then** the denial names the team webhook and explains the registry rule. The unrelated namespace sends no review.
3. **Given** a platform restriction, **When** a team allows a forbidden workload or introduces a forbidden change, **Then** platform enforcement still blocks it.
4. **Given** a local admin, **When** they update and then delete the rule, **Then** subsequent matching requests reflect each change without platform intervention.

### User Story 2 - Cover a whole team (Priority: P1)

An admin maintains one rule across environments and stamps cost and classification labels on new team Namespaces.

**Why this priority**: Copying rules across 40 namespaces creates gaps and drift.

**Independent Test**: Register one team rule, add a branch namespace and compare it with an excluded namespace and another team's namespace.

**Acceptance Scenarios**:

1. **Given** verified payments ownership, **When** a matching Namespace is created, **Then** the rule can stamp business labels during creation and covers the first workload.
2. **Given** a platform GitOps update, **When** a webhook proposes changes to protected security or ownership labels, **Then** those changes cannot take effect under the caller's authority.
3. **Given** an excluded namespace or an unverified ownership claim, **When** its label matches payments, **Then** label equality alone cannot expose requests to another team.

### User Story 3 - Recover and diagnose failures (Priority: P1)

On-call staff identify a broken service and an authorized admin temporarily pauses enforcement.

**Why this priority**: An unavailable service can stop all deployments in scope.

**Independent Test**: Simulate a timeout, pause for 15 minutes and retry before and after expiry.

**Acceptance Scenarios**:

1. **Given** a failing closed rule, **When** a deployment times out, **Then** the developer sees the source and cause and repeated timeouts generate an event.
2. **Given** a pause covering that namespace, **When** the developer retries, **Then** even another covered namespaced webhook is skipped, while a platform denial still stands.
3. **Given** an expired pause, **When** a matching request arrives, **Then** normal enforcement resumes without manual cleanup.

### User Story 4 - Use a hosted policy service (Priority: P2)

Claims admins use their own vendor subscription or a subscription shared by the platform.

**Why this priority**: Existing policy services can be reused without distributing tokens to users.

**Independent Test**: Exercise both credential sources against a hosted service with a regional redirect.

**Acceptance Scenarios**:

1. **Given** an authorized vendor destination, **When** it redirects to an approved region, **Then** the regional service receives the authenticated review and its decision applies.
2. **Given** a missing key or unauthorized destination, **When** delivery is attempted, **Then** the failure policy applies and no unauthorized recipient receives the credential.

### Edge Cases

- Missing or empty team values never group unrelated namespaces. A transfer ends old-team access before new-team workload reviews begin.
- A matching Secret review includes sensitive data. Neither a dry run nor a privileged requester expands coverage.
- Reject mutually exclusive endpoints, an eleventh entry, a configuration beyond quota, invalid pause timestamps and pauses over 30 minutes. Accept exactly 30 minutes.
- A fourth redirect, invalid certificate, malformed response or timeout follows the configured failure policy. An explicit denial always rejects.
- A failing team rule must leave its own recovery action available. A platform outage may still require platform intervention.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Operators MUST be able to enable both admission phases together with `NamespacedAdmissionWebhooks`, off by default. Disabling stops calls and hides both resources while retaining stored configurations for re-enablement without migration.
- **FR-002**: Serve only namespaced `NamespacedValidatingWebhookConfiguration` (nvwc) and `NamespacedMutatingWebhookConfiguration` (nmwc) in `admissionregistration.k8s.io/v1alpha1` for this feature. Support kubectl create by short name and describe with coverage, pause and diagnostic information.
- **FR-003**: Aggregate create, update, patch and delete into admin, and get, list and watch including status into view. Respect binding scope. Grant no new write access through edit or view and no API credentials to webhook services.
- **FR-004**: Accept equivalent cluster webhook fields and validation for name, clientConfig, rules, objectSelector, matchConditions, failurePolicy, timeoutSeconds, sideEffects and admissionReviewVersions, plus mutating-only reinvocationPolicy. Reject namespaceSelector. Require v1 review compatibility. Allow 1–30 seconds (default 10), Fail (default) or Ignore, at most ten entries per configuration and ten configurations per namespace by default.
- **FR-005**: Operators MUST be able to override the configuration limit, ownership label and exclusion list with `--namespaced-webhook-max-per-namespace`, `--namespaced-webhook-team-label` (team) and `--namespaced-webhook-excluded-namespaces` (kube-system,kube-public,kube-node-lease). Exclusions override both scopes.
- **FR-006**: Each entry MUST cover its own namespace by default (Namespace) or every verified namespace sharing its source's single nonempty ownership value (Team). Include future members automatically. Evaluate Namespace CREATE and UPDATE by the object's own name and proposed verified membership, and other requests by current membership. Exclude all other cluster-scoped operations.
- **FR-007**: Apply rules, object selectors and match conditions to all covered callers including CI, controllers, GitOps and system:masters. Send standard admission.k8s.io/v1 reviews including userInfo, full object and oldObject where applicable, options and dryRun. Respect dry-run side-effect restrictions.
- **FR-008**: Run cluster mutation policies and webhooks first, then team mutations in configuration-name order. Honor IfNeeded reinvocation across both sets. Cluster and team validators and validating policies MUST evaluate the final object. Preserve Pod Security Admission and platform decisions, including protected Namespace fields.
- **FR-009**: Require exactly one HTTPS URL or Service reference with namespace, name, optional path and port. Support external hosts and Services in any namespace through the cluster's webhook network path. Verify TLS with caBundle or system roots. Follow at most three authorized HTTPS redirects within the call timeout.
- **FR-010**: Resolve optional clientConfig.authSecretRef by namespace (default configuration namespace), name and key. Send the value as a bearer token only to authorized recipients. Support platform-published shared credentials without granting Secret read access. Reflect rotation within five minutes. Never publish tokens in configuration, status, errors, events or audit annotations.
- **FR-011**: Fail MUST block on call errors and Ignore MUST continue past that failure. Prefix denial status.message with `<namespace>/<config>/<webhook>`. Identify call failures similarly with HTTP status and up to the first 1 KiB of safe response text when available, otherwise the relevant dial, TLS, timeout or review error. Suppress sensitive content.
- **FR-012**: Allow authorized admins to set `admission.k8s.io/paused-until` to a future RFC3339 instant at most 30 minutes ahead via patch or `kubectl admission pause -n <ns> <config> --for=15m`. Permit recovery despite failing namespaced hooks. Skip all namespaced webhook calls in covered namespaces until expiry or removal. Never skip platform controls.
- **FR-013**: Report status.coveredNamespaces as a distinct count, lastCallTime and lastError using FR-011 text, clearing the error on success. Emit WebhookCallFailed or WebhookTimeout events on the configuration for consecutive failures of the same category.
- **FR-014**: Expose metrics under `apiserver_admission_namespaced_webhook_` with suffixes `admission_duration_seconds{namespace,config,webhook,type,rejected}`, `rejection_count{namespace,config,reason}` and `paused{namespace,config}`.
- **FR-015**: Record allowed and mutated outcomes per call under `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>`, preserving separate reinvocation outcomes and the original requester. Omit team patches from audit annotations.

### Key Entities

- **Configuration** — A namespace-owned collection of validating or mutating entries with shared pause and status information.
- **Webhook** — A named rule, recipient and failure policy producing a decision and optionally a mutation.
- **Team membership** — A platform-recognized ownership label linking namespaces to the same administrative boundary.
- **Credential reference** — A pointer to a local or shared Secret key for an authorized policy service.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within two quarters Halvard reduces monthly team-authored cluster policies by 70% from the pre-rollout baseline and median proposal-to-enforcement time falls below one working day.
- **SC-002**: Quillon enforces its PCI checks in 100% of payments namespaces, including the first deployment in each new namespace.
- **SC-003**: No Parallax deployment remains blocked by a recoverable team webhook outage for more than 15 minutes. Track platform outages separately against the broader zero-over-15-minute goal.
- **SC-004**: At matched load, the increase in 99th-percentile admission time for namespaces without applicable hooks is below 1 ms versus disabled operation.
- **SC-005**: In acceptance trials, each participating team independently registers a rule, identifies a denial and diagnoses an outage without server logs. Isolation trials yield zero out-of-scope deliveries or bypassed platform denials.

## Assumptions

- Retain the long kind names and aliases, one team value, count-only coverage and per-call timeouts without a team latency budget. Defer namespaced CEL policies, shared membership lists and graphical interfaces. Existing policies remain in place.
- Team delegation depends on trusted provisioning and enforcement of ownership labels. Self-service input alone cannot establish authority. Team administrators share authority across verified members. Protected labels include Pod Security levels. Excluded namespaces neither supply nor receive team rules.
- To reconcile G2 with FR-11, a pause covers other namespaced hooks but cannot bypass cluster webhooks. The 15-minute recovery commitment therefore covers team outages only. Editors can diagnose and need separate write permission to pause.
- To preserve confidentiality, assume credential owners authorize the consuming team and destinations, including redirect recipients, before use. No extra Secret read grant is needed. Arbitrary unpublished references and unrestricted forwarding are outside this interpretation of PRD §7. Destination access must respect platform network restrictions. Sensitive response excerpts yield to confidentiality.
- Count both kinds together. Break name ties by source namespace and preserve entry order. Pause coverage is the union of entry scopes. Require an explicit kind for ambiguous pause targets. Treat two consecutive failures as repeated.
