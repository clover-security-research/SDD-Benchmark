# Feature Specification: Workload Identity for Service Accounts ("Keyless CI")

**Feature Branch**: `N/A (no branch created by this step)`

**Created**: 2026-12-24

**Status**: Draft

**Feature toggle**: `workloadIdentity` (off by default; Grafana Cloud enables it from 2027-03-01)

**Source**: Product requirements document "Workload Identity for Service Accounts ("Keyless CI")", rev 4, 2026-12-04 (tracking IAM-2388)

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD)": let Grafana service accounts accept short-lived OIDC identity tokens from CI systems and Kubernetes, so pipelines call Grafana without any stored Grafana credential.

## Problem Statement

Automation that calls Grafana (Terraform applying dashboards and alert rules, Kubernetes operators syncing dashboards, release pipelines posting annotations) authenticates with a long-lived service-account token that is copied into a CI or Kubernetes secret, usually never expires, and is rarely rotated. These tokens leak: in the last twelve months, GitHub secret scanning revoked 4,870 exposed tokens, and Grafana Cloud support handled 1,210 tickets about leaked or rotated tokens. Customers in regulated industries have made removing these credentials a renewal condition.

Workload Identity removes the stored credential. A service-account manager describes which workloads may act as the service account (a **trust policy**). At run time the workload presents the identity token its own platform already issued to it, and Grafana exchanges that for a short-lived Grafana token. Nothing is stored in the pipeline.

## Scope

**In scope**

- Trust policies on a service account: create, edit, enable, disable, delete, with issuer presets for GitHub Actions, GitLab.com, self-managed GitLab, Kubernetes and generic OIDC issuers.
- Exchanging a platform identity token for a short-lived workload token, and using that token for API calls the service account is allowed to make.
- Clear failure explanations for pipeline authors.
- Per-policy role mapping, token lifetime, and an exchange history with a policy check tool.
- Organization-level on/off switch, and an instance-level maximum token lifetime.

**Out of scope**

- Signing people in with OIDC tokens (existing JWT and generic OAuth login is unchanged).
- Removing or deprecating existing service-account tokens.
- SPIFFE/SPIRE identities and cloud-provider role federation (planned for a later release).
- Access policies for Grafana Cloud (`glc_`) tokens.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A GitHub Actions job manages Grafana without a stored secret (Priority: P1)

A platform engineer (Editor, and Admin on the service account) adds a GitHub Actions trust policy to the `ci-dashboards` service account, scoped to one repository. The team deletes the Grafana token secret from the repository and adds the workflow step that exchanges the job's identity token. The Terraform run in the job authenticates successfully, and the run log shows which service account and role were used and when the token expires.

**Why this priority**: This is the core promise of the feature and the reason design partners asked for it. Without it nothing else delivers value.

**Independent Test**: Create a GitHub Actions policy for one repository on a test service account, run a workflow from that repository that exchanges its identity token and calls the API, and confirm the call succeeds with no Grafana credential stored in the repository.

**Acceptance Scenarios**:

1. **Given** a service account with an enabled GitHub Actions trust policy scoped to `repository = acme/observability`, **When** a job in that repository presents a valid identity token addressed to this Grafana instance, **Then** the exchange succeeds and returns a workload token with the service account's role and a lifetime of 1 hour.
2. **Given** the same policy, **When** a job from a different repository presents a valid identity token, **Then** the exchange is refused and no token is issued.
3. **Given** a successful exchange, **When** the workload calls the Grafana API with the workload token, **Then** the call is performed as the service account with the role carried by the token.

---

### User Story 2 - Service-account managers set up trust policies without an org admin (Priority: P1)

A team holding Admin on a service account opens the service account page, adds a trust policy from a preset, sees a live preview of the conditions, and saves it. They do not need to file a ticket with an org admin. Users with only View on the service account can see the policies but cannot change them.

**Why this priority**: Pipeline owners need self-service to adopt the feature quickly (goal G5). Without it, every adoption needs an org admin.

**Independent Test**: As a user with Admin on a service account but not an org admin, create, edit, disable, re-enable and delete a trust policy; then as a user with View only, confirm the policy list is visible and every change control is refused.

