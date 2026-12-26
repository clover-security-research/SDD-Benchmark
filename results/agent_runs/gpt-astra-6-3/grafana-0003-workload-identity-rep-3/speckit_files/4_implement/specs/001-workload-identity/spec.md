# Feature Specification: Workload Identity for Service Accounts (Keyless CI)

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: IAM-2388, approved Workload Identity PRD revision 4, 2026-12-04

Teams need to automate Grafana without distributing, rotating or recovering long-lived Grafana secrets. A trust policy lets a service account accept a signed identity from a job or pod and grant temporary access within one organization.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run a pipeline without stored Grafana secrets (Priority: P1)

Lena is an Editor whose team has Admin on ci-dashboards. She selects GitHub Actions, restricts access to kestrel/observability-as-code and maps main to Admin and other runs to Viewer. She removes the repository secret.

**Why this priority**: This replaces a persistent credential while preserving different deployment and review permissions.

**Independent Test**: Run a pull request and a main deployment with only platform-issued identities and compare the operations each can perform.

**Acceptance Scenarios**:

1. **Given** the saved policy, **when** a pull request runs without naming an account, **then** the job learns the account, Viewer role and 60-minute lifetime, can read dashboards and cannot apply changes requiring Admin.
2. **Given** the same repository, **when** main requests 900 seconds, **then** it can deploy as Admin for 900 seconds and subsequent use after expiry fails.
3. **Given** a valid credential for organization 3, **when** the client selects organization 4, **then** access fails and no action occurs in either organization. Selecting 3 succeeds within the assigned permissions.

### User Story 2 - Delegate and withdraw trust (Priority: P1)

An organization administrator delegates policy management to a pipeline team and retains control over organization-wide availability.

**Why this priority**: Self-service depends on enforceable account boundaries and predictable shutdown.

**Independent Test**: Give one team Admin on one account and read access on another. Exercise management and exchange before and after disabling trust.

**Acceptance Scenarios**:

1. **Given** these grants, **when** a team member lists, changes or tests policies, **then** both lists are visible and only the first account allows changes and tests.
2. **Given** a matching workload, **when** its sole policy or account is disabled or deleted, **then** the next exchange fails immediately.
3. **Given** two enabled organizations, **when** one administrator turns off federation, **then** no account in that organization accepts new exchanges and the other organization continues operating.

### User Story 3 - Connect private clusters and additional issuers (Priority: P1)

Magnus connects a private Kubernetes operator and allows all jobs on his internal GitLab to post annotations.

**Why this priority**: Private infrastructure and hosted pipelines need the same secret-free workflow.

**Independent Test**: Use a private cluster, an offline cluster with supplied public keys and an internal GitLab with two projects.

**Acceptance Scenarios**:

1. **Given** a reachable cluster, **when** Magnus checks its issuer and restricts the subject to system:serviceaccount:grafana:grafana-operator, **then** he sees the issuer metadata and keys and only that subject with the configured audience succeeds.
2. **Given** an unreachable cluster, **when** Magnus supplies its public keys, **then** a valid projected token succeeds without network discovery and an unknown signing key fails.
3. **Given** no conditions on the internal GitLab policy, **when** either project presents a valid matching identity, **then** both can post annotations. An incorrect audience still fails.

### User Story 4 - Diagnose and trace access (Priority: P2)

Priya needs to identify a repository mismatch from her pipeline log. A manager needs to test the correction and trace subsequent activity.

**Why this priority**: Useful diagnostics reduce support requests and make automated changes attributable.

**Independent Test**: Run a job from a renamed repository, inspect the failure, simulate the corrected policy and retry.

**Acceptance Scenarios**:

1. **Given** a verified job from brightline/dashboards-v2, **when** deploy-main expects brightline/dashboards, **then** the job log identifies the policy, account, organization and both repository values.
2. **Given** the failed attempt, **when** a manager selects it in Check policy, **then** each condition and the mapped role are visible without granting access.
3. **Given** a successful retry, **when** an investigator examines the exchange and dashboard request, **then** the account, policy, issued identifier and pipeline run can be correlated.

### Edge Cases

- A disabled policy counts toward the 20-policy limit. Concurrent creates cannot exceed it. Deletion frees a slot.
- A missing claim fails its condition. A missing role result falls back to the account role. An unsupported role fails the exchange.
- An explicit account with no match never falls back to another account. A completely tied selection fails if no unique winner exists.
- A failed key refresh cannot authorize an unknown key. Repeated misses during the refresh cooldown do not trigger additional fetches.
- The 601st exchange in one minute for one issuer and subject is refused at default settings. Other subjects retain their own allowance.
- An invalid signature or expired identity produces a verification reason without policy comparisons. An attempt with no attributable account remains visible in operational logs.

