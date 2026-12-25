# Feature Specification: Workload Identity for Service Accounts (Keyless CI)

**Feature Branch**: Detached checkout, feature directory `001-workload-identity`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: IAM-2388, approved PRD revision 4, 2026-12-04

Pipeline teams need to automate Grafana without storing or rotating a Grafana secret. A trust policy defines which signed statements (claims) from a workload's identity provider allow it to act as one service account for a limited time.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run a pipeline without stored secrets (Priority: P1)

An Editor with team-granted Admin on ci-dashboards authorizes one GitHub repository. Pull requests plan dashboard changes and the main branch applies them.

**Why this priority**: This removes the long-lived credential while preserving separate access for review and deployment.

**Independent Test**: Remove the Grafana secret and run both jobs against a test dashboard with no additional write grants.

**Acceptance Scenarios**:

1. **Given** the repository condition and a mapping granting Admin on main and Viewer otherwise, **when** both jobs exchange their platform identities, **then** each receives the expected role for 60 minutes and only main can update the dashboard.
2. **Given** a valid workload token, **when** a client requests another organization, **then** access is denied even if the same repository has a policy there.
3. **Given** a reader without account Admin, **when** they view policies and try to change one, **then** viewing succeeds and the change fails.

### User Story 2 - Trust private and hosted workloads (Priority: P1)

An organization admin connects a private cluster operator and deployment jobs from an internal GitLab instance to separate accounts.

**Why this priority**: These teams need independent control over which workloads can deploy.

**Independent Test**: Use a projected cluster identity and two projects on one internal GitLab issuer.

**Acceptance Scenarios**:

1. **Given** a reachable private issuer, **when** the admin checks it and restricts the subject to system:serviceaccount:grafana:grafana-operator, **then** discovery and keys are visible and only that subject succeeds with the configured audience.
2. **Given** an unreachable cluster, **when** the admin supplies its public keys, **then** the same valid identity succeeds without network discovery.
3. **Given** an internal GitLab policy without conditions, **when** either project presents a valid identity for the configured audience, **then** both can post annotations and an identity from another issuer fails.

### User Story 3 - Diagnose and investigate exchanges (Priority: P2)

A pipeline author diagnoses a repository mismatch from job output. A manager reviews the failure and tests a correction.

**Why this priority**: Self-service troubleshooting reduces support requests and makes changes attributable.

**Independent Test**: Submit a renamed repository, check its history entry against the corrected policy and rerun.

**Acceptance Scenarios**:

1. **Given** a verified identity with a mismatched repository, **when** exchange fails, **then** the author can identify the policy, expected repository and supplied value without Grafana access.
2. **Given** the failed entry, **when** the manager checks it, **then** each condition and resulting role are shown without issuing credentials.
3. **Given** a successful retry, **when** a reader investigates, **then** Exchanges shows both outcomes and the issued identifier can be correlated with the run. Tokens contains no workload entries.

### User Story 4 - Control rollout and stop issuance (Priority: P1)

Operators set instance limits and organization admins stop new exchanges locally.

**Why this priority**: Administrators need a predictable boundary for access and incident response.

**Independent Test**: Configure two organizations and repeat exchanges after each control changes.

**Acceptance Scenarios**:

1. **Given** two enabled organizations, **when** one admin opts out in service account settings, **then** only that organization's new exchanges stop.
2. **Given** a targeted exchange, **when** its account or sole policy is disabled or deleted, **then** the next attempt fails immediately and cannot select another account.

### Edge Cases