**Acceptance Scenarios**:

1. **Given** a user with Admin on a service account, **When** they create an enabled policy from a preset, **Then** the policy is saved and appears in the service account's policy list.
2. **Given** a user with View only on a service account, **When** they try to create, edit, disable or delete a policy, **Then** the action is refused.
3. **Given** an org admin, **When** they open any service account in the org, **Then** they can manage every trust policy on it.
4. **Given** a policy is disabled, **When** a workload presents a token that would have matched it, **Then** the exchange is refused and the refusal names the policy as disabled.

---

### User Story 3 - A pipeline author sees why an exchange failed from the job log alone (Priority: P1)

A pipeline author copies a working workflow into a new repository. The exchange fails. The job log names the failing policy, the service account, the organization, and each failed check with the expected and actual value, so the author can ask the service-account manager for exactly the change needed and does not need access to the Grafana interface.

**Why this priority**: Pipeline authors usually cannot open Grafana. Unexplained failures generate support tickets (goal G5) and are the main adoption blocker after setup.

**Independent Test**: Present an identity token from a repository that the policy does not allow and confirm the error text contains the policy name, service account name, organization ID and name, and the expected and actual repository value.

**Acceptance Scenarios**:

1. **Given** a policy that requires `repository = brightline/dashboards`, **When** a token from `brightline/dashboards-v2` is presented, **Then** the response is an invalid-grant failure whose description names the policy, service account, organization, and states `repository: expected "brightline/dashboards", got "brightline/dashboards-v2"`.
2. **Given** a token with an expired or not-yet-valid time claim, **When** it is presented, **Then** the description says the time check failed (and does not list policy conditions as the reason).
3. **Given** a token whose signature cannot be verified against the issuer's keys, **When** it is presented, **Then** the description says the signature check failed.
4. **Given** no enabled policy exists for the token's issuer, **When** it is presented, **Then** the description says no enabled trust policy exists for that issuer on this instance.

---

### User Story 4 - One service account serves read-only and deploy jobs (Priority: P2)

A team uses one service account for both pull-request runs (read-only planning) and runs on the main branch (applying changes). A role mapping on the policy gives pull-request runs the Viewer role and main-branch runs the Admin role, so the team does not need two service accounts.

**Why this priority**: It removes the need for multiple service accounts per repository, which design partner Kestrel Payments asked for, but the feature works without it.

**Independent Test**: With a role mapping that returns Viewer unless the ref is the main branch, exchange a token from a pull-request ref and one from the main branch, and confirm the issued roles differ and match the mapping.

**Acceptance Scenarios**:

1. **Given** a role mapping that returns `Admin` when the ref is the main branch and `Viewer` otherwise, **When** a token for the main branch is exchanged, **Then** the issued token has the Admin role.
2. **Given** the same mapping, **When** a token for a pull-request ref is exchanged, **Then** the issued token has the Viewer role.
3. **Given** a policy with no role mapping, or a mapping that returns nothing, **When** a token is exchanged, **Then** the issued token carries the service account's own role.
4. **Given** a role mapping that returns a value other than Viewer, Editor or Admin, **When** a token is exchanged, **Then** the exchange is refused with a description that names the mapping and the value it returned.

---

### User Story 5 - Kubernetes workloads and private clusters (Priority: P2)

An org admin adds a Kubernetes trust policy for an operator running in a private cluster whose identity issuer is reachable only from inside the customer's network. They use a connectivity check that shows whether Grafana can reach the issuer and, if not, the HTTP status and response it got. They then restrict the policy to one Kubernetes service account identity. The operator's workload presents its projected token and syncs dashboards.

**Why this priority**: Kubernetes operators and self-managed Grafana are a large share of customers, and private clusters are common in regulated sectors. Lower than P1 because the GitHub Actions and GitLab paths carry most of the initial demand.

**Independent Test**: Add a Kubernetes policy whose issuer is reachable only from inside a test network; run the connectivity check from inside and outside the network and confirm the two results differ and are reported accurately.

**Acceptance Scenarios**:

