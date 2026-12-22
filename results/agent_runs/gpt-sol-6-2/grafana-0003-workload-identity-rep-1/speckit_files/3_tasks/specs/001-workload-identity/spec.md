# Feature Specification: Workload Identity for Service Accounts

**Feature Branch**: Unassigned (detached checkout)

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved Keyless CI PRD, revision 4 (IAM-2388).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run CI without stored Grafana credentials (Priority: P1)

A pipeline author uses the job's OIDC identity to obtain a short-lived Grafana credential for Terraform or deployment automation.

**Why this priority**: Removing stored Grafana credentials is the primary customer outcome.

**Independent Test**: Run an authorized GitHub Actions workflow with no Grafana secret and use the credential to read a dashboard.

**Acceptance Scenarios**

1. **Given** a trusted repository with a branch-based role mapping, **when** a pull request and a main-branch job each exchange their identity, **then** the pull request receives Viewer access and the main job receives its authorized deploy role.
2. **Given** a policy in org A, **when** a workload uses its credential with org A or omits the organization selector, **then** access follows the issuing service account's permissions. Selecting org B fails.
3. **Given** multiple eligible policies, **when** a workload exchanges with or without a service account UID, **then** Grafana applies the corresponding candidate scope and deterministic match order.

### User Story 2 - Delegate trust policy management (Priority: P1)

A pipeline-owning team with Admin on a service account configures and checks trust for that account.

**Why this priority**: Pipeline owners can onboard without recurring org-admin intervention.

**Independent Test**: Grant an Editor service-account Admin, then create, check, disable and delete a policy with that identity.

**Acceptance Scenarios**

1. **Given** an account manager selects GitHub Actions, **when** they open the editor, **then** they see the preset issuer, default audience and suggested claims and can preview the conditions.
2. **Given** a private Kubernetes issuer approved by the operator, **when** the manager checks it and runs a pod using a projected token, **then** they can verify reachability and exchange the pod's identity. A pasted key set also supports an unreachable Kubernetes issuer.
3. **Given** a dedicated self-managed GitLab issuer, **when** a manager saves a policy with no claim conditions, **then** a signed, current job identity with the matching audience can exchange.
4. **Given** a read-only user or a manager from another organization, **when** they attempt to change or check a policy outside their grants, **then** the action is denied.

### User Story 3 - Diagnose failures and trace activity (Priority: P2)

A pipeline author diagnoses exchange failures in job output. A service account manager reviews recent outcomes and checks a policy with a locally supplied identity token.

**Why this priority**: Self-service troubleshooting and attribution help teams adopt and operate keyless CI.

**Independent Test**: Submit a wrong repository claim with a valid signature and inspect the job output and authorized history.

**Acceptance Scenarios**

1. **Given** a verified token whose claim fails a condition, **when** exchange fails, **then** the job sees the failure category and claim name. Authorized history identifies the affected account and policy with permitted diagnostic detail.
2. **Given** an invalid signature or expired credential, **when** the workload exchanges, **then** it receives the appropriate failure category and no Grafana credential.
3. **Given** a manager supplies a token to Check policy, **when** it is checked, **then** the manager sees condition results and the resulting role without a credential being issued.
4. **Given** successful jobs and subsequent Grafana requests, **when** an operator investigates activity, **then** they can correlate the successful exchange, service account, issued credential ID and available pipeline attribution.

### Edge Cases

