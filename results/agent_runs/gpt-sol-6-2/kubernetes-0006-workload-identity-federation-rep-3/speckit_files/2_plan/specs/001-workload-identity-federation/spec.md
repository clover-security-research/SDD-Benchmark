# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: Detached checkout

**Created**: 2026-12-09

**Status**: Draft

**Input**: Namespaced Workload Identity Federation PRD for SIG Auth review

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Deploy from CI with a short-lived credential (Priority: P1)

A namespace admin trusts the main branch of a CI repository to deploy as the namespace's deployer ServiceAccount.

**Why this priority**: Teams can remove stored deployment credentials and manage trust without a control-plane change.

**Independent Test**: Configure GitHub Actions trust in two enabled clusters and use the same audience and workflow logic against both, changing only the destination.

**Acceptance Scenarios**:

1. **Given** a trust for the main branch and a deployer with read access, **when** CI presents a valid matching token, **then** it can read the authorized resource and receives an authorization denial for an ungranted write.
2. **Given** the same trust, **when** CI presents a token for another branch or audience, **then** that federation rejects it.
3. **Given** a working deployment credential, **when** the federation or its ServiceAccount is deleted, **then** that trust stops granting access on every API server within 60 seconds.

### User Story 2 - Centralize CI trust with product team consent (Priority: P2)

The CI platform team manages organization trust from its own namespace. Each product team explicitly opts its deployer into a specific federation.

**Why this priority**: Product teams can delegate issuer configuration while retaining control of who can act as their deployer.

**Independent Test**: Use a CI admin with rights only in ci-system and two product namespaces, one opted in and one with only a deployer and RoleBinding.

**Acceptance Scenarios**:

1. **Given** a product team has granted consent for the specific federation and deployer, **when** CI presents a valid token scoped to that destination, **then** it acts as that deployer.
2. **Given** a deployer and RoleBinding without federation consent, **when** the CI team references that deployer, **then** the reference grants no access.
3. **Given** consent has been withdrawn, **when** CI reuses a previously accepted token, **then** the withdrawn grant stops authorizing access within 60 seconds.

### User Story 3 - Deploy from a build cluster (Priority: P2)

A runtime namespace admin accepts short-lived ServiceAccount tokens from an approved build-cluster issuer.

**Why this priority**: Build jobs can deploy without a system that copies credentials between clusters.

**Independent Test**: Configure an internally reachable build-cluster issuer and use a token issued for the destination audience.

**Acceptance Scenarios**:

1. **Given** an approved build issuer and an existing runtime deployer, **when** a Job presents a valid token meeting the runtime trust rules, **then** the request uses the runtime deployer's identity.

### User Story 4 - Reuse approved group bindings (Priority: P2)

A namespace team maps issuer claims to approved Kubernetes groups so existing group bindings can apply to deployments.

**Why this priority**: Teams can reuse existing access policies for CI.

**Independent Test**: Apply an approved group mapping and verify access through an existing binding for that group.

**Acceptance Scenarios**:

1. **Given** a valid token and an approved mapping, **when** federation succeeds, **then** the caller receives the mapped group and retains the deployer's username and UID.
2. **Given** a mapping that could grant a reserved or unapproved group, **when** the federation evaluates it, **then** it cannot grant that group or authenticate through that mapping.

### User Story 5 - Diagnose and audit federation (Priority: P3)

Developers inspect issuer and ServiceAccount status. Auditors can identify requests made through a federation.

**Why this priority**: Teams can resolve common setup failures without API server logs, and auditors can attribute pipeline activity.

**Independent Test**: Inspect an unhealthy federation, fix its issuer configuration, authenticate, and inspect the resulting identity and audit event.

**Acceptance Scenarios**:

1. **Given** a discovery or TLS failure, **when** a developer describes the federation, **then** the condition reports the failed operation and a safe diagnostic.
2. **Given** 21 different subjects authenticated successfully, **when** an authorized reader inspects status after it is published, **then** only the 20 most recently seen distinct subjects and their last-seen times appear.
3. **Given** a federated request, **when** the caller checks their identity or an auditor reviews the request, **then** both see the ServiceAccount identity and federation identifier.