1. **Given** a Kubernetes policy with a reachable issuer, **When** the admin runs the connectivity check, **Then** the check shows the issuer's published metadata and the public keys Grafana would use.
2. **Given** an issuer that is unreachable, **When** the admin runs the connectivity check, **Then** the check shows the failure, including the HTTP status and the response body when one was received.
3. **Given** a policy that holds a pasted key set instead of an issuer address, **When** a token signed by a key in that set is presented, **Then** the exchange succeeds without contacting the issuer.
4. **Given** a Kubernetes policy with a `sub` condition, **When** a pod whose identity matches the condition presents its token, **Then** the exchange succeeds, and a pod with a different identity is refused.

---

### User Story 6 - Managers review exchanges and test policies (Priority: P2)

A service-account manager opens the *Exchanges* tab and sees the most recent exchanges for that service account's policies, successful and failed, with the time, policy, outcome, reason, and the token's claims. For a failed exchange they can re-run the presented token through the policy check to see which condition fails, and see which role the mapping would return, without issuing a token.

**Why this priority**: It answers "which pipeline run did this?" and speeds up fixing policies, but the core exchange works without it.

**Independent Test**: Perform one successful and one failed exchange; confirm both appear in the history with correct outcomes and reasons; run the policy check on the failed token and confirm it reports the same failing condition and issues no token.

**Acceptance Scenarios**:

1. **Given** a service account with exchanges in its history, **When** a user with View on the service account opens the Exchanges tab, **Then** they see the newest exchanges first, up to the last 500.
2. **Given** a successful exchange, **When** its history entry is viewed, **Then** it shows the issued token's ID, role and expiry.
3. **Given** a failed exchange, **When** a manager runs the policy check on its presented token, **Then** the check lists each condition as passed or failed with expected and actual values, the role the mapping would return, and no token is created.
4. **Given** a user with View only, **When** they run the policy check, **Then** the action is refused (checking is an Admin action).

---

### User Story 7 - GitLab pipelines post annotations for every job on a self-managed GitLab (Priority: P3)

An org admin adds a self-managed GitLab trust policy with no conditions to an annotations service account. Every job on that GitLab can post annotations, and the policy is still limited to that one service account and org.

**Why this priority**: It is a short-cut configuration of the same mechanism; it matters for teams that trust their whole GitLab, but it is not a new capability.

**Independent Test**: Create a self-managed GitLab policy with no conditions and present tokens from two different projects on that GitLab; both succeed. Present a token from a different GitLab issuer; it is refused.

**Acceptance Scenarios**:

1. **Given** a policy with no conditions for issuer `https://gitlab.halvorsen.internal`, **When** tokens from any project on that GitLab are presented, **Then** each exchange succeeds.
2. **Given** the same policy, **When** a token from a different issuer is presented, **Then** the exchange is refused.

---

### Edge Cases

- **Multiple matching policies**: when more than one enabled policy matches a token, the most specific policy (the one with the most conditions) is used; ties go to the most recently updated policy. The exchange history records which policy was chosen.
- **Caller names a service account**: when the caller supplies a service-account identifier, only that service account's policies are evaluated; a mismatch is refused with a description that names the service account.
- **Requested lifetime longer than the policy allows**: the issued lifetime is capped at the policy's maximum (which cannot exceed the instance maximum); the response shows the actual `expires_in`.
- **Requested lifetime shorter than the default**: honored.
- **Key rotation at the issuer**: a token whose key identifier is not in the cached key set triggers one refresh of the issuer's keys; refreshes for one issuer happen at most once every 30 seconds, so a flood of unknown keys cannot cause a refresh storm.
- **Cached keys still fresh but token signed with a new key**: the refresh rule above applies; the exchange succeeds after the refresh.
- **Clock skew**: time claims are accepted with 60 seconds of leeway.
- **Issuer unreachable during an exchange**: the exchange is refused with a description saying the issuer's keys could not be fetched; it is not retried in a loop.
- **Pasted key set cannot verify the token**: the exchange is refused and the description says the token's key identifier is not in the pasted key set, so the admin knows to update the key set.
- **Wrong organization header**: a workload token sent with an organization header for a different organization is refused (org boundary, goal G4).
- **Service account disabled or deleted**: new exchanges stop immediately; see Assumptions for how already-issued tokens are handled.
- **Policy limit**: a service account can hold at most 20 trust policies; the 21st create is refused with a clear message.
- **Policy with invalid role mapping**: the mapping is validated when saved; an expression that does not parse or does not return a role type is rejected at save time with the parse location.
- **Exchange rate limit**: more than 600 exchanges per minute for the same issuer and subject are refused with a retry-after response; other subjects are not affected.
- **History size**: the exchange history keeps the newest 500 records per service account; older records are removed in the background, and a record created during the removal is never lost.
- **Feature disabled for an org**: an org admin who turns Workload Identity off causes exchanges for that org's service accounts to be refused, and the existing policies are kept (not deleted) so that turning the feature back on restores them.
- **Feature toggle off on the instance**: token exchange and the policy screens are not available.
- **Token from an issuer with no policy**: refused with a "no enabled trust policy exists for this issuer" description; the issuer is not contacted.

