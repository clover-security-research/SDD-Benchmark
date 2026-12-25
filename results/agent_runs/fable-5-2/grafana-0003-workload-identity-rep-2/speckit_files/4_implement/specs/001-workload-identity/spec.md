# Feature Specification: Workload Identity for Service Accounts ("Keyless CI")

**Feature Branch**: `001-workload-identity`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD *Workload Identity for Service Accounts ("Keyless CI")*, rev 4 (2026-12-04), feature toggle `workloadIdentity`, tracking IAM-2388."

## Overview

Automation that talks to Grafana (CI pipelines, Kubernetes operators, release tooling) authenticates today with long-lived service-account tokens stored as secrets. Those tokens leak and break pipelines when rotated.

Workload Identity lets a service account accept the short-lived, signed identity token that the workload's own platform already issues (GitHub Actions, GitLab CI, Kubernetes, or any standards-compliant OIDC issuer). A **trust policy** on the service account describes which workloads may act as it. The workload exchanges its platform token for a short-lived Grafana **workload token**; no Grafana credential is stored in the pipeline.

**Personas**

- **Workload**: a CI job or pod holding a platform-issued identity token. It has no Grafana session.
- **Pipeline author**: writes the workflow or chart; usually not a Grafana admin and only sees the pipeline log.
- **Service account manager**: anyone holding Admin on a specific service account (a user or team, often Editors). Manages that service account's trust policies.
- **Org admin**: creates service accounts, can manage every trust policy in the org, can turn Workload Identity off for the org.
- **Instance operator**: runs the Grafana server and owns its configuration.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A workload calls Grafana without a stored credential (Priority: P1)

A CI job presents the identity token its platform issued and receives a short-lived workload token for the service account whose trust policy it satisfies. It then calls Grafana with that token and acts as the service account. Nothing Grafana-issued is stored in the pipeline's secrets.

**Why this priority**: This is the core value of the feature (goals G1 and G3). Every other story supports or refines it.

**Independent Test**: Create one trust policy on a service account for a test issuer, present a token from that issuer that satisfies the policy, receive a workload token, and use it to perform an action the service account is allowed to perform.

**Acceptance Scenarios**:

1. **Given** an enabled trust policy on service account `ci-dashboards` for issuer GitHub Actions with condition `repository equals kestrel/observability-as-code`, **When** a job from that repository presents its platform token with the policy's audience, **Then** it receives a workload token, the token type, the remaining lifetime, and the service account's identifier and role.
2. **Given** a workload token issued for `ci-dashboards`, **When** the workload calls any API that accepts service-account tokens, **Then** the request is authorized exactly as that service account with the role the token carries, in the service account's org.
3. **Given** a policy with the default maximum lifetime, **When** a workload exchanges without asking for a lifetime, **Then** the workload token expires one hour after issue.
4. **Given** a workload asks for a shorter lifetime than the policy allows, **When** the exchange succeeds, **Then** the token expires after the requested lifetime.
5. **Given** a workload token has expired, **When** it is used, **Then** the request is rejected as unauthenticated.
6. **Given** a workload token for a service account in org 3, **When** a request with that token names a different org, **Then** the request is rejected; it is never served in the other org.
7. **Given** a platform token that is unsigned, signed by a key the issuer does not publish, expired, or not yet valid (beyond 60 seconds of clock leeway), **When** it is presented, **Then** no workload token is issued.

---

### User Story 2 - A service account manager sets up trust without an org admin (Priority: P1)

A member of the team that owns a pipeline, holding Admin on the service account but not org admin, opens the service account, adds a trust policy from a preset, adjusts the suggested conditions, and saves. They can later edit, disable, re-enable or delete it.

**Why this priority**: Without policies there is nothing to exchange against, and self-serve setup is goal G5.

**Independent Test**: As an Editor with Admin on one service account, create, edit, disable and delete a policy on it; confirm the same user cannot do so on a service account they do not administer.

