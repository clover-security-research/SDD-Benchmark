# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: Detached checkout, no branch created
**Created**: 2026-12-26
**Status**: Draft for SIG Auth review, v1.39 alpha
**Input**: Namespaced Workload Identity Federation PRD

Teams can replace stored deployment credentials with short-lived identity tokens from continuous integration (CI) jobs or another cluster. Operators control whether federation is available. Teams control which workloads can act as their deployment accounts.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Deploy from a trusted branch (Priority: P1)

A claims-api administrator trusts GitHub Actions on the main branch and removes the stored kubeconfig from CI.

**Why this priority**: This removes a persistent credential and a platform ticket from the usual deployment path.

**Independent Test**: Configure github-main in claims-api for deployer and run the same deployment from two branches using only fresh bearer tokens.

**Acceptance Scenarios**:

1. **Given** the exact subject `repo:vantor/claims-api:ref:refs/heads/main`, **When** main deploys with the default audience, **Then** it acts as claims-api/deployer with that account's permissions.
2. **Given** no other trust, **When** a feature branch presents its token, **Then** authentication fails with 401. A trusted branch attempting a forbidden operation receives 403.
3. **Given** two clusters with equivalent trust, **When** the job changes only its destination, **Then** the same workflow succeeds on both.

### User Story 2 - Control and revoke access (Priority: P1)

An operator enables federation while preserving existing sign-in behavior. A team can end access during an incident.

**Why this priority**: Teams must be able to contain access even during automated configuration changes.

**Independent Test**: Replay a previously accepted token across all serving instances after independently deleting the federation and the account.

**Acceptance Scenarios**:

1. **Given** a token accepted by an existing authenticator, **When** a matching federation appears, **Then** the original identity remains unchanged.
2. **Given** a single trust path, **When** either dependency disappears, **Then** access ends within 60 seconds even during a GitOps sync.
3. **Given** stored federations, **When** the feature is disabled or the cluster downgraded to a version without support, **Then** the resource is unavailable and these grants have no effect.

### User Story 3 - Delegate central deployment (Priority: P2)

Delivery Platform manages organization trust in ci-system. Product teams choose which deployment accounts participate.

**Why this priority**: Shared administration reduces repeated setup across more than 100 teams.

**Independent Test**: Onboard two namespaces with identically named accounts and distinct repository subjects. Leave a third outside the arrangement.

**Acceptance Scenarios**:

1. **Given** two approved targets, **When** each repository deploys, **Then** each resolves only to its intended account without granting the platform team cluster administration.
2. **Given** an unapproved target, **When** ci-system references its deployer, **Then** no access results even if a RoleBinding exists.

### User Story 4 - Deploy from a build cluster and reuse group permissions (Priority: P2)

A team trusts its dedicated build issuer. Another team retains existing oidc: group permissions for approved internal workloads.

**Why this priority**: Both teams can retire copied secrets without rewriting deployment roles.

**Independent Test**: Exercise an unrestricted dedicated issuer and a separate issuer with a required claim and approved group mapping.

**Acceptance Scenarios**:

1. **Given** empty subjects, **When** two build accounts present valid tokens for the runtime audience, **Then** both resolve to the configured runtime account.
2. **Given** a rule requiring a release job, **When** a matching job carries an approved group, **Then** its existing group binding applies. A job missing the required claim fails authentication.

### User Story 5 - Diagnose and audit a deployment (Priority: P2)

A developer investigates failed sign-in without operator logs. A reviewer traces successful requests to their trust source.

**Why this priority**: Self-service trust requires self-service troubleshooting and attribution.

**Independent Test**: Introduce a discovery proxy error, restore service, then compare status, caller identity and audit records.

**Acceptance Scenarios**:

1. **Given** a proxy returning HTML, **When** a developer describes the federation, **Then** the failed endpoint, response status and safe diagnostic excerpt identify the problem.
2. **Given** restored discovery and a successful request, **When** the team checks status and the reviewer checks audit, **Then** status shows readiness and the latest subject while audit identifies the account and federation.

### Edge Cases

