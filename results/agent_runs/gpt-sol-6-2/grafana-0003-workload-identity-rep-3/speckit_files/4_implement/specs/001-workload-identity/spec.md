# Feature Specification: Workload Identity for Service Accounts

**Feature Branch**: Detached checkout  
**Created**: 2026-12-08  
**Status**: Draft  
**Input**: Workload Identity for Service Accounts (“Keyless CI”), PRD rev 4, IAM-2388

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run CI without a stored Grafana credential (Priority: P1)

As a pipeline author, I want my job to exchange its platform identity for temporary Grafana access so it can plan and deploy changes without a Grafana secret.

**Why this priority**: It removes the long-lived credential from the main automation workflow.

**Independent Test**: Run a pull request and a main-branch deployment against one service account with no stored Grafana token.

1. **Given** a GitHub Actions policy for the repository, **when** a pull request runs, **then** it receives Viewer access and can read but cannot perform an Admin-only change.
2. **Given** the same policy maps main to Admin, **when** a main-branch job runs, **then** it can perform the authorized deployment.
3. **Given** the job has a valid workload token for org A, **when** it selects org B, **then** access is denied even if the same pipeline also manages org B.

### User Story 2 - Set up and diagnose trust without an org admin (Priority: P2)

As a service account manager, I want to configure and test trust for my workloads so my team can resolve failed exchanges independently.

**Why this priority**: Teams own their pipeline configuration and need to fix it directly.

**Independent Test**: As an Editor with Admin on a single service account, set up private Kubernetes and self-managed GitLab policies and verify their outcomes.

1. **Given** an allowed private Kubernetes issuer, **when** the manager checks it and tests a projected token with the expected subject, **then** the checks show issuer reachability and the expected match and role without issuing credentials.
2. **Given** a self-managed GitLab policy with no conditions, **when** a valid job token with the configured audience is exchanged, **then** it succeeds regardless of project.
3. **Given** a valid token for a verified repository or project that fails a condition on its selected account, **when** exchange fails, **then** the pipeline log identifies the actionable failure and the account manager can inspect the corresponding history.
4. **Given** a user with read access only, **when** they inspect an account, **then** they can view its policies and history but cannot change or check policies.

### User Story 3 - Control rollout and trace activity (Priority: P3)

As an org admin or instance operator, I want to control availability and trace exchanges so I can manage a rollout and investigate automation activity.

**Why this priority**: Administrators need controls and evidence before broad adoption.

**Independent Test**: Exchange and use a workload token, review its attribution, then disable trust and retry.

1. **Given** an enabled policy and account, **when** either is disabled or deleted or the org opts out, **then** subsequent exchanges through it fail immediately.
2. **Given** successful and failed exchanges, **when** an authorized viewer opens Exchanges, **then** at most the newest configured number appear and issued workload tokens are absent from Tokens.
3. **Given** a successful exchange followed by a Grafana operation, **when** an operator investigates, **then** available verified pipeline identifiers let them correlate the operation with its source.

### Edge Cases

