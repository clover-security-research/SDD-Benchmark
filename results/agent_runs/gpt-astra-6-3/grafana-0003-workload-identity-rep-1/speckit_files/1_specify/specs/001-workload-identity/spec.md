# Feature Specification: Workload Identity for Service Accounts (Keyless CI)

**Feature Branch**: Detached checkout at `688b14290a6`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved IAM-2388 PRD, revision 4. Let jobs and pods use Grafana without storing a long-lived Grafana credential.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Deploy from a trusted repository (Priority: P1)

Lena, an Editor with team-granted Admin on ci-dashboards, configures GitHub Actions trust for kestrel/observability-as-code. She removes the repository secret and uses the same account for plans and deployments.

**Why this priority**: Teams can retire a permanent secret without an administrator handling every workflow change.

**Independent Test**: Run a pull request and a main-branch deployment with only platform-issued identities.

**Acceptance Scenarios**:

1. **Given** a repository condition and branch mapping, **when** the pull request exchanges its identity, **then** it receives Viewer for one hour and can read dashboards but cannot change them.
2. **Given** the same policy, **when** main runs, **then** it receives Admin in the account's organization and can apply changes without changing the account's stored role.
3. **Given** another repository, **when** it requests access, **then** the exchange fails and its job log identifies the repository mismatch.

### User Story 2 - Trust internal workloads (Priority: P1)

Magnus connects a private Kubernetes cluster and grants every job on his dedicated GitLab instance access to an annotations account.

**Why this priority**: Private infrastructure and shared CI platforms need different trust boundaries.

**Independent Test**: Use a projected pod identity and two distinct internal GitLab projects with separate issuer policies.

**Acceptance Scenarios**:

1. **Given** a reachable private issuer, **when** Magnus checks it and restricts the subject to system:serviceaccount:grafana:grafana-operator, **then** only that subject with the configured audience qualifies.
2. **Given** an unreachable cluster, **when** Magnus supplies its public keys, **then** a correctly signed matching pod identity succeeds without discovery.
3. **Given** no conditions on the internal GitLab policy, **when** both projects present valid identities for Grafana, **then** both can post annotations and a different issuer cannot use that policy.

### User Story 3 - Control access across organizations (Priority: P1)

An administrator wants one pipeline to manage several organizations while preserving separate grants.

**Why this priority**: Each organization must retain control of its own resources.

**Independent Test**: Configure two organizations with overlapping policies and request each account separately.

**Acceptance Scenarios**:

1. **Given** an account selected by UID, **when** a request names another organization, **then** access is denied and the original organization remains unchanged.
2. **Given** two eligible organizations, **when** one opts out, **then** new exchanges targeting it cease immediately and the other continues to work.
3. **Given** a reader without account Admin, **when** they inspect policies and history, **then** they can read both but cannot modify or test policies.

### User Story 4 - Explain and investigate exchanges (Priority: P2)

Priya uses job output to report a renamed repository. Her manager checks the failed attempt, corrects the condition and traces the next deployment.

**Why this priority**: Teams need to resolve failures and attribute changes without distributing credentials.

**Independent Test**: Submit a mismatch, check the recorded attempt against a corrected policy, then rerun the job.

**Acceptance Scenarios**:

1. **Given** a verified identity with a mismatch, **when** Priya reads the failure, **then** she can identify the expected and actual repository without a Grafana session.
2. **Given** a recorded attempt, **when** the manager checks it, **then** each condition and resulting role are visible without issuing a credential.
3. **Given** a successful rerun, **when** the manager investigates a dashboard change, **then** the request identifies the pipeline run and history shows the grant and expiry.

### Edge Cases

