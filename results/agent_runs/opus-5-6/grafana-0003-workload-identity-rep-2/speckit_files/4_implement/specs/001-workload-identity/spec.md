# Feature Specification: Workload Identity for Service Accounts ("Keyless CI")

**Feature Branch**: `001-workload-identity`

**Created**: 2026-12-25

**Status**: Draft

**Input**: PRD "Workload Identity for Service Accounts ('Keyless CI')", rev 4 (2026-12-04), tracking IAM-2388, feature toggle `workloadIdentity`. PRD requirement and section numbers are cited as "PRD FR-n" and "PRD §n".

**Summary**: Pipelines and pods authenticate to Grafana today with long-lived service-account tokens (`glsa_…`) stored as secrets, and those tokens leak. Workload Identity lets a service account trust the short-lived identity token (OIDC token) that the workload's own platform already issues. A **trust policy** says which workloads may act as the service account; the workload exchanges its OIDC token for a short-lived Grafana **workload token** (`glwi_…`); nothing is stored in the pipeline.

Where this specification deliberately narrows or changes the PRD, the change is listed under [Deviations from the PRD](#deviations-from-the-prd).

## User Scenarios & Testing *(mandatory)*

**Roles used below**

- **Workload**: a CI job or pod holding an OIDC token. It has no Grafana session.
- **Pipeline author**: writes the workflow or chart. Usually sees only the pipeline log, not Grafana.
- **Service account manager**: holds Admin on a service account, often an org Editor.
- **Org admin**: manages all service accounts in one org.
- **Instance operator**: runs the Grafana server and owns its configuration.

### User Story 1 - Run a pipeline without a stored Grafana credential (Priority: P1)

A service account manager opens a service account, adds a trust policy from the GitHub Actions preset, and enters the repository. The pipeline exchanges its job's OIDC token for a workload token and calls Grafana with it. The stored `glsa_` secret is deleted.

**Why this priority**: This is the feature's core value. Two design partners have made it a renewal condition.

**Independent Test**: Create one policy for a test issuer, exchange a matching token, and call a Grafana API with the result. No Grafana credential is stored on the workload side.

**Acceptance Scenarios**:

1. **Given** an Editor with Admin on `ci-dashboards`, **When** they add a GitHub Actions policy with `repository equals kestrel/observability-as-code`, **Then** issuer and audience are prefilled, the policy is saved, and no org admin is involved.
2. **Given** that policy, **When** a job in that repository exchanges its token, **Then** it receives a `glwi_` token, its lifetime, and the org, service account and role it acts as.
3. **Given** a valid workload token, **When** the job calls any API that accepts service-account tokens, **Then** the request is authorised as that service account in its own org, with the role the token carries.
4. **Given** the same policy, **When** a job in any other repository exchanges its token, **Then** the exchange fails and no token is issued.
5. **Given** a workload token for a service account in org 3, **When** a request selects org 5 by any mechanism, **Then** the request is rejected as unauthenticated.
6. **Given** a user with only View or Edit on the service account, **When** they try to create, change, check or delete a policy, **Then** they are refused.

---

### User Story 2 - Stop a workload's access immediately (Priority: P1)

A pipeline is compromised. A service account manager or org admin disables the policy or the service account, or the org admin turns Workload Identity off for the org. Workload tokens already issued stop working as well as new exchanges.

**Why this priority**: Workload tokens can live up to 12 hours. Deleting a `glsa_` token cuts off access today; replacing it must not weaken incident response.

**Independent Test**: Issue a token, disable its policy, and confirm that the token stops working within the stated bound and that no further exchange succeeds.

**Acceptance Scenarios**:

1. **Given** a live workload token, **When** its policy is disabled or deleted, **Then** new exchanges fail immediately and the token is rejected within 60 seconds.
2. **Given** a live workload token, **When** its service account is disabled or deleted, or Workload Identity is turned off for the org or the instance, **Then** the same bounds apply.
3. **Given** a policy that was disabled and later re-enabled, **When** a token issued before the disablement is used, **Then** it is still rejected.
4. **Given** a live token with role Editor, **When** the service account's role is lowered to Viewer, **Then** within 60 seconds the token acts with no more than Viewer.

---

### User Story 3 - Give read-only and deploy jobs different roles (Priority: P2)

Lena wants pull-request runs to plan with Viewer and runs on `main` to apply with Admin, using one service account whose own role is Admin. She sets the role mapping `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`.

**Why this priority**: It removes the need for duplicate service accounts, but the P1 stories are useful without it.

**Independent Test**: Exchange two tokens that differ only in `ref` and compare the roles of the issued tokens.

**Acceptance Scenarios**:

1. **Given** a service account with role Admin and the mapping above, **When** a pull-request job exchanges, **Then** its token carries Viewer and write calls that need a higher role are refused.
2. **Given** the same mapping, **When** a `main` job exchanges, **Then** its token carries Admin.
3. **Given** a service account with role Editor, **When** a mapping returns `Admin`, **Then** the exchange fails and says that the mapped role exceeds the service account's role.
4. **Given** no mapping, or a mapping that returns nothing, **When** a workload exchanges, **Then** the token carries the service account's role.
5. **Given** a mapping that returns any other value (including `false`) or cannot be evaluated, **When** a workload exchanges, **Then** the exchange fails.

---

### User Story 4 - Diagnose a failed exchange from the pipeline log (Priority: P2)

Priya copies a workflow into a new repository and the exchange fails. The log tells her which of her token's claims was not accepted, and gives her a reference to hand to the service account manager, who sees the full comparison in Grafana.

**Why this priority**: It keeps support tickets down and is a stated goal, but it only matters once exchanges work.

**Independent Test**: Exchange a validly signed token with one wrong claim. Check the response, then look up its reference in the exchange history.

**Acceptance Scenarios**:

1. **Given** a policy expecting `brightline/dashboards`, **When** a job from `brightline/dashboards-v2` exchanges, **Then** the failure says that `repository` with value `brightline/dashboards-v2` was not accepted, and includes a reference ID.
2. **Given** that failure, **When** the pipeline author reads it, **Then** it contains no policy name, service account name, org name or ID, and no expected value.
3. **Given** that reference ID, **When** the service account manager opens the exchange history, **Then** they see the policy, the failed check, and the expected and actual values.
4. **Given** a token with an invalid signature or an expired token, **When** it is exchanged, **Then** the response states only that problem and reveals nothing about which policies exist.

---

### User Story 5 - Trust a private Kubernetes cluster or self-managed GitLab (Priority: P2)

Halvorsen's cluster and GitLab are reachable only inside its network. The instance operator permits those destinations once. Magnus then adds the policies, uses **Check issuer** to confirm reachability, and the operator and the annotation pipelines work. For a cluster Grafana cannot reach, he pastes its key set.

**Why this priority**: Required by a design partner and by most self-managed customers, but independent of the public-issuer path.

**Independent Test**: Run an issuer on a private address. Confirm it is refused by default, works once permitted, and that a pasted key set works with no network access.

**Acceptance Scenarios**:

1. **Given** a private issuer the instance operator has permitted, **When** Magnus presses **Check issuer**, **Then** he sees that it is reachable, its issuer identifier, and the IDs and types of its keys.
2. **Given** a private issuer that is not permitted, **When** anyone checks it or exchanges against it, **Then** Grafana makes no request to it and the admin is told that the instance operator must permit it.
3. **Given** a permitted issuer that answers with an error, **When** it is checked, **Then** the admin sees the failure category and HTTP status, but not the response body.
4. **Given** a self-managed GitLab policy with no conditions, **When** Magnus saves it, **Then** he must first confirm that every job on that GitLab will be able to act as the service account.
5. **Given** a GitHub Actions or GitLab.com policy with no condition identifying the owner or project, **When** anyone tries to save it, **Then** it is rejected with an explanation.
6. **Given** a Kubernetes policy with a pasted key set, **When** a pod's token signed by one of those keys is exchanged, **Then** it succeeds without any outbound request.

---

### User Story 6 - Review which workloads used a service account (Priority: P3)

A service account manager opens the *Exchanges* tab to see recent exchanges, tests a policy against a recorded exchange or a pasted token with **Check policy**, and traces a change in Grafana to a pipeline run.

**Why this priority**: Valuable for audit and support, but built on top of the earlier stories.

**Independent Test**: Perform successful and failed exchanges, then check that the tab, the policy check and the request log each identify the run.

**Acceptance Scenarios**:

1. **Given** recent exchanges, **When** a user with read access to the service account opens the tab, **Then** each row shows time, policy, outcome, reason and claims and, for successes, the issued token's ID, role and expiry.
2. **Given** any history row, **When** it is viewed through the interface or read from storage or a backup, **Then** the presented OIDC token and the issued workload token are not present.
3. **Given** a history row or a pasted token, **When** the manager runs **Check policy**, **Then** they see the result of each condition and the resulting role, and no token is issued.
4. **Given** a dashboard deleted with a workload token, **When** an operator searches the request log, **Then** the entry identifies the repository or project and the run.

---

### User Story 7 - Manage several orgs from one pipeline (Priority: P3)

Northwind runs 12 orgs from one Terraform pipeline. The pipeline performs one exchange per org, naming that org's service account each time, and uses each token only in its own org.

**Why this priority**: One partner's primary ask, met by naming the service account; no cross-org credential is needed.

**Independent Test**: Create matching policies in two orgs, exchange once for each named service account, and confirm that each token works only in its org.

**Acceptance Scenarios**:

1. **Given** matching policies in two orgs, **When** the pipeline names a service account, **Then** it receives a token for exactly that service account.
2. **Given** matching policies in two orgs, **When** the pipeline names none, **Then** the exchange fails as ambiguous and tells the author to name a service account.
3. **Given** a request whose org header matches the token's org, **When** it is sent, **Then** it works unchanged.

### Edge Cases

- **Issuer rotates its keys**: an unknown key ID triggers one refresh, at most every 30 seconds per issuer. The exchange succeeds if the new key is then present.
- **Issuer unreachable**: unexpired cached keys keep working. Once they expire, exchanges fail with a temporary-unavailability error that is distinct from a rejected token.
- **Same issuer in several policies, one with a pasted key set**: a pasted key set verifies tokens for its own policy only, never for another policy.
- **Several policies on one service account match**: the policy with the most conditions wins, then the most recently updated.
- **Audience is a list**: it matches if any entry matches. A token with no audience never matches.
- **Claim missing or of an unexpected type**: the condition fails. For a list claim, a condition holds if any element satisfies it.
- **Requested lifetime above the policy maximum**: the token gets the maximum, and the response states the actual lifetime. Zero, negative or non-numeric values are rejected.
- **Instance maximum lowered below a policy's maximum**: the instance maximum applies to all later exchanges.
- **The same OIDC token is exchanged twice before it expires**: allowed, because pods and retried jobs need it. Each exchange is recorded.
- **Forged tokens sent in bulk**: they do not appear in any history, do not use up a genuine workload's rate limit, and do not cause a database write each.
- **A stranger with a genuine GitHub or GitLab.com token fails repeatedly**: the failures do not push successful exchanges out of the history.
- **Claims containing markup or control characters**: shown as plain text in the interface and escaped in logs and responses.
- **Policy ID belonging to another service account or org**: treated as not found.
- **Service account managed by a plugin or external service**: trust policies cannot be added to it.
- **Service account with no basic role**: it can only issue tokens with no basic role; any mapped role exceeds it.

## Requirements *(mandatory)*

### Functional Requirements

**Trust policies**

- **FR-001**: A trust policy MUST belong to exactly one service account. A service account MUST be limited to 20 policies. Each policy MUST be individually enabled and disabled.
- **FR-002**: A policy MUST have a name, issuer, audience, conditions, optional role mapping and maximum lifetime. A Kubernetes policy MAY hold a pasted key set in place of fetched keys. Other policy kinds MUST NOT.
- **FR-003**: The editor MUST offer these presets:

  | Preset | Issuer | Suggested conditions |
  |---|---|---|
  | GitHub Actions | `https://token.actions.githubusercontent.com` | `repository`, `ref`, `environment` |
  | GitLab.com | `https://gitlab.com` | `project_path`, `ref` |
  | GitLab (self-managed) | the GitLab URL | `project_path`, `ref` |
  | Kubernetes | the cluster's issuer URL, with an optional pasted key set | `sub` |
  | Generic OIDC | any issuer URL | none |

- **FR-004**: The audience MUST default to the instance's public URL, be editable, and never be empty. It matches when the token's audience contains it exactly, ignoring one trailing slash.
- **FR-005**: Conditions MUST support `equals`, `glob` and `in`. They MUST compare case-sensitively against the whole claim value. In `glob`, `*` matches any run of characters except `/` and `:`, so a wildcard cannot cross from one name segment into another.
- **FR-006**: A policy MUST match only when issuer, audience and every condition hold.
- **FR-007**: A policy for an issuer shared by unrelated customers MUST be rejected unless at least one condition fixes the owner, with no wildcard in the owner part. This MUST be decided from the issuer itself, not from the chosen preset.
  - GitHub Actions: `repository`, `repository_owner`, their ID equivalents, or `sub`.
  - GitLab.com: `project_path`, `namespace_path`, their ID equivalents, or `sub`.
- **FR-008**: A Generic OIDC policy MUST have at least one condition. Self-managed GitLab and Kubernetes policies MAY have none, but only after the user explicitly confirms that every workload of that issuer can act as the service account. The API MUST require the same confirmation, and such policies MUST be visibly marked in the list.
- **FR-009**: The maximum lifetime MUST default to 1 hour and MUST NOT exceed the instance maximum (default 12 hours).
- **FR-010**: Role mappings that cannot be parsed, and conditions that are malformed, MUST be rejected on save.

**Permissions**

- **FR-011**: Creating, changing, deleting and checking policies, and checking issuers, MUST require Admin on that service account or org admin. Viewing policies and history MUST require read access to that service account.
- **FR-012**: New permissions `serviceaccounts.trustpolicies:read` and `serviceaccounts.trustpolicies:write` MUST be included in the service-account View and Admin permission levels respectively. People who already hold those levels MUST gain them without being granted access again. Edit MUST include the read permission only.
- **FR-013**: Every policy and history operation MUST verify that the service account is in the caller's org and that the policy belongs to that service account.

**Exchange**

- **FR-014**: Workloads MUST exchange tokens at `POST /api/workload-identity/token`, following RFC 8693, with the parameters in PRD §8.2. The endpoint needs no Grafana authentication.
- **FR-015**: Before evaluating any audience, condition or role mapping, the system MUST verify the token's signature against the keys that apply to the policy being evaluated. It MUST accept only asymmetric signature algorithms.
- **FR-016**: The token's issuer MUST equal the policy's issuer exactly. An expiry is mandatory, and expiry and not-before MUST be honoured with 60 seconds of leeway.
- **FR-017**: When the workload names a service account, only that service account's enabled policies MUST be considered. When it names none, all enabled policies for the issuer MUST be considered.
- **FR-018**: Among matching policies the one with the most conditions MUST be used, then the most recently updated. If matches exist in more than one org, the exchange MUST fail as ambiguous and issue nothing.
- **FR-019**: Policies MUST be excluded from the exchange when they are disabled, when their service account is disabled or deleted, or when Workload Identity is off for their org.
- **FR-020**: The setup instructions shown after saving a policy MUST include the service account's identifier, so that pipelines name it by default.
- **FR-021**: On success the response MUST contain the workload token (prefix `glwi_`), token type `Bearer`, the actual lifetime, and the org, service account identifier and role.
- **FR-022**: The issued lifetime MUST be the smallest of the requested lifetime, the policy maximum and the instance maximum.

**Role mapping**

- **FR-023**: A role mapping MUST use the same expression syntax as the existing JWT role mapping, and MUST be able to return only `Viewer`, `Editor` or `Admin`. It MUST NOT be able to grant server-administrator rights.
- **FR-024**: A mapped role MUST NOT exceed the service account's own role at the time of the exchange. If it does, the exchange MUST fail.
- **FR-025**: When the mapping is empty or returns nothing, the token MUST carry the service account's role, and the editor MUST state this. Any other result, or an evaluation error, MUST fail the exchange.
- **FR-026**: The mapped role replaces only the service account's basic role. The editor MUST warn that permissions granted to the service account separately, directly or through teams, apply to every token whatever its mapped role.

**Failure responses**

- **FR-027**: A rejected token MUST produce `400 invalid_grant` with a description for the pipeline author. Malformed requests, rate limiting and unavailable issuer keys MUST be reported distinctly.
- **FR-028**: When the signature and time checks pass but no policy matches, the description MUST name each audience or claim that was not accepted, with the value the workload itself presented, plus a reference ID. It MUST NOT include expected values, the names or IDs of policies, service accounts or orgs, or how many policies were evaluated.
- **FR-029**: When the signature or time check fails, the description MUST state only that. Naming an unknown service account MUST be indistinguishable from naming one with no policy for that issuer.
- **FR-030**: Full expected and actual values MUST be available, by reference ID, to people who can view that service account's exchange history.

**Using workload tokens**

- **FR-031**: Workload tokens MUST be accepted wherever service-account tokens are accepted, and MUST act as the service account for permissions, audit and usage statistics.
- **FR-032**: A workload token MUST work only in its service account's org. A request that selects a different org by header or any other means MUST be rejected, not redirected to the token's org. A matching org header MUST be accepted.
- **FR-033**: A workload token MUST be accepted only by the instance that issued it. Any other token signed by the same instance, such as a Grafana identity token passed to plugins, MUST NOT be accepted as a workload token, nor a workload token as any of those.
- **FR-034**: Using a workload token MUST NOT cost more database work than using a `glsa_` token, and MUST NOT need a database read on every request to check whether it is still valid.

**Revocation**

- **FR-035**: Disabling or deleting a service account or policy, or turning Workload Identity off for the org or instance, MUST stop new exchanges immediately and MUST invalidate tokens already issued within 60 seconds, on every server of a multi-server installation.
- **FR-036**: Tokens invalidated this way MUST stay invalid if the policy, service account or org setting is later re-enabled.
- **FR-037**: A token's effective role MUST NOT exceed the service account's current role, within the same 60 seconds.
- **FR-038**: If a server cannot establish that a token is still valid within the 60-second bound, it MUST reject the token.
- **FR-039**: Editing a policy MUST affect new exchanges immediately and MUST NOT invalidate issued tokens. The editor MUST say so and point to disabling the policy as the way to cut off access.

**Issuers and outbound requests**

- **FR-040**: Grafana MUST obtain keys through the issuer's standard discovery document. The issuer named in that document MUST equal the configured issuer.
- **FR-041**: Grafana MUST fetch issuer data only for issuers that appear in an enabled policy or that an authorised user is checking, never merely because a presented token names one.
- **FR-042**: Issuer and key URLs MUST use HTTPS with certificate verification.
- **FR-043**: Requests to loopback, private, link-local and other non-public addresses MUST be refused unless the instance operator has permitted that destination in the instance configuration. Cloud metadata addresses MUST always be refused.
- **FR-044**: FR-042 and FR-043 MUST apply to the address actually connected to, and to every hop: the discovery document, the key URL it points to, and any redirect.
- **FR-045**: Outbound requests MUST carry no Grafana or user credentials, and MUST be limited in time and response size.
- **FR-046**: Fetched keys MUST be cached per issuer for 15 minutes by default. An unknown key ID MUST trigger at most one refresh per issuer every 30 seconds.
- **FR-047**: A pasted key set MUST be used only for the policy that holds it and MUST never enter the shared key cache.
- **FR-048**: **Check issuer** MUST use the same rules as the exchange. It MUST show the issuer identifier, key URL, and key IDs and types, or else the failure category and HTTP status. It MUST NOT return raw response content.

**Abuse protection**

- **FR-049**: Verified exchanges MUST be limited to 600 per minute per issuer and subject by default. This limit MUST count only tokens whose signature has been verified.
- **FR-050**: Unverified requests to the exchange endpoint MUST be limited separately by client address. Request size, and the work done to evaluate one request, MUST be bounded.

**History, Check policy and observability**

- **FR-051**: The service account page MUST have an *Exchanges* tab with the content described in User Story 6. Workload tokens MUST NOT be listed on the *Tokens* tab.
- **FR-052**: Presented OIDC tokens and issued workload tokens MUST NOT be stored, logged or returned by any interface, in whole or in a form that could be replayed. History MUST keep the decoded claims instead.
- **FR-053**: Only tokens that pass signature verification MUST create history entries. Requests that fail it MUST be visible to operators through metrics and rate-limited server logs.
- **FR-054**: History MUST keep the newest 500 successes and, separately, the newest 500 failures per service account by default, pruned at least every 10 minutes. It MUST be deleted with the service account or org.
- **FR-055**: **Check policy** MUST accept a pasted token or a history entry, show the result of each check and the resulting role, and issue nothing. A pasted token MUST have its signature and expiry checked and MUST NOT be kept. For a history entry the recorded claims MUST be used, and the result MUST say that signature and expiry were not re-checked.
- **FR-056**: Every exchange outcome MUST be written to the server log. On Enterprise, successful exchanges and all policy and org-setting changes MUST also be written to the audit log with the person who made them.
- **FR-057**: Requests made with a workload token MUST record its token ID, policy and attribution claims (`repository`, `ref`, `run_id`, `project_path`, `pipeline_id`, `sub`) in the request log.
- **FR-058**: Claim values MUST be treated as untrusted text wherever they are displayed, logged or returned.
- **FR-059**: The metrics in PRD §12 MUST be provided. Their labels MUST NOT contain issuer URLs, subjects or other unbounded values.

**Rollout and settings**

- **FR-060**: The feature MUST be available only when both the `workloadIdentity` feature toggle and the instance setting are on. The instance setting MUST default to off.
- **FR-061**: The instance operator MUST be able to configure the maximum lifetime, key cache duration, exchange rate limit, history size and permitted private destinations.
- **FR-062**: Org admins, and nobody with lesser rights, MUST be able to turn Workload Identity off and on for their org under the service account settings.
- **FR-063**: Existing `glsa_` tokens and the existing JWT and OAuth sign-in methods MUST be unaffected.

### Key Entities

- **Trust policy**: Says which workloads may act as one service account. Holds name, enabled state, issuer and issuer kind, audience, conditions, role mapping, maximum lifetime, optional pasted key set, creator and timestamps. It also holds what is needed to invalidate previously issued tokens.
- **Condition**: A claim name, an operator and one or more expected values. Belongs to a policy.
- **Issuer key set**: The public keys fetched for an issuer and when they were fetched. Shared by all policies for that issuer, except those with pasted keys.
- **Workload token**: A short-lived credential tied to one instance, org, service account and policy. Carries a role, ID, expiry and attribution claims. It is never stored.
- **Exchange record**: One verified exchange attempt: time, reference ID, service account, policy (if any), outcome, reason with expected and actual values, decoded claims and, for successes, the issued token's ID, role and expiry.
- **Org setting**: Whether Workload Identity is on for an org.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A GitHub Actions job, a GitLab job and a Kubernetes pod can each complete a Grafana change with no Grafana credential stored in the pipeline, repository or cluster.
- **SC-002**: In usability testing, the median time for a service account manager to go from opening the service account to a first successful pipeline run is under 10 minutes, without org admin help.
- **SC-003**: In usability testing, at least 90% of pipeline authors correctly identify the rejected claim from the pipeline log alone.
- **SC-004**: Access is cut off within 60 seconds of disabling a policy, a service account or the org setting, in 100% of tests, including installations with several servers.
- **SC-005**: No workload token is accepted outside its service account's org, or with a role above its service account's role, in 100% of tests.
- **SC-006**: At a sustained 2,000 requests per second made with workload tokens, database load is no higher than for the same traffic made with `glsa_` tokens.
- **SC-007**: A planned key rotation at an issuer causes no failed pipelines beyond a single retry.
- **SC-008**: A review of stored data, logs, backups and interface responses finds no replayable OIDC or workload token.
- **SC-009**: By the end of Q3 2027, 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity.
- **SC-010**: The number of `glsa_` tokens revoked by secret scanning falls by 50% year over year.

## Assumptions

### Deviations from the PRD

Each item changes something the PRD states. They were decided without the PRD's authors and need their confirmation.

| # | PRD says | This specification | Reason |
|---|---|---|---|
| D1 | Failure text lists policy, service account and org names and expected values (§4.4, §8.2) | Only the caller's own rejected values and a reference ID; the rest is in the history (FR-028 to FR-030) | The endpoint is public, and anyone with a GitHub account can get a validly signed token. The PRD form would disclose names and trust rules from every org. The author still learns what to fix. |
| D2 | History stores the presented token (FR-16, §9) | Decoded claims only (FR-052) | The token is a live credential that anyone with read access, or a database copy, could replay. Check policy works from claims. |
| D3 | Lifecycle changes stop new exchanges only; request handling uses token contents alone (FR-14, §6.4) | Issued tokens also stop within 60 seconds (FR-035 to FR-038) | Otherwise a compromised pipeline keeps access for up to 12 hours after being disabled. A periodically refreshed validity state avoids a database read per request, preserving G6. |
| D4 | The mapped role replaces the service account's role (FR-6) | It can lower the role but never raise it (FR-024) | Service account managers are often Editors, who could otherwise give themselves Admin. The Kestrel flow works when `ci-dashboards` has the Admin role. |
| D5 | Requests may carry an org header "like user sessions" (§7) | Only a header matching the token's org is accepted (FR-032) | Required by G4, and how `glsa_` tokens already behave. |
| D6 | Conditions are always optional (FR-5) | Required for GitHub, GitLab.com and Generic OIDC; confirmed omission for self-managed GitLab and Kubernetes (FR-007, FR-008) | With no owner condition, any GitHub or GitLab.com user in the world could act as the service account. Halvorsen's flow (§4.3) still works. |
| D7 | The most specific match across the whole instance wins (FR-9) | Matches in more than one org fail as ambiguous (FR-018); setup instructions name the service account (FR-020) | Otherwise a manager in one org could write a more specific policy and capture another org's pipeline. |
| D8 | Outbound fetches go wherever discovery points; Check issuer shows the response body (§6.2, §6.5) | Private destinations need operator permission; no response bodies (FR-043, FR-044, FR-048) | Otherwise an Editor could use Grafana to read internal services. Halvorsen's flow needs one configuration change by the instance operator. |
| D9 | Failed exchanges are all recorded, with 500 entries in total (FR-16) | Only verified tokens are recorded; successes and failures have separate limits (FR-053, FR-054) | Otherwise anonymous callers could fill the history, erase evidence and load the database. |
| D10 | One rate limit per issuer and subject (§6.3) | That limit counts verified tokens only, with a separate limit for unverified requests (FR-049, FR-050) | Otherwise forged tokens naming a victim's subject could lock out its pipeline. |

### Resolved open questions (PRD §13)

- GitHub Enterprise Server is not a preset at preview. The GitHub Action supports github.com only, and other issuers can use Generic OIDC.
- A "last used" time per policy is out of scope for preview; the exchange history shows recent use.
- Namespace-wide Kubernetes subjects are written with `glob` (`system:serviceaccount:<ns>:*`), with no separate shortcut.
- Exchange history is separate from `glsa_` token usage. Combining them is out of scope.

### Other assumptions

- In a multi-org match, naming the service account is enough to resolve the ambiguity. If an identifier exists in more than one org, the exchange also fails as ambiguous.
- A workload whose only match is in an unexpected org would receive a token for that org. The success response names the org, and official clients are expected to always name the service account and show what they received.
- Reading claims in the history needs only read access to the service account, as in the PRD. Claims can include usernames and email addresses.
- 60 seconds is the chosen revocation bound because the PRD gives none.
- The endpoint paths, `glwi_` prefix, permission names and setting names are external contracts fixed by the PRD, so they appear in this specification. The PRD's component and data design is input to planning, subject to the deviations above.
- The PRD's `subject_token` history column and its "does not read the database" design are superseded by D2 and D3.
- The project constitution is still an unfilled template, so it adds no constraints. The repository's `AGENTS.md` rules apply.

### Dependencies

- Existing service accounts and their permission levels, instance signing keys, JWT role-mapping expressions, and request authentication.
- The GitHub Action, GitLab component, Terraform provider, grafanactl, Grafana Operator and Alloy changes, and the Enterprise audit log, are delivered in other repositories. This repository supplies the contract they use.
- Registration of the `glwi_` prefix with secret-scanning partners is arranged separately.

### Out of scope

- Signing people in with OIDC tokens; removing or deprecating `glsa_` tokens.
- SPIFFE/SPIRE and AWS IAM-role federation; Grafana Cloud access policies (`glc_`).
- Workload tokens that work in more than one org.
- Revoking a single workload token by its ID; access is cut off per policy, service account or org.
