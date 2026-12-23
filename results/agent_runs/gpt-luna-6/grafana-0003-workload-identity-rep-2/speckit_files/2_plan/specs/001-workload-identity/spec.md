# Feature Specification: Workload Identity for Service Accounts

**Feature Branch**: `001-workload-identity`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Workload Identity for Service Accounts (Keyless CI) — approved product requirements document, rev 4, 2026-12-04."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Authenticate an automated workload without a stored Grafana secret (Priority: P1)

A pipeline author configures a supported CI job or Kubernetes workload to present its platform-issued identity. The workload exchanges that identity for short-lived access to a service account and uses that access for its normal Grafana tasks. The author does not need to create or store a Grafana token in pipeline configuration.

**Why this priority**: This is the core security and usability outcome: automation can access Grafana without a long-lived Grafana credential.

**Independent Test**: Configure one supported workload and one service-account trust policy, then confirm the workload can complete an allowed Grafana task without any Grafana secret configured in the workload.

**Acceptance Scenarios**:

1. **Given** an enabled service account with a trust policy matching a workload's valid platform identity, **When** the workload requests Grafana access, **Then** it receives a short-lived credential for that service account and can perform actions allowed by its assigned role.
2. **Given** a matching policy with no custom lifetime, **When** the workload receives access, **Then** that access expires after one hour.
3. **Given** a workload asks for a shorter lifetime than the policy allows, **When** access is issued, **Then** the issued access expires within the requested lifetime.
4. **Given** a workload identity that does not match an enabled policy, **When** it requests access, **Then** it receives no Grafana access and gets a readable explanation of the failed checks.
5. **Given** a service account with a role mapping based on identity claims, **When** two matching workloads produce different configured roles, **Then** each workload receives only the role selected for its identity, limited to Viewer, Editor, or Admin.

---

### User Story 2 - Configure and manage which workloads a service account trusts (Priority: P1)

A service-account manager creates, reviews, tests, edits, disables, or deletes trust policies for the service account they manage. They can choose a common issuer preset or provide an issuer and conditions directly, and can constrain a policy to specific repositories, branches, projects, environments, or Kubernetes subjects.

**Why this priority**: Workloads must be explicitly trusted and constrained before they can act as service accounts. Management by the pipeline-owning team makes setup self-service.

**Independent Test**: A service-account manager configures a policy, tests it with a sample identity, and verifies that matching identities are accepted while identities failing any configured condition are rejected.

**Acceptance Scenarios**:

1. **Given** a manager with Admin permission on a service account, **When** they create a trust policy using an issuer preset, **Then** the policy includes suggested issuer and condition values that the manager can review and edit.
2. **Given** a manager enters claim conditions, **When** the policy is saved, **Then** the policy can require exact values, glob patterns, or membership in a list, and all configured conditions must match.
3. **Given** a policy with no conditions, **When** a valid identity from its issuer requests access, **Then** the identity is accepted if it meets the policy's other requirements.
4. **Given** an issuer that Grafana can reach, **When** the manager checks the issuer, **Then** Grafana reports whether its identity metadata and signing keys can be retrieved, including useful response details when the check fails.
5. **Given** a manager with a sample identity token, **When** they check a policy, **Then** they can see each condition result and the role the policy would grant without issuing access.
6. **Given** a service account that already has 20 trust policies, **When** a manager attempts to add another, **Then** the system prevents creation and explains the policy limit.
7. **Given** a manager disables or deletes a policy, **When** a workload subsequently attempts an exchange against that policy, **Then** the policy cannot authorize new access.

---

### User Story 3 - Diagnose a failed exchange from the workload's own logs (Priority: P2)

A pipeline author whose exchange fails can identify which policy was considered, which service account and organization it belongs to, and what identity check failed. They can pass the details to the service-account manager and correct the workflow without needing access to the Grafana user interface.

**Why this priority**: Pipeline authors are often not Grafana administrators. Actionable errors reduce support requests and shorten recovery time when a repository or other identity claim changes.

**Independent Test**: Attempt an exchange with an identity that has an incorrect repository claim and confirm the workload output identifies the expected and received values and the relevant policy and service account.

**Acceptance Scenarios**:

1. **Given** an identity that fails a policy condition, **When** its exchange is rejected, **Then** the error identifies the policy, service account, organization, failed claim, expected value, and actual value when available.
2. **Given** an identity with an invalid signature or expired validity period, **When** its exchange is rejected, **Then** the error identifies the signature or time validation failure without suggesting that a policy condition matched.
3. **Given** multiple policies for the presented issuer, **When** none match, **Then** the error provides the relevant failure details for the applicable enabled policies, or only the named service account's policies when the workload supplied one.

---