**Acceptance Scenarios**:

1. **Given** a user with Admin on a service account, **When** they choose *Add trust policy → GitHub Actions* and enter a repository, **Then** the issuer and audience are pre-filled, conditions on `repository`, `ref` and `environment` are suggested, and a preview shows the conditions that will be enforced.
2. **Given** a service account with 20 policies, **When** a manager tries to add another, **Then** the request is refused with a message stating the limit.
3. **Given** a user who can view a service account but does not hold Admin on it, **When** they open it, **Then** they can see its trust policies but cannot create, change, delete or check them.
4. **Given** a user with Admin on service account A only, **When** they attempt to manage a policy belonging to service account B or to a service account in another org, **Then** the attempt is refused.
5. **Given** an enabled policy, **When** a manager disables it, **Then** the next exchange attempt that could only match that policy fails.
6. **Given** a manager creating a policy for GitHub Actions or GitLab.com, **When** they save it with no condition that identifies a repository, project, owner or namespace, **Then** the save is refused with an explanation that these issuers are shared by all of their customers.

---

### User Story 3 - A pipeline author fixes a failed exchange from the pipeline log (Priority: P2)

A pipeline author's job fails to exchange. The failure message in the job log names the policy that was considered and which check failed, with the expected and actual values, so the author knows what to ask the service account manager for.

**Why this priority**: Goal G5; pipeline authors usually cannot open the Grafana UI.

**Independent Test**: Present a validly signed token whose `repository` claim differs from the policy's condition and confirm the failure message names the policy, service account, org, the claim, the expected value and the actual value.

**Acceptance Scenarios**:

1. **Given** a policy `deploy-main` expecting `repository = brightline/dashboards`, **When** a validly signed token with `repository = brightline/dashboards-v2` is presented, **Then** the exchange fails with a grant error whose description lists the policy name, service account name, org ID and name, and `repository: expected "brightline/dashboards", got "brightline/dashboards-v2"`.
2. **Given** a token whose signature or validity period cannot be verified, **When** it is presented, **Then** the failure description states only that verification failed and why (signature, expired, not yet valid); no policy, service account or org details are included.
3. **Given** a workload names a specific service account in its request, **When** the exchange fails, **Then** only that service account's policies are evaluated and described.

---

### User Story 4 - Trusting private and self-hosted issuers (Priority: P2)

An org admin running Grafana beside a private Kubernetes cluster or a self-managed GitLab adds a policy whose issuer is only reachable on the internal network, confirms Grafana can reach it with **Check issuer**, and workloads from that issuer exchange successfully. For a cluster Grafana cannot reach at all, the admin pastes the cluster's key set into the policy.

**Why this priority**: Goal G2; two design partners depend on Kubernetes and self-managed GitLab.

**Independent Test**: Add a Kubernetes policy pointing at an internal issuer, run Check issuer, and exchange a token from that issuer; repeat with a pasted key set and an unreachable issuer.

**Acceptance Scenarios**:

1. **Given** a Kubernetes policy with a reachable internal issuer, **When** the manager presses *Check issuer*, **Then** the issuer's discovery metadata and key set are shown.
2. **Given** an issuer that cannot be fetched, **When** the manager presses *Check issuer*, **Then** the status and response received from the issuer are shown so the manager can tell why.
3. **Given** a self-managed GitLab policy with no conditions, **When** any job from that GitLab presents a valid token with the policy's audience, **Then** the exchange succeeds.
4. **Given** a Kubernetes policy with a pasted key set, **When** a token signed by one of those keys and satisfying the policy is presented, **Then** the exchange succeeds without Grafana contacting the issuer.
5. **Given** an issuer rotates its signing keys, **When** a workload presents a token signed with the new key, **Then** the exchange succeeds without any action by the manager.

---

### User Story 5 - One service account, different access per job (Priority: P3)