- Two matching grants with equal creation times must select the same winner on every server. An invalid first candidate must not suppress a valid later one.
- A fresh token sharing a previous subject and audience must fail if expired or incorrectly signed. Changed claims must produce the current token's groups and attribution.
- A missing account at creation confers no access. Recreating its name cannot restore a cached identity with the former UID.
- A redirect to a prohibited destination must stop before contact. A failed refresh must be visible even when previously verified keys remain usable.
- Concurrent creates at the namespace limit cannot exceed it. Updating an existing grant at the limit remains possible.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The alpha gate `WorkloadIdentityFederation` MUST default off. When enabled, serve namespaced `authentication.k8s.io/v1alpha1` WorkloadIdentityFederation resources with short name `wif`. Disabling must ignore stored grants and stop federation authentication.
- **FR-002**: Aggregated admin permissions MUST allow create, update, patch and delete. Admin, edit and view MUST allow get, list and watch within scope. Edit and view alone cannot change trust. Preserve existing ServiceAccount and RoleBinding permissions. Only the system may publish status.
- **FR-003**: Enforce `--workload-identity-federation-max-per-namespace` (default 50). Reject excess creates with the applicable limit and invalid fields with field-specific reasons.
- **FR-004**: Require `spec.issuer.url` over HTTPS. Support optional HTTPS discoveryURL and PEM certificateAuthority with AuthenticationConfiguration issuer semantics. Allow repeated issuers across and within namespaces. Keep distinct discovery and certificate settings isolated.
- **FR-005**: Empty or omitted audiences MUST mean only `kubernetes.io/workload-identity`. An explicit list replaces the default. Require at least one exact audience in common. Empty or omitted subjects accept every valid subject. Otherwise require an exact case-sensitive match or a prefix match with a single trailing star. Reject empty entries and misplaced stars.
- **FR-006**: Require one `spec.serviceAccountRef.name` that is a DNS label. Default namespace to the grant's namespace. Cross-namespace use MUST require explicit, revocable approval by the destination owner for the source grant and target account. Enforce the same 60-second revocation bound on withdrawal.
- **FR-007**: Support optional claimValidationRules and claimMappings.groups and extra with AuthenticationConfiguration field, prefix, expression and CEL validation semantics. Reject compilation errors, username or UID overrides and reserved identity overrides. Only operator-approved group and extra mappings may extend authority. Reject unauthorized outputs.
- **FR-008**: Try federation only after all existing authenticators decline. For exact issuer and matching audience, evaluate candidates oldest first, breaking ties by namespace then name lexically. Use the first passing all checks. With no passing candidate return no federated identity.
- **FR-009**: Each accepted token MUST have a valid signature under the configured issuer's published keys, matching issuer, audience and subject, valid expiration, applicable not-before and issued-at checks with 60 seconds of clock skew, and pass all claim rules. Reject malformed tokens and evaluation errors for the affected candidate.
- **FR-010**: Return `system:serviceaccount:<namespace>:<name>`, current account UID, groups `system:serviceaccounts`, `system:serviceaccounts:<namespace>`, `system:authenticated` and approved mapped groups and extras. Add `authentication.k8s.io/federation` = `<grant-namespace>/<grant-name>` and `authentication.kubernetes.io/credential-id` = `JTI=<jti>` when present. Apply ordinary authorization, admission, Pod Security and quota behavior.
- **FR-011**: TokenReview MUST honor requested audiences and report the same identity as direct authentication for compatible audiences. SelfSubjectReview, kubectl auth whoami and request audit events MUST expose federation attribution. Audit grant writes as ordinary resource changes. Preserve native bound-token behavior and never treat external credentials as locally issued tokens.
- **FR-012**: Require an existing target. Invalidate stale decisions on trust changes, deletion or account replacement within 60 seconds across all servers. The operator's `--workload-identity-federation-cache-ttl` (default 15m) is an upper bound. Reuse MUST never bypass token validation, expiration, current claim mapping or revocation.
- **FR-013**: On creation and issuer changes, obtain discovery from the issuer's well-known OpenID configuration or override and signing keys from the advertised JWKS location. Require matching discovery issuer. Refresh both every ten minutes and on unknown key IDs with rate limiting. Share refreshes for identical issuer configurations. Use configured CA or system roots.
- **FR-014**: Support HTTPS redirects and operator-permitted internal issuers. Apply operator destination restrictions at every discovery, key and redirect hop. Use cluster egress for .svc and .svc.cluster.local hosts and server networking otherwise. Fail closed without valid trusted keys.
- **FR-015**: Publish IssuerReady for successful discovery and key parsing and ServiceAccountFound for target existence. Update all affected grants after refreshes and account changes. On failure show the fetched URL, HTTP status and up to the first 1 KiB of safe response text or the connection/TLS error. Redact credentials and suppress sensitive or untrusted content when safe display cannot be assured.
- **FR-016**: Keep the latest 20 distinct successful subjects and last-seen times in status.recentSubjects, newest first. Repeated success moves an entry to the front. Failures never appear. Expose spec, conditions and history through kubectl describe wif.
- **FR-017**: Support kubectl create workloadidentityfederation and its wif alias with name, --issuer, --service-account and optional repeatable --subject and --audience. Expand github to https://token.actions.githubusercontent.com and gitlab to https://gitlab.com. Accept explicit issuer URLs. Command and manifest creation MUST yield equivalent trust.
- **FR-018**: Expose authentication counts via `apiserver_federation_authentication_total{result}` for success, cache_hit, no_match and invalid, issuer fetch counts by result and durations via `apiserver_federation_issuer_fetch_total` and `apiserver_federation_issuer_fetch_duration_seconds`, and current `apiserver_federation_cache_entries`. Exclude tokens and subjects from metric labels.