- An audience can be a single value or a list. A missing condition claim or type mismatch fails that condition. Empty conditions still require verified issuer, audience and time validity.
- At the policy limit, another create fails without changing existing policies. Multiple matching policies follow the ranking in FR-009.
- An unavailable issuer, unknown signing key after refresh, invalid signature, expired identity or future validity start outside the allowed leeway fails the exchange.
- An excessive lifetime request is capped. Zero, negative and malformed requests fail. Unsupported role mapping results fail the exchange.
- Unknown account selectors and unauthenticated or unverifiable claims reveal no account or policy details. Unattributable attempts produce an operational outcome without creating an account history entry.
- Existing issued credentials expire naturally after account or policy disablement or deletion or org opt-out. Instance-wide disablement also stops workload-token authentication.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Each trust policy MUST belong to exactly one service account. Managers MUST be able to create, view, edit, enable, disable and delete policies in the account UI, with at most 20 policies per account, including disabled policies.
- **FR-002** Policies MUST support a name, issuer, audience, optional conditions, optional role mapping and maximum credential lifetime.
- **FR-003** The editor MUST offer GitHub Actions and GitLab.com with their known issuer defaults, self-managed GitLab and generic OIDC with an entered issuer, and Kubernetes with an issuer and optional pasted verification keys. It MUST suggest repository, ref and environment for GitHub, project path and ref for GitLab, and subject for Kubernetes, and preview configured conditions.
- **FR-004** Audience MUST default to the instance root URL and be editable. The presented identity MUST contain that audience.
- **FR-005** A match MUST require exact issuer equality and all configured conditions to pass. Conditions MUST support exact equality, glob matching and membership in a configured list. The editor MUST explicitly show when a policy trusts every otherwise valid identity from that issuer and audience.
- **FR-006** A role mapping MUST evaluate verified claims using the same expression syntax as Grafana's existing JWT role mapping. Its Viewer, Editor or Admin result replaces the service account's basic role for that credential. An absent or empty result uses the account role. The resulting identity MUST remain subject to org-scoped permissions.
- **FR-007** The policy maximum MUST default to one hour and be configurable up to the instance ceiling, which defaults to 12 hours. A workload MUST be able to request a shorter lifetime.
- **FR-008** Workloads MUST be able to use standard token exchange with a platform-issued OIDC identity and without a Grafana session or stored Grafana credential. Successful exchange MUST return a short-lived Grafana bearer credential recognizable by its workload prefix, its expiry interval, the service account UID and effective role.
- **FR-009** Exchange MUST consider eligible policies for the issuer across the instance, optionally limited to a selected service account UID. It MUST choose the match with most conditions, then the latest update, then a stable tie-breaker. A supplied selector MUST never fall back to another account.
- **FR-010** Exchange MUST verify signature and expiration and honor a not-before claim when present, with 60 seconds of time leeway. Operators MUST be able to permit designated private issuers and verification destinations. Grafana MUST validate issuer identity during discovery and enforce outbound destination restrictions on discovery and verification requests, including redirects. Pasted Kubernetes keys MUST permit validation without reaching the issuer.
- **FR-011** Issuer key information MUST remain reusable for a configurable interval defaulting to 15 minutes. An unknown key MUST trigger a verification data refresh at most once per issuer every 30 seconds. Exchanges MUST be limited to a configurable rate defaulting to 600 per minute per verified issuer and subject.
- **FR-012** Rejected grants MUST return an invalid-grant outcome and a concise, actionable reason. Unverified, ambiguous or untargeted requests MUST receive generic diagnostics without policy, account or org enumeration. For a verified identity targeting an eligible account, the error MAY identify safely attributable failed checks using the disclosure rules in Assumptions.
- **FR-013** Workload credentials MUST work everywhere service account credentials are accepted, act as the owning service account with the issued basic role, preserve service account attribution and honor an explicitly selected org only if it is the credential's org. Authentication of ordinary requests MUST add no persistent-store reads compared with existing service account credentials.
- **FR-014** Instance, org, account and policy disablement MUST stop new exchanges immediately for their scope. Account or policy deletion MUST have the same effect. Operators MUST have an instance setting and rollout toggle. Org admins MUST have an org opt-out in Service account settings. Self-managed instances MUST default to disabled.
- **FR-015** Service account read access MUST allow policy and exchange history viewing in the owning org. Policy mutation and both checks MUST require Admin on that account or org admin authority in that org. Delegated managers MUST gain these permissions through existing service account grants.
- **FR-016** Check issuer MUST report reachability, verified issuer and key availability, and sanitized failure details including upstream status if available. Check policy MUST accept a fresh identity, show verification and condition results and the mapped role, and issue no credential. History MUST support reviewing recorded check results without replaying original credentials.
- **FR-017** Exchanges MUST show the most recent successes and safely attributable failures, their time, policy, outcome, reason and permitted verified claim summaries. Success entries MUST include credential ID, role and expiry. History viewing MUST be capped at the configured size, default 500 per account, with older entries removed within 10 minutes. Issued workload credentials MUST appear as exchange metadata only.
- **FR-018** Grafana MUST report exchange counts by issuer type and outcome, exchange duration, issuer retrieval failures by issuer type and credential issuance by role. It MUST record exchange outcomes in operational logs, successful exchanges and policy changes in Enterprise audit logs, and available verified repository, ref, run, project, pipeline and subject attribution on workload requests. Raw presented and issued credentials MUST be omitted from history, logs and diagnostics.
- **FR-019** Supported workflows MUST cover GitHub Actions, GitLab CI, the Terraform provider, grafanactl, Grafana Operator and Alloy. CI integrations MUST request the Grafana audience and make the exchanged credential available to the job. Terraform and grafanactl MUST read the external identity from environment or file and renew Grafana access before expiry using available fresh identity. Kubernetes integrations MUST accept a projected identity file.
- **FR-020** The public preview MUST include the GitHub Action and Terraform support. Rollout targets are 13.2 public preview on 2027-02-10, Grafana Cloud availability from 2027-03-01 and GA in 13.4 on 2027-05-12. Human sign-in, static service account credential deprecation, SPIFFE/SPIRE, AWS IAM role federation and Grafana Cloud access policy federation are outside scope.