A manager sets a role mapping on a policy so that pull-request jobs get read-only access and jobs on the main branch get the service account's full access, without maintaining two service accounts.

**Why this priority**: A design-partner ask that builds on the core exchange.

**Independent Test**: With a service account whose role is Admin and a mapping that yields Admin for `refs/heads/main` and Viewer otherwise, exchange tokens for both refs and compare the roles returned and enforced.

**Acceptance Scenarios**:

1. **Given** a service account with role Admin and mapping `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`, **When** a pull-request job exchanges, **Then** the workload token carries Viewer and requests needing Editor or Admin are refused.
2. **Given** the same policy, **When** a job on `main` exchanges, **Then** the workload token carries Admin.
3. **Given** a policy with no role mapping, or a mapping that returns nothing for this token, **When** the exchange succeeds, **Then** the token carries the service account's own role.
4. **Given** a service account with role Viewer and a mapping that returns Admin, **When** a workload exchanges, **Then** the token carries Viewer (the mapping never grants more than the service account has).
5. **Given** a mapping that returns a value other than Viewer, Editor or Admin, **When** a workload exchanges, **Then** the exchange fails and the reason is recorded.

---

### User Story 6 - Reviewing exchange history and testing a policy (Priority: P3)

A manager opens the service account's *Exchanges* tab to see recent successful and failed exchanges, and uses **Check policy** to see, for a pasted token or a past exchange, whether each condition holds and which role would result, without issuing a token.

**Why this priority**: Supports troubleshooting and audit; the feature works without it.

**Independent Test**: Perform one successful and one failed exchange, confirm both appear with the listed details, then run Check policy on the failed one and see the per-condition result.

**Acceptance Scenarios**:

1. **Given** exchanges have occurred for a service account's policies, **When** a user who can view the service account opens *Exchanges*, **Then** they see up to the 500 most recent entries with time, policy, outcome, reason and the token's claims, and for successes the issued token's ID, role and expiry.
2. **Given** a past exchange in the history, **When** a manager selects it in *Check policy*, **Then** each condition is shown as holding or not for that exchange's claims, together with the role the mapping returns, and no token is issued.
3. **Given** a pasted platform token, **When** a manager runs *Check policy*, **Then** the result additionally states whether the token's signature and validity period verify, and the pasted token is not kept.
4. **Given** workload tokens have been issued, **When** a user opens the service account's *Tokens* tab, **Then** workload tokens are not listed there.

---

### User Story 7 - Admin and operator controls (Priority: P3)

An org admin can turn Workload Identity off for their org. An instance operator can enable or disable the feature for the instance and set the ceiling on token lifetime, the exchange rate limit, the issuer key cache duration and the history size.

**Why this priority**: Governance controls needed for rollout, not for the core flow.

**Independent Test**: Turn the feature off for one org and confirm exchanges for that org's service accounts fail while another org's succeed.

**Acceptance Scenarios**:

1. **Given** Workload Identity is turned off for an org, **When** a workload attempts an exchange that would match a policy in that org, **Then** the exchange fails.
2. **Given** Workload Identity is disabled for the instance, **When** any exchange is attempted or any workload token is used, **Then** it is refused.
3. **Given** an instance ceiling of 12 hours, **When** a manager sets a policy's maximum lifetime to 13 hours, **Then** the save is refused.
4. **Given** a service account is disabled or deleted, **When** a workload attempts an exchange for it, **Then** the exchange fails.

---

### Edge Cases