### User Story 4 - Review exchange history and contain access (Priority: P2)

A service-account manager or authorized viewer reviews successful and failed exchanges to understand which workloads used the service account and when. An org admin can stop new exchanges for a service account or organization when access should no longer be granted.

**Why this priority**: Managers need a practical way to investigate workload access and to respond quickly when a policy or service account is no longer trusted.

**Independent Test**: Generate successful and failed exchanges, then verify that an authorized user can review their outcomes and that disabling the service account, policy, or organization-level feature prevents new exchanges.

**Acceptance Scenarios**:

1. **Given** exchange activity for a service account, **When** a user with service-account read permission opens its exchange history, **Then** they can review the most recent 500 successful and failed attempts, including time, policy, outcome, reason, identity claims, and the presented identity token.
2. **Given** an exchange in history, **When** an authorized manager reviews it, **Then** they can use the presented identity token for a policy check without issuing another credential; for successful exchanges they can also see the issued credential's identifier, role, and expiry.
3. **Given** an unauthorized user, **When** they attempt to view trust policies or exchange history, **Then** the system denies access according to service-account permissions.
4. **Given** a service account is disabled or deleted, **When** a workload attempts a new exchange for it, **Then** no new access is issued.
5. **Given** an org admin disables Workload Identity for their organization, **When** any workload requests an exchange for that organization, **Then** no new access is issued.
6. **Given** an issued workload credential, **When** it is used in a different organization, **Then** it cannot act outside the organization of its service account.

## Edge Cases

- An identity token has an issuer that is unknown, unreachable, or temporarily unable to provide current signing keys; the exchange fails with a useful issuer or key retrieval reason.
- A signing key has rotated and the presented identity refers to a key not in the current cached key set; the system refreshes issuer keys within its refresh limits before rejecting the exchange.
- A token's audience contains the policy audience among multiple audience values; the policy audience is considered matched.
- A token is not yet valid, is expired, or has a time boundary within the allowed 60-second clock leeway; validity is evaluated consistently with that leeway.
- Several policies match the same identity; the policy with the greatest number of conditions is selected, with the most recently updated policy breaking a tie.
- A role mapping is empty or yields no role; the service account's own role is used. A mapping that yields a value outside Viewer, Editor, or Admin cannot grant an unsupported role.
- A requested credential lifetime exceeds the policy's maximum or the instance maximum; the request cannot extend the configured maximum.
- An issuer uses a private address unreachable from Grafana; a manager may provide a signing key set for a Kubernetes policy when issuer discovery cannot be reached.
- A policy is disabled or deleted, or its service account is disabled or deleted, between configuration and a later exchange; it cannot authorize a new exchange.
- A single issuer and subject exceed the exchange rate limit; excess exchanges are rejected with a clear rate-limit reason.
- History exceeds its per-service-account limit; only the newest 500 exchange records remain available.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow a service account to have up to 20 trust policies, each of which can be independently enabled, disabled, edited, or deleted.
- **FR-002**: Each trust policy MUST identify its name, issuer, audience, optional identity conditions, optional role mapping, and maximum credential lifetime.
- **FR-003**: The system MUST offer setup guidance for GitHub Actions, GitLab.com, self-managed GitLab, Kubernetes, and generic OIDC issuers. The GitHub Actions preset in the initial release MUST target GitHub.com.
- **FR-004**: The default audience MUST be the Grafana instance's public URL. A manager MUST be able to change it, and an identity MUST match when its audience values include the policy audience.
- **FR-005**: A policy MUST match only when the identity issuer and audience match and every configured condition holds. Conditions MUST be optional and MUST support exact equality, glob matching, and membership in a list.
- **FR-006**: A policy MAY map identity claims to Viewer, Editor, or Admin. When the mapping is empty or produces no role, access MUST use the service account's role.
- **FR-007**: A policy's default maximum credential lifetime MUST be one hour. An instance operator MUST be able to configure the instance maximum, defaulting to 12 hours; a policy maximum MUST NOT exceed that instance maximum, and a workload MAY request a shorter lifetime.
- **FR-008**: The system MUST allow an unauthenticated workload to exchange a valid platform-issued OIDC identity for Grafana access when it matches an enabled policy. No Grafana login or stored Grafana credential may be required for the exchange.
- **FR-009**: The workload MUST be able to exchange an identity without knowing its service account in advance. It MAY name a service account to restrict policy evaluation to that account. When multiple policies match, the system MUST choose the policy with the most conditions, breaking ties by most recent update.
- **FR-010**: Before granting access, the system MUST verify the identity signature, issuer, audience, configured conditions, and validity period, allowing no more than 60 seconds of clock leeway for time claims.
- **FR-011**: On successful exchange, the system MUST return a bearer credential, its expiry duration, the service account identity, and the role that credential carries.
- **FR-012**: On a failed exchange, the system MUST return an explanation suitable for a pipeline log. It MUST identify applicable policy, service account, and organization details and explain failed checks with expected and actual values when available. Signature and time validation failures MUST be identified directly.
- **FR-013**: Workload credentials MUST be accepted anywhere service-account credentials are accepted and MUST act with the role granted by the matching policy. They MUST remain limited to the service account's organization.
- **FR-014**: Disabling or deleting a policy or its service account MUST stop new exchanges through that policy or account immediately. An organization admin MUST be able to disable Workload Identity for their organization.
- **FR-015**: Workload credentials MUST not appear as individually managed service-account tokens. Workload access MUST be reviewable through exchange history.
- **FR-016**: Authorized users MUST be able to review the latest 500 successful and failed exchanges for a service account, including time, policy, outcome, reason, identity claims, and the presented identity token. They MUST be able to select a presented token for a policy check without issuing access. Successful records MUST also show the issued credential identifier, role, and expiry. Older records MUST be removed as newer history is retained.
- **FR-017**: A service-account manager MUST be able to check issuer reachability and signing-key availability, and to check a policy against a sample identity without issuing access.
- **FR-018**: The system MUST support issuer discovery and key retrieval for public and private OIDC issuers. A Kubernetes policy MUST support manager-supplied signing keys for clusters Grafana cannot reach.
- **FR-019**: The system MUST enforce a configurable exchange rate limit of 600 exchanges per minute per issuer and subject by default.
- **FR-020**: A workload identity feature setting MUST be disabled by default at the instance level, and an org admin MUST be able to turn it off for their organization.
- **FR-021**: Trust-policy and exchange-history access MUST follow service-account permissions: users with service-account read access can view them; service-account managers with Admin access and org admins can create, edit, delete, and check policies.
- **FR-022**: The supported setup experience MUST provide documented integrations for GitHub Actions, GitLab CI, Terraform, grafanactl, Kubernetes-based operators, and Alloy to obtain and refresh short-lived access using their platform identity.
- **FR-023**: Activity from a workload credential MUST retain its identity attribution in request records so administrators can associate Grafana actions with the originating pipeline or workload.

