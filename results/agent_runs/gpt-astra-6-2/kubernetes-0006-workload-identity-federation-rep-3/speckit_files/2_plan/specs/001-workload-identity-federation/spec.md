# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft for SIG Auth review  
**Input**: Namespaced Workload Identity Federation PRD, targeting Kubernetes v1.39 alpha

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Deploy from a trusted branch (Priority: P1)

The claims-api admin trusts the main branch of one GitHub repository to deploy as the team's existing deployer. The workflow presents a fresh CI credential directly to Kubernetes.

**Why this priority**: This removes the stored kubeconfig and the platform ticket from a team's normal deployment path.

**Independent Test**: With federation enabled, configure trust, remove the stored credential, and deploy from main.

**Acceptance Scenarios**

1. **Given** a federation for subject `repo:vantor/claims-api:ref:refs/heads/main`, **when** that workflow presents a valid token, **then** it can perform the deployer's authorized operations and receives an authorization denial for operations outside its grants.
2. **Given** the same trust, **when** a workflow on a different branch presents its token, **then** federation declines authentication.
3. **Given** two clusters configured for this workflow, **when** the team changes only the server destination, **then** the same audience request works on both.

### User Story 2 - Trust a build cluster (Priority: P1)

A runtime team accepts job credentials issued by its dedicated build cluster.

**Why this priority**: This removes the scheduled copying of credentials between clusters.

**Independent Test**: Configure the build issuer and its certificate authority, then present a build ServiceAccount token issued for the runtime team's chosen audience.

**Acceptance Scenarios**

1. **Given** a dedicated issuer and an empty subject list, **when** two distinct build jobs present valid tokens, **then** both become the configured runtime ServiceAccount.
2. **Given** an authenticated job, **when** its runtime ServiceAccount is deleted, **then** its previous identity ceases to work within 60 seconds, including during a GitOps sync.

### User Story 3 - Onboard teams to central CI (Priority: P2)

Delivery Platform manages one trust policy per GitHub organization in ci-system. Each product team decides which workflow may use its deployer.

**Why this priority**: Central ownership avoids duplicating issuer configuration across 100 or more teams.

**Independent Test**: Configure two product teams with distinct subjects and deployers, plus a third namespace with a deployer that has never opted in.

**Acceptance Scenarios**

1. **Given** the first team's consent, **when** its workflow authenticates, **then** it receives that team's deployer identity without granting Delivery Platform administrative rights there.
2. **Given** the second team's different subject and the third team's lack of consent, **when** the first workflow requests access, **then** neither other deployer is available to it.

### User Story 4 - Use existing group grants (Priority: P2)

A team uses an approved internal issuer to reuse its existing oidc-prefixed group bindings.

**Why this priority**: Teams can retain reviewed permissions when moving CI trust out of control-plane configuration.

**Independent Test**: Present two tokens for the same subject with different memberships and inspect their effective permissions.

**Acceptance Scenario**: **Given** an approved issuer, mapping and group grant, **when** a token carries that membership, **then** the grant applies. A subsequent token without that membership does not receive the grant.

### User Story 5 - Diagnose and audit a deployment (Priority: P2)

Developers inspect issuer and target readiness after a 401. Auditors trace successful requests to the trust policy that admitted them.

**Why this priority**: Teams need to distinguish an unreachable issuer from a missing account without control-plane log access.

**Independent Test**: Introduce a discovery failure, restore connectivity, authenticate, and compare describe, whoami and audit output.

**Acceptance Scenario**: **Given** a discovery HTTP error, **when** a developer describes the federation, **then** they see the failing endpoint, status and diagnostic context. After recovery the successful subject appears in status and the request's audit identity names the federation.

### Edge Cases