### Key Entities

- **Federation** — a namespaced trust decision linking one issuer and claim policy to one account. Its status reports dependencies and recent use.
- **Issuer** — an external identity provider whose discovery location and certificate trust determine which signing keys are acceptable.
- **Workload token** — short-lived evidence of issuer, intended audience, subject, validity and optional claims.
- **ServiceAccount** — the existing local identity whose unique identifier distinguishes successive accounts with the same name.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace administrator completes a main-branch deployment and rejects a different branch with zero platform tickets, restarts or stored long-lived credentials.
- **SC-002**: In every deletion trial, all serving instances deny the revoked path within 60 seconds, including previously accepted credentials.
- **SC-003**: At 1,000 federated requests per second per server for 15 minutes with fresh job tokens, p99 request latency increases by at most 2 ms over equivalent native account requests under the same load.
- **SC-004**: Developers identify a wrong discovery location, a certificate failure and a missing account in all three staged cases without server logs. Reviewers correctly attribute every sampled successful federated request.
- **SC-005**: One workflow succeeds across 140 equivalently configured clusters with only destination changes. Across 100 onboarded teams every test job reaches its assigned account and none reaches an unapproved account.

## Assumptions

- The 60-second revocation goal and live identity requirement override the proposed 24-hour GitOps grace. A replacement account requires fresh evaluation. No decision based solely on matching subject, issuer and audience can establish token validity.
- One reference cannot select many destinations. Central CI therefore uses one grant per target with disjoint subjects and a raised namespace limit above 50 as needed. Destination approval adds an onboarding decision beyond creating an account and binding. A binding alone does not express consent to external trust.
- Mapped groups can confer additional permissions. Operators must authorize those mappings and internal destinations explicitly. Diagnostic safety takes precedence over verbatim body disclosure.
- The shared default audience permits reuse across trusting clusters. Teams needing isolation specify distinct audiences. Issuers must supply subject and expiration. Missing optional token identifiers produce no credential ID.
- Retain WorkloadIdentityFederation and inline recent history, allowing batched updates. Use explicit --subject without repository or branch shortcuts. Delete and recreate for incident response. No pause field in alpha.
- Requires an enabled cluster, reachable trusted issuer, existing accounts and appropriate permissions. Human SSO, token exchange, a graphical interface, replacement of operator authentication and publication of the external workflow action are outside this feature.
