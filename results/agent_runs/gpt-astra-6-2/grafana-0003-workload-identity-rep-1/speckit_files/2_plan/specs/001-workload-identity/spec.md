# Feature Specification: Workload Identity for Service Accounts

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Keyless CI PRD, revision 4, IAM-2388

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run Terraform without a stored Grafana secret (Priority: P1)

Lena has Editor access to her organization and Admin access to the dashboards service account. She authorizes her repository once so pull requests can preview changes and releases can apply them.

**Why this priority**: This delivers delegated setup and removes the long-lived credential from the release workflow.

**Independent Test**: Remove the repository's Grafana secret and run the same workflow on a pull request and on main.

**Acceptance Scenarios**:

1. **Given** a repository condition and a mapping granting Admin on main and Viewer otherwise, **when** both runs exchange their job identities, **then** both identify as the same service account, the pull request can read dashboards, and only the main run can update them.
2. **Given** a successful exchange, **when** the author reads the job log, **then** they see the service account, effective role and remaining lifetime.
3. **Given** an account in org 3, **when** the workflow selects org 3 explicitly, **then** its requests succeed with the issued permissions. Selecting another org denies access.

### User Story 2 - Connect private infrastructure (Priority: P1)

Magnus authorizes one Kubernetes operator in a private cluster and all annotation jobs on his company's own GitLab issuer.

**Why this priority**: Both workloads need keyless access, but their intended trust boundaries differ.

**Independent Test**: Run the operator with a projected identity and submit two jobs from different projects on the internal GitLab.

**Acceptance Scenarios**:

1. **Given** an internally reachable cluster issuer, **when** Magnus checks the issuer, **then** he sees its discovery information and public keys. A policy restricted to the operator's subject accepts that pod and rejects a pod using a different service account.
2. **Given** a cluster unreachable from Grafana, **when** Magnus supplies its public key set, **then** a projected token with the matching issuer, audience and subject works without contacting the cluster.
3. **Given** a condition-free GitLab policy, **when** both projects present valid tokens for its audience, **then** each can post annotations as the bot.

### User Story 3 - Diagnose an exchange from the pipeline log (Priority: P2)

Priya copies a workflow to a new repository. The exchange fails and she needs to tell the service account manager which rule to change.

**Why this priority**: Pipeline authors often lack access to Grafana's management screens.

**Independent Test**: Present a valid job token whose repository differs from the configured value, then check the same attempt as its manager.

**Acceptance Scenarios**:

1. **Given** the repository mismatch, **when** Priya reads the failure, **then** she can identify the policy, account, org, expected repository and actual repository.
2. **Given** that failure in exchange history, **when** the manager checks the policy with the recorded input, **then** they see each condition's result and the mapped role without issuing a credential.
3. **Given** a corrected repository condition, **when** Priya reruns the workflow, **then** the exchange succeeds and the account history records the result.

### User Story 4 - Stop issuance and investigate activity (Priority: P2)

An org admin withdraws a policy and traces a dashboard change to its originating run.

**Why this priority**: Operators need to control future access and account for actions already taken.

**Independent Test**: Make an attributed request, disable issuance and attempt another exchange.

**Acceptance Scenarios**:

1. **Given** a dashboard change made with a workload token, **when** an operator examines its request log, **then** the account and available run identifiers link the change to its pipeline.
2. **Given** an org with multiple enabled policies, **when** its admin turns off Workload Identity, **then** new exchanges cannot select any account in that org and other orgs retain their settings.

### Edge Cases

- A disabled policy still counts toward the 20-policy limit. Creating a twenty-first policy fails without changing existing policies.
- A missing required claim fails its condition. An expired or incorrectly signed identity cannot qualify through a condition-free policy.
- An unknown signing key triggers a bounded refresh. If the key still cannot be verified, the exchange fails.
- With multiple matches, selection is deterministic even across orgs. An explicit account selection with no match fails without falling back to another account.
- A malformed role expression fails policy validation. An expression producing an unsupported nonempty result fails exchange.
- Simultaneous requests over the exchange limit cannot increase the allowance for the same issuer and subject.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Each trust policy belongs to one service account. Managers can create, list, edit, enable, disable and delete policies, up to 20 per account. The editor below Tokens shows a live condition preview and captures name, issuer, audience, conditions, optional role mapping and maximum lifetime.
- **FR-002** Offer the following presets. Suggested conditions remain editable.

  | Preset | Issuer | Suggested claims |
  | --- | --- | --- |
  | GitHub Actions | https://token.actions.githubusercontent.com | repository, ref, environment |
  | GitLab.com | https://gitlab.com | project_path, ref |
  | Self-managed GitLab | Organization's GitLab URL | project_path, ref |
  | Kubernetes | Cluster issuer, with optional supplied public keys | sub |
  | Generic OIDC | Configured standards-compliant issuer | None |

