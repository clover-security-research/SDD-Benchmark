# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: Detached checkout (no branch hook)  
**Created**: 2026-12-25  
**Status**: Draft for SIG Auth review  
**Input**: Namespaced Workload Identity Federation PRD, v1.39 alpha

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Deploy from a trusted branch (Priority: P1)

The claims-api admin trusts GitHub Actions for the main branch. Jobs present fresh short-lived identity tokens directly and retire the stored deployment credential.

**Why this priority**: This removes a persistent secret and the platform ticket for every trust change.

**Independent Test**: Configure claims-api/deployer on an enabled cluster and compare deployments from main and a feature branch.

**Acceptance Scenarios**:

1. **Given** the exact subject `repo:vantor/claims-api:ref:refs/heads/main`, **When** main presents a valid default-audience token, **Then** deployment succeeds and operations outside deployer's permissions remain forbidden.
2. **Given** the same issuer, **When** a different branch presents its token, **Then** authentication fails absent another applicable trust.
3. **Given** a previously successful request, **When** the admin deletes the federation or account, **Then** that grant stops working on every server within 60 seconds.

### User Story 2 - Manage shared delivery (Priority: P1)

Delivery Platform manages organizational trust in ci-system. Product owners choose which deployer accounts participate and grant their deployment permissions locally.

**Why this priority**: Shared delivery must preserve the boundaries between teams.

**Independent Test**: Configure two product namespaces with distinct subject rules and onboard only one.

**Acceptance Scenarios**:

1. **Given** a product's approved target and RoleBinding, **When** its authorized job runs, **Then** it uses that product's deployer without giving Delivery Platform administrative access there.
2. **Given** a second product with an identically named account but no approval, **When** central CI references it, **Then** that reference grants no access.

### User Story 3 - Reuse workflows across clusters (Priority: P2)

A build-cluster owner sends a Job's short-lived ServiceAccount token to runtime clusters that independently trust the build issuer.

**Why this priority**: This removes periodic credential copying.

**Independent Test**: Run one workflow against two accepting clusters and one with a custom audience.

**Acceptance Scenarios**:

1. **Given** two default-audience trusts with unrestricted subjects, **When** a build Job calls both clusters, **Then** each reports its own local target identity.
2. **Given** a custom-only audience, **When** the workflow uses the default, **Then** authentication fails until it requests the configured audience.

### User Story 4 - Reuse approved group permissions (Priority: P2)

Brightline maps internal team membership to existing oidc: group bindings.

**Why this priority**: Teams can migrate without duplicating role assignments.

**Independent Test**: Compare two jobs differing only in a validated membership claim.

**Acceptance Scenarios**:

1. **Given** an approved mapping and group binding, **When** a member runs the job, **Then** it receives the group's permissions alongside the account's permissions.
2. **Given** a subsequent token without membership, **When** the same subject retries, **Then** the previous group grants no permissions.

### User Story 5 - Diagnose and audit access (Priority: P2)

A developer investigates a failed workflow without control-plane logs. An auditor traces the next successful deployment.

**Why this priority**: Self-service trust requires self-service troubleshooting.

**Independent Test**: Introduce a discovery failure, restore service and inspect status and audit records.

**Acceptance Scenarios**:

1. **Given** a proxy returning an HTML error, **When** a viewer describes the federation, **Then** they see the failed destination, response status and safe diagnostic excerpt separately from account availability.
2. **Given** recovery, **When** the job retries successfully, **Then** the subject appears in recent activity and the caller and auditor see the same federation and account.

### Edge Cases