- Reject malformed tokens, missing required claims, invalid signatures, tokens outside their validity window and unmatched audiences.
- A missing claim fails its condition. Audience matching supports a single value or a list and uses exact equality.
- For equally specific matches, prefer the latest update. Use policy UID in ascending order if update times are identical.
- Unknown signing keys trigger a bounded refresh. An unverified issuer cannot trigger a fetch for an unconfigured issuer.
- Reject invalid explicit lifetimes, unexpected role results, forbidden role elevation and requests exceeding the rate limit.
- Disabling the feature, organization, account or policy prevents new exchanges immediately after the change takes effect. Issued credentials remain valid until expiry within their original organization.
- Failures that cannot be attributed to a service account from verified identity data contribute to operational records only.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Trust policies MUST belong to one service account. Managers can create, edit, enable, disable and delete up to 20 policies per account, including disabled policies. A policy has a name, issuer, audience, conditions, optional role mapping and maximum lifetime.
- **FR-002** The editor MUST provide GitHub Actions (repository, ref, environment), GitLab.com and self-managed GitLab (project path, ref), Kubernetes (subject), and generic OIDC presets. Kubernetes supports supplied signing keys. Managers can preview conditions and edit the audience, which defaults to the instance's public root URL.
- **FR-003** Matching MUST require the exact issuer and audience and every configured claim condition. Conditions support exact equality, glob patterns and membership in a configured list. An empty condition list leaves issuer, audience, signature and time checks in force.
- **FR-004** Optional role mapping MUST support the claim-expression syntax used by existing JWT sign-in and resolve to Viewer, Editor or Admin within the service account's granted authority. An empty mapping or empty result inherits the service account role. Invalid results or a role above the account's authority fail exchange.
- **FR-005** The policy lifetime MUST default to one hour and stay within the operator's limit, which defaults to 12 hours. A workload can request a shorter positive lifetime in seconds. Requests above the policy limit are capped at that limit.
- **FR-006** Exchange MUST accept a workload's OIDC identity token through OAuth token exchange without a Grafana session. An optional service account UID limits candidates to that account. Otherwise, consider eligible policies instance-wide. Among verified matches, prefer the most conditions, then the latest update, then the ascending policy UID.
- **FR-007** Grafana MUST verify the signature and token validity times with 60 seconds of clock tolerance. An expiration is required and a not-before time is checked when present. Issuer discovery and key retrieval MUST respect the operator's outbound trust rules at each destination, including private issuers explicitly permitted by the operator. Supplied Kubernetes keys use the policy's own trust settings. Discovered keys are reused for 15 minutes by default, with an unknown-key refresh at most once per 30 seconds per issuer.
- **FR-008** Exchange MUST default to 600 requests per minute per issuer and subject. Success returns a signed short-lived Bearer credential recognizable by its `glwi_` prefix, lifetime, service account UID and effective role. Identity and policy validation failures return HTTP 400 with `invalid_grant` and a pipeline-readable reason. Rate-limited requests receive a distinct throttling response.
- **FR-009** Unauthenticated diagnostics MUST identify safe failure categories and, for verified tokens, relevant failed claim names without exposing other tenants' identities, policy settings, expected values or raw token data. Authorized history provides within-account policy and claim context. Check issuer shows reachability, sanitized discovery and key information, and safe failure status. Check policy shows condition results and role without issuing a token.
- **FR-010** Workload credentials MUST work wherever service-account credentials are accepted and preserve service-account identity, authorization and auditing. A supplied organization selector must match the credential's issuing organization. Authenticating a workload credential adds zero per-request database lookups.
- **FR-011** The service account page MUST expose trust policy management and an Exchanges tab. History shows the newest 500 attributable entries per account by default, including time, policy, outcome, reason and approved claims. Successful entries include credential ID, role and expiry. Workload credentials appear in Exchanges only. History accepts no reusable credentials for retention and its view is limited by service-account read permission. Pruning runs every 10 minutes.
- **FR-012** Service-account read grants MUST allow policy and history viewing. Service-account Admin and org admins MUST be able to manage and check policies within their scope. Org admins can disable the feature for their org. Only instance operators control the instance setting, lifetime ceiling, issuer freshness, rate limit and history size. Instance enablement defaults off and is subject to the `workloadIdentity` feature gate.
- **FR-013** Exchanges MUST produce operational records and counts by issuer kind and outcome, duration measurements, issuer fetch failure counts and issuance counts by role. Enterprise auditing includes successful exchanges and policy changes. Authenticated requests include available approved attribution such as repository, ref, run, project, pipeline and subject, without credential material.
- **FR-014** Preview interoperability MUST cover GitHub.com Actions and Terraform. Supported workflows include GitLab.com and self-managed GitLab CI with an explicit audience, CLI and Terraform reading identity from environment or file and renewing before expiry, and Grafana Operator and Alloy consuming projected Kubernetes identities. These workflows require no stored Grafana secret.
- **FR-015** The feature MUST preserve human OIDC sign-in and existing static service-account token behavior. SPIFFE/SPIRE, AWS IAM-role federation and Cloud access-policy credentials are outside scope.

### Key Entities *(include if feature involves data)*

- **Service account** — Organization-owned automation identity with existing roles and permissions.
- **Trust policy** — Account-specific rules for issuer, audience, claims, effective role and maximum credential lifetime, plus enabled state and update time.
- **Issuer trust material** — Discovery metadata and signing keys associated with an issuer or explicitly supplied for a Kubernetes policy.
- **Workload credential** — Time-limited Grafana credential bound to one organization, account, policy, role and attribution record.
- **Exchange record** — Timestamped success or attributable failure with authorized diagnostics and issuance metadata when applicable.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In usability testing, median time to complete setup and make a first authorized Grafana request is under 10 minutes.
- **SC-002** GitHub Actions, GitLab.com, self-managed GitLab, Kubernetes and a generic OIDC issuer each complete an end-to-end workflow with zero stored Grafana credentials.
- **SC-003** A fleet using workload credentials sustains 2,000 authorized Grafana requests per second under the same test conditions as a fleet using existing service-account credentials, with no reduction in successful throughput at that rate.
- **SC-004** All cross-org attempts in acceptance testing are denied, including explicit organization selection. Default-lifetime credentials expire after one hour and shorter requests expire at their requested lifetime.
- **SC-005** All representative invalid signature, expired token, wrong audience and failed claim-condition cases produce distinct actionable failure categories in pipeline logs.
- **SC-006** By the end of Q3 2027, 30% of Grafana Cloud stacks with an active Grafana Terraform provider use Workload Identity. Secret-scanning revocations of static service-account tokens decrease by 50% year over year.

## Assumptions

- The preview GitHub Action covers github.com. Enterprise Server issuers can use generic OIDC if compatible. The preview policy list omits a last-used timestamp. Kubernetes namespace-wide matching uses the existing glob operator. Static service-account token usage remains outside Exchanges.
- PRD rollout targets are internal dogfood on 2026-12-14, design-partner preview on 2027-01-18, public preview 13.2 on 2027-02-10, Cloud on 2027-03-01 and GA 13.4 on 2027-05-12. External integration releases depend on their respective maintainers.
- A role mapping can reduce access or restore access up to the account's granted role. The main-branch Admin example therefore requires an Admin service account. Across organizations, one pipeline obtains a separate credential for each intended account.
- To preserve tenant confidentiality and prevent credential reuse, public errors use bounded diagnostics and history retains approved claim fields only. Managers use a fresh token for Check policy. Issuer checks show sanitized diagnostics and approved private destinations remain supported.
- For a verified failure, history records the attempt once per attributable candidate account with relevant policy results. Unattributable failures are counted and logged without claims. A pasted key set applies only to its own policy.
- Rate-limit exhaustion yields HTTP 429. Equal update times use ascending policy UID, and the optional not-before claim is enforced when supplied.