- A fresh token with familiar claims must independently satisfy all checks. Changed groups, expiry or a failed signature must affect that request even during a burst.
- Equal creation timestamps have a stable tie-breaker. An unavailable issuer or missing target cannot win selection. An accepted operator identity always wins.
- A recreated ServiceAccount has a new UID. Its predecessor's cached identity and cross-namespace consent cannot carry over.
- The shared default audience permits reuse across trusting clusters. Teams requiring isolation configure a unique audience and request it explicitly.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Serve the namespaced resource `authentication.k8s.io/v1alpha1 WorkloadIdentityFederation` (short name `wif`) only with the alpha gate `WorkloadIdentityFederation` enabled. Default it off. Disabling it or downgrading must leave stored policies inert and stop federation authentication.
- **FR-002** — Require an HTTPS issuer URL. Support optional HTTPS discoveryURL and PEM certificateAuthority with structured authentication issuer semantics. Allow independent federations to name the same issuer. Invalid URLs, CA data and invalid policy expressions must produce field-specific errors.
- **FR-003** — An absent or empty audiences list accepts `kubernetes.io/workload-identity`. A nonempty list accepts any listed audience. An absent or empty subjects list accepts any subject from that issuer. Otherwise compare exact strings or prefixes with a single terminal wildcard. Reject empty entries and wildcards elsewhere.
- **FR-004** — Require serviceAccountRef.name to be a DNS label. Default its namespace to the federation's namespace. For a foreign target require explicit target-owner consent naming the federation, deployer and permitted subject scope. An ordinary RoleBinding controls permissions after authentication and alone conveys no such consent.
- **FR-005** — Support optional claimValidationRules and groups and extra claimMappings with the applicable field, prefix, expression and CEL validation semantics of structured authentication. Reject username and UID mappings. Cluster operators must authorize issuer trust settings and the range of groups and extra keys a tenant may assert before external attributes can confer privileges. Reject reserved system groups and keys and collisions with authoritative identity fields.
- **FR-006** — Try federation only after existing authenticators decline. Consider matching issuer and audience in ascending creation time, breaking ties by UID, and use the first fully passing federation. Verify the presented token's signature against trusted issuer keys, issuer, expiry, not-before and issued-at times (60 seconds of skew), audience, subject, validation rules and target eligibility. Require expiry and a nonempty subject. Malformed claims or mapping failures cannot produce a partial identity.
- **FR-007** — Return `system:serviceaccount:<namespace>:<name>`, the live account UID, and groups `system:serviceaccounts`, `system:serviceaccounts:<namespace>` and `system:authenticated`, plus permitted mapped attributes. Set extra `authentication.k8s.io/federation` to the federation's namespace/name and `authentication.kubernetes.io/credential-id` to `JTI=<jti>` when the token has a JTI. Apply ordinary authorization, audit, Pod Security and quota behavior.
- **FR-008** — Discover keys through the issuer's standard discovery endpoint or its configured override. Refresh discovery and keys every ten minutes and support rate-limited refresh for unknown signing keys. Equivalent issuer, discovery and CA settings share refresh traffic. Distinct trust settings must remain isolated. Support HTTPS redirects and public or operator-permitted internal issuers, including Service DNS. Apply operator destination and TLS policy to discovery, key endpoints and every redirect hop.
- **FR-009** — Any authentication reuse must be bound to the exact verified credential, current policy, requested audiences and target UID, and bounded by credential validity. Invalidate on federation change or deletion, consent withdrawal and ServiceAccount deletion. Stop accepting the revoked identity across all serving instances within 60 seconds. A missing account cannot authenticate, including one previously observed.
- **FR-010** — Publish IssuerReady for discovery and key readiness and ServiceAccountFound for target existence. For a failed fetch show the sanitized URL and HTTP status with up to 1 KiB of safe diagnostic response text, or the dial/TLS error. Suppress sensitive or untrusted-to-disclose content and identify the failure stage even when the body is withheld. Update all policies using the affected issuer settings.
- **FR-011** — Maintain the latest 20 distinct successfully authenticated subjects per federation, newest first, with last-seen time. Repeated successes update one entry. Failures add none. Describe must show spec, conditions and recent subjects. Only the control plane may write observed status.
- **FR-012** — Support `kubectl create workloadidentityfederation NAME --issuer=ISSUER --service-account=NAME` (also `create wif`) with optional subject and audience flags. Expand github to https://token.actions.githubusercontent.com and gitlab to https://gitlab.com. Accept explicit issuer URLs. Direct bearer requests, TokenReview respecting requested audiences, SelfSubjectReview and kubectl auth whoami must agree on identity. Audit successful federated calls with their account and federation extra, and record federation writes normally.
- **FR-013** — Aggregate create/update/patch/delete permissions into admin and get/list/watch into admin, edit and view within their ordinary scopes. Preserve existing ServiceAccount and RoleBinding permissions. Enforce `--workload-identity-federation-max-per-namespace` (default 50), including concurrent creates. Exceeding the limit rejects the additional create with the limit identified. Expose `--workload-identity-federation-cache-ttl` (default 15m) as an upper bound subject to FR-009.
- **FR-014** — Expose `apiserver_federation_authentication_total{result}` distinguishing success, cache_hit, no_match and invalid, `apiserver_federation_issuer_fetch_total{result}`, `apiserver_federation_issuer_fetch_duration_seconds` and `apiserver_federation_cache_entries`. Operators must be able to distinguish fetch failures from token rejection without per-subject metric labels.

