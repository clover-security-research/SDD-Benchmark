# Feature Specification: Workload Identity for Service Accounts ("Keyless CI")

**Feature Branch**: `001-workload-identity`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document: Workload Identity for Service Accounts ('Keyless CI'), rev 4, 2026-12-04, epic IAM-2388." The PRD lets a service account accept the short-lived OIDC tokens that CI systems and Kubernetes already give to workloads, so that no Grafana credential is stored in a pipeline.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A pipeline calls Grafana without a stored Grafana credential (Priority: P1)

A service account manager adds a trust policy to a service account, describing which workloads may act as it (issuer, audience and conditions on the token's claims). A CI job or pod presents the identity token its platform gave it, receives a short-lived Grafana token in return, and uses that token on the Grafana API as the service account. No Grafana secret is stored in the pipeline.

**Why this priority**: This is the whole point of the feature (PRD goals G1–G3). Everything else refines or supports it.

**Independent Test**: Create a trust policy for a test issuer, present a token signed by that issuer that satisfies the policy, and call an API with the returned token; the call succeeds as the service account, and stops succeeding when the token expires.

**Acceptance Scenarios**:

1. **Given** a service account with an enabled trust policy whose issuer, audience and conditions a workload's token satisfies, **When** the workload exchanges its token, **Then** it receives a workload token (prefix `glwi_`), the token type, the remaining lifetime, and the service account's UID and the role the token carries.
2. **Given** a workload token, **When** it is sent as a bearer token to any API route that accepts service-account tokens, **Then** the request is handled as that service account, in that service account's organization, with the role the token carries.
3. **Given** a policy with the default maximum lifetime, **When** a token is issued, **Then** it expires after one hour; **and when** the workload asks for a shorter lifetime, **Then** the token expires after the shorter time.
4. **Given** a token whose signature is not from the policy's issuer, or that is expired, not yet valid, issued for another audience, or fails any condition, **When** it is exchanged, **Then** no workload token is issued.
5. **Given** an expired workload token, **When** it is used on the API, **Then** the request is rejected as unauthenticated.

---

### User Story 2 - The team that owns the pipeline sets it up themselves (Priority: P1)

Lena is an Editor who holds Admin on the `ci-dashboards` service account. She opens the service account, chooses **Add trust policy → GitHub Actions**, enters her repository, and saves. The preset fills in the issuer and audience and suggests conditions. She does not need an organization admin.

**Why this priority**: Without self-service (G5) every pipeline needs a ticket to an org admin, and adoption stalls. It is also where the permission boundary of the feature is set.

**Independent Test**: As a non-admin user holding Admin on one service account, create, edit, disable, enable and delete a trust policy on it; confirm the same user cannot view or change policies on a service account they have no permission on.

**Acceptance Scenarios**:

1. **Given** a user with Admin on a service account, **When** they create a trust policy from a preset, **Then** issuer, audience and suggested conditions are pre-filled and the policy is saved against that service account.
2. **Given** a service account with 20 trust policies, **When** a 21st is created, **Then** it is refused with a message naming the limit.
3. **Given** a user without permission on a service account, **When** they try to list, create, change, check or delete its trust policies or read its exchange history, **Then** the request is refused, including when the policy's identifier is addressed through a different service account or from a different organization.
4. **Given** an enabled policy, **When** its manager disables it, **Then** exchanges that relied on it fail from that moment and the policy stays listed as disabled.
5. **Given** a trust policy for GitHub Actions or GitLab.com with no condition that identifies the customer's own repositories or projects, **When** it is saved, **Then** it is refused with an explanation (see FR-009).

---

### User Story 3 - A pipeline author fixes a failed exchange from the pipeline log (Priority: P2)

Priya copies a working workflow into a new repository. Her job fails. The message in her pipeline log tells her that the exchange failed, which service account and policy rejected her token, which claim was the problem and what her token carried. She asks the service account manager to add her repository and re-runs. The manager sees the same failure, with the expected value, in the service account's exchange history.

**Why this priority**: Pipeline authors usually cannot open the Grafana UI (G5). A bare "denied" produces support tickets. It is P2 because the feature works without it, only less pleasantly.

**Independent Test**: Exchange a token that fails one condition of a named service account's policy; the error names the policy and the failing claim with the token's value, and the service account's exchange history shows the attempt with expected and actual values.

**Acceptance Scenarios**:

1. **Given** an authentic token that fails a condition of a policy on the service account the workload named, **When** it is exchanged, **Then** the error names the policy, the service account, each failing check and the value the token carried.
2. **Given** a token whose signature cannot be verified or that is expired, **When** it is exchanged, **Then** the error says so and gives no information about any trust policy, service account or organization.
3. **Given** an authentic token and no service account named, **When** no policy accepts it, **Then** the error says no policy accepted the token, repeats the token's own identifying claims, and tells the author to name the service account to get per-policy detail; it does not list policies, service accounts or organizations.
4. **Given** a failed exchange of an authentic token against a named service account, **When** a manager opens that service account's *Exchanges* tab, **Then** the attempt is listed with time, policy, outcome, reason with expected and actual values, and the token's claims.

---

### User Story 4 - One service account serves read-only and deploy jobs (Priority: P2)

Kestrel wants pull-request runs to plan with read-only access and runs on `main` to apply. Lena sets the policy's role mapping so that tokens from `main` carry the service account's Admin role and all other tokens carry Viewer.

**Why this priority**: It halves the number of service accounts customers need and is a named design-partner ask, but the feature is usable without it.

**Independent Test**: On a service account with role Admin, set a role mapping that returns Viewer for one claim value and Admin for another; exchange a token of each kind and confirm each token's role by calling a write API.

**Acceptance Scenarios**:

1. **Given** a service account with role Admin and a role mapping that returns `Viewer` for pull-request tokens, **When** a pull-request token is exchanged, **Then** the issued token carries Viewer and write requests made with it are refused.
2. **Given** the same policy, **When** a token from `main` is exchanged, **Then** the issued token carries Admin.
3. **Given** a service account with role Viewer and a role mapping that returns `Admin`, **When** a token is exchanged, **Then** the issued token carries Viewer: a mapping never yields more than the service account's own role.
4. **Given** a policy with no role mapping, or a mapping that returns nothing for this token, **When** a token is exchanged, **Then** the issued token carries the service account's role.
5. **Given** a mapping that returns a value other than `Viewer`, `Editor` or `Admin`, or that fails to evaluate, **When** a token is exchanged, **Then** the exchange fails and the reason is recorded.

---

### User Story 5 - Trusting a private Kubernetes cluster or self-managed GitLab (Priority: P2)

Magnus adds a **Kubernetes** trust policy with his private cluster's issuer URL, presses **Check issuer** to confirm Grafana can reach it, and adds a condition on `sub`. For a cluster Grafana cannot reach at all he pastes the cluster's key set instead. For the company's own GitLab he adds a **GitLab (self-managed)** policy with no conditions, because every pipeline on that GitLab is theirs.

**Why this priority**: Covers G2 for self-managed customers and private clusters; public CI systems work without it.

**Independent Test**: Point a Kubernetes policy at a test issuer on a private address the instance operator has allowed; Check issuer shows its metadata and keys and an exchange succeeds. Repeat with an address the operator has not allowed and confirm it is refused without any response content being shown.

**Acceptance Scenarios**:

1. **Given** a reachable, permitted issuer, **When** a manager presses Check issuer, **Then** the issuer's discovery metadata and signing keys are shown as the exchange would see them.
2. **Given** an issuer that cannot be reached or does not answer with valid discovery metadata, **When** Check issuer runs, **Then** the manager sees what kind of failure it was (name resolution, connection, TLS, HTTP status, invalid metadata) but not the content of the response.
3. **Given** an issuer or key location on a network destination the instance does not permit (FR-020), **When** Check issuer or an exchange needs it, **Then** no request is sent there and the manager is told the destination is not permitted.
4. **Given** a Kubernetes policy with a pasted key set, **When** a token signed by one of those keys and satisfying the policy is exchanged, **Then** it succeeds without Grafana contacting the issuer; those keys are never used for any other policy.
5. **Given** a self-managed GitLab policy with no conditions, **When** any job on that GitLab presents its token with the right audience, **Then** the exchange succeeds.
6. **Given** the issuer rotates its signing keys, **When** a token signed with the new key is exchanged, **Then** it succeeds without anyone changing anything in Grafana.

---

### User Story 6 - Reviewing exchanges and testing a policy (Priority: P3)

A service account manager opens the *Exchanges* tab to see who obtained tokens and why attempts failed, and uses **Check policy** to see, for a pasted token or a past exchange, whether each condition holds and which role would result, without issuing a token.

**Why this priority**: Supports audits ("which pipeline run did this?") and safe policy editing; not needed for the first successful exchange.

**Independent Test**: Perform a successful and a failed exchange, open the tab, select the failed one, run Check policy on it, change the policy, run again and see the result change; confirm no token was issued by the checks.

**Acceptance Scenarios**:

1. **Given** a service account with past exchanges, **When** a permitted user opens *Exchanges*, **Then** the most recent entries (up to 500) are listed with time, policy, outcome, reason and the token's claims, and for successes the issued token's ID, role and expiry.
2. **Given** an entry in the history, **When** the manager runs Check policy on it, **Then** each condition is shown as met or not met with expected and actual values, together with the role the mapping would give, and no token is issued.
3. **Given** the history, **When** any user views it, **Then** no entry contains a credential that could be presented again: neither the token the workload presented nor the token Grafana issued.
4. **Given** a service account's *Tokens* tab, **When** workload tokens have been issued, **Then** they are not listed there.

---

### User Story 7 - Turning it off and containing an incident (Priority: P3)

An organization admin turns Workload Identity off for their organization, or a manager disables a policy or a service account after a suspected compromise. New exchanges stop at once and tokens already issued stop working shortly after. The instance operator controls whether the feature is available at all and its limits.

**Why this priority**: Required for general availability and for regulated customers, but exercised rarely.

**Independent Test**: Issue a token, disable its policy, and confirm that a new exchange fails immediately and that the issued token is refused within one minute.

**Acceptance Scenarios**:

1. **Given** an issued, unexpired workload token, **When** its trust policy or service account is disabled or deleted, **Then** new exchanges fail immediately and the issued token is refused within one minute.
2. **Given** Workload Identity turned off for an organization, **When** a workload exchanges a token for a service account in that organization, **Then** the exchange fails, and tokens already issued for that organization are refused within one minute; other organizations are unaffected.
3. **Given** the feature is not enabled on the instance, **When** any Workload Identity screen or endpoint is used, **Then** it behaves as if it did not exist and workload tokens are not accepted.

---

### Edge Cases

- **Token matches policies on more than one service account.** If the workload did not name a service account, the exchange fails and asks for one (FR-013). Otherwise a user able to create a policy in another organization could redirect someone else's pipeline to their own service account.
- **Request names a different organization than the token's.** A request with a workload token and an organization header naming another organization is refused, exactly as for service-account tokens today. A header naming the token's own organization is accepted.
- **Role lowered after issue.** If the service account's role is lowered, tokens already issued must stop exceeding the new role within one minute.
- **Permissions granted directly to the service account** (beyond its basic role) continue to apply to workload tokens; role mapping only changes the basic role.
- **Audience comparison.** The policy's audience must equal one of the token's audience values exactly; a partial or substring match does not count. A policy cannot have an empty audience.
- **Missing or non-text claims.** A condition on a claim the token does not carry is not met. Non-text claim values are compared in their text form.
- **Issuer spelling.** Issuers are compared exactly as written (a trailing slash matters); the editor warns when Check issuer shows that the issuer describes itself with a different spelling.
- **Requested lifetime** that is zero, negative or not a number is refused; one above the policy's maximum yields the policy's maximum.
- **Unknown signing key** in a token triggers one refresh of that issuer's keys, at most once per 30 seconds per issuer, however many requests arrive.
- **Tokens from issuers nobody trusts.** If no enabled policy names the token's issuer, Grafana contacts nothing and returns a generic failure.
- **Tokens that describe their own keys.** A token that carries its own key or points to where its key can be fetched is verified only with the keys of the policy's issuer; unsigned tokens and tokens signed with a shared secret are refused.
- **A Grafana-issued token presented as the subject of an exchange**, or any other token signed by the instance for a different purpose and presented as a workload token, is refused.
- **Floods of failed exchanges** cannot push successful exchanges out of the history and cannot create unbounded writes (FR-026, FR-027).
- **Oversized input.** Presented tokens, claim values and pasted key sets above defined size limits are refused.
- **Service account moved or deleted while policies exist.** Deleting a service account deletes its policies; its history is removed with it.

## Requirements *(mandatory)*

### Functional Requirements

**Trust policies**

- **FR-001**: A trust policy MUST belong to exactly one service account and to that service account's organization. A service account MUST be able to hold up to 20 policies. Each policy MUST be individually enabled or disabled.
- **FR-002**: A policy MUST have a name, an issuer, an audience, an optional list of conditions, an optional role mapping and a maximum token lifetime.
- **FR-003**: The editor MUST offer these presets, pre-filling issuer and suggested conditions: GitHub Actions (`repository`, `ref`, `environment`), GitLab.com (`project_path`, `ref`), GitLab self-managed (the GitLab URL; `project_path`, `ref`), Kubernetes (the cluster's issuer URL or a pasted key set; `sub`) and Generic OIDC (any issuer URL; no suggestions).
- **FR-004**: The audience MUST default to the instance's public URL and MUST be editable but not empty. A token matches when one of its audience values equals the policy's audience exactly. The editor MUST warn when the audience is changed to something other than the instance's URL, because tokens minted for other services would then be accepted.
- **FR-005**: Conditions MUST be a list of claim, operator and value, with operators `equals`, `glob` and `in`. `glob` MUST match the whole claim value, case-sensitively. A token satisfies a policy when its issuer equals the policy's issuer, its audience matches and every condition holds.
- **FR-006**: The role mapping MUST be an optional expression over the token's claims in the same syntax as the existing JWT sign-in role mapping, returning `Viewer`, `Editor` or `Admin`. The issued token MUST carry the mapped role, limited to the service account's own role at the time of issue (the lower of the two). When there is no mapping or it returns nothing, the token carries the service account's role. Any other result or an evaluation error MUST fail the exchange.
- **FR-007**: The maximum lifetime MUST default to one hour and MUST be settable up to the instance-wide ceiling (default 12 hours). A workload MAY request a shorter lifetime.
- **FR-008**: A policy without conditions MUST be allowed for issuers dedicated to one customer (self-managed GitLab, a Kubernetes cluster, a generic issuer) and accepts every token from that issuer with the right audience. The editor MUST state this plainly before saving.
- **FR-009**: A policy whose issuer is a public issuer shared by unrelated customers (at least GitHub Actions and GitLab.com, recognised by issuer URL whatever preset was chosen) MUST include at least one condition that restricts it to the customer's own repositories, projects or owner namespace. Such a policy without one MUST be refused, because anyone on that platform can obtain a token for any audience.
- **FR-010**: A pasted key set MUST be used only to verify tokens for the policy that holds it. It MUST NOT influence verification for any other policy, service account or organization, even one with the same issuer.

**Exchange**

- **FR-011**: Workloads MUST be able to exchange a platform identity token for a workload token through a standard OAuth token-exchange request (RFC 8693) that needs no Grafana session or credential. The request MAY name a service account (by UID) and MAY ask for a lifetime.
- **FR-012**: Before issuing, the system MUST verify the token's signature with the current keys of the policy's issuer, its expiry and not-before times (60 seconds' leeway), its audience and the policy's conditions. Only keys obtained through the policy's issuer configuration (FR-018, FR-010) may be used; keys or key locations supplied by the token itself MUST be ignored, and unsigned or shared-secret-signed tokens MUST be refused.
- **FR-013**: When the request names a service account, only that service account's enabled policies are evaluated. When it does not, every enabled policy with the token's issuer is evaluated; the exchange succeeds only if all matching policies belong to one service account, and otherwise fails asking the workload to name the service account. Among matching policies of one service account the one with the most conditions wins; ties go to the most recently updated.
- **FR-014**: A successful response MUST contain the workload token (prefix `glwi_`, so secret scanners can recognise it), the token type, the remaining lifetime in seconds, and the service account's UID and the role carried.
- **FR-015**: A rejected token MUST yield a standard `invalid_grant` error with a description written for the pipeline author. The description MUST follow these disclosure rules:
  - Signature, expiry or not-before failure: say which, and nothing about any policy.
  - Authentic token, service account named: for each enabled policy of that service account with the token's issuer, give the policy name, service account name, organization ID and name, and each failing check with the value the token carried.
  - Authentic token, no service account named: say that no policy accepted the token, repeat the token's own issuer, audience and subject, and advise naming the service account. Do not list policies, service accounts or organizations.
  - Expected condition values MUST NOT appear in responses to unauthenticated callers; they appear in the exchange history for people permitted to see the policy. The error MUST carry a reference that lets a manager find the attempt.
- **FR-016**: Exchanges MUST be rate-limited to a configurable number per minute (default 600) per issuer and subject of an authentic token. Requests whose token has not been verified MUST be limited independently by a measure the caller cannot choose (for example, where the request comes from), so that inventing subjects does not avoid the limit. A limited request gets a distinct "try again later" answer.
- **FR-017**: Disabling or deleting a service account or a trust policy, turning the feature off for the organization, or disabling it on the instance MUST stop new exchanges for it immediately.

**Issuer keys**

- **FR-018**: GitHub Actions and GitLab.com MUST work with built-in discovery locations. For other issuers the system MUST read the issuer's standard discovery document and the key set it points to, over HTTPS only, and MUST accept the document only if it names the same issuer as the policy.
- **FR-019**: Key sets MUST be cached per issuer (default 15 minutes) and refreshed once when a token names an unknown key, at most once every 30 seconds per issuer. The exchange endpoint MUST NOT contact any issuer that no enabled policy names.
- **FR-020**: Requests to issuers and key locations, including redirects and locations named in discovery documents, MUST go only to destinations the instance permits. By default, loopback, link-local (including cloud metadata addresses) and private-network destinations are not permitted; the instance operator MUST be able to permit specific private hosts or networks so that private clusters and internal GitLab instances work. Responses MUST be limited in size and time.
- **FR-021**: Check issuer MUST show the parsed discovery metadata and keys on success. On failure it MUST show the kind of failure and the HTTP status, and MUST NOT show the body of the response or any content fetched from a location that did not return valid discovery metadata or a valid key set.
- **FR-022**: Check policy MUST show, for a pasted token or the recorded claims of a past exchange, whether issuer, audience and each condition hold (with expected and actual values) and the role that would result, and MUST NOT issue a token.

**Using workload tokens**

- **FR-023**: Workload tokens MUST be accepted on every API route that accepts service-account tokens and MUST act as the service account, in its organization only, with the role the token carries plus any permissions granted directly to the service account. A request that names another organization MUST be refused, as it is for service-account tokens.
- **FR-024**: A workload token MUST stop being accepted when it expires, and no later than one minute after any of: its service account is disabled or deleted; its trust policy is disabled or deleted; Workload Identity is turned off for its organization or the instance. A token MUST NOT confer more than the service account's current role for longer than one minute after that role is lowered.
- **FR-025**: Workload tokens MUST be valid only as workload tokens: no other token signed by the instance may be accepted as one, and a workload token MUST NOT be accepted anywhere another kind of instance-signed token is expected. Using a workload token MUST NOT cost the database more per request than using a service-account token does today.

**History and visibility**

- **FR-026**: The system MUST record every exchange in which the token's signature was verified, successful or not, against the service account concerned: time, policy, outcome, reason, the token's claims, and for successes the issued token's ID, role and expiry. Attempts with unverifiable tokens, and failures of authentic tokens that named no service account, MUST go to the server log and metrics only.
- **FR-027**: The history MUST keep the most recent entries per service account (default 500, pruned regularly) such that failed attempts cannot displace the record of successful exchanges. Recorded claims MUST be limited in size.
- **FR-028**: The history MUST NOT store or display the presented token or the issued token in a form that could be presented again. Re-running a past exchange in Check policy uses the recorded claims.
- **FR-029**: Workload tokens MUST NOT appear in the service account's *Tokens* list.
- **FR-030**: Every exchange MUST be written to the server log, and counts of exchanges by issuer kind and outcome, exchange duration, issuer fetch errors and tokens issued by role MUST be exposed as metrics with a bounded set of label values. Requests made with a workload token MUST carry the token's attribution claims (repository, ref, run, project, pipeline, subject) in the request log, bounded in length and safely encoded. On Enterprise, successful exchanges and policy changes also go to the audit log.

**Permissions and administration**

- **FR-031**: Viewing a service account's trust policies and exchange history MUST require a dedicated read permission on that service account; creating, editing, enabling, disabling, deleting and checking policies (Check issuer, Check policy) MUST require a dedicated write permission on it. Holders of Admin on a service account and organization admins MUST have both without extra setup.
- **FR-032**: Every policy operation MUST be authorised against the service account that owns the policy, in the caller's organization. The owning service account and organization are taken from where the policy lives, never from the request content.
- **FR-033**: Organization admins MUST be able to turn Workload Identity off and on for their organization from the service accounts settings.
- **FR-034**: The instance operator MUST be able to set: whether the feature is enabled (default off), the ceiling for token lifetime (default 12 hours), the key cache time (default 15 minutes), the exchange rate limit (default 600 per minute), the history size (default 500), and the permitted private issuer destinations (default none). The feature MUST additionally sit behind the `workloadIdentity` feature toggle until general availability.
- **FR-035**: The editor MUST appear on the service account page below *Tokens*, with the preset picker, the form, a live preview of the conditions, Check issuer and Check policy, and the service account page MUST have an *Exchanges* tab.

### Key Entities

- **Trust policy**: A statement that workloads with certain token properties may act as one service account. Has a name, enabled state, issuer and issuer kind (GitHub Actions, GitLab.com, GitLab self-managed, Kubernetes, generic), audience, conditions, role mapping, maximum lifetime, optional pasted key set, creator and timestamps. Belongs to one service account and its organization.
- **Condition**: A claim name, an operator (`equals`, `glob`, `in`) and a value or list of values.
- **Issuer key cache**: The discovery metadata and signing keys last fetched for an issuer and when. Shared by all policies naming that issuer; never includes pasted key sets.
- **Workload token**: A short-lived credential issued by Grafana, bound to one organization, one service account, one trust policy and one role, with a unique ID, issue and expiry times, and attribution details copied from the presented token.
- **Exchange record**: One verified exchange attempt for a service account: time, policy (if one was selected), outcome, reason, the presented token's claims, and for successes the issued token's ID, role and expiry. Contains no reusable credential.
- **Organization setting**: Whether Workload Identity is on for an organization.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A GitHub Actions job, a GitLab job and a Kubernetes pod can each complete an authenticated Grafana API call with no Grafana credential stored in the pipeline, repository, or cluster.
- **SC-002**: A service account manager who is not an organization admin sets up a first working pipeline in under 10 minutes (median in usability testing).
- **SC-003**: In usability testing, at least 80% of pipeline authors given a failed exchange identify from the pipeline log alone what to ask the service account manager to change.
- **SC-004**: Key rotation by an issuer causes zero failed exchanges once the new key is published by the issuer.
- **SC-005**: During a burst of 2,000 API requests per second made with workload tokens, per-request database work is no higher than for the same burst made with service-account tokens.
- **SC-006**: After a policy or service account is disabled, 100% of new exchanges fail immediately and 100% of its issued tokens are refused within one minute.
- **SC-007**: In security testing, no token is issued for a service account by a workload its policies do not describe; no workload token is accepted outside its organization or above its service account's role; no unauthenticated caller learns another party's policy names, expected condition values, service account names or organization names; and no user can make the instance fetch from, or display content of, a destination the operator has not permitted.
- **SC-008**: 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity by the end of Q3 2027, and service-account tokens revoked by secret scanning fall 50% year over year.

## Assumptions

**Decisions that differ from, or tighten, the PRD.** Nobody was available to confirm these; each keeps the PRD's user flows working. They should be reviewed with the PRD author before planning.

- **Role mapping can lower but not raise (FR-006; PRD FR-6).** The PRD lets the mapped role replace the service account's role. A user with Admin on a Viewer service account could then give themselves organization Admin tokens. Capping at the service account's role keeps flow 4.1 working when the service account's role is Admin.
- **No condition-less policies on GitHub Actions or GitLab.com (FR-009; PRD FR-5).** The PRD allows policies without conditions for every issuer. On a shared public issuer that would let any account on that platform obtain a token. Flow 4.3 (self-managed GitLab) is unaffected.
- **Ambiguous matches across service accounts fail (FR-013; PRD FR-9).** The PRD picks the most specific policy across the whole instance. That would let someone with a service account in another organization capture another team's pipeline by writing a more specific policy. Workloads that name the service account are unaffected; client integrations should always send it.
- **Error messages disclose less (FR-015; PRD FR-12, §8.2).** The PRD returns, to an unauthenticated caller, every policy with the token's issuer across the instance, with service account and organization names and expected values. That would let anyone with a GitHub or GitLab.com account enumerate an instance's policies and learn what to imitate. The error in flow 4.4 keeps the policy, service account, failing claim and the token's value, but not the expected value, and only when the service account is named; the manager sees the expected value in the history.
- **The history does not keep the presented token (FR-028; PRD FR-16, §9).** A presented token stays valid for minutes to hours and a mistakenly sent one may be valid for another service; storing it would let anyone who can read the history reuse it. Check policy re-runs a past exchange from its recorded claims instead.
- **Unverified attempts are not written to the history, and failures cannot evict successes (FR-026, FR-027).** The endpoint is unauthenticated; otherwise anyone could fill a service account's history and generate database writes at will.
- **Issued tokens stop working within one minute of revocation (FR-024; PRD FR-14, §6.4).** The PRD stops only new exchanges and validates issued tokens without consulting current state, so a token for a deleted service account or disabled policy would work for up to 12 hours. Goal G6 asks for a cost no higher than service-account tokens, which this allows (FR-025). The one-minute bound is a chosen default.
- **Issuer fetches are restricted and Check issuer does not show response bodies (FR-020, FR-021; PRD §6.2, §6.5).** The PRD fetches with the standard outbound client wherever discovery points and shows the response body on failure, which would let a service account manager read internal network services through Grafana. Private issuers (flow 4.2) work once the operator permits the destination, which adds one operator step for self-managed installations, or with a pasted key set.
- **A request naming another organization is refused (FR-023; PRD §7, G4).** The PRD says requests may carry the organization header "like user sessions". Service-account tokens today accept the header only when it names the token's own organization; workload tokens do the same, which satisfies G4 and keeps existing scripts working. A pipeline that manages several organizations (Northwind Freight) exchanges once per organization.
- **Rate limiting also covers unverified requests (FR-016; PRD §6.3).** Issuer and subject come from the caller until the signature is checked.

**Other assumptions**

- A mapping that returns nothing gives the service account's role, as the PRD states. Managers should write mappings with an explicit fallback; Check policy shows the resulting role.
- Service accounts have *Edit* and *Admin* permission levels today and no *View* level. The read permission for trust policies and history is included in both; the write permission only in Admin. Listing uses the new dedicated read permission rather than the general service-account read permission (the PRD names both in different sections).
- Open question 1: GitHub Enterprise Server is not a preset at preview; it can be configured as Generic OIDC. Open question 2: no "last used" time per policy at preview. Open question 3: namespace-wide Kubernetes subjects are expressed with `glob` only. Open question 4: the exchange history is not reused for service-account token usage.
- Revoking a single issued token is out of scope; disabling its policy revokes all tokens issued through it.
- The GitHub Action, GitLab CI component, Terraform provider, grafanactl, Grafana Operator and Alloy changes live in other repositories and are out of scope here. This feature provides the server behaviour they rely on.
- Out of scope, as in the PRD: signing people in with OIDC tokens, deprecating service-account tokens, SPIFFE/SPIRE and AWS IAM-role federation, and Grafana Cloud access policies.
- Token exchange can be repeated with the same presented token while it is valid, so that long-running clients can renew.
- Audit logging applies to Enterprise builds only; this repository provides the events to record.
- The feature reuses Grafana's existing service accounts, permissions model, instance signing keys and JWT validation rather than introducing new ones.
