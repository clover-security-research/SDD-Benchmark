# Feature Specification: Workload Identity Federation

**Feature Branch**: `[001-workload-identity]`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Workload Identity for Service Accounts (Keyless CI), as described in the supplied product requirements document."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Exchange workload identity for Grafana access (Priority: P1)

A pipeline author or workload operator configures a job or pod to present its platform-issued identity. When the identity matches a service account's trust policy, the workload receives short-lived Grafana access and can perform actions allowed by its assigned role without storing a Grafana secret.

**Why this priority**: This is the core outcome: automated Grafana access without long-lived credentials in workloads.

**Independent Test**: Configure one trusted workload, exchange its valid identity, and use the returned access for an allowed Grafana action. Verify an invalid or untrusted identity is denied.

**Acceptance Scenarios**:

1. **Given** an enabled policy matches the identity's issuer, audience, and claims, **When** the workload requests access, **Then** it receives short-lived access for the associated service account and selected role.
2. **Given** claims map a pull-request job to Viewer and a main-branch job to Admin, **When** each job exchanges its identity, **Then** each receives the mapped role; if mapping yields no role, the service account's role is used.
3. **Given** an invalid, expired, not-yet-valid, or unmatched identity, **When** it requests access, **Then** no credential is issued and the failure is explained in actionable terms.
4. **Given** multiple policies match, **When** a policy is selected, **Then** the match with the most conditions wins, with the most recently updated policy breaking ties.
5. **Given** a workload credential is used for an action available to service accounts, **When** authorization is evaluated, **Then** it acts as the associated service account and cannot cross that account's organization boundary.

### User Story 2 - Configure and manage trust policies (Priority: P1)

A service account manager defines which external workloads can act as a service account. An organization administrator can manage all policies in the organization and turn Workload Identity off for that organization.

**Why this priority**: Authorized managers must be able to establish and revoke workload trust before teams can use federation.

**Independent Test**: Create a policy as an authorized manager, inspect and disable it, then verify it no longer permits exchanges. Verify a user without permission cannot change it.

**Acceptance Scenarios**:

1. **Given** a user has Admin permission on a service account, **When** they create or change a policy, **Then** the policy is associated only with that account and is available for enable, disable, and delete actions.
2. **Given** a policy has an issuer and audience, **When** its manager configures optional claim conditions, a role mapping, and a maximum lifetime, **Then** subsequent exchanges apply those settings.
3. **Given** an account already has 20 policies, **When** a manager tries to create another, **Then** creation is rejected with a clear explanation.
4. **Given** an issuer is reachable, **When** a manager checks it, **Then** they can inspect its discovery information and signing keys; failed retrieval shows the reported status and response details.
5. **Given** an issuer cannot be reached by Grafana, **When** a manager supplies a signing key set for a Kubernetes policy, **Then** identities signed by those keys can be evaluated.
6. **Given** a manager checks a presented or recorded identity against a policy, **When** evaluation finishes, **Then** each condition and the resulting role are shown without issuing a credential.
7. **Given** an organization administrator disables Workload Identity for the organization, **When** a workload requests new access, **Then** its exchange is denied.

### User Story 3 - Diagnose exchanges and review activity (Priority: P2)

A pipeline author can understand an exchange failure from the pipeline output. A service account manager can review recent successful and failed exchanges to troubleshoot and investigate use.

**Why this priority**: Self-service error explanations reduce setup delays, and history supports account-level oversight.

**Independent Test**: Cause a claim mismatch and verify the pipeline output identifies the expected and actual values. Then inspect the recorded exchange as an authorized manager and verify unauthorized access is denied.

**Acceptance Scenarios**:

1. **Given** an identity has the issuer of an enabled policy but fails a claim condition, **When** exchange fails, **Then** the explanation identifies the policy, service account, organization, and failed condition with expected and actual values.
2. **Given** an exchange succeeds or fails, **When** a user with service account read permission views history, **Then** they see time, policy, outcome, reason, and presented identity claims; success entries also show the issued credential's ID, role, and expiry.
3. **Given** more than 500 exchanges are recorded for an account, **When** history is viewed, **Then** it shows the 500 most recent entries.
4. **Given** signature or time validation fails, **When** the author reads the exchange error, **Then** it identifies that validation failure rather than reporting a claim mismatch.