## Requirements *(mandatory)*

### Functional Requirements

**Trust policies**

- **FR-001**: The system MUST allow a trust policy to belong to exactly one service account, and MUST allow up to 20 trust policies per service account.
- **FR-002**: Each trust policy MUST have a name, an issuer, an audience, zero or more conditions, an optional role mapping, a maximum token lifetime, and an enabled/disabled state.
- **FR-003**: The system MUST offer issuer presets for GitHub Actions, GitLab.com, self-managed GitLab (issuer is the GitLab's own address), Kubernetes (issuer is the cluster's identity address, or a pasted key set), and generic OIDC (any issuer address). Each preset MUST suggest its typical conditions.
- **FR-004**: The audience MUST default to the instance's public root address and MUST be editable. A token matches the audience when its audience claim includes the policy's audience.
- **FR-005**: Each condition MUST be a claim name, an operator (`equals`, `glob` or `in`) and a value. A token matches a policy when its issuer equals the policy's issuer, its audience matches, and every condition holds. A policy with no conditions MUST accept every token from its issuer with a matching audience.
- **FR-006**: The role mapping MUST be an optional expression over the token's claims that returns one of `Viewer`, `Editor` or `Admin`. When it returns a role, the issued token MUST carry that role instead of the service account's own role. When it is empty or returns nothing, the issued token MUST carry the service account's own role.
- **FR-007**: The maximum token lifetime MUST default to 1 hour and MUST be settable up to the instance's configured maximum (default 12 hours). A workload MAY request a shorter lifetime than the policy's maximum.

**Exchange**

- **FR-008**: The system MUST provide a token exchange that follows the standard token-exchange convention (RFC 8693). The exchange MUST NOT require any Grafana session or credential; the identity token itself is the credential.
- **FR-009**: The workload MUST NOT need to know which service account it maps to. The system MUST evaluate every enabled policy on the instance whose issuer equals the token's issuer, and MUST choose the most specific match (most conditions, then most recently updated). The workload MAY name a service account to limit evaluation to that service account's policies.
- **FR-010**: The system MUST verify the identity token's signature against the issuer's current keys, its expiry and not-before times (with 60 seconds of leeway), and the audience and condition checks of FR-004 and FR-005.
- **FR-011**: On success the response MUST contain an access token with the prefix `glwi_`, the token type `Bearer`, the lifetime in seconds, and the service account's identifier and the issued role.
- **FR-012**: On failure the response MUST be an invalid-grant error whose description explains the failure as described in User Story 3, naming the policy, service account, organization, and each failed check with the expected and actual values; signature and time failures MUST be reported as such.
- **FR-013**: The system MUST refuse an exchange from a token whose issuer has no enabled policy on the instance, without contacting the issuer.

**Issuer keys**

- **FR-014**: For GitHub Actions and GitLab.com the system MUST use the providers' published discovery addresses. For every other issuer it MUST read the issuer's published metadata and key set, including when the issuer is reachable only from inside the customer's network.
- **FR-015**: For Kubernetes policies the admin MAY instead supply a static key set; the system MUST then verify tokens against that key set only.
- **FR-016**: Fetched issuer keys MUST be cached per issuer for 15 minutes. When a token's key identifier is not in the cache, the system MUST refresh that issuer's metadata and keys once, and MUST NOT refresh the same issuer more than once every 30 seconds.
- **FR-017**: The connectivity check ("Check issuer") MUST show the issuer's metadata and key set as an exchange would see them; when a fetch fails it MUST show the HTTP status and response body received, if any.