- An operator-accepted token retains its original identity even if several federations match.
- An invalid token sharing issuer, subject and audience with a previous success receives no benefit from that success.
- A missing target never seen before and a temporarily deleted target both fail closed. A replacement must use its own UID.
- A failed key refresh cannot authorize an unknown signing key. An unavailable issuer must not interrupt unrelated trusts.
- At the namespace limit, concurrent creations cannot exceed the cap. Existing objects remain editable and removable.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Operators enable the namespaced `authentication.k8s.io/v1alpha1` resource `WorkloadIdentityFederation` (short name `wif`) with the default-off `WorkloadIdentityFederation` gate. Disabled or downgraded clusters ignore stored objects, expose no federation resource and grant no federated access.
- **FR-002**: Namespace admin can create, update, patch and delete. Admin, edit and view can get, list and watch including status. Edit and view alone cannot change trust. Only the system reports status. Existing account and role management rights remain unchanged.
- **FR-003**: Enforce `--workload-identity-federation-max-per-namespace` (default 50). Reject excess creates with the limit and namespace. Reject invalid writes with field-specific errors and retain the previous valid policy.
- **FR-004**: Require an HTTPS issuer URL. Allow shared URLs, an optional HTTPS discovery override and optional PEM certificate authority with the same semantics as structured authentication configuration. Use system roots by default. Reject malformed trust settings.
- **FR-005**: Empty or omitted audiences select only `kubernetes.io/workload-identity`. Otherwise accept any listed audience. Require a nonempty subject. Empty or omitted subjects allow all subjects. Otherwise match any exact value or literal prefix with one trailing wildcard. Reject empty entries and misplaced or repeated wildcards.
- **FR-006**: Require one DNS-label ServiceAccount name. Default its namespace to the federation's. Cross-namespace use requires target-owner approval identifying the source federation and target account. Withdrawal ends that grant within 60 seconds. A name or RoleBinding alone conveys no consent.
- **FR-007**: Support the same group and extra mappings, claim and prefix options where applicable, CEL expressions and claim validation rules as AuthenticationConfiguration. Reject expressions that fail compilation, username or UID overrides and reserved provenance overrides. Permit only operator-approved issuer and group or extra combinations for additional privileges. Reject unauthorized outputs and mapping errors.
- **FR-008**: Preserve all existing authenticator precedence and bound-token behavior. Only after none accepts, evaluate matching issuer and audience candidates oldest first, breaking timestamp ties by namespace then name. Use the first fully successful match. If none succeeds, deny bearer authentication.
- **FR-009**: For each presented token require exact issuer, valid signature from that issuer's trusted keys, valid expiry, issue time and any not-before time with 60 seconds of clock skew, matching audience and subject, all validation rules and an existing approved target. Never accept a different token on the strength of matching claims alone.
- **FR-010**: Report `system:serviceaccount:<namespace>:<name>`, current account UID, `system:serviceaccounts`, `system:serviceaccounts:<namespace>`, `system:authenticated` and approved mapped groups and extras. Add `authentication.k8s.io/federation` as source namespace/name and `authentication.kubernetes.io/credential-id` as `JTI=<jti>` when supplied. Apply ordinary authorization, Pod Security and quota rules.
- **FR-011**: Apply changes without restart. Discard obsolete decisions on trust updates, deletion or account removal within 60 seconds across all servers. The reuse ceiling `--workload-identity-federation-cache-ttl` defaults to 15 minutes and cannot extend token validity, transfer claims between credentials or override revocation.
- **FR-012**: Discover issuer metadata and signing keys on creation or issuer change, every ten minutes and on unknown key IDs with rate-limited retries. Share refreshes only for identical issuer, discovery and CA settings. Verify discovered issuer identity. Support approved internal services, private issuers and HTTPS redirects. Enforce operator destination restrictions at every hop including key retrieval. Use cluster routing for .svc and .svc.cluster.local names and control-plane routing otherwise.
- **FR-013**: Report independent `IssuerReady` and `ServiceAccountFound` conditions on each affected federation. Readiness requires successful discovery and parsed signing keys. Show the latest fetch outcome, sanitized URL, HTTP status and safe text from at most the first 1 KiB of failed or malformed responses, or the connection or TLS error. Withhold potentially sensitive content. Mark missing accounts false and report recovery.
- **FR-014**: Keep the latest 20 distinct successful subjects and last-seen times in `status.recentSubjects`, newest first. Repeat successes refresh one entry, failures add none and the 21st distinct subject evicts the oldest.
- **FR-015**: Support `kubectl create workloadidentityfederation` and `wif` with name, --issuer, --service-account and repeatable --subject and --audience. Expand github to https://token.actions.githubusercontent.com and gitlab to https://gitlab.com. Accept explicit issuer URLs. Describe shows spec, conditions and recent subjects.
- **FR-016**: TokenReview respects requested audiences and returns the same identity as direct authentication for compatible audiences. SelfSubjectReview, kubectl auth whoami and request audits expose the same attribution. Audit trust writes like ordinary resource changes. Never record bearer credentials in diagnostics.
- **FR-017**: Expose `apiserver_federation_authentication_total` by success, cache_hit, no_match or invalid, `apiserver_federation_issuer_fetch_total` by result, `apiserver_federation_issuer_fetch_duration_seconds` and `apiserver_federation_cache_entries`. Exclude subjects and credentials from metric labels.

