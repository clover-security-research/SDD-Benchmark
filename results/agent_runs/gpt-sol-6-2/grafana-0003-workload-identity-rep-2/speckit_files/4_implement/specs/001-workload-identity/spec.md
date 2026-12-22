# Feature Specification: Workload Identity for Service Accounts

**Feature Branch**: Detached checkout at `688b14290a6`
**Created**: 2026-12-08
**Status**: Draft
**Input**: Workload Identity for Service Accounts PRD, revision 4, IAM-2388

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run CI without Grafana secrets (Priority: P1)

As a pipeline author, I can use the job's OIDC identity to manage Grafana resources without storing a Grafana credential.

**Why this priority**: It removes long-lived credentials from routine automation.

**Independent Test**: Run a GitHub Actions Terraform workflow from a pull request and from the main branch with the same service account and no stored Grafana token.

**Acceptance Scenarios**:

1. **Given** a repository policy managed by an Editor with Admin on the service account, **when** a pull-request job exchanges its identity, **then** it receives a one-hour Viewer credential and can read resources in the account's org.
2. **Given** the same policy maps the main branch to Admin, **when** a main-branch job exchanges its identity, **then** it receives the mapped role within the account's org, subject to the account's permission ceiling.
3. **Given** accounts in multiple orgs, **when** a pipeline targets each org explicitly, **then** it can obtain a separate credential for each authorized account and cannot use one credential in another org.

### User Story 2 - Trust private workload issuers (Priority: P1)

As a service account manager, I can connect an operator in a private Kubernetes cluster or jobs from self-managed GitLab.

**Why this priority**: Private infrastructure must be supported for self-managed customers.

**Independent Test**: Configure a private Kubernetes issuer and a self-managed GitLab issuer and exchange a workload identity from each.

**Acceptance Scenarios**:

1. **Given** a private cluster reachable through an operator-approved destination, **when** a manager checks the issuer and a pod presents the configured service account subject and audience, **then** the check succeeds and the pod can authenticate.
2. **Given** Grafana cannot reach a Kubernetes issuer, **when** the manager supplies its public verification keys, **then** a correctly signed token can be exchanged without discovery.
3. **Given** a trusted self-managed GitLab policy without conditions, **when** any job from that issuer supplies a valid token for the configured audience, **then** it can exchange the token.

### User Story 3 - Diagnose and stop exchanges (Priority: P2)

As a pipeline author, I can identify why my exchange failed. As a service account manager, I can test policies, review history, and stop new exchanges.

**Why this priority**: Teams need to troubleshoot independently and control access when workloads change.

**Independent Test**: Use a valid token with a mismatched repository, inspect the exchange result, diagnose it using the policy tester, then disable the policy and retry.

**Acceptance Scenarios**:

1. **Given** a verified workload with an established relationship to the target policy, **when** a condition fails, **then** the pipeline receives a claim-level diagnosis and a reader of the service account can find the failure in Exchanges.
2. **Given** a manager supplies a sample token or selects an authorized history entry, **when** they run Check policy, **then** they see the verification, condition and role results without receiving a credential.
3. **Given** an enabled policy, **when** its policy, service account or org is disabled, **then** further exchanges through it fail immediately.

### Edge Cases

