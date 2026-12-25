# Feature Specification: Workload Identity for Service Accounts

**Feature Branch**: not created (no `before_specify` hook is registered; repository is on a detached HEAD)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Workload Identity for Service Accounts ("Keyless CI"), rev 4, 2026-12-04."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Pipeline calls Grafana without a stored secret (Priority: P1)

A CI job or a Kubernetes pod already holds a short-lived identity token issued by its platform (GitHub Actions, GitLab, or a Kubernetes cluster). The job presents that token to Grafana, receives a short-lived Grafana access token for a service account, and uses it to call the Grafana API. No Grafana credential is stored in the pipeline, repository secret, or Kubernetes Secret.

**Why this priority**: This is the core value of the feature (goal G1). Without the exchange and the resulting access, nothing else delivers value.

**Independent Test**: Configure one trust policy for a service account that accepts tokens from a test issuer. Present a matching token from a workload with no stored Grafana credential. Confirm an access token is returned and that an API call made with it acts as the service account. Then present a non-matching token and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** an enabled trust policy on a service account that accepts GitHub Actions tokens for one repository, **When** a job from that repository presents a valid, unexpired token, **Then** Grafana returns a short-lived access token that works for API calls as that service account.
2. **Given** the same policy, **When** a job from a different repository presents a valid token, **Then** the exchange is refused and no access token is issued.
3. **Given** a valid token whose audience does not match the policy's audience, **When** it is presented for exchange, **Then** the exchange is refused.
4. **Given** an issued access token, **When** the token is used on an API route that accepts service-account tokens, **Then** the request is authorized with the service account's role and recorded as performed by that service account.

---

### User Story 2 - Service account manager sets up a trust policy without an admin ticket (Priority: P1)

A team that owns a pipeline and holds Admin on a service account opens that service account's page and adds a trust policy by choosing an issuer preset (GitHub Actions, GitLab.com, self-managed GitLab, Kubernetes, or generic OIDC), reviewing the suggested conditions and audience, and saving. Before relying on the policy, they can check that Grafana can reach the issuer and check that a sample token would be accepted and which role it would receive.

**Why this priority**: Self-serve setup (goal G5) is what lets teams adopt the feature without org-admin involvement. It is required for User Story 1 to be used in practice.

**Independent Test**: As a user with Admin on a service account but not an org admin, create a GitHub Actions policy, run Check issuer, and run Check policy with a sample token. Confirm the policy is saved, checks report results, and no token is issued by the check.

**Acceptance Scenarios**:

1. **Given** a user with Admin on a service account, **When** they add a policy using the GitHub Actions preset, **Then** the issuer is filled in, conditions for repository, ref and environment are suggested, the audience defaults to the instance's root URL, and the policy can be saved.
2. **Given** a policy edit form, **When** the admin changes a condition, **Then** a live preview shows how the conditions will be evaluated before saving.
3. **Given** a private Kubernetes issuer that Grafana can reach, **When** the admin runs Check issuer, **Then** the discovery metadata and key set that the exchange would use are shown.
4. **Given** an issuer that Grafana cannot reach, **When** the admin runs Check issuer, **Then** the HTTP status and response body (or the connection error) are shown so the admin can see why.
5. **Given** a pasted sample token, **When** the admin runs Check policy, **Then** each condition is shown as passing or failing with its expected and actual value, and the role the role mapping would return is shown; no access token is issued.
6. **Given** a user with only read access to a service account, **When** they open its trust policies, **Then** they can view them but cannot create, edit, delete or check them.

---

### User Story 3 - One service account serves read-only and deploy workloads (Priority: P2)

A platform team uses one service account for both pull-request plans and deploys on the main branch. They add a role mapping to the trust policy so that a token from a pull-request run receives the Viewer role and a token from a run on the main branch receives the Admin role. The pipeline does not need to change between the two cases.