### Edge Cases

- Operator-configured authentication wins whenever it accepts the credential. If several federations qualify, the oldest passing federation wins, with namespace and name breaking timestamp ties.
- A fresh token with previously seen issuer, audience and subject claims must pass the same checks as any other fresh credential.
- Recreating a ServiceAccount with the same name yields a different identity. The previous UID and any cross-namespace consent tied to it remain invalid.
- An issuer can rotate signing keys or become unavailable. Status reflects the failure and unverifiable credentials fail authentication.
- A failed candidate can be followed by another eligible candidate. Revocation applies to the removed grant and does not revoke an independent valid grant.
- With the gate disabled or on downgrade, stored federation objects confer no authentication and the federation resource is not served.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** The kube-apiserver MUST serve the namespaced `WorkloadIdentityFederation` resource in `authentication.k8s.io/v1alpha1`, with short name `wif`, only when the alpha feature gate `WorkloadIdentityFederation` is enabled. The gate defaults off for the v1.39 alpha target.
- **FR-002** Each federation MUST require an HTTPS issuer URL and support optional discovery URL and PEM certificate authority with structured authentication issuer semantics. Multiple federations may share an issuer. Issuer discovery and keys MUST be refreshed every ten minutes and on encountering an unknown signing key, subject to bounded refresh rates. Approved HTTPS redirects and internal issuer addresses MUST work within operator-authorized destinations and trust settings for every discovery and key fetch.
- **FR-003** Each federation MUST accept configured audiences or default to `kubernetes.io/workload-identity` when omitted or empty. Its subject rules MUST support nonempty exact values or a nonempty prefix followed by a single trailing wildcard. An empty rule list accepts any valid subject from the issuer.
- **FR-004** Each federation MUST reference a ServiceAccount by DNS-label name and optional namespace, defaulting to the federation namespace. A federation MUST have one target. Cross-namespace use requires explicit consent from the target namespace for the specific federation and current ServiceAccount UID. Destination-specific audiences MUST disambiguate grants for different ServiceAccounts served by central CI.
- **FR-005** Federation MUST evaluate token signatures, issuer, time claims with 60 seconds of skew, audience, subject, and configured claim validation rules before accepting a credential. Reused verification results MUST remain bound to the verified credential, current trust configuration and ServiceAccount identity, and MUST honor token validity and revocation deadlines.
- **FR-006** Federation MUST run after operator-configured authenticators. For a matching issuer and audience it MUST consider eligible federations in creation order, breaking ties by namespace and name, and accept the first passing grant.
- **FR-007** Successful authentication MUST produce the existing ServiceAccount username, UID and standard groups, plus approved mapped groups and extra fields. The identity MUST include `authentication.k8s.io/federation` with the federation namespace and name, and `authentication.kubernetes.io/credential-id` with `JTI=<jti>` when the verified token supplies a JTI. Ordinary Kubernetes authorization and workload policy apply to the resulting identity.
- **FR-008** Group and extra mapping and claim validation MUST support the applicable structured authentication claim and CEL forms and reject invalid configuration. Username and UID remain ServiceAccount-derived. Operator approval MUST bound mapped groups and extra keys and values that affect authorization. Reserved identity fields cannot be supplied through mappings.
- **FR-009** Federation, target consent or ServiceAccount deletion, and edits removing a grant, MUST stop that grant from authenticating within 60 seconds across all API servers. A missing ServiceAccount MUST fail authentication when its absence is observed.
- **FR-010** Status MUST expose `IssuerReady` and `ServiceAccountFound`. Issuer failures MUST identify the failed operation and show a sanitized destination, HTTP status where available or a sanitized connection or TLS reason. When available, include up to 1 KiB of response diagnostics only when safe for namespace readers.
- **FR-011** Status MUST expose up to 20 distinct successfully authenticated subjects ordered by last-seen time, visible to authorized federation readers. Repeated successful use refreshes the subject's last-seen time.
- **FR-012** `kubectl create workloadidentityfederation` MUST accept issuer, ServiceAccount, subject and audience options, with public GitHub and GitLab issuer aliases. `kubectl describe wif` MUST display the spec, conditions and recent subjects. `kubectl auth whoami` and TokenReview MUST expose the federated identity through the existing review interfaces.
- **FR-013** Aggregated namespace roles MUST grant admin create, update, patch and delete, and admin, edit and view get, list and watch. Federation MUST preserve existing ServiceAccount and RoleBinding permissions.
- **FR-014** Operators MUST be able to configure the per-namespace federation limit and the maximum verified-credential reuse duration using `--workload-identity-federation-max-per-namespace` and `--workload-identity-federation-cache-ttl`. Defaults are 50 federations and 15 minutes, respectively. Creation above the limit MUST fail, and credential validity and revocation bounds MUST apply at every configured duration.
- **FR-015** Audit events MUST identify the ServiceAccount and federation for federated requests and record federation changes as ordinary API writes. Operators MUST have counters for authentication results and issuer fetch results, an issuer fetch duration metric, and a gauge for credential reuse entries. Metrics MUST avoid labels containing token contents or individual subjects.
- **FR-016** Alpha scope MUST cover workload bearer authentication and Kubernetes CLI workflows. Human SSO, token exchange, a web UI and publication of the external GitHub Action are outside the repository deliverable.