### User Story 4 - Use supported workload platforms (Priority: P2)

Teams use their existing CI systems, Kubernetes workloads, or another standards-compliant OIDC issuer to obtain and refresh Grafana access using platform-issued identities.

**Why this priority**: Platform coverage makes keyless access usable in the environments customers already operate.

**Independent Test**: Exchange valid identities from the supported platforms and a configured generic issuer; verify each matching policy grants the expected access without a stored Grafana credential.

**Acceptance Scenarios**:

1. **Given** GitHub Actions on github.com, GitLab.com, self-managed GitLab, or Kubernetes is configured with a matching policy, **When** its workload requests access, **Then** it exchanges its platform-issued identity successfully.
2. **Given** an issuer without a preset is configured as generic OIDC, **When** a matching identity is presented, **Then** the workload receives access.
3. **Given** a workload requests a shorter lifetime than the policy maximum, **When** exchange succeeds, **Then** the credential respects that request; otherwise it uses the policy default, within the instance maximum.
4. **Given** an integrated client has a valid platform identity when access nears expiry, **When** it refreshes, **Then** it obtains replacement access without a Grafana secret.

### Edge Cases

- An identity's audience contains several values; a policy matches if its audience is among them.
- An issuer's keys rotate and the presented key is not in the cached set; the issuer keys are refreshed subject to refresh limits before rejecting the exchange.
- A policy has no claim conditions; any otherwise valid identity from its issuer and audience is accepted.
- A workload may optionally name a service account to limit policy evaluation; otherwise matching enabled policies across service accounts are considered.
- Issuer metadata directs Grafana to a separate key location, or an issuer is reachable only through the instance's private network.
- A requested lifetime is invalid or exceeds policy or instance limits; no issued credential may exceed those limits.
- Disabling or deleting an account or policy stops new exchanges immediately. Already-issued credentials remain valid only until their expiry.
- The issuer and subject reach the exchange rate limit; no credential is issued and the workload receives an understandable failure.
- Required identity claims are missing, malformed, or unusable for a condition or role mapping; no credential is issued.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST let service account managers with Admin permission create, view, edit, enable, disable, delete, and check policies for their account. Organization administrators MUST manage all policies in their organization.
- **FR-002**: Each policy MUST belong to exactly one service account; no service account may have more than 20 policies.
- **FR-003**: A policy MUST define a name, issuer, audience, optional conditions, optional role mapping, and maximum lifetime.
- **FR-004**: Setup guidance MUST cover GitHub Actions, GitLab.com, self-managed GitLab, Kubernetes, and generic OIDC. GitHub Actions support for this release MUST cover github.com.
- **FR-005**: The default audience MUST be the instance's public URL and be editable. The identity's audience claim MUST contain the configured audience.
- **FR-006**: Conditions MUST support equals, glob, and in operators; all configured conditions MUST hold. Conditions MAY be omitted.
- **FR-007**: Role mapping MUST evaluate identity claims to Viewer, Editor, or Admin. If absent or it returns no role, the service account's role MUST be used.
- **FR-008**: Policy lifetime MUST default to one hour and may be increased up to an instance limit, default 12 hours. Workloads MAY request a shorter lifetime.
- **FR-009**: Workloads MUST be able to request exchange without a Grafana session by presenting a signed OIDC identity. Evaluation MUST consider enabled policies matching its issuer and MAY be limited to a supplied service account UID.
- **FR-010**: Before granting access, the system MUST validate signature, issuer, expiry, not-before time, audience, and conditions, allowing no more than 60 seconds of time leeway.
- **FR-011**: The most specific matching policy, measured by number of conditions, MUST be selected; most recently updated wins a tie.
- **FR-012**: Successful exchange MUST return a bearer credential, expiry duration, service account UID, and role.
- **FR-013**: Failed exchange MUST return an actionable description. Policy mismatch details MUST include policy, service account, organization, and failed conditions with expected and actual values. Signature and time failures MUST be identified.
- **FR-014**: Workload credentials MUST be accepted wherever service account credentials are accepted and authorize as the associated account with the credential's role, within that account's organization.
- **FR-015**: Disabling or deleting an account or policy, or disabling the feature for an organization, MUST prevent new exchanges immediately.
- **FR-016**: Workload credentials MUST be short-lived and MUST NOT appear in the static service account token list.
- **FR-017**: Authorized service account readers MUST be able to see the 500 most recent successful and failed exchanges, including time, policy, outcome, reason, and identity claims; successful entries MUST also include issued credential ID, role, and expiry.
- **FR-018**: Policy checking MUST evaluate a pasted or recorded identity without issuing a credential.
- **FR-019**: The system MUST support standard issuer discovery and signing keys, including private network issuers. Kubernetes policies MUST also allow a manager-supplied key set for unreachable issuers.
- **FR-020**: Issuer information MUST be cached for 15 minutes by default. An unknown key MUST trigger a refresh, no more than once per issuer every 30 seconds.
- **FR-021**: Exchanges MUST be limited to 600 per minute per issuer and subject by default.
- **FR-022**: Workload Identity MUST default to off at the instance level. Instance operators MUST configure the instance lifetime ceiling, cache duration, rate limit, and history size. Organization administrators MUST be able to turn it off for their organization.
- **FR-023**: Every exchange MUST be recorded. Authorized policy managers MUST be able to see the last-used time for each policy.
- **FR-024**: Workload attribution claims MUST be available in request activity and audit records to identify which pipeline or workload acted.
- **FR-025**: GitHub Actions, GitLab CI, Terraform tooling, grafanactl, Grafana Operator, and Alloy MUST support obtaining and refreshing access from platform-issued identities without storing a Grafana credential in the workload.