**Using workload tokens**

- **FR-018**: Workload tokens MUST be accepted on every API route that accepts service-account tokens, and each request MUST act as the service account with the role the token carries.
- **FR-019**: A workload token MUST work only in the organization its service account belongs to. A request naming a different organization MUST be refused.
- **FR-020**: Authenticating a workload token MUST NOT require a lookup of stored policy or service-account records for each request; the token alone MUST carry what is needed to authorize the request.
- **FR-021**: Requests made with a workload token MUST record the token's attribution details (repository or project, ref, run identifier, pipeline identifier, subject) in the request log.
- **FR-022**: Workload identities MUST be treated as service accounts for permission checks, audit, and usage statistics.

**Lifecycle, governance and history**

- **FR-023**: Disabling or deleting a service account, or disabling or deleting a trust policy, MUST stop new exchanges for it immediately.
- **FR-024**: Workload tokens MUST NOT appear in the service account's token list; they MUST appear in the exchange history instead.
- **FR-025**: The service account page MUST have an Exchanges tab listing the last 500 exchanges (successful and failed) for the service account's policies, with time, policy, outcome, reason, the token's claims, the presented token, and for successes the issued token's identifier, role and expiry.
- **FR-026**: The system MUST provide a policy check that evaluates a presented token against one policy and reports each condition's result with expected and actual values and the role the mapping would return, without issuing a token. The presented token may be pasted or taken from the exchange history.
- **FR-027**: An org admin MUST be able to turn Workload Identity off for their org. While it is off, exchanges for that org's service accounts MUST be refused, and existing policies MUST be kept.
- **FR-028**: The instance operator MUST be able to enable or disable the feature and set the maximum token lifetime, the issuer key cache time, the per-minute exchange limit and the history size.
- **FR-029**: Every exchange (successful or failed) MUST be recorded in the exchange history and in the server log; successful exchanges and policy changes MUST also be written to the audit log on Enterprise editions.

**Permissions**

- **FR-030**: Anyone presenting an identity token that matches a policy MUST be able to exchange it, with no Grafana account.
- **FR-031**: Viewing trust policies and the exchange history MUST require the existing read permission on the service account.
- **FR-032**: Creating, editing, deleting, enabling, disabling and checking trust policies MUST require Admin on the service account, or org admin.
- **FR-033**: The permissions for managing trust policies MUST be granted automatically to whoever holds the existing View and Admin roles on a service account, with no extra setup.

**Limits**

- **FR-034**: Exchanges MUST be limited to 600 per minute per issuer and subject; exceeding the limit MUST return a rate-limit response with a retry-after time.
- **FR-035**: The exchange history MUST keep the newest 500 records per service account and remove older records in the background at least every 10 minutes.

### Key Entities

- **Service account**: an existing Grafana non-human identity with a role; the entity that workload tokens act as. Belongs to one organization.
- **Trust policy**: a rule saying which identity tokens from which issuer may act as one service account, with conditions, an optional role mapping and a maximum lifetime. Belongs to one service account; up to 20 per service account.
- **Condition**: one claim check inside a trust policy (claim, operator, value).
- **Issuer**: the platform that signs identity tokens (GitHub, GitLab, a Kubernetes cluster, or another OIDC provider), identified by its address and its published key set.
- **Workload token**: a short-lived Grafana access token issued to a workload. Carries the organization, service account, role, the policy that matched, and the attribution claims from the identity token. Not stored per use.
- **Exchange record**: one row in the history for a successful or failed exchange: time, policy, outcome, reason, claims, the presented identity token, and for successes the issued token's identifier, role and expiry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A GitHub Actions job with no stored Grafana credential completes an authenticated Grafana call after a one-time setup of the trust policy and the workflow step, and no Grafana credential is present in the repository or its secrets.
- **SC-002**: In usability testing, the median time for a pipeline owner to set up a working trust policy and first successful exchange is under 10 minutes.
- **SC-003**: 100% of failed exchanges produce a description that names the policy, service account, organization and each failed check with expected and actual values (or the failed signature or time check), so a pipeline author can identify the required change from the job log alone.
- **SC-004**: 100% of issued workload tokens by default expire within 1 hour, and no issued token ever lives longer than the instance's configured maximum.
- **SC-005**: In tests, a workload token presented in a different organization is refused in 100% of cases.
- **SC-006**: Once a service account or policy is disabled or deleted, no new exchange for it succeeds (zero successes after the change is confirmed).
- **SC-007**: Authenticated API requests made with a workload token sustain the same peak request rate as requests made with a service-account token on the same deployment, with no measurable increase in stored-data work per request.
- **SC-008**: An admin can confirm from the policy check, without issuing a token, whether a given pipeline run would be accepted and in which role, in one step.
- **SC-009**: 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity by the end of Q3 2027.
- **SC-010**: Secret-scanning revocations of `glsa_` tokens fall by 50% year over year.