- At 20 policies, including disabled ones, reject another creation even during concurrent changes. Deletion frees a slot.
- Missing claims fail their conditions. An empty condition list still requires signature, time, issuer and audience checks.
- A named account without a match never falls back to a different account. Resolve identical update times by ascending policy UID.
- Reject malformed identities, unknown signing keys after refresh, invalid mappings and nonpositive or fractional requested seconds. Never issue a token on failure.
- A disabled or deleted policy or account cannot win another exchange. Already issued grants expire at their original deadline.
- A failed attempt with no identifiable account appears only in operational records.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Operators must control availability through the workloadIdentity toggle and instance enablement, off by default for self-managed installations. Organization admins must be able to opt out or restore participation under Service accounts settings within instance limits.
- **FR-002**: Account readers must see policies and exchange history only within their existing account scope. Direct and team-granted account Admin and organization admins must be able to create, edit, enable, disable, delete and check policies within scope without additional grants.
- **FR-003**: Below Tokens, managers must be able to preview conditions and manage up to 20 policies per account. Each has a name, enabled state, issuer, audience, conditions, optional role mapping and maximum lifetime.
- **FR-004**: Offer GitHub Actions (token.actions.githubusercontent.com) with repository, ref and environment suggestions, GitLab.com and self-managed GitLab with project_path and ref, Kubernetes with subject, and generic OpenID Connect (OIDC) with no suggestions. Supply hosted issuer addresses automatically and accept custom issuer addresses for the others.
- **FR-005**: Default the editable audience to the configured Grafana root URL. Require exact issuer equality, the configured audience among the identity's audiences and all conditions. Each condition compares a claim by exact equality, wildcard pattern (glob) or membership in a list. Allow zero conditions and show that all otherwise valid identities from that issuer qualify.
- **FR-006**: Check issuer must show discovery information and public signing keys or the failure status and diagnostic response body. Support permitted private destinations, discovered key locations and manually supplied Kubernetes public key sets scoped to their policy.
- **FR-007**: Workloads must be able to exchange a platform OIDC ID token without a Grafana login or secret, optionally specifying an account UID and shorter lifetime in seconds. Support the standard RFC 8693 exchange used by the named clients.
- **FR-008**: Verify signature against the candidate's trusted keys, expiration and any earliest valid time with 60 seconds of clock tolerance before accepting claims. Reuse discovered keys per issuer for 15 minutes by default. On an unknown key identifier refresh discovery and keys once, at most once per issuer in 30 seconds.
- **FR-009**: Consider all enabled matching policies across participating organizations on active accounts, restricted to the requested account when supplied. Choose the most conditions, then the latest update. Immediately exclude disabled or deleted accounts and policies.
- **FR-010**: Evaluate the winning policy's optional JMESPath expression over verified claims using Grafana's existing JWT role mapping syntax. Viewer, Editor or Admin replaces the account's basic role for this grant alone. An omitted expression or empty result inherits the account role.
- **FR-011**: Default policy lifetime to one hour, bounded by the operator maximum (12 hours by default). Issue for the shortest of the requested duration, policy limit and instance limit. Return a signed glwi_ bearer credential, lifetime in seconds, account UID and effective role.
- **FR-012**: Reject invalid grants with status 400 and invalid_grant. For signature or time failures explain that failure alone. For verified mismatches list each eligible candidate's policy, account, organization ID and name and every failed check with expected and actual values. Identify absent claims explicitly.
- **FR-013**: Accept valid workload credentials everywhere service-account credentials work. Verify signature and expiry on use. Apply normal service-account authorization, audit and usage accounting with the issued role. Accept an omitted or matching organization header and reject conflicts. Authentication must require zero database reads per use.
- **FR-014**: Check policy must accept a pasted identity or a selected history entry and report validation, condition results and mapped role without granting access. Flag expired historical identities even when showing their simulated results.
- **FR-015**: Show the newest 500 attributable attempts per account by default in Exchanges, newest first. Include time, policy if known, outcome, reason, claims and a reference to the presented identity for manager recheck. Successful entries also show issued identifier, role and expiry. Exclude workload credentials from Tokens. Prune excess entries every ten minutes.
- **FR-016**: Operators must be able to adjust history size, key reuse duration, lifetime ceiling and exchange limit. Default to 600 attempts per minute per issuer and subject. Reject excess attempts without issuing access or consuming another subject's allowance.
- **FR-017**: Record every exchange in server logs and report exchange counts by issuer kind and outcome, duration, issuer fetch failures by kind and grants by role. Enterprise audit records must include successful exchanges and policy changes. Request logs must carry available repository, ref, run ID, project path, pipeline ID and subject for attribution.
- **FR-018**: Support fresh exchanges before expiry for long-running clients. Preserve current static service-account token behavior and human sign-in throughout rollout.

### Key Entities

- **Trust policy** belongs to one service account in one organization. Its unique identifier, creator and creation and update times distinguish revisions and resolve competing matches.
- **Workload identity** is the platform's signed statement about a job or pod, its issuer, subject, intended recipients, validity and workload attributes.
- **Workload grant** binds a unique issued identifier to account ID and UID, organization, policy, role, issue and expiry times and available attribution.
- **Exchange record** associates an attempt and its evidence with the selected account or affected candidates and links successful attempts to the issued identifier.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Median time from opening account settings to the first successful secret-free job is under ten minutes in usability trials.
- **SC-002**: By September 30, 2027, at least 30% of Grafana Cloud stacks with active Terraform provider use have completed a workload exchange.
- **SC-003**: Annual secret-scanning revocations of static service-account tokens fall at least 50% from 4,870 to at most 2,435 over the next comparable twelve months.
- **SC-004**: In acceptance trials every supported issuer type completes a job without a stored Grafana secret, and zero cross-organization requests succeed.
- **SC-005**: At 2,000 requests per second, the same fleet workload completes with no higher failure rate or per-request database load than static service-account access.
- **SC-006**: In a usability trial at least nine of ten pipeline authors correctly identify the mismatched repository and required correction using job output alone.

## Assumptions

- Preview targets Grafana 13.2 on February 10, 2027 with the GitHub Action and Terraform provider, Cloud enablement March 1 and general availability in 13.4 on May 12. Preview Action support covers github.com only. Generic issuer support remains available independently.
- Omit last-used timestamps at preview. Use explicit glob conditions for namespace-wide Kubernetes access. Keep static token usage separate from Exchanges.
- Client releases are external dependencies. The Action and GitLab component request the Grafana URL as audience. Terraform and grafanactl renew from an environment or file identity. Operator and Alloy consume projected pod identities. Client code changes, human federation, static token retirement, SPIFFE/SPIRE, AWS role federation and Cloud access policies are outside this feature.
- Organization opt-out stops new issuance. Existing grants survive account and policy changes until expiry. A multi-organization pipeline obtains a separate grant per organization. A targeted ambiguous UID fails closed.
- The approved mapping permits Admin even above the account's basic role. Invalid nonempty results fail closed. Equal timestamps use the stable tie-break above.
- Record successes against the winner and attributable failures once per candidate account. Keep presented credentials protected for manager rechecks without displaying reusable secrets to readers or writing them to logs. Redact secrets from diagnostic bodies and claim values. Private issuer checks respect operator outbound access restrictions.
- For adoption reporting, active means provider activity in the preceding 30 days. The diagnostic trial threshold is an added acceptance target.