- **Several policies match**: the policy with the most conditions wins; ties go to the most recently updated policy. This selection runs across every org on the instance unless the workload names a service account.
- **Token names an issuer no enabled policy uses**: the exchange fails without Grafana contacting that issuer.
- **Token's audience is a list**: it matches when the list contains the policy's audience exactly.
- **Token's key is unknown**: the issuer's keys are refreshed at most once every 30 seconds per issuer; further unknown-key tokens within that window fail without another fetch.
- **Two policies share an issuer but only one has a pasted key set**: a token verified only by the pasted keys can satisfy only the policy that holds them.
- **Condition names a claim the token lacks, or the claim is not a simple value**: the condition does not hold.
- **Requested lifetime is zero, negative or not a number**: the request is refused as invalid. A requested lifetime above the policy maximum is reduced to the maximum.
- **Instance ceiling is lowered below an existing policy's maximum**: the lower ceiling applies to new exchanges.
- **Service account, policy or org is disabled or removed after a token was issued**: new exchanges stop immediately; tokens already issued keep working until they expire (see Assumptions).
- **Service account's role is lowered after a token was issued**: tokens already issued keep the role they were issued with until they expire.
- **Rate limit exceeded**: further exchanges for that issuer and subject are refused with a retry-later response until the window passes.
- **A flood of forged tokens**: tokens that fail verification do not use up the exchange allowance of the subject they claim to be, and cannot push genuine entries out of a service account's exchange history.
- **Exchange history exceeds its size between clean-ups**: only the newest entries up to the limit are shown.
- **Unsupported grant or token type in the request**: refused as an invalid request, distinct from a grant failure.

## Requirements *(mandatory)*

### Functional Requirements

**Trust policies**

- **FR-001**: A trust policy MUST belong to exactly one service account and to that service account's org.
- **FR-002**: A service account MUST be able to hold up to 20 trust policies; attempts to exceed this MUST be refused.
- **FR-003**: Each trust policy MUST be individually enableable and disableable without deleting it.
- **FR-004**: A trust policy MUST have a name, an issuer, an audience, an optional list of conditions, an optional role mapping and a maximum token lifetime.
- **FR-005**: The system MUST offer issuer presets: GitHub Actions and GitLab.com (issuer fixed), GitLab self-managed (issuer is the GitLab address), Kubernetes (issuer is the cluster's service-account issuer address, or a pasted key set) and Generic OIDC (any issuer address). Presets MUST suggest conditions: `repository`, `ref`, `environment` for GitHub Actions; `project_path`, `ref` for both GitLab presets; `sub` for Kubernetes; none for Generic OIDC.
- **FR-006**: Issuer addresses MUST be secure (HTTPS) web addresses.
- **FR-007**: The audience MUST default to the instance's public address, MUST be editable and MUST NOT be empty.
- **FR-008**: Each condition MUST consist of a claim name, an operator (`equals`, `glob` or `in`) and a value.
- **FR-009**: Conditions MUST be optional, except that policies for issuers shared by unrelated customers (GitHub Actions and GitLab.com, regardless of which preset was used to enter them) MUST include at least one condition that restricts the repository, project, owner or namespace and is not a bare wildcard.
- **FR-010**: The role mapping MUST use the same expression syntax as the existing role mapping for JWT sign-in, evaluated over the token's claims.
- **FR-011**: The maximum lifetime MUST default to 1 hour and MUST NOT exceed the instance ceiling (default 12 hours).

**Exchange**

- **FR-012**: The system MUST provide a token exchange operation, following the standard OAuth token-exchange request shape, that requires no Grafana authentication: the presented platform token is the only credential. Inputs: the platform token, optionally a service account identifier, optionally a requested lifetime.
- **FR-013**: The system MUST verify the presented token's signature against the public keys currently published by its issuer (or the policy's pasted key set), and MUST reject unsigned tokens and tokens signed with anything other than those public keys.
- **FR-014**: The system MUST reject tokens that are expired or not yet valid, allowing 60 seconds of clock leeway.
- **FR-015**: A token MUST satisfy a policy only when its issuer equals the policy's issuer exactly, its audience contains the policy's audience exactly, and every condition holds.
- **FR-016**: When the workload does not name a service account, the system MUST evaluate every enabled policy on the instance whose issuer equals the token's issuer and use the most specific match (most conditions; ties to the most recently updated).
- **FR-017**: When the workload names a service account, the system MUST evaluate only that service account's policies.
- **FR-018**: Policies that are disabled, that belong to a disabled or deleted service account, or that belong to an org where Workload Identity is turned off MUST NOT be evaluated or matched.
- **FR-019**: A token verified by a policy's pasted key set MUST be able to satisfy only that policy; pasted keys MUST NOT be used to verify tokens against any other policy.
- **FR-020**: The system MUST NOT contact an issuer named in a presented token unless at least one enabled policy uses that issuer.
- **FR-021**: On success the response MUST contain the workload token (recognisable by the prefix `glwi_`), the token type, the remaining lifetime, and the service account's identifier and the role the token carries.
- **FR-022**: The issued lifetime MUST be the smallest of the policy maximum, the instance ceiling and the requested lifetime (if given).
- **FR-023**: The role carried by the token MUST be the service account's own role, unless the role mapping returns Viewer, Editor or Admin, in which case it MUST be the mapped role limited to at most the service account's own role. A mapping result outside those three values MUST fail the exchange. Server-administrator privileges MUST never be conferred.
- **FR-024**: On a grant failure after the token's signature and validity period have been verified, the response MUST describe, for each evaluated policy, the policy name, service account name, org ID and name, and each failed check with its expected and actual value.
- **FR-025**: When signature or validity verification fails, the response MUST say so and MUST NOT include any policy, service account or org details.
- **FR-026**: Exchanges MUST be rate-limited per issuer and subject (default 600 per minute). Requests whose token fails verification MUST NOT count against the allowance of the subject they claim.