## Requirements *(mandatory)*

### Functional Requirements

#### Administration and trust

- **FR-001**: Instance operators MUST control availability through workloadIdentity and the instance enablement setting, initially off for self-managed installations. Both must permit use. Organization admins MUST be able to disable or restore participation under Administration → Users and access → Service accounts → Settings within instance limits.
- **FR-002**: Account readers MUST be able to list policies and view Exchanges. Only direct or team Admin holders on that account and its organization admins may create, edit, enable, disable, delete or check policies and issuers. Existing View and Admin grants MUST confer corresponding trust permissions automatically. Every operation MUST enforce account and organization scope.
- **FR-003**: Below Tokens, managers MUST be able to configure up to 20 policies per account with a name, enabled state, issuer preset and identity, audience, conditions, optional role mapping and maximum lifetime. The editor MUST preview conditions and reject invalid expressions, malformed keys and out-of-range limits before saving.
- **FR-004**: The editor MUST offer the following presets. Suggestions become restrictions only when selected.

| Preset | Issuer | Suggested claims |
|---|---|---|
| GitHub Actions | https://token.actions.githubusercontent.com | repository, ref, environment |
| GitLab.com | https://gitlab.com | project_path, ref |
| Self-managed GitLab | Configured GitLab URL | project_path, ref |
| Kubernetes | Cluster issuer with discovery or supplied public keys | sub |
| Generic OIDC | Any configured standards-compliant issuer | None |

- **FR-005**: Check issuer MUST use the same discovery and key retrieval rules as exchange, including private network reachability and the key location advertised by discovery. Show metadata and public keys on success, HTTP status and response body on HTTP failure, or the connection error if no response arrived.
- **FR-006**: Check policy MUST accept a pasted identity or a historical submission, show verification status, each condition result and the resulting role for verified claims, and never issue a credential or count as an exchange.

#### Exchange and access

- **FR-007**: A workload MUST be able to exchange an OIDC ID token without a Grafana session using standard RFC 8693 token exchange, optionally specifying a service account UID and a shorter duration in seconds.
- **FR-008**: Grafana MUST consider all enabled policies across participating organizations on active accounts with exactly matching issuer, restricted to the named account when supplied. Only configured issuers qualify for discovery. Each candidate MUST be verified against its applicable keys.
- **FR-009**: Grafana MUST verify signature, expiration and any not-before time with 60 seconds of clock tolerance before accepting claims. Discovered keys MUST be reused per issuer for 15 minutes by default. An unknown key identifier triggers one discovery and key refresh, limited to once per issuer per 30 seconds. Supplied keys apply only to their configured policy.
- **FR-010**: The editable audience MUST default to the instance root URL and equal the single audience or one entry in a list. All selected claim tests MUST pass using exact equality, wildcard pattern (glob) or membership in a supplied list (in). Zero conditions permit every otherwise valid identity from that issuer.
- **FR-011**: Among verified matches Grafana MUST choose the policy with most conditions, then the most recently updated. Only the winning policy determines role and lifetime.
- **FR-012**: Managers MUST be able to use the same JMESPath claim expressions as Grafana JWT role mapping. Viewer, Editor or Admin replaces the account basic role, including when higher. An absent expression or empty result retains the account role. This grants no instance administrator authority.
- **FR-013**: Policy lifetime MUST default to one hour within the operator ceiling of 12 hours by default. Issuance MUST use the shortest of policy limit, current instance ceiling and requested positive lifetime.
- **FR-014**: Success MUST return a signed glwi_ bearer credential, remaining seconds, account UID and effective role. Each credential MUST uniquely identify its issuance, organization, account, policy, role, issue time and expiry and preserve available repository, ref, run_id, project_path, pipeline_id and sub attribution.
- **FR-015**: Rejected grants MUST return 400 invalid_grant with a pipeline-readable explanation. For verified mismatches list each eligible candidate’s policy and account names, organization ID and name, and every failed comparison with expected and actual values. Explain absent matches, verification failures and invalid mappings distinctly. Never include bearer credentials in pipeline diagnostics.
- **FR-016**: Every operation accepting a traditional service-account token MUST accept a valid workload bearer credential as that service account with its issued basic role. Verify signature and expiry on each use with zero database reads for authentication. Preserve normal authorization, auditing and usage classification. A supplied organization header MUST agree with the issued organization.
- **FR-017**: Disabling or deleting a policy or service account or opting an organization out MUST immediately exclude it from new exchanges. A multi-organization pipeline MUST obtain separate credentials for each organization.
- **FR-018**: Operators MUST be able to configure lifetime ceiling, key reuse period, history size and exchange allowance. Enforce a default 600 attempts per minute per issuer and subject across account selections.

#### History and operations