- Reject malformed, invalidly signed, expired or premature identities outside the documented tolerance. Never use unverified claims to grant access.
- An absent claim fails its condition. Audience matching accepts either a scalar audience or membership in a list of audiences.
- Unknown signing keys trigger a bounded refresh. Pasted keys require a manager to update them when the issuer rotates keys.
- Reject an org header that conflicts with the credential's org. Reject a scoped exchange when the supplied account UID does not resolve uniquely among eligible accounts.
- If a failure cannot be safely attributed to a service account, omit it from account history and record a sanitized operational event.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Each service account supports up to 20 independently enabled trust policies. Each policy has a name, issuer, audience, conditions, optional role mapping and maximum lifetime. Account readers can view policies. Account Admins and org admins can create, edit, test, enable, disable and delete policies within their authorized scope.
- **FR-002** — The editor offers GitHub Actions, GitLab.com, self-managed GitLab, Kubernetes and generic OIDC presets. GitHub and GitLab.com prefill their public issuer. Suggest repository, ref and environment for GitHub, project path and ref for GitLab, and subject for Kubernetes. Show a live condition preview. Default the editable audience to the configured Grafana root URL.
- **FR-003** — Require exact issuer equality, audience membership and satisfaction of every configured claim condition. Support exact equality, glob patterns and membership in a configured list. An empty condition list matches any otherwise valid identity from the issuer for that audience.
- **FR-004** — Accept standards-based token exchange without a Grafana session. Accept an OIDC identity token and optional service-account UID and requested lifetime in seconds. Evaluate eligible policies for the issuer, optionally scoped to that UID. Prefer the most conditions, then most recent update, then stable policy UID order.
- **FR-005** — Verify issuer signature and time bounds with 60 seconds of leeway. Discover verification keys for supported issuers and accept pasted public keys for Kubernetes. Cache discovered keys for 15 minutes by default, and refresh on an unknown key at most once per 30 seconds per issuer. Verify discovered issuer identity and restrict discovery, key fetches and redirects to operator-permitted destinations, including explicitly approved private issuers.
- **FR-006** — Support the same claim-expression syntax as Grafana's existing JWT role mapping. A mapping can select Viewer, Editor or Admin within the account's own permission ceiling. Empty or absent results inherit the account role. Invalid, unsupported or over-ceiling results fail the exchange. The resulting identity must enforce the effective role across authorization checks, including account-specific grants.
- **FR-007** — Default policy lifetime to one hour, bounded by the instance maximum of 12 hours by default. Accept a positive shorter request. Reject invalid requests and cap requests above the policy maximum. Return a signed `glwi_` Bearer credential, its lifetime in seconds, service account UID and effective role.
- **FR-008** — For an invalid grant, return a client error with pipeline-readable diagnostics. Distinguish signature and time validation failures. For verified, authorized diagnostic context, show failed checks with safe expected and actual values plus policy, account and org identifiers. For other callers provide a generic mismatch reason and correlation ID. Default the rate limit to 600 exchanges per minute per verified issuer and subject.
- **FR-009** — Accept the signed, expiring credential wherever service-account credentials are accepted. Preserve the service account's identity and apply the credential's effective role within its issuing org. Accept an explicit matching org selection. Validating a workload credential must require zero additional per-request database reads compared with a standard service-account credential.
- **FR-010** — Disabling or deleting a policy or account, or disabling the feature for an org, stops new exchanges through it immediately. Previously issued credentials expire at their stated time. Show workload exchanges under Exchanges and keep the Tokens tab for existing service-account tokens.
- **FR-011** — Expose the newest 500 attributable exchanges per service account by default to account readers, including time, policy, outcome, reason, approved claim fields, and for successes issued credential ID, role and expiry. Prune older records at least every 10 minutes. Support policy replay from sanitized history as a condition and role preview. Accept a freshly pasted token for full verification. Never retain raw bearer credentials in history or logs.
- **FR-012** — Check issuer uses the same destination and verification rules as exchange and reports discovery and key availability or a sanitized failure status. Check policy shows per-condition and role results without issuance. Restrict both checks to account Admins and org admins.
- **FR-013** — Support the GitHub Action and Terraform provider at public preview. The Action requests a token for the Grafana audience, exchanges it and supplies `GRAFANA_AUTH`. Support GitLab CI with job-issued tokens, Terraform and grafanactl with tokens from the environment or a file and renewal before expiry, and Grafana Operator and Alloy with projected Kubernetes tokens.
- **FR-014** — Gate the capability behind `workloadIdentity` and an instance setting that defaults off. Let instance operators configure maximum lifetime, issuer cache duration, rate limit and history size. Let org admins disable the feature in service account settings.
- **FR-015** — Record exchange counts by issuer kind and outcome, duration, issuer fetch failures and issuance counts by role. Log exchange outcomes and approved workload attribution on subsequent requests, including repository, ref, run ID, project path, pipeline ID and subject where available. Enterprise audit records include successful exchanges and policy changes.

### Key Entities *(include if feature involves data)*

- **Service account** — Org-owned automation identity with a basic role, authorized managers and readers, policies and exchange history.
- **Trust policy** — Account-owned rules for the issuer, audience, claims, role and credential lifetime, with a unique identifier, state and change times.
- **Issuer and verification keys** — Workload identity provider and its discovered or explicitly supplied public keys.
- **Workload credential** — A signed service-account credential with org, account, role, policy, issuance and expiry, unique ID and approved workload attribution.
- **Exchange record** — An account-scoped result with diagnostic data and optional issued credential metadata.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — GitHub Actions, GitLab.com, self-managed GitLab, Kubernetes and generic OIDC workloads each complete an authorized Grafana operation with zero stored Grafana credentials in acceptance testing.
- **SC-002** — Median first-time setup takes under 10 minutes in usability testing. At least 90% of participants in a known-policy claim mismatch exercise identify the failing claim using only pipeline output.
- **SC-003** — At 2,000 authenticated requests per second in a representative CI burst, workload-authenticated requests have a completion rate at least equal to a comparable run with standard service-account credentials.
- **SC-004** — By the end of Q3 2027, 30% of Grafana Cloud stacks with an active Terraform provider use workload identity. Annual secret-scanning revocations of standard service-account tokens fall 50% year over year.
- **SC-005** — All cross-org credential-use attempts in the acceptance matrix are rejected, including requests with an explicit conflicting org.

## Assumptions

- Public preview targets Grafana 13.2 on 2027-02-10, Cloud enablement 2027-03-01, and GA 13.4 on 2027-05-12. The preview GitHub Action supports github.com. Enterprise Server issuers can use generic OIDC when compatible.
- The first release omits a last-used column. Namespace-wide Kubernetes matching uses the existing glob editor. Exchange history is dedicated to workload exchanges.
- Human sign-in, changes to existing service-account tokens, SPIFFE/SPIRE, AWS IAM-role federation and Cloud access policy federation are outside scope.
- Integrations depend on workload platforms issuing usable OIDC identities and client projects shipping their respective support. Multi-org pipelines use a separate exchange for each service account.
- Org isolation also governs diagnostics. A signed token alone does not establish entitlement to inspect another org's policies. Detailed pipeline errors require an independently matched workload binding or an administrator-provisioned diagnostic context. Authenticated account readers see only scoped history.
- Service account managers can delegate up to existing account authority. The Admin mapping example assumes the account is already authorized for Admin. Public verification keys, sanitized claims and correlation IDs support diagnostics while protecting reusable credentials and private endpoint responses.