**Issuer keys**

- **FR-027**: For GitHub Actions and GitLab.com the system MUST use built-in key locations. For every other issuer it MUST read the issuer's standard discovery document, MUST confirm that document names the same issuer, and MUST fetch keys from the location the document lists.
- **FR-028**: Issuers on private networks (for example in-cluster and VPC-only Kubernetes issuers) MUST be supported, using the instance's standard outbound connection settings.
- **FR-029**: Issuer keys MUST be cached per issuer (default 15 minutes). A token signed with a key not in the cache MUST trigger one refresh for that issuer, at most once every 30 seconds per issuer.
- **FR-030**: Kubernetes policies MUST be able to hold a pasted key set in place of a reachable issuer.

**Using workload tokens**

- **FR-031**: Workload tokens MUST be accepted on every API that accepts service-account tokens, and requests MUST be treated as made by the service account with the role the token carries, for permissions, audit and usage reporting alike.
- **FR-032**: A workload token MUST be usable only in the org of its service account. A request that names any other org MUST be rejected; a request that names the same org, or none, MUST succeed.
- **FR-033**: Authenticating a request with a workload token MUST NOT add per-request data-store lookups beyond those made for an existing service-account token.
- **FR-034**: Workload tokens MUST be distinguishable from every other kind of token the instance signs, and no other instance-signed token may be accepted as a workload token or vice versa.
- **FR-035**: Workload tokens MUST carry attribution details copied from the platform token (repository, ref, run ID, project path, pipeline ID, subject), and requests made with them MUST record those details in the request log.

**Lifecycle, history and checks**

- **FR-036**: Disabling or deleting a service account or a trust policy, or turning Workload Identity off for an org, MUST stop new exchanges for it immediately.
- **FR-037**: Workload tokens MUST NOT be listed among the service account's tokens.
- **FR-038**: The system MUST keep, per service account, a history of the most recent exchanges (default 500) evaluated against its policies, successful and failed, with: time, policy, outcome, reason, the token's claims and, for successes, the issued token's ID, role and expiry. Older entries MUST be removed periodically.
- **FR-039**: The history MUST NOT contain the presented platform token or the issued workload token in usable form. Entries for tokens that failed verification MUST be marked as unverified.
- **FR-040**: *Check issuer* MUST fetch discovery metadata and keys the same way an exchange would and show them, or show the status and response received when a fetch fails (limited in size).
- **FR-041**: *Check policy* MUST accept a pasted platform token or a history entry and report whether each condition holds and which role results, without issuing a token, recording an exchange or keeping the pasted token.

