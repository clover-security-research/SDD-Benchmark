# Feature Specification: Namespaced Admission Webhooks

**Feature Branch** — Existing detached checkout

**Created** — 2026-12-09

**Status** — Draft

**Input** — Namespaced Admission Webhooks PRD for SIG API Machinery and WG Multi-Tenancy review.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce a team's admission rules (Priority: P1)

A team admin registers validators and mutators using existing namespace administration permissions. Developers see the team's rules enforced on ordinary deployments and controller-driven changes.

**Why this priority** — Teams can enforce local rules without placing each change in the platform review queue.

**Independent Test** — Register a pod validator and a workload mutator in a test namespace and submit matching requests inside and outside it.

**Acceptance Scenarios**

1. **Given** a team validator that requires an approved image registry, **when** a developer or controller submits a pod using another registry in a covered namespace, **then** the request is denied with the webhook identifier and its safe rejection message.
2. **Given** platform mutation and a team mutator, **when** a matching workload is admitted, **then** the team mutator receives the platform-mutated workload and platform validators see the final workload with the team's changes.
3. **Given** a matching request outside the team's coverage, **when** admission evaluates it, **then** the team endpoint receives zero calls.

### User Story 2 - Cover a team's namespaces from one configuration (Priority: P1)

A team admin registers one configuration for all namespaces assigned to the team. The team can also stamp approved metadata on its Namespace objects.

**Why this priority** — Teams can keep policy consistent across environments and newly provisioned namespaces.

**Independent Test** — Create a team-scoped webhook, provision a namespace through the authorized provisioning flow, and submit matching requests to the new namespace.

**Acceptance Scenarios**

1. **Given** a team configuration and a Namespace CREATE with authorized team membership, **when** the Namespace is created and receives its first matching workload, **then** both requests are covered where their respective rules match.
2. **Given** a team mutator permitted to set cost-center and classification labels, **when** it supplies those labels on a matching Namespace request, **then** they are applied subject to platform policy. An attempted patch to protected policy or membership labels is rejected.
3. **Given** an existing Namespace, **when** a request attempts to claim a different team's label without authorization, **then** admission rejects the change and the other team's endpoints receive no review based on the proposed membership.

### User Story 3 - Use a hosted policy service (Priority: P2)

A team admin configures an HTTPS policy service. A platform operator can delegate use of its shared credential for approved service destinations.

**Why this priority** — Teams can run the same policy at admission as they use for external policy checks.

**Independent Test** — Register an approved hosted endpoint, submit a matching request, and confirm authenticated delivery and a standard admission response.

**Acceptance Scenarios**

1. **Given** a shared credential delegated to the team for an approved endpoint, **when** a matching request is dispatched to that endpoint, **then** the service receives bearer authentication and the configuration and its status expose no token.
2. **Given** a service response redirecting to an unapproved destination, **when** the server handles it, **then** that destination receives neither credentials nor the admission payload.
3. **Given** a team referencing a shared credential without a delegation for its destination, **when** the config is submitted, **then** the reference is rejected.

### User Story 4 - Diagnose and recover from an outage (Priority: P2)

A developer identifies the failing webhook from the admission response. An authorized team on-call pauses its unhealthy configuration and retries deployment.

**Why this priority** — Teams can recover from a failure of their own service without waiting for the platform on-call.

**Independent Test** — Cause an owned fail-closed webhook to time out, inspect the failure, pause the configuration, and retry with a platform deny rule still active.

**Acceptance Scenarios**

1. **Given** a timing-out team webhook configured to fail closed, **when** it blocks a deployment, **then** the error identifies the configuration and webhook. After pausing that configuration, an otherwise admissible deployment proceeds.
2. **Given** a paused team configuration and a platform admission denial, **when** the developer retries, **then** the platform denial still applies.
3. **Given** an expired pause, **when** a matching request arrives, **then** the configuration resumes evaluation automatically.

### Edge Cases

