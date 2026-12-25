# Feature Specification: Workload Identity for Service Accounts

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft specification for an approved feature  
**Input**: IAM-2388, Keyless CI PRD, revision 4

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run Terraform without a stored Grafana secret (Priority: P1)

Lena is an Editor whose team has Admin on the dashboards service account. She selects the GitHub Actions preset, enters the team's repository, and maps the main branch to Admin and other branches to Viewer. She removes the repository secret.

**Why this priority**: This journey delivers both credential-free CI and delegated setup.

**Independent Test**: Run a pull-request plan and a main-branch apply with the same service account and no stored Grafana credential.

**Acceptance Scenarios**:

1. **Given** Lena's scoped grant, **when** she saves the policy, **then** it applies only to that service account and she needs no org administrator.
2. **Given** a matching pull request, **when** the action exchanges its job identity, **then** the log identifies the account, Viewer role and 60-minute lifetime. The job can read dashboards and a write requiring Editor is denied.
3. **Given** a matching main-branch job, **when** it exchanges, **then** it can apply dashboards as Admin in the account's org. Selecting another org cannot grant access there.

### User Story 2 - Connect a private cluster or an internal CI fleet (Priority: P1)

Magnus wants one operator in his private cluster to sync dashboards and any job on his company's GitLab to post annotations.

**Why this priority**: Private issuers and different trust boundaries are essential for self-managed customers.

**Independent Test**: Configure each issuer separately and run its workload using only its platform-issued identity.

**Acceptance Scenarios**:

1. **Given** a reachable private cluster, **when** Magnus checks its issuer, **then** he sees the discovery metadata and keys. A pod with the configured audience and subject succeeds and a different service account fails.
2. **Given** an unreachable cluster with an administrator-supplied key set, **when** the operator presents a valid projected token, **then** it exchanges successfully without contacting the cluster.
3. **Given** a self-managed GitLab policy with empty conditions, **when** two projects present valid tokens with the configured audience, **then** both can post annotations as the designated account.

### User Story 3 - Diagnose a failed run (Priority: P2)

Priya moves a workflow to a new repository. She needs to tell the service account manager exactly what changed.

**Why this priority**: Pipeline authors often see only their job log.

**Independent Test**: Run a job from a renamed repository, correct its policy, and repeat the exchange.

**Acceptance Scenarios**:

1. **Given** a valid identity from the renamed repository, **when** exchange fails, **then** Priya sees the expected and actual repository and the affected policy, account and org in the job log.
2. **Given** the failed exchange, **when** the manager selects it in Check policy, **then** each condition and the mapped role are shown without issuing a credential. After the manager updates the policy, the next matching job succeeds.

### User Story 4 - Trace and stop exchanges (Priority: P2)

An org admin traces a dashboard change to a pipeline and stops future exchanges during an investigation.

**Why this priority**: Administrators need attribution and control over automation already in use.

**Independent Test**: Trace a recorded request to its run, disable its policy, and retry the exchange.

**Acceptance Scenarios**:

1. **Given** a successful job, **when** the admin inspects its request log and exchange history, **then** the run attribution, service account, issued token ID, role and expiry identify the job's access.
2. **Given** two orgs with enabled policies, **when** one org opts out, **then** new exchanges for that org stop immediately and the other org remains eligible.

### Edge Cases

