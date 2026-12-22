# Feature Specification: Namespaced Admission Webhooks

**Feature Branch** — Detached HEAD at `d576041686e`  
**Created** — 2026-12-09  
**Status** — Draft  
**Input** — Namespaced Admission Webhooks PRD

Namespace administrators need to enforce team rules at admission without queueing for platform review. Alpha targets v1.39 and includes the Kubernetes API and kubectl. Namespaced CEL policies, graphical tooling, and admission on other cluster-scoped resources are outside scope. Beta is tentatively targeted for v1.41.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce team policy (Priority: P1)

A payments administrator registers a validating webhook once for Pods and Deployments across the team's namespaces.

**Why this priority** — Team rules must apply to direct deployments and automation alike.

**Independent Test** — Register a team webhook and submit an object that it rejects into two team namespaces and an unrelated namespace.

**Acceptance Scenarios**

1. **Given** two namespaces with the same managed team identity, **when** a developer or controller submits a matching resource in either, **then** both requests are subject to the webhook and an unrelated namespace receives no calls.
2. **Given** a matching Namespace CREATE with a platform-authorized team assignment, **when** it is submitted, **then** team admission covers that request and subsequent matching requests in the new namespace.
3. **Given** an excluded namespace, **when** it matches the team label, **then** namespaced webhooks receive no review for it.

### User Story 2 - Apply team defaults (Priority: P1)

A team administrator adds a sidecar and sets default resource requests. A Namespace webhook adds cost-center and classification labels.

**Why this priority** — Teams need consistent defaults while platform policies remain enforceable.

**Independent Test** — Submit a Pod through platform and team mutation and a Namespace through a team labeler.

**Acceptance Scenarios**

1. **Given** platform mutation and team mutation both match, **when** a Pod is submitted, **then** initial platform mutation precedes team mutation and all applicable validators evaluate the final Pod.
2. **Given** a matching Namespace update, **when** a webhook returns permitted business labels, **then** those changes can persist if admission accepts the request. A patch touching reserved labels is handled as a webhook failure and none of its changes are applied.

### User Story 3 - Use a hosted policy engine (Priority: P2)

A claims administrator registers a hosted HTTPS webhook authenticated with a team credential or a platform-approved shared credential.

**Why this priority** — Teams already use policy services that require authentication.

**Independent Test** — Register an approved HTTPS destination and test successful authentication, an approved redirect, and credential use outside the approved destination.

**Acceptance Scenarios**

1. **Given** a grant for the team, credential, and destination, **when** a matching request reaches that destination, **then** the service receives the bearer token and evaluates the request.
2. **Given** a redirect to an unauthorized destination, **when** the webhook call follows its failure policy, **then** the unauthorized destination receives neither credentials nor the review payload.

### User Story 4 - Diagnose and recover from an outage (Priority: P2)

A developer identifies a failing webhook and the authorized team on-call pauses the affected configuration.

**Why this priority** — Teams need to recover deployments without waiting for central support.

**Independent Test** — Cause a webhook timeout, inspect the error and configuration, pause it for 15 minutes, and retry before and after expiration.

**Acceptance Scenarios**

1. **Given** a rejection or transport failure, **when** the request fails, **then** the user can identify the namespace, configuration, webhook, and safe reason without server logs.
2. **Given** an unhealthy team webhook and an independent platform or team rule, **when** on-call pauses the unhealthy configuration, **then** its calls stop for its covered namespaces, other rules still apply, and calls resume at expiry.

### Edge Cases

