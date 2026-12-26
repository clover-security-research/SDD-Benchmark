# Feature Specification: Workload Identity for Service Accounts

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft specification for an approved feature  
**Input**: IAM-2388, Keyless CI product requirements, revision 4

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run Terraform without a stored Grafana secret (Priority: P1)

Lena is an Editor whose team holds Admin on the dashboards service account. She selects GitHub Actions on that account, enters the repository and previews the conditions. She maps main-branch runs to Admin and other runs to Viewer. The pipeline can then plan and apply changes using the identity issued for each job.

**Why this priority**: This lets the pipeline owner remove a long-lived secret without an org admin ticket.

**Independent Test**: Remove the Grafana secret from a test repository and run its pull-request and main workflows against the same service account.

**Acceptance Scenarios**:

1. **Given** the repository policy above, **when** a pull-request job exchanges its identity, **then** its log identifies the account, Viewer role and one-hour lifetime, and the job can read dashboards.
2. **Given** the same policy, **when** a main-branch job exchanges its identity, **then** it can apply changes in the account's org. A request selecting another org fails.
3. **Given** an Editor with View on the account, **when** they inspect and then attempt to edit the policy, **then** inspection succeeds and the edit is denied.

### User Story 2 - Trust a private infrastructure workload (Priority: P1)

Magnus wants one pod identity to sync dashboards and any job on his company's GitLab to post annotations.

**Why this priority**: Private issuers and projected pod identities are required for self-managed customers to retire pipeline secrets.

**Independent Test**: Configure one policy per account and exercise each with a platform-issued identity.

**Acceptance Scenarios**:

1. **Given** a cluster issuer reachable from Grafana, **when** Magnus checks the issuer, **then** he sees its discovery metadata and keys. A pod presenting the configured audience and exact namespace/service-account subject can sync dashboards.
2. **Given** a cluster unreachable from Grafana, **when** Magnus supplies its public key set, **then** a valid matching projected identity can exchange using those keys.
3. **Given** a condition-free policy for the internal GitLab, **when** two different projects present valid tokens with the intended audience, **then** both can post annotations as the configured account.

### User Story 3 - Diagnose and review exchanges (Priority: P2)

Priya copies a workflow to a new repository. She needs to tell the account manager exactly what to change from the failed run's log.

**Why this priority**: Actionable failures and a history of decisions let teams support their own pipelines.

**Independent Test**: Run a job with a mismatched repository, inspect its log, adjust the policy, check the historical input and rerun the job.

**Acceptance Scenarios**:

1. **Given** a verified token from the new repository, **when** the repository check fails, **then** the job sees the policy, account, org and expected and actual repository names.
2. **Given** that failure in Exchanges, **when** the manager checks the recorded input against the edited policy, **then** each condition and the resulting role are shown without issuing a credential.
3. **Given** a successful rerun, **when** a reader opens Exchanges, **then** they see the decision, role and expiry. The Tokens tab continues to show managed service-account tokens only.

### Edge Cases