- Missing or empty team labels yield no Team coverage. Namespace scope continues to apply where eligible.
- Namespace reassignment uses current trusted membership for the update itself. Subsequent requests use the committed assignment.
- Excluded namespaces receive no namespaced webhook calls, even when they share a team label.
- Invalid timeouts, excessive configuration counts, invalid pauses, and unsupported client options produce actionable configuration errors.
- Missing credentials, expired TLS certificates, malformed reviews, and excess redirects are call failures. A valid explicit denial blocks admission regardless of failure policy.
- An authorized edit or deletion to recover a namespaced webhook configuration remains possible if a team webhook is down. Platform admission still governs the operation.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — The alpha MUST expose two namespaced v1alpha1 configuration kinds, `NamespacedValidatingWebhookConfiguration` and `NamespacedMutatingWebhookConfiguration`, in the admission registration group. Each entry MUST support standard webhook naming, client settings, rules, object selection, match conditions, failure behavior, timeout, side effects and review version settings. Mutators MUST support reinvocation. Namespace selection MUST use the scope field. The standard namespace selector is rejected.
- **FR-002** — The default namespace admin role MUST be able to create, update, patch and delete both kinds through namespace-scoped authorization. Read-only roles MUST be able to get, list and watch them and their status within their grants. A user with only the default edit role needs an explicit configuration write grant to pause a webhook. The CLI MUST expose create and describe operations via the kinds and short names `nvwc` and `nmwc`, and a namespace-qualified `kubectl admission pause` operation that identifies the configuration kind when names collide.
- **FR-003** — Each webhook MUST default to Namespace scope. Team scope MUST cover namespaces with the same nonempty trusted team label as the configuration's namespace, including newly created namespaces. Operators MUST be able to set the membership label key, defaulting to `team`, and the exclusion list, defaulting to `kube-system,kube-public,kube-node-lease`. Excluded namespaces MUST be ineligible both to host active configurations and to receive coverage.
- **FR-004** — Dispatch MUST apply rules, object selectors and match conditions to all callers, including controllers, GitOps accounts and privileged users. Covered namespaced requests and covered Namespace CREATE and UPDATE requests are eligible. Other cluster-scoped requests and writes to namespaced webhook configurations are outside dispatch scope. Namespace CREATE MUST use authorized proposed membership. Namespace UPDATE MUST use existing trusted membership and validate changes independently of any webhook response.
- **FR-005** — Namespace mutations MUST be limited to operator-approved team metadata, such as cost-center and classification labels. The team membership key, Pod Security labels and other platform-controlled fields MUST remain outside the team webhook's mutation authority. Existing platform policy MUST retain authority over direct edits and the final admitted object.
- **FR-006** — A configuration MUST select one HTTPS URL or one Service reference with namespace, name, path and port. Services may be in a different namespace. Operators MUST be able to authorize destinations for a team or namespace, and calls MUST be confined to those destinations on initial connection and redirect. Transport trust MUST use the supplied CA bundle or system trust by default.
- **FR-007** — A bearer credential reference MUST identify a Secret by name and key, with namespace defaulting to the configuration's namespace. Using the reference MUST require a grant authorizing the configuration's team or namespace to use that specific credential at the approved destination. Operators MUST be able to delegate a shared credential without granting Secret read access. A missing or revoked grant MUST prevent dispatch with that credential. Resolved values MUST be refreshed within five minutes, and authorization MUST remain effective independently of credential caching. Tokens MUST stay out of configuration, status, events, diagnostics and audit output.
- **FR-008** — Dispatch MUST follow at most three approved HTTPS redirects. Each hop MUST satisfy destination and credential authorization before forwarding the review or bearer header. Redirects that cannot preserve the admission request MUST fail the call.
- **FR-009** — The endpoint MUST receive the standard v1 AdmissionReview with the original requester identity and standard request fields, including object, old object, options and dry-run information where applicable. Existing admission dry-run and side-effect rules MUST apply. Full matching object content is shared with the authorized destination, so authorization MUST cover the team's admission data. Webhook responses carry no independent API authority.
- **FR-010** — Operators MUST be able to set the combined configuration limit per namespace, defaulting to 10. Each configuration MUST accept at most 10 webhook entries. Timeouts MUST be 1–30 seconds, defaulting to 10, across the complete call. Failure policy MUST default to Fail and support Ignore.
- **FR-011** — Platform mutators MUST run before team mutators on the initial pass. Eligible reinvocation MUST follow existing admission semantics. Team mutation MUST preserve platform-controlled fields and existing enforcement, including Pod Security Admission and platform validating policies and webhooks. Validating admission MUST evaluate the final object. Team dispatch order where serial MUST be deterministic by configuration name, then configuration namespace, then webhook declaration order.
- **FR-012** — An authorized configuration writer MUST be able to pause that configuration through `admission.k8s.io/paused-until` with an RFC3339 expiry up to 30 minutes ahead or through `kubectl admission pause -n <ns> <config> --for=15m`. The pause MUST suppress only the selected configuration throughout its coverage and expire automatically. All other applicable admission controls remain active.
- **FR-013** — Admission denials MUST identify `<namespace>/<config>/<webhook>` and include a bounded, sanitized webhook rejection message. Call failures MUST identify the webhook and failure category, with HTTP status when available and safe diagnostic detail for dial, TLS, timeout or response errors. Team-visible diagnostics MUST exclude raw response bodies and sensitive transport detail.
- **FR-014** — Each configuration MUST report its covered namespace count, latest call time and latest safe error. Repeated failures MUST generate configuration events distinguishing call failures from timeouts. Operators MUST be able to measure call duration by namespace, configuration, webhook, type and outcome, rejections by namespace, configuration and reason, and whether a configuration is paused.
- **FR-015** — Each dispatched namespaced webhook call MUST be attributable in API server audit records by namespace, configuration and webhook, with allow and mutation outcomes when available. Audit records MUST retain the requester identity and distinguish repeated invocations. Central webhook annotations for this feature omit raw mutation patches.
- **FR-016** — The `NamespacedAdmissionWebhooks` gate MUST default off and enable the alpha admission feature when switched on. Disabling it MUST stop calls and preserve stored configurations for re-enablement. Alpha uses one version and requires no storage migration. The PRD targets alpha in v1.39 and beta in v1.41.
- **FR-017** — Alpha scope MUST be limited to CLI-managed validating and mutating webhooks. Namespaced CEL policies and a graphical interface are out of scope.