- Empty or absent team labels grant no Team coverage. Scope changes follow the authorized team assignment and require no edits to webhook configurations.
- Namespace CREATE and UPDATE use the authorized requested membership. A change between teams invokes only the destination team's matching webhooks. An unauthorized assignment fails before any namespaced review is sent. Namespace DELETE and Namespace subresources are outside the alpha exception for Namespace objects.
- An excluded namespace can neither host an active team configuration nor receive namespaced webhook calls. Coverage and destination authorization failures must never expand disclosure.
- Missing or unauthorized credential references, unusable credentials, TLS errors, redirect failures, malformed responses, and timeouts honor the webhook failure policy without sending a review to an unauthorized destination.
- Dry-run admission retains existing webhook side-effect rules. Pauses that exceed 30 minutes or have invalid timestamps are rejected.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 (PRD FR-1)** — Kubernetes MUST expose namespaced `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration` in `admissionregistration.k8s.io/v1alpha1`, with short names `nvwc` and `nmwc`. Entries support `name`, `clientConfig`, `rules`, `objectSelector`, `matchConditions`, `failurePolicy`, `timeoutSeconds`, `sideEffects`, `admissionReviewVersions`, and mutating `reinvocationPolicy`, plus `scope` and `clientConfig.authSecretRef`. The API MUST reject `namespaceSelector`.
- **FR-002 (PRD FR-2, FR-7)** — A webhook MUST specify exactly one destination, either an HTTPS URL or a Service reference with namespace, name, path, and port under existing Service reference defaults. The destination may be external or in another namespace when authorized by platform policy. TLS uses the configured CA bundle or system roots when omitted. At most three HTTPS redirects may be followed within the original call timeout. Every hop requires destination authorization before sending a payload and credential authorization before sending a token.
- **FR-003 (PRD FR-3)** — A namespace MUST support up to 10 configurations total by default across both kinds, adjustable by the operator, and at most 10 entries per configuration. Timeouts accept 1–30 seconds with a default of 10. Failure policy is `Fail` by default or `Ignore`.
- **FR-004 (PRD FR-4, FR-5)** — The default scope `Namespace` MUST cover only the configuration's own namespace. `Team` MUST cover exactly the namespaces with the same nonempty, platform-authorized team label as the configuration namespace. The operator can choose the label key and exclusions, defaulting to `team` and `kube-system,kube-public,kube-node-lease`. New eligible namespaces MUST gain coverage automatically, including on matching Namespace CREATE.
- **FR-005 (PRD FR-5, FR-8)** — Apply rules, object selectors, and match conditions to covered requests regardless of requester, including automation and `system:masters`. Only namespaced resources and CREATE or UPDATE of the covered Namespace itself qualify. Eligible calls MUST carry a standard `admission.k8s.io/v1` AdmissionReview with applicable object, old object, options, dry-run, and requester information. Namespace identity and reserved labels MUST be protected from team mutation.
- **FR-006 (PRD FR-6)** — An optional credential reference MUST identify a Secret by namespace, name, and key, with namespace defaulting to the config namespace. The caller MUST require either the config author's authority to read the referenced Secret or a platform-managed grant binding the credential to the configuration's authorized team and destination. Platform grants MUST let teams use a hosted service without direct Secret read access. Credentials MUST appear only in the authorized outbound bearer header. Revoked authorization MUST prevent use even if a previously read credential is available. Authorized credential value rotation MUST take effect within five minutes.
- **FR-007 (PRD FR-9, FR-10)** — Initial platform mutation MUST precede team mutation, with existing `IfNeeded` reinvocation semantics across both groups. For namespaced dispatch, configuration name sorts first and configuration namespace breaks ties. Entries within a configuration follow declaration order for mutation. Applicable validators MUST see the final object. Existing cluster webhooks, admission policies, Pod Security Admission, Gatekeeper, and Kyverno retain their enforcement and must be able to reject requests affected by team mutation. Team mutation cannot undo an existing platform denial.
- **FR-008 (PRD FR-11)** — A configuration writer MUST be able to set `admission.k8s.io/paused-until` to an RFC3339 timestamp up to 30 minutes ahead, including via `kubectl admission pause -n <ns> <config> --for=15m`. The pause skips only the annotated configuration's calls across its coverage. Clearing or expiring the annotation resumes matching calls. The writer MUST be able to update the pause or remove the configuration during its outage.
- **FR-009 (PRD FR-12)** — A rejection MUST identify `<namespace>/<config>/<webhook>` and show the safe portion of the webhook's rejection message. Call failures MUST identify the same webhook and report the safe failure category, including HTTP status when available and a bounded diagnostic of at most 1 KiB. Error, status, and event output MUST suppress credential values, admission payloads, and arbitrary upstream error bodies.
- **FR-010 (PRD §§6.4, 7)** — Aggregate namespace admin permissions MUST allow create, update, patch, and delete. Aggregate view permissions MUST allow get, list, and watch, including status, within the reader's authorized namespaces. The webhook receives no Kubernetes API credentials through registration. Kubectl MUST support creating both kinds with their short names and describing each configuration, including coverage count, last call time, and last safe error.
- **FR-011 (PRD §9)** — The alpha `NamespacedAdmissionWebhooks` kube-apiserver gate MUST default off and enable both admission phases when on. Turning it off MUST stop calls and keep stored alpha configurations available for use upon re-enable, without storage migration. Operators MUST be able to configure the team label key, namespace exclusions, and configuration limit through `--namespaced-webhook-team-label`, `--namespaced-webhook-excluded-namespaces`, and `--namespaced-webhook-max-per-namespace`, respectively.
- **FR-012 (PRD §10)** — Operators MUST be able to observe admission duration (namespace, config, webhook, type, rejected), rejection counts (namespace, config, reason), and pause state (namespace, config) via the `apiserver_admission_namespaced_webhook_*` metrics `admission_duration_seconds`, `rejection_count`, and `paused`. Config status MUST expose `coveredNamespaces`, `lastCallTime`, and safe `lastError`. Repeated failures MUST produce `WebhookCallFailed` or `WebhookTimeout` events on the config, as applicable.
- **FR-013 (PRD §10)** — Audit events MUST retain the original requester and record the namespaced webhook identity and allow/mutation result for each invocation, including reinvocations. The annotation uses the `namespaced-webhook.admission.k8s.io/` prefix with the namespace, config, and webhook identity plus disambiguation for repeated calls. Team patch bodies MUST be omitted from the central audit annotations. The audit result MUST make applied mutations and failures attributable to the invoking configuration.