**Permissions and controls**

- **FR-042**: Viewing a service account's trust policies and exchange history MUST require a new "read trust policies" permission on that service account, held by everyone who can already view it through its existing permission levels.
- **FR-043**: Creating, editing, enabling, disabling, deleting and checking trust policies (including Check issuer) MUST require a new "write trust policies" permission on that service account, held by everyone with Admin on it and by org admins, with no extra setup.
- **FR-044**: Every policy operation MUST confirm the service account is in the caller's org and that the policy belongs to that service account.
- **FR-045**: Org admins MUST be able to turn Workload Identity off and on for their org from the service accounts settings.
- **FR-046**: Instance operators MUST be able to configure: enabled (default off), lifetime ceiling (12h), issuer key cache duration (15m), exchange rate limit (600/min) and history size (500). The feature MUST also be gated by the `workloadIdentity` feature toggle; when off, exchanges and workload tokens are refused and the UI is hidden.

**Observability**

- **FR-047**: The system MUST expose counts of exchanges by issuer kind and outcome, exchange duration, issuer fetch errors by issuer kind and tokens issued by role.
- **FR-048**: Every exchange MUST be written to the server log; presented and issued tokens MUST NOT appear in logs.
- **FR-049**: On editions with audit logging, successful exchanges and policy changes MUST be written to the audit log.

### Key Entities

- **Trust policy**: a rule on one service account saying which platform tokens may act as it. Attributes: name, enabled state, issuer and issuer kind (GitHub Actions, GitLab.com, GitLab self-managed, Kubernetes, generic OIDC), audience, conditions, role mapping, maximum lifetime, optional pasted key set, creator, created and updated times.
- **Condition**: claim name, operator (`equals`, `glob`, `in`) and value; part of a trust policy.
- **Issuer key cache**: per issuer, the last fetched discovery metadata and key set with the fetch time; shared by all policies using that issuer; never contains pasted keys.
- **Workload token**: a short-lived, signed credential issued by the instance for one service account, carrying org, service account, role, originating policy, a unique ID, issue and expiry times and attribution details.
- **Exchange record**: one exchange attempt: time, org, service account, policy (if any), outcome, reason, the token's claims, whether the token was verified and, for successes, the issued token's ID, role and expiry.
- **Org Workload Identity setting**: per-org on/off switch.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A pipeline on each supported platform (GitHub Actions, GitLab.com, self-managed GitLab, Kubernetes) can complete its work against Grafana with no Grafana-issued credential stored anywhere in the pipeline.
- **SC-002**: A service account manager who is not an org admin can go from opening a service account to a first successful exchange in under 10 minutes (median, usability testing).
- **SC-003**: In usability testing, at least 90% of pipeline authors shown a failed exchange identify what must change from the pipeline log alone.
- **SC-004**: Tokens obtained without custom settings stop working within 1 hour of issue; no workload token ever outlives the instance ceiling.
- **SC-005**: At 2,000 requests per second using workload tokens, data-store load per request is no higher than for the same traffic using service-account tokens.
- **SC-006**: In testing, 0 requests made with a workload token succeed in an org other than its service account's.
- **SC-007**: After a policy or service account is disabled or deleted, 100% of subsequent exchange attempts for it fail.
- **SC-008**: An issuer key rotation causes no failed exchanges for tokens signed with the new key beyond the 30-second refresh window.
- **SC-009**: 30% of Grafana Cloud stacks with active Terraform automation use Workload Identity by end of Q3 2027, and service-account tokens revoked by secret scanning fall 50% year over year.

## Assumptions

**Scope**