- At 20 policies, creating a twenty-first fails even if some policies are disabled. Deleting one frees a slot.
- A missing condition claim fails the check. A token with several audiences qualifies if one exactly matches. A valid signature alone never satisfies an audience mismatch.
- An expired or unverifiable identity receives a verification failure. Its claims cannot select an effective role.
- An unknown signing key triggers a bounded refresh. If the key is still unknown, exchange fails.
- Disabling the winning policy immediately removes it from candidate selection. A targeted exchange cannot fall back to another account.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Each trust policy belongs to one service account in one org. Support listing, creation, editing, individual enable/disable and deletion, with a maximum of 20 per account. Record its UID, name, issuer kind and identifier, audience, conditions, optional role mapping, maximum lifetime, creator and timestamps.
- **FR-002** Below Tokens, offer a preset form with live condition preview. GitHub Actions supplies the GitHub Actions issuer and suggests repository, ref and environment. GitLab.com supplies its issuer and suggests project_path and ref. Self-managed GitLab takes a GitLab URL with the same suggestions. Kubernetes takes the cluster issuer and suggests sub, with pasted public keys available. Generic OIDC accepts a customer-specified issuer URL.
- **FR-003** Default the editable audience to the instance root URL, including its configured trailing slash. Require exact issuer equality, audience membership and satisfaction of every claim condition. Support exact equality, glob patterns and membership in a supplied list. Zero conditions accepts every otherwise valid identity from the issuer for that audience.
- **FR-004** Evaluate optional roleMapping against verified claims with the same JMESPath semantics as Grafana JWT role mapping. Viewer, Editor or Admin replaces the account's basic role for this token. An absent mapping or empty result uses the account role.
- **FR-005** Default policy lifetime to one hour, subject to the operator's maximum (12 hours by default). Allow longer policies within that maximum and shorter positive lifetimes requested in seconds. Issuance must respect both ceilings.
- **FR-006** Provide RFC 8693 token exchange at POST `/api/workload-identity/token` without a Grafana session. Accept the token-exchange grant, an ID token as subject_token with the ID-token subject type, optional service_account UID and optional requested_lifetime.
- **FR-007** Consider all enabled policies instance-wide for the presented issuer, restricted to the nominated account when supplied. Exclude ineligible accounts and orgs. Among verified matches select the one with most conditions, then the most recently updated.
- **FR-008** Verify issuer signature, expiration and any not-before time with 60 seconds of clock leeway. Use configured issuer keys only. Support built-in discovery for GitHub Actions and GitLab.com, issuer discovery and the published key-set location for other issuers, including reachable private endpoints, and configured Kubernetes key sets. Default key freshness to 15 minutes. For an unknown key ID refresh discovery and keys once, at most once per issuer per 30 seconds.
- **FR-009** Limit exchanges by issuer and subject to 600 per minute by default. Successful exchanges return access_token with the glwi_ prefix, Bearer token_type, expires_in in seconds, account UID and effective role. Grant failures return HTTP 400 invalid_grant and an error_description. For verified identities report each candidate's policy name, account name, org ID and name and each failed check with expected and actual values. For signature or time failures explain that verification failure instead.
- **FR-010** Accept a signed, unexpired workload bearer token wherever service-account tokens are accepted. Authenticate it as its identified service account in its signed org with its issued basic role for authorization, audit and usage. Honor a matching X-Grafana-Org-Id and reject a conflicting one. Token authentication must require zero database reads per request.
- **FR-011** Account or policy disablement or deletion immediately stops new exchanges for it. Org admins can stop exchanges for their org in Administration → Users and access → Service accounts → Settings. Operators control instance availability through workloadIdentity and the workload_identity settings. Default self-managed availability to off.
- **FR-012** Users with serviceaccounts:read on the account can view policies and history. Account Admin (including team grants) and org admins can create, edit, delete and check policies within their scope. Include serviceaccounts.trustpolicies:read and serviceaccounts.trustpolicies:write in the appropriate existing View and Admin action sets with service-account scope.
- **FR-013** Check issuer uses the same discovery and key resolution as exchange and displays metadata and keys on success or the upstream HTTP status and response body on fetch failure when available. Check policy accepts a pasted identity or historical input and shows validation, each condition result and mapped role without minting a token.
- **FR-014** Exchanges lists the newest 500 attributable successes and failures per account by default, newest first. Record time, policy if known, outcome, reason, claims and presented identity for manager rechecks. Successes include issued token ID, role and expiry. Keep issued credentials off the Tokens tab. Operators can configure history size. Prune excess records every ten minutes.
- **FR-015** The workload identity carries org and account identifiers (including account UID), role, policy UID, unique token ID, issue time and expiry. Preserve available repository, ref, run_id, project_path, pipeline_id and sub for request attribution.
- **FR-016** Log every exchange under workloadidentity. Include workload attribution in request logs and send successful exchanges and policy changes to Enterprise audit logs. Expose exchange counts by issuer kind and outcome, exchange duration, issuer fetch errors by issuer kind and issuance counts by role.
- **FR-017** Support the GitHub Action requesting the Grafana URL audience and exporting GRAFANA_AUTH, and the GitLab CI component using job ID tokens with that audience. Terraform workload auth and grafanactl consume environment or file identities and re-exchange before expiry. Grafana Operator and Alloy can use projected tokens at /var/run/secrets/tokens/grafana. These clients use the same bearer credential contract.

### Key Entities

- **Service account** — the automation identity, with one owning org, a basic role and delegated managers.
- **Trust policy** — the account manager's rule for which signed workload identities qualify, which role they receive and for how long.
- **Issuer and presented identity** — the platform that signs a workload's short-lived proof, its public keys and the claims describing that job or pod.
- **Workload token** — Grafana's short-lived authorization for one account, org, policy and role.
- **Exchange record** — an attributable decision and its inputs, linked on success to the issued token by ID.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** By the end of Q3 2027, at least 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity.
- **SC-002** Annual static service-account token revocations from secret scanning fall by 50% year over year from the reported baseline of 4,870.
- **SC-003** Median time for a delegated account manager to complete a first successful keyless run in usability testing is under ten minutes.
- **SC-004** Each supported issuer preset completes a representative automation task with zero stored Grafana credentials. In the repository-mismatch exercise the pipeline author can identify the claim and requested correction from the job log alone.
- **SC-005** At 2,000 authenticated requests per second, the representative fleet workload completes with no increase in authentication-related database reads compared with the same requests using existing service-account tokens.

## Assumptions

- Preview Action support targets github.com. Enterprise Server issuers may use generic OIDC. Defer last-used timestamps in the policy list. Namespace-wide Kubernetes subjects use the existing glob operator. Exchange history remains specific to workload identities.
- For equal condition counts and identical update times, use ascending policy UID as the final tie-breaker. Reject invalid nonempty mapped roles. Reject nonpositive lifetime requests and cap excessive requests at the effective maximum.
- Disablement stops issuance immediately. Previously issued tokens remain valid until expiry under the stated self-contained authentication model. A multi-org pipeline obtains a separate token for each org's account.
- Attribute a failed verified evaluation to each evaluated account once, recording the failed policy checks. Unattributable failures appear in the server log. Historical rechecks show current validity, including expiry. Readers see exchange facts and claims. Managers can reuse the recorded identity inside Check policy without displaying its bearer value to readers.
- Client releases depend on their respective maintainers. The Action and Terraform provider target public preview with Grafana 13.2 (2027-02-10). Other rollout targets are internal dogfood 2026-12-14, design-partner preview 2027-01-18, Cloud enablement from 2027-03-01 and GA with 13.4 (2027-05-12).
- Scope covers automation using OIDC. Human sign-in, static token deprecation, SPIFFE/SPIRE, AWS IAM-role federation and Cloud access-policy federation are outside this feature.