### Key Entities

- **Service account** — Grafana automation identity owned by one org, with delegated management and a basic role.
- **Trust policy** — Account-owned rule for issuer, audience, claims, role and credential lifetime.
- **Issuer** — External identity provider with discoverable verification information or manager-supplied Kubernetes keys.
- **Workload credential** — Temporary Grafana identity tied to an account, org, policy, role, attribution and expiry.
- **Exchange record** — Account-scoped outcome and diagnostic metadata for an exchange, including issued credential metadata on success.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Reference workflows on GitHub Actions, GitLab.com, self-managed GitLab and Kubernetes each complete an authorized Grafana operation with zero stored Grafana credentials.
- **SC-002** All cross-org access attempts in the acceptance matrix are denied, including explicit requests to switch orgs. Separate exchanges allow a multi-org pipeline to operate in each authorized org.
- **SC-003** At 2,000 authenticated Grafana requests per second, workload credentials sustain the same request throughput as static service account credentials with no increase in failed requests due to authentication.
- **SC-004** Median setup time is under 10 minutes in usability testing with delegated service account managers. At least 90% of sampled pipeline authors correctly identify the next step for a representative failed exchange using their job log alone.
- **SC-005** By the end of Q3 2027, 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity. Static service account tokens revoked by secret scanning decrease 50% year over year.

## Assumptions

- The preview GitHub Action supports github.com. Enterprise Server issuers can use Generic OIDC where compatible. The policy list omits last-used timestamps, Kubernetes namespace matching uses the existing glob operator, and static service account usage history is outside this release.
- OIDC issuers supply signed, expiring identities and verification keys. Private discovery requires an operator-approved destination reachable from Grafana, including approval for any separate key host. Use static Kubernetes keys where the network path is unavailable. The PRD's unrestricted discovery and raw upstream response display are replaced with controlled reachability and sanitized diagnostics.
- To protect credentials and org boundaries, history retains approved claim summaries and check outcomes instead of original bearer tokens. A manager running a new Check policy supplies a fresh token. Public failures omit org names and IDs, account and policy names, and expected and actual claim values. For a verified identity targeting an eligible account, actionable messages can name the failed check or claim. Account-specific detail is available through authorized history and checks.
- Failed attempts are recorded once per safely attributable account with the best applicable policy, or only operationally if no account can be attributed. An org is enabled when the instance enables the feature unless the org opts out.
- Exact ranking ties use policy UID order. Claim comparisons are case-sensitive, glob matches the full string, and membership means the scalar claim equals an entry in the configured list. Invalid role expressions fail policy validation. A nonempty result outside the supported roles fails closed.
- Explicit Admin mapping is delegation to the matched workload, so the editor displays it before saving, and it is authorized by the same account Admin grant required to manage the policy. A request that specifies another org is rejected. Policy and account changes govern future issuance, while already issued credentials use their issued role until expiry unless instance-wide authentication is disabled.
- Integration releases depend on their maintainers. Rollout targets and adoption metrics come from the PRD. The 90% diagnostic task target and comparison at the documented peak are specification acceptance assumptions.