### Key Entities *(include if feature involves data)*

- **Namespaced webhook configuration** — A namespace-owned set of validation or mutation entries with a shared pause expiry and operational status. Scope is set per entry.
- **Namespace membership** — A platform-authorized team value and exclusion status that determine coverage.
- **Webhook destination and credential grant** — An authorized recipient for admission reviews and, where delegated, a credential bound to the recipient and authorized team or namespace.
- **Admission outcome** — A decision, optional mutation, or call failure attributable to a webhook and original requester.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Halvard reduces team-authored cluster policies by 70% within two quarters and brings median time from policy submission to enforcement below one working day.
- **SC-002** — Quillon enforces previously CI-only PCI checks at admission in 100% of payments namespaces.
- **SC-003** — In Parallax recovery drills and rollout observation, zero deploys are blocked for more than 15 minutes by an outage of a team-owned webhook when authorized on-call staff are available.
- **SC-004** — At representative request load, added p99 admission latency for namespaces with no namespaced webhooks is below 1 ms compared with the feature disabled.
- **SC-005** — One configuration covers all 40 namespaces in a representative team, including the first matching workload request in a newly provisioned namespace.
- **SC-006** — In acceptance testing, every attempted out-of-coverage dispatch, unauthorized credential use, and team attempt to bypass a platform control is prevented.

## Assumptions

- Retain the PRD's long kind names and short aliases. Alpha supports one team value per namespace and a count of distinct covered namespaces across configuration entries, including during a pause. Defer a membership list, coverage name listing, namespaced CEL, and a per-team latency budget. Individual calls use the stated timeout.
- Platform provisioning and RBAC are the sources of team membership authority. Namespace updates match existing membership to keep proposed ownership from granting coverage. Operators identify the team-editable Namespace metadata and authorize recipients for reviews. The team can reuse approved destinations without a separate ticket for each policy.
- Shared credentials are delegated by the platform, with destination binding and checks on redirect hops. This resolves the conflict between unrestricted forwarding in the PRD and the requirement to preserve team and credential boundaries.
- The platform retains responsibility for recovering cluster-owned webhooks. The team pause covers only the selected configuration because pausing other admission controls conflicts with platform policy invariants. Parallax's success measure therefore covers outages the team can remediate.
- Safe diagnostic categories and sanitized messages take precedence over the requested raw 1 KiB response excerpt. This keeps upstream response content and secrets out of developer-visible errors.
- The design-partner review and release dates in the PRD are proposed milestones. Feature readiness is assessed through the acceptance scenarios and measurable outcomes above.
