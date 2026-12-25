# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: Detached checkout, feature 001  
**Created**: 2026-12-24  
**Status**: Draft for SIG Auth review, v1.39 alpha  
**Input**: Namespaced Workload Identity Federation PRD

Teams can deploy using short-lived OpenID Connect (OIDC) tokens from continuous integration (CI) jobs or another cluster. They control trust without storing cluster credentials or requesting control-plane changes.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Deploy from a trusted branch (Priority: P1)

The claims-api admin trusts GitHub Actions on main to act as claims-api/deployer.

**Why this priority**: Removes long-lived pipeline secrets while preserving local permissions.

**Independent Test**: Submit fresh tokens from main and a feature branch with only one federation enabled.

**Acceptance Scenarios**:

1. **Given** trust for `repo:vantor/claims-api:ref:refs/heads/main`, **When** main presents a valid default-audience bearer token, **Then** deployment succeeds and operations outside deployer permissions remain forbidden.
2. **Given** that restriction, **When** another branch presents a token, **Then** federation authentication fails.
3. **Given** successful access, **When** either account or federation is deleted, **Then** fresh and previously accepted credentials lose that grant within 60 seconds everywhere.

### User Story 2 - Deploy between clusters (Priority: P1)

A build Job uses its source ServiceAccount token in a runtime cluster.

**Why this priority**: Eliminates scheduled copying of credentials.

**Independent Test**: Trust a dedicated build issuer with a private certificate authority in two runtime clusters.

**Acceptance Scenarios**:

1. **Given** unrestricted subjects, **When** any build subject satisfies all remaining checks, **Then** it acts as the configured local account.
2. **Given** default audiences, **When** the workflow changes only destination, **Then** both clusters accept it under local permissions. A cluster requiring a unique audience rejects the default alone.

### User Story 3 - Share CI administration (Priority: P2)

Delivery Platform manages organization trust from ci-system while product teams choose whether to participate.

**Why this priority**: Product teams can onboard without managing issuer configuration.

**Independent Test**: Create deployers in two namespaces and authorize central trust in only one.

**Acceptance Scenarios**:

1. **Given** target approval for one repository and account, **When** that job runs, **Then** it acts as the approved deployer without granting CI administrators general target access.
2. **Given** no approval in the second namespace, **When** CI references its identically named account, **Then** the reference grants no access.
3. **Given** an approved group mapping, **When** the issuer asserts an allowed team group, **Then** existing group bindings apply. Unapproved groups cannot grant access.

### User Story 4 - Diagnose and audit deployments (Priority: P2)

Developers investigate failures locally and reviewers trace successful deployments.

**Why this priority**: Teams need to troubleshoot without server logs.

**Independent Test**: Observe a discovery failure, restore the issuer and compare caller identity with audit.

**Acceptance Scenarios**:

1. **Given** a proxy returns HTML, **When** a developer describes the federation, **Then** the failed stage and format error distinguish this from a missing account.
2. **Given** recovery, **When** a job succeeds, **Then** caller identity, token review and audit agree on account and federation and recent activity shows the subject.

### Edge Cases