**Why this priority**: Removes the need for one service account per access level (Kestrel's ask), but the feature works without it using a single role per service account.

**Independent Test**: Configure a role mapping that returns Viewer unless the reference is the main branch. Present a token for a pull-request reference and a token for a main-branch reference. Confirm the first token can read but not change dashboards, and the second can change them.

**Acceptance Scenarios**:

1. **Given** a role mapping that returns Admin for the main branch and Viewer otherwise, **When** a token for the main branch is exchanged, **Then** the issued access token carries the Admin role.
2. **Given** the same mapping, **When** a token for a pull-request reference is exchanged, **Then** the issued access token carries the Viewer role.
3. **Given** a role mapping that returns nothing for a token, **When** the token is exchanged, **Then** the access token carries the service account's own role.
4. **Given** a role mapping expression that is syntactically invalid or returns a value other than Viewer, Editor or Admin, **When** the admin tries to save the policy, **Then** the save is refused with a message that names the problem.

---

### User Story 4 - Pipeline author fixes a failed exchange from the pipeline log (Priority: P2)

A pipeline author whose exchange is refused reads the failure in the job log and can tell which check failed, what Grafana expected, and what the token contained. They pass that information to the service account manager, who adds the missing value to the policy. The author re-runs the job and it succeeds.

**Why this priority**: Clear failures are what make the feature usable by people who cannot open the Grafana UI (goal G5), and they cut support load.

**Independent Test**: Present a token that fails exactly one condition. Confirm the error text names the policy, the failing condition, the expected value and the actual value. Then have the manager add the value and confirm the same token is accepted.

**Acceptance Scenarios**:

1. **Given** a token whose repository does not match the only candidate policy, **When** it is exchanged with the service account identified, **Then** the refusal names the policy and service account, and states the repository's expected and actual values.
2. **Given** a token with an expired or not-yet-valid time claim, **When** it is exchanged, **Then** the refusal says the token is expired or not yet valid, and does not list policy details.
3. **Given** a token with an invalid signature, **When** it is exchanged, **Then** the refusal says the signature could not be verified.
4. **Given** a token exchanged without naming a service account, **When** no policy matches, **Then** the refusal states which check failed for the candidate policies, and tells the caller that naming a service account gives full details.

---

### User Story 5 - Admin reviews exchanges and attributes actions to a pipeline run (Priority: P2)

A service account manager opens the Exchanges tab to see recent successful and failed exchanges with their time, policy, outcome, reason and token claims. When a dashboard is deleted, the admin finds the exchange that issued the token used and the request log entry that shows the repository, ref, run and pipeline of the job that made the change.

**Why this priority**: Auditability answers the security team's "what did this token touch?" question, which is a main driver of the feature.

**Independent Test**: Perform several successful and failed exchanges and an API call with an issued token. Confirm the Exchanges tab lists them in order with the right outcomes, and that the API request log carries the attribution claims.

**Acceptance Scenarios**:

1. **Given** ten exchanges on a service account, **When** the Exchanges tab is opened, **Then** the most recent exchanges are listed first with time, policy, outcome and reason.
2. **Given** a successful exchange, **When** its row is opened, **Then** the issued token's identifier, role and expiry, and the token's claims, are shown.
3. **Given** an API request made with an issued token, **When** the request is logged, **Then** the log entry includes the repository, ref, run, project, pipeline and subject from the token.
4. **Given** a user with read-only access to the service account, **When** they open a failed or successful exchange row, **Then** the claims and outcome are visible but the full presented token is not.

---

### User Story 6 - Org admin controls and private issuers (Priority: P2)

Halvorsen's Kubernetes cluster is reachable only inside their network. An org admin adds a Kubernetes trust policy for it, confirms reachability with Check issuer, and the operator's pods exchange their projected token for access. Separately, an org admin can turn Workload Identity off for the whole org in an emergency, which stops new exchanges for that org.

**Why this priority**: Private clusters and self-managed GitLab are part of the target customer base (goal G2), and the org-level switch is the containment control security teams ask for.

**Independent Test**: Use an issuer reachable only from inside a test network. Confirm Check issuer succeeds there and the exchange succeeds. Then turn the org switch off and confirm new exchanges for that org are refused.

**Acceptance Scenarios**:

1. **Given** a Kubernetes issuer reachable only from the instance's network, **When** the admin runs Check issuer, **Then** the key set is shown and exchanges from that cluster succeed.
2. **Given** a Kubernetes issuer whose keys cannot be fetched by Grafana, **When** the admin pastes a key set into the policy, **Then** exchanges succeed using the pasted keys.
3. **Given** an org with Workload Identity turned off, **When** any workload attempts an exchange for that org's service accounts, **Then** the exchange is refused with a reason stating the feature is off for the org.
4. **Given** an org admin, **When** they turn Workload Identity back on, **Then** exchanges succeed again with no change to the policies.

---

### Edge Cases

- A token's signing key is not in the cached key set: Grafana refreshes the issuer's keys once, and no more often than once every 30 seconds per issuer; if the key is still unknown, the exchange is refused.
- The issuer is unreachable during an exchange and its keys are not cached: the exchange is refused with a message saying the issuer could not be reached, and the issuer's error count is recorded.
- Keys are cached and the issuer rotates them: exchanges continue to succeed after the refresh described above, with no pipeline change.
- Two enabled policies on the same issuer match the same token: the policy with more conditions wins; if they have the same number, the most recently updated policy wins.
- A token's expiry or not-before time is off by up to 60 seconds: the token is still accepted.
- A token is presented with an audience that does not include the policy's audience: the exchange is refused, even if all conditions match.
- A workload requests a lifetime longer than the policy's maximum: the issued token's lifetime is capped at the policy's maximum and the response reports the capped lifetime.
- A workload requests a shorter lifetime than the policy's maximum: the shorter lifetime is used.
- A role mapping returns a value other than Viewer, Editor or Admin at exchange time (for example, because the claim it reads is missing): the service account's own role is used.
- A policy is disabled, or its service account is disabled or deleted: no new exchanges succeed from the moment of the change; access tokens already issued remain valid until they expire (see Assumptions).
- A token issued for one organization is presented with a request for another organization (for example, through the organization header): the request is refused.
- The organization header on a request does not match the organization of the token: the request is refused rather than switching organizations.
- A service account already has 20 policies: creating another is refused with a message stating the limit.
- More than 600 exchanges per minute come from one issuer and subject: further exchanges are refused with a rate-limit response that tells the caller to retry later.
- The exchange history reaches 500 entries for a service account: the oldest entries are removed within 10 minutes.
- A failed exchange presents a token that is not a well-formed token: the refusal says the token could not be read, and the exchange is still recorded in the history.
- A trust policy's conditions use a claim the issuer does not include in the token: the condition fails and the refusal names the missing claim.

## Requirements *(mandatory)*

<!--
  ACTION REQUIRED: Every requirement below must be testable. Requirements are traced to the PRD's
  functional requirement numbers in parentheses where they map directly.
-->

### Functional Requirements

**Trust policies**

- **FR-001**: Users with the right permission on a service account MUST be able to create, view, edit, enable, disable and delete trust policies for that service account. Each trust policy belongs to exactly one service account, and a service account MUST NOT have more than 20 trust policies. (PRD FR-1)
- **FR-002**: Each trust policy MUST have a name, an issuer, an audience, a list of conditions, an optional role mapping, and a maximum token lifetime. (PRD FR-2)
- **FR-003**: The policy form MUST offer issuer presets for GitHub Actions, GitLab.com, self-managed GitLab, Kubernetes and generic OIDC. Each preset fills in its issuer and suggests conditions, and the user MUST be able to change them. For Kubernetes, the user MUST be able to supply either the cluster's issuer address or a pasted key set. (PRD FR-3)
- **FR-004**: The audience MUST default to the instance's root URL and MUST be editable. A token matches the audience when the token's audience list includes the policy's audience. (PRD FR-4)
- **FR-005**: A token MUST satisfy a policy only when its issuer equals the policy's issuer, its audience matches, and every condition holds. Each condition compares one token claim with a value using one of the operators `equals`, `glob`, or `in`. A policy with no conditions MUST accept every valid token from its issuer and audience. (PRD FR-5)
- **FR-006**: A policy's role mapping is an optional expression over the token's claims, written in the same expression syntax as the existing JWT role-attribute setting. When it yields Viewer, Editor or Admin, the issued access token carries that role in place of the service account's own role. When it is empty or yields nothing, the service account's own role is used. (PRD FR-6)
- **FR-007**: A policy's maximum token lifetime MUST default to 1 hour and MUST NOT exceed the instance's maximum workload token lifetime, which defaults to 12 hours. A workload MAY request a shorter lifetime; a request for a longer lifetime MUST be capped at the policy's maximum. (PRD FR-7)
- **FR-008**: A role mapping and conditions MUST be validated when a policy is saved. A policy that cannot be evaluated MUST NOT be saved, and the save error MUST name the problem.

**Exchange**

- **FR-009**: A workload MUST be able to exchange its identity token for a short-lived Grafana access token without presenting any Grafana credential. The identity token is the only credential the exchange requires. (PRD FR-8)
- **FR-010**: A workload MUST NOT need to know which service account it maps to. The exchange MUST evaluate every enabled policy whose issuer equals the token's issuer, and choose the most specific match: the policy with the most conditions wins, and ties go to the most recently updated policy. A workload MAY name a service account to limit the evaluation to that service account's policies. (PRD FR-9)
- **FR-011**: The exchange MUST verify the token's signature against the issuer's current keys, its expiry and not-before times with 60 seconds of allowed clock skew, and the audience and conditions of the candidate policy. (PRD FR-10)
- **FR-012**: For each issuer, Grafana MUST cache the issuer's keys for 15 minutes. When a token refers to a key that is not in the cache, Grafana MUST refresh the issuer's keys once, and no more than once every 30 seconds per issuer, before deciding the token is invalid. (PRD §6.2)
- **FR-013**: Grafana MUST find keys for GitHub Actions and GitLab.com without configuration. For every other issuer, Grafana MUST discover keys from the issuer's standard metadata, and MUST work with issuers that are reachable only from the instance's network. For Kubernetes issuers that Grafana cannot reach at all, the policy MUST accept a pasted key set instead. (PRD §6.2, FR-3)
- **FR-014**: A successful exchange MUST return an access token whose prefix identifies it as a workload token, its token type, its lifetime in seconds, and the service account's identifier and the role the token carries. (PRD FR-11)
- **FR-015**: A failed exchange MUST be refused with an `invalid_grant`-style error whose description is written for a pipeline author who cannot open the Grafana UI. (PRD FR-12, §8.2)
- **FR-016**: When the workload names a service account, the failure description MUST list each enabled policy of that service account that was checked, with the policy name, the service account name, the organization identifier and name, and each failed check with its expected and actual value. (PRD §4.4, §8.2)
- **FR-017**: When the workload does not name a service account, the failure description MUST NOT reveal the organization or service account identity, or the expected values, of any policy. It MUST state which kind of check failed for the candidates (for example, "repository") and MUST tell the caller that naming a service account gives full details. (Deviates from the PRD example in §4.4; see Assumptions.)
- **FR-018**: When the signature or the expiry or not-before check fails, the failure description MUST say that, and MUST NOT list policy details.
- **FR-019**: Exchanges MUST be rate-limited to 600 per minute per issuer and subject. Exchanges above the limit MUST be refused with a response that tells the caller to retry later. (PRD §6.3, §11)

**Using workload tokens**

- **FR-020**: Workload tokens MUST be accepted on every API route that accepts service-account tokens, and MUST act as the service account with the role the token carries. (PRD FR-13)
- **FR-021**: A workload token MUST work only in the organization its service account belongs to. A request that names a different organization MUST be refused. (PRD G4)
- **FR-022**: Access granted by a workload token MUST be governed by the same permission rules as a service account token with the same role, including audit and usage reporting. (PRD §6.4)
- **FR-023**: Requests made with a workload token MUST record the attribution claims from the identity token (repository, ref, run, project, pipeline and subject where present) in the request log. (PRD §12)

**Lifecycle and history**

- **FR-024**: Disabling or deleting a service account, or disabling or deleting one of its trust policies, MUST stop new exchanges that would rely on it from the moment of the change. (PRD FR-14)
- **FR-025**: Workload tokens MUST NOT appear in the service account's token list. They MUST appear in the exchange history instead. (PRD FR-15)
- **FR-026**: Each service account MUST have an exchange history of its most recent 500 exchanges across its policies, successful and failed, recording the time, the policy, the outcome, the reason, the token's claims, the presented identity token, and for successful exchanges the issued token's identifier, role and expiry. (PRD FR-16)
- **FR-027**: Users with read access to a service account MUST be able to see its exchange history, except the full presented identity token, which MUST be visible only to users with Admin on that service account or to org admins. (Decision; see Assumptions.)
- **FR-028**: Older exchange history entries beyond the most recent 500 per service account MUST be removed within 10 minutes of exceeding the limit.

**Diagnostics**

- **FR-029**: Admins MUST be able to run Check issuer for a policy. It MUST show the issuer's discovery metadata and key set as an exchange would fetch them, or, when a fetch fails, the HTTP status and response body, or the connection error. (PRD §6.5)
- **FR-030**: Admins MUST be able to run Check policy with an identity token, either pasted or selected from the exchange history. It MUST show, for each condition, whether it holds with its expected and actual values, and the role the role mapping returns. It MUST NOT issue an access token. (PRD §6.5)

**Permissions**

- **FR-031**: Users with read access to a service account MUST be able to view its trust policies and exchange history. Users with Admin on the service account, and org admins, MUST be able to create, edit, enable, disable, delete and check its trust policies. (PRD §10)
- **FR-032**: Any caller that presents an identity token matching an enabled policy MUST be able to exchange it; the exchange itself requires no Grafana account. (PRD §10)
- **FR-033**: Org admins MUST be able to turn Workload Identity off for their organization. While it is off, new exchanges for that organization's service accounts MUST be refused, with a reason that says the feature is off for the organization. (PRD §10, §11)

**Instance configuration and rollout**

- **FR-034**: The instance operator MUST be able to enable or disable Workload Identity for the instance and set the maximum workload token lifetime, the issuer key cache time, the exchange rate limit and the history size. The feature MUST be off by default on self-managed instances. (PRD §11)
- **FR-035**: Enabling or disabling the feature MUST NOT change the behavior of existing service account tokens, user sign-in, or `[auth.jwt]` and `[auth.generic_oauth]`. (PRD Non-goals)

**Observability**

- **FR-036**: Operators MUST be able to see, by issuer type and outcome, how many exchanges were attempted and how long they took; how many issuer fetches failed, by issuer type; and how many workload tokens were issued, by role. (PRD §12)
- **FR-037**: Every exchange MUST be written to the server log. On Enterprise, successful exchanges and policy changes MUST also be written to the audit log. (PRD §12)

## Success Criteria *(mandatory)*

<!--
  ACTION REQUIRED: Success criteria must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: A CI job with a matching identity token can obtain a Grafana access token and complete one API call in under 5 seconds from the start of the exchange, with no Grafana credential stored anywhere in the pipeline.
- **SC-002**: In usability testing, a service account manager with no org-admin rights can create a working GitHub Actions trust policy in a median time under 10 minutes.
- **SC-003**: 100% of refused exchanges where the workload names a service account state the failed check, the expected value and the actual value in the failure text; in usability testing, pipeline authors can identify the fix from the job log alone in at least 90% of cases.
- **SC-004**: Using a workload token adds no more than 5 milliseconds at the 95th percentile to an API request compared with an equivalent service account token, and a fleet of 2,000 requests per second of workload-token traffic adds no measurable load to the instance's data store.
- **SC-005**: When an issuer rotates its signing keys, 100% of exchanges using newly signed tokens succeed within one refresh cycle, with no change needed in any pipeline.
- **SC-006**: After a trust policy or its service account is disabled or deleted, 0 new access tokens are issued for it from the moment of the change.
- **SC-007**: Across a test suite that presents tokens for another organization's service accounts, 0 requests succeed in an organization other than the token's own.
- **SC-008**: Within the first two quarters of general availability, 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity, and secret-scanning revocations of service account tokens fall by 50% year over year (product targets from the PRD).

## Key Entities *(include if feature involves data)*

- **Trust Policy**: The rule that lets a workload act as one service account. Belongs to exactly one service account and one organization. Holds the issuer, audience, conditions, optional role mapping, maximum lifetime, enabled state, and for Kubernetes issuers optionally a pasted key set.
- **Issuer**: The party that signs identity tokens (for example, GitHub Actions, a GitLab instance, or a Kubernetes cluster). Has a set of signing keys that Grafana caches for a short time.
- **Identity Token**: The token a workload obtains from its platform. Presented for exchange; never stored as a Grafana credential. Its claims (repository, ref, subject, and similar) are the inputs to conditions and role mapping.
- **Workload Access Token**: The short-lived Grafana access token issued by a successful exchange. Acts as its service account with the role it carries and records the attribution claims of the identity token it came from.
- **Exchange Record**: One row in a service account's exchange history: the time, the policy considered, the outcome and reason, the token's claims, the presented identity token, and for successes the issued token's identifier, role and expiry.

## Assumptions

<!--
  Decisions made without a human reviewer (the requester could not be asked). Each one is a
  reasonable default taken from the PRD, from its open questions, or from the security
  considerations noted below. Reviewers listed in the PRD should confirm them before public preview.
-->

- **Open question 1 (GitHub Enterprise Server)**: Decided: the GitHub Actions preset supports github.com only for the public preview. GitHub Enterprise Server issuers can use the generic OIDC preset. Scope is kept to the PRD's stated preview.
- **Open question 2 ("last used" per policy)**: Decided: not part of this scope. The list view shows only the fields in the PRD's trust policy list. It can be added later from exchange history without a data change.
- **Open question 3 (namespace-wide Kubernetes subject shortcut)**: Decided: no special shortcut. Namespace-wide subjects are expressed with the `glob` operator on the `sub` claim, which keeps one general mechanism.
- **Open question 4 (reusing the history UI for `glsa_` tokens)**: Decided: out of scope. Exchange history is separate from any future `glsa_` token usage view.
- **Revocation of already-issued access tokens**: Disabling or deleting a service account or policy stops new exchanges immediately. Access tokens already issued remain valid until they expire, which is at most the instance maximum (12 hours by default). This follows from the requirement that API requests do not read the database. **Security review needed**: reviewers may want a revocation path for emergencies; that would add a database or cache check to every workload request and must be weighed against the no-new-database-load goal.
- **Organization-level off switch**: Turning Workload Identity off for an organization stops new exchanges. Access tokens already issued follow the same expiry rule as above.
- **Failure text without a named service account**: The PRD example in §4.4 shows the organization and service account identity for candidate policies in an error sent to an unauthenticated caller. On a shared instance, that discloses other organizations' policy details. Decided: the failure text reveals the failed check type only, and points the caller to naming a service account for full details. **Reviewers (Access Control, Grafana Cloud IAM) must confirm this deviation.**
- **Full presented identity token visibility**: The exchange history stores each presented identity token so that Check policy can re-run it (PRD FR-16). Decided: read-only users see outcome and claims but not the full token; the full token is shown to Admin on the service account and to org admins. This is stricter than the PRD's "view exchange history" permission. Reviewers must confirm.
- **Role mapping can raise the role**: As the PRD specifies, a role mapping can return a role higher than the service account's own role, up to Admin. Anyone who can write a trust policy on a service account can therefore grant that service account's tokens the Admin role. Decided: follow the PRD. **Security review needed** on whether a cap at the service account's role, or an org-admin-only setting for Admin, is required.
- **Exchange rate limit**: 600 per minute per issuer and subject, as in the PRD. The limit applies to exchanges, not to API requests made with the resulting tokens.
- **Client tooling is separate**: The GitHub Action, the GitLab CI component, the Terraform provider, grafanactl, the Grafana Operator and Alloy are delivered separately. This specification covers the server behavior those clients depend on. Frontend and backend work are expected to ship as separate changes, consistent with the repository's rules.
- **Feature gating**: The feature is off by default on self-managed instances and is controlled by an instance feature flag and the instance setting described in FR-034. Grafana Cloud enables it from 2027-03-01 as planned in the PRD.
- **Cloud access tokens and Cloud IAM**: Grafana Cloud access policies are out of scope and are handled by the Cloud IAM team on the same building blocks.
- **SPIFFE/SPIRE and AWS IAM-role federation**: Out of scope; tracked for 2027 H2.
- **Signing people in with OIDC**: Out of scope. `[auth.jwt]` and `[auth.generic_oauth]` do not change.
- **Removing `glsa_` tokens**: Out of scope. Service account tokens remain fully supported.
- **Default values**: The defaults in the PRD (1-hour lifetime, 12-hour maximum, 15-minute key cache, 30-second refresh limit, 60-second clock skew, 20 policies per service account, 500 history entries, 600 exchanges per minute) are used unless the operator changes them.
- **Dependencies**: Existing service account management, the role model that service account tokens use, the instance's outbound HTTP access (for private issuers), the existing JWT role-attribute expression syntax, and the existing audit log on Enterprise.