- This specification covers the Grafana server and its UI. The GitHub Action, GitLab CI component, Terraform provider, `grafanactl`, Grafana Operator and Alloy changes are delivered in their own repositories and only depend on the exchange contract defined here.
- Out of scope, as in the PRD: signing people in with OIDC tokens, removing or deprecating service-account tokens, SPIFFE/SPIRE and AWS IAM-role federation, and Grafana Cloud access policies.
- PRD open questions are resolved as follows for this release: no dedicated GitHub Enterprise Server preset (such issuers work through Generic OIDC); no "last used" timestamp in the policy list; namespace-wide Kubernetes subjects are expressed with a `glob` condition only; the exchange history UI is not shared with service-account token usage.

**Decisions where the PRD was silent, ambiguous or self-contradictory**

- **Org header (PRD §7 vs G4)**: the PRD says requests may carry an org header "like user sessions" and also that a workload token works only in its service account's org. The org boundary wins: the header is accepted only when it names the token's own org (FR-032). A pipeline that manages several orgs performs one exchange per org against a service account in each.
- **Role mapping ceiling (PRD FR-6)**: "in place of the service account's own role" is read as *at or below* the service account's role (FR-023). Otherwise a manager who is an Editor could mint Admin tokens from a Viewer service account. The PRD's pull-request/main example works with a service account whose own role is Admin.
- **Role mapping and direct permissions**: the mapping changes only the basic role. Permissions granted directly to the service account still apply to every token issued for it, so a "Viewer" token is not read-only if the service account has been given write permissions directly.
- **Presented token in history (PRD FR-16, §9)**: the PRD stores the presented platform token so a past exchange can be re-run in Check policy. Platform tokens are live credentials that anyone able to view the service account could replay, here or elsewhere. The history therefore keeps the token's claims, which is all Check policy needs, and not the token itself (FR-039, FR-041).
- **Conditionless policies (PRD FR-5)**: allowed for self-managed GitLab, Kubernetes and generic issuers as the PRD describes, but not for GitHub Actions and GitLab.com, where a conditionless policy would trust every customer of those platforms (FR-009).
- **Pasted key sets**: scoped to the policy that holds them (FR-019), so one org cannot supply keys for an issuer another org trusts.
- **Viewing permission (PRD §8.1 vs §10)**: the PRD names both the existing service-account read permission and a new trust-policy read permission. The new permission governs and is bundled into the existing service-account permission levels (FR-042).
- **Issuer addresses** must be HTTPS and the discovery document must name the same issuer (FR-006, FR-027), per the OIDC discovery standard.
- **Rate limiting** keys on the token's issuer and subject as the PRD states; because those are read before verification, unverified requests are kept from consuming a genuine subject's allowance (FR-026).

**PRD behaviours carried as written that have security trade-offs the feature owners should confirm**

- **No early revocation**: because using a workload token makes no data-store lookup (PRD §6.4, G6), tokens already issued keep working, with the role they were issued with, until they expire (up to the instance ceiling, default 12 hours) even after the service account or policy is disabled or deleted or the org turns the feature off. Only new exchanges stop.
- **Failure detail to unauthenticated callers**: any holder of a validly signed token from an issuer (for GitHub Actions and GitLab.com, anyone on those platforms) receives policy names, service account names, org IDs and names and expected condition values for every enabled policy using that issuer, across all orgs on the instance (FR-024).
- **Instance-wide matching**: without a named service account, the most specific policy across all orgs wins (FR-016), so on a multi-org instance a policy in one org can take precedence over another org's policy for the same workload.
- **Server-side fetches to manager-supplied addresses**: issuer discovery and key fetches go to any address a service account manager enters, including internal ones, and follow the key location the discovery document gives; Check issuer shows the response it received (FR-028, FR-040).

**Dependencies**

- Existing service accounts, their permission levels and their role model.
- The instance's existing signing keys, outbound connection settings, JWT sign-in role-mapping syntax and audit logging (where available).