### Key Entities

- **Federation** — A namespace-owned trust policy identifying an issuer, acceptable credentials, target account and optional claim rules.
- **Issuer** — The external authority signing workload credentials. Its discovery endpoint, certificate trust and signing keys establish how the cluster recognizes it.
- **ServiceAccount** — The existing Kubernetes identity whose namespace, name and UID identify the workload locally. Its owner controls cross-namespace consent.
- **Observed status** — Readiness and bounded subject history visible to readers of the federation. Audit events provide the per-request record.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — A namespace admin completes a first deployment from the trusted branch with zero platform tickets, control-plane restarts or stored long-lived credentials. An untrusted branch fails the same exercise.
- **SC-002** — At 1,000 federated requests per second per API server, the increase in p99 request latency is at most 2 ms against an equivalent authenticated workload performing the same operations. Include fresh credentials for repeated subjects in the measured workload.
- **SC-003** — Within 60 seconds of deleting either federation or account, zero previously accepted tokens obtain the revoked identity on any serving instance.
- **SC-004** — A developer distinguishes a discovery HTTP error, a TLS failure and a missing target in three separate exercises using namespace-readable status alone. An auditor can identify the account and federation for every successful test request.
- **SC-005** — One unchanged audience setting works across 140 opted-in clusters. One central organization policy supports at least 100 explicitly onboarded teams, with each test workflow receiving only its intended account.

## Assumptions

- The singular serviceAccountRef describes one target by default. For central CI, each destination team records the central federation and its subject restriction on its own deployer during onboarding. This extends the PRD's onboarding contract without giving the CI team writes in product namespaces. An explicit foreign namespace selects only that consenting target. For multi-team use, matching consents for the configured account name must select exactly one foreign target per subject. Ambiguous local/foreign or foreign/foreign matches fail closed.
- The current-account and 60-second revocation goals take precedence over the proposed 24-hour GitOps grace. Recovery resumes against the recreated account's UID once its applicable trust and permissions are present.
- Fresh credentials require independent verification even when subjects repeat. The latency target is a release acceptance test. Operator-approved mapped groups can extend ordinary account grants, as requested by the group-binding story. Issuer and group approval must precede that delegation.
- Internal discovery requires operator-approved reachability. Namespace-visible errors may include safe excerpts from approved issuers. Unclassified response bodies are withheld. A missing optional JTI yields no credential-id entry.
- Retain the proposed WorkloadIdentityFederation name. Use explicit subjects in alpha and defer repo/branch shortcuts. Keep recent subjects in status with coalesced updates visible within one minute. Use deletion for incident response and defer a pause field.
- Alpha targets v1.39, with beta targeted for v1.41. Availability depends on an enabled cluster, reachable OIDC issuer, an existing target and applicable permissions. Human SSO, token exchange, a graphical UI and publication of the separate CI action are outside this repository feature. Existing structured authentication and bound ServiceAccount tokens retain their current behavior.