## Assumptions

The PRD's open questions were resolved as follows. Each decision is recorded here for review.

- **Decision on GitHub Enterprise Server (PRD open question 1)**: the preview supports github.com only. GitHub Enterprise Server can use the Generic OIDC preset with its own issuer address, but it is not a first-class preset yet.
- **Decision on a "last used" timestamp per policy (PRD open question 2)**: not included in the preview. The exchange history provides the same information per run. Revisit after the preview.
- **Decision on a namespace-wide Kubernetes `sub` shortcut (PRD open question 3)**: not added to the form. Namespace-wide matches use the glob operator on the `sub` claim.
- **Decision on reusing the exchange history for `glsa_` tokens (PRD open question 4)**: kept separate. Service-account token usage is not part of this feature.
- **Flagged for Access Control review — role mapping can raise the role**: a role mapping can give a workload a role higher than the service account's own role (the PRD's Kestrel example). Whoever can edit a policy can already act as the service account, so the mapping is treated as a deliberate grant by a service-account manager. The UI should show the resulting role before saving. Whether to cap mapped roles at the service account's own role is open.
- **Flagged for Access Control review — already-issued tokens after disable**: disabling or deleting a service account or policy stops new exchanges immediately (FR-023). Workload tokens already issued stay valid until they expire, because checking every request against stored records would break the no-database-lookup goal (FR-020). Exposure is therefore bounded by the token lifetime (1 hour by default, 12 hours at most).
- **Flagged for Access Control review — stored identity tokens**: the exchange history stores the presented identity token so managers can run the policy check (FR-016 in the PRD). These tokens are visible only to users with read permission on the service account. They are removed together with their history record when the 500-record limit prunes it.
- **Exchange limit scope**: the 600 per minute limit is applied per issuer and subject as the PRD states. The subject is read before the signature is verified, so the limit is a load control rather than a security boundary.
- **Token lifetime requests above the policy maximum** are capped, not refused, so a pipeline that asks for a long lifetime still gets a token.
- **Invalid role values from a mapping** cause a refused exchange (not a silent fallback to the service account's role), so a mistaken mapping is visible in the job log.
- **Feature toggle**: the feature is off by default on self-managed instances and is turned on per instance or per org by the operator and org admin. Grafana Cloud enables it from 2027-03-01.
- **Users and permissions**: pipeline owners are Editors who hold Admin on their service account, as in the PRD's typical setup. Org admins are the only users who can create service accounts.
- **Outbound access**: issuers used by Kubernetes policies may be private; the instance is assumed to be able to reach them from its network, or the admin supplies a static key set.
- **Enterprise audit**: the audit log entries are written only on Enterprise editions, as the PRD states; open-source editions rely on the exchange history and server log.
- **Preview and GA**: the public preview ships with the Terraform provider and the GitHub Action; GitLab CI components and the Grafana Operator and Alloy integrations are part of the same release train. This spec covers the complete feature for GA.
- **Dependencies**: existing service accounts and their permissions, the existing JWT login key handling, and the instance's signing keys are reused as they are; nothing in the existing JWT or OAuth login changes.