### Key Entities *(include if feature involves data)*

- **Trust policy**: Rules defining which issuer identities may act as a service account, with audience, conditions, role mapping, lifetime, and enabled state.
- **Workload identity**: A signed identity from a CI platform, Kubernetes, or another OIDC issuer, with claims evaluated against policies.
- **Workload credential**: Short-lived Grafana access associated with a service account, role, organization, and workload attribution.
- **Exchange record**: A bounded history entry for a successful or failed attempt, with identity claims and diagnostic details.
- **Service account**: The existing Grafana identity whose permissions and organization boundary govern workload access.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of supported workload owners complete setup in under 10 minutes without needing an organization administrator after service account access has been delegated.
- **SC-002**: At least 90% of deliberately misconfigured exchanges are diagnosed from pipeline output alone, without opening Grafana or contacting support.
- **SC-003**: 100% of issued credentials expire within the requested lifetime, policy maximum, and instance maximum.
- **SC-004**: Workload credentials are denied access to organizations other than their associated service account's organization in 100% of authorization checks.
- **SC-005**: At 2,000 workload-authenticated API requests per second, database activity is no greater than for the same workload using service account credentials.
- **SC-006**: By the end of Q3 2027, 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity.
- **SC-007**: Static service account credential revocations by secret scanning decrease 50% year over year.
- **SC-008**: Authorized managers can inspect at most the latest 500 exchanges per account, and unauthorized users cannot access that history.

## Assumptions

- GitHub Enterprise Server issuers are outside preview scope; GitHub Actions support covers github.com.
- Policy lists show a last-used time because the design mock indicates it and it helps managers identify active policies.
- Kubernetes namespace-wide subject shortcuts are not separate controls; managers express them with the glob condition.
- Workload exchange history remains separate from static service account token usage history.
- Issued credentials remain valid until expiry when an account or policy is disabled or deleted; those actions stop new exchanges immediately.
- GitHub Action, GitLab CI component, Terraform provider, grafanactl, Grafana Operator, and Alloy integrations are in scope, with availability following the product launch plan.
- Grafana Cloud enablement follows its planned launch; self-managed instances start with the feature disabled.
- AWS IAM-role federation, SPIFFE/SPIRE, Grafana Cloud access policy credentials, and human OIDC sign-in changes are out of scope.