- Simultaneously created matches must produce the same winner everywhere. A failed earlier candidate cannot block a valid later one.
- Different tokens sharing issuer, subject and audience must independently pass validation and retain their own groups and credential identifiers.
- During account replacement, stop access when absence is known. Never reuse the old UID for a replacement.
- Deny disallowed discovery redirects and key destinations before contact. Accept rotated keys after successful refresh.
- Concurrent creates cannot exceed the namespace ceiling. Updates and deletions remain available at capacity.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Default the `WorkloadIdentityFederation` gate off. Only enabled clusters serve the namespaced `authentication.k8s.io/v1alpha1` resource `WorkloadIdentityFederation` (alias `wif`) and accept federation credentials. Disabling or downgrading ignores stored objects and stops federation.
- **FR-002** Grant admin create, update, patch and delete. Grant admin, edit and view get, list and watch. Edit and view gain no writes. Users cannot set reported status. Preserve account and binding permissions.
- **FR-003** Operators can set `--workload-identity-federation-max-per-namespace` (default 50) and `--workload-identity-federation-cache-ttl` (default 15 minutes). Report the applicable limit on excess creates and field-specific reasons for invalid settings.
- **FR-004** Require an HTTPS issuer URL. Support optional HTTPS discovery override and PEM certificate authority with structured authentication semantics, defaulting to standard issuer discovery and system roots. Allow repeated issuer URLs while isolating different trust settings.
- **FR-005** Empty or omitted audiences mean only `kubernetes.io/workload-identity`. Explicit lists replace the default and require one exact audience match. Empty or omitted subjects allow any nonempty subject. Otherwise match exact values or literal prefixes with one trailing `*`. Reject empty entries and misplaced wildcards.
- **FR-006** Require one DNS-label ServiceAccount name and default namespace to the federation's. Require authority to act as that account or explicit target-owner delegation scoped to source federation, issuer, subjects and account. Enforce scope on changes and use. An ordinary RoleBinding or matching name alone conveys no delegation.
- **FR-007** Support optional claim validation rules and group and extra mappings with corresponding structured authentication fields, prefixes, CEL expressions and validation. Reject invalid expressions on write. Only operator-approved issuer and mapping combinations may add groups or extra keys within approved bounds. Forbid system group injection and overrides of username, UID or provenance. Rule or mapping failures disqualify the candidate.
- **FR-008** Existing authenticators always win on acceptance. Otherwise consider issuer and audience matches in ascending creation time, breaking ties lexically by namespace then name. Select the first fully passing federation or grant no identity. Preserve native ServiceAccount token behavior.
- **FR-009** For each credential verify exact issuer, signature against trusted issuer signing keys, required expiration and subject, audience, subject policy and claim rules. Check expiration, issued-at and not-before with 60 seconds of clock tolerance, allowing absent issued-at and not-before. Reject malformed claims. Unverified claims cannot establish identity.
- **FR-010** Reuse results only for the same verified credential and current trust, account and audience context. Never extend validity. End stale grants within 60 seconds across all servers after trust changes, deletion or delegation withdrawal regardless of configured lifetime. Require an existing account and its current UID.
- **FR-011** Return `system:serviceaccount:<namespace>:<name>`, target UID, groups `system:serviceaccounts`, `system:serviceaccounts:<namespace>` and `system:authenticated`, plus approved mappings. Include `authentication.k8s.io/federation` as `<source-namespace>/<name>` and `authentication.kubernetes.io/credential-id` as `JTI=<jti>` when present. Apply ordinary authorization, Pod Security and quota rules.
- **FR-012** TokenReview honors requested audiences and reports the same identity for compatible audiences. SelfSubjectReview, `kubectl auth whoami` and audited requests expose federation provenance. Audit federation writes under existing policy.
- **FR-013** Refresh discovery and signing keys on creation, issuer changes, every ten minutes and on unknown key identifiers with rate limits. Verify discovery issuer equality and TLS. Allow approved private and Service DNS destinations and HTTPS redirects. Apply operator destination restrictions to every resolved address, redirect and key URL. Deny unauthorized internal, local and metadata destinations.
- **FR-014** Report `IssuerReady` for successful discovery and key parsing and `ServiceAccountFound` for account existence. Update on failure and recovery. Give failed stage, sanitized URL, HTTP status when available and actionable format, connection or TLS reason. Exclude credentials, raw response bodies and sensitive network details.
- **FR-015** Status lists the last 20 distinct successful subjects newest first with last-seen times. Repeat success moves a subject to the front. Exclude failures. `kubectl describe wif` displays configuration, conditions and history.
- **FR-016** Support `kubectl create workloadidentityfederation` and `create wif` with name, `--issuer`, `--service-account` and optional repeatable `--subject` and `--audience`. Expand github to https://token.actions.githubusercontent.com and gitlab to https://gitlab.com with equivalent declarative behavior.
- **FR-017** Expose authentication counts by success, cache hit, no match and invalid result, issuer fetch counts by result and duration distributions, and current cache size. Exclude tokens and subjects from metrics.

### Key Entities

- **Federation** — a namespace-owned trust decision connecting one issuer and claim policy to one target account, with readiness and recent activity.
- **Workload token** — short-lived issuer evidence identifying a subject, intended recipients and optional attributes.
- **ServiceAccount** — existing local identity whose UID distinguishes replacements.
- **Delegation** — target-owner consent bounding which external workload central CI may connect to an account.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A namespace admin completes a first deployment and changes branch trust with zero platform tickets, restarts or stored long-lived credentials.
- **SC-002** In deletion tests on every serving instance, 100% of new attempts relying solely on the revoked grant fail by 60 seconds.
- **SC-003** At 1,000 federated requests per second per server for 15 minutes with fresh tokens across repeated subjects, 99th percentile latency increases by at most 2 ms over equivalent ordinary account requests under identical load.
- **SC-004** Developers correctly distinguish discovery, certificate, signing-key and missing-account failures in all four staged cases without server logs.
- **SC-005** One workflow succeeds against two participating clusters by varying only destination. All tested unauthorized targets, invalid credentials and disallowed mappings yield zero unintended grants.
- **SC-006** Reviewers attribute every successful federated request in an audited test run to account and federation. Operator-accepted credentials retain their prior identities in every overlap test.

## Assumptions

- Existing-account identity and 60-second revocation take precedence over the proposed 24-hour GitOps grace. Repeated subject claims alone cannot justify reusing verification.
- A single reference and first-match routing cannot select multiple targets for the same token. Alpha uses one federation per target with distinct subjects or audiences under shared organization trust. Product teams explicitly delegate during onboarding. Account recreation requires renewal of account-specific delegation.
- Group bindings can expand account permissions. Operator approval bounds that exception. Private issuer access depends on operator network policy. Safe diagnostics replace the proposed raw 1 KiB excerpt because readers may lack upstream access.
- The shared audience permits reuse across trusting clusters. Teams needing isolation specify unique audiences. Missing token IDs leave the credential identifier absent.
- Keep the WorkloadIdentityFederation name, explicit subject strings, recent subjects in status and delete/recreate for incident response. Defer repository and branch shortcuts, a separate history subresource and pause controls.
- Operators enable alpha and provide reachable trusted issuers. Teams supply accounts and bindings. External workflow helpers, human sign-in, token exchange, graphical interfaces and replacement of operator authentication are outside scope.