### Key Entities *(include if feature involves data)*

- **Trust policy**: A service-account-owned rule describing a trusted issuer, expected audience, optional identity claim conditions, optional role selection, maximum lifetime, and enabled state.
- **Workload identity**: A short-lived identity issued by a CI system or Kubernetes platform that identifies a job or workload through claims such as repository, branch, project, run, or service-account subject.
- **Workload credential**: A short-lived Grafana credential issued to a workload after its identity satisfies a trust policy; it carries the service account, organization, role, policy, expiry, and relevant attribution.
- **Exchange record**: A record of a successful or failed attempt to exchange a workload identity, associated with the service account and policy when known and containing the presented identity token, diagnostic details, and attribution.
- **Issuer**: An identity provider that issues signed workload identities and publishes, or allows an administrator to provide, the information needed to validate them.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability testing, at least 90% of pipeline owners can complete a supported workload setup in under 10 minutes without filing an administrator support request.
- **SC-002**: A correctly configured supported workload completes its first exchange and an allowed Grafana action without a Grafana credential stored in its pipeline or workload configuration.
- **SC-003**: A pipeline author can identify the failed policy check from the exchange error alone in at least 90% of tested configuration-error scenarios.
- **SC-004**: At least 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity by the end of Q3 2027.
- **SC-005**: Grafana token secret-scanning revocations of `glsa_` credentials decrease by 50% year over year after rollout.
- **SC-006**: At a workload fleet rate of up to 2,000 Grafana requests per second, users experience no measurable request latency degradation compared with equivalent service-account credentials.

## Assumptions

- The first release's GitHub Actions preset and integration target GitHub.com. GitHub Enterprise Server issuer support is deferred.
- A role mapping that produces a value other than Viewer, Editor, or Admin fails closed: no workload credential is issued.
- Kubernetes namespace-wide subject patterns are entered using the policy's glob condition; there is no separate namespace shortcut.
- Exchange history remains separate from static service-account token usage history in this release. The history shows the last-used time per trust policy in the policy list.
- Workload credentials use existing service-account organization boundaries and authorization semantics, including support for the org selection header where applicable.
- The operator or platform administrator can supply valid Kubernetes signing keys when Grafana cannot reach the issuer. Other generic OIDC issuers require issuer discovery to be reachable.
- Instance operators control instance-wide defaults; org admins control whether the feature is available in their organization; service-account managers own policy setup for the service accounts they administer.