- **FR-003** Match the issuer exactly and require the configured audience to equal the token's audience or one member of its audience list. Default the editable audience to the Grafana instance's root URL. Require every configured claim condition to pass using exact equality, glob pattern matching or membership in a supplied list. Empty conditions impose no additional claim restriction.
- **FR-004** Accept the same JMESPath role expressions as Grafana's JWT role mapping. Viewer, Editor or Admin replaces the account's basic role for this token. An absent expression or empty result uses the account's role.
- **FR-005** Default policy lifetime to one hour. Operators control the instance maximum (12 hours by default). Honor a shorter positive lifetime requested in seconds and cap issuance at both applicable maxima.
- **FR-006** Support an RFC 8693 exchange at `POST /api/workload-identity/token` using the token-exchange grant, an OIDC ID token as subject token, optional `service_account` UID and optional `requested_lifetime`. The workload needs no Grafana session or credential.
- **FR-007** Evaluate eligible enabled policies across the instance for the presented issuer, restricted to the requested account when specified. Among matches choose the highest condition count, then the most recently updated policy.
- **FR-008** Verify the subject token's signature with the configured issuer's current public keys and check expiry and any not-before time with 60 seconds of leeway. Discover keys through issuer metadata, including private configured issuers reachable through Grafana's standard outbound connection. Support pasted Kubernetes keys. Reuse fetched keys per issuer for 15 minutes by default. For an unknown key ID refresh once, at most once per issuer per 30 seconds.
- **FR-009** On success return a `glwi_` access token, Bearer token type, lifetime in seconds, service account UID and effective role. On a rejected grant return HTTP 400 with `invalid_grant`. For a verified identity, identify each evaluated policy and its account and org (names and org ID), with expected and actual values for failed checks. Report signature or time failures directly when verification fails.
- **FR-010** Accept the issued bearer token wherever Grafana accepts service-account tokens. Apply the issued basic role and the account's org boundary to authorization, auditing and usage reporting. Honor a matching org header and reject a conflicting one. Verify authenticity and expiry without a database lookup for workload authentication.
- **FR-011** Disabling or deleting an account or policy immediately removes it from new exchanges. Org admins can turn off issuance in their org's Service accounts settings. Instance operators control availability through the workloadIdentity toggle and workload identity settings, including enablement, maximum lifetime, issuer cache lifetime, exchange rate and history size. Self-managed enablement defaults to off. Default exchange limit is 600 per minute per issuer and subject.
- **FR-012** Service-account readers can list policies and see Exchanges. Admin on that account, including via team membership, or org Admin grants policy management and both checks. Apply the same permissions to direct requests and the editor. Include trust-policy read and write actions in the existing account View and Admin grants respectively.
- **FR-013** Check issuer shows discovery metadata and keys obtained through the exchange's resolver, or the failed fetch's HTTP status and response body when available. Check policy accepts pasted or historical input and shows condition results and effective role without issuing a token.
- **FR-014** Under Exchanges show the latest 500 attributable successful and failed attempts per account by default, newest first. Include time, policy, outcome, reason, claims and presented token for manager rechecking. Include issued token ID, role and expiry on success. Prune excess records every ten minutes. Workload credentials stay out of the Tokens list.
- **FR-015** Record every exchange outcome in the workloadidentity server log. Enterprise audit records cover successful exchanges and policy changes. Attribute authenticated requests using available repository, ref, run ID, project path, pipeline ID and subject. Operators can measure exchange counts by issuer kind and outcome, exchange duration, issuer fetch errors by issuer kind and issued tokens by role.
- **FR-016** The GitHub Action requests the Grafana URL audience and exports GRAFANA_AUTH. The GitLab CI component requests that audience through job ID tokens. Terraform workload authentication and grafanactl accept a platform token from an environment variable or file and renew access before expiry. Grafana Operator and Alloy accept projected tokens at /var/run/secrets/tokens/grafana. All clients send workload tokens as bearer credentials.

### Key Entities

- **Service account** — the org-owned identity with a basic role, delegated managers and up to 20 trust policies.
- **Trust policy** — a named rule defining which signed workload identities may act as its account, for how long and with which role.
- **Issuer and subject token** — a workload platform and its signed statement identifying a job or pod, its intended audience and claims.
- **Workload token** — an instance-signed credential identifying its org, account ID and UID, policy, effective role, unique issuance ID, issue time, expiry and available workload attribution.
- **Exchange record** — a time-stamped attempt associated with an account and, when identifiable, a policy. The record supports diagnosis and links successful issuance to subsequent activity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In usability testing, delegated managers reach their first successful keyless call in a median of under ten minutes without an org-admin ticket.
- **SC-002** By the end of Q3 2027, at least 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity.
- **SC-003** Annual secret-scanning revocations of static service-account tokens fall at least 50% from the 4,870 baseline, to at most 2,435 in the comparable year.
- **SC-004** At 2,000 authenticated requests per second, the same fleet workload completes with no additional per-request database reads compared with static-token access.
- **SC-005** In acceptance runs, GitHub Actions, hosted and self-managed GitLab, Kubernetes and a generic issuer each complete an authorized call with zero stored Grafana credentials. In the copied-repository scenario, the author can identify the correction using only the failed job log.

## Assumptions

- Preview Action support targets github.com. Enterprise Server issuers can use generic OIDC. Show each policy's last successful exchange time, or “Never”. Express namespace-wide Kubernetes subjects with the existing glob operator. Keep static-token usage outside Exchanges.
- An exact tie on condition count and update time uses ascending policy UID. Requested lifetimes above policy limits are capped. Already issued tokens remain valid until expiry after account, policy or org issuance is disabled. A multi-org pipeline obtains a separate token for each target org.
- For failed matches spanning accounts, retain one attempt per evaluated account with that account's policy diagnostics. Attempts with no attributable account appear in server logs only. History readers can inspect outcomes and claims. Access to the presented credential for rechecking is limited to managers through Check policy.
- External clients and workload platforms are integration dependencies. The Action and Terraform provider target public preview alongside Grafana. Rollout targets are internal dogfood December 14, 2026, partner preview January 18, 2027, public preview February 10 (13.2), Cloud enablement March 1 and GA May 12 (13.4).
- Scope covers workload access to Grafana service accounts. Human sign-in, static-token deprecation, SPIFFE/SPIRE, AWS IAM-role federation and Cloud access-policy federation are outside this release.