### Key Entities *(include if feature involves data)*

- **Federation** identifies a namespaced trust grant, its issuer, accepted credentials, target ServiceAccount, claim policy, health and recent subject history.
- **Issuer** supplies short-lived credentials, discovery metadata and signing keys.
- **Target ServiceAccount** supplies the existing principal and UID. Cross-namespace consent binds that principal to a specific federation.
- **Federated identity** represents the verified ServiceAccount principal and authorized claim metadata exposed to authorization, review and audit.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A namespace admin completes a CI deployment using a short-lived issuer credential with zero stored long-lived deployment credentials, platform tickets or control-plane restarts for the namespace trust change.
- **SC-002** The same workflow and default audience authenticate to two enabled clusters by changing only the destination, with an eligible grant in each.
- **SC-003** In a multi-server cluster, all servers stop accepting requests through a revoked grant within 60 seconds of deleting the federation or ServiceAccount or withdrawing target consent.
- **SC-004** At 1,000 federated requests per second per API server, including freshly minted tokens, the p99 request latency increase is at most 2 ms versus equivalent authorized requests without federation.
- **SC-005** A developer with federation read access distinguishes a discovery endpoint error, a TLS failure and a missing deployer from published status for all three test cases without API server logs.
- **SC-006** A CI platform team with rights only in its own namespace can deploy to two opted-in product namespaces. A third namespace with a deployer and equivalent role binding alone grants zero federated access.

## Assumptions

- The PRD's single-target API takes precedence over its one-object-per-organization story. Central CI manages one grant per destination and reuses the organization issuer. Creating a deployer and RoleBinding alone does not express consent.
- The 60-second revocation goal and existing-ServiceAccount requirement take precedence over the proposed 24-hour GitOps grace period. Same-name recreation establishes a new UID and requires fresh cross-namespace consent.
- The latency target is a release criterion. Matching claims across tokens cannot substitute for credential validation. The configurable reuse duration is an upper bound.
- Operator-approved issuer destinations and mapping authorities define the cluster trust boundary. Namespace-readable diagnostics may omit response content whenever safe disclosure cannot be established.
- Alpha uses explicit subject selectors in the CLI, retains recent subjects in resource status, uses deletion for emergency revocation, and retains the name `WorkloadIdentityFederation`.
- External issuers can mint tokens for the selected audience and provide reachable discovery and signing keys. The external action's publication and beta target are separate milestones.