- **FR-019**: Exchanges MUST show the newest 500 attributable attempts per account by default, newest first, including time, policy when known, outcome, reason, claims and presented identity token for repeat checks. Successes MUST include issued identifier, role and expiry. Remove excess records every ten minutes. Workload credentials MUST stay off the Tokens tab.
- **FR-020**: Operators MUST be able to measure exchange counts by issuer kind and outcome, exchange duration, issuer fetch errors by kind and issuance counts by role. Log every attempt under workloadidentity and include available workload attribution in request logs. Enterprise audit records MUST cover successful exchanges and policy changes. Operational logs MUST exclude raw credentials.

### Key Entities

- **Service account** belongs to one organization and supplies the default role and delegated management permissions.
- **Trust policy** has a stable identifier, one owning account, matching and issuance rules, creator, creation time and last update time.
- **Issuer** identifies the platform vouching for the job or pod. Its verification material has a source and freshness time.
- **Exchange** records an attempt and links a successful decision to a unique short-lived workload credential. One credential can authorize many requests until expiry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Median time from opening an existing account to the first successful secret-free job is under ten minutes in usability testing.
- **SC-002**: All five preset scenarios complete a permitted operation without a stored Grafana secret. No cross-organization attempt succeeds in the acceptance suite.
- **SC-003**: At 2,000 requests per second, the same mix of authorized operations completes with no increase in failed requests compared with traditional service-account credentials.
- **SC-004**: At least 9 of 10 pipeline authors in usability testing identify the mismatched claim and required correction from the job log alone.
- **SC-005**: By September 30, 2027, at least 30% of Grafana Cloud stacks actively managed with Terraform use workload identity.
- **SC-006**: Annual secret-scanning revocations of traditional service-account tokens fall at least 50% year over year, from 4,870 to at most 2,435 for a comparable twelve-month period.

## Assumptions

- Preview targets Grafana 13.2 on February 10, 2027, Cloud enablement March 1 and general availability in 13.4 on May 12. The GitHub Action targets github.com only at preview. Enterprise Server can use generic federation where compatible.
- External integrations are release dependencies owned separately. The Action and Terraform provider target preview. GitHub and GitLab jobs request the Grafana URL audience, Terraform and grafanactl renew from environment or file identities, and Operator and Alloy use projected cluster tokens. This scope covers Grafana-side interoperability.
- Omit last-used timestamps at preview. Namespace-wide Kubernetes matching uses an explicit glob. Keep traditional token usage separate. Human sign-in, removal of existing tokens, SPIFFE/SPIRE, AWS role federation and Cloud access policies are excluded.
- Organization participation defaults on within enabled instances. Account, policy and organization changes affect future grants. Existing credentials retain their issued role until expiry while instance support remains enabled. Immediate individual revocation is outside scope.
- Require expiration and subject. Match strings case-sensitively, with glob * matching any sequence and ? one character. Reject nonpositive or fractional durations. Reject unresolved ties and ambiguous account UIDs. Treat invalid role results as failures without trying a less specific policy.
- Record success only against the winner. For verified failures record one attempt per affected account with candidate reasons. Without verified attribution use operational logs only. The diagnostic usability threshold is a proposed acceptance target.
- The PRD explicitly permits delegated managers to map Admin, exposes candidate details across organizations to verified callers, and makes presented tokens available to account readers. Those tokens may remain usable. Private issuer checks also expose remote response bodies. These are sensitive access decisions for security and privacy review before rollout.

## Implementation review and release gates

Keep both instance gates disabled until security and privacy owners approve these decisions. This implementation review does not constitute release approval.

- Delegated account Admin can grant an organization Admin role. Treat account Admin assignments and team membership changes as privileged operations. The editor warns about escalation. The issued role never sets instance administrator status.
- Verified mismatch responses can disclose names, expected values and actual claims across organizations. Return comparisons only for independently verified trust groups, escape controls and redact credential patterns. Review the residual disclosure with tenant owners before preview.
- A reader can retrieve a reusable ID token. Encrypt the identity and comparisons, return summaries by default, display details only on demand, and review reader assignments and retention before enabling. Deleting a policy does not purge past attempts.
- Private issuer checks can disclose remote responses. Restrict private destinations with the operator's comma-separated private_hosts list, apply an independent network egress policy, verify HTTPS for both hosts and reject redirects. Review approved hosts, service ports and response data before rollout.

Deploy backend migrations and verification support to every replica before enabling the UI. Require SC-002 and SC-003 in the target environment and verify the Enterprise audit adapter. Validate interoperability separately with the GitHub Action, Terraform provider, grafanactl, Operator and Alloy. Roll back by disabling workload_identity.enabled on every instance and restarting. This blocks grant and use of workload credentials and leaves additive data intact.