### Key Entities

- **Federation** — A namespace-owned trust decision connecting one issuer and its claim restrictions to one target account.
- **Issuer** — A workload identity provider whose discovery information and signing keys establish token authenticity.
- **Workload credential** — A short-lived signed statement identifying a subject, intended audiences, validity period and optional attributes.
- **ServiceAccount** — The existing local identity whose namespace, name and unique identifier determine the base caller.
- **Federation status** — User-readable evidence of issuer health, target existence and recent successful subjects.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a pilot, at least 9 of 10 namespace admins complete a first authorized deployment without a platform ticket, restart or stored long-lived credential.
- **SC-002**: Every tested deletion ends the affected grant on every server within 60 seconds, including under sustained traffic.
- **SC-003**: At 1,000 federated requests per second per server for 15 minutes with fresh credentials per step, the 99th-percentile latency increases by at most 2 ms over equivalent local-account requests.
- **SC-004**: At least 9 of 10 developers distinguish issuer failures from missing accounts within five minutes without privileged logs.
- **SC-005**: One unchanged workflow authenticates across all 140 configured default-audience clusters. Every sampled successful request traces to the correct federation and local account.
- **SC-006**: Across acceptance tests, zero invalid credentials, unapproved targets or unauthorized mappings confer access. All operator-accepted identities remain unchanged.

## Assumptions

- The single target in the alpha contract takes precedence over one object per organization spanning many accounts. Central CI uses one federation per target with distinct subject or audience rules. Serving over 100 targets in ci-system requires raising the default limit.
- Target approval is explicit during onboarding and grants no administrative rights to CI. This adds consent beyond the PRD's ordinary account and RoleBinding setup. Operators must also authorize privilege-bearing mappings because group bindings can expand account permissions.
- Existing-account identity and 60-second revocation take precedence over the proposed 24-hour GitOps grace. Jobs may need to retry after recreation. Deletion and recreation suffice for incident response, so alpha omits a pause field.
- Repeated subjects are a load characteristic only. Every credential must independently satisfy trust checks. Expiry and issue time are required. Missing token identifiers omit the credential ID.
- Operators define permitted issuer destinations and safe diagnostic disclosure. Internal access and raw response excerpts are limited to approved sources. Shared audiences allow reuse across trusting clusters. Teams needing isolation select cluster-specific values explicitly.
- Keep WorkloadIdentityFederation and the wif alias. Use explicit subjects without repository or branch shortcuts. Keep recent subjects in status, allowing batched reporting within 60 seconds.
- Pilot thresholds and the sustained test interval are acceptance assumptions. Tests depend on reachable providers, existing account permissions and short-lived token issuance. Human sign-in, token exchange, a graphical interface, publishing the external workflow action and replacing operator authentication are outside alpha.