- A missing required claim fails even with a wildcard. An audience list succeeds if any entry exactly matches.
- A more specific policy with a failed condition cannot outrank a complete match. Equal timestamps resolve by ascending policy identifier.
- An unknown signing key after refresh, expired identity beyond tolerance or unverifiable issuer yields no credential.
- An account with 20 disabled policies still cannot add a twenty-first. Concurrent creations must respect the same limit.
- A request above the allowed lifetime receives the allowed maximum. Zero, negative and fractional seconds are rejected.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Operators MUST control availability through the workloadIdentity toggle and instance enablement, off by default for self-managed installations. Both must permit use. Organization admins MUST be able to opt out under Administration → Users and access → Service accounts → Settings. Local settings cannot override instance restrictions.
- **FR-002**: Account readers MUST be able to list policies and exchanges. Account Admin granted directly or through a team and organization admins within their organization MUST be able to create, edit, check, disable, enable and delete policies without separate grants. Existing View and Admin permissions must include corresponding trust policy rights. Every operation must enforce account and organization scope.
- **FR-003**: Below Tokens, managers MUST be able to maintain up to 20 policies per account, each with one owner account, name, enabled state, issuer, audience, conditions, optional role mapping and maximum lifetime. Show a live condition preview and reject invalid settings without replacing a saved policy.
- **FR-004**: The editor MUST offer GitHub Actions (https://token.actions.githubusercontent.com, suggest repository, ref and environment), GitLab.com (https://gitlab.com) and self-managed GitLab (entered URL), both suggesting project_path and ref, Kubernetes (cluster issuer, suggest sub), and Generic OIDC (entered issuer, no suggestions). Default the editable audience to the full configured Grafana root URL.
- **FR-005**: Check issuer MUST show discovery information and public keys or the failure status and response body with sensitive values removed. Check policy MUST accept a pasted identity or history selection, report validation, each condition and mapped role, and never issue a token.
- **FR-006**: Workloads MUST be able to exchange an OIDC ID token without a Grafana session using standard RFC 8693 token exchange, optionally specifying an account UID and shorter lifetime in seconds. A successful exchange returns a glwi_ bearer token, remaining seconds, account UID and effective role.
- **FR-007**: Grafana MUST consider enabled policies on active accounts in enabled organizations instance-wide with an exact issuer match. An account UID restricts this set without fallback. Only configured issuers qualify for discovery. Verify the signature against each applicable trust source, require expiry and check any earliest-use time with 60 seconds of leeway.
- **FR-008**: Support hosted and private discovery and advertised key locations subject to operator outbound controls. Kubernetes managers MUST also be able to supply public keys for offline verification, scoped to their policy. Reuse discovered keys per issuer for 15 minutes by default. On an unknown key identifier retry discovery and keys once, at most once per issuer per 30 seconds.
- **FR-009**: The audience MUST contain the exact policy audience and every condition MUST pass. Support exact equality, glob pattern matching and membership in a supplied list. Empty conditions accept all otherwise valid identities from that issuer. Select the most conditions, then most recently updated, then the tie rule above.
- **FR-010**: Optional JMESPath mapping over verified claims MUST follow Grafana's existing JWT role expression semantics. Viewer, Editor or Admin replaces the account basic role for this token only. An absent expression or empty result uses the account role. Reject evaluation errors and other results without falling back to another policy.
- **FR-011**: Default the policy lifetime to one hour capped by the operator maximum (default 12 hours). Reject policies exceeding that maximum. Issuance MUST use the shortest of the current operator limit, policy limit and requested duration when supplied.
- **FR-012**: Rejected grants MUST return 400 invalid_grant with a pipeline-readable explanation. For verified mismatches list each eligible policy name, account name, organization ID and name, and expected and actual values for every failed check. Explain signature or time failures separately without policy details. Explain when no candidate exists. Never echo credentials.
- **FR-013**: Operators MUST be able to set the exchange limit (default 600 attempts per minute per issuer and subject), discovery cache duration and history size. Excess attempts must be rejected with a rate-limit explanation without blocking unrelated subjects.
- **FR-014**: Every operation accepting a service-account token MUST accept a valid signed workload bearer token as that account with its issued basic role, normal access checks, audit identity and usage accounting. Reject tampered or expired tokens. Accept an omitted or matching organization header and reject a conflicting one. Authentication must require no database lookup.
- **FR-015**: Account or policy disablement or deletion MUST stop new grants immediately. Workload credentials MUST stay out of Tokens. Exchanges MUST show the newest 500 attempts per account by default, including failures, newest first, with excess records removed every ten minutes.
- **FR-016**: History MUST include time, applicable policy, outcome, reason, claims and the presented identity for manager rechecking. Successes also include issued identifier, role and expiry. Readers must never receive reusable credentials. Record every attempt in server logs, including failures without an attributable account.
- **FR-017**: Operators MUST see exchange counts by issuer kind and outcome, duration, issuer fetch failures by kind and issuance counts by role. Enterprise audit records MUST cover successful exchanges and policy changes. Request logs MUST correlate account, organization, policy and issued identifier with available repository, ref, run ID, project path, pipeline ID and subject. Exclude raw credentials from logs.
- **FR-018**: Grafana MUST support clients using the Grafana URL as audience, including GitHub Actions and GitLab CI, renewed exchanges before expiry by Terraform and grafanactl using environment or file identities, and projected identities used by Grafana Operator and Alloy. Existing static service-account authentication must continue unchanged.

### Key Entities

- **Service account** belongs to one organization and supplies default permissions and delegated managers.
- **Trust policy** has a stable identifier, creator, creation and update times, eligibility rules and grant limits for one account.
- **Issuer** identifies the platform signing workload claims. Its discovery information and public keys have a freshness period.
- **Workload identity** is the platform's signed evidence of subject, intended audience, validity and job context.
- **Workload token** identifies the grant, account ID and UID, organization, policy, role, issue and expiry times and originating workload.
- **Exchange record** links an attempt to an account and, when known, a policy and issued grant.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Median time from opening an existing account to the first successful secret-free job is under ten minutes in usability testing.
- **SC-002**: All five issuer presets complete an authorized operation without stored Grafana credentials. All cross-organization and expired workload token tests deny access.
- **SC-003**: At 2,000 requests per second, a representative fleet completes the same workload with no additional authentication failures or greater per-request authentication load on persistent storage than static tokens.
- **SC-004**: At least 90% of usability participants identify a repository mismatch and the necessary correction using only job output.
- **SC-005**: By September 30, 2027, at least 30% of Grafana Cloud stacks with active Terraform provider usage use Workload Identity.
- **SC-006**: Annual static service-account token revocations from secret scanning fall by at least 50% from the 4,870 baseline to at most 2,435.

## Assumptions

- Preview supports github.com in the GitHub Action. GitHub Enterprise Server integration is deferred. Omit last-used timestamps at preview, use explicit glob conditions for namespace-wide subjects and keep static-token usage separate from Exchanges.
- External client releases are coordinated dependencies. The GitHub Action and Terraform provider target public preview 13.2 on February 10, 2027. Cloud enablement targets March 1 and general availability targets 13.4 on May 12. This specification covers Grafana behavior. Human login, static token retirement, Cloud access policy federation, SPIFFE/SPIRE and AWS role federation are excluded.
- Issuers supply signed identities with a subject and expiry. Operators must permit required private destinations or managers must supply Kubernetes keys. Offline keys require manual rotation.
- Existing grants remain valid until expiry after account, policy or organization issuance stops. Multi-organization automation exchanges separately for each account. Exact ties use stable identifiers for reproducibility.
- Record a successful exchange only against the winner. Record verified failures once per eligible account, grouping candidate reasons. Unattributable failures remain in server logs only. History rechecks use the retained identity within Grafana without exposing its raw value to readers or managers.
- The PRD permits mapped Admin even above the account's default role and exposes candidate organization details to verified callers. These are explicit permission and disclosure implications for review before rollout.
- The 90% diagnostic target is an assumed usability benchmark. Compare revocations over the first full year following general availability with the PRD baseline.
