# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: Detached checkout

**Created**: 2026-12-24

**Status**: Draft for SIG Auth review

**Input**: Namespaced Workload Identity Federation PRD, targeting Kubernetes v1.39 alpha.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Deploy from a trusted branch (Priority: P1)

A namespace admin lets the claims-api repository deploy from main. The pipeline presents its short-lived CI identity directly to the cluster.

**Why this priority**: This removes the stored deployment credential and the platform ticket.

**Independent Test**: Create a federation for claims-api/deployer and attempt the same deployment from main and a feature branch.

**Acceptance Scenarios**:

1. **Given** an existing deployer with deployment permissions, **when** main presents a valid matching token, **then** the deployment runs as claims-api/deployer and its audit event identifies the federation.
2. **Given** the same trust rule, **when** another branch presents a valid token, **then** that rule grants no identity.
3. **Given** a previously successful deployment, **when** the team removes the federation or deployer, **then** access through that trust ends across all API servers within 60 seconds.

### User Story 2 - Delegate central CI (Priority: P2)

Delivery Platform manages one issuer policy per organization in ci-system. Each product team decides which of its accounts the policy can use.

**Why this priority**: Teams can share issuer expertise while retaining control of deployment privileges.

**Independent Test**: Onboard two teams with distinct subject restrictions and leave a third team unenrolled.

**Acceptance Scenarios**:

1. **Given** two destination-owned grants for distinct repositories, **when** each repository deploys, **then** it assumes only its designated account.
2. **Given** a namespace with a deployer and RoleBinding alone, **when** central CI references the account, **then** the reference grants no access.

### User Story 3 - Deploy between clusters (Priority: P2)

A build-cluster Job presents its projected ServiceAccount token to a runtime cluster.

**Why this priority**: Build teams can retire scheduled credential copying.

**Independent Test**: Use a dedicated build issuer, private trust root and a token minted for the runtime federation audience.

**Acceptance Scenarios**:

1. **Given** an approved build issuer with unrestricted subjects, **when** the Job deploys, **then** the runtime cluster identifies the local target account.
2. **Given** that configuration, **when** the Job uses a token intended solely for the build API, **then** federation declines it.

### User Story 4 - Reuse group permissions (Priority: P2)

A team maps trusted CI group membership into its existing oidc: RoleBindings.

**Why this priority**: Existing authorization policy can serve pipeline identities.

**Independent Test**: Compare two signed tokens for one subject with different group claims.

**Acceptance Scenarios**:

1. **Given** an operator-approved group mapping, **when** only one token carries the bound group, **then** only that token receives its additional permissions.

### User Story 5 - Diagnose a failed workflow (Priority: P2)

A developer reads federation status after a pipeline receives a 401.

**Why this priority**: Developers can distinguish issuer failures from a missing account without control-plane log access.

**Independent Test**: Describe a federation with an unavailable discovery endpoint, then restore the issuer and authenticate.

**Acceptance Scenarios**:

1. **Given** a discovery failure, **when** the developer describes the object, **then** the failing stage, destination and failure category are visible independently of account readiness.
2. **Given** a subsequent successful authentication, **when** the developer reads refreshed status, **then** it shows issuer readiness and the subject's last-seen time.

### User Story 6 - Reuse a workflow across clusters (Priority: P3)

A CI maintainer uses the same token-request step wherever the organization deploys.

**Why this priority**: A common audience reduces workflow maintenance across the fleet.

**Independent Test**: Run the same workflow against two separately enrolled clusters, changing only the server address.

**Acceptance Scenarios**:

1. **Given** matching default-audience trust in both clusters, **when** the workflow requests a fresh token for each deployment, **then** each cluster accepts it under its local policy.

### Edge Cases

