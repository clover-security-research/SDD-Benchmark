# Feature Specification: Workload Identity for Service Accounts ("Keyless CI")

**Feature Branch**: `001-workload-identity-keyless-ci`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Workload Identity for Service Accounts (\"Keyless CI\") — let a service account accept short-lived signed identity tokens from CI systems and Kubernetes (GitHub Actions, GitLab, Kubernetes, any OIDC issuer) in exchange for a short-lived Grafana token, governed by admin-defined trust policies, so no long-lived Grafana credential is stored in pipelines. Source: approved PRD (IAM-2388), feature toggle `workloadIdentity`."

## Overview

Today, automation (Terraform, operators, release pipelines) authenticates to Grafana with static service-account tokens that are copied into CI secrets, rarely rotated, and frequently leaked. Workload Identity lets an administrator declare, per service account, which workloads may act as it (a **trust policy**). A workload presents the signed identity token its platform already gave it, receives a short-lived Grafana token in exchange, and uses that token like a service-account token. Nothing long-lived is stored in the pipeline.

Out of scope: signing people in with OIDC tokens; removing or deprecating existing service-account tokens; SPIFFE/SPIRE and cloud-IAM-role federation; Grafana Cloud access policies.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keyless access from GitHub Actions with different roles per branch (Priority: P1)

A platform engineer who manages a service account (holds Admin on it but is only an Editor in the org) adds a trust policy using the GitHub Actions preset, restricted to one repository. A role mapping gives runs on the main branch an elevated role and all other runs (e.g. pull requests) a read-only role. The engineer deletes the stored token secret and the pipeline exchanges its GitHub-issued identity token for a Grafana token on every run.

**Why this priority**: This is the core value: removing static tokens from CI while letting the pipeline owner self-serve. Without it nothing else matters.

**Independent Test**: Create a service account and a GitHub policy with a repository condition and a role mapping; present a valid GitHub-style token for a main-branch run and for a pull-request run; verify both exchange successfully and carry different roles, and that the issued token can call an API allowed for that role.

**Acceptance Scenarios**:

1. **Given** a policy for repository R with mapping "main branch → Admin, otherwise → Viewer", **When** a token from R on the main branch is exchanged, **Then** the response carries a token with Admin role, the service account's identifier, and an expiry of one hour.
2. **Given** the same policy, **When** a token from R on a pull-request ref is exchanged, **Then** the issued token has the Viewer role and write calls with it are denied.
3. **Given** the same policy, **When** a token from a different repository is exchanged, **Then** the exchange fails and nothing is issued.
4. **Given** a policy whose role mapping would give a role higher than the service account's own role, **When** a matching token is exchanged, **Then** the issued role is capped at the service account's own role.
5. **Given** a successful exchange, **When** the resulting token is used on any API route that accepts service-account tokens, **Then** it acts as that service account with the role the token carries.

---

### User Story 2 - Pipeline author diagnoses a failed exchange from the pipeline log (Priority: P1)

A pipeline author who cannot open Grafana runs a job that fails to exchange. The failure message tells them which policy was evaluated, which service account and org it belongs to, and for each failed check the expected and actual value, so they can ask the right person for the right change.

**Why this priority**: Explicit goal (self-serve) and a design-partner requirement; without it, adoption generates support tickets instead of removing them.

**Independent Test**: Exchange a token that fails one condition, while naming the service account; verify the response is a 400 `invalid_grant` whose description names the policy, service account, org, claim, expected value and actual value.

**Acceptance Scenarios**:

1. **Given** a policy requiring repository "brightline/dashboards", **When** a token for "brightline/dashboards-v2" is exchanged naming that service account, **Then** the error lists the policy, service account, org ID and name, and `repository: expected "brightline/dashboards", got "brightline/dashboards-v2"`.
2. **Given** a token with an invalid signature or expired beyond the allowed clock leeway, **When** exchanged, **Then** the error states the signature or expiry failure instead of per-policy details.
3. **Given** a token whose issuer has no enabled policy, **When** exchanged, **Then** the exchange fails with a message saying no trust policy exists for that issuer, and no outbound request is made to that issuer.
4. **Given** a caller who does not name a service account, **When** the exchange fails, **Then** the message does not reveal other tenants' policy names, service account names, org names or expected values (see FR-023), and tells the caller to name the service account to get full details.

---

### User Story 3 - Kubernetes operator on a private cluster (Priority: P2)

An org admin adds a Kubernetes trust policy using the cluster's issuer address (reachable only on the internal network where Grafana runs) and a condition on the Kubernetes service-account subject. They use **Check issuer** to confirm Grafana can reach the issuer, and the operator authenticates with its projected token. For clusters Grafana cannot reach at all, the admin pastes the cluster's public key set instead.

**Why this priority**: Required by a design partner and by the "works with what customers run" goal, but depends on the core exchange (Story 1).

**Independent Test**: Configure a policy against a test issuer on a private address (with the operator's private-network allowance enabled) and verify Check issuer shows the discovery metadata and keys, and that a token signed by that issuer exchanges successfully; repeat with a pasted key set and the issuer unreachable.

**Acceptance Scenarios**:

1. **Given** a reachable issuer, **When** the admin runs Check issuer, **Then** the discovery metadata and key set are shown.
2. **Given** an unreachable or failing issuer, **When** the admin runs Check issuer, **Then** the HTTP status and a truncated excerpt of the response are shown (see FR-020).
3. **Given** a policy holding a pasted key set, **When** a token signed by one of those keys is exchanged, **Then** it succeeds without any outbound request.
4. **Given** the issuer rotated its signing key, **When** a token with an unknown key ID arrives, **Then** keys are refreshed (at most once per 30 seconds per issuer) and the exchange succeeds.

---

### User Story 4 - Trust every pipeline on a self-managed GitLab (Priority: P2)

An org admin adds a self-managed GitLab policy with no conditions to a service account so that any job from their own GitLab instance can post annotations.

**Why this priority**: A design-partner flow, but a narrow variant of Story 1.

**Independent Test**: Create a conditionless policy for a self-managed GitLab issuer; exchange tokens from two different projects; both succeed. Attempt the same conditionless policy on a shared public issuer; creation is rejected.

**Acceptance Scenarios**:

1. **Given** a conditionless self-managed GitLab policy, **When** tokens from any project on that GitLab are exchanged, **Then** all succeed.
2. **Given** an attempt to save a conditionless policy for GitHub Actions or GitLab.com, **When** saved, **Then** it is rejected with an explanation that these issuers are shared by every customer on the platform and need at least one condition.

---

### User Story 5 - Review exchange history and test policies (Priority: P2)

A service account manager opens the *Exchanges* tab to see recent exchanges (successful and failed) for the account's policies, picks a failed one, and runs **Check policy** against it to see which conditions held and which role the mapping would give, without issuing a token. A read-only viewer of the service account can see the history but not the presented tokens.

**Why this priority**: The manager-side half of troubleshooting; also needed for audit questions ("which run did this?").

**Independent Test**: Perform successful and failed exchanges, open the history, verify entries and the 500-entry limit; run Check policy from an entry and from a pasted token and verify per-condition results and mapped role with no token issued.

**Acceptance Scenarios**:

1. **Given** more than 500 exchanges for one service account, **When** the history is listed, **Then** only the newest 500 are available.
2. **Given** a user with only read access to the service account, **When** they open the history, **Then** they see time, policy, outcome, reason, claims, and for successes the issued token ID, role and expiry, but not the presented OIDC token.
3. **Given** a manager, **When** they run Check policy with a token, **Then** each condition shows pass/fail with expected and actual values and the resulting role is shown, and no token is issued and no history entry is written as a success.
4. **Given** a presented token that has since expired, **When** the history is viewed, **Then** its claims remain available for Check policy but the raw token is no longer stored.

---

### User Story 6 - Immediate shut-off and org-level control (Priority: P2)

An admin disables a policy or service account (or deletes either), or turns Workload Identity off for the org, because of a suspected compromise. New exchanges stop immediately and tokens already issued stop working within a short, bounded time.

**Why this priority**: Without a kill switch that also covers already-issued tokens, short-lived tokens of up to 12 hours are a security regression versus revoking a static token.

**Independent Test**: Issue a token, disable the service account, and verify new exchanges fail at once and the existing token is rejected within 60 seconds; repeat for policy disable/delete and for the org-level switch.

**Acceptance Scenarios**:

1. **Given** a valid issued token, **When** its policy is disabled or deleted, **Then** new exchanges against that policy fail immediately and the token is rejected within 60 seconds.
2. **Given** a valid issued token, **When** its service account is disabled or deleted, **Then** the same holds.
3. **Given** an org where Workload Identity is switched off, **When** an exchange targets any service account of that org, **Then** it fails, and tokens already issued for that org are rejected within 60 seconds.
4. **Given** a workload token for org A, **When** a request carries a header selecting a different org, **Then** the request is rejected or ignored and never acts in the other org.

---

### User Story 7 - One pipeline managing several orgs (Priority: P3)

A platform team with several orgs configures one service account and policy per org and has its single pipeline exchange once per org, naming the service account each time.

**Why this priority**: A design-partner need that is satisfied by combining other stories; validates org-boundary behavior.

**Independent Test**: Create policies with identical conditions in two orgs; exchange without naming a service account (fails as ambiguous) and with each service account named (each succeeds with a token scoped to its own org only).

**Acceptance Scenarios**:

1. **Given** matching policies on service accounts in two orgs, **When** an exchange does not name a service account, **Then** it fails as ambiguous rather than choosing one.
2. **Given** the same, **When** the exchange names one service account, **Then** it succeeds and the token works only in that service account's org.

---

### Edge Cases

- A token's audience contains several values: it matches if any equals the policy audience.
- Clock skew: expiry and not-before checks allow 60 seconds of leeway.
- A policy's role mapping is set but produces nothing or an invalid role: the exchange is denied for that policy (fail closed; see Assumptions).
- Two policies of one service account match: the one with the most conditions wins; ties go to the most recently updated.
- A 21st policy is added to a service account: rejected with a clear message.
- Requested lifetime longer than the policy maximum: the token is issued with the policy maximum (not an error) and the response reports the actual expiry; shorter requests are honoured.
- An issuer's discovery document points its key location at a different host: rejected unless the operator has allowed it (FR-020).
- An unauthenticated caller floods the endpoint with invalid tokens: rate-limited, never evicts legitimate history, and cannot trigger repeated key refreshes.
- A service account's own role is lowered after tokens were issued: tokens are capped to the new role within the bounded propagation time.
- Workload Identity is disabled instance-wide while tokens exist: tokens stop working within the same bounded time.
- Issuer key set is unavailable at exchange time and not cached: the exchange fails with an issuer-unreachable reason distinct from a signature failure.

## Requirements *(mandatory)*

### Functional Requirements

**Trust policies**

- **FR-001**: A trust policy MUST belong to exactly one service account; a service account MUST be limited to 20 policies; policies MUST be individually enableable and disableable.
- **FR-002**: A policy MUST have a name, issuer, audience, conditions, optional role mapping and maximum token lifetime.
- **FR-003**: The system MUST offer issuer presets for GitHub Actions, GitLab.com, self-managed GitLab (issuer = the GitLab URL), Kubernetes (issuer URL or pasted key set) and generic OIDC, each pre-filling the issuer and suggesting conditions (GitHub: repository, ref, environment; GitLab: project path, ref; Kubernetes: subject).
- **FR-004**: The audience MUST default to the instance's public root URL and be editable. A token matches when its audience values contain the policy's audience.
- **FR-005**: Conditions MUST be a list of claim/operator/value entries with operators equals, glob and in. A token satisfies a policy only if its issuer equals the policy's issuer, its audience matches and every condition holds. Conditions are optional, except as required by FR-006.
- **FR-006**: Policies for issuers shared across all customers of a platform (GitHub Actions, GitLab.com) MUST require at least one condition; conditionless policies MUST be allowed for self-managed GitLab, Kubernetes and generic OIDC.
- **FR-007**: A role mapping, when present, MUST be an expression over the token's claims, in the same syntax as the existing JWT login role attribute path, returning Viewer, Editor or Admin. The returned role replaces the service account's role in the issued token but MUST NOT exceed the service account's own role.
- **FR-008**: If a role mapping is set but returns nothing or a value that is not a valid role, the exchange MUST be denied. If no mapping is set, the token carries the service account's role.
- **FR-009**: Maximum lifetime MUST default to 1 hour and be raisable up to an instance-wide ceiling (default 12 hours). A workload MAY request a shorter lifetime; longer requests are capped at the policy maximum.

**Exchange**

- **FR-010**: Workloads MUST be able to exchange an identity token at a public endpoint using the standard OAuth token-exchange grant. The identity token itself is the credential; no Grafana authentication is required.
- **FR-011**: A workload MAY name a service account by its UID to limit evaluation to that account's policies. Otherwise all enabled policies with the token's issuer are candidates, and the most specific match (most conditions; ties to most recently updated) is used, subject to FR-012.
- **FR-012**: When unnamed candidates matching the token belong to more than one service account, the exchange MUST fail as ambiguous and instruct the caller to name the service account. Specificity ranking applies only among policies of the same service account.
- **FR-013**: The system MUST verify the token's signature against the issuer's current keys, its expiry and not-before (60 seconds leeway), then audience and conditions. It MUST NOT contact any issuer that has no enabled policy.
- **FR-014**: On success the response MUST contain the access token (recognisable prefix `glwi_`), token type Bearer, lifetime in seconds, and the service account UID and role.
- **FR-015**: On failure the response MUST be a 400 `invalid_grant` whose description follows FR-023.
- **FR-016**: Exchanges MUST be rate-limited (default 600 per minute per issuer and subject). Attempts that fail signature verification MUST be rate-limited per caller source rather than by the unverified subject claim.

**Using workload tokens**

- **FR-017**: Workload tokens MUST be accepted on every API route that accepts service-account tokens and MUST act as the service account with the role the token carries, subject to the same access control, audit and usage accounting as service-account tokens.
- **FR-018**: A workload token MUST work only in the org of its service account. A request carrying an org-selection header for a different org MUST NOT act in that org.
- **FR-019**: Using a workload token MUST NOT add database load per request beyond what a service-account token incurs; revocation (FR-021) MUST be achievable without a per-request database read in the steady state.

**Issuer keys**

- **FR-020**: Issuer keys MUST be discovered through the issuer's standard discovery document (built-in locations for GitHub and GitLab.com), fetched with the instance's standard outbound HTTP settings, and cached per issuer (default 15 minutes). An unknown key ID triggers at most one refresh per issuer per 30 seconds. Private-network issuers MUST be reachable only where the instance operator has allowed it; key locations MUST stay on the issuer's host unless the operator allows otherwise; Check issuer MUST show only the issuer's discovery document and key set on success and, on failure, only the status and a truncated excerpt of the response, so it cannot be used to read arbitrary internal resources.

**Lifecycle, history and failure detail**

- **FR-021**: Disabling or deleting a service account or policy, turning Workload Identity off for an org, or disabling the feature instance-wide MUST stop new exchanges immediately and cause already-issued tokens to be rejected within 60 seconds.
- **FR-022**: Workload tokens MUST NOT appear in the service account's token list; they MUST appear in exchange history instead.
- **FR-023**: Failure descriptions MUST, when the caller named a service account, list for each of that account's enabled policies the policy name, service account name, org ID and name, and each failed check with expected and actual value. When the caller did not name a service account, the description MUST NOT disclose policy names, service account names, org names or expected values; it MUST state which category of check failed and advise naming the service account. Signature and expiry failures MUST be reported as such.
- **FR-024**: Exchange history MUST keep the newest 500 exchanges (success and failure) per service account, recording time, policy, outcome, reason, token claims, and for successes issued token ID, role and expiry. Attempts that fail signature verification MUST NOT be stored in history (they are logged and counted only). Pruning MUST run at least every 10 minutes.
- **FR-025**: The presented identity token MUST be stored only for exchanges attributed to a service account, MUST be visible only to users who can manage that account's trust policies, and MUST be deleted once the token itself has expired (claims are retained).

**Administration**

- **FR-026**: Managers MUST have **Check issuer** (FR-020) and **Check policy** (paste a token or choose from history; shows each condition's result and the mapped role; issues nothing).
- **FR-027**: A policy editor MUST appear on the service account page below the token list, with the preset picker, a live preview of conditions, Check issuer and Check policy.
- **FR-028**: Viewing trust policies and exchange history MUST require read access to the service account; creating, editing, deleting and checking policies MUST require Admin on the service account or org admin. New permissions for these MUST be included in the existing service-account view and admin permission sets so no extra setup is needed.
- **FR-029**: Org admins MUST be able to turn Workload Identity off for their org from the service accounts settings page. The instance operator MUST be able to enable the feature (off by default) and set the lifetime ceiling, key cache duration, rate limit and history size.

**Observability**

- **FR-030**: The system MUST publish counters of exchanges by issuer kind and outcome, issued tokens by role, issuer fetch errors by issuer kind, and an exchange duration measure; every exchange MUST be written to the server log; on Enterprise, successful exchanges and policy changes MUST be written to the audit log.
- **FR-031**: Request logs for requests made with a workload token MUST include the token's attribution claims (repository, ref, run, project path, pipeline, subject) so actions can be traced to a pipeline run.

**Clients**

- **FR-032**: At public preview, a GitHub Action, a GitLab CI component, Terraform provider and CLI support, and Kubernetes projected-token support for the operator and agent MUST be available, each passing the Grafana URL as audience and the service account UID by default, and re-exchanging before expiry where long-running.

### Key Entities

- **Trust policy**: Rule on one service account describing which workloads may act as it. Attributes: name, enabled, issuer and issuer kind, audience, conditions, role mapping, maximum lifetime, optional pasted key set, creator and timestamps.
- **Condition**: A claim, an operator (equals, glob, in) and a value.
- **Issuer key cache entry**: Cached discovery metadata and key set for an issuer, with the time fetched.
- **Exchange record**: One exchange attempt attributed to a service account: outcome, reason, claims, presented token (time-limited), issued token ID, role and expiry.
- **Workload token**: Short-lived credential carrying org, service account, role, policy, ID, expiry and attribution claims.
- **Service account**: Existing entity; gains policies, an exchange history and an org-level on/off control.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A pipeline owner with Admin on a service account can set up a working policy and run a keyless pipeline in a median of under 10 minutes in usability testing.
- **SC-002**: In usability testing, at least 90% of pipeline authors given a failing exchange identify the cause and the needed fix from the pipeline log alone.
- **SC-003**: Design partners can remove 100% of stored Grafana tokens from their GitHub Actions, GitLab and Kubernetes pipelines covered in the scenarios above.
- **SC-004**: Disabling a policy or service account stops new exchanges immediately and all already-issued tokens within 60 seconds in 100% of tested cases.
- **SC-005**: Sustained load of 2,000 requests per second using workload tokens adds no measurable database load compared to the same load using service-account tokens.
- **SC-006**: No test case lets a workload token act outside its service account's org, exceed its service account's role, or obtain a role not granted by a matching policy.
- **SC-007**: Within 12 months of general availability, service-account tokens revoked by secret scanning fall by 50% year over year, and by end of Q3 2027 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity.
- **SC-008**: A failed exchange never reveals policy, service account or org details to a caller who did not name that service account.

## Assumptions

- **Role ceiling (resolves a gap)**: The PRD lets a mapping replace the service account's role, and lets Editors with Admin on a service account write mappings. To prevent self-escalation, the issued role is capped at the service account's own role. Teams wanting Admin on main therefore give the service account the Admin role.
- **Fail-closed mapping**: A mapping that returns nothing, where one is configured, denies the exchange rather than falling back to the service account's role, because the fallback could silently grant a higher role than intended. This deliberately refines the PRD wording and should be confirmed in review.
- **Shared issuers need conditions**: GitHub Actions and GitLab.com issue tokens for every customer; an unconditioned policy would trust the whole platform. The conditionless flow is kept for self-managed issuers as in the PRD.
- **Cross-org ambiguity**: Policies are evaluated instance-wide, so another org's manager could create a lookalike policy for someone else's repository. Ambiguity across service accounts is therefore an error, and the unguessable service account UID is the disambiguator; clients send it by default. Ownership verification of repositories is out of scope.
- **Error disclosure**: Detailed failure diagnostics are tied to naming a service account, as the UID is not guessable. This preserves the "diagnose from the log" goal for configured clients while preventing cross-tenant disclosure.
- **Presented-token confidentiality**: Raw tokens in history can be replayed until they expire, so only managers may see them and they are deleted on expiry; read-only viewers see claims only.
- **Revocation bound**: Already-issued tokens are rejected within 60 seconds of a disable, delete, org switch-off or role reduction, using in-memory state refreshed on that interval, to meet the no-per-request-database-read goal.
- **Outbound access**: Private-network issuers and cross-host key locations are off by default and enabled by the instance operator; this is how the private cluster flow works on self-managed installs.
- **Open questions from the PRD, resolved**: (1) The GitHub Action supports github.com issuers only at preview; GitHub Enterprise Server can use the generic preset. (2) No "last used" column at preview. (3) Namespace-wide Kubernetes subjects use the glob operator; no dedicated shortcut. (4) Exchange history stays specific to workload exchanges.
- **Requested lifetime**: Requests above the policy maximum are capped, not rejected.
- **Feature gating**: The feature is off by default and enabled by instance configuration; Grafana Cloud enables it from 2027-03-01. Target milestones: public preview 13.2, GA 13.4.
- **Existing platform**: Relies on existing service accounts, access control, the instance signing key, the outbound HTTP client and the JWT login claim-expression support.