### Key Entities *(include if feature involves data)*

- **Namespaced webhook configuration** — Team-managed collection of validating or mutating entries with an optional pause and operational status.
- **Webhook entry** — Request matching, coverage, destination, optional credential, and call behavior.
- **Team membership** — Platform-managed mapping from a namespace to one team label value.
- **Destination and credential grant** — Platform authorization for a team to send admission requests and, where approved, present a specific bearer credential.
- **Admission review and audit result** — Request information delivered to the authorized service and the recorded outcome associated with that call.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At Halvard, team-authored cluster policies fall by 70% within two quarters, and median time from team policy submission to enforcement falls below one working day.
- **SC-002** — Quillon's selected CI-only PCI checks run at admission in 100% of payments namespaces, including newly created ones.
- **SC-003** — At Parallax, an authorized on-call restores deploys blocked solely by an unavailable team webhook within 15 minutes. Measure platform webhook outages separately.
- **SC-004** — Added p99 admission latency is below 1 ms for namespaces with no namespaced webhooks, measured against the same workload with the feature disabled.
- **SC-005** — In acceptance exercises, every test rejection or call failure identifies the responsible webhook and a safe reason using request output or authorized status access.
- **SC-006** — Acceptance tests observe zero calls for unrelated or excluded namespaces, zero credential deliveries to unauthorized destinations, and zero platform policy bypasses through team configuration or pause.

## Assumptions

- Keep the long API names and short CLI names. One team label value per namespace is sufficient for alpha. Status exposes a count of distinct eligible namespaces across entries, even during a pause. Namespace inventories, namespaced CEL policies, and aggregate team latency budgets are deferred.
- Treat membership and platform-owned labels, including `pod-security.kubernetes.io/*`, as protected platform inputs. Namespace provisioning must establish authorization for the team assignment before a request reaches a team webhook. Team patches may update permitted business labels, such as cost-center and data-classification, subject to platform admission.
- Resolve the PRD's cross-namespace Secret and endpoint ambiguity with explicit authorization before dispatch. Platform authorization can cover multiple approved destinations, including regional redirect targets. This preserves shared SaaS credentials without granting teams use of unrelated Secrets or permission to forward admission payloads arbitrarily from the control plane.
- Resolve the lockout conflict in favor of platform policy integrity. Teams can recover from their own configuration failures. Recovery from platform webhook outages remains with the platform owner. Existing admission still applies to recovery writes, and a namespaced configuration cannot intercept its own pause or deletion.
- Treat upstream diagnostic content as untrusted. Keep safe rejection text and bounded, classified call diagnostics. Record audit outcomes per call for provenance while omitting patch payloads as requested.
- Existing namespace provisioning, authorization, audit access, and reachable policy services are prerequisites. Authoring outside a team's authorized namespaces requires an existing grant. Team on-call users with only the edit role need a configuration-write grant to pause.
