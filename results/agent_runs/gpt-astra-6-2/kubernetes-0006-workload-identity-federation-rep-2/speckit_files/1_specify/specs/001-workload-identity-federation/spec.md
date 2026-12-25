# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: Detached checkout at `d576041686e`

**Created**: 2026-12-25

**Status**: Draft for SIG Auth review

**Input**: Namespaced Workload Identity Federation PRD, targeting opt-in alpha in v1.39.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Deploy from the team's main branch (Priority: P1)

The claims-api admin trusts the GitHub subject for the repository's main branch. A workflow presents its short-lived ID token directly to the runtime cluster.

**Why this priority**: This removes the stored deployment credential and the platform ticket for changing trust.

**Independent test**: Create a federation for claims-api/deployer and run the deployment from main and from a feature branch.

**Acceptance scenarios**

1. **Given** a main-only federation and a deploy RoleBinding, **when** the main workflow deploys, **then** the request succeeds as claims-api/deployer and its audit record identifies the federation.
2. **Given** the same setup, **when** the feature branch deploys, **then** authentication fails. A main-branch request outside the deployer's permissions authenticates and receives an authorization denial.
3. **Given** equivalent trust in two clusters, **when** the team copies the workflow step and supplies each server address, **then** both runs succeed with the default audience.

### User Story 2 - Delegate central CI into a product namespace (Priority: P2)

Delivery Platform owns CI trust in ci-system. Each product team chooses which CI subjects may use its deployer.

**Why this priority**: One team can maintain issuer settings for many teams while product owners retain control over access.

**Independent test**: Configure one central federation and two namespaces with identically named deployers. Approve a repository in only one namespace.

**Acceptance scenarios**

1. **Given** a target owner's approval binding a federation and subject to its deployer, **when** that subject authenticates, **then** it receives only the approved target identity.
2. **Given** another namespace with a deployer and a RoleBinding, **when** the central admin points trust at it without its owner's approval, **then** no identity in that namespace is issued.

### User Story 3 - Deploy from a build cluster (Priority: P2)

A build Job uses its projected token to deploy to a separate runtime cluster.

**Why this priority**: This replaces periodic copying of credentials between clusters.

**Independent test**: Trust a dedicated build issuer and present a token issued to a Job for the runtime audience.

**Acceptance scenarios**

1. **Given** approved network access to a private issuer and its signing keys, **when** a build token meets the configured rules, **then** the runtime cluster recognizes the runtime ServiceAccount.
2. **Given** an explicit runtime audience, **when** a Job sends a token intended solely for the build API, **then** federation rejects it.

### User Story 4 - Reuse existing group bindings (Priority: P2)

A team maps internal issuer claims so approved pipelines can use existing bindings for oidc: groups.

**Why this priority**: Existing group bindings can express deployment permissions without duplicating roles.

**Independent test**: Compare identities and access decisions for tokens with and without an approved mapped group.

**Acceptance scenario**: **Given** operator authorization for a mapped group, **when** a verified claim maps to it, **then** the identity includes that group and its binding applies. An unapproved group mapping cannot confer membership.

### User Story 5 - Diagnose a failed workflow (Priority: P2)

A developer reads issuer health and recent successful subjects. A reviewer traces a successful request to the federation.

**Why this priority**: Teams can diagnose common setup failures without access to control-plane logs.

**Independent test**: Configure a discovery endpoint returning an HTTP error, correct it, and run a workflow.

**Acceptance scenario**: **Given** this sequence, **when** the developer describes the federation, **then** the failure identifies the affected endpoint and status, recovery changes issuer readiness, and the successful subject appears with its last-seen time.

### Edge Cases