- At the namespace limit, concurrent creates must respect the limit. Updating or deleting an existing object remains possible.
- A recreated account has a new UID. Previously cached identity must never be attributed to its replacement.
- Equal creation timestamps use namespace/name lexical order. An unavailable or nonmatching candidate cannot mask a later valid candidate.
- An unknown signing key requires refreshed trusted keys before acceptance. An unreachable issuer with no usable trusted keys yields no identity.
- A shared default audience permits use at every cluster that independently trusts the same token. An explicit cluster-specific audience restricts that scope.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Serve the namespaced authentication.k8s.io/v1alpha1 WorkloadIdentityFederation resource, short name wif, only when the WorkloadIdentityFederation gate is enabled. Default it off. Disabling or downgrading stops federation authentication and ignores stored objects.
- **FR-002** Require an HTTPS issuer URL. Support an optional HTTPS discoveryURL and PEM certificateAuthority with structured authentication configuration semantics. Multiple teams may configure the same issuer.
- **FR-003** Default absent or empty audiences to kubernetes.io/workload-identity. An explicit nonempty list replaces the default. Require a matching token audience. Accept exact subjects and trailing-star prefixes. Reject empty entries and interior stars. An empty list accepts every subject of that issuer.
- **FR-004** Require a DNS-label serviceAccountRef.name and default its namespace to the federation namespace. Every destination must authorize the federation to use its account. For cross-namespace use the target team must explicitly bind the source federation, approved issuer, permitted subjects and target account. A central policy may serve multiple such grants. Fail closed on ambiguous destinations.
- **FR-005** Support structured authentication claimValidationRules and group/extra claim mappings, including supported claim/prefix and CEL forms. Reject invalid expressions at admission. Only operator-approved issuer and claim mappings may confer supplemental groups or authorization-relevant extras. Protect reserved groups, identity and provenance fields from tenant assignment.
- **FR-006** Existing operator-configured authenticators retain precedence and identity. For remaining bearer tokens consider matching issuer and audience policies oldest first. Select the first fully passing policy. Authenticate only after validating the presented token's signature against that issuer's trusted signing keys, issuer, expiration, applicable nbf and iat with 60 seconds of skew, audience, subject, claim rules and current target authorization.
- **FR-007** Return the current account UID, username system:serviceaccount:<namespace>:<name>, groups system:serviceaccounts, system:serviceaccounts:<namespace> and system:authenticated, plus permitted mapped groups and extras. Set authentication.k8s.io/federation to namespace/name and authentication.kubernetes.io/credential-id to JTI=<jti> when present. TokenReview must respect requested audiences. SelfSubjectReview, kubectl auth whoami and audit events must identify the same caller and federation. Existing ServiceAccount authorization, admission and quota behavior applies.
- **FR-008** A cache hit must satisfy the same checks as a fresh decision for that exact credential and effective policy. Invalidate affected decisions on policy, grant or account changes. End access within 60 seconds of deletion or withdrawal, including during GitOps reconciliation. Never extend token validity through caching.
- **FR-009** Fetch issuer discovery and advertised signing keys on configuration change, refresh every ten minutes and refresh on an unknown key with bounded retry frequency. Share refresh work for identical issuer URL, discovery URL and CA. Use configured CA or system roots. Support operator-permitted private issuers, service DNS via cluster egress and approved HTTPS redirects. Apply destination restrictions at every connection, including redirects and advertised key locations.
- **FR-010** Report IssuerReady for successful discovery and key parsing, and ServiceAccountFound for current target existence. On issuer failure identify the fetch stage, sanitized URL and HTTP status or actionable dial/TLS error. Limit diagnostic excerpts to 1 KiB of safe, recognized error text. Suppress untrusted response bodies and sensitive URL components.
- **FR-011** Expose the 20 most recently seen distinct successful subjects with last-seen times, most recent first, on status. Repeat use advances one entry. Failed attempts leave the list unchanged. Coalesce updates and publish within 60 seconds under sustained traffic.
- **FR-012** Support kubectl create workloadidentityfederation (alias wif) with issuer, service-account, subject and audience options. Expand github to https://token.actions.githubusercontent.com and gitlab to https://gitlab.com. Describe must show spec, both conditions and recent subjects.
- **FR-013** Aggregate create/update/patch/delete to namespace admin and get/list/watch to admin, edit and view. Restrict status writes to the control plane. Apply ordinary audit policy to federation writes. Operators can set --workload-identity-federation-max-per-namespace (default 50) and --workload-identity-federation-cache-ttl (default 15m).
- **FR-014** Expose apiserver_federation_authentication_total by result (success, cache_hit, no_match, invalid), apiserver_federation_issuer_fetch_total by result, apiserver_federation_issuer_fetch_duration_seconds and apiserver_federation_cache_entries. Count each federation decision once.

### Key Entities

- **Federation** records namespace-owned trust, audience, subject policy, claim rules, target reference and observed status.
- **Destination grant** records a target team's consent to a specific central federation and workload using its account. Withdrawal ends that delegation.
- **Issuer and workload token** identify who attests the workload, its intended recipients, subject, validity and signed attributes.
- **ServiceAccount** supplies the local identity and UID. RoleBindings determine permissions for that identity and its authorized groups.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A namespace admin completes the first authorized deployment with zero platform tickets, control-plane restarts or stored long-lived credentials.
- **SC-002** At 1,000 federated requests per second per API server, added p99 request latency is at most 2 ms compared with the same authorized workload using native account credentials. Include fresh per-step tokens and repeated subjects.
- **SC-003** Across all serving instances, every deletion or grant withdrawal test stops access within 60 seconds, including for previously accepted tokens.
- **SC-004** A developer with namespace read access identifies discovery HTTP failure, TLS failure and missing account correctly in three independent trials without server logs.
- **SC-005** One central policy serves two consenting teams with zero successful deployments into the unenrolled namespace. One workflow deploys to two enrolled clusters using only the server address as cluster-specific input.

## Assumptions

- The PRD's singular account reference cannot express its one-to-many central CI story. Destination-owned grants extend the local reference model for that story. Grants must pin the trusted issuer configuration and subject scope so editing central policy cannot broaden consent. The grant representation is a planning decision.
- The 60-second revocation goal takes precedence over the proposed 24-hour missing-account grace. Authentication resumes for a recreated account only after observing its current UID and applicable consent.
- Repeated subject, issuer and audience values do not establish that two tokens carry the same verified claims. Cache lifetime is an upper bound. Each distinct credential must establish its own identity.
- Tenant-configured network destinations require operator egress authorization. Trust in a public issuer or a tenant-supplied CA alone does not authorize private network access. Sanitized diagnostics preserve the debugging goal without publishing arbitrary endpoint content.
- Supplemental group memberships can affect RBAC beyond the account's own bindings. Reuse of existing mappings depends on operator approval for the issuer trust configuration and allowed output scope. Missing optional jti omits the credential ID.
- Alpha uses WorkloadIdentityFederation, explicit subject strings, ordinary status with batched updates, and delete/recreate for incident response. Repository/branch shortcuts, a separate history subresource and a pause field are deferred.
- The alpha target is v1.39 and beta target is v1.41. The external workflow action is a separate deliverable. Alpha can be exercised with any CI client able to request a short-lived OIDC token and send it as a bearer credential. Human SSO, token exchange and a graphical UI are outside scope.