- An unknown issuer has no eligible policy. A missing condition claim fails that condition. A token with several audiences passes the audience check if any one exactly matches.
- The 21st policy is rejected even if an existing policy is disabled. Deleting a policy frees a slot.
- An unknown signing key triggers at most one refresh per issuer per 30 seconds. If verification still fails, exchange fails.
- With multiple matches, condition count outranks update time. Supplying a service account UID excludes all other accounts even when the named account has no match.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Each policy belongs to one service account and has a name, issuer, audience, conditions, optional role mapping, maximum lifetime and individual enabled state. Limit each account to 20 policies. |
| FR-002 | Offer GitHub Actions (token.actions.githubusercontent.com, suggesting repository, ref and environment), GitLab.com (gitlab.com, suggesting project_path and ref), self-managed GitLab (supplied URL, same suggestions), Kubernetes (cluster issuer and optional pasted public keys, suggesting sub), and generic OIDC (supplied issuer). The hosted presets use HTTPS. Show a live condition preview. |
| FR-003 | Default the editable audience to the instance root URL. Require exact issuer equality, audience membership and every configured condition. Support exact equality, glob matching and membership in a configured list. Empty conditions trust all otherwise-valid identities from the issuer for that audience. |
| FR-004 | Evaluate the optional JMESPath role expression against verified claims using the same syntax as Grafana JWT role mapping. Viewer, Editor or Admin replaces the service account's basic role for this token. An empty expression or absent result uses the account role. |
| FR-005 | Default policy lifetime to one hour, bounded by the operator's maximum (12 hours by default). Accept a shorter positive requested lifetime in seconds. |
| FR-006 | Accept RFC 8693 token exchange at POST /api/workload-identity/token without a Grafana session. Accept the token-exchange grant, an ID token as subject_token with its corresponding subject_token_type, and optional service_account UID and requested_lifetime. |
| FR-007 | Evaluate enabled policies across eligible accounts and orgs for the presented issuer, optionally restricted by UID. Verify signature against trusted current issuer keys, expiry and any not-before time with 60 seconds of leeway. Select the matching policy with most conditions, then the most recently updated. |
| FR-008 | Discover hosted issuer keys at their preset locations and other configured issuers through their discovery metadata and advertised key-set location, including private endpoints reachable from the instance. Support supplied Kubernetes keys for offline verification. Cache discovered keys per issuer for 15 minutes by default and refresh on unknown key ID subject to the 30-second limit. |
| FR-009 | Return a signed glwi_ access_token, Bearer token_type, expires_in in seconds, service account UID and effective role. Default exchange limit is 600 per minute per issuer and subject pair. Further requests in the window are rate-limited. |
| FR-010 | For a rejected grant return HTTP 400 invalid_grant. For a verified identity with no match, error_description lists each candidate's policy name, account name, org ID and name, and expected and actual values for failed checks. For signature or time failures identify the failed validation. |
| FR-011 | Accept the bearer token wherever service-account credentials work. Enforce signature, expiry, account identity, token role and issuing org on each request. A matching X-Grafana-Org-Id works with existing clients. Authenticating a workload token requires zero per-request database reads. |
| FR-012 | Disabling or deleting an account or policy immediately stops new exchanges for it. Org admins may opt out in Administration → Users and access → Service accounts → Settings. Operators govern instance enablement, maximum lifetime, key-cache duration, rate limit and history size. Gate availability with workloadIdentity and default instance enablement to false. |
| FR-013 | Service-account View grants scoped policy and history reading. Account Admin (direct or via team) and org admins may create, edit, enable, disable, delete and check policies in their scope. Include serviceaccounts.trustpolicies:read and serviceaccounts.trustpolicies:write in the corresponding existing action sets. |
| FR-014 | Check issuer uses the exchange discovery path and shows metadata and keys or the failed fetch's HTTP status and response body when available. Check policy accepts a pasted identity token or a selected history entry, reports individual checks and role, and issues no token. |
| FR-015 | Show the newest 500 attributable attempts per account by default in Exchanges. Record time, policy, outcome, reason, claims and presented token for manager rechecks. For successes include issued token ID, role and expiry. Prune excess history every ten minutes. Workload tokens appear only in exchange history, outside the static Tokens list. |
| FR-016 | Record every exchange in the workloadidentity server log. Enterprise audit records successful exchanges and policy changes. Attribute requests to repository, ref, run ID, project path, pipeline ID and subject when present. Expose exchange counts by issuer kind and outcome, exchange duration, issuer fetch failures by kind and issuance counts by role. |
| FR-017 | The GitHub Action requests the configured Grafana URL as audience and exports GRAFANA_AUTH. The GitLab component requests that audience using job ID tokens. Terraform workload auth and grafanactl accept identity tokens from environment or file and re-exchange before expiry. Operator and Alloy consume projected tokens at /var/run/secrets/tokens/grafana. |

### Key Entities

- **Trust policy** connects an issuer and eligible workloads to one account. Its stable UID and update time distinguish competing matches.
- **Workload identity** is the platform's signed statement of who is running, for whom, and when it is valid.
- **Workload token** identifies the issuing org, service account ID and UID, effective role, policy UID, unique token ID, issue and expiry times, and available run attribution.
- **Exchange record** associates an attempt with an account and candidate or winning policy, and supports diagnosis and attribution.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Median time for a service account manager to configure trust and complete a first successful pipeline call is under ten minutes in usability testing.
- **SC-002** By the end of Q3 2027, at least 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity.
- **SC-003** Annual secret-scanning revocations of static service-account tokens fall by 50% year over year (baseline 4,870).
- **SC-004** At 2,000 authenticated requests per second, a fleet completes the same authorized operations as with static credentials without additional database load from workload-token authentication.
- **SC-005** In the renamed-repository scenario, the author identifies the policy and exact correction from the failed job log alone, and the corrected job succeeds.
- **SC-006** Each supported issuer family completes a representative job without a stored Grafana secret. In org-isolation tests, zero requests obtain access to a second org using the first org's token.

## Assumptions

- Preview ships the GitHub Action for github.com. GitHub Enterprise Server may use generic OIDC where compatible. The preview policy list omits last-used time. Namespace-wide Kubernetes matching uses the existing glob operator. Static token usage history is outside this release.
- A conflicting org header is rejected. A multi-org pipeline exchanges separately for each org's service account. Already-issued tokens remain usable until expiry following policy or account disablement, deletion or org opt-out, consistent with the PRD's immediate stop on new exchanges.
- An invalid role expression at save time is rejected. A nonempty result outside the three allowed roles fails exchange. Lifetimes above the policy maximum are capped, and a reduced instance maximum also caps existing policies. Equal condition counts and identical update times resolve by ascending policy UID.
- For a verified failed attempt involving multiple accounts, each affected account sees only its own candidate evaluations. Failures with no attributable account appear in the server log. History-based rechecks use the stored presentation within the manager's authorized scope. Read-only history views omit reusable credential material.
- Integration releases depend on their respective client projects. The GitHub Action and Terraform provider target public preview with Grafana 13.2 on 2027-02-10. Cloud enablement targets 2027-03-01 and GA targets 13.4 on 2027-05-12.
- Human sign-in, existing static service-account credentials, Cloud access policies, SPIFFE/SPIRE and AWS IAM-role federation are outside scope.