- A valid token seen earlier for the same subject cannot establish the validity or mapped claims of a different token.
- Overlapping federation rules can select different accounts. Identical creation timestamps must produce the same selection on every server.
- Deleting and recreating a ServiceAccount under the same name changes its UID. A request during its absence must fail once deletion is observed.
- An issuer may rotate keys, redirect discovery, return HTML, or disappear. Readiness distinguishes issuer failures from a missing ServiceAccount.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Serve the namespaced authentication.k8s.io/v1alpha1 resource WorkloadIdentityFederation (short name wif) only with the WorkloadIdentityFederation gate enabled. Default off. On disablement or downgrade, ignore stored federations and cease federation authentication.
- **FR-002** Require an HTTPS issuer URL. Accept an optional discoveryURL and PEM certificateAuthority with structured authentication issuer semantics. Permit multiple federations for the same issuer. Use system roots when the authority is omitted.
- **FR-003** Accept any configured audience present in the verified token. An omitted or empty list means kubernetes.io/workload-identity. An explicit list replaces that default. Respect audiences requested by the authentication caller, including TokenReview.
- **FR-004** Accept a nonempty subject matching an exact entry or a prefix ending in a single wildcard. Reject empty entries and wildcards elsewhere. An empty list accepts every subject of the trusted issuer.
- **FR-005** Require serviceAccountRef.name as a DNS label. Default its namespace to the federation namespace. A remote target requires explicit, revocable target-owner approval scoped to the source federation, issuer, subject and target account. Each accepted token must resolve to one target. A central federation may serve several teams through distinct target approvals. Reject ambiguous target selection.
- **FR-006** Support structured authentication claimValidationRules and its groups and extra mapping forms and CEL validation. Reject invalid expressions on write. Derive username and UID exclusively from the account. Operator authorization must bound externally supplied groups and extra keys/values, including expression results. Reject reserved system groups and reserved identity metadata from mappings.
- **FR-007** Preserve precedence of operator-configured and existing token authenticators. For remaining tokens, evaluate matching issuer and audience candidates oldest first, breaking ties by UID in lexical order. Use the first candidate satisfying all checks and approvals.
- **FR-008** Verify each presented credential's issuer, signature against trusted issuer keys, expiry, audience, subject and claim rules. Require expiry and apply 60 seconds of clock skew to expiry, not-before and issued-at checks where present. Reuse of prior verification must be bound to the exact credential and effective trust configuration, bounded by token validity and applicable revocation deadlines.
- **FR-009** Return system:serviceaccount:<namespace>:<name>, the current account UID, and groups system:serviceaccounts, system:serviceaccounts:<namespace> and system:authenticated, plus authorized mapped groups and extras. Include authentication.k8s.io/federation as <namespace>/<name> and authentication.kubernetes.io/credential-id as JTI=<jti> when present. TokenReview, SelfSubjectReview, kubectl auth whoami and request audit events must agree on that identity. Ordinary authorization, admission and quota rules apply.
- **FR-010** Stop accepting credentials under deleted trust, withdrawn approvals or a deleted account across all API servers within 60 seconds. Discard superseded decisions on trust updates. Resume only against current trust and a live account with its current UID.
- **FR-011** Discover issuer metadata and signing keys on configuration changes, refresh every ten minutes and support rate-limited refresh on unknown key IDs. Support HTTPS redirects and private issuers within operator-permitted destinations. Apply destination policy to discovery, advertised key URLs and every redirect, including their resolved addresses. Use cluster egress for approved Service DNS hosts and control-plane egress for other permitted hosts. Federations with identical issuer, discovery and CA settings share refresh work.
- **FR-012** Publish IssuerReady for successful discovery and signing-key retrieval and parsing, and ServiceAccountFound for target existence (for multiple targets report false if any approved target is missing and identify it). On fetch failure expose the sanitized endpoint, HTTP status where available, and a bounded diagnostic describing HTTP content, parsing, connection or TLS failure. Exclude credentials, URL secrets and raw upstream bodies from namespace-readable status.
- **FR-013** Publish the 20 most recently seen distinct successful subjects and their last-seen times in status. Repeat successes update one entry and failed attempts add none. kubectl describe wif shows the specification, conditions and recent subjects.
- **FR-014** Support kubectl create workloadidentityfederation with a name, --issuer, --service-account and optional --subject and --audience. Expand github to https://token.actions.githubusercontent.com and gitlab to https://gitlab.com. Equivalent manifest and CLI inputs must produce equivalent trust.
- **FR-015** Aggregate create/update/patch/delete to admin and get/list/watch to admin, edit and view within their existing scopes. Restrict status writes to the control plane. Enforce --workload-identity-federation-max-per-namespace (default 50), including concurrent creates. Allow updates at the limit. Expose --workload-identity-federation-cache-ttl (default 15m) as an upper bound subject to FR-008 and FR-010.
- **FR-016** Expose apiserver_federation_authentication_total by result (success, cache_hit, no_match, invalid), apiserver_federation_issuer_fetch_total by result, apiserver_federation_issuer_fetch_duration_seconds and apiserver_federation_cache_entries. Audit federation writes through normal API auditing.

### Key Entities

- **Federation** — namespaced trust decision linking an issuer, token filters and mappings to a ServiceAccount reference.
- **External identity token** — short-lived bearer credential issued to a workload. Its signed claims describe who presented it and its intended audience.
- **Target ServiceAccount and approval** — the account supplies the local identity. For central CI, the receiving namespace controls the association between external subject and account.
- **Federation status** — namespace-readable record of issuer health, target existence and recent successful subjects.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A namespace admin can onboard a repository and deploy from its approved branch with zero stored cluster credentials, platform tickets or control-plane restarts.
- **SC-002** At 1,000 federated requests per second per API server, added p99 request latency is at most 2 ms compared with the same authorized workload using local ServiceAccount credentials. Include freshly minted tokens for repeated subjects in the measurement.
- **SC-003** Within 60 seconds of deleting a federation or account, every server rejects previously accepted tokens relying solely on the deleted object, including during GitOps reconciliation.
- **SC-004** In a two-team central CI trial, each approved repository reaches its own deployer and zero unapproved target identities are issued. A reviewer can identify the federation and target account for every audited successful request.
- **SC-005** Using namespace read access alone, a developer distinguishes a discovery HTTP error, a TLS failure and a missing target in three corresponding trial cases, and identifies the latest successful subject after recovery.
- **SC-006** A single workflow step authenticates to each of two independently configured clusters by changing only the server address.

## Assumptions

- The PRD's live-account identity and 60-second revocation goals take precedence over its proposed 24-hour GitOps grace period. During account replacement, clients may need to retry.
- The proposed subject-keyed cache cannot establish that a newly minted credential is valid. Performance measurements must include independent validation of fresh credentials.
- A single serviceAccountRef cannot enumerate 100 targets. Central CI uses the referenced name with target-owned, subject-specific opt-in for each additional namespace. A RoleBinding alone does not express consent to an external issuer. The target approval representation is a planning decision.
- Mapped groups can grant rights beyond the target account's bindings. Cluster operators must delegate permitted mappings explicitly. Likewise, private issuer reachability requires operator-approved destinations. Namespace diagnostics use sanitized messages of at most 1 KiB instead of copying untrusted response bodies.
- The common audience intentionally permits reuse across clusters with equivalent trust. Operators requiring isolation configure explicit cluster audiences. Empty subject filters are intended for dedicated issuers.
- Alpha uses WorkloadIdentityFederation, literal --subject filters, recentSubjects in ordinary status with coalesced updates, and delete/recreate for incident response. No --repo/--branch shortcuts, separate history subresource or paused field.
- The external workflow action supplies and refreshes the ID token. Publishing the action, human SSO, token exchange, a graphical UI and changes to native bound-token behavior are outside this repository feature. The rollout target is alpha in v1.39 and beta in v1.41.
